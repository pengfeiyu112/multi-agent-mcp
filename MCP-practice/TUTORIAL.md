# MCP 增强聊天机器人实用教程

## 快速开始

### 1. 环境准备

#### 安装 Python 依赖
```bash
pip install anthropic python-dotenv mcp
```

#### 安装系统依赖
```bash
# 安装 Node.js (用于 npx)
# Windows: 从 nodejs.org 下载安装
# macOS: brew install node
# Linux: sudo apt install nodejs npm

# 安装 uv (Python 包管理器)
# Windows: pip install uv
# macOS: brew install uv
# Linux: curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 配置设置

#### 创建 .env 文件
```bash
# 在 MCP-practice 目录下创建 .env 文件
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

#### 验证配置文件
确保 `server_config.json` 存在并包含正确配置：
```json
{
    "mcpServers": {
        "filesystem": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", "."]
        },
        "research": {
            "command": "uv",
            "args": ["run", "research_server.py"]
        },
        "fetch": {
            "command": "uvx",
            "args": ["mcp-server-fetch"]
        }
    }
}
```

### 3. 运行聊天机器人

```bash
cd MCP-practice
python mcp_chatbot_enhanced.py
```

## 实际使用示例

### 示例 1：文件系统操作

**用户输入：**
```
请帮我创建一个名为 "project_notes.txt" 的文件，内容是今天的项目进展
```

**系统响应：**
```
Connected to filesystem with tools: ['read_file', 'write_file', 'create_directory', 'list_directory']
Connected to research with tools: ['search_arxiv', 'get_paper_details']
Connected to fetch with tools: ['fetch_url', 'fetch_json']

我来帮您创建项目笔记文件。

Calling tool write_file with args {'path': 'project_notes.txt', 'content': '项目进展记录 - 2025年8月23日\n\n今日完成：\n- MCP 聊天机器人架构升级\n- 多服务器支持实现\n- 配置文件系统集成\n\n下一步计划：\n- 测试所有服务器连接\n- 优化错误处理机制\n- 编写详细文档'}

文件已成功创建！我为您创建了一个包含今日项目进展的笔记文件。
```

### 示例 2：研究论文搜索

**用户输入：**
```
搜索关于"大语言模型"的最新论文，并将结果保存到文件中
```

**系统响应：**
```
Calling tool search_arxiv with args {'query': '大语言模型 OR large language model', 'max_results': 5}

找到了5篇相关论文，现在将结果保存到文件中...

Calling tool write_file with args {'path': 'llm_research_results.txt', 'content': '大语言模型研究论文汇总\n生成时间：2025-08-23\n\n1. [论文标题1]\n   作者：...\n   摘要：...\n\n2. [论文标题2]\n   ...'}

已将搜索结果保存到 llm_research_results.txt 文件中。
```

### 示例 3：网络数据获取与分析

**用户输入：**
```
从 https://api.github.com/repos/microsoft/vscode/releases/latest 获取数据，分析最新版本信息并保存报告
```

**系统响应：**
```
Calling tool fetch_json with args {'url': 'https://api.github.com/repos/microsoft/vscode/releases/latest'}

获取到最新版本数据，正在分析...

Calling tool write_file with args {'path': 'vscode_version_report.txt', 'content': 'VS Code 最新版本分析报告\n\n版本号：v1.92.0\n发布日期：2024-08-01\n主要更新：...\n下载统计：...'}

已完成 VS Code 版本分析并保存到报告文件中。
```

## 高级使用技巧

### 1. 组合多个工具

**复杂查询示例：**
```
请搜索机器学习相关论文，选择最相关的3篇，获取详细信息，然后创建一个研究报告目录结构
```

这个查询会依次使用：
1. `search_arxiv` - 搜索论文
2. `get_paper_details` - 获取详细信息
3. `create_directory` - 创建目录结构
4. `write_file` - 生成报告文件

### 2. 文件管理工作流

```
帮我整理当前目录，创建以下文件夹：docs, src, tests，然后将所有 .py 文件移动到 src 文件夹
```

### 3. 数据收集与分析

```
从多个技术博客获取最新的 AI 新闻，汇总成一份周报
```

## 故障排除

### 常见问题及解决方案

#### 1. 服务器连接失败

**错误信息：**
```
Failed to connect to filesystem: [Errno 2] No such file or directory: 'npx'
```

**解决方案：**
```bash
# 安装 Node.js
# Windows: 下载 nodejs.org 安装包
# macOS: brew install node
# Linux: sudo apt install nodejs npm

# 验证安装
npx --version
```

#### 2. UV 命令未找到

**错误信息：**
```
Failed to connect to research: [Errno 2] No such file or directory: 'uv'
```

**解决方案：**
```bash
# 安装 uv
pip install uv

# 或使用官方安装脚本
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### 3. API 密钥错误

**错误信息：**
```
Error: Invalid API key
```

**解决方案：**
1. 检查 `.env` 文件是否存在
2. 验证 API 密钥格式正确
3. 确保环境变量正确加载

#### 4. 工具调用失败

**错误信息：**
```
Tool 'search_arxiv' not found
```

**解决方案：**
1. 检查 `research_server.py` 是否存在
2. 验证服务器配置正确
3. 重启聊天机器人

### 调试模式

启用详细日志：
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 自定义配置

### 添加新服务器

1. **创建自定义服务器配置：**
```json
{
    "mcpServers": {
        "custom_server": {
            "command": "python",
            "args": ["my_custom_server.py"],
            "env": {
                "CUSTOM_API_KEY": "your_key_here"
            }
        }
    }
}
```

2. **实现自定义服务器：**
```python
# my_custom_server.py
from mcp.server import Server
from mcp.types import Tool

server = Server("custom-server")

@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="custom_tool",
            description="My custom tool",
            inputSchema={
                "type": "object",
                "properties": {
                    "input": {"type": "string"}
                }
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "custom_tool":
        return f"Processed: {arguments.get('input', '')}"
```

### 环境变量配置

```bash
# .env 文件示例
ANTHROPIC_API_KEY=your_key
CUSTOM_API_KEY=another_key
DEBUG_MODE=true
MAX_TOKENS=4096
```

## 性能优化建议

### 1. 连接池管理
- 保持长连接
- 避免频繁重连
- 使用连接池

### 2. 缓存策略
- 缓存常用查询结果
- 实现智能缓存失效
- 减少重复 API 调用

### 3. 并发处理
- 并行处理多个工具调用
- 异步 I/O 优化
- 合理的超时设置

## 最佳实践

1. **错误处理**：始终包含 try-catch 块
2. **资源清理**：使用 finally 块确保清理
3. **配置管理**：将敏感信息放在环境变量中
4. **日志记录**：记录关键操作和错误
5. **测试**：编写单元测试和集成测试

这个教程提供了从基础设置到高级使用的完整指南，帮助用户充分利用 MCP 增强聊天机器人的功能。