#!/usr/bin/env python3
"""
测试多文档智能分析功能（不仅仅是对比）
"""

import asyncio
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_multi_doc_intelligent_analysis():
    """测试多文档智能分析功能"""
    try:
        print("🧪 测试多文档智能分析功能...")
        
        client = StandardMCPDocumentClient()
        await client.connect_to_mcp_server()
        
        print("✅ 客户端连接成功")
        
        # 测试不同类型的多文档需求
        test_cases = [
            # 1. 关系分析
            ("@FreRec.jpg @test.docx 这两个文件有什么关系", "关系分析"),
            
            # 2. 对比分析  
            ("@sample_text.txt @sample_word.docx 对比这两个文档的内容差异", "对比分析"),
            
            # 3. 综合分析
            ("@sample_excel.xlsx @sample_pdf.pdf 综合分析这些文档的主要信息", "综合分析"),
            
            # 4. 信息提取
            ("@test.docx @test1.docx 提取这些文档中的关键技术点", "信息提取"),
        ]
        
        for i, (request, analysis_type) in enumerate(test_cases, 1):
            print(f"\n" + "="*80)
            print(f"🧪 测试{i}: {analysis_type}")
            print(f"请求: {request}")
            print("="*80)
            
            try:
                response = await client.process_user_request(request)
                print(f"\n🤖 助手回答:")
                print(response[:400] + "..." if len(response) > 400 else response)
                
                # 检查是否正确处理
                if "📚 处理多文档智能分析" in response:
                    print(f"✅ 正确识别为多文档智能分析")
                elif "多文档智能分析结果" in response:
                    print(f"✅ 成功完成多文档智能分析")
                else:
                    print(f"⚠️ 可能的处理方式变化")
                    
            except Exception as e:
                print(f"❌ 测试{i}失败: {e}")
        
        print("\n✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_multi_doc_intelligent_analysis())
