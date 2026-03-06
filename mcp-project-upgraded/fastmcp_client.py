#!/usr/bin/env python3
"""
FastMCP客户端 - 基于FastMCP库的简化客户端实现
"""

import asyncio
import os
from fastmcp import FastMCP
from openai import OpenAI

class FastMCPDocumentClient:
    """基于FastMCP的文档处理客户端"""
    
    def __init__(self):
        """初始化客户端"""
        # 配置LLM客户端
        self.openai_api_key = os.getenv("DASHSCOPE_API_KEY")
        self.base_url = os.getenv("BASE_URL")
        
        if not self.openai_api_key:
            raise ValueError("请设置环境变量 DASHSCOPE_API_KEY")
        
        self.llm_client = OpenAI(
            api_key=self.openai_api_key,
            base_url=self.base_url
        )
        
        # FastMCP客户端
        self.mcp_client = None
        
    async def connect_to_mcp_server(self, server_url: str = "http://127.0.0.1:8002"):
        """连接到MCP服务器"""
        try:
            print(f"🔧 连接到FastMCP服务器: {server_url}")
            
            # 创建FastMCP客户端
            self.mcp_client = FastMCP("DocumentProcessor")
            
            # 连接到服务器
            await self.mcp_client.connect(server_url)
            
            print("✅ FastMCP客户端连接成功")
            return True
            
        except Exception as e:
            print(f"❌ FastMCP连接失败: {e}")
            return False
    
    async def call_mcp_tool(self, tool_name: str, arguments: dict) -> str:
        """调用MCP工具"""
        try:
            print(f"🔧 调用FastMCP工具: {tool_name}")
            
            # 使用FastMCP调用工具
            result = await self.mcp_client.call_tool(tool_name, arguments)
            
            if result and hasattr(result, 'content'):
                return result.content
            else:
                return str(result)
                
        except Exception as e:
            print(f"❌ FastMCP工具调用失败: {e}")
            return f"工具调用失败: {e}"
    
    async def process_user_request(self, user_input: str) -> str:
        """处理用户请求"""
        try:
            print(f"🧠 FastMCP处理用户请求: {user_input}")
            
            # 简单的文档引用检测
            if user_input.startswith('@'):
                # 提取文档名
                parts = user_input[1:].split(' ', 1)
                if len(parts) >= 2:
                    document_name = parts[0]
                    question = parts[1]
                    
                    # 解析文档
                    parse_result = await self.call_mcp_tool("parse_document", {
                        "file_path": f"test_documents/{document_name}"
                    })
                    
                    # 问答
                    qa_result = await self.call_mcp_tool("ask_document", {
                        "question": question
                    })
                    
                    return f"📄 解析结果: {parse_result}\n\n💬 问答结果: {qa_result}"
                else:
                    return "❌ 请提供完整的文档引用格式：@文档名 问题"
            else:
                # 一般问答
                qa_result = await self.call_mcp_tool("ask_document", {
                    "question": user_input
                })
                return qa_result
                
        except Exception as e:
            print(f"❌ 请求处理失败: {e}")
            return f"处理失败: {e}"
    
    async def close(self):
        """关闭连接"""
        if self.mcp_client:
            await self.mcp_client.close()
            print("🔌 FastMCP连接已关闭")

async def main():
    """主函数 - FastMCP客户端示例"""
    client = FastMCPDocumentClient()
    
    try:
        # 连接到服务器
        if not await client.connect_to_mcp_server():
            return
        
        print("\n💬 FastMCP文档处理客户端已启动")
        print("输入 'quit' 退出，输入 '@文档名 问题' 进行文档问答")
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                
                if user_input:
                    response = await client.process_user_request(user_input)
                    print(f"\n🤖 助手: {response}")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ 处理错误: {e}")
    
    finally:
        await client.close()
        print("\n👋 再见！")

if __name__ == "__main__":
    asyncio.run(main())
