#!/usr/bin/env python3
"""
测试动态工具检测功能
"""

import asyncio
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standard_mcp_client import StandardMCPDocumentClient

async def test_dynamic_tools():
    """测试动态工具检测功能"""
    try:
        print("🧪 测试动态工具检测功能...")
        
        client = StandardMCPDocumentClient()
        
        # 检查连接前的状态
        print("\n📋 连接前的工具状态:")
        print(f"  动态工具描述: {client.dynamic_tools_description}")
        print(f"  系统提示词长度: {len(client.system_prompt)}")
        
        # 连接到MCP服务器
        success = await client.connect_to_mcp_server()
        
        if success:
            print("\n📋 连接后的工具状态:")
            print(f"  可用工具数量: {len(client.available_tools)}")
            print(f"  动态工具描述长度: {len(client.dynamic_tools_description)}")
            
            # 显示动态构建的工具描述
            print("\n🔧 动态构建的工具描述:")
            print(client.dynamic_tools_description)
            
            # 显示系统提示词中的工具部分
            print("\n📝 系统提示词中的工具部分:")
            lines = client.system_prompt.split('\n')
            in_tools_section = False
            for line in lines:
                if '可用工具说明' in line:
                    in_tools_section = True
                elif line.startswith('## ') and in_tools_section:
                    break
                
                if in_tools_section:
                    print(line)
            
            # 测试工具调用
            print("\n🧪 测试简单工具调用:")
            response = await client.process_user_request("你好")
            print(f"回答: {response[:100]}...")
            
            print("\n✅ 动态工具检测功能测试完成！")
            
        else:
            print("❌ 连接失败，无法测试动态工具功能")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_dynamic_tools())
