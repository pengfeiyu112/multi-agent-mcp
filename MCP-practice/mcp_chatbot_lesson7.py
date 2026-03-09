#!/usr/bin/env python3
"""
第7课：支持资源和提示功能的MCP聊天机器人
演示如何在客户端中使用MCP服务器的Resources和Prompts功能
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from anthropic import Anthropic

class MCPChatbotWithResources:
    def __init__(self, anthropic_api_key: str):
        self.anthropic_client = Anthropic(api_key=anthropic_api_key)
        self.session: Optional[ClientSession] = None
        self.available_tools = []
        self.available_resources = []
        self.available_prompts = []
        
    async def connect_to_server(self, server_script_path: str):
        """连接到MCP服务器"""
        try:
            server_params = StdioServerParameters(
                command="python",
                args=[server_script_path],
                env=None
            )
            
            stdio_transport = await stdio_client(server_params)
            self.session = ClientSession(stdio_transport[0], stdio_transport[1])
            
            await self.session.initialize()
            
            # 获取可用的工具、资源和提示
            await self._refresh_capabilities()
            
            print("✅ 成功连接到MCP服务器")
            print(f"📚 可用工具: {len(self.available_tools)}")
            print(f"📄 可用资源: {len(self.available_resources)}")
            print(f"💡 可用提示: {len(self.available_prompts)}")
            
        except Exception as e:
            print(f"❌ 连接服务器失败: {e}")
            raise
    
    async def _refresh_capabilities(self):
        """刷新服务器能力信息"""
        if not self.session:
            return
            
        # 获取工具列表
        tools_response = await self.session.list_tools()
        self.available_tools = tools_response.tools
        
        # 获取资源列表
        try:
            resources_response = await self.session.list_resources()
            self.available_resources = resources_response.resources
        except Exception:
            self.available_resources = []
        
        # 获取提示列表
        try:
            prompts_response = await self.session.list_prompts()
            self.available_prompts = prompts_response.prompts
        except Exception:
            self.available_prompts = []
    
    async def get_resource(self, uri: str) -> str:
        """获取资源内容"""
        if not self.session:
            return "❌ 未连接到服务器"
        
        try:
            response = await self.session.read_resource(uri)
            if response.contents:
                return response.contents[0].text
            return "❌ 资源内容为空"
        except Exception as e:
            return f"❌ 获取资源失败: {e}"
    
    async def list_prompts(self) -> str:
        """列出所有可用的提示模板"""
        if not self.available_prompts:
            return "❌ 暂无可用的提示模板"
        
        result = "💡 **可用提示模板**:\n\n"
        for prompt in self.available_prompts:
            result += f"**{prompt.name}**\n"
            if prompt.description:
                result += f"  📝 {prompt.description}\n"
            if hasattr(prompt, 'arguments') and prompt.arguments:
                args_info = []
                for arg in prompt.arguments:
                    arg_desc = f"{arg.name}"
                    if hasattr(arg, 'required') and not arg.required:
                        arg_desc += " (可选)"
                    args_info.append(arg_desc)
                result += f"  📋 参数: {', '.join(args_info)}\n"
            result += f"  🚀 使用: `/prompt {prompt.name} <参数>`\n\n"
        
        return result
    
    async def execute_prompt(self, prompt_name: str, arguments: Dict[str, Any]) -> str:
        """执行提示模板"""
        if not self.session:
            return "❌ 未连接到服务器"
        
        try:
            response = await self.session.get_prompt(prompt_name, arguments)
            if response.messages:
                prompt_content = ""
                for message in response.messages:
                    if hasattr(message, 'content'):
                        if hasattr(message.content, 'text'):
                            prompt_content += message.content.text
                        else:
                            prompt_content += str(message.content)
                
                # 将生成的提示发送给Claude
                return await self._send_to_claude(prompt_content)
            return "❌ 提示模板返回空内容"
        except Exception as e:
            return f"❌ 执行提示模板失败: {e}"
    
    async def _send_to_claude(self, message: str, tools: List = None) -> str:
        """发送消息给Claude"""
        try:
            # 准备工具定义
            claude_tools = []
            if tools is None:
                tools = self.available_tools
            
            for tool in tools:
                claude_tool = {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema
                }
                claude_tools.append(claude_tool)
            
            # 发送请求
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                messages=[{"role": "user", "content": message}],
                tools=claude_tools if claude_tools else None
            )
            
            # 处理响应
            result = ""
            for content in response.content:
                if content.type == "text":
                    result += content.text
                elif content.type == "tool_use":
                    # 执行工具调用
                    tool_result = await self._execute_tool(content.name, content.input)
                    result += f"\n\n🔧 **工具调用结果** ({content.name}):\n{tool_result}"
            
            return result
            
        except Exception as e:
            return f"❌ Claude响应错误: {e}"
    
    async def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """执行工具调用"""
        if not self.session:
            return "❌ 未连接到服务器"
        
        try:
            response = await self.session.call_tool(tool_name, arguments)
            if response.content:
                return response.content[0].text
            return "工具执行完成，无返回内容"
        except Exception as e:
            return f"❌ 工具执行失败: {e}"
    
    def _parse_prompt_command(self, command: str) -> tuple[str, Dict[str, Any]]:
        """解析提示命令"""
        parts = command.split()
        if len(parts) < 2:
            return "", {}
        
        prompt_name = parts[1]
        arguments = {}
        
        # 解析参数 (格式: key=value)
        for part in parts[2:]:
            if '=' in part:
                key, value = part.split('=', 1)
                # 尝试转换数字
                try:
                    if value.isdigit():
                        arguments[key] = int(value)
                    elif value.replace('.', '').isdigit():
                        arguments[key] = float(value)
                    else:
                        arguments[key] = value
                except:
                    arguments[key] = value
        
        return prompt_name, arguments
    
    async def chat_loop(self):
        """主聊天循环"""
        print("\n🤖 **MCP聊天机器人 (支持资源和提示功能)**")
        print("=" * 50)
        print("💡 **特殊命令**:")
        print("  @folders     - 查看可用主题文件夹")
        print("  @<主题名>    - 查看特定主题的论文")
        print("  /prompts     - 列出所有提示模板")
        print("  /prompt <名称> <参数> - 执行提示模板")
        print("  /help        - 显示帮助信息")
        print("  quit         - 退出程序")
        print("=" * 50)
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if user_input.lower() == 'quit':
                    print("👋 再见！")
                    break
                
                if user_input.lower() == '/help':
                    await self._show_help()
                    continue
                
                # 处理资源请求
                if user_input.startswith('@'):
                    if user_input == '@folders':
                        response = await self.get_resource("papers://folders")
                    else:
                        topic = user_input[1:]  # 移除@符号
                        response = await self.get_resource(f"papers://{topic}")
                    print(f"\n🤖 助手: {response}")
                    continue
                
                # 处理提示相关命令
                if user_input.startswith('/prompts'):
                    response = await self.list_prompts()
                    print(f"\n🤖 助手: {response}")
                    continue
                
                if user_input.startswith('/prompt'):
                    prompt_name, arguments = self._parse_prompt_command(user_input)
                    if prompt_name:
                        print(f"🔄 执行提示模板: {prompt_name}")
                        response = await self.execute_prompt(prompt_name, arguments)
                        print(f"\n🤖 助手: {response}")
                    else:
                        print("❌ 提示命令格式错误。使用: /prompt <名称> <参数>")
                    continue
                
                # 普通聊天
                print("🔄 正在处理您的请求...")
                response = await self._send_to_claude(user_input)
                print(f"\n🤖 助手: {response}")
                
            except KeyboardInterrupt:
                print("\n👋 程序被用户中断，再见！")
                break
            except Exception as e:
                print(f"\n❌ 处理请求时出错: {e}")
    
    async def _show_help(self):
        """显示帮助信息"""
        help_text = """
🆘 **帮助信息**

**📚 资源访问**:
  @folders              - 查看所有可用的研究主题
  @ai_interpretability  - 查看AI可解释性主题的论文
  @llm_reasoning       - 查看LLM推理主题的论文

**💡 提示模板**:
  /prompts                                    - 列出所有可用提示
  /prompt generate_search_prompt topic=AI     - 生成搜索提示
  /prompt generate_comparison_prompt topic1=AI topic2=ML - 生成对比提示

**🔧 工具使用**:
  直接描述您的需求，我会自动调用相应的工具来帮助您

**💬 普通对话**:
  直接输入您的问题或需求即可

**🚪 退出**:
  输入 'quit' 退出程序
        """
        print(help_text)
    
    async def close(self):
        """关闭连接"""
        if self.session:
            await self.session.close()

async def main():
    # 从环境变量或配置文件获取API密钥
    import os
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        api_key = input("请输入您的Anthropic API密钥: ").strip()
    
    chatbot = MCPChatbotWithResources(api_key)
    
    try:
        # 连接到服务器
        await chatbot.connect_to_server("research_server_lesson7.py")
        
        # 开始聊天循环
        await chatbot.chat_loop()
        
    except Exception as e:
        print(f"❌ 程序运行出错: {e}")
    finally:
        await chatbot.close()

if __name__ == "__main__":
    asyncio.run(main())
