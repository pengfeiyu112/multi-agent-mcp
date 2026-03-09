#!/usr/bin/env python3
"""
测试脚本：验证 MCP 增强聊天机器人的基本功能
"""

import asyncio
import json
import os
from mcp_chatbot_enhanced import MCP_ChatBot

async def test_server_connections():
    """测试服务器连接功能"""
    print("🧪 测试服务器连接...")
    
    chatbot = MCP_ChatBot()
    
    try:
        # 测试配置文件读取
        if not os.path.exists("server_config.json"):
            print("❌ server_config.json 文件不存在")
            return False
            
        with open("server_config.json", "r") as f:
            config = json.load(f)
            print(f"✅ 配置文件读取成功，包含 {len(config.get('mcpServers', {}))} 个服务器")
        
        # 测试服务器连接
        await chatbot.connect_to_servers()
        
        print(f"✅ 成功连接 {len(chatbot.sessions)} 个服务器")
        print(f"✅ 总共可用工具: {len(chatbot.available_tools)}")
        
        # 显示可用工具
        for tool in chatbot.available_tools:
            print(f"   - {tool['name']}: {tool['description']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 连接测试失败: {e}")
        return False
    finally:
        await chatbot.cleanup()

async def test_tool_routing():
    """测试工具路由功能"""
    print("\n🧪 测试工具路由...")
    
    chatbot = MCP_ChatBot()
    
    try:
        await chatbot.connect_to_servers()
        
        # 检查工具到会话的映射
        print(f"✅ 工具路由映射包含 {len(chatbot.tool_to_session)} 个工具")
        
        for tool_name, session in chatbot.tool_to_session.items():
            print(f"   - {tool_name} → 会话 {id(session)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 路由测试失败: {e}")
        return False
    finally:
        await chatbot.cleanup()

async def test_environment():
    """测试环境配置"""
    print("\n🧪 测试环境配置...")
    
    # 检查环境变量
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY 环境变量未设置")
        return False
    else:
        print("✅ ANTHROPIC_API_KEY 已设置")
    
    # 检查必要文件
    required_files = [
        "server_config.json",
        "research_server.py",
        ".env"
    ]
    
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file} 存在")
        else:
            print(f"❌ {file} 不存在")
            return False
    
    return True

async def run_all_tests():
    """运行所有测试"""
    print("🚀 开始 MCP 增强聊天机器人测试\n")
    
    tests = [
        ("环境配置", test_environment),
        ("服务器连接", test_server_connections),
        ("工具路由", test_tool_routing),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
            results.append((test_name, False))
    
    # 显示测试结果摘要
    print("\n📊 测试结果摘要:")
    print("=" * 40)
    
    passed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{len(results)} 测试通过")
    
    if passed == len(results):
        print("🎉 所有测试通过！聊天机器人已准备就绪。")
        print("\n💡 现在可以运行: python mcp_chatbot_enhanced.py")
    else:
        print("⚠️  部分测试失败，请检查配置和依赖。")

if __name__ == "__main__":
    asyncio.run(run_all_tests())