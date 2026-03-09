# MCP 增强聊天机器人 - 详细说明文档

## 概述

这个增强版的 MCP 聊天机器人相比之前的版本有了重大改进，主要体现在：
1. **配置文件驱动**：不再硬编码服务器参数，而是从 JSON 配置文件读取
2. **多服务器支持**：可以同时连接多个 MCP 服务器
3. **资源管理优化**：使用 AsyncExitStack 进行更好的资源管理

## 主要改进

### 1. 服务器配置文件 (server_config.json)

```json
{
    "mcpServers": {
        "filesystem": {
            "command": "npx",
            "args": [
                "-y",
                "@modelcontextprotocol/server-filesystem",
                "."
            ]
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

**配置说明：**
- `filesystem`: 文件系统服务器，使用 npx 直接安装和运行
- `research`: 自定义研究服务器，使用 uv 运行本地 Python 脚本
- `fetch`: 网络获取服务器，使用 uvx 安装和运行

**重要注意事项：**
- `npx` 和 `uvx` 会自动下载和安装服务器，无需预先安装
- 文件系统服务器的 `.` 参数表示当前目录，限制了文件访问范围

### 2. 新的类型定义

```python
class ToolDefinition(TypedDict):
    name: str
    description: str
    input_schema: dict
```

这个类型定义确保了工具定义的类型安全。

### 3. 增强的 MCP_ChatBot 类

#### 新增属性
```python
def __init__(self):
    self.sessions: List[ClientSession] = []  # 存储所有会话
    self.exit_stack = AsyncExitStack()  # 资源管理
    self.anthropic = Anthropic()
    self.available_tools: List[ToolDefinition] = []  # 所有可用工具
    self.tool_to_session: Dict[str, ClientSession] = {}  # 工具到会话的映射
```

#### 核心方法详解

##### connect_to_server()
```python
async def connect_to_server(self, server_name: str, server_config: dict) -> None:
    """连接到单个 MCP 服务器"""
```

**功能：**
- 根据配置连接到指定服务器
- 初始化会话并获取可用工具
- 建立工具名称到会话的映射关系

**关键改进：**
- 使用 `AsyncExitStack` 管理资源生命周期
- 错误处理更加健壮

##### connect_to_servers()
```python
async def connect_to_servers(self):
    """连接到所有配置的 MCP 服务器"""
```

**功能：**
- 读取 server_config.json 配置文件
- 遍历所有服务器配置并建立连接
- 聚合所有服务器的工具

##### process_query() 的改进
```python
# 工具调用时的关键改进
session = self.tool_to_session[tool_name]  # 根据工具名找到对应会话
result = await session.call_tool(tool_name, arguments=tool_args)
```

**改进点：**
- 不再局限于单一服务器
- 可以调用来自不同服务器的工具
- 工具调用更加灵活

##### cleanup()
```python
async def cleanup(self):
    """清理所有资源"""
    await self.exit_stack.aclose()
```

**重要性：**
- 确保所有连接正确关闭
- 防止资源泄漏
- 优雅的程序退出

## 架构对比

### 旧架构（单服务器）
```
聊天机器人 → 单个服务器连接 → 有限的工具集
```

### 新架构（多服务器）
```
聊天机器人 → 配置文件 → 多个服务器连接 → 丰富的工具集
    ↓
工具映射表 → 智能路由到正确的服务器
```

## 使用方法

### 1. 准备环境
```bash
# 确保安装了必要的依赖
pip install anthropic python-dotenv mcp

# 确保有 Node.js (用于 npx)
# 确保有 uv (用于 Python 包管理)
```

### 2. 配置环境变量
在 `.env` 文件中设置：
```
ANTHROPIC_API_KEY=your_api_key_here
```

### 3. 运行聊天机器人
```bash
python mcp_chatbot_enhanced.py
```

## 实际应用场景

### 场景1：文件操作 + 研究
```
用户：帮我搜索关于机器学习的最新论文，并将结果保存到文件中
```
- 使用 `research` 服务器搜索论文
- 使用 `filesystem` 服务器保存结果

### 场景2：网络获取 + 文件处理
```
用户：从这个URL获取数据，然后分析并保存报告
```
- 使用 `fetch` 服务器获取网络数据
- 使用 `research` 服务器分析数据
- 使用 `filesystem` 服务器保存报告

## 错误处理和调试

### 常见问题

1. **服务器连接失败**
   - 检查命令是否正确安装（npx, uvx, uv）
   - 验证配置文件格式
   - 查看错误日志

2. **工具调用失败**
   - 确认工具名称正确
   - 检查参数格式
   - 验证服务器状态

3. **资源清理问题**
   - 确保使用 try-finally 块
   - 调用 cleanup() 方法

## 扩展性

### 添加新服务器
1. 在 `server_config.json` 中添加配置
2. 重启聊天机器人
3. 新工具自动可用

### 自定义服务器
1. 实现 MCP 协议
2. 添加到配置文件
3. 无需修改聊天机器人代码

## 性能优化

1. **并发连接**：所有服务器并行初始化
2. **智能路由**：工具调用直接路由到正确服务器
3. **资源复用**：会话保持活跃，避免重复连接

## 安全考虑

1. **文件系统访问限制**：仅限当前目录
2. **网络访问控制**：通过服务器配置限制
3. **API 密钥保护**：使用环境变量

这个增强版本为 MCP 聊天机器人提供了更强大、更灵活的架构，支持复杂的多服务器场景和丰富的工具集成。