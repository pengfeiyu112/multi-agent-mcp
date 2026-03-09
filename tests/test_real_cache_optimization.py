#!/usr/bin/env python3
"""
测试真正的缓存优化
"""

import asyncio
import sys
import os
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_real_cache_optimization():
    """测试真正的缓存优化"""
    try:
        print("🧪 测试真正的缓存优化...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试多文档缓存性能
        print("\n" + "="*60)
        print("🧪 测试多文档缓存性能")
        print("="*60)
        
        # 记录开始时间
        start_time = time.time()
        
        response = await client.process_user_request("@FreRec.jpg @test.docx 这两个文档的主要内容是什么")
        
        # 记录结束时间
        end_time = time.time()
        processing_time = end_time - start_time
        
        print(f"\n🤖 助手回答:")
        print(response[:300] + "..." if len(response) > 300 else response)
        
        print(f"\n⏱️ 处理时间: {processing_time:.2f} 秒")
        
        # 性能评估
        if processing_time < 10:
            print("✅ 缓存优化成功：处理时间 < 10秒")
        elif processing_time < 20:
            print("⚠️ 缓存优化部分成功：处理时间 < 20秒")
        else:
            print("❌ 缓存优化失败：处理时间过长")
        
        # 检查缓存使用情况
        if "✅ 使用缓存" in response:
            print("✅ 正确使用了缓存机制")
        else:
            print("❌ 没有使用缓存机制")
        
        # 再次测试相同请求（应该更快）
        print("\n" + "="*60)
        print("🧪 测试第二次相同请求（应该更快）")
        print("="*60)
        
        start_time2 = time.time()
        response2 = await client.process_user_request("@FreRec.jpg @test.docx 简要说明这两个文档")
        end_time2 = time.time()
        processing_time2 = end_time2 - start_time2
        
        print(f"\n⏱️ 第二次处理时间: {processing_time2:.2f} 秒")
        
        if processing_time2 < processing_time:
            print("✅ 第二次请求更快，缓存机制工作正常")
        else:
            print("⚠️ 第二次请求没有明显提速")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_real_cache_optimization())
