# Agent App (LangGraph + MCP)

This folder contains a minimal **LangGraph** agent that calls your **MCP document server** as tools.

## 1) Setup

```bash
cd mcp-project-upgraded
cp .env.example .env
# edit .env, set DASHSCOPE_API_KEY (or OPENAI_API_KEY)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Run MCP server

```bash
python3 mcp_server.py
```

Server runs on `http://127.0.0.1:8002` by default.

## 3) Run agents (CLI)

### Option A — Single-agent (baseline)

In another terminal:

```bash
python3 -m agent_app.langgraph_agent
```

### Option B — Multi-agent system (Planner → Executor → Verifier)

In another terminal:

```bash
python3 -m agent_app.multi_agent_system
```

Try:

- `解析文档 test_documents/sample_text.txt`
- `问答 test_documents/sample_text.txt 这个文档的结论是什么？`
- `向量库统计`

## Notes

- This implementation demonstrates:
  - MCP tool loading via `langchain-mcp-adapters`
  - LangGraph state + checkpointing
  - A simple persistent long-term memory store (SQLite)
