#!/usr/bin/env python3
"""
基础MCP客户端 - 原始的MCP客户端实现
"""

import asyncio
import json
import httpx
from typing import Dict, Any, List
from openai import OpenAI
import os

class BasicMCPClient:
    """基础MCP客户端"""
    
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
        
        # HTTP客户端
        self.http_client = None
        self.server_url = None
        
    async def connect_to_mcp_server(self, server_url: str = "http://127.0.0.1:8002/mcp/"):
        """连接到MCP服务器"""
        try:
            self.server_url = server_url.rstrip('/')
            self.http_client = httpx.AsyncClient()
            
            # 测试连接
            response = await self.http_client.get(f"{self.server_url}/ping")
            if response.status_code == 200:
                print(f"✅ 连接到MCP服务器成功: {server_url}")
                return True
            else:
                print(f"❌ MCP服务器响应错误: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ 连接MCP服务器失败: {e}")
            return False
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表"""
        try:
            response = await self.http_client.post(
                f"{self.server_url}/call",
                json={
                    "method": "tools/list",
                    "params": {}
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                tools = result.get("result", {}).get("tools", [])
                print(f"📚 获取到 {len(tools)} 个可用工具")
                return tools
            else:
                print(f"❌ 获取工具列表失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ 获取工具列表失败: {e}")
            return []
    
    async def call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """调用MCP工具"""
        try:
            print(f"🔧 调用MCP工具: {tool_name}")
            
            response = await self.http_client.post(
                f"{self.server_url}/call",
                json={
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": arguments
                    }
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result.get("result", {}).get("content", "")
                
                if isinstance(content, list) and len(content) > 0:
                    return content[0].get("text", str(content))
                else:
                    return str(content)
            else:
                error_msg = f"工具调用失败: HTTP {response.status_code}"
                print(f"❌ {error_msg}")
                return error_msg
                
        except Exception as e:
            error_msg = f"工具调用异常: {e}"
            print(f"❌ {error_msg}")
            return error_msg
    
    async def simple_document_qa(self, document_name: str, question: str) -> str:
        """简单的文档问答"""
        try:
            # 1. 解析文档
            print(f"📄 解析文档: {document_name}")
            parse_result = await self.call_mcp_tool("parse_document", {
                "file_path": f"test_documents/{document_name}"
            })
            
            # 2. 问答
            print(f"💬 进行问答: {question}")
            qa_result = await self.call_mcp_tool("ask_document", {
                "question": question
            })
            
            return f"### 文档解析结果\n{parse_result}\n\n### 问答结果\n{qa_result}"
            
        except Exception as e:
            return f"❌ 文档问答失败: {e}"
    
    async def close(self):
        """关闭连接"""
        if self.http_client:
            await self.http_client.aclose()
            print("🔌 HTTP连接已关闭")

async def main():
    """主函数 - 基础MCP客户端示例"""
    client = BasicMCPClient()
    
    try:
        # 连接到服务器
        if not await client.connect_to_mcp_server():
            return
        
        # 获取工具列表
        tools = await client.list_tools()
        print(f"\n📚 可用工具: {[tool['name'] for tool in tools]}")
        
        print("\n💬 基础MCP客户端已启动")
        print("输入格式：@文档名 问题")
        print("输入 'quit' 退出")
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                
                if user_input.startswith('@'):
                    # 解析文档引用
                    parts = user_input[1:].split(' ', 1)
                    if len(parts) >= 2:
                        document_name = parts[0]
                        question = parts[1]
                        
                        response = await client.simple_document_qa(document_name, question)
                        print(f"\n🤖 助手: {response}")
                    else:
                        print("❌ 请提供完整格式：@文档名 问题")
                else:
                    # 一般问答
                    qa_result = await client.call_mcp_tool("ask_document", {
                        "question": user_input
                    })
                    print(f"\n🤖 助手: {qa_result}")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ 处理错误: {e}")
    
    finally:
        await client.close()
        print("\n👋 再见！")

if __name__ == "__main__":
    asyncio.run(main())
