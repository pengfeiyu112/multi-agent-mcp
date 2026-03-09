#!/usr/bin/env python3
"""
标准MCP智能文档处理客户端

基于标准MCP协议的智能文档处理客户端，实现真正的LLM驱动工作流程：
用户 → LLM → 工具选择 → 工具执行 → LLM处理 → 智能回答

主要特点：
- 自然语言交互：@文档名，请问这个文档讲了什么？
- LLM自主工具选择：根据用户需求自动选择合适的MCP工具
- 智能结果处理：LLM对工具结果进行加工和优化
- 上下文理解：支持复杂的多步骤文档处理需求
"""

import asyncio
import os
import json
import re
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

# 第三方库
from dotenv import load_dotenv
from openai import OpenAI
from fastmcp import Client

# 加载环境变量
load_dotenv()

class StandardMCPDocumentClient:
    """标准MCP智能文档处理客户端
    
    实现真正的MCP工作流程：用户自然语言 → LLM理解 → 工具调用 → 智能回答
    """

    def __init__(self):
        """初始化客户端"""
        # 配置LLM客户端（支持 DashScope / OpenAI-compatible，如 iFlow）
        # 优先使用 OPENAI_*，其次兼容旧的 DashScope 变量
        self.openai_api_key = os.getenv("OPENAI_API_KEY") or os.getenv("DASHSCOPE_API_KEY")
        self.base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("BASE_URL")
        self.model = os.getenv("OPENAI_MODEL") or os.getenv("MODEL")

        # 添加对话上下文管理
        self.last_processed_document = None  # 最后处理的文档
        
        if self.openai_api_key:
            client_kwargs = {"api_key": self.openai_api_key}
            if self.base_url:
                client_kwargs["base_url"] = self.base_url

            self.llm_client = OpenAI(**client_kwargs)
            print(f"✅ LLM客户端初始化成功 (base_url={self.base_url or 'default'}, model={self.model or 'default'})")
        else:
            self.llm_client = None
            print("❌ 未配置LLM API（需要 OPENAI_API_KEY 或 DASHSCOPE_API_KEY）")
            raise ValueError("必须配置 OPENAI_API_KEY（推荐）或 DASHSCOPE_API_KEY")

        # FastMCP客户端
        self.mcp_client: Optional[Client] = None
        self.available_tools = []
        self.available_resources = []
        self.available_prompts = []

        # 动态工具信息
        self.dynamic_tools_description = ""

        # 系统提示词（将在连接后动态构建）
        self.system_prompt = ""

    def _build_system_prompt(self) -> str:
        """构建系统提示词（使用动态工具信息）"""

        # 使用动态工具描述，如果没有则使用默认描述
        if self.dynamic_tools_description:
            tools_section = f"""## � 可用工具说明

{self.dynamic_tools_description}

注：工具参数中带*的为必需参数"""
        else:
            tools_section = """## � 可用工具说明

暂无可用工具（请先连接到MCP服务器）"""

        return f"""你是一个智能文档处理助手，基于MCP协议工作。你的任务是理解用户的自然语言需求，自主选择合适的工具来完成文档处理任务。

{tools_section}

## 🎯 工作流程

1. **理解用户需求**: 分析用户的自然语言输入
2. **制定执行计划**: 确定需要调用哪些工具，按什么顺序
3. **执行工具调用**: 调用MCP工具获取数据
4. **处理和整合**: 对工具结果进行智能处理和整合
5. **生成回答**: 基于处理结果生成用户友好的回答

## 📝 用户交互模式

### 单文档模式
用户: `@专利.pdf，请问这个文档讲了什么？`
处理: 自动解析文档 → 智能分析 → 生成总结

### 多文档模式
用户: `@doc1.pdf @doc2.docx 这两个文档有什么关系？`
处理: 解析多个文档 → 对比分析 → 生成关系分析

### 自然问答模式
用户: `什么是人工智能？`
处理: 基于已有文档库进行问答

## 🎨 回答风格
- 专业而友好
- 结构化呈现
- 提供具体的数据支撑
- 给出后续建议

请根据用户输入，智能选择合适的工具组合来完成任务。"""

    async def connect_to_mcp_server(self, server_url: str = "http://127.0.0.1:8002/mcp/"):
        """连接到MCP服务器"""
        try:
            print(f"🔧 连接到MCP服务器: {server_url}")
            
            self.mcp_client = Client(server_url)
            
            async with self.mcp_client:
                print("🤝 MCP连接成功")
                
                # 获取服务器功能
                tools_response = await self.mcp_client.list_tools()
                self.available_tools = tools_response if isinstance(tools_response, list) else tools_response.tools
                
                try:
                    resources_response = await self.mcp_client.list_resources()
                    self.available_resources = resources_response if isinstance(resources_response, list) else resources_response.resources
                except:
                    self.available_resources = []
                
                try:
                    prompts_response = await self.mcp_client.list_prompts()
                    self.available_prompts = prompts_response if isinstance(prompts_response, list) else prompts_response.prompts
                except:
                    self.available_prompts = []
                
                # 🚀 动态构建工具描述
                await self._build_dynamic_tools_description()

                # 🚀 动态构建系统提示词
                self.system_prompt = self._build_system_prompt()

                print(f"📚 工具: {len(self.available_tools)}, 资源: {len(self.available_resources)}, 提示: {len(self.available_prompts)}")
                return True
            
        except Exception as e:
            print(f"❌ MCP连接失败: {e}")
            return False

    async def _build_dynamic_tools_description(self):
        """动态构建工具描述"""
        try:
            if not self.available_tools:
                self.dynamic_tools_description = "暂无可用工具"
                return

            tools_desc = ["可用的MCP工具列表："]

            for i, tool in enumerate(self.available_tools, 1):
                # 获取工具基本信息
                tool_name = getattr(tool, 'name', 'unknown')
                tool_description = getattr(tool, 'description', '无描述')

                # 获取工具参数信息
                input_schema = getattr(tool, 'inputSchema', {})
                properties = input_schema.get('properties', {})
                required = input_schema.get('required', [])

                # 构建参数描述
                if properties:
                    params = []
                    for param_name, param_info in properties.items():
                        param_type = param_info.get('type', 'string')
                        is_required = param_name in required
                        required_mark = "*" if is_required else ""
                        params.append(f"{param_name}{required_mark}: {param_type}")

                    param_str = f"({', '.join(params)})"
                else:
                    param_str = "()"

                tools_desc.append(f"{i}. {tool_name}{param_str} - {tool_description}")

            self.dynamic_tools_description = "\n".join(tools_desc)
            print(f"🔧 动态构建了 {len(self.available_tools)} 个工具的描述")

        except Exception as e:
            print(f"⚠️ 构建工具描述失败: {e}")
            self.dynamic_tools_description = "工具描述构建失败"

    async def call_mcp_tool(self, tool_name: str, arguments: dict) -> str:
        """调用MCP工具"""
        try:
            async with self.mcp_client:
                result = await self.mcp_client.call_tool(tool_name, arguments)
                if hasattr(result, 'content') and result.content:
                    return result.content[0].text
                return str(result)
        except Exception as e:
            return f"工具调用失败: {str(e)}"

    async def get_mcp_resource(self, uri: str) -> str:
        """获取MCP资源"""
        try:
            async with self.mcp_client:
                response = await self.mcp_client.read_resource(uri)
                if hasattr(response, 'contents') and response.contents:
                    return response.contents[0].text
                return str(response)
        except Exception as e:
            return f"资源获取失败: {str(e)}"

    def _extract_document_reference(self, user_input: str) -> Tuple[str, str]:
        """提取文档引用和问题（保持向后兼容）"""
        documents, question = self._extract_multiple_document_references(user_input)
        if documents:
            return documents[0], question  # 返回第一个文档，保持向后兼容
        return None, user_input

    def _extract_multiple_document_references(self, user_input: str) -> Tuple[List[str], str]:
        """提取多个文档引用和问题"""
        import re

        # 更精确的文档名匹配模式
        # 匹配 @文档名.扩展名 格式，文档名可以包含字母、数字、下划线、中文
        doc_pattern = r'@([a-zA-Z0-9_\-\u4e00-\u9fff]+\.[a-zA-Z0-9]+)'
        documents = re.findall(doc_pattern, user_input)

        if not documents:
            return [], user_input

        # 移除所有文档引用，剩下的就是问题
        question = user_input
        for doc in documents:
            # 移除 @文档名 及其后面可能的空格
            question = re.sub(f'@{re.escape(doc)}\\s*', '', question)

        question = question.strip()

        # 如果没有问题，提供默认问题
        if not question:
            if len(documents) == 1:
                question = "请解析这个文档"
            else:
                question = "请分析这些文档的关系"

        print(f"� 检测到多文档: {documents}")

        return documents, question

    async def _is_context_question(self, user_input: str) -> bool:
        """使用LLM智能判断是否是对上一个文档的后续问题"""

        # 如果没有最近处理的文档，不是上下文问题
        if not self.last_processed_document:
            return False

        # 如果用户输入包含@符号，说明是新的文档引用
        if '@' in user_input:
            return False

        # 🤖 使用LLM进行语义判断（移除时间窗口限制）
        try:
            context_check_response = self.llm_client.chat.completions.create(
                model=self.model or "qwen-plus",
                messages=[
                    {
                        "role": "system",
                        "content": f"""你是一个对话上下文分析专家。用户刚刚处理了文档'{self.last_processed_document}'，现在又提出了新问题。

请判断用户的新问题是否是对刚才处理的文档的后续询问。

判断标准：
1. 如果问题是要求对刚才文档内容进行进一步解释、分析、详述，则是上下文问题
2. 如果问题是询问刚才文档中提到的具体概念、技术、方法等，则是上下文问题
3. 如果问题是完全无关的新话题，则不是上下文问题

只回答 'YES' 或 'NO'，不要其他内容。"""
                    },
                    {
                        "role": "user",
                        "content": f"最近处理的文档：{self.last_processed_document}\n用户新问题：{user_input}\n\n这是上下文问题吗？"
                    }
                ],
                max_tokens=10
            )

            result = context_check_response.choices[0].message.content.strip().upper()
            is_context = result == 'YES'

            print(f"🧠 [上下文判断] 问题: '{user_input[:30]}...'")
            print(f"🧠 [上下文判断] LLM判断结果: {result} -> {'是上下文问题' if is_context else '不是上下文问题'}")

            return is_context

        except Exception as e:
            print(f"⚠️ [上下文判断] LLM判断失败，使用备用方案: {e}")
            # 备用方案：简单的关键词检查
            backup_keywords = ['怎么', '如何', '什么', '解释', '详细', '具体', '原理', '实现', '结构']
            return any(keyword in user_input for keyword in backup_keywords)

    async def _needs_tool_call(self, user_input: str) -> bool:
        """使用LLM判断是否需要调用工具"""
        try:
            tool_check_response = self.llm_client.chat.completions.create(
                model=self.model or "qwen-plus",
                messages=[
                    {
                        "role": "system",
                        "content": """你是一个智能助手，需要判断用户的问题是否需要调用文档处理工具。

判断标准：
1. 如果是问候语、感谢、再见等日常对话，不需要调用工具
2. 如果是一般性知识问答（如"什么是人工智能"），不需要调用工具
3. 如果涉及文档处理、文档分析、文件操作，需要调用工具
4. 如果用户明确提到文档名（如@文档名），需要调用工具

只回答 'YES'（需要工具）或 'NO'（不需要工具），不要其他内容。"""
                    },
                    {
                        "role": "user",
                        "content": f"用户问题：{user_input}\n\n这个问题需要调用文档处理工具吗？"
                    }
                ],
                max_tokens=10
            )

            result = tool_check_response.choices[0].message.content.strip().upper()
            needs_tool = result == 'YES'

            print(f"🧠 [工具调用判断] 问题: '{user_input[:30]}...'")
            print(f"🧠 [工具调用判断] LLM判断结果: {result} -> {'需要工具' if needs_tool else '直接回答'}")

            return needs_tool

        except Exception as e:
            print(f"⚠️ [工具调用判断] LLM判断失败，默认需要工具: {e}")
            return True  # 默认需要工具，避免遗漏

    async def process_user_request(self, user_input: str) -> str:
        """处理用户请求 - 标准MCP流程"""
        try:
            print(f"🧠 LLM正在理解您的需求...")

            # 🎯 检查是否需要调用工具
            if not await self._needs_tool_call(user_input):
                print(f"� LLM判断无需工具调用，直接回答")
                # 直接使用LLM回答，不调用任何工具
                direct_response = self.llm_client.chat.completions.create(
                    model=self.model or "qwen-plus",
                    messages=[
                        {
                            "role": "system",
                            "content": "你是一个智能文档处理助手。用户的问题不需要调用文档处理工具，请直接友好地回答。如果是问候语，请简洁回应并介绍你的功能。"
                        },
                        {
                            "role": "user",
                            "content": user_input
                        }
                    ],
                    max_tokens=200
                )
                return direct_response.choices[0].message.content

            # 🎯 检查是否是对话上下文延续
            if await self._is_context_question(user_input):
                print(f"🔗 检测到上下文问题，基于文档 '{self.last_processed_document}' 进行回答")
                # 明确限制问答范围只针对当前文档，使用绝对路径
                file_path = os.path.abspath(f"test_documents/{self.last_processed_document}")
                context_question = f"仅基于文档'{self.last_processed_document}'的内容回答：{user_input}。不要引用其他文档的信息。"
                qa_result = await self.call_mcp_tool("ask_document", {
                    "question": context_question,
                    "file_path": file_path
                })
                return f"### 基于文档 '{self.last_processed_document}' 的回答\n\n{qa_result}"

            # 检查是否包含文档引用（支持多文档）
            documents, question = self._extract_multiple_document_references(user_input)
            document_ref = documents[0] if documents else None  # 保持向后兼容
            
            # 构建LLM对话
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_input}
            ]
            
            # 如果有文档引用，添加上下文信息
            if document_ref:
                print(f"📄 检测到文档引用: {document_ref}")
                context = f"用户引用了文档: {document_ref}，问题是: {question}"
                messages.append({"role": "assistant", "content": f"我理解您想要处理文档 '{document_ref}' 并回答问题 '{question}'。让我为您处理..."})

            # 执行计划和工具调用
            execution_results = []

            # 🎯 处理多文档场景
            if len(documents) > 1:
                return await self._handle_multiple_documents(documents, question)

            if document_ref:
                # 处理文档引用的情况
                # 生成文档处理执行计划
                available_tools = """
可用的MCP工具列表：
1. parse_document(file_path) - 解析文档内容
2. get_document_info(file_path) - 获取文档基本信息
3. analyze_document(file_path) - 智能分析文档
4. ask_document(question) - 基于文档内容问答
5. list_supported_formats() - 列出支持的格式
6. get_vector_db_stats() - 获取向量数据库统计
7. batch_parse_documents(folder_path) - 批量解析文档
8. batch_intelligent_analysis(folder_path) - 批量智能分析
9. load_document_to_vector_db(file_path) - 加载文档到向量库
10. clear_document_cache() - 清理文档缓存
"""

                planning_response = self.llm_client.chat.completions.create(
                    model=self.model or "qwen-plus",
                    messages=messages + [
                        {"role": "system", "content": available_tools},
                        {"role": "user", "content": "请制定详细的执行计划，说明需要调用哪些工具，按什么顺序。只能使用上述列出的工具，不要编造工具名称。只返回计划，不要执行。"}
                    ],
                    max_tokens=1000
                )

                plan = planning_response.choices[0].message.content
                print(f"📋 执行计划: {plan}")
                print(f"📄 处理文档: {document_ref}")

                # 确定文件路径
                file_path = None
                if os.path.exists(document_ref):
                    file_path = document_ref
                elif os.path.exists(f"test_documents/{document_ref}"):
                    file_path = f"test_documents/{document_ref}"
                else:
                    # 尝试在常见位置查找文档
                    possible_paths = [
                        f"document_library/{document_ref}",
                        f"papers/{document_ref}",
                        document_ref
                    ]
                    for path in possible_paths:
                        if os.path.exists(path):
                            file_path = path
                            break

                if file_path:
                    # 🎯 智能文档处理：先检查缓存状态，再让LLM决定后续工具
                    print(f"🔍 检查文档解析状态...")
                    parse_result = await self.call_mcp_tool("parse_document", {"file_path": file_path})

                    # 🔗 更新上下文信息
                    self.last_processed_document = document_ref

                    # 检测缓存状态
                    parse_text = parse_result if isinstance(parse_result, str) else str(parse_result)
                    is_cached = "[缓存]" in parse_text
                    is_new_parse = "[成功]" in parse_text and "[缓存]" not in parse_text

                    if is_cached:
                        print(f"� 使用缓存: 文档已解析过，直接加载缓存结果")
                        execution_results.append(f"� 缓存状态: 此文档已解析过，使用缓存结果")
                        execution_results.append(f"� 解析信息: {parse_result}")

                        # 🤖 让LLM根据问题智能选择后续工具
                        if question and question.strip():
                            print(f"🤖 LLM正在为缓存文档选择合适的工具...")
                            tool_selection_response = self.llm_client.chat.completions.create(
                                model=self.model or "qwen-plus",
                                messages=[
                                    {"role": "system", "content": f"文档'{document_ref}'已从缓存加载。用户问题：'{question}'。请选择最合适的工具来回答用户问题。可选工具：ask_document(问答), analyze_document(分析), get_document_info(信息)。注意：只能基于当前文档'{document_ref}'的内容回答，不要引用其他文档。"},
                                    {"role": "user", "content": f"基于问题'{question}'，我应该调用哪个工具？只返回工具名称。"}
                                ],
                                max_tokens=50
                            )

                            selected_tool = tool_selection_response.choices[0].message.content.strip()
                            print(f"� LLM选择的工具: {selected_tool}")

                            # 执行LLM选择的工具
                            if "ask_document" in selected_tool:
                                qa_result = await self.call_mcp_tool("ask_document", {
                                    "question": question,
                                    "file_path": os.path.abspath(file_path)
                                })
                                execution_results.append(f"💬 基于缓存内容的问答: {qa_result}")
                            elif "analyze_document" in selected_tool:
                                analysis_result = await self.call_mcp_tool("analyze_document", {"file_path": file_path})
                                execution_results.append(f"🧠 智能分析: {analysis_result}")
                            elif "get_document_info" in selected_tool:
                                info_result = await self.call_mcp_tool("get_document_info", {"file_path": file_path})
                                execution_results.append(f"📊 文档信息: {info_result}")

                    elif is_new_parse:
                        print(f"🆕 新解析: 首次解析此文档")
                        execution_results.append(f"🔄 解析状态: 首次解析此文档")
                        execution_results.append(f"📄 解析结果: {parse_result}")

                        # 🤖 为新文档执行标准处理流程
                        print(f"🤖 执行新文档标准处理流程...")

                        # 执行常见的新文档处理流程
                        try:
                            # 对于新文档，默认进行智能分析
                            if "分析" in question or "解读" in question or "讲了什么" in question:
                                analysis_result = await self.call_mcp_tool("analyze_document", {"file_path": file_path})
                                execution_results.append(f"🧠 智能分析: {analysis_result}")

                            # 如果有具体问题，进行问答
                            if question and question.strip():
                                qa_result = await self.call_mcp_tool("ask_document", {
                                    "question": question,
                                    "file_path": os.path.abspath(file_path)
                                })
                                execution_results.append(f"💬 文档问答: {qa_result}")
                        except Exception as e:
                            print(f"⚠️ 工具执行失败: {e}")
                    else:
                        # 处理其他情况
                        execution_results.append(f"📄 文档处理: {parse_result}")

                else:
                    execution_results.append(f"❌ 未找到文档: {document_ref}，请检查文件路径")
            
            # 处理一般问答（仅当没有文档引用时）
            if not document_ref:
                # 生成一般问答执行计划
                planning_response = self.llm_client.chat.completions.create(
                    model=self.model or "qwen-plus",
                    messages=messages + [
                        {"role": "user", "content": "请制定详细的执行计划，说明需要调用哪些工具，按什么顺序。只返回计划，不要执行。"}
                    ],
                    max_tokens=1000
                )

                plan = planning_response.choices[0].message.content
                print(f"📋 执行计划: {plan}")

                qa_result = await self.call_mcp_tool("ask_document", {"question": user_input})
                execution_results.append(f"问答结果: {qa_result}")
            
            # 第三步：LLM整合结果并生成最终回答
            # 检测处理类型以优化回答策略
            has_cached_content = any("[缓存]" in result for result in execution_results)
            has_new_parse = any("[成功]" in result and "[缓存]" not in result for result in execution_results)

            # 根据处理类型调整提示词
            if has_cached_content:
                answer_instruction = """请基于以上工具执行结果生成回答，注意：
1. 明确说明这是从缓存中加载的已解析文档
2. 展示实际的解析内容和信息
3. 基于真实的解析结果回答用户问题
4. 保持专业、友好的语调"""
            elif has_new_parse:
                answer_instruction = """请基于以上工具执行结果生成回答，注意：
1. 说明这是首次解析此文档
2. 展示解析过程和结果
3. 提供智能分析的洞察
4. 基于实际内容回答问题"""
            else:
                answer_instruction = "请基于以上工具执行结果，生成专业、友好、结构化的最终回答。"

            final_messages = messages + [
                {"role": "assistant", "content": f"执行计划: {plan}"},
                {"role": "user", "content": f"工具执行结果: {json.dumps(execution_results, ensure_ascii=False)}"},
                {"role": "user", "content": answer_instruction}
            ]
            
            final_response = self.llm_client.chat.completions.create(
                model=self.model or "qwen-plus",
                messages=final_messages,
                max_tokens=2000
            )

            answer_text = final_response.choices[0].message.content

            # 为了可观测性/测试稳定性：在返回内容里带上“处理了哪个文档”的标记
            if document_ref:
                return (
                    f"📄 处理文档: {document_ref}\n\n"
                    f"{answer_text}"
                )

            return answer_text
            
        except Exception as e:
            return f"❌ 处理请求时出错: {str(e)}"

    async def _handle_multiple_documents(self, documents: List[str], question: str) -> str:
        """处理多文档智能分析请求"""
        try:
            print(f"📚 多文档分析: {documents}")

            # 生成多文档执行计划
            available_tools = """
可用的MCP工具列表：
1. parse_document(file_path) - 解析文档内容
2. get_document_info(file_path) - 获取文档基本信息
3. analyze_document(file_path) - 智能分析文档
4. ask_document(question, file_path) - 基于文档内容问答
5. batch_parse_documents(folder_path) - 批量解析文档
6. batch_intelligent_analysis(folder_path) - 批量智能分析
"""

            planning_response = self.llm_client.chat.completions.create(
                model=self.model or "qwen-plus",
                messages=[
                    {"role": "system", "content": available_tools},
                    {"role": "user", "content": f"我需要处理多个文档：{documents}，用户需求是：{question}。请制定详细的执行计划，根据用户需求选择合适的分析方式（可能是对比、综合、关系分析、信息提取等）。只能使用上述列出的工具。"}
                ],
                max_tokens=1000
            )

            plan = planning_response.choices[0].message.content
            print(f"📋 制定执行计划...")

            # 执行多文档处理
            document_results = {}

            for doc in documents:
                print(f"📄 处理: {doc}")
                file_path = f"test_documents/{doc}"

                try:
                    # 检查文档解析状态和缓存
                    parse_result = await self.call_mcp_tool("parse_document", {"file_path": file_path})

                    # 检查是否使用解析缓存
                    parse_text = parse_result if isinstance(parse_result, str) else str(parse_result)
                    is_cached = "[缓存]" in parse_text

                    if is_cached:
                        print(f"  ✅ 解析缓存")
                        # 使用解析缓存，但仍需获取文档内容用于LLM分析
                        document_results[doc] = {
                            "parse": parse_result,
                            "cached": True
                        }

                        # 获取缓存的文档内容用于后续LLM分析
                        try:
                            # 获取文档内容（从缓存）
                            content = await self.call_mcp_tool("ask_document", {
                                "question": "请提供这个文档的完整内容摘要，包括主要信息、关键点和结构",
                                "file_path": file_path
                            })
                            document_results[doc]["content"] = content
                        except Exception as e:
                            document_results[doc]["content"] = f"获取文档内容失败: {e}"

                    else:
                        print(f"  🔄 解析中...")
                        # 新解析文档
                        document_results[doc] = {
                            "parse": parse_result,
                            "cached": False
                        }

                        # 获取文档内容
                        try:
                            content = await self.call_mcp_tool("ask_document", {
                                "question": "请提供这个文档的完整内容摘要，包括主要信息、关键点和结构",
                                "file_path": file_path
                            })
                            document_results[doc]["content"] = content
                        except Exception as e:
                            document_results[doc]["content"] = f"获取文档内容失败: {e}"

                    # 更新上下文信息（最后处理的文档）
                    self.last_processed_document = doc

                except Exception as e:
                    print(f"  ❌ 处理失败: {e}")
                    document_results[doc] = {"error": str(e)}

            # 如果存在解析/读取失败，直接给出可解释的结果，避免LLM基于缺失内容“猜测”
            failed_docs = []
            for doc, results in document_results.items():
                parse_text = results.get("parse", "") if isinstance(results, dict) else ""
                content_text = results.get("content", "") if isinstance(results, dict) else ""

                # parse_document / ask_document 约定：错误以 "[错误]" 开头
                if isinstance(parse_text, str) and parse_text.strip().startswith("[错误]"):
                    failed_docs.append((doc, parse_text.strip()))
                elif isinstance(content_text, str) and content_text.strip().startswith("[错误]"):
                    failed_docs.append((doc, content_text.strip()))
                elif "不支持的文件格式" in str(parse_text) or "不支持的文件格式" in str(content_text):
                    failed_docs.append((doc, str(parse_text) or str(content_text)))

            if failed_docs:
                lines = ["📚 处理多文档请求", "", "## 多文档对比分析结果", "", f"用户需求：{question}", "", "以下文档无法解析，无法完成可靠的关系/对比分析："]
                for doc, err in failed_docs:
                    lines.append(f"- {doc}: {err}")
                lines.append("\n建议：安装/启用图像OCR（PaddleOCR），或将图片转为可复制文本/PDF 后再试。")
                return "\n".join(lines)

            # 基于所有文档结果进行智能分析
            print(f"🧠 智能分析中...")

            # 构建分析上下文（基于文档内容，不缓存LLM分析）
            analysis_context = []
            for doc, results in document_results.items():
                cached_status = "（使用解析缓存）" if results.get('cached', False) else "（新解析）"
                analysis_context.append(
                    f"文档 {doc}{cached_status}:\n内容: {results.get('content', '无法获取内容')}"
                )

            # LLM进行多文档智能分析（禁止在信息不足时臆测）
            analysis_response = self.llm_client.chat.completions.create(
                model=self.model or "qwen-plus",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"你是一个严谨的多文档分析专家。用户提供了多个文档：{documents}，用户需求是：{question}。"
                            "你必须只基于给定的文档内容进行分析；如果文档内容不足以支撑结论，请明确说明不确定/缺失的信息，并提出补充材料建议。"
                        )
                    },
                    {
                        "role": "user",
                        "content": f"文档内容（可能含摘要/提取结果）：\n\n{chr(10).join(analysis_context)}\n\n用户需求：{question}"
                    }
                ],
                max_tokens=2000
            )

            final_response = analysis_response.choices[0].message.content

            return (
                f"📚 处理多文档请求\n\n"
                f"## 多文档对比分析结果\n\n"
                f"处理的文档: {', '.join(documents)}\n"
                f"用户需求: {question}\n\n"
                f"{final_response}"
            )

        except Exception as e:
            print(f"❌ 多文档处理失败: {e}")
            return f"抱歉，多文档处理时出现了错误: {e}"

    async def show_welcome(self):
        """显示欢迎界面"""
        print("🤖 标准MCP智能文档处理助手")
        print("=" * 60)
        print("🎉 **全新体验！** 现在支持自然语言交互")
        print()
        print("💡 **使用示例**:")
        print("   📄 单文档: @专利.pdf，请问这个文档讲了什么？")
        print("   📊 单文档: @财务报告.xlsx，帮我分析一下财务状况")
        print("   🔍 多文档: @doc1.pdf @doc2.docx 这两个文档有什么关系？")
        print("   📋 多文档: @报告A.xlsx @报告B.xlsx @报告C.xlsx 综合分析趋势")
        print("   ❓ 一般问答: 什么是人工智能？")
        print()
        print("🚀 **智能特性**:")
        print("   ✅ 单文档深度分析")
        print("   ✅ 多文档智能处理（对比、综合、关系分析等）")
        print("   ✅ 上下文理解能力")
        print("   ✅ 智能缓存机制")
        print("   ✅ 自然语言交互")
        print()
        print("=" * 60)
        print("💬 **直接用自然语言告诉我您的需求！**")

    async def run_interactive(self):
        """运行交互式界面"""
        await self.show_welcome()
        
        while True:
            try:
                user_input = input("\n👤 您: ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['退出', 'quit', 'exit', 'q']:
                    print("\n👋 再见！感谢使用标准MCP智能文档处理助手！")
                    break
                
                print(f"\n🔄 正在处理您的请求...")
                result = await self.process_user_request(user_input)
                print(f"\n🤖 助手: {result}")
                
            except KeyboardInterrupt:
                print("\n\n👋 再见！")
                break
            except Exception as e:
                print(f"\n❌ 处理请求时出错: {e}")

async def main():
    """主程序入口"""
    client = StandardMCPDocumentClient()
    
    try:
        print("🚀 启动标准MCP智能文档处理系统...")
        
        # 连接到MCP服务器
        success = await client.connect_to_mcp_server()
        
        if success:
            print("🎉 系统启动成功！\n")
            await client.run_interactive()
        else:
            print("❌ 无法连接到MCP服务器，请确保服务器已启动")
            print("💡 启动服务器命令: python mcp_server.py")
        
    except Exception as e:
        print(f"❌ 系统启动失败: {e}")

if __name__ == "__main__":
    asyncio.run(main())
