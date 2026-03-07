#!/usr/bin/env python3
"""
测试多文档支持功能
"""

import asyncio
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_multi_document_support():
    """测试多文档支持功能"""
    try:
        print("🧪 测试多文档支持功能...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试1: 简单问候（应该直接回答）
        print("\n" + "="*60)
        print("🧪 测试1: 简单问候（应该直接回答）")
        print("="*60)
        
        response1 = await client.process_user_request("你好")
        print(f"\n🤖 助手回答:")
        print(response1[:200] + "..." if len(response1) > 200 else response1)
        
        # 检查是否正确处理：
        # 这里不依赖stdout里的日志，而是根据返回内容是否包含“工具/文档处理痕迹”来判断。
        tool_markers = ["🔧 调用MCP工具", "📄 处理文档", "📚 处理多文档请求", "执行计划"]
        if not any(m in response1 for m in tool_markers):
            print("✅ 正确判断：直接回答")
        else:
            print("❌ 判断错误：不应该调用工具")
        
        # 测试2: 多文档对比（应该调用工具）
        print("\n" + "="*60)
        print("🧪 测试2: 多文档对比（应该调用工具）")
        print("="*60)
        
        response2 = await client.process_user_request("@FreRec.jpg @test.docx 这两个文件有什么关系")
        print(f"\n🤖 助手回答:")
        print(response2[:400] + "..." if len(response2) > 400 else response2)
        
        # 检查是否正确处理多文档
        if "📚 处理多文档请求" in response2 and "多文档对比分析结果" in response2:
            print("✅ 正确处理：多文档对比分析")
        else:
            print("❌ 多文档处理可能有问题")
        
        # 测试3: 单文档引用（应该正常工作）
        print("\n" + "="*60)
        print("🧪 测试3: 单文档引用（应该正常工作）")
        print("="*60)
        
        response3 = await client.process_user_request("@sample_text.txt这个文档讲了什么")
        print(f"\n🤖 助手回答:")
        print(response3[:300] + "..." if len(response3) > 300 else response3)
        
        # 检查单文档处理是否正常
        if "📄 处理文档: sample_text.txt" in response3:
            print("✅ 单文档处理正常")
        else:
            print("⚠️ 单文档处理可能受影响")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_multi_document_support())
