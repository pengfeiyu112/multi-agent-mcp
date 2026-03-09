# 第7课快速开始指南

## 🚀 快速体验MCP资源和提示功能

### 1. 环境准备

确保您已安装必要的依赖：

```bash
pip install fastmcp anthropic httpx
```

### 2. 文件检查

确认以下文件存在：
- ✅ `research_server_lesson7.py` - 服务器实现
- ✅ `mcp_chatbot_lesson7.py` - 聊天机器人
- ✅ `test_lesson7_features.py` - 测试脚本
- ✅ `papers/ai_interpretability/papers_info.json` - 示例数据
- ✅ `papers/llm_reasoning/papers_info.json` - 示例数据

### 3. 运行测试（推荐）

首先运行测试脚本来验证功能：

```bash
cd MCP-practice
python test_lesson7_features.py
```

**预期输出**：
```
🚀 开始第7课功能测试
✅ 成功连接到MCP服务器
📚 发现 1 个工具
📚 发现 2 个资源
📚 发现 2 个提示模板
✅ 所有测试完成！
```

### 4. 运行聊天机器人

```bash
# 设置API密钥（如果有的话）
export ANTHROPIC_API_KEY="your-api-key-here"

# 启动聊天机器人
python mcp_chatbot_lesson7.py
```

**注意**：如果没有API密钥，程序会提示您输入。

### 5. 体验功能

#### 🔍 查看可用主题
```
👤 您: @folders
```

#### 📚 查看特定主题论文
```
👤 您: @ai_interpretability
👤 您: @llm_reasoning
```

#### 💡 查看提示模板
```
👤 您: /prompts
```

#### 🎯 执行提示模板
```
👤 您: /prompt generate_search_prompt topic=deep_learning num_papers=3
👤 您: /prompt generate_comparison_prompt topic1=AI topic2=ML
```

#### 🔧 使用工具搜索
```
👤 您: 搜索关于transformer的论文
```

### 6. 功能说明

#### 资源功能 (Resources)
- **@folders**: 列出所有可用的研究主题文件夹
- **@主题名**: 查看特定主题的详细论文信息
- 只读访问，无副作用
- 返回格式化的Markdown内容

#### 提示功能 (Prompts)
- **/prompts**: 列出所有可用的提示模板
- **/prompt 名称 参数=值**: 执行特定的提示模板
- 支持参数化生成
- 自动与Claude AI集成

#### 工具功能 (Tools)
- **search_papers**: 搜索arXiv论文
- 自动保存搜索结果
- 创建新的主题文件夹

### 7. 故障排除

#### 连接问题
如果出现连接错误：
1. 确认Python环境正确
2. 检查依赖是否安装完整
3. 确认文件路径正确

#### API密钥问题
如果没有Anthropic API密钥：
1. 可以跳过聊天机器人测试
2. 直接运行 `test_lesson7_features.py`
3. 或者注册获取免费API密钥

#### 数据问题
如果资源访问失败：
1. 确认 `papers` 目录存在
2. 检查JSON文件格式是否正确
3. 运行测试脚本验证

### 8. 学习建议

1. **先运行测试**: 了解各功能的基本工作原理
2. **体验资源**: 感受只读数据访问的便利性
3. **尝试提示**: 理解提示模板的强大功能
4. **查看代码**: 学习实现细节和最佳实践
5. **自定义扩展**: 尝试添加新的资源和提示

### 9. 下一步

完成基础体验后，您可以：
- 修改提示模板内容
- 添加新的资源类型
- 扩展工具功能
- 改进用户界面
- 集成其他AI服务

### 10. 帮助命令

在聊天机器人中输入 `/help` 获取完整的命令列表和使用说明。

---

🎉 **恭喜！** 您已经成功体验了MCP的资源和提示功能！

这些高级功能让MCP不仅仅是一个工具调用协议，更是一个完整的AI应用开发框架。
