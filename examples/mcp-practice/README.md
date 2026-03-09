# MCP 实践项目集合

这个项目包含了多个基于 Model Context Protocol (MCP) 的聊天机器人实现，展示了从基础到高级的 MCP 应用场景。

## 项目概述

### 🚀 MCP 增强聊天机器人 (推荐)
- **文件**: `mcp_chatbot_enhanced.py`
- **特性**: 多服务器支持、配置文件驱动、智能工具路由
- **适用**: 生产环境、复杂集成场景

### 📚 ArXiv 研究聊天机器人
- **文件**: `arxiv_chatbot.py`
- **特性**: 专门用于学术论文搜索和管理
- **适用**: 学术研究、论文收集

### 🔧 基础 MCP 聊天机器人
- **文件**: `mcp_chatbot.py`
- **特性**: 单服务器连接、简单直接
- **适用**: 学习 MCP 基础概念

## 核心功能特性

### MCP 增强版功能
- 🔗 **多服务器集成**: 同时连接文件系统、研究、网络获取服务器
- ⚙️ **配置驱动**: JSON 配置文件管理服务器连接
- 🎯 **智能路由**: 自动将工具调用路由到正确的服务器
- 🛡️ **资源管理**: 使用 AsyncExitStack 进行高级资源管理
- 📁 **文件操作**: 读写文件、创建目录、列出文件
- 🔍 **学术搜索**: arXiv 论文搜索和详细信息获取
- 🌐 **网络获取**: HTTP 请求、JSON 数据获取

### 传统功能
- 🔍 根据主题搜索 arXiv 论文
- 📄 提取特定论文的详细信息
- 💾 本地存储论文信息（JSON格式）
- 🤖 智能对话界面

## 环境设置

### 1. 创建 Anaconda 虚拟环境

```bash
# 创建虚拟环境
conda create -n arxiv-chatbot python=3.10 -y

# 激活环境
conda activate arxiv-chatbot
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

在项目根目录创建 `.env` 文件，添加你的 Anthropic API 密钥：

```
ANTHROPIC_API_KEY=your_api_key_here
```

## 使用方法

1. 激活虚拟环境：
   ```bash
   conda activate arxiv-chatbot
   ```

2. 运行聊天机器人：
   ```bash
   python arxiv_chatbot.py
   ```

3. 开始对话！你可以：
   - 搜索论文：`搜索关于机器学习的论文`
   - 获取论文信息：`告诉我论文 1234.5678 的详细信息`
   - 输入 `quit` 退出程序

## 快速开始

### 推荐：使用增强版聊天机器人

1. **环境准备**：
   ```bash
   pip install anthropic python-dotenv mcp
   # 安装 Node.js (用于 npx)
   # 安装 uv (Python 包管理器)
   ```

2. **配置设置**：
   ```bash
   # 创建 .env 文件
   echo "ANTHROPIC_API_KEY=your_api_key_here" > .env
   ```

3. **运行增强版**：
   ```bash
   python mcp_chatbot_enhanced.py
   ```

### 使用基础版本

如果你想学习 MCP 基础概念，可以从简单版本开始：
```bash
python mcp_chatbot.py  # 基础版
python arxiv_chatbot.py  # ArXiv 专用版
```

## 项目结构

```
MCP-practice/
├── mcp_chatbot_enhanced.py     # 🚀 增强版聊天机器人（推荐）
├── mcp_chatbot.py             # 🔧 基础版聊天机器人
├── arxiv_chatbot.py           # 📚 ArXiv 专用聊天机器人
├── research_server.py         # 🔬 研究服务器实现
├── server_config.json         # ⚙️ 服务器配置文件
├── requirements.txt           # 📦 依赖包列表
├── .env                      # 🔐 环境变量配置
├── README.md                 # 📖 项目说明
├── MCP_ENHANCED_CHATBOT_README.md  # 📋 增强版详细说明
├── VERSION_COMPARISON.md      # 🔄 版本对比文档
├── TUTORIAL.md               # 📚 实用教程
├── MCP_CHATBOT_README.md     # 📄 基础版说明
├── MCP_SERVER_README.md      # 🔧 服务器说明
└── papers/                   # 📁 论文信息存储目录（自动创建）
    └── topic_name/
        └── papers_info.json
```

## 文档指南

- **[增强版详细说明](MCP_ENHANCED_CHATBOT_README.md)** - 深入了解增强版架构和功能
- **[版本对比](VERSION_COMPARISON.md)** - 了解不同版本的差异和选择建议
- **[实用教程](TUTORIAL.md)** - 从入门到高级的完整使用指南
- **[基础版说明](MCP_CHATBOT_README.md)** - 基础版本的使用说明
- **[服务器说明](MCP_SERVER_README.md)** - MCP 服务器实现详解

## 使用场景示例

### 文件管理 + 研究
```
用户：搜索机器学习论文，并将结果保存到文件中
系统：使用研究服务器搜索 → 使用文件系统服务器保存
```

### 网络数据 + 分析
```
用户：从GitHub API获取项目信息，分析并生成报告
系统：使用网络服务器获取 → 使用研究服务器分析 → 使用文件系统保存
```

### 多工具协作
```
用户：创建项目目录结构，下载相关文档，整理成知识库
系统：文件系统 + 网络获取 + 研究分析的完美结合
```

## 注意事项

- 确保你有有效的 Anthropic API 密钥
- 增强版需要安装 Node.js 和 uv
- 论文信息会自动保存在 `papers/` 目录下
- 配置文件支持自定义服务器添加
- 建议在生产环境使用增强版