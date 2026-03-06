"""
向量数据库适配器 - 系统集成模块

这个模块提供了一个统一的接口，让现有系统能够无缝切换到增强版向量数据库。
支持渐进式升级，保证系统稳定性。

核心功能：
1. 统一接口：兼容原有vector_database.py的所有接口
2. 智能切换：根据配置自动选择使用原版或增强版
3. 数据迁移：支持从原版数据库迁移到增强版
4. 回退机制：增强版不可用时自动回退到原版
5. 性能监控：记录两个版本的性能对比

使用方式：
1. 直接替换：from vector_database_adapter import vector_store
2. 配置切换：设置环境变量 USE_ENHANCED_VECTOR_DB=true
3. 渐进升级：先测试，再全面切换

技术特点：
- 零停机升级：不影响现有功能
- 向后兼容：完全兼容原有接口
- 智能选择：根据环境自动选择最佳方案
- 数据保护：支持数据备份和恢复
"""

import os
import time
import json
from typing import List, Dict, Optional
from dataclasses import dataclass

# 加载环境变量
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# 导入增强版向量数据库
try:
    from enhanced_vector_database import EnhancedVectorDatabase, DocumentChunk
    ENHANCED_DB_AVAILABLE = True
except ImportError:
    ENHANCED_DB_AVAILABLE = False
    print("[适配器] 增强版向量数据库不可用")

@dataclass
class PerformanceMetrics:
    """性能指标数据结构"""
    operation: str
    duration: float
    success: bool
    database_type: str
    timestamp: float

class VectorDatabaseAdapter:
    """
    简化版向量数据库适配器

    升级完成后的简化版本，直接使用增强版向量数据库
    保持接口兼容性，但移除了对老版本的支持
    """

    def __init__(self, persist_directory: str = "./enhanced_vector_db"):
        """
        初始化适配器

        参数：
        - persist_directory: 数据存储目录
        """
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)

        # 性能监控
        self.performance_metrics = []

        # 直接使用增强版数据库
        self.enhanced_db = None
        self.active_db = None

        self._initialize_database()

        print(f"[适配器] 增强版向量数据库适配器初始化完成")
        print(f"[适配器] 数据库类型: {type(self.active_db).__name__}")
        print(f"[适配器] 存储目录: {persist_directory}")
    
    def _initialize_database(self):
        """初始化增强版数据库"""
        try:
            if not ENHANCED_DB_AVAILABLE:
                raise Exception("增强版向量数据库不可用")

            # 初始化增强版数据库
            self.enhanced_db = EnhancedVectorDatabase(self.persist_directory)
            self.active_db = self.enhanced_db

            print("[适配器] 增强版数据库初始化成功")

        except Exception as e:
            print(f"[适配器] 数据库初始化失败: {str(e)}")
            raise Exception(f"增强版向量数据库初始化失败: {str(e)}")
    
    def _record_performance(self, operation: str, duration: float, success: bool):
        """记录性能指标"""
        metric = PerformanceMetrics(
            operation=operation,
            duration=duration,
            success=success,
            database_type="enhanced",
            timestamp=time.time()
        )
        self.performance_metrics.append(metric)
        
        # 保持最近100条记录
        if len(self.performance_metrics) > 100:
            self.performance_metrics = self.performance_metrics[-100:]
    
    async def add_document(self, file_path: str, content: str, metadata: Dict) -> int:
        """添加文档到增强版向量数据库"""
        start_time = time.time()
        success = False
        result = 0

        try:
            result = await self.enhanced_db.add_document(file_path, content, metadata)
            success = True

        except Exception as e:
            print(f"[适配器] 添加文档失败: {str(e)}")

        finally:
            duration = time.time() - start_time
            self._record_performance("add_document", duration, success)

        return result
    
    def search_similar(self, query: str, n_results: int = 5, file_path: str = None) -> List[DocumentChunk]:
        """相似度检索（同步接口，建议使用异步版本）"""
        start_time = time.time()
        success = False
        results = []

        try:
            results = self.enhanced_db.search_similar(query, n_results, file_path)
            success = True

        except Exception as e:
            print(f"[适配器] 检索失败: {str(e)}")

        finally:
            duration = time.time() - start_time
            self._record_performance("search_similar", duration, success)

        return results

    async def search_similar_async(self, query: str, n_results: int = 5, file_path: str = None) -> List[DocumentChunk]:
        """异步相似度检索（使用Embedding API）"""
        start_time = time.time()
        success = False
        results = []

        try:
            print(f"[适配器] 使用增强版异步Embedding检索")
            results = await self.enhanced_db.search_similar_async(query, n_results, file_path)
            success = True

        except Exception as e:
            print(f"[适配器] 异步检索失败: {str(e)}")

        finally:
            duration = time.time() - start_time
            self._record_performance("search_similar_async", duration, success)

        return results
    
    def get_document_chunks(self, file_path: str) -> List[DocumentChunk]:
        """获取文档片段"""
        return self.enhanced_db.get_document_chunks(file_path)

    def remove_document(self, file_path: str) -> bool:
        """删除文档"""
        return self.enhanced_db.remove_document(file_path)

    def get_stats(self) -> Dict:
        """获取统计信息"""
        base_stats = self.enhanced_db.get_stats()

        # 添加适配器信息
        adapter_stats = {
            'adapter_version': '2.0.0',
            'database_type': 'enhanced_only',
            'performance_records': len(self.performance_metrics)
        }

        return {**base_stats, **adapter_stats}

    def clear_all(self) -> bool:
        """清空所有数据"""
        return self.enhanced_db.clear_all()
    
    def get_performance_report(self) -> Dict:
        """获取性能报告"""
        if not self.performance_metrics:
            return {"message": "暂无性能数据"}
        
        # 按操作类型分组统计
        operations = {}
        for metric in self.performance_metrics:
            op = metric.operation
            if op not in operations:
                operations[op] = {
                    'count': 0,
                    'total_duration': 0,
                    'success_count': 0,
                    'avg_duration': 0,
                    'success_rate': 0
                }
            
            operations[op]['count'] += 1
            operations[op]['total_duration'] += metric.duration
            if metric.success:
                operations[op]['success_count'] += 1
        
        # 计算平均值和成功率
        for op_stats in operations.values():
            op_stats['avg_duration'] = op_stats['total_duration'] / op_stats['count']
            op_stats['success_rate'] = op_stats['success_count'] / op_stats['count']
        
        return {
            'database_type': "enhanced",
            'total_operations': len(self.performance_metrics),
            'operations': operations,
            'overall_success_rate': sum(1 for m in self.performance_metrics if m.success) / len(self.performance_metrics)
        }
    
# 创建全局适配器实例
vector_store = VectorDatabaseAdapter()
