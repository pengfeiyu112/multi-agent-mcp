# multi-agent-mcp

一个围绕 **MCP + LangGraph + Multi-Agent** 叙事主线构建的智能文档处理项目。

它将文档解析、分析、问答等能力通过 **MCP** 协议暴露为标准工具层，再基于 **LangGraph** 构建可恢复工作流，并引入 **Planner / Executor / Verifier** 多 Agent 协作机制与 SQLite 长期记忆，使项目从单纯的文档问答原型升级为更可运行、可验证、可展示的实用工具。

## Core Highlights

- **MCP-native tool layer**: document capabilities are exposed as MCP tools/resources/prompts
- **LangGraph workflow**: stateful and resumable execution with checkpoint support
- **Multi-agent loop**: Planner -> Executor -> Verifier
- **Grounding improvements**: citations, tool trace, verifier feedback, persisted run artifacts
- **Practical memory**: lightweight SQLite-backed long-term memory
- **Engineering hardening**: smoke tests, demo docs, structured logs, cleaned repo layout

## Project Structure

```text
.
├── README.md
├── LICENSE
├── Makefile
├── requirements.txt
├── .env.example
├── mcp_server.py
├── standard_mcp_client.py
├── mcp_client.py
├── fastmcp_client.py
├── agent_base.py
├── document_parser.py
├── image_document_parser.py
├── enhanced_vector_database.py
├── vector_database_adapter.py
├── universal_analyzer.py
├── agent_app/
├── docs/
├── examples/
├── tests/
└── scripts/
```

## Recommended Demo Path

### 1. Start MCP server
```bash
bash scripts/run_server.sh
```

### 2. Run the hardened multi-agent flow
```bash
bash scripts/run_multi_agent_demo.sh "请解析并总结 examples/test_documents/sample_text.txt"
```

### 3. Run smoke tests
```bash
bash scripts/smoke_test.sh
```

## Docs

- `docs/architecture.md`
- `docs/demo.md`
- `docs/evaluation.md`
- `docs/TROUBLESHOOTING.md`

## Notes

This public repo is intentionally curated for interview/review use:
- removed local caches, generated outputs, and editor history
- preserved source code, examples, tests, and key project docs
- emphasized architecture, observability, and demo readiness

## License

MIT
