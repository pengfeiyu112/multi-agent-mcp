"""
轻量级向量数据库

基于scikit-learn和TF-IDF的轻量级向量存储实现，为RAG系统提供文档检索功能。
不依赖外部向量数据库，使用本地文件存储，适合中小型项目。

主要功能：
- 文档向量化：使用TF-IDF算法将文档转换为向量
- 相似度检索：基于余弦相似度的文档片段检索
- 持久化存储：使用pickle进行本地存储
- 增量更新：支持动态添加和删除文档
- 元数据管理：支持丰富的文档元数据

技术特点：
- 轻量级：无需外部数据库依赖
- 高效：基于成熟的scikit-learn算法
- 可扩展：支持自定义向量化策略
- 稳定：完善的错误处理和回退机制

适用场景：
- 中小型文档集合（<10000个文档）
- 快速原型开发
- 本地部署环境
- 教学和学习项目
"""

import os
import json
import pickle
import hashlib
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

import numpy as np

# 导入scikit-learn组件
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

@dataclass
class DocumentChunk:
    """文档片段数据结构"""
    chunk_id: str
    content: str
    metadata: Dict
    file_path: str
    chunk_index: int

class VectorDatabase:
    """简化版向量存储"""
    
    def __init__(self, persist_directory: str = "./simple_vector_db"):
        """初始化向量存储"""
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        self.chunks = []  # 存储所有文档片段
        self.vectorizer = None
        self.vectors = None
        
        if SKLEARN_AVAILABLE:
            self.vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words=None,  # 不使用英文停用词，因为我们处理中文
                ngram_range=(1, 2)
            )
        
        # 加载已存在的数据
        self._load_data()
        
        print(f"[向量库] 简化版向量存储初始化完成")
        print(f"[向量库] 存储路径: {persist_directory}")
        print(f"[向量库] 当前文档数量: {len(set(chunk.file_path for chunk in self.chunks))}")
        print(f"[向量库] 文档片段数量: {len(self.chunks)}")
    
    def _generate_chunk_id(self, file_path: str, chunk_index: int) -> str:
        """生成文档片段唯一ID"""
        content = f"{file_path}_{chunk_index}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """将文本分割成片段"""
        if not text or len(text) <= chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # 如果不是最后一个片段，尝试在句号或换行符处分割
            if end < len(text):
                # 寻找最近的句号或换行符
                for i in range(end, max(start + chunk_size // 2, end - 100), -1):
                    if text[i] in '.。\n':
                        end = i + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap if end < len(text) else end
        
        return chunks
    
    def _save_data(self):
        """保存数据到磁盘"""
        try:
            data_file = os.path.join(self.persist_directory, "chunks.pkl")
            with open(data_file, 'wb') as f:
                pickle.dump(self.chunks, f)
            
            if self.vectors is not None:
                vectors_file = os.path.join(self.persist_directory, "vectors.pkl")
                with open(vectors_file, 'wb') as f:
                    pickle.dump(self.vectors, f)
            
            if self.vectorizer is not None:
                vectorizer_file = os.path.join(self.persist_directory, "vectorizer.pkl")
                with open(vectorizer_file, 'wb') as f:
                    pickle.dump(self.vectorizer, f)
                    
        except Exception as e:
            print(f"[向量库] 保存数据失败: {str(e)}")
    
    def _load_data(self):
        """从磁盘加载数据"""
        try:
            data_file = os.path.join(self.persist_directory, "chunks.pkl")
            if os.path.exists(data_file):
                with open(data_file, 'rb') as f:
                    self.chunks = pickle.load(f)
            
            vectors_file = os.path.join(self.persist_directory, "vectors.pkl")
            if os.path.exists(vectors_file):
                with open(vectors_file, 'rb') as f:
                    self.vectors = pickle.load(f)
            
            vectorizer_file = os.path.join(self.persist_directory, "vectorizer.pkl")
            if os.path.exists(vectorizer_file):
                with open(vectorizer_file, 'rb') as f:
                    self.vectorizer = pickle.load(f)
                    
        except Exception as e:
            print(f"[向量库] 加载数据失败: {str(e)}")
    
    def _rebuild_vectors(self):
        """重建向量索引"""
        if not SKLEARN_AVAILABLE or not self.chunks:
            return
        
        try:
            # 提取所有文本内容
            texts = [chunk.content for chunk in self.chunks]
            
            # 重新训练向量化器并转换文本
            self.vectors = self.vectorizer.fit_transform(texts)
            
            print(f"[向量库] 重建向量索引完成，共 {len(texts)} 个片段")
            
        except Exception as e:
            print(f"[向量库] 重建向量索引失败: {str(e)}")
    
    async def add_document(self, file_path: str, content: str, metadata: Dict) -> int:
        """添加文档到向量存储"""
        try:
            # 检查文档是否已存在
            existing_chunks = [chunk for chunk in self.chunks if chunk.file_path == file_path]
            if existing_chunks:
                print(f"[向量库] 文档已存在，跳过: {os.path.basename(file_path)}")
                return len(existing_chunks)
            
            # 分割文档内容
            text_chunks = self._chunk_text(content)
            if not text_chunks:
                print(f"[向量库] 文档内容为空，跳过: {os.path.basename(file_path)}")
                return 0
            
            # 创建文档片段
            added_chunks = []
            for i, chunk_text in enumerate(text_chunks):
                chunk_id = self._generate_chunk_id(file_path, i)
                chunk_metadata = {
                    **metadata,
                    "file_path": file_path,
                    "chunk_index": i,
                    "total_chunks": len(text_chunks),
                    "chunk_length": len(chunk_text)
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
            
            # 重建向量索引
            self._rebuild_vectors()
            
            # 保存数据
            self._save_data()
            
            print(f"[向量库] 添加文档: {os.path.basename(file_path)} ({len(added_chunks)} 个片段)")
            return len(added_chunks)
            
        except Exception as e:
            print(f"[向量库] 添加文档失败: {str(e)}")
            return 0
    
    def search_similar(self, query: str, n_results: int = 5, file_path: str = None) -> List[Dict]:
        """搜索相似文档片段"""
        try:
            if not self.chunks:
                return []
            
            # 过滤指定文件的片段
            search_chunks = self.chunks
            if file_path:
                search_chunks = [chunk for chunk in self.chunks if chunk.file_path == file_path]
            
            if not search_chunks:
                return []
            
            # 如果没有sklearn，使用简单的关键词匹配
            if not SKLEARN_AVAILABLE or self.vectors is None:
                return self._simple_keyword_search(query, search_chunks, n_results)
            
            # 使用TF-IDF向量搜索
            query_vector = self.vectorizer.transform([query])
            
            # 计算相似度
            if file_path:
                # 需要重新计算指定文件的向量
                file_texts = [chunk.content for chunk in search_chunks]
                file_vectors = self.vectorizer.transform(file_texts)
                similarities = cosine_similarity(query_vector, file_vectors)[0]
                chunk_indices = list(range(len(search_chunks)))
            else:
                similarities = cosine_similarity(query_vector, self.vectors)[0]
                chunk_indices = list(range(len(self.chunks)))
                search_chunks = self.chunks
            
            # 获取最相似的片段
            top_indices = np.argsort(similarities)[::-1][:n_results]

            print(f"[向量库] TF-IDF搜索: '{query}'")
            print(f"[向量库] 相似度分数: {similarities}")
            print(f"[向量库] 排序后索引: {top_indices}")

            results = []
            for idx in top_indices:
                # 降低阈值，允许相似度为0的结果也返回
                if similarities[idx] >= 0:  # 改为 >= 0
                    chunk = search_chunks[idx]
                    results.append({
                        'id': chunk.chunk_id,
                        'content': chunk.content,
                        'metadata': chunk.metadata,
                        'similarity': float(similarities[idx])
                    })

            print(f"[向量库] 返回 {len(results)} 个TF-IDF搜索结果")
            return results
            
        except Exception as e:
            print(f"[向量库] 搜索失败: {str(e)}")
            return []
    
    def _simple_keyword_search(self, query: str, chunks: List[DocumentChunk], n_results: int) -> List[Dict]:
        """简单的关键词搜索（回退方案）"""
        query_keywords = query.lower().split()
        scored_chunks = []

        print(f"[向量库] 关键词搜索: '{query}' -> {query_keywords}")
        print(f"[向量库] 搜索范围: {len(chunks)} 个片段")

        for chunk in chunks:
            content_lower = chunk.content.lower()
            score = sum(1 for keyword in query_keywords if keyword in content_lower)

            print(f"[向量库] 片段匹配: '{chunk.content[:30]}...' -> 分数: {score}")

            # 降低匹配门槛，即使分数为0也可能包含相关内容
            scored_chunks.append((chunk, score))

        # 按分数排序，但即使分数为0也返回一些结果
        scored_chunks.sort(key=lambda x: x[1], reverse=True)

        results = []
        for chunk, score in scored_chunks[:n_results]:
            results.append({
                'id': chunk.chunk_id,
                'content': chunk.content,
                'metadata': chunk.metadata,
                'similarity': score / max(len(query_keywords), 1)  # 归一化分数，避免除零
            })

        print(f"[向量库] 返回 {len(results)} 个搜索结果")
        return results
    
    def get_document_chunks(self, file_path: str) -> List[Dict]:
        """获取指定文档的所有片段"""
        try:
            file_chunks = [chunk for chunk in self.chunks if chunk.file_path == file_path]
            file_chunks.sort(key=lambda x: x.chunk_index)

            results = []
            for chunk in file_chunks:
                results.append({
                    'id': chunk.chunk_id,
                    'content': chunk.content,
                    'metadata': chunk.metadata
                })

            return results

        except Exception as e:
            print(f"[向量库] 获取文档片段失败: {str(e)}")
            return []

    def get_all_chunks(self) -> List[Dict]:
        """获取所有文档片段"""
        try:
            results = []
            for chunk in self.chunks:
                results.append({
                    'id': chunk.chunk_id,
                    'content': chunk.content,
                    'metadata': chunk.metadata
                })

            return results

        except Exception as e:
            print(f"[向量库] 获取所有片段失败: {str(e)}")
            return []
    
    def delete_document(self, file_path: str) -> bool:
        """删除指定文档的所有片段"""
        try:
            original_count = len(self.chunks)
            self.chunks = [chunk for chunk in self.chunks if chunk.file_path != file_path]
            deleted_count = original_count - len(self.chunks)
            
            if deleted_count > 0:
                # 重建向量索引
                self._rebuild_vectors()
                # 保存数据
                self._save_data()
                print(f"[向量库] 删除文档: {os.path.basename(file_path)} ({deleted_count} 个片段)")
                return True
            else:
                print(f"[向量库] 文档不存在: {os.path.basename(file_path)}")
                return False
                
        except Exception as e:
            print(f"[向量库] 删除文档失败: {str(e)}")
            return False
    
    def get_stats(self) -> Dict:
        """获取向量存储统计信息"""
        try:
            file_paths = set(chunk.file_path for chunk in self.chunks)
            
            return {
                'total_documents': len(file_paths),
                'total_chunks': len(self.chunks),
                'storage_path': self.persist_directory,
                'vectorizer_available': SKLEARN_AVAILABLE,
                'vectors_built': self.vectors is not None
            }
            
        except Exception as e:
            print(f"[向量库] 获取统计信息失败: {str(e)}")
            return {
                'total_documents': 0,
                'total_chunks': 0,
                'storage_path': self.persist_directory,
                'vectorizer_available': False,
                'vectors_built': False
            }
    
    def clear_all(self) -> bool:
        """清空所有数据"""
        try:
            self.chunks = []
            self.vectors = None
            
            # 删除持久化文件
            for filename in ['chunks.pkl', 'vectors.pkl', 'vectorizer.pkl']:
                file_path = os.path.join(self.persist_directory, filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
            
            print("[向量库] 已清空所有数据")
            return True
            
        except Exception as e:
            print(f"[向量库] 清空数据失败: {str(e)}")
            return False

# 全局向量数据库实例
vector_store = VectorDatabase()
