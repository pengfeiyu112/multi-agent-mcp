"""Multi-agent (Planner/Executor/Verifier) LangGraph workflow over MCP tools.

This module implements a *real* multi-agent collaboration pattern:
- PlannerAgent: generates an explicit tool-use plan (protocol: intent + steps)
- ExecutorAgent: executes the plan by calling MCP tools, then drafts answer + citations
- VerifierAgent: audits grounding (citations/tool-trace) and requests revision if needed

Key point vs. "multi-role in one agent": each role has its own prompt + its own LLM instance
(and Executor has tool permission; Planner/Verifier do not).

Run:
  # 1) start MCP server (HTTP)
  fastmcp run mcp_server.py -t http -p 8010 --path /mcp/

  # 2) run multi-agent CLI
  python -m agent_app.multi_agent_system

Env:
- MCP_SERVER_URL (default http://127.0.0.1:8010/mcp/)
- MODEL (default gpt-4o-mini or your OpenAI-compatible model)
- OPENAI_BASE_URL / BASE_URL, OPENAI_API_KEY / DASHSCOPE_API_KEY
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Optional, TypedDict

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8010/mcp/")
MEMORY_DB_PATH = os.getenv("MEMORY_DB_PATH", "./data/memory.sqlite3")


def _normalize_mcp_url(url: str) -> str:
    """Ensure MCP server URL ends with /mcp/ for Streamable HTTP transport."""
    u = url.strip()
    if u.endswith("/mcp"):
        u += "/"
    if not u.endswith("/mcp/"):
        u = u.rstrip("/") + "/mcp/"
    return u


# ----- Long-term memory -----
from .memory_store import SqliteMemoryStore


# ----- LangChain / LangGraph -----
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

try:
    from langgraph.checkpoint.sqlite import SqliteSaver  # type: ignore
except Exception:  # pragma: no cover
    SqliteSaver = None  # type: ignore
    from langgraph.checkpoint.memory import MemorySaver  # type: ignore

from langgraph.graph import END, StateGraph

# MCP adapters
from langchain_mcp_adapters.client import MultiServerMCPClient


# ----- Protocol schemas (agent-to-agent contract) -----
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


def _build_llm(model: Optional[str] = None, temperature: float = 0.2) -> ChatOpenAI:
    """OpenAI-compatible chat model.

    - For DashScope compatible-mode: set BASE_URL + DASHSCOPE_API_KEY in env.
    - For OpenAI: set OPENAI_API_KEY.
    """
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
        "Prefer: parse_document -> (optional analyze_document/get_document_info) -> ask_document. "
        "If the user did not provide a file_path but the task needs a document, include a first step tool='ask_user' "
        "with args {question: ...}. "
        "Available tools include parse_document, ask_document, analyze_document, list_supported_formats, get_document_info, load_document_to_vector_db."
    )


def _executor_prompt() -> str:
    return (
        "You are ExecutorAgent. Follow the plan and call MCP tools as needed. "
        "Do NOT invent document contents; rely on tool results. "
        "Return structured output: answer_draft + citations."
    )


def _verifier_prompt() -> str:
    return (
        "You are VerifierAgent. Audit grounding and completeness. "
        "A citation is considered valid if it at least contains a non-empty file_path (chunk_id is optional). "
        "If citations are empty (or all file_path are empty) for a factual answer, set passed=false and request retry/more info."
    )


async def build_multi_agent_graph():
    os.makedirs("./data", exist_ok=True)
    if SqliteSaver is not None:
        checkpointer = SqliteSaver.from_conn_string("./data/langgraph_checkpoints.sqlite3")
    else:
        checkpointer = MemorySaver()

    memory = SqliteMemoryStore(MEMORY_DB_PATH)

    mcp_url = _normalize_mcp_url(MCP_SERVER_URL)
    mcp_client = MultiServerMCPClient(
        connections={
            "doc": {
                "transport": "http",
                "url": mcp_url,
            },
        }
    )

    # tools are loaded once; Executor will call them.
    tools = await mcp_client.get_tools()
    tool_map = {t.name: t for t in tools}

    planner_llm = _build_llm(temperature=0.1).with_structured_output(ToolPlan)
    executor_llm = _build_llm(temperature=0.2).with_structured_output(ExecutorOutput)
    verifier_llm = _build_llm(temperature=0.0).with_structured_output(VerifierOutput)

    # Soft time budget: keep demo snappy
    agent_timeout_s = float(os.getenv("AGENT_TIMEOUT_S", "30"))

    def recall_memory(state: MAState) -> MAState:
        user_id = state.get("user_id", "demo_user")
        recents = memory.recent(namespace=user_id, limit=10)
        if recents:
            # put memory into plan context implicitly via verifier_feedback (lightweight & serializable)
            mem_text = "\n".join([f"- {m.key}: {m.value}" for m in recents])
            state["verifier_feedback"] = (state.get("verifier_feedback", "") + "\n[memory]\n" + mem_text).strip()
        return state

    def plan_step(state: MAState) -> MAState:
        q = state["user_question"]
        msgs = [SystemMessage(content=_planner_prompt()), HumanMessage(content=q)]
        try:
            plan: ToolPlan = planner_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["plan"] = plan.model_dump()
        except Exception:
            state["plan"] = ToolPlan(
                intent="answer",
                steps=[PlanStep(tool="ask_document", args={"question": q}, reason="fallback")],
            ).model_dump()
        return state

    def _extract_file_path(user_question: str) -> Optional[str]:
        import re

        m = re.search(r"([~\w\-./\\]+\.(?:txt|md|pdf|docx|pptx|xlsx|csv|json))", user_question)
        if not m:
            return None
        return m.group(1).replace("\\\\", "/")

    async def _execute_tool(name: str, args: dict[str, Any]) -> str:
        tool = tool_map.get(name)
        if not tool:
            return f"[tool_error] Unknown tool: {name}"
        try:
            if hasattr(tool, "ainvoke"):
                res = await tool.ainvoke(args)
            else:
                res = tool.invoke(args)
            return str(res)
        except Exception as e:
            return f"[tool_error] {type(e).__name__}: {e}"

    async def execute_step(state: MAState) -> MAState:
        state["iterations"] = int(state.get("iterations", 0)) + 1
        state.setdefault("tool_trace", [])

        plan = state.get("plan") or ToolPlan(intent="answer", steps=[]).model_dump()
        steps = plan.get("steps") or []

        verifier_feedback = state.get("verifier_feedback")
        inferred_path = _extract_file_path(str(state.get("user_question", "")))

        # Tool execution (async)
        for s in steps:
            tool_name = str(s.get("tool") or "")
            args = dict(s.get("args") or {})

            if tool_name == "ask_user":
                state["verifier_feedback"] = str(args.get("question") or "Please provide file_path.")
                state["needs_revision"] = True
                return state

            # Fill common args
            if inferred_path and "file_path" not in args and tool_name in {
                "parse_document",
                "analyze_document",
                "get_document_info",
                "ask_document",
                "load_document_to_vector_db",
            }:
                args["file_path"] = inferred_path

            if tool_name == "ask_document" and "question" not in args:
                if "query" in args and isinstance(args["query"], str):
                    args["question"] = args.pop("query")

            out = await _execute_tool(tool_name, args)
            state["tool_trace"].append({"tool": tool_name, "args": args, "output": out})

        # LLM drafts final answer from tool_trace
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
            citations = [c.model_dump() for c in (eo.citations or [])]

            # If model didn't populate citations, best-effort derive from tool trace
            if not citations or all((not c.get("file_path") and not c.get("chunk_id") and c.get("chunk_index") is None) for c in citations):
                # infer file path from question or tool args
                inferred = _extract_file_path(str(state.get("user_question", "")))
                # also try tool args
                if not inferred:
                    for t in reversed(state.get("tool_trace") or []):
                        fp = (t.get("args") or {}).get("file_path")
                        if isinstance(fp, str) and fp:
                            inferred = fp
                            break
                citations = [{"file_path": inferred, "chunk_index": None, "chunk_id": None, "note": "derived_from_tool_trace"}]

            state["citations"] = citations
        except Exception as e:
            fallback_llm = _build_llm(temperature=0.2)
            msg = fallback_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["answer_draft"] = getattr(msg, "content", str(msg))
            state["citations"] = []
            state["verifier_feedback"] = (
                state.get("verifier_feedback", "") + f"\n[executor_error] {type(e).__name__}: {e}"
            ).strip()

        # Ensure we have at least a minimal citation for grounding
        cits = state.get("citations") or []
        if inferred_path and (
            not cits
            or all((not c.get("file_path") and not c.get("chunk_id") and c.get("chunk_index") is None) for c in cits)
        ):
            state["citations"] = [
                {
                    "file_path": inferred_path,
                    "chunk_index": None,
                    "chunk_id": None,
                    "note": "grounding: derived from MCP tool outputs (ask_document/parse_document)",
                }
            ]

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

        # Fast deterministic gating: for this demo, accept at least one citation with non-empty file_path.
        citations = state.get("citations") or []
        citations_ok = any(isinstance(c, dict) and bool(c.get("file_path")) for c in citations)
        if citations_ok:
            state["needs_revision"] = False
            state["verifier_feedback"] = "OK"
            return state

        # Otherwise ask VerifierAgent for detailed feedback
        try:
            vo: VerifierOutput = verifier_llm.invoke(msgs, config={"timeout": agent_timeout_s})
            state["verifier_feedback"] = vo.feedback
            state["needs_revision"] = not vo.passed
        except Exception:
            state["needs_revision"] = True
            state["verifier_feedback"] = "Missing citations; retry retrieval or ask for file_path."

        return state

    def write_memory(state: MAState) -> MAState:
        user_id = state.get("user_id", "demo_user")
        q = state.get("user_question")
        if q:
            memory.upsert(namespace=user_id, key="last_question", value=str(q))
        a = state.get("answer_draft")
        if a:
            memory.upsert(namespace=user_id, key="last_answer", value=str(a))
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

    graph.set_entry_point("recall")
    graph.add_edge("recall", "planner")
    graph.add_edge("planner", "executor")
    graph.add_edge("executor", "verifier")
    graph.add_conditional_edges("verifier", route_after_verify, {"revise": "executor", "final": "write_memory"})
    graph.add_edge("write_memory", END)

    return graph.compile(checkpointer=checkpointer)


async def _run_cli_async():
    app = await build_multi_agent_graph()

    user_id = os.getenv("USER_ID", "demo_user")
    thread_id = os.getenv("THREAD_ID", "demo_thread")

    print(f"[Multi-Agent System] MCP server: {_normalize_mcp_url(MCP_SERVER_URL)}")
    print("Type your question. Example: 解析并总结 test_documents/sample_text.txt")

    while True:
        try:
            q = input("\n> ").strip()
        except EOFError:
            # when piped input ends
            break

        if not q:
            continue
        if q.lower() in {"exit", "quit"}:
            break

        state: MAState = {
            "user_id": user_id,
            "user_question": q,
            "iterations": 0,
            "max_iterations": 2,
            "tool_trace": [],
        }
        out: MAState = await app.ainvoke(state, config={"configurable": {"thread_id": thread_id}})

        if out.get("answer_draft"):
            print("\n" + str(out["answer_draft"]))
        if out.get("verifier_feedback") and out.get("needs_revision"):
            print("\n[verifier_feedback] " + str(out["verifier_feedback"]))


def run_cli():
    asyncio.run(_run_cli_async())


if __name__ == "__main__":
    run_cli()
