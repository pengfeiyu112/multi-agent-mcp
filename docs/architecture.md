# Architecture

## 1. System layers

### MCP protocol layer
`mcp_server.py` exposes document capabilities as protocol-native MCP tools, resources, and prompts:
- `parse_document`
- `get_document_info`
- `analyze_document`
- `ask_document`
- `load_document_to_vector_db`
- `get_vector_db_stats`
- batch tools / resources / prompt templates

This keeps document capabilities reusable by both custom clients and agent frameworks.

### Retrieval layer
- `document_parser.py`: structured parsing for Word / Excel / PDF / PPT / Markdown / TXT / image OCR
- `enhanced_vector_database.py`: embedding-based chunk store
- `vector_database_adapter.py`: compatibility layer over the enhanced vector store
- `agent_base.py`: RAG-style QA flow over retrieved chunks

### Agent orchestration layer
- `agent_app/langgraph_agent.py`: lightweight single-agent LangGraph workflow
- `agent_app/multi_agent_system.py`: production-demo path with `Planner -> Executor -> Verifier`
- `agent_app/memory_store.py`: SQLite-backed long-term memory

### Observability layer
- `agent_app/observability.py`: structured logs + persisted run artifacts
- `artifacts/runs/*.json`: execution traces for inspection / interview demo
- `artifacts/logs/*.log`: role/tool execution logs

## 2. Multi-agent workflow

```text
User Question
   |
   v
Recall Memory  ---> relevant user state/document memory
   |
   v
PlannerAgent  ---> produces tool plan
   |
   v
ExecutorAgent ---> calls MCP tools, drafts answer, derives citations
   |
   v
VerifierAgent ---> checks grounding/tool consistency
   |                |
   | pass           | fail
   v                v
Write Memory     Executor revision
   |
   v
Persist Artifact
```

## 3. Grounding strategy

The project intentionally uses layered grounding instead of relying on LLM output alone:
1. retrieve document evidence through MCP tools / vector DB
2. preserve `tool_trace`
3. derive fallback citations from tool args/output when model citations are weak
4. verifier rejects unsupported factual answers
5. persist run artifact for post-hoc inspection

## 4. Memory strategy

The memory store does **not** dump full transcripts back into context.
It keeps only compact, reusable state such as:
- `last_question`
- `last_answer_summary`
- `active_document`

This makes the memory layer practical and auditable.

## 5. Why this is more than a demo

This repo is meant to show a progression from a document QA prototype into a more tool-like system:
- standardized protocol surface (MCP)
- resumable orchestration (LangGraph)
- role separation (Planner / Executor / Verifier)
- persistent memory
- logging and run artifacts
- smoke tests for critical helper logic
