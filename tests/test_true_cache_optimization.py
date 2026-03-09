#!/usr/bin/env python3
"""
测试真正的缓存优化（快速返回）
"""

import asyncio
import sys
import os
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_true_cache_optimization():
    """测试真正的缓存优化"""
    try:
        print("🧪 测试真正的缓存优化（快速返回）...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试多文档快速缓存
        print("\n" + "="*60)
        print("🧪 测试多文档快速缓存（应该 < 10秒）")
        print("="*60)
        
        # 记录开始时间
        start_time = time.time()
        
        response = await client.process_user_request("@FreRec.jpg @test.docx 这两个文档说了什么")
        
        # 记录结束时间
        end_time = time.time()
        processing_time = end_time - start_time
        
        print(f"\n🤖 助手回答:")
        print(response[:400] + "..." if len(response) > 400 else response)
        
        print(f"\n⏱️ 处理时间: {processing_time:.2f} 秒")
        
        # 性能评估
        if processing_time < 10:
            print("✅ 真正的缓存优化成功：处理时间 < 10秒")
        elif processing_time < 30:
            print("⚠️ 缓存优化部分成功：处理时间 < 30秒")
        else:
            print("❌ 缓存优化失败：处理时间过长")
        
        # 检查是否使用了快速缓存
        if "🚀 所有文档已缓存，快速返回结果" in response:
            print("✅ 使用了快速缓存机制")
        elif "多文档快速分析结果" in response:
            print("✅ 返回了快速分析结果")
        else:
            print("⚠️ 可能使用了完整分析流程")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_true_cache_optimization())
