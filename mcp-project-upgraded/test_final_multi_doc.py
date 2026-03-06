#!/usr/bin/env python3
"""
测试最终的多文档功能
"""

import asyncio
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_final_multi_doc():
    """测试最终的多文档功能"""
    try:
        print("🧪 测试最终的多文档功能...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试1: 简单问候（应该直接回答，无执行计划）
        print("\n" + "="*60)
        print("🧪 测试1: 简单问候（应该直接回答，无执行计划）")
        print("="*60)
        
        response1 = await client.process_user_request("你好")
        print(f"\n🤖 助手回答:")
        print(response1)
        
        # 测试2: 单文档引用（应该正常工作）
        print("\n" + "="*60)
        print("🧪 测试2: 单文档引用（应该正常工作）")
        print("="*60)
        
        response2 = await client.process_user_request("@sample_text.txt这个文档讲了什么")
        print(f"\n🤖 助手回答:")
        print(response2[:300] + "..." if len(response2) > 300 else response2)
        
        # 测试3: 多文档对比（核心功能）
        print("\n" + "="*60)
        print("🧪 测试3: 多文档对比（核心功能）")
        print("="*60)
        
        response3 = await client.process_user_request("@FreRec.jpg @test.docx 这两个文件有什么关系")
        print(f"\n🤖 助手回答:")
        print(response3[:500] + "..." if len(response3) > 500 else response3)
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_final_multi_doc())
