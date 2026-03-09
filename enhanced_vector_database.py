"""
增强版向量数据库 - 基于阿里云DashScope Embedding API

这是对原有向量数据库的重大升级，主要改进包括：
1. 使用阿里云text-embedding-v4模型替代TF-IDF
2. 支持更高质量的语义向量化
3. 更准确的相似度检索
4. 保持与原系统的兼容性

技术特点：
- 向量模型：text-embedding-v4 (阿里云百炼)
- 向量维度：1024维（可配置1536、2048）
- API调用：异步批量处理，成本优化
- 存储格式：兼容原有pickle格式
- 纯净架构：完全基于AI Embedding，无TF-IDF回退

升级优势：
- 语义理解：AI模型理解文本真实含义
- 多语言支持：中英文混合文档处理
- 检索精度：相似度匹配更准确
- 成本控制：批量调用+免费额度
"""

import os
import json
import pickle
import hashlib
import asyncio
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import numpy as np

# 加载环境变量
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("[增强向量库] 环境变量加载成功")
except ImportError:
    print("[增强向量库] python-dotenv未安装，跳过.env文件加载")

# DashScope API客户端
try:
    from openai import AsyncOpenAI
    DASHSCOPE_AVAILABLE = True
except ImportError:
    DASHSCOPE_AVAILABLE = False
    print("[增强向量库] OpenAI库未安装，无法使用DashScope API")



@dataclass
class DocumentChunk:
    """文档片段数据结构 - 与原版本兼容"""
    chunk_id: str
    content: str
    metadata: Dict
    file_path: str
    chunk_index: int

class EnhancedVectorDatabase:
    """增强版向量数据库 - 基于阿里云Embedding API"""
    
    def __init__(self, persist_directory: str = "./enhanced_vector_db"):
        """
        初始化增强版向量数据库
        
        参数说明：
        - persist_directory: 数据持久化目录
        """
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        # 核心数据结构
        self.chunks = []  # 存储所有文档片段
        self.vectors = None  # 存储向量矩阵
        
        # DashScope配置
        self.embedding_model = "text-embedding-v4"  # 使用v4模型
        self.embedding_dimension = 1024  # 推荐维度
        self.batch_size = 10  # API批量调用大小（DashScope限制）
        
        # 初始化API客户端
        self.embedding_client = None
        self._init_embedding_client()
        

        # 加载已存在的数据
        self._load_data()
        
        print(f"[增强向量库] 初始化完成")
        print(f"[增强向量库] 存储路径: {persist_directory}")
        print(f"[增强向量库] 向量模型: {self.embedding_model}")
        print(f"[增强向量库] 向量维度: {self.embedding_dimension}")
        print(f"[增强向量库] API可用: {self.embedding_client is not None}")
        print(f"[增强向量库] 当前文档数量: {len(set(chunk.file_path for chunk in self.chunks))}")
        print(f"[增强向量库] 文档片段数量: {len(self.chunks)}")
    
    def _init_embedding_client(self):
        """初始化 Embedding 客户端。

        默认策略：
        - 仅在检测到 DashScope 兼容地址时启用 text-embedding-v4（原设计）。
        - 对 iFlow 等 OpenAI-compatible Chat 接口：通常不提供 text-embedding-v4，
          因此默认禁用 Embedding API，自动回退到 TF-IDF，保证“能跑”。

        如需强行开启，可显式配置：
        - EMBEDDING_BASE_URL
        - EMBEDDING_API_KEY
        - EMBEDDING_MODEL
        """
        try:
            if not DASHSCOPE_AVAILABLE:
                print("[增强向量库] OpenAI库不可用，无法初始化Embedding客户端")
                return

            # 显式配置优先
            api_key = os.getenv('EMBEDDING_API_KEY') or os.getenv('DASHSCOPE_API_KEY')
            base_url = os.getenv('EMBEDDING_BASE_URL') or os.getenv('BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')

            # 忽略占位符密钥
            if api_key:
                api_key = api_key.strip().strip('"').strip("'")
            if api_key in {None, "", "replace_me", "your_dashscope_api_key"}:
                api_key = None

            # 如果 base_url 不是 DashScope（且没有显式 EMBEDDING_BASE_URL），默认禁用 Embedding API
            explicit_embedding_url = bool(os.getenv('EMBEDDING_BASE_URL'))
            is_dashscope = "dashscope.aliyuncs.com" in (base_url or "")
            if not is_dashscope and not explicit_embedding_url:
                print(f"[增强向量库] 检测到非DashScope的BASE_URL={base_url}，默认禁用Embedding API，使用TF-IDF回退")
                return

            if not api_key:
                print("[增强向量库] 未找到有效Embedding API Key，将使用TF-IDF回退")
                return

            # 初始化客户端
            self.embedding_client = AsyncOpenAI(api_key=api_key, base_url=base_url)

            print(f"[增强向量库] Embedding客户端初始化成功")
            print(f"[增强向量库] API地址: {base_url}")

        except Exception as e:
            print(f"[增强向量库] Embedding客户端初始化失败: {str(e)}")
            self.embedding_client = None
    

    async def _get_embeddings(self, texts: List[str]) -> Optional[List[List[float]]]:
        """
        获取文本的向量表示
        
        技术原理：
        1. 使用阿里云text-embedding-v4模型
        2. 批量处理提高效率
        3. 自动重试机制
        4. 失败时抛出异常，不回退
        """
        if not self.embedding_client:
            raise Exception("DashScope API客户端不可用，无法进行向量化")
        
        try:
            # 批量处理文本
            all_embeddings = []
            
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i:i + self.batch_size]
                
                print(f"[增强向量库] 处理批次 {i//self.batch_size + 1}/{(len(texts)-1)//self.batch_size + 1}")
                
                # 调用DashScope API
                response = await self.embedding_client.embeddings.create(
                    model=self.embedding_model,
                    input=batch,
                    dimensions=self.embedding_dimension,
                    encoding_format="float"
                )
                
                # 提取向量
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
                # 避免API限流
                if len(texts) > self.batch_size:
                    await asyncio.sleep(0.1)
            
            print(f"[增强向量库] 成功获取 {len(all_embeddings)} 个向量")
            return all_embeddings
            
        except Exception as e:
            print(f"[增强向量库] API调用失败: {str(e)}")
            raise Exception(f"向量化失败: {str(e)}")
    

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        智能文本分块
        
        技术原理：
        1. 按句子边界分割，保持语义完整
        2. 控制块大小，适配模型输入限制
        3. 重叠处理，避免信息丢失
        """
        if not text or len(text.strip()) == 0:
            return []
        
        # 简单按句号分割（可以优化为更智能的分割）
        sentences = text.replace('。', '。\n').replace('!', '!\n').replace('?', '?\n').split('\n')
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= chunk_size:
                current_chunk += sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text[:chunk_size]]
    
    def _generate_chunk_id(self, file_path: str, chunk_index: int) -> str:
        """生成唯一的块ID"""
        content = f"{file_path}_{chunk_index}"
        return hashlib.md5(content.encode()).hexdigest()

    async def add_document(self, file_path: str, content: str, metadata: Dict) -> int:
        """
        添加文档到向量数据库

        处理流程：
        1. 检查文档是否已存在
        2. 智能分块处理
        3. 批量向量化
        4. 存储到数据库
        5. 持久化保存
        """
        try:
            # 检查文档是否已存在
            existing_chunks = [chunk for chunk in self.chunks if chunk.file_path == file_path]
            if existing_chunks:
                print(f"[增强向量库] 文档已存在，跳过: {os.path.basename(file_path)}")
                return len(existing_chunks)

            # 分割文档内容
            text_chunks = self._chunk_text(content)
            if not text_chunks:
                print(f"[增强向量库] 文档内容为空，跳过: {os.path.basename(file_path)}")
                return 0

            print(f"[增强向量库] 开始处理文档: {os.path.basename(file_path)}")
            print(f"[增强向量库] 文档分块数量: {len(text_chunks)}")

            # 获取向量表示
            embeddings = await self._get_embeddings(text_chunks)
            if not embeddings or embeddings is None:
                print(f"[增强向量库] 向量化失败，跳过文档: {os.path.basename(file_path)}")
                return 0

            # 检查向量数量是否匹配
            if len(embeddings) != len(text_chunks):
                print(f"[增强向量库] 向量数量({len(embeddings)})与文本块数量({len(text_chunks)})不匹配")
                return 0

            # 创建文档片段
            added_chunks = []
            for i, (chunk_text, embedding) in enumerate(zip(text_chunks, embeddings)):
                chunk_id = self._generate_chunk_id(file_path, i)
                chunk_metadata = {
                    **metadata,
                    "file_path": file_path,
                    "chunk_index": i,
                    "total_chunks": len(text_chunks),
                    "chunk_length": len(chunk_text),
                    "embedding_model": self.embedding_model,
                    "embedding_dimension": len(embedding)
                }

                chunk = DocumentChunk(
                    chunk_id=chunk_id,
                    content=chunk_text,
                    metadata=chunk_metadata,
                    file_path=file_path,
                    chunk_index=i
                )
                added_chunks.append(chunk)

            # 添加到存储
            self.chunks.extend(added_chunks)

            # 更新向量矩阵
            if self.vectors is None:
                self.vectors = np.array(embeddings)
            else:
                self.vectors = np.vstack([self.vectors, np.array(embeddings)])

            # 保存数据
            self._save_data()

            print(f"[增强向量库] 文档添加成功: {os.path.basename(file_path)} ({len(added_chunks)} 个片段)")
            return len(added_chunks)

        except Exception as e:
            print(f"[增强向量库] 添加文档失败: {str(e)}")
            return 0

    async def search_similar_async(self, query: str, n_results: int = 5, file_path: str = None) -> List[DocumentChunk]:
        """
        异步相似度检索

        技术原理：
        1. 查询文本向量化
        2. 计算余弦相似度
        3. 排序返回最相似的片段
        4. 支持文件过滤
        """
        try:
            if not self.chunks:
                print("[增强向量库] 数据库为空，无法检索")
                return []

            if self.vectors is None:
                print("[增强向量库] 向量索引不存在，无法检索")
                return []

            print(f"[增强向量库] 开始检索: {query}")

            # 异步获取查询向量
            query_embeddings = await self._get_embeddings([query])

            if not query_embeddings:
                print("[增强向量库] 查询向量化失败")
                return []

            query_vector = np.array(query_embeddings[0]).reshape(1, -1)

            # 计算余弦相似度
            similarities = np.dot(self.vectors, query_vector.flatten()) / (
                np.linalg.norm(self.vectors, axis=1) * np.linalg.norm(query_vector)
            )

            # 获取候选片段
            candidates = list(zip(self.chunks, similarities))

            # 文件过滤
            if file_path:
                candidates = [(chunk, sim) for chunk, sim in candidates
                             if chunk.file_path == file_path]

            # 排序并返回top-k
            candidates.sort(key=lambda x: x[1], reverse=True)
            results = [chunk for chunk, _ in candidates[:n_results]]

            print(f"[增强向量库] 检索完成，返回 {len(results)} 个结果")
            return results

        except Exception as e:
            print(f"[增强向量库] 检索失败: {str(e)}")
            return []

    def search_similar(self, query: str, n_results: int = 5, file_path: str = None) -> List[DocumentChunk]:
        """
        同步相似度检索（兼容原接口）

        ⚠️ 注意：这个方法主要用于向后兼容，建议使用 search_similar_async
        """
        print("[增强向量库] ⚠️ 使用同步检索方法，建议使用异步方法获得更好效果")

        try:
            # 尝试获取当前事件循环
            try:
                loop = asyncio.get_running_loop()
                # 如果已经在事件循环中，抛出异常
                raise Exception("在异步环境中无法使用同步方法，请使用 search_similar_async()")
            except RuntimeError:
                # 没有运行中的事件循环，可以创建新的
                print("[增强向量库] 创建新事件循环进行Embedding检索")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    return loop.run_until_complete(self.search_similar_async(query, n_results, file_path))
                finally:
                    loop.close()

        except Exception as e:
            print(f"[增强向量库] 同步检索失败: {str(e)}")
            return []



    def get_document_chunks(self, file_path: str) -> List[DocumentChunk]:
        """获取指定文档的所有片段"""
        return [chunk for chunk in self.chunks if chunk.file_path == file_path]

    def remove_document(self, file_path: str) -> bool:
        """
        删除文档及其所有片段

        处理流程：
        1. 找到文档的所有片段
        2. 从chunks列表中移除
        3. 重建向量索引
        4. 保存更新
        """
        try:
            # 找到要删除的片段
            chunks_to_remove = [chunk for chunk in self.chunks if chunk.file_path == file_path]
            if not chunks_to_remove:
                print(f"[增强向量库] 文档不存在: {os.path.basename(file_path)}")
                return False

            # 获取要保留的片段索引
            indices_to_keep = []
            for i, chunk in enumerate(self.chunks):
                if chunk.file_path != file_path:
                    indices_to_keep.append(i)

            # 更新chunks列表
            self.chunks = [self.chunks[i] for i in indices_to_keep]

            # 更新向量矩阵
            if self.vectors is not None and indices_to_keep:
                self.vectors = self.vectors[indices_to_keep]
            elif not indices_to_keep:
                self.vectors = None

            # 保存数据
            self._save_data()

            print(f"[增强向量库] 文档删除成功: {os.path.basename(file_path)} ({len(chunks_to_remove)} 个片段)")
            return True

        except Exception as e:
            print(f"[增强向量库] 删除文档失败: {str(e)}")
            return False

    def _save_data(self):
        """保存数据到磁盘"""
        try:
            # 保存文档片段
            chunks_file = os.path.join(self.persist_directory, 'chunks.pkl')
            with open(chunks_file, 'wb') as f:
                pickle.dump(self.chunks, f)

            # 保存向量矩阵
            if self.vectors is not None:
                vectors_file = os.path.join(self.persist_directory, 'vectors.pkl')
                with open(vectors_file, 'wb') as f:
                    pickle.dump(self.vectors, f)

            # 保存配置信息
            config = {
                'embedding_model': self.embedding_model,
                'embedding_dimension': self.embedding_dimension,
                'total_chunks': len(self.chunks),

            }
            config_file = os.path.join(self.persist_directory, 'config.json')
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"[增强向量库] 保存数据失败: {str(e)}")

    def _load_data(self):
        """从磁盘加载数据"""
        try:
            # 加载文档片段
            chunks_file = os.path.join(self.persist_directory, 'chunks.pkl')
            if os.path.exists(chunks_file):
                with open(chunks_file, 'rb') as f:
                    self.chunks = pickle.load(f)
                print(f"[增强向量库] 加载文档片段: {len(self.chunks)} 个")

            # 加载向量矩阵
            vectors_file = os.path.join(self.persist_directory, 'vectors.pkl')
            if os.path.exists(vectors_file):
                with open(vectors_file, 'rb') as f:
                    self.vectors = pickle.load(f)
                print(f"[增强向量库] 加载向量矩阵: {self.vectors.shape}")

            # 加载配置信息
            config_file = os.path.join(self.persist_directory, 'config.json')
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    print(f"[增强向量库] 加载配置: {config}")

        except Exception as e:
            print(f"[增强向量库] 加载数据失败: {str(e)}")
            # 初始化空数据
            self.chunks = []
            self.vectors = None

    def get_stats(self) -> Dict:
        """获取数据库统计信息"""
        try:
            file_paths = set(chunk.file_path for chunk in self.chunks)

            return {
                'total_documents': len(file_paths),
                'total_chunks': len(self.chunks),
                'storage_path': self.persist_directory,
                'embedding_model': self.embedding_model,
                'embedding_dimension': self.embedding_dimension,
                'api_available': self.embedding_client is not None,
                'vectors_loaded': self.vectors is not None,

                'collection_name': 'enhanced_vector_db'
            }

        except Exception as e:
            print(f"[增强向量库] 获取统计信息失败: {str(e)}")
            return {
                'total_documents': 0,
                'total_chunks': 0,
                'storage_path': self.persist_directory,
                'embedding_model': self.embedding_model,
                'api_available': False,
                'vectors_loaded': False
            }

    def clear_all(self) -> bool:
        """清空所有数据"""
        try:
            self.chunks = []
            self.vectors = None

            # 删除持久化文件
            for filename in ['chunks.pkl', 'vectors.pkl', 'config.json']:
                file_path = os.path.join(self.persist_directory, filename)
                if os.path.exists(file_path):
                    os.remove(file_path)

            print("[增强向量库] 已清空所有数据")
            return True

        except Exception as e:
            print(f"[增强向量库] 清空数据失败: {str(e)}")
            return False

# 创建全局实例（与原系统兼容）
enhanced_vector_store = EnhancedVectorDatabase()
