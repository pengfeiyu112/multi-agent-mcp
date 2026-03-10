# Demo Guide

## Recommended demo path

### Terminal 1: start MCP server
```bash
cd mcp-project-upgraded
bash scripts/run_server.sh
```

### Terminal 2: run the multi-agent path
```bash
cd mcp-project-upgraded
bash scripts/run_multi_agent_demo.sh "请解析并总结 test_documents/sample_text.txt"
```

## What to highlight during the demo

1. **MCP server is a standalone protocol layer**
   - tools can be reused by other clients / frameworks
2. **Planner builds an explicit plan**
   - not just a single opaque prompt
3. **Executor calls tools and preserves trace**
4. **Verifier checks grounding and can request revision**
5. **Artifacts are persisted**
   - inspect `artifacts/runs/*.json`
   - inspect `artifacts/logs/*.log`

## A good interview walkthrough

### Case 1: single-document summarization
Question:
```text
请解析并总结 test_documents/sample_text.txt
```
Expected behavior:
- planner proposes parsing/QA steps
- executor calls MCP tools
- citations include the referenced file
- run artifact is saved

### Case 2: document-specific factual QA
Question:
```text
test_documents/sample_word.docx 这个文档的核心结论是什么？
```
Expected behavior:
- system extracts the file path
- answer remains grounded in the file-level evidence
- verifier rejects unsupported claims if citations are missing

## Smoke test
```bash
bash scripts/smoke_test.sh
```

This validates small but critical correctness pieces:
- memory store behavior
- file path extraction
- citation derivation / merge helpers
