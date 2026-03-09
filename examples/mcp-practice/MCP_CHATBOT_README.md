# MCP聊天机器人详细教程

## 概述
这个教程展示了如何构建一个基于MCP (Model Context Protocol) 的聊天机器人，它可以通过MCP服务器调用各种工具来增强AI的能力。

## 文件结构
```
MCP-practice/
├── mcp_chatbot.py          # MCP聊天机器人客户端
├── research_server.py      # MCP研究工具服务器
├── .env                    # 环境变量配置
└── MCP_CHATBOT_README.md   # 本说明文档
```

## 核心概念详解

### 1. MCP架构
MCP采用客户端-服务器架构：
- **客户端 (mcp_chatbot.py)**: 处理用户交互，调用AI模型
- **服务器 (research_server.py)**: 提供具体的工具功能

### 2. 关键组件分析

#### MCP_ChatBot类
```python
class MCP_ChatBot:
    def __init__(self):
        self.session: ClientSession = None      # MCP会话对象
        self.anthropic = Anthropic()           # AI模型客户端
        self.available_tools: List[dict] = []  # 可用工具列表
```

**详细说明：**
- `session`: 与MCP服务器的连接会话
- `anthropic`: Claude AI模型的客户端
- `available_tools`: 从服务器获取的工具定义

#### 连接服务器方法
```python
async def connect_to_server_and_run(self):
    # 1. 创建服务器参数
    server_params = StdioServerParameters(
        command="python",                    # 执行命令
        args=["research_server.py"],        # 命令参数
        env=None,                           # 环境变量
    )
    
    # 2. 建立连接
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            self.session = session
            
            # 3. 初始化连接
            await session.initialize()
            
            # 4. 获取可用工具
            response = await session.list_tools()
            tools = response.tools
            
            # 5. 转换工具格式供AI使用
            self.available_tools = [{
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema
            } for tool in response.tools]
            
            # 6. 启动聊天循环
            await self.chat_loop()
```

**关键步骤解释：**
1. **服务器参数**: 定义如何启动MCP服务器
2. **stdio连接**: 通过标准输入输出与服务器通信
3. **会话初始化**: 建立MCP协议连接
4. **工具发现**: 获取服务器提供的所有工具
5. **格式转换**: 将MCP工具格式转换为Claude API格式
6. **启动交互**: 开始用户交互循环

#### 查询处理方法
```python
async def process_query(self, query):
    # 1. 构建消息
    messages = [{'role':'user', 'content':query}]
    
    # 2. 调用AI模型
    response = self.anthropic.messages.create(
        max_tokens = 2024,
        model = 'claude-3-5-sonnet-20241022', 
        tools = self.available_tools,  # 传入可用工具
        messages = messages
    )
    
    # 3. 处理响应循环
    process_query = True
    while process_query:
        assistant_content = []
        for content in response.content:
            if content.type == 'text':
                # 文本响应 - 直接显示
                print(content.text)
                assistant_content.append(content)
                if(len(response.content) == 1):
                    process_query = False
                    
            elif content.type == 'tool_use':
                # 工具调用 - 执行工具
                assistant_content.append(content)
                messages.append({'role':'assistant', 'content':assistant_content})
                
                # 提取工具信息
                tool_id = content.id
                tool_args = content.input
                tool_name = content.name
                
                # 通过MCP调用工具
                result = await self.session.call_tool(tool_name, arguments=tool_args)
                
                # 将结果返回给AI
                messages.append({
                    "role": "user", 
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "content": result.content
                    }]
                })
                
                # 继续对话
                response = self.anthropic.messages.create(...)
```

**处理流程详解：**
1. **消息构建**: 将用户查询转换为AI模型格式
2. **AI调用**: 向Claude发送请求，包含可用工具信息
3. **响应解析**: 检查AI是否要使用工具
4. **工具执行**: 通过MCP会话调用服务器工具
5. **结果反馈**: 将工具结果返回给AI继续处理
6. **循环处理**: 直到AI给出最终文本回复

### 3. MCP服务器详解

#### 工具定义
```python
@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_arxiv",
            description="Search for academic papers on arXiv",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "max_results": {"type": "integer", "default": 5}
                },
                "required": ["query"]
            }
        ),
        # 更多工具...
    ]
```

#### 工具执行
```python
@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "search_arxiv":
        return await search_arxiv_papers(arguments)
    elif name == "calculate":
        return await calculate_expression(arguments)
    # 其他工具处理...
```

## 运行步骤

### 1. 环境准备
确保`.env`文件包含：
```
ANTHROPIC_API_KEY=your_api_key_here
```

### 2. 安装依赖
```bash
pip install anthropic mcp python-dotenv requests nest-asyncio
```

### 3. 启动聊天机器人
```bash
python mcp_chatbot.py
```

## 使用示例

### 搜索学术论文
```
Query: 搜索关于机器学习的最新论文
```

### 数学计算
```
Query: 计算 sqrt(144) + 10 * 2
```

### 网络搜索
```
Query: 搜索Python编程最佳实践
```

## 关键优势

1. **模块化设计**: 工具逻辑与聊天逻辑分离
2. **可扩展性**: 易于添加新工具
3. **标准化**: 使用MCP标准协议
4. **异步处理**: 支持高并发操作

## 技术要点

### 异步编程
- 使用`async/await`处理异步操作
- `nest_asyncio.apply()`解决Jupyter环境兼容性

### 错误处理
- 工具调用异常捕获
- 网络请求超时处理
- 用户输入验证

### 安全考虑
- 数学表达式安全计算
- API密钥环境变量管理
- 输入参数验证

这个架构为构建强大的AI助手提供了坚实的基础，可以根据需要轻松扩展更多功能。