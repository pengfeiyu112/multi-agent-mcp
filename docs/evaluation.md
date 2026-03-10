# Evaluation Notes

## What was improved in this hardening pass

### 1. From script-like behavior to tool-like behavior
- added structured logging
- added persisted execution artifacts
- defined a preferred runtime path (`mcp_server.py` + `agent_app.multi_agent_system`)
- added a lightweight test entry (`make test` / `scripts/smoke_test.sh`)

### 2. Multi-agent story became more defensible
- `Planner -> Executor -> Verifier` remains the core chain
- verifier now checks both citations and ignored tool errors
- citation fallback is derived from `tool_trace`, not only from model output

### 3. Long-term memory became more practical
- richer schema: `value_type`, `source`
- support for scoped `recent()` and keyword `search()`
- write policy focused on compact reusable state instead of full transcript dumping

### 4. Batch ingestion bug was fixed
The previous batch parse flow attempted vector loading using fields that were never stored in the batch result payload. The flow now persists the required file/content metadata before vector insertion.

## Remaining trade-offs

This project is now much stronger as an interview repo, but it is still intentionally lightweight:
- no CI/CD pipeline yet
- no formal benchmark harness
- no Docker deployment path
- OCR quality still depends on local environment and upstream libraries
- retrieval quality depends on configured embedding provider / fallback path

## Suggested interview framing

Avoid claiming "fully productionized multi-agent platform".
A more accurate and stronger framing is:

> I upgraded a document QA prototype into an MCP-native, LangGraph-orchestrated multi-agent system with persistent memory, execution tracing, and verifier-based grounding checks.

That framing is both ambitious and true to the code.
