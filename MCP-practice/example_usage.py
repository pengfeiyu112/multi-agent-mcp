#!/usr/bin/env python3
"""
示例用法：展示 MCP 增强聊天机器人的典型使用场景
"""

import asyncio
from mcp_chatbot_enhanced import MCP_ChatBot

class ExampleUsage:
    def __init__(self):
        self.chatbot = MCP_ChatBot()
    
    async def setup(self):
        """初始化聊天机器人"""
        print("🚀 初始化 MCP 增强聊天机器人...")
        await self.chatbot.connect_to_servers()
        print(f"✅ 已连接 {len(self.chatbot.sessions)} 个服务器")
        print(f"📋 可用工具: {[tool['name'] for tool in self.chatbot.available_tools]}")
    
    async def example_file_operations(self):
        """示例：文件操作"""
        print("\n📁 示例 1: 文件操作")
        print("-" * 30)
        
        queries = [
            "请创建一个名为 'example.txt' 的文件，内容是 'Hello MCP World!'",
            "列出当前目录的所有文件",
            "读取 example.txt 文件的内容"
        ]
        
        for query in queries:
            print(f"\n👤 用户: {query}")
            print("🤖 助手:", end=" ")
            await self.chatbot.process_query(query)
    
    async def example_research(self):
        """示例：研究功能"""
        print("\n🔬 示例 2: 学术研究")
        print("-" * 30)
        
        queries = [
            "搜索关于 'transformer architecture' 的最新论文，限制5篇",
            "获取论文 '1706.03762' 的详细信息"  # Attention is All You Need
        ]
        
        for query in queries:
            print(f"\n👤 用户: {query}")
            print("🤖 助手:", end=" ")
            await self.chatbot.process_query(query)
    
    async def example_combined_workflow(self):
        """示例：组合工作流"""
        print("\n🔄 示例 3: 组合工作流")
        print("-" * 30)
        
        query = """
        请帮我完成以下任务：
        1. 搜索关于 'large language models' 的论文（最多3篇）
        2. 将搜索结果保存到 'llm_research.txt' 文件中
        3. 创建一个 'research' 目录来组织这些文件
        """
        
        print(f"\n👤 用户: {query}")
        print("🤖 助手:", end=" ")
        await self.chatbot.process_query(query)
    
    async def interactive_demo(self):
        """交互式演示"""
        print("\n💬 交互式演示模式")
        print("-" * 30)
        print("输入你的问题，或输入 'quit' 退出")
        
        while True:
            try:
                query = input("\n👤 你: ").strip()
                if query.lower() in ['quit', 'exit', '退出']:
                    break
                if query:
                    print("🤖 助手:", end=" ")
                    await self.chatbot.process_query(query)
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ 错误: {e}")
    
    async def cleanup(self):
        """清理资源"""
        await self.chatbot.cleanup()
        print("\n🧹 资源已清理")

async def main():
    """主函数"""
    example = ExampleUsage()
    
    try:
        await example.setup()
        
        print("\n" + "="*50)
        print("🎯 MCP 增强聊天机器人示例演示")
        print("="*50)
        
        # 运行示例
        await example.example_file_operations()
        
        # 询问是否继续其他示例
        print("\n" + "-"*50)
        choice = input("是否继续研究功能示例？(y/n): ").strip().lower()
        if choice in ['y', 'yes', '是']:
            await example.example_research()
        
        print("\n" + "-"*50)
        choice = input("是否继续组合工作流示例？(y/n): ").strip().lower()
        if choice in ['y', 'yes', '是']:
            await example.example_combined_workflow()
        
        print("\n" + "-"*50)
        choice = input("是否进入交互式演示模式？(y/n): ").strip().lower()
        if choice in ['y', 'yes', '是']:
            await example.interactive_demo()
        
    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
    finally:
        await example.cleanup()
        print("\n👋 演示结束，感谢使用！")

if __name__ == "__main__":
    print("🌟 欢迎使用 MCP 增强聊天机器人示例程序")
    print("📝 这个程序将展示聊天机器人的各种功能")
    print("\n⚠️  请确保已正确配置环境变量和依赖")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 程序被用户中断，再见！")