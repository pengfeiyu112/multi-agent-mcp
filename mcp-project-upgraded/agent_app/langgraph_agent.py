"""LangGraph-based agent that calls an MCP server for document tools.

This file is meant to be a runnable, minimal reference implementation:
- Connect to MCP server over HTTP
- Convert MCP tools into LangChain tools via langchain-mcp-adapters
- Build a LangGraph workflow with:
  - short-term state (messages)
  - checkpointing (so the graph is resumable)
  - long-term memory (SQLite KV)

Run:
  1) Start MCP server:   python mcp_server.py
  2) Run this agent:     python -m agent_app.langgraph_agent

Notes:
- Requires: langgraph, langchain, langchain-mcp-adapters
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Annotated, Any, Optional

from dotenv import load_dotenv

load_dotenv()

MCP_SERVER_HOST = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
MCP_SERVER_PORT = int(os.getenv("MCP_SERVER_PORT", "8002"))
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", f"http://{MCP_SERVER_HOST}:{MCP_SERVER_PORT}")
MEMORY_DB_PATH = os.getenv("MEMORY_DB_PATH", "./data/memory.sqlite3")


# ----- Long-term memory -----
from .memory_store import SqliteMemoryStore


# ----- LangChain / LangGraph -----
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph


# MCP adapters
from langchain_mcp_adapters.client import MCPClient
from langchain_mcp_adapters.tools import load_mcp_tools


# Model
from langchain_openai import ChatOpenAI


@dataclass
class AgentState:
    messages: list[BaseMessage]
    user_id: str


def _build_llm() -> ChatOpenAI:
    """OpenAI-compatible chat model.

    - For DashScope compatible-mode: set BASE_URL + DASHSCOPE_API_KEY in env.
    - For OpenAI: set OPENAI_API_KEY.
    """
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("BASE_URL")
    model = os.getenv("MODEL", "gpt-4o-mini")

    # langchain_openai uses OPENAI_API_KEY; DashScope compatible-mode often uses DASHSCOPE_API_KEY.
    # We'll map it if OPENAI_API_KEY is missing (but ignore placeholder values like "replace_me").
    dashscope_key = os.getenv("DASHSCOPE_API_KEY")
    if dashscope_key:
        dashscope_key = dashscope_key.strip().strip('"').strip("'")
    if dashscope_key in {"replace_me", "your_dashscope_api_key", ""}:
        dashscope_key = None

    if not os.getenv("OPENAI_API_KEY") and dashscope_key:
        os.environ["OPENAI_API_KEY"] = dashscope_key  # type: ignore[arg-type]

    kwargs: dict[str, Any] = {"model": model}
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)


def _system_prompt() -> str:
    return (
        "You are an agent that can analyze and answer questions about local documents. "
        "Use tools when needed. Always cite the file paths you used. "
        "If you don't have enough context, ask for the document path first."
    )


def build_graph():
    llm = _build_llm()
    memory = SqliteMemoryStore(MEMORY_DB_PATH)

    # checkpointing: resumable executions keyed by thread_id
    os.makedirs("./data", exist_ok=True)
    checkpointer = SqliteSaver.from_conn_string("./data/langgraph_checkpoints.sqlite3")

    # connect MCP tools
    mcp_client = MCPClient(MCP_SERVER_URL)
    tools = load_mcp_tools(mcp_client)

    # We'll implement a simple ReAct-style loop by letting the model choose tools.
    # LangGraph node calls LLM with tools bound; if tool call happens, execute then continue.
    llm_with_tools = llm.bind_tools(tools)

    def recall_memory(state: AgentState) -> AgentState:
        # naive: attach recent memory as system context
        recents = memory.recent(namespace=state.user_id, limit=10)
        if recents:
            mem_text = "\n".join([f"- {m.key}: {m.value}" for m in recents])
            state.messages = [
                SystemMessage(content=_system_prompt() + "\n\nKnown user memory:\n" + mem_text)
            ] + state.messages
        else:
            state.messages = [SystemMessage(content=_system_prompt())] + state.messages
        return state

    def agent_step(state: AgentState) -> AgentState:
        msg = llm_with_tools.invoke(state.messages)
        state.messages.append(msg)
        return state

    def tool_step(state: AgentState) -> AgentState:
        # Execute tool calls from the last assistant message
        last = state.messages[-1]
        tool_calls = getattr(last, "tool_calls", None) or []
        if not tool_calls:
            return state

        # Tools are LangChain tools; easiest: use the MCP tool executor via client.
        # The adapters expose tools with .invoke.
        for call in tool_calls:
            name = call.get("name")
            args = call.get("args") or {}
            tool = next((t for t in tools if t.name == name), None)
            if not tool:
                state.messages.append(
                    SystemMessage(content=f"[tool_error] Unknown tool: {name}")
                )
                continue
            try:
                result = tool.invoke(args)
            except Exception as e:
                result = f"[tool_error] {type(e).__name__}: {e}"
            # tool result is sent back as ToolMessage automatically by LC when using tool executor.
            # Here we just append a system message (simple + robust).
            state.messages.append(SystemMessage(content=f"[tool_result:{name}]\n{result}"))

        return state

    def should_continue(state: AgentState) -> str:
        last = state.messages[-1]
        tool_calls = getattr(last, "tool_calls", None) or []
        return "tools" if tool_calls else "final"

    def write_memory(state: AgentState) -> AgentState:
        # Simple heuristic: persist the latest user question as a memory trace.
        # You can improve this with an LLM-based memory extractor.
        last_user = None
        for m in reversed(state.messages):
            if isinstance(m, HumanMessage):
                last_user = m
                break
        if last_user:
            memory.upsert(namespace=state.user_id, key=f"last_question", value=last_user.content)
        return state

    graph = StateGraph(AgentState)
    graph.add_node("recall", recall_memory)
    graph.add_node("agent", agent_step)
    graph.add_node("tools", tool_step)
    graph.add_node("write_memory", write_memory)

    graph.set_entry_point("recall")
    graph.add_edge("recall", "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "final": "write_memory"})
    graph.add_edge("tools", "agent")
    graph.add_edge("write_memory", END)

    return graph.compile(checkpointer=checkpointer)


def run_cli():
    app = build_graph()

    user_id = os.getenv("USER_ID", "demo_user")
    thread_id = os.getenv("THREAD_ID", "demo_thread")

    print(f"[LangGraph Agent] MCP server: {MCP_SERVER_URL}")
    print("Type your question. Example: 解析文档 test_documents/sample_text.txt")
    while True:
        q = input("\n> ").strip()
        if not q:
            continue
        if q.lower() in {"exit", "quit"}:
            break

        state = AgentState(messages=[HumanMessage(content=q)], user_id=user_id)
        out = app.invoke(state, config={"configurable": {"thread_id": thread_id}})

        # Print last assistant message
        last = out.messages[-1]
        print("\n" + getattr(last, "content", str(last)))


if __name__ == "__main__":
    run_cli()
