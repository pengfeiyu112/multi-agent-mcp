# 第7课：MCP资源和提示功能详解

## 📚 课程概述

第7课深入介绍了MCP（Model Context Protocol）服务器的两个高级功能：
- **资源(Resources)**: 提供只读数据访问
- **提示模板(Prompts)**: 生成结构化的AI提示

这些功能让MCP服务器不仅能执行操作，还能提供数据和智能提示生成能力。

## 🎯 学习目标

通过本课程，您将学会：
1. 理解资源和提示在MCP中的作用
2. 实现自定义资源提供数据访问
3. 创建智能提示模板
4. 在客户端中使用资源和提示功能
5. 设计用户友好的交互界面

## 📁 文件结构

```
MCP-practice/
├── lesson7_resources_prompts.md      # 详细教程文档
├── research_server_lesson7.py        # 完整服务器实现
├── mcp_chatbot_lesson7.py           # 增强聊天机器人
├── test_lesson7_features.py         # 功能测试脚本
└── LESSON7_README.md                # 本文件
```

## 🔧 核心功能

### 1. 资源(Resources)功能

资源提供只读数据访问，类似于REST API的GET端点：

```python
@mcp.resource("papers://folders")
def get_available_folders() -> str:
    """列出所有可用的主题文件夹"""
    # 实现逻辑...
    return markdown_content

@mcp.resource("papers://{topic}")
def get_topic_papers(topic: str) -> str:
    """获取特定主题的论文详情"""
    # 实现逻辑...
    return detailed_content
```

**特点**:
- 只读访问，无副作用
- URI唯一标识
- 返回Markdown格式内容
- 支持参数化URI

### 2. 提示模板(Prompts)功能

提示模板生成结构化的AI提示：

```python
@mcp.prompt()
def generate_search_prompt(topic: str, num_papers: int = 5) -> str:
    """生成学术论文搜索提示"""
    return f"""搜索关于'{topic}'的{num_papers}篇论文...
    [详细的提示内容]
    """
```

**特点**:
- 参数化提示生成
- 自动参数推断
- 支持默认值
- 结构化输出

## 🚀 快速开始

### 1. 环境准备

```bash
cd MCP-practice
pip install fastmcp anthropic httpx
```

### 2. 启动服务器

```bash
python research_server_lesson7.py
```

### 3. 运行聊天机器人

```bash
# 设置API密钥
export ANTHROPIC_API_KEY="your-api-key"
python mcp_chatbot_lesson7.py
```

### 4. 运行功能测试

```bash
python test_lesson7_features.py
```

## 💡 使用示例

### 资源访问

```bash
# 查看所有主题文件夹
👤 您: @folders

# 查看特定主题的论文
👤 您: @ai_interpretability
```

### 提示模板使用

```bash
# 列出所有提示模板
👤 您: /prompts

# 执行搜索提示模板
👤 您: /prompt generate_search_prompt topic=machine_learning num_papers=3

# 执行对比提示模板
👤 您: /prompt generate_comparison_prompt topic1=AI topic2=ML
```

## 🔍 功能详解

### 资源系统

1. **URI设计**: 使用 `scheme://path` 格式
   - `papers://folders` - 文件夹列表
   - `papers://{topic}` - 主题详情

2. **内容格式**: 返回Markdown格式便于阅读

3. **错误处理**: 优雅处理不存在的资源

### 提示系统

1. **参数推断**: 自动从函数签名推断参数
2. **类型支持**: 支持字符串、数字等类型
3. **默认值**: 支持可选参数和默认值
4. **描述信息**: 从文档字符串获取描述

### 客户端集成

1. **特殊命令**: 
   - `@` 前缀访问资源
   - `/prompts` 列出提示
   - `/prompt` 执行提示

2. **智能解析**: 自动解析命令参数

3. **错误处理**: 友好的错误提示

## 🎨 用户界面设计

### 命令语法

- **资源访问**: `@资源名`
- **提示列表**: `/prompts`
- **提示执行**: `/prompt 名称 参数=值`
- **帮助信息**: `/help`

### 输出格式

- 使用Emoji增强可读性
- Markdown格式化内容
- 清晰的分段和标题
- 有用的提示信息

## 🔧 技术实现

### 服务器端

```python
# 资源定义
@mcp.resource("uri_pattern")
def resource_handler(param: str) -> str:
    return content

# 提示定义
@mcp.prompt()
def prompt_handler(param: str, optional: int = 5) -> str:
    return prompt_content
```

### 客户端

```python
# 资源访问
response = await session.read_resource(uri)
content = response.contents[0].text

# 提示执行
response = await session.get_prompt(name, arguments)
prompt = response.messages[0].content.text
```

## 📈 扩展建议

### 更多资源类型
- 系统配置信息
- 实时状态数据
- 历史记录查询
- 文件系统浏览

### 更多提示模板
- 代码审查提示
- 文档生成提示
- 学习辅助提示
- 创意写作提示

### 用户体验改进
- 自动补全功能
- 命令历史记录
- 交互式帮助
- 主题切换功能

## 🎓 最佳实践

1. **资源设计**:
   - 保持轻量级
   - 避免复杂计算
   - 提供清晰结构
   - 使用有意义的URI

2. **提示设计**:
   - 清晰的指令
   - 具体的步骤
   - 示例和格式
   - 考虑不同场景

3. **用户体验**:
   - 直观的命令
   - 友好的错误处理
   - 有用的帮助信息
   - 一致的命名规范

## 🔗 相关资源

- [MCP官方文档](https://modelcontextprotocol.io/)
- [FastMCP库](https://github.com/jlowin/fastmcp)
- [Anthropic Claude API](https://docs.anthropic.com/)

## 📝 总结

第7课展示了MCP的高级功能，通过资源和提示模板，我们可以：
- 提供结构化的数据访问
- 生成智能的AI提示
- 创建更丰富的用户交互体验
- 构建更强大的AI应用

这些功能让MCP不仅仅是一个工具调用协议，更是一个完整的AI应用开发框架。
