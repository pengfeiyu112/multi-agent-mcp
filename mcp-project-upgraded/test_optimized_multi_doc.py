#!/usr/bin/env python3
"""
测试优化后的多文档功能
"""

import asyncio
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_optimized_multi_doc():
    """测试优化后的多文档功能"""
    try:
        print("🧪 测试优化后的多文档功能...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试1: 简单问候（应该简洁回应）
        print("\n" + "="*60)
        print("🧪 测试1: 简单问候（应该简洁回应）")
        print("="*60)
        
        response1 = await client.process_user_request("你好")
        print(f"\n🤖 助手回答:")
        print(response1)
        
        # 测试2: 多文档分析（应该简洁提示，支持缓存）
        print("\n" + "="*60)
        print("🧪 测试2: 多文档分析（应该简洁提示，支持缓存）")
        print("="*60)
        
        response2 = await client.process_user_request("@FreRec.jpg @test.docx 这两个文件有什么关系")
        print(f"\n🤖 助手回答:")
        print(response2[:400] + "..." if len(response2) > 400 else response2)
        
        # 检查优化效果
        print("\n📊 优化效果检查:")
        if "📚 检测到多文档:" in response2:
            print("✅ 简化了多文档检测提示")
        if "📋 制定执行计划..." in response2:
            print("✅ 简化了执行计划显示")
        if "✅ 使用缓存" in response2:
            print("✅ 正确使用了缓存机制")
        if "🧠 智能分析中..." in response2:
            print("✅ 简化了分析提示")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_optimized_multi_doc())
