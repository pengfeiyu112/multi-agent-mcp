#!/usr/bin/env python3
"""
第7课功能测试脚本
测试MCP服务器的资源和提示功能
"""

import asyncio
import json
import os
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class Lesson7Tester:
    def __init__(self):
        self.session = None
    
    async def connect_to_server(self, server_script: str):
        """连接到MCP服务器"""
        try:
            server_params = StdioServerParameters(
                command="python",
                args=[server_script],
                env=None
            )
            
            stdio_transport = await stdio_client(server_params)
            self.session = ClientSession(stdio_transport[0], stdio_transport[1])
            await self.session.initialize()
            
            print("✅ 成功连接到MCP服务器")
            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
    
    async def test_tools(self):
        """测试工具功能"""
        print("\n" + "="*50)
        print("🔧 测试工具功能")
        print("="*50)
        
        try:
            # 列出可用工具
            tools_response = await self.session.list_tools()
            print(f"📚 发现 {len(tools_response.tools)} 个工具:")
            for tool in tools_response.tools:
                print(f"  - {tool.name}: {tool.description}")
            
            # 测试搜索工具
            print("\n🔍 测试论文搜索...")
            result = await self.session.call_tool(
                "search_papers", 
                {"topic": "artificial intelligence", "max_results": 2}
            )
            print("搜索结果:")
            print(result.content[0].text[:500] + "..." if len(result.content[0].text) > 500 else result.content[0].text)
            
        except Exception as e:
            print(f"❌ 工具测试失败: {e}")
    
    async def test_resources(self):
        """测试资源功能"""
        print("\n" + "="*50)
        print("📄 测试资源功能")
        print("="*50)
        
        try:
            # 列出可用资源
            resources_response = await self.session.list_resources()
            print(f"📚 发现 {len(resources_response.resources)} 个资源:")
            for resource in resources_response.resources:
                print(f"  - {resource.uri}: {resource.name}")
                if hasattr(resource, 'description') and resource.description:
                    print(f"    描述: {resource.description}")
            
            # 测试文件夹资源
            print("\n📁 测试文件夹列表资源...")
            folders_result = await self.session.read_resource("papers://folders")
            print("文件夹列表:")
            print(folders_result.contents[0].text)
            
            # 测试主题资源（如果存在）
            print("\n📖 测试主题资源...")
            try:
                topic_result = await self.session.read_resource("papers://ai_interpretability")
                print("主题详情:")
                content = topic_result.contents[0].text
                print(content[:800] + "..." if len(content) > 800 else content)
            except Exception as e:
                print(f"⚠️  主题资源不存在或无法访问: {e}")
            
        except Exception as e:
            print(f"❌ 资源测试失败: {e}")
    
    async def test_prompts(self):
        """测试提示功能"""
        print("\n" + "="*50)
        print("💡 测试提示功能")
        print("="*50)
        
        try:
            # 列出可用提示
            prompts_response = await self.session.list_prompts()
            print(f"📚 发现 {len(prompts_response.prompts)} 个提示模板:")
            for prompt in prompts_response.prompts:
                print(f"  - {prompt.name}: {prompt.description}")
                if hasattr(prompt, 'arguments') and prompt.arguments:
                    args = [f"{arg.name}({arg.type if hasattr(arg, 'type') else 'any'})" for arg in prompt.arguments]
                    print(f"    参数: {', '.join(args)}")
            
            # 测试搜索提示模板
            print("\n🔍 测试搜索提示模板...")
            search_prompt_result = await self.session.get_prompt(
                "generate_search_prompt",
                {"topic": "machine learning", "num_papers": 3}
            )
            print("生成的提示:")
            if search_prompt_result.messages:
                for message in search_prompt_result.messages:
                    content = message.content.text if hasattr(message.content, 'text') else str(message.content)
                    print(content[:1000] + "..." if len(content) > 1000 else content)
            
            # 测试对比提示模板
            print("\n🔄 测试对比提示模板...")
            comparison_prompt_result = await self.session.get_prompt(
                "generate_comparison_prompt",
                {"topic1": "deep learning", "topic2": "machine learning", "num_papers": 2}
            )
            print("生成的对比提示:")
            if comparison_prompt_result.messages:
                for message in comparison_prompt_result.messages:
                    content = message.content.text if hasattr(message.content, 'text') else str(message.content)
                    print(content[:1000] + "..." if len(content) > 1000 else content)
            
        except Exception as e:
            print(f"❌ 提示测试失败: {e}")
    
    async def test_integration(self):
        """测试集成功能"""
        print("\n" + "="*50)
        print("🔗 测试集成功能")
        print("="*50)
        
        try:
            # 先搜索一些论文以创建数据
            print("1️⃣ 搜索论文创建测试数据...")
            await self.session.call_tool(
                "search_papers", 
                {"topic": "neural networks", "max_results": 2}
            )
            
            # 然后测试资源是否能访问到新数据
            print("2️⃣ 检查资源是否更新...")
            folders_result = await self.session.read_resource("papers://folders")
            print("更新后的文件夹列表:")
            print(folders_result.contents[0].text)
            
            # 测试访问新创建的主题
            print("3️⃣ 访问新创建的主题...")
            try:
                neural_result = await self.session.read_resource("papers://neural_networks")
                print("神经网络主题详情:")
                content = neural_result.contents[0].text
                print(content[:600] + "..." if len(content) > 600 else content)
            except Exception as e:
                print(f"⚠️  无法访问新主题: {e}")
            
        except Exception as e:
            print(f"❌ 集成测试失败: {e}")
    
    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始第7课功能测试")
        print("测试MCP服务器的资源和提示功能")
        
        # 连接到服务器
        if not await self.connect_to_server("research_server_lesson7.py"):
            return
        
        # 运行各项测试
        await self.test_tools()
        await self.test_resources()
        await self.test_prompts()
        await self.test_integration()
        
        print("\n" + "="*50)
        print("✅ 所有测试完成！")
        print("="*50)
    
    async def close(self):
        """关闭连接"""
        if self.session:
            await self.session.close()

async def main():
    """主函数"""
    tester = Lesson7Tester()
    
    try:
        await tester.run_all_tests()
    except KeyboardInterrupt:
        print("\n⚠️  测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {e}")
    finally:
        await tester.close()

if __name__ == "__main__":
    # 确保papers目录存在
    if not os.path.exists("papers"):
        os.makedirs("papers")
        print("📁 创建papers目录")
    
    # 运行测试
    asyncio.run(main())
