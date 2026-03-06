# MCP+Agent系统问题解决快速指南

## 🚀 快速启动

### 启动服务器
```bash
python mcp_server.py
```

### 启动客户端
```bash
python standard_mcp_client.py
```

---

## 🔧 常见问题解决

### 问题1: 连接失败
**症状**: `❌ 连接MCP服务器失败`

**解决方案**:
1. 确保服务器已启动：`python mcp_server.py`
2. 检查端口是否被占用：`netstat -an | findstr 8002`
3. 检查防火墙设置
4. 尝试重启服务器

### 问题2: 文档解析失败
**症状**: `❌ 未找到文档`

**解决方案**:
1. 检查文件是否存在于 `test_documents/` 目录
2. 确认文件名拼写正确
3. 检查文件权限
4. 尝试使用绝对路径

### 问题3: 上下文问题不被识别
**症状**: 连续问题被当作独立问题处理

**解决方案**:
1. 确保刚才处理过文档
2. 问题应该与文档内容相关
3. 避免在问题中使用 `@` 符号
4. 检查LLM服务是否正常

### 问题4: 工具调用失败
**症状**: `❌ 工具调用失败`

**解决方案**:
1. 检查工具名称是否正确
2. 验证参数格式是否正确
3. 检查文件路径是否存在
4. 查看服务器日志获取详细错误信息

### 问题5: 缓存问题
**症状**: 文档更新后仍显示旧内容

**解决方案**:
```python
# 清理缓存
await client.call_mcp_tool("clear_document_cache", {})
```

---

## 🧪 快速测试

### 测试连接
```python
import asyncio
from standard_mcp_client import StandardMCPDocumentClient

async def test_connection():
    client = StandardMCPDocumentClient()
    success = await client.connect_to_mcp_server()
    print(f"连接状态: {'成功' if success else '失败'}")

asyncio.run(test_connection())
```

### 测试文档解析
```bash
👤 您: @test.docx这个文档讲了什么
```

### 测试上下文对话
```bash
👤 您: @test1.docx分析这个文档
👤 您: 该文档的算法是什么？  # 上下文问题
```

---

## 🔍 调试技巧

### 查看服务器日志
服务器启动时会显示详细日志，注意查看：
- `✅ 工具注册成功`
- `🔧 HTTP服务器启动`
- `📄 文档解析状态`

### 查看客户端调试信息
客户端会显示：
- `🧠 [上下文判断] LLM判断结果`
- `🔧 调用MCP工具`
- `📄 检测到文档引用`

### 手动测试工具
```python
# 直接调用工具测试
result = await client.call_mcp_tool("list_supported_formats", {})
print(result)
```

---

## 📊 性能优化

### 缓存优化
- 文档解析结果自动缓存
- 向量数据库持久化存储
- 避免重复计算

### 异步处理
- 所有IO操作都是异步的
- 支持并发请求处理
- 响应速度快

### 内存管理
- 大文档分块处理
- 及时释放不用的资源
- 向量数据库优化存储

---

## 🛠️ 开发调试

### 添加新工具
1. 在 `mcp_server.py` 中定义工具函数
2. 使用 `@mcp.tool()` 装饰器注册
3. 重启服务器生效

### 修改LLM提示
1. 编辑 `standard_mcp_client.py` 中的提示词
2. 调整上下文判断逻辑
3. 测试验证效果

### 扩展文档格式
1. 在 `document_parser.py` 中添加解析器
2. 更新支持格式列表
3. 测试新格式解析

---

## 📞 技术支持

### 环境要求
- Python 3.8+
- 必要的Python包（见 requirements.txt）
- LLM API密钥（DASHSCOPE_API_KEY）

### 配置检查
```bash
# 检查Python版本
python --version

# 检查依赖包
pip list | grep -E "(httpx|openai|fastapi)"

# 检查环境变量
echo $DASHSCOPE_API_KEY
```

### 常用命令
```bash
# 重启服务器
Ctrl+C  # 停止
python mcp_server.py  # 重启

# 清理缓存
rm -rf document_cache/*
rm -rf parsed_documents/*

# 查看日志
tail -f server.log  # 如果有日志文件
```

---

**更新时间**: 2025年8月31日  
**适用版本**: 当前稳定版  
**维护状态**: 积极维护中
