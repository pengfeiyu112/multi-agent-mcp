"""Multi-agent (Planner/Executor/Verifier) LangGraph workflow over MCP tools.

This module is the "production-demo" path for the project:
- MCP provides protocol-native tools/resources/prompts
- LangGraph provides stateful and resumable execution
- Planner / Executor / Verifier provide a real multi-agent collaboration loop
- SQLite memory + artifact persistence make runs inspectable instead of ephemeral
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from typing import Any, Optional, TypedDict

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8010/mcp/")
MEMORY_DB_PATH = os.getenv("MEMORY_DB_PATH", "./data/memory.sqlite3")

from .memory_store import SqliteMemoryStore
from .observability import build_run_payload, get_logger, save_run_artifact
from .workflow_utils import (
    citations_have_grounding,
    derive_citations_from_tool_trace,
    extract_file_path,
    merge_citations,
)

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

try:
    from langgraph.checkpoint.sqlite import SqliteSaver  # type: ignore
except Exception:  # pragma: no cover
    SqliteSaver = None  # type: ignore
    from langgraph.checkpoint.memory import MemorySaver  # type: ignore

from langgraph.graph import END, StateGraph
from langchain_mcp_adapters.client import MultiServerMCPClient

logger = get_logger("multi_agent_system")


class PlanStep(BaseModel):
    tool: str = Field(..., description="MCP tool name")
    args: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class ToolPlan(BaseModel):
    intent: str = "answer"
    steps: list[PlanStep] = Field(default_factory=list)


class Citation(BaseModel):
    file_path: str | None = None
    chunk_index: int | None = None
    chunk_id: str | None = None
    note: str | None = None


class ExecutorOutput(BaseModel):
    answer_draft: str
    citations: list[Citation] = Field(default_factory=list)


class VerifierOutput(BaseModel):
    passed: bool
    feedback: str = ""


class MAState(TypedDict, total=False):
    user_id: str
    user_question: str
    plan: dict[str, Any]
    tool_trace: list[dict[str, Any]]
    answer_draft: str
    citations: list[dict[str, Any]]
    verifier_feedback: str
    needs_revision: bool
    iterations: int
    max_iterations: int
    run_artifact_path: str


def _normalize_mcp_url(url: str) -> str:
    u = url.strip()
    if u.endswith("/mcp"):
        u += "/"
    if not u.endswith("/mcp/"):
        u = u.rstrip("/") + "/mcp/"
    return u


def _build_llm(model: Optional[str] = None, temperature: float = 0.2) -> ChatOpenAI:
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("BASE_URL")
    model = model or os.getenv("MODEL", "gpt-4o-mini")

    dashscope_key = os.getenv("DASHSCOPE_API_KEY")
    if dashscope_key:
        dashscope_key = dashscope_key.strip().strip('"').strip("'")
    if dashscope_key in {"replace_me", "your_dashscope_api_key", ""}:
        dashscope_key = None

    if not os.getenv("OPENAI_API_KEY") and dashscope_key:
        os.environ["OPENAI_API_KEY"] = dashscope_key  # type: ignore[arg-type]

    kwargs: dict[str, Any] = {"model": model, "temperature": temperature}
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)


def _planner_prompt() -> str:
    return (
        "You are PlannerAgent. Produce a concise tool-use plan for an MCP document agent. "
        "You DO NOT call tools. Output a structured plan (intent + steps). "
        "Prefer parse_document before analyze_document/ask_document when the file has not yet been loaded. "
        "If the user did not provide a file_path but the task clearly needs a document, include a first step tool='ask_user' "
        "with args {question: ...}. Available tools include parse_document, ask_document, analyze_document, "
        "list_supported_formats, get_document_info, load_document_to_vector_db, get_vector_db_stats."
    )


def _executor_prompt() -> str:
    return (
        "You are ExecutorAgent. Follow the plan and call MCP tools as needed. "
        "Do NOT invent document contents; rely on tool results. "
        "If verifier_feedback is present, explicitly address it. "
        "Return structured output: answer_draft + citations. "
        "When evidence is only file-level, be honest and avoid over-claiming chunk-level grounding."
    )


def _verifier_prompt() -> str:
    return (
        "You are VerifierAgent. Audit grounding, completeness, and tool/answer consistency. "
        "A citation is considered valid if it contains a non-empty file_path or chunk_id. "
        "Fail the answer if: citations are empty for factual claims; tool errors are ignored; or the answer goes beyond the tool evidence. "
        "When failing, produce actionable feedback that says whether retrieval, planning, or answer synthesis should be retried."
    )


async def build_multi_agent_graph():
    os.makedirs("./data", exist_ok=True)
    if SqliteSaver is not None:
        checkpointer = SqliteSaver.from_conn_string("./data/langgraph_checkpoints.sqlite3")
    else:
        checkpointer = MemorySaver()

    memory = SqliteMemoryStore(MEMORY_DB_PATH)

    mcp_url = _normalize_mcp_url(MCP_SERVER_URL)
    logger.info("Connecting multi-agent graph to MCP server: %s", mcp_url)
    mcp_client = MultiServerMCPClient(connections={"doc": {"transport": "http", "url": mcp_url}})

    tools = await mcp_client.get_tools()
    tool_map = {t.name: t for t in tools}
    logger.info("Loaded %s MCP tools for multi-agent execution", len(tool_map))

    planner_llm = _build_llm(temperature=0.1).with_structured_output(ToolPlan)
    executor_llm = _build_llm(temperature=0.2).with_structured_output(ExecutorOutput)
    verifier_llm = _build_llm(temperature=0.0).with_structured_output(VerifierOutput)
    agent_timeout_s = float(os.getenv("AGENT_TIMEOUT_S", "30"))

    def recall_memory(state: MAState) -> MAState:
        user_id = state.get("user_id", "demo_user")
        user_question = state.get("user_question", "")
        memory_hits = []
        if user_question:
            memory_hits.extend(memory.search(namespace=user_id, query=user_question, limit=5))
        if not memory_hits:
            memory_hits = memory.recent(namespace=user_id, limit=5, source="user_state")
        if memory_hits:
            mem_text = "\n".join([f"- [{m.value_type}] {m.key}: {m.value}" for m in memory_hits])
            state["verifier_feedback"] = (state.get("verifier_feedback", "") + "\n[memory]\n" + mem_text).strip()
            logger.info("Recovered %s relevant memory items", len(memory_hits))
        return state

    def plan_step(state: MAState) -> MAState:
        q = state["user_question"]
        msgs = [SystemMessage(content=_planner_prompt()), HumanMessage(content=q)]
        try:
            plan: ToolPlan = planner_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["plan"] = plan.model_dump()
            logger.info("Planner produced %s steps", len(plan.steps))
        except Exception as exc:
            logger.warning("Planner fallback triggered: %s", exc)
            fallback_path = extract_file_path(q)
            fallback_args = {"question": q}
            if fallback_path:
                fallback_args["file_path"] = fallback_path
            state["plan"] = ToolPlan(
                intent="answer",
                steps=[PlanStep(tool="ask_document", args=fallback_args, reason="planner_fallback")],
            ).model_dump()
        return state

    async def _execute_tool(name: str, args: dict[str, Any]) -> str:
        tool = tool_map.get(name)
        if not tool:
            return f"[tool_error] Unknown tool: {name}"
        try:
            logger.info("Calling tool=%s args=%s", name, json.dumps(args, ensure_ascii=False))
            if hasattr(tool, "ainvoke"):
                res = await tool.ainvoke(args)
            else:
                res = tool.invoke(args)
            output = str(res)
            logger.info("Tool=%s completed (%s chars)", name, len(output))
            return output
        except Exception as exc:
            logger.exception("Tool=%s failed", name)
            return f"[tool_error] {type(exc).__name__}: {exc}"

    async def execute_step(state: MAState) -> MAState:
        state["iterations"] = int(state.get("iterations", 0)) + 1
        state.setdefault("tool_trace", [])

        plan = state.get("plan") or ToolPlan(intent="answer", steps=[]).model_dump()
        steps = plan.get("steps") or []
        verifier_feedback = state.get("verifier_feedback")
        inferred_path = extract_file_path(str(state.get("user_question", "")))

        for s in steps:
            tool_name = str(s.get("tool") or "")
            args = dict(s.get("args") or {})

            if tool_name == "ask_user":
                state["verifier_feedback"] = str(args.get("question") or "Please provide file_path.")
                state["needs_revision"] = True
                logger.info("Planner requested additional user input")
                return state

            if inferred_path and "file_path" not in args and tool_name in {
                "parse_document",
                "analyze_document",
                "get_document_info",
                "ask_document",
                "load_document_to_vector_db",
            }:
                args["file_path"] = inferred_path

            if tool_name == "ask_document" and "question" not in args and isinstance(args.get("query"), str):
                args["question"] = args.pop("query")

            out = await _execute_tool(tool_name, args)
            state["tool_trace"].append({"tool": tool_name, "args": args, "output": out})

        exec_context = {
            "question": state["user_question"],
            "plan": plan,
            "verifier_feedback": verifier_feedback,
            "tool_trace_tail": state["tool_trace"][-6:],
        }
        msgs = [
            SystemMessage(content=_executor_prompt()),
            HumanMessage(content=json.dumps(exec_context, ensure_ascii=False)),
        ]

        try:
            eo: ExecutorOutput = executor_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["answer_draft"] = eo.answer_draft
            model_citations = [c.model_dump() for c in (eo.citations or [])]
            derived_citations = derive_citations_from_tool_trace(
                user_question=str(state.get("user_question", "")),
                tool_trace=state.get("tool_trace") or [],
            )
            state["citations"] = merge_citations(model_citations, derived_citations)
            logger.info("Executor produced answer with %s citations", len(state["citations"]))
        except Exception as exc:
            logger.exception("Executor structured output failed")
            fallback_llm = _build_llm(temperature=0.2)
            msg = fallback_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["answer_draft"] = getattr(msg, "content", str(msg))
            state["citations"] = derive_citations_from_tool_trace(
                user_question=str(state.get("user_question", "")),
                tool_trace=state.get("tool_trace") or [],
            )
            state["verifier_feedback"] = (
                state.get("verifier_feedback", "") + f"\n[executor_error] {type(exc).__name__}: {exc}"
            ).strip()

        if not citations_have_grounding(state.get("citations")):
            state["citations"] = derive_citations_from_tool_trace(
                user_question=str(state.get("user_question", "")),
                tool_trace=state.get("tool_trace") or [],
            )

        state["plan"] = plan
        return state

    def verify_step(state: MAState) -> MAState:
        verifier_input = {
            "question": state.get("user_question"),
            "answer_draft": state.get("answer_draft"),
            "citations": state.get("citations") or [],
            "tool_trace_tail": (state.get("tool_trace") or [])[-6:],
        }
        msgs = [
            SystemMessage(content=_verifier_prompt()),
            HumanMessage(content=json.dumps(verifier_input, ensure_ascii=False)),
        ]

        citations = state.get("citations") or []
        tool_errors = [t for t in (state.get("tool_trace") or []) if "[tool_error]" in str(t.get("output") or "")]
        if citations_have_grounding(citations) and not tool_errors:
            state["needs_revision"] = False
            state["verifier_feedback"] = "OK"
            logger.info("Verifier accepted the answer")
            return state

        try:
            vo: VerifierOutput = verifier_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["verifier_feedback"] = vo.feedback or "Verifier requested revision."
            state["needs_revision"] = (not vo.passed) or bool(tool_errors)
        except Exception:
            state["needs_revision"] = True
            if tool_errors:
                state["verifier_feedback"] = "Tool execution failed; retry planning or narrow the request."
            else:
                state["verifier_feedback"] = "Missing citations; retry retrieval or ask for file_path."
        logger.info("Verifier decision: needs_revision=%s feedback=%s", state.get("needs_revision"), state.get("verifier_feedback"))
        return state

    def write_memory(state: MAState) -> MAState:
        user_id = state.get("user_id", "demo_user")
        q = str(state.get("user_question") or "").strip()
        a = str(state.get("answer_draft") or "").strip()
        active_document = extract_file_path(q)
        if q:
            memory.upsert(user_id, "last_question", q, value_type="user_query", source="user_state")
        if a:
            memory.upsert(user_id, "last_answer_summary", a[:1000], value_type="answer", source="agent_output")
        if active_document:
            memory.upsert(user_id, "active_document", active_document, value_type="document_ref", source="user_state")
        return state

    def persist_artifact(state: MAState) -> MAState:
        payload = build_run_payload(state)
        artifact_path = save_run_artifact(payload)
        state["run_artifact_path"] = artifact_path
        logger.info("Saved run artifact: %s", artifact_path)
        return state

    def route_after_verify(state: MAState) -> str:
        max_it = int(state.get("max_iterations", 2))
        it = int(state.get("iterations", 0))
        if bool(state.get("needs_revision")) and it < max_it:
            return "revise"
        return "final"

    graph = StateGraph(MAState)
    graph.add_node("recall", recall_memory)
    graph.add_node("planner", plan_step)
    graph.add_node("executor", execute_step)
    graph.add_node("verifier", verify_step)
    graph.add_node("write_memory", write_memory)
    graph.add_node("persist_artifact", persist_artifact)

    graph.set_entry_point("recall")
    graph.add_edge("recall", "planner")
    graph.add_edge("planner", "executor")
    graph.add_edge("executor", "verifier")
    graph.add_conditional_edges("verifier", route_after_verify, {"revise": "executor", "final": "write_memory"})
    graph.add_edge("write_memory", "persist_artifact")
    graph.add_edge("persist_artifact", END)

    return graph.compile(checkpointer=checkpointer)


async def _run_cli_async(question: str | None = None, print_trace: bool = False):
    app = await build_multi_agent_graph()
    user_id = os.getenv("USER_ID", "demo_user")
    thread_id = os.getenv("THREAD_ID", "demo_thread")

    logger.info("Multi-agent system ready. MCP server=%s", _normalize_mcp_url(MCP_SERVER_URL))
    print(f"[Multi-Agent System] MCP server: {_normalize_mcp_url(MCP_SERVER_URL)}")
    print("Type your question. Example: 解析并总结 test_documents/sample_text.txt")

    async def run_once(q: str):
        state: MAState = {
            "user_id": user_id,
            "user_question": q,
            "iterations": 0,
            "max_iterations": int(os.getenv("MAX_AGENT_ITERATIONS", "2")),
            "tool_trace": [],
        }
        out: MAState = await app.ainvoke(state, config={"configurable": {"thread_id": thread_id}})
        if out.get("answer_draft"):
            print("\n" + str(out["answer_draft"]))
        if out.get("verifier_feedback") and out.get("needs_revision"):
            print("\n[verifier_feedback] " + str(out["verifier_feedback"]))
        if out.get("run_artifact_path"):
            print(f"\n[artifact] {out['run_artifact_path']}")
        if print_trace:
            print("\n[tool_trace]")
            print(json.dumps(out.get("tool_trace") or [], ensure_ascii=False, indent=2))
        return out

    if question:
        await run_once(question)
        return

    while True:
        try:
            q = input("\n> ").strip()
        except EOFError:
            break
        if not q:
            continue
        if q.lower() in {"exit", "quit"}:
            break
        await run_once(q)


def run_cli():
    parser = argparse.ArgumentParser(description="Run the MCP + LangGraph multi-agent workflow")
    parser.add_argument("question", nargs="?", help="Optional one-shot question")
    parser.add_argument("--print-trace", action="store_true", help="Print tool trace JSON after the run")
    args = parser.parse_args()
    asyncio.run(_run_cli_async(question=args.question, print_trace=args.print_trace))


if __name__ == "__main__":
    run_cli()
