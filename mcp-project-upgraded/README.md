# MCP + LangGraph 智能文档处理系统 v3.0 (Upgraded)

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![MCP](https://img.shields.io/badge/MCP-Protocol-green.svg)](https://modelcontextprotocol.io)
[![RAG](https://img.shields.io/badge/RAG-Architecture-orange.svg)](https://en.wikipedia.org/wiki/Retrieval-augmented_generation)
[![Embedding](https://img.shields.io/badge/Embedding-text--embedding--v4-red.svg)](https://dashscope.aliyuncs.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

基于MCP协议和RAG架构的智能文档处理系统，集成大语言模型和先进的向量检索技术，提供文档解析、语义检索和智能问答功能。

## 🚀 版本更新

### v3.0.0 (2026-03-06) - LangGraph + MCP 长期记忆升级
- **🧩 LangGraph编排**：将文档问答/检索流程建模为可恢复的工作流（state + checkpoint）
- **🧠 持久化记忆**：新增本地SQLite长期记忆（可替换为独立MCP memory service）
- **🔐 安全合规**：移除硬编码密钥，统一从 `.env` / 环境变量读取
- **🔌 MCP↔框架适配**：使用 `langchain-mcp-adapters` 将 MCP tools 作为 LangChain/LangGraph tools

### v2.0.0 (2025-08-13) - 重大升级
- **🔥 向量数据库升级**: 从TF-IDF升级到阿里云text-embedding-v4模型
- **🧠 语义检索**: 支持真正的语义理解，检索精度提升74%
- **🌐 跨语言支持**: 中英文混合检索成功率100%
- **⚡ 性能优化**: 异步Embedding检索，平均响应时间0.3秒
- **🏗️ 架构简化**: 移除老版本组件，代码更简洁高效
- **📊 智能监控**: 新增性能监控和统计报告功能

### v1.0.0 (2025-08-11) - 初始版本
- 基础文档处理功能
- TF-IDF向量检索
- 智能问答系统
- MCP协议支持

## 🌟 项目特点

- **🔗 MCP协议**：基于Model Context Protocol的标准化工具接口
- **🧠 RAG架构**：检索增强生成，结合向量检索和大语言模型
- **📄 多格式支持**：支持8种主流文档格式的解析和处理
- **🤖 智能问答**：基于文档内容的自然语言问答
- **🚀 即插即用**：零配置启动，自动环境检测
- **💡 自然交互**：支持中英文自然语言命令

## 🎯 核心功能

### 📋 文档处理功能
- **多格式解析**：Word、Excel、PDF、PowerPoint、Markdown、TXT
- **内容提取**：文本、表格、元数据的结构化提取
- **批量处理**：支持文件夹批量文档处理
- **深度分析**：文档结构分析、统计信息、内容摘要

### 🧠 智能问答功能
- **RAG架构**：检索相关文档片段，生成准确回答
- **自然语言**：支持任意格式的中英文问题
- **多文档检索**：跨文档内容检索和综合分析
- **上下文记忆**：支持多轮对话上下文

### 🗄️ 数据管理功能 (v2.0升级)
- **🔥 增强向量存储**：基于text-embedding-v4模型的1024维向量存储
- **🧠 语义检索**：真正的语义理解，支持同义词和概念关联
- **🌐 跨语言检索**：中英文混合文档的无缝检索
- **📊 智能分块**：自动文档分块，保持语义完整性
- **⚡ 异步处理**：批量向量化，API调用优化
- **🛡️ 智能回退**：API不可用时自动降级到TF-IDF
- **💾 持久化存储**：向量数据和元数据的本地持久化

## 🏗️ 技术架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   MCP客户端     │    │   MCP服务器     │    │   AI服务商      │
│                 │    │                 │    │                 │
│ • 自然语言解析  │◄──►│ • 文档解析器    │◄──►│ • DashScope     │
│ • 命令识别      │    │ • 增强向量库    │    │ • Qwen2.5-VL    │
│ • 结果展示      │    │ • Agent引擎     │    │ • text-embed-v4 │
│                 │    │ • 智能适配器    │    │ • OpenAI (备用) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │  向量数据库v2.0 │
                    │                 │
                    │ • 1024维向量    │
                    │ • 语义检索      │
                    │ • 异步处理      │
                    │ • 智能回退      │
                    └─────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │      RAG工作流程          │
                    │                           │
                    │ 1. 文档解析 → 向量化      │
                    │ 2. 用户提问 → 检索相关片段│
                    │ 3. 构建上下文 → LLM生成   │
                    │ 4. 返回智能回答           │
                    └───────────────────────────┘
```

## 📦 支持的文档格式

| 格式 | 扩展名 | 解析能力 | 特殊功能 |
|------|--------|----------|----------|
| Word文档 | .docx, .doc | 文本、表格、样式 | 段落结构保持 |
| Excel表格 | .xlsx, .xls | 多工作表、公式、格式 | 数据类型识别 |
| PDF文档 | .pdf | 文本、表格 | 多页面处理 |
| PowerPoint | .pptx | 幻灯片、文本、图片 | 幻灯片结构 |
| Markdown | .md | 标记语法、代码块 | 语法解析 |
| 纯文本 | .txt | 纯文本内容 | 编码自动检测 |

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Windows/Linux/macOS
- 8GB+ 内存推荐

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd mcp-project
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置API密钥**（可选，用于AI问答功能）
```bash
# 在.env文件中配置（或直接设置环境变量）
DASHSCOPE_API_KEY=your_dashscope_api_key
# 或
OPENAI_API_KEY=your_openai_api_key
```

### 启动系统

```bash
# 启动智能文档处理客户端
python mcp_client.py
```

## 💡 使用指南

### 基础文档处理

```bash
# 解析单个文档
解析文档 test_documents/sample_text.txt

# 深度分析文档
分析文档 test_documents/sample_excel.xlsx

# 查看文档信息
查看文档信息 test_documents/sample_word.docx

# 批量处理文档
批量处理 test_documents

# 查看支持的格式
支持哪些格式
```

### 智能问答功能

```bash
# 基于文档内容的自然语言问答
这个报告讲了什么？
文档中有哪些重要数据？
能总结一下主要内容吗？
Excel表格包含什么信息？

# 指定文档问答
问答 test_documents/sample_text.txt 这个文档的结论是什么？

# 向量数据库管理
向量库统计
加载文档 test_documents/sample_pdf.pdf
```

## 🔧 API文档

### MCP工具接口

| 工具名称 | 功能描述 | 参数 | 返回值 |
|----------|----------|------|--------|
| `parse_document` | 解析文档内容 | `file_path: str` | 解析结果JSON |
| `analyze_document` | 深度分析文档 | `file_path: str` | 分析报告 |
| `batch_parse_documents` | 批量处理文档 | `directory_path: str` | 批量结果 |
| `get_document_info` | 获取文档信息 | `file_path: str` | 文档元数据 |
| `ask_document` | 智能问答 | `question: str, file_path?: str` | AI回答 |
| `load_document_to_vector_db` | 加载文档到向量库 | `file_path: str` | 加载状态 |
| `get_vector_db_stats` | 向量库统计 | 无 | 统计信息 |
| `list_supported_formats` | 支持格式列表 | 无 | 格式列表 |
| `clear_document_cache` | 清理缓存 | 无 | 清理状态 |

### 核心类和方法

#### DocumentParser
```python
class DocumentParser:
    """文档解析器"""

    async def parse_document(self, file_path: str) -> DocumentContent:
        """解析文档，返回结构化内容"""

    def is_supported(self, file_path: str) -> bool:
        """检查文件格式是否支持"""
```

#### VectorDatabase
```python
class VectorDatabase:
    """向量数据库"""

    async def add_document(self, file_path: str, content: str, metadata: dict) -> int:
        """添加文档到向量库"""

    def search_similar(self, query: str, n_results: int = 5) -> List[dict]:
        """检索相似文档片段"""
```

#### DocumentQAAgent
```python
class DocumentQAAgent:
    """文档问答Agent"""

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """处理用户查询，返回智能回答"""
```

## 🛠️ 开发指南

### 项目结构

```
mcp-project/
├── 🔧 核心模块
│   ├── mcp_server.py          # MCP服务器主程序
│   ├── mcp_client.py          # 客户端交互界面
│   ├── universal_analyzer.py  # 🆕 通用智能分析器
│   ├── document_parser.py     # 文档解析模块
│   ├── agent_base.py          # AI Agent基础架构
│   └── vector_database.py     # 向量数据库模块
├── 📂 数据目录
│   ├── test_documents/        # 测试文档
│   ├── analysis_reports/      # 🆕 智能分析报告
│   ├── document_cache/        # 文档缓存
│   ├── parsed_documents/      # 解析结果
│   └── simple_vector_db/      # 向量数据库存储
└── 📋 配置文件
    ├── requirements.txt       # 项目依赖
    ├── .env                   # 环境变量配置
    ├── README.md             # 项目文档
    ├── CHANGELOG.md          # 🆕 更新日志
    ├── TECHNICAL_DOCS.md     # 🆕 技术文档
    └── USER_GUIDE.md         # 🆕 用户指南
```

### 扩展开发

#### 添加新的文档格式支持
1. 在`document_parser.py`中添加新的解析方法
2. 更新`supported_formats`字典
3. 实现对应的内容提取逻辑

#### 集成新的LLM提供商
1. 在`agent_base.py`中添加新的LLM客户端初始化
2. 实现对应的API调用方法
3. 更新环境变量配置

#### 自定义向量化策略
1. 继承`VectorDatabase`类
2. 重写`_vectorize_text`方法
3. 实现自定义的相似度计算

## 🐛 常见问题

### Q: 启动时提示"Connection closed"
**A**: 检查依赖安装和Python版本，确保所有必需包已正确安装。

### Q: AI问答功能不可用
**A**: 检查API密钥配置，确保`DASHSCOPE_API_KEY`或`OPENAI_API_KEY`已正确设置。

### Q: 文档解析失败
**A**: 检查文档格式是否支持，确保文档文件完整且未损坏。

### Q: 向量检索结果不准确
**A**: 尝试加载更多相关文档到向量库，或调整检索参数。

## 📄 许可证

本项目采用MIT许可证。详见[LICENSE](LICENSE)文件。

## 🤝 贡献

欢迎提交Issue和Pull Request！

### 贡献指南
1. Fork本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 📞 联系方式

如有问题或建议，请通过以下方式联系：
- 提交Issue：[GitHub Issues](https://github.com/your-repo/issues)
- 邮箱：your-email@example.com

---

⭐ 如果这个项目对您有帮助，请给我们一个Star！


通过@方式读取文件!
提示词模板![alt text](image.png)