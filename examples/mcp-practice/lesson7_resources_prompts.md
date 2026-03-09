# 第7课：添加提示模板和资源功能

## 概述

在MCP服务器中，除了工具(Tools)之外，还可以定义两种重要的功能：
- **资源(Resources)**: 只读数据，类似于REST API中的GET端点
- **提示模板(Prompts)**: 预定义的提示模板，可以动态生成复杂的提示

## 课程背景

从第3课我们了解到，研究服务器将研究论文的信息保存在名为`papers_info.json`的json文件中，该文件存储在以主题名称标记的文件夹下。所有主题都存储在papers目录下。如果您检查mcp_project下提供的papers文件夹，您会发现两个标记为`ai_interpretability`和`llm_reasoning`的文件夹，每个文件夹中都有`papers_info.json`文件。

## 资源(Resources)功能详解

### 什么是资源？

资源是MCP服务器可以向LLM应用程序公开的只读数据。它们类似于REST API中的GET端点 - 提供数据但不应执行重要计算或产生副作用。

### 资源的特点：
- **只读性**: 资源只能读取，不能修改
- **无副作用**: 不会改变系统状态
- **轻量级**: 不应进行复杂计算
- **URI标识**: 每个资源都有唯一的URI标识符

### 资源定义示例

```python
@mcp.resource("papers://folders")
def get_available_folders() -> str:
    """
    列出papers目录中所有可用的主题文件夹
    
    此资源提供所有可用主题文件夹的简单列表
    """
    folders = []
    
    # 获取所有主题目录
    if os.path.exists(PAPER_DIR):
        for topic_dir in os.listdir(PAPER_DIR):
            topic_path = os.path.join(PAPER_DIR, topic_dir)
            if os.path.isdir(topic_path):
                papers_file = os.path.join(topic_path, "papers_info.json")
                if os.path.exists(papers_file):
                    folders.append(topic_dir)
    
    # 创建简单的markdown列表
    content = "# 可用主题\n\n"
    if folders:
        for folder in folders:
            content += f"- {folder}\n"
        content += f"\n使用 @{folder} 访问该主题的论文。\n"
    else:
        content += "未找到主题。\n"
    
    return content
```

### URI方案说明

资源使用URI来唯一标识，通常遵循 `scheme://path` 的格式：
- `papers://folders` - 列出所有文件夹
- `papers://{topic}` - 获取特定主题的论文信息

## 提示模板(Prompts)功能详解

### 什么是提示模板？

提示模板是预定义的、可参数化的提示，可以根据用户输入动态生成复杂的提示内容。

### 提示模板的优势：
- **标准化**: 确保提示的一致性和质量
- **参数化**: 可以根据不同参数生成不同的提示
- **复用性**: 一次定义，多次使用
- **专业性**: 包含领域专业知识和最佳实践

### 提示模板定义示例

```python
@mcp.prompt()
def generate_search_prompt(topic: str, num_papers: int = 5) -> str:
    """为Claude生成搜索和讨论特定主题学术论文的提示"""
    return f"""使用search_papers工具搜索关于'{topic}'的{num_papers}篇学术论文。请按照以下说明操作：

1. 首先，使用search_papers(topic='{topic}', max_results={num_papers})搜索论文
2. 对于找到的每篇论文，提取并整理以下信息：
   - 论文标题
   - 作者
   - 发表日期
   - 主要发现的简要摘要
   - 主要贡献或创新
   - 使用的方法论
   - 与主题'{topic}'的相关性

3. 提供包含以下内容的综合摘要：
   - '{topic}'研究现状概述
   - 论文间的共同主题和趋势
   - 关键研究空白或未来调查领域
   - 该领域最具影响力的论文

4. 用清晰的结构化格式组织你的发现，使用标题和要点以便于阅读。

请同时提供每篇论文的详细信息和{topic}研究领域的高层次综合。"""
```

## 在聊天机器人中使用资源和提示

### 资源访问方式：
- `@folders` - 列出所有可用的主题文件夹
- `@topic_name` - 获取特定主题的论文信息

### 提示模板使用方式：
- `/prompts` - 列出所有可用的提示模板
- `/prompt <name> <arg1=value1>` - 执行特定的提示模板

## 实际应用场景

### 资源的应用场景：
1. **文件系统浏览**: 列出目录内容
2. **配置信息**: 显示系统配置
3. **状态查询**: 查看系统状态
4. **数据展示**: 显示存储的数据

### 提示模板的应用场景：
1. **研究助手**: 生成学术研究提示
2. **代码分析**: 生成代码审查提示
3. **文档生成**: 生成文档编写提示
4. **学习辅助**: 生成教学提示

## 技术实现要点

### 资源实现要点：
- 使用`@mcp.resource(uri)`装饰器
- URI必须唯一
- 返回字符串格式的内容
- 通常返回Markdown格式便于阅读

### 提示模板实现要点：
- 使用`@mcp.prompt()`装饰器
- MCP自动从函数参数推断提示参数
- 从文档字符串推断提示描述
- 支持默认参数值

## 代码示例文件

### 1. 完整服务器实现
- **文件**: `research_server_lesson7.py`
- **功能**: 包含工具、资源和提示的完整MCP服务器
- **特点**:
  - 支持论文搜索工具
  - 提供文件夹列表资源
  - 提供主题论文详情资源
  - 包含搜索和对比提示模板

### 2. 增强聊天机器人
- **文件**: `mcp_chatbot_lesson7.py`
- **功能**: 支持资源和提示功能的客户端
- **特点**:
  - 支持 `@folders` 和 `@主题名` 资源访问
  - 支持 `/prompts` 和 `/prompt` 命令
  - 集成Claude AI进行智能对话

## 运行示例

### 启动服务器
```bash
cd MCP-practice
python research_server_lesson7.py
```

### 启动聊天机器人
```bash
cd MCP-practice
# 设置API密钥
export ANTHROPIC_API_KEY="your-api-key-here"
python mcp_chatbot_lesson7.py
```

### 使用示例

#### 查看可用主题
```
👤 您: @folders
🤖 助手: # 可用研究主题

以下是已研究的主题列表：

- **Ai Interpretability** (使用 @ai_interpretability 访问)
- **Llm Reasoning** (使用 @llm_reasoning 访问)

💡 **使用方法**: 输入 @主题名 来查看该主题的详细论文信息
📝 **示例**: @ai_interpretability 或 @llm_reasoning
```

#### 查看特定主题论文
```
👤 您: @ai_interpretability
🤖 助手: # 📚 Ai Interpretability 研究论文集

📊 **论文总数**: 5
🔍 **主题**: Ai Interpretability

---

## 1. Understanding Deep Learning through Interpretable Models
...
```

#### 列出提示模板
```
👤 您: /prompts
🤖 助手: 💡 **可用提示模板**:

**generate_search_prompt**
  📝 为Claude生成搜索和讨论特定主题学术论文的提示模板
  📋 参数: topic, num_papers (可选)
  🚀 使用: `/prompt generate_search_prompt <参数>`

**generate_comparison_prompt**
  📝 生成比较两个研究主题的提示模板
  📋 参数: topic1, topic2, num_papers (可选)
  🚀 使用: `/prompt generate_comparison_prompt <参数>`
```

#### 执行提示模板
```
👤 您: /prompt generate_search_prompt topic=machine_learning num_papers=3
🤖 助手: 🔍 **学术论文研究任务**

请使用 search_papers 工具搜索关于 'machine_learning' 的 3 篇学术论文...
[详细的提示内容]
```

## 最佳实践

1. **资源设计**：
   - 保持资源轻量级
   - 避免复杂计算
   - 提供清晰的数据结构
   - 使用有意义的URI

2. **提示模板设计**：
   - 提供清晰的指令
   - 包含具体的步骤
   - 考虑不同的使用场景
   - 提供示例和格式要求

3. **用户体验**：
   - 提供直观的访问方式
   - 清晰的错误处理
   - 有用的帮助信息
   - 一致的命名约定

## 技术要点总结

### 资源(Resources)
- **定义**: 使用 `@mcp.resource(uri)` 装饰器
- **URI格式**: `scheme://path` (如 `papers://folders`)
- **返回类型**: 字符串，通常是Markdown格式
- **用途**: 提供只读数据访问

### 提示模板(Prompts)
- **定义**: 使用 `@mcp.prompt()` 装饰器
- **参数推断**: 自动从函数参数推断
- **描述**: 从函数文档字符串获取
- **用途**: 生成结构化的AI提示

### 客户端集成
- **资源访问**: 使用 `session.read_resource(uri)`
- **提示执行**: 使用 `session.get_prompt(name, args)`
- **用户界面**: 支持特殊命令语法 (`@`, `/prompts`, `/prompt`)

## 扩展建议

1. **更多资源类型**:
   - 配置信息资源
   - 系统状态资源
   - 历史记录资源

2. **更多提示模板**:
   - 代码分析提示
   - 文档生成提示
   - 学习辅助提示

3. **用户体验改进**:
   - 自动补全功能
   - 命令历史记录
   - 更丰富的格式化输出