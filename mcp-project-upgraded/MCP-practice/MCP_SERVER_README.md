# MCP Research Server 使用指南

## 🎯 什么是MCP服务器？

MCP (Model Context Protocol) 服务器就像一个**工具租赁店**：
- 你创建各种有用的工具（函数）
- 任何AI都可以来"租用"这些工具
- AI可以调用你的工具来完成复杂任务

## 🆚 MCP vs 普通聊天机器人

| 特性 | 普通聊天机器人 | MCP服务器 |
|------|----------------|-----------|
| 使用范围 | 只能自己用 | 任何AI都能用 |
| 工具共享 | 不能共享 | 可以共享给其他开发者 |
| 标准化 | 自定义格式 | 统一的MCP标准 |
| 扩展性 | 有限 | 高度可扩展 |

## 🔧 代码结构解析

### 1. 服务器初始化
```python
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("research")
```
**作用：** 创建一个名为"research"的MCP服务器

### 2. 工具装饰器
```python
@mcp.tool()
def search_papers(topic: str, max_results: int = 5) -> List[str]:
```
**作用：** 
- `@mcp.tool()` 把普通函数变成MCP工具
- 自动生成工具文档和参数说明
- 让其他AI可以发现和使用这个工具

### 3. 服务器启动
```python
mcp.run(transport='stdio')
```
**作用：** 启动服务器，使用标准输入输出进行通信

## 🚀 如何使用

### 安装依赖
```bash
pip install fastmcp arxiv
```

### 启动服务器
```bash
python research_server.py
```

### 在其他AI中使用
1. 配置MCP客户端连接到这个服务器
2. AI就可以调用 `search_papers` 和 `extract_info` 工具了

## 🛠️ 可用工具

### search_papers
- **功能：** 搜索arXiv论文
- **参数：** 
  - `topic` (必需): 搜索主题
  - `max_results` (可选): 最大结果数，默认5
- **返回：** 论文ID列表

### extract_info  
- **功能：** 根据论文ID获取详细信息
- **参数：** 
  - `paper_id` (必需): 论文ID
- **返回：** 论文详细信息的JSON字符串

## 📁 文件结构
```
MCP-practice/
├── research_server.py     # MCP服务器主文件
├── arxiv_chatbot.py      # 普通聊天机器人版本
├── requirements.txt      # 依赖列表
└── papers/              # 论文数据存储目录
    └── topic_name/
        └── papers_info.json
```

## 🔍 调试技巧

1. **查看日志：** 服务器会打印工具调用信息
2. **测试工具：** 可以直接调用函数测试功能
3. **检查文件：** 查看papers目录下的JSON文件

## 🌟 扩展建议

你可以添加更多工具：
- 论文下载工具
- 论文摘要生成工具  
- 引用格式转换工具
- 论文相似度分析工具

只需要添加 `@mcp.tool()` 装饰器即可！