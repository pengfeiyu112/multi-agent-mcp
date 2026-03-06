#!/usr/bin/env python3
"""
测试正确的缓存逻辑：只缓存文档解析，不缓存LLM分析
"""

import asyncio
import sys
import os
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_correct_cache_logic():
    """测试正确的缓存逻辑"""
    try:
        print("🧪 测试正确的缓存逻辑...")
        print("📋 预期：只缓存文档解析，LLM每次重新分析")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试1: 第一次多文档分析
        print("\n" + "="*60)
        print("🧪 测试1: 第一次多文档分析")
        print("="*60)
        
        start_time1 = time.time()
        response1 = await client.process_user_request("@FreRec.jpg @test.docx 这两个文档有什么关系")
        end_time1 = time.time()
        time1 = end_time1 - start_time1
        
        print(f"\n🤖 第一次回答:")
        print(response1[:200] + "..." if len(response1) > 200 else response1)
        print(f"\n⏱️ 第一次处理时间: {time1:.2f} 秒")
        
        # 测试2: 第二次不同问题（应该使用解析缓存，但LLM重新分析）
        print("\n" + "="*60)
        print("🧪 测试2: 第二次不同问题（应该使用解析缓存）")
        print("="*60)
        
        start_time2 = time.time()
        response2 = await client.process_user_request("@FreRec.jpg @test.docx 这两个文档的主要技术是什么")
        end_time2 = time.time()
        time2 = end_time2 - start_time2
        
        print(f"\n🤖 第二次回答:")
        print(response2[:200] + "..." if len(response2) > 200 else response2)
        print(f"\n⏱️ 第二次处理时间: {time2:.2f} 秒")
        
        # 分析缓存效果
        print("\n📊 缓存效果分析:")
        
        # 检查是否使用了解析缓存
        if "✅ 解析缓存" in response2:
            print("✅ 正确使用了文档解析缓存")
        else:
            print("❌ 没有使用文档解析缓存")
        
        # 检查LLM是否重新分析
        if response1 != response2:
            print("✅ LLM针对不同问题给出了不同分析（正确）")
        else:
            print("⚠️ LLM给出了相同分析（可能缓存了LLM结果）")
        
        # 检查性能提升
        if time2 < time1 * 0.8:  # 第二次应该快20%以上
            print(f"✅ 解析缓存提升了性能：{((time1-time2)/time1*100):.1f}% 提升")
        else:
            print("⚠️ 解析缓存没有明显提升性能")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_correct_cache_logic())
