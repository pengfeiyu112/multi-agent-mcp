"""
智能Agent基础架构

实现基于RAG（Retrieval-Augmented Generation）架构的文档智能问答系统。
集成大语言模型，提供基于文档内容的智能分析和问答功能。

核心组件：
- BaseAgent：Agent基础抽象类
- DocumentQAAgent：文档问答Agent实现
- AgentResponse：统一的响应数据结构

技术特点：
- RAG架构：检索增强生成
- 多LLM支持：DashScope、OpenAI等
- 向量检索：基于相似度的文档片段检索
- 智能回退：LLM不可用时的基础问答
- 对话记忆：支持多轮对话上下文

LLM集成：
- 主要：阿里云DashScope + Qwen2.5-VL-32B
- 备用：OpenAI GPT系列模型
- 回退：基于关键词的基础问答
"""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional

# 加载环境变量
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("[Agent] 环境变量加载成功")
except ImportError:
    print("[Agent] python-dotenv未安装，跳过.env文件加载")

# LLM客户端
try:
    from openai import AsyncOpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

# 本地模块 - 使用增强版向量数据库适配器
from vector_database_adapter import vector_store

from document_parser import DocumentParser

@dataclass
class AgentResponse:
    """Agent响应数据结构"""
    success: bool
    content: str
    metadata: Dict = None
    error: str = None

class BaseAgent(ABC):
    """Agent基础类"""
    
    def __init__(self, name: str):
        self.name = name
        self.parser = DocumentParser()
        self.vector_store = vector_store

        # 初始化LLM客户端（支持OpenAI和DashScope）
        self.llm_client = None
        self.model_name = None
        self.api_provider = None

        if LLM_AVAILABLE:
            # 优先尝试DashScope配置
            dashscope_key = os.getenv('DASHSCOPE_API_KEY')
            base_url = os.getenv('BASE_URL')
            model = os.getenv('MODEL')

            # 忽略示例/占位符密钥，避免误触发 401
            if dashscope_key:
                dashscope_key = dashscope_key.strip().strip('"').strip("'")
            if dashscope_key in {"replace_me", "your_dashscope_api_key", ""}:
                dashscope_key = None

            if dashscope_key and base_url and model:
                try:
                    self.llm_client = AsyncOpenAI(
                        api_key=dashscope_key,
                        base_url=base_url
                    )
                    self.model_name = model
                    self.api_provider = "DashScope"
                    print(f"[{self.name}] DashScope客户端初始化成功，模型: {model}")
                except Exception as e:
                    print(f"[{self.name}] DashScope初始化失败: {str(e)}")

            # 回退到OpenAI兼容配置（支持自定义BASE_URL，如 iFlow/OneAPI 等）
            if not self.llm_client:
                openai_key = os.getenv('OPENAI_API_KEY')
                openai_base_url = os.getenv('OPENAI_BASE_URL')
                openai_model = os.getenv('OPENAI_MODEL') or os.getenv('MODEL')  # 允许复用MODEL

                if openai_key:
                    try:
                        client_kwargs = {"api_key": openai_key}
                        if openai_base_url:
                            client_kwargs["base_url"] = openai_base_url

                        self.llm_client = AsyncOpenAI(**client_kwargs)
                        self.model_name = openai_model or "gpt-3.5-turbo"
                        self.api_provider = "OpenAI-Compatible"
                        print(f"[{self.name}] OpenAI兼容客户端初始化成功，base_url={openai_base_url or 'default'}，模型: {self.model_name}")
                    except Exception as e:
                        print(f"[{self.name}] OpenAI兼容初始化失败: {str(e)}")
                else:
                    print(f"[{self.name}] 未找到API密钥配置")
        else:
            print(f"[{self.name}] OpenAI库未安装")
    
    @abstractmethod
    async def process(self, query: str, context: Dict = None) -> AgentResponse:
        """处理用户查询的抽象方法"""
        pass
    
    async def _call_llm(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 1500) -> Optional[str]:
        """调用LLM API（支持DashScope和OpenAI）"""
        if not self.llm_client or not self.model_name:
            return None

        try:
            print(f"[{self.name}] 调用{self.api_provider} API，模型: {self.model_name}")

            response = await self.llm_client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

            answer = response.choices[0].message.content
            print(f"[{self.name}] LLM回答长度: {len(answer)} 字符")
            return answer

        except Exception as e:
            print(f"[{self.name}] {self.api_provider} API调用失败: {str(e)}")
            return None
    
    def _format_error_response(self, error_msg: str) -> AgentResponse:
        """格式化错误响应"""
        return AgentResponse(
            success=False,
            content=f"[错误] {error_msg}",
            error=error_msg
        )
    
    def _format_success_response(self, content: str, metadata: Dict = None) -> AgentResponse:
        """格式化成功响应"""
        return AgentResponse(
            success=True,
            content=content,
            metadata=metadata or {}
        )

class DocumentQAAgent(BaseAgent):
    """文档问答Agent - 真正的RAG实现"""

    def __init__(self):
        super().__init__("DocumentQA")
        self.conversation_history = []
        self.fallback_enabled = True  # 是否启用回退机制
    
    async def process(self, query: str, context: Dict = None) -> AgentResponse:
        """处理文档问答查询 - 真正的RAG实现"""
        try:
            print(f"[{self.name}] 处理查询: {query}")

            file_path = context.get('file_path') if context else None

            # 步骤1: 确保文档已加载
            if file_path:
                await self._ensure_document_loaded(file_path)

            # 步骤2: 检索相关文档片段（Retrieval）
            # 使用异步检索以确保使用Embedding API
            similar_chunks_raw = await self._async_search_similar(
                query=query,
                n_results=5,
                file_path=file_path
            )

            # 转换为兼容格式
            similar_chunks = self._convert_chunks_to_dict(similar_chunks_raw)

            print(f"[{self.name}] 检索到 {len(similar_chunks)} 个相关片段")

            if not similar_chunks:
                # 如果没有找到相关内容，尝试更宽泛的搜索
                if not file_path:
                    # 全局搜索，降低要求
                    all_chunks = self.vector_store.get_all_chunks()
                    if all_chunks:
                        similar_chunks = all_chunks[:3]  # 取前3个
                        print(f"[{self.name}] 回退到全局搜索，获得 {len(similar_chunks)} 个片段")

                if not similar_chunks:
                    # 如果指定了文件但向量检索为空（例如 Embedding API 不可用/被禁用），
                    # 直接退化为“全量文档上下文 + LLM”模式，确保可用性。
                    if file_path and os.path.exists(file_path) and self.llm_client:
                        try:
                            parsed = await self.parser.parse_document(file_path)
                            raw_text = (parsed.text_content or "").strip()
                            if raw_text:
                                # 控制上下文长度，避免超长输入
                                raw_text = raw_text[:12000]
                                messages = [
                                    {"role": "system", "content": "你是一个专业的文档分析助手。请基于用户提供的文档内容回答问题，避免编造。用中文回答。"},
                                    {"role": "user", "content": f"文档内容（截断版）：\n{raw_text}\n\n用户问题：{query}"},
                                ]
                                answer = await self._call_llm(messages, temperature=0.3, max_tokens=1500)
                                if answer:
                                    return self._format_success_response(
                                        answer,
                                        metadata={
                                            'method': 'direct_document_context',
                                            'provider': self.api_provider,
                                            'model': self.model_name,
                                            'note': '向量检索为空，已回退为直接文档上下文模式'
                                        }
                                    )
                        except Exception as e:
                            print(f"[{self.name}] 直接文档上下文模式失败: {e}")

                    return self._format_error_response("未找到相关文档内容，请先加载文档到向量数据库")

            # 步骤3: 构建上下文
            context_text = self._build_context_for_llm(similar_chunks)

            # 步骤4: 生成回答（Generation）
            if self.llm_client:
                # 使用大模型生成智能回答
                answer = await self._generate_smart_answer(query, similar_chunks)
                if answer:
                    # 保存对话历史
                    self.conversation_history.append({
                        'query': query,
                        'answer': answer,
                        'context_files': [chunk['metadata'].get('file_path') for chunk in similar_chunks],
                        'method': 'ai_generated',
                        'provider': self.api_provider
                    })

                    return self._format_success_response(
                        answer,
                        metadata={
                            'method': 'ai_generated',
                            'provider': self.api_provider,
                            'model': self.model_name,
                            'source_chunks': len(similar_chunks),
                            'context_files': list(set([chunk['metadata'].get('file_path') for chunk in similar_chunks]))
                        }
                    )

            # 步骤5: 回退机制
            if self.fallback_enabled:
                fallback_answer = await self._generate_fallback_answer(query, similar_chunks)
                return self._format_success_response(
                    fallback_answer,
                    metadata={
                        'method': 'fallback',
                        'source_chunks': len(similar_chunks),
                        'context_files': list(set([chunk['metadata'].get('file_path') for chunk in similar_chunks])),
                        'note': 'OpenAI API不可用，使用回退机制'
                    }
                )
            else:
                return self._format_error_response("OpenAI API不可用，且回退机制已禁用")

        except Exception as e:
            print(f"[{self.name}] 处理失败: {str(e)}")
            return self._format_error_response(f"问答处理失败: {str(e)}")
    
    async def _ensure_document_loaded(self, file_path: str):
        """确保文档已加载到向量数据库"""
        try:
            # 检查文档是否已在向量数据库中
            existing_chunks = self.vector_store.get_document_chunks(file_path)
            if existing_chunks:
                return
            
            # 解析并加载文档
            if os.path.exists(file_path):
                content = await self.parser.parse_document(file_path)
                await self.vector_store.add_document(
                    file_path=file_path,
                    content=content.text_content,
                    metadata={
                        'file_type': content.file_type,
                        'tables_count': len(content.tables),
                        'file_size': content.metadata.get('file_size', 0)
                    }
                )
                print(f"[{self.name}] 文档已加载到向量数据库: {os.path.basename(file_path)}")
            
        except Exception as e:
            print(f"[{self.name}] 加载文档失败: {str(e)}")

    def _get_all_available_chunks(self, file_path: str = None) -> List[Dict]:
        """获取所有可用的文档片段"""
        try:
            if file_path:
                return self.vector_store.get_document_chunks(file_path)
            else:
                # 获取所有文档的一些片段
                stats = self.vector_store.get_stats()
                if stats.get('total_chunks', 0) > 0:
                    # 简单实现：返回向量存储中的前几个片段
                    all_chunks = []
                    for chunk in self.vector_store.chunks[:5]:  # 取前5个
                        all_chunks.append({
                            'id': chunk.chunk_id,
                            'content': chunk.content,
                            'metadata': chunk.metadata
                        })
                    return all_chunks
                return []
        except Exception as e:
            print(f"[{self.name}] 获取文档片段失败: {str(e)}")
            return []

    def _convert_chunks_to_dict(self, chunks) -> List[Dict]:
        """
        将DocumentChunk对象转换为字典格式（兼容性适配）

        支持两种格式：
        1. 新的DocumentChunk dataclass
        2. 原有的字典格式
        """
        converted_chunks = []

        for chunk in chunks:
            if hasattr(chunk, 'content'):  # 新的DocumentChunk格式
                chunk_dict = {
                    'content': chunk.content,
                    'metadata': chunk.metadata,
                    'file_path': chunk.file_path,
                    'chunk_index': chunk.chunk_index,
                    'chunk_id': chunk.chunk_id
                }
            else:  # 原有的字典格式
                chunk_dict = chunk

            converted_chunks.append(chunk_dict)

        return converted_chunks

    async def _async_search_similar(self, query: str, n_results: int = 5, file_path: str = None):
        """
        异步相似度检索

        优先使用增强版的异步检索，确保使用Embedding API而不是TF-IDF回退
        """
        try:
            # 检查是否有异步检索方法
            if hasattr(self.vector_store, 'search_similar_async'):
                print(f"[{self.name}] 使用异步Embedding检索")
                return await self.vector_store.search_similar_async(query, n_results, file_path)

            # 检查是否是增强版数据库
            elif hasattr(self.vector_store, 'active_db') and hasattr(self.vector_store.active_db, 'search_similar_async'):
                print(f"[{self.name}] 使用增强版异步检索")
                return await self.vector_store.active_db.search_similar_async(query, n_results, file_path)

            # 回退到同步方法（会触发TF-IDF）
            else:
                print(f"[{self.name}] 回退到同步检索")
                return self.vector_store.search_similar(query, n_results, file_path)

        except Exception as e:
            print(f"[{self.name}] 异步检索失败: {str(e)}")
            # 最终回退
            return self.vector_store.search_similar(query, n_results, file_path)

    def _build_context_for_llm(self, chunks: List[Dict]) -> str:
        """为LLM构建上下文文本"""
        if not chunks:
            return ""

        context_parts = []
        for i, chunk in enumerate(chunks):
            file_name = os.path.basename(chunk['metadata'].get('file_path', '未知文档'))
            context_parts.append(f"文档片段{i+1}（来源：{file_name}）：\n{chunk['content']}")

        return "\n\n".join(context_parts)

    async def _generate_smart_answer(self, query: str, chunks: List[Dict]) -> Optional[str]:
        """使用大模型生成智能回答"""
        if not chunks:
            return None

        # 构建上下文
        context_text = self._build_context_for_llm(chunks)

        # 构建提示词
        system_prompt = """你是一个专业的文档分析助手。请基于提供的文档内容回答用户问题。

要求：
1. 仔细阅读提供的文档片段
2. 基于文档内容给出准确、有用的回答
3. 如果文档中没有直接相关的信息，请说明并尽量提供相关的内容
4. 回答要自然、友好，就像在和用户对话
5. 可以适当总结和整理信息，让回答更清晰
6. 使用中文回答

注意：只基于提供的文档内容回答，不要编造信息。"""

        user_prompt = f"""文档内容：
{context_text}

用户问题：{query}

请基于上述文档内容回答用户的问题。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        return await self._call_llm(messages, temperature=0.3, max_tokens=1500)

    async def _generate_fallback_answer(self, query: str, chunks: List[Dict]) -> str:
        """生成回退回答（当LLM不可用时）"""
        if not chunks:
            return "抱歉，我没有找到相关的文档内容来回答您的问题。请确保已经加载了相关文档。"

        # 构建基于文档内容的回答
        context_text = self._build_context_for_llm(chunks)

        # 简单的模板回答，但包含实际文档内容
        answer = f"基于文档内容，我找到了以下相关信息：\n\n{context_text[:800]}"

        if len(context_text) > 800:
            answer += "\n\n[内容较长，已截取主要部分]"

        answer += f"\n\n💡 提示：配置LLM API可获得更智能的回答。"

        return answer
    


    
    def get_conversation_history(self) -> List[Dict]:
        """获取对话历史"""
        return self.conversation_history.copy()
    
    def clear_conversation_history(self):
        """清空对话历史"""
        self.conversation_history.clear()

# 全局Agent实例
document_qa_agent = DocumentQAAgent()
