# multi-agent-mcp

基于 **MCP (Model Context Protocol)**、**RAG** 和 **LangGraph** 的智能文档处理项目。

这个项目提供：
- 多格式文档解析（Word / Excel / PDF / PPT / Markdown / TXT / 图片 OCR）
- 基于向量检索的文档问答
- MCP Server / Client 交互
- LangGraph 驱动的多 Agent / 记忆能力实验

## Features

- **MCP 协议接口**：可作为标准 MCP 工具服务使用
- **RAG 文档问答**：检索增强生成，支持多文档语义问答
- **多格式解析**：结构化提取文本、表格、元数据
- **OCR 支持**：图片文档可走 Tesseract fallback
- **LangGraph 集成**：支持工作流编排与长期记忆扩展
- **可扩展架构**：解析、检索、问答模块拆分清晰

## Project Structure

```text
.
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
├── mcp_server.py
├── mcp_client.py
├── standard_mcp_client.py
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
└── tests/
```

## Quick Start

### 1. Install

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file if you want to enable LLM-backed answering:

```bash
DASHSCOPE_API_KEY=your_dashscope_api_key
# or
OPENAI_API_KEY=your_openai_api_key
```

### 3. Run the MCP server

```bash
python mcp_server.py
```

### 4. Run the client

```bash
python standard_mcp_client.py
```

## Example Inputs

Sample documents are provided in:

```text
examples/test_documents/
```

Example/tutorial code is provided in:

```text
examples/mcp-practice/
```

## Docs

Detailed documentation is in:

```text
docs/
```

Notable files:
- `docs/TROUBLESHOOTING.md`
- `docs/PROJECT_STRUCTURE_CN.md`
- `docs/CHANGELOG.md`
- `docs/USER_GUIDE.md`
- `docs/TECHNICAL_DOCS.md`

## Tests

Test scripts are in:

```text
tests/
```

You can run individual test files directly, for example:

```bash
python tests/test_multi_document_support.py
```

## Notes

This repository is cleaned for presentation and review:
- removed local caches and generated artifacts
- removed local editor/runtime history
- kept source code, examples, tests, and project docs

## License

MIT
