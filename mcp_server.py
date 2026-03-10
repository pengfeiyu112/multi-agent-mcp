#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能文档处理MCP服务器

提供基于MCP协议的文档处理服务，集成RAG架构的智能问答功能。
支持多种文档格式解析、内容提取、智能分析和问答。

主要功能：
- 文档解析：支持Word、Excel、PDF、PowerPoint、Markdown、TXT、图像OCR等格式
- 智能分析：基于AI的文档内容深度分析
- 智能问答：基于RAG架构的文档内容问答
- 批量处理：支持文件夹批量文档处理
- 向量存储：自动将文档内容加载到向量数据库

技术栈：
- MCP协议：Model Context Protocol
- RAG架构：Retrieval-Augmented Generation
- LLM集成：阿里云DashScope + Qwen2.5-VL-32B
- 向量数据库：基于scikit-learn的轻量级实现
- OCR识别：PaddleOCR图像文字识别
"""

import sys
import os
import glob
from datetime import datetime

# 设置标准输出编码为UTF-8，避免MCP客户端编码错误
import locale
import io

try:
    # 设置系统编码
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'C.UTF-8')
    except:
        pass

# 强制设置标准输出为UTF-8
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')

    # 重定向标准输出，确保UTF-8编码
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
except Exception as e:
    pass

# 设置环境变量，禁用可能产生编码问题的输出
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['LANG'] = 'en_US.UTF-8'

# 设置环境变量确保UTF-8编码
os.environ['PYTHONIOENCODING'] = 'utf-8'
import json
import glob
from datetime import datetime
from typing import Dict, List, Optional

# 第三方库
from fastmcp import FastMCP
from dotenv import load_dotenv

# 本地模块
from document_parser import DocumentParser

# 加载环境变量
load_dotenv()

# 配置 LLM 环境变量（从 .env / 系统环境变量读取；禁止硬编码密钥）
# 兼容 OpenAI SDK 的 base_url 形态（DashScope compatible-mode）
os.environ.setdefault('BASE_URL', os.getenv('BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1'))
os.environ.setdefault('MODEL', os.getenv('MODEL', 'qwen2.5-vl-32b-instruct'))
# DASHSCOPE_API_KEY / OPENAI_API_KEY 等密钥必须由环境变量提供

# 初始化Agent功能 - 使用增强版向量数据库
try:
    from agent_base import document_qa_agent
    from vector_database_adapter import vector_store

    AGENT_AVAILABLE = True
    print("[MCP服务器] Agent智能功能已加载")
    print(f"[MCP服务器] LLM提供商: {document_qa_agent.api_provider}")
    print(f"[MCP服务器] 模型: {document_qa_agent.model_name}")

    # 显示向量数据库信息
    db_stats = vector_store.get_stats()
    print(f"[MCP服务器] 向量数据库: 增强版")
    print(f"[MCP服务器] Embedding模型: {db_stats.get('embedding_model', 'text-embedding-v4')}")
    print(f"[MCP服务器] 向量维度: {db_stats.get('embedding_dimension', 1024)}")

except ImportError as e:
    AGENT_AVAILABLE = False
    print(f"[MCP服务器] Agent功能不可用: {str(e)}")

# 数据分析和报告生成功能已移除，统一使用通用智能分析

# 初始化通用分析功能
try:
    from universal_analyzer import universal_analyzer, UNIVERSAL_ANALYZER_AVAILABLE
    if UNIVERSAL_ANALYZER_AVAILABLE:
        print("[MCP服务器] 通用文档分析功能已加载")
    else:
        print("[MCP服务器] 通用文档分析功能不可用")
except ImportError as e:
    UNIVERSAL_ANALYZER_AVAILABLE = False
    print(f"[MCP服务器] 通用文档分析功能导入失败: {str(e)}")

# 配置目录
DOCUMENT_DIR = "document_library"
ANALYSIS_DIR = "analysis_reports"
PARSED_DIR = "parsed_documents"
CACHE_DIR = "document_cache"

def ensure_directories():
    """确保所有必要的目录存在"""
    directories = [DOCUMENT_DIR, ANALYSIS_DIR, PARSED_DIR, CACHE_DIR]
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"[MCP服务器] 创建目录: {directory}")

# 初始化目录
ensure_directories()

# 初始化MCP服务器和文档解析器
mcp = FastMCP("Intelligent Document Processing Server with Resources and Prompts")
parser = DocumentParser()

@mcp.tool()
async def parse_document(file_path: str) -> str:
    """
    智能解析本地文档文件 - 支持缓存机制

    参数:
        file_path (str): 文档文件路径

    返回:
        str: 解析结果
    """
    try:
        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return f"[错误] 文件不存在: {file_path}"

        # 检查文件格式是否支持
        if not parser.is_supported(file_path):
            ext = os.path.splitext(file_path)[1].lower()
            supported_formats = list(parser.supported_formats.keys())
            return f"[错误] 不支持的文件格式: {ext}\n支持的格式: {', '.join(supported_formats)}"

        # 🚀 智能缓存检查
        file_stat = os.stat(file_path)
        file_mtime = file_stat.st_mtime
        file_size = file_stat.st_size

        # 检查是否有缓存的解析结果
        output_dir = "./parsed_documents"
        os.makedirs(output_dir, exist_ok=True)

        base_name = os.path.basename(file_path)
        cache_pattern = f"parsed_{base_name}_*.json"
        cache_files = glob.glob(os.path.join(output_dir, cache_pattern))

        # 查找最新的缓存文件
        latest_cache = None
        for cache_file in cache_files:
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)

                # 检查缓存是否有效（文件未修改）
                if (cache_data.get('metadata', {}).get('file_mtime') == file_mtime and
                    cache_data.get('metadata', {}).get('file_size') == file_size):
                    latest_cache = cache_file
                    break
            except:
                continue

        # 如果找到有效缓存，直接使用
        if latest_cache:
            with open(latest_cache, 'r', encoding='utf-8') as f:
                cached_content = json.load(f)

            # 确保向量数据库中有数据
            auto_load_result = ""
            if AGENT_AVAILABLE and cached_content.get('text_content'):
                try:
                    # 检查向量数据库中是否已有此文档
                    existing_chunks = await vector_store.search_similar_async(
                        query=f"文件路径:{file_path}",
                        n_results=1
                    )

                    if not existing_chunks:
                        # 重新加载到向量数据库
                        chunks_added = await vector_store.add_document(
                            file_path=file_path,
                            content=cached_content['text_content'],
                            metadata=cached_content.get('metadata', {})
                        )
                        auto_load_result = f"[智能] 已重新加载到向量数据库: {chunks_added} 个片段\n"
                    else:
                        auto_load_result = f"[缓存] 向量数据库中已存在此文档\n"

                    auto_load_result += f"[提示] 现在可以对此文档进行智能问答！\n\n"
                except Exception as e:
                    auto_load_result = f"[警告] 向量数据库检查失败: {str(e)}\n\n"

            # 返回缓存结果
            result = f"[缓存] 使用已解析的文档: {base_name}\n"
            result += f"[文件] 缓存文件: {latest_cache}\n"
            result += auto_load_result
            result += f"[摘要] 内容摘要:\n{cached_content.get('summary', '无摘要信息')}\n\n"

            return result

        # 没有有效缓存，进行新解析
        print(f"[解析] 开始解析文档: {base_name}")
        content = await parser.parse_document(file_path)
        
        # 保存解析结果
        output_dir = "./parsed_documents"
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"parsed_{os.path.basename(file_path)}_{timestamp}.json"
        output_path = os.path.join(output_dir, filename)
        
        # 保存为JSON文件，包含文件元数据用于缓存检查
        content_dict = content.to_dict()
        content_dict['metadata']['file_mtime'] = file_mtime
        content_dict['metadata']['file_size'] = file_size
        content_dict['metadata']['file_path'] = file_path

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(content_dict, f, ensure_ascii=False, indent=2, default=str)

        # 🌟 新功能：自动加载到向量数据库
        auto_load_result = ""
        if AGENT_AVAILABLE and content.text_content:
            try:
                chunks_added = await vector_store.add_document(
                    file_path=file_path,
                    content=content.text_content,
                    metadata={
                        'file_type': content.file_type,
                        'tables_count': len(content.tables) if content.tables else 0,
                        'file_size': content.metadata.get('file_size', 0),
                        'parsed_time': timestamp,
                        'auto_loaded': True
                    }
                )
                auto_load_result = f"[智能] 已自动加载到向量数据库: {chunks_added} 个片段\n"
                auto_load_result += f"[提示] 现在可以对此文档进行智能问答！\n\n"
            except Exception as e:
                auto_load_result = f"[警告] 向量数据库加载失败: {str(e)}\n\n"

        # 返回解析结果摘要
        result = f"[成功] 文档解析完成: {os.path.basename(file_path)}\n"
        result += f"[文件] 解析结果已保存到: {output_path}\n"
        result += auto_load_result
        result += f"[摘要] 内容摘要:\n{content.get_summary()}\n\n"
        
        # 显示文本内容预览
        if content.text_content:
            preview = content.text_content[:300] + "..." if len(content.text_content) > 300 else content.text_content
            result += f"[预览] 内容预览:\n{preview}\n\n"

        # 如果有表格数据，显示表格信息
        if content.tables:
            result += f"[表格] 表格信息:\n"
            for i, table in enumerate(content.tables):
                if 'sheet_name' in table:
                    result += f"  表格 {i+1} (工作表: {table['sheet_name']}): {table['shape'][0]}行 x {table['shape'][1]}列\n"
                else:
                    result += f"  表格 {i+1}: {table['shape'][0]}行 x {table['shape'][1]}列\n"
        
        return result
        
    except Exception as e:
        return f"[错误] 文档解析失败: {str(e)}"

@mcp.tool()
async def list_supported_formats() -> str:
    """
    列出所有支持的文档格式

    返回:
        str: 支持的文档格式列表
    """
    # 动态获取支持的格式
    supported_formats = list(parser.supported_formats.keys())

    formats_info = {
        '.txt': '纯文本文档',
        '.md': 'Markdown 文档',
        '.xlsx': 'Microsoft Excel 表格 (新格式)',
        '.xls': 'Microsoft Excel 表格 (旧格式)',
        '.docx': 'Microsoft Word 文档 (新格式)',
        '.doc': 'Microsoft Word 文档 (旧格式，基础支持)',
        '.pdf': 'PDF 文档',
        '.pptx': 'Microsoft PowerPoint 演示文稿',
        # 图像文档格式 (OCR识别)
        '.jpg': '图像文档 (JPEG格式，OCR识别)',
        '.jpeg': '图像文档 (JPEG格式，OCR识别)',
        '.png': '图像文档 (PNG格式，OCR识别)',
        '.bmp': '图像文档 (BMP格式，OCR识别)',
        '.tiff': '图像文档 (TIFF格式，OCR识别)',
        '.tif': '图像文档 (TIFF格式，OCR识别)',
        '.webp': '图像文档 (WebP格式，OCR识别)'
    }
    
    result = "[格式] 支持的文档格式:\n\n"
    for ext in supported_formats:
        if ext in formats_info:
            result += f"  {ext:<6} - {formats_info[ext]}\n"
        else:
            result += f"  {ext:<6} - 支持的格式\n"

    result += "\n[提示] 使用提示:\n"
    result += "  - 支持相对路径和绝对路径\n"
    result += "  - 自动检测文件编码\n"
    result += "  - 解析结果保存为JSON格式\n"
    result += "  - 对于旧格式(.doc, .xls)，建议转换为新格式以获得更好效果\n"
    result += "  - PDF解析效果取决于文档的文本层质量\n"
    result += "  - 图像文档使用OCR技术提取文字，识别效果取决于图像清晰度\n"
    result += "  - 支持扫描件、截图、照片等各种图像格式\n"

    return result

@mcp.tool()
async def get_document_info(file_path: str) -> str:
    """
    获取文档基本信息
    
    参数:
        file_path (str): 文档文件路径
    
    返回:
        str: 文档基本信息
    """
    try:
        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)
        
        # 检查文件是否存在
        if not os.path.exists(file_path):
            return f"[错误] 文件不存在: {file_path}"
        
        # 获取文件基本信息
        file_stat = os.stat(file_path)
        file_size = file_stat.st_size
        modified_time = datetime.fromtimestamp(file_stat.st_mtime)
        
        # 文件扩展名
        ext = os.path.splitext(file_path)[1].lower()
        
        # 检查是否支持
        is_supported = parser.is_supported(file_path)
        
        result = f"[信息] 文档信息: {os.path.basename(file_path)}\n\n"
        result += f"[路径] 完整路径: {file_path}\n"
        result += f"[大小] 文件大小: {file_size:,} 字节 ({file_size/1024:.1f} KB)\n"
        result += f"[时间] 修改时间: {modified_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        result += f"[格式] 文件格式: {ext}\n"
        result += f"[支持] 支持解析: {'是' if is_supported else '否'}\n"
        
        if not is_supported:
            supported_formats = list(parser.supported_formats.keys())
            result += f"\n[提示] 支持的格式: {', '.join(supported_formats)}\n"
        
        return result
        
    except Exception as e:
        return f"[错误] 获取文档信息失败: {str(e)}"

@mcp.tool()
async def batch_parse_documents(folder_path: str, file_pattern: str = "*") -> str:
    """
    批量解析文件夹中的文档

    参数:
        folder_path (str): 文档文件夹路径
        file_pattern (str): 文件匹配模式，默认为 "*" (所有文件)

    返回:
        str: 批量解析结果摘要
    """
    try:
        import glob

        # 处理相对路径
        if not os.path.isabs(folder_path):
            folder_path = os.path.abspath(folder_path)

        # 检查文件夹是否存在
        if not os.path.exists(folder_path):
            return f"[错误] 文件夹不存在: {folder_path}"

        if not os.path.isdir(folder_path):
            return f"[错误] 路径不是文件夹: {folder_path}"

        # 扫描支持的文件
        supported_extensions = list(parser.supported_formats.keys())
        files_to_process = []

        for ext in supported_extensions:
            pattern = os.path.join(folder_path, f"*{ext}")
            files_to_process.extend(glob.glob(pattern))

        if not files_to_process:
            return f"[错误] 在文件夹 {folder_path} 中未找到支持的文档文件\n支持的格式: {', '.join(supported_extensions)}"

        # 批量处理（带进度显示）
        results = []
        success_count = 0
        error_count = 0
        total_files = len(files_to_process)

        # 批量处理（避免编码问题）
        for i, file_path in enumerate(files_to_process, 1):
            file_name = os.path.basename(file_path)

            try:
                content = await parser.parse_document(file_path)
                results.append({
                    'file': file_name,
                    'file_path': file_path,
                    'status': 'success',
                    'summary': content.get_summary(),
                    'processing_order': i,
                    'content': {
                        'text_content': content.text_content,
                        'file_type': content.file_type,
                        'tables_count': len(content.tables) if content.tables else 0,
                        'metadata': content.metadata,
                    }
                })
                success_count += 1

            except Exception as e:
                results.append({
                    'file': file_name,
                    'status': 'error',
                    'error': str(e),
                    'processing_order': i
                })
                error_count += 1

        # 保存批量处理结果
        output_dir = "./batch_results"
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = os.path.join(output_dir, f"batch_result_{timestamp}.json")

        batch_summary = {
            'folder_path': folder_path,
            'timestamp': timestamp,
            'total_files': len(files_to_process),
            'success_count': success_count,
            'error_count': error_count,
            'results': results
        }

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(batch_summary, f, ensure_ascii=False, indent=2, default=str)

        # 生成摘要报告
        result = f"[批量] 批量处理完成: {folder_path}\n\n"
        result += f"[统计] 处理统计:\n"
        result += f"  - 总文件数: {len(files_to_process)}\n"
        result += f"  - 成功解析: {success_count}\n"
        result += f"  - 解析失败: {error_count}\n"
        result += f"  - 成功率: {success_count/len(files_to_process)*100:.1f}%\n\n"

        result += f"[文件] 详细结果已保存到: {result_file}\n\n"

        # 显示前几个处理结果
        result += f"[详情] 处理详情 (前5个文件):\n"
        for i, res in enumerate(results[:5]):
            status_icon = "[成功]" if res['status'] == 'success' else "[失败]"
            result += f"  {status_icon} {res['file']}\n"
            if res['status'] == 'error':
                result += f"      错误: {res['error']}\n"

        if len(results) > 5:
            result += f"  ... 还有 {len(results) - 5} 个文件\n"

        # 🌟 新功能：批量加载到向量数据库
        if AGENT_AVAILABLE and success_count > 0:
            try:
                total_chunks = 0
                loaded_files = 0

                for res in results:
                    if res['status'] == 'success' and 'content' in res:
                        try:
                            content_payload = res['content']
                            chunks_added = await vector_store.add_document(
                                file_path=res['file_path'],
                                content=content_payload.get('text_content', ''),
                                metadata={
                                    'file_type': content_payload.get('file_type'),
                                    'tables_count': content_payload.get('tables_count', 0),
                                    'file_size': content_payload.get('metadata', {}).get('file_size', 0),
                                    'batch_processed': True,
                                    'batch_time': timestamp,
                                    'source': 'batch_parse'
                                }
                            )
                            total_chunks += chunks_added
                            loaded_files += 1
                        except Exception as e:
                            print(f"[警告] 文件 {res['file']} 向量加载失败: {str(e)}")

                if loaded_files > 0:
                    result += f"\n[智能] 批量加载到向量数据库:\n"
                    result += f"  - 加载文件数: {loaded_files}\n"
                    result += f"  - 生成片段数: {total_chunks}\n"
                    result += f"[提示] 现在可以对这些文档进行智能问答！\n"

            except Exception as e:
                result += f"\n[警告] 批量向量加载失败: {str(e)}\n"

        return result

    except Exception as e:
        return f"[错误] 批量处理失败: {str(e)}"

@mcp.tool()
async def analyze_document(file_path: str) -> str:
    """
    通用智能文档分析 - 基于LLM的深度分析

    参数:
        file_path (str): 文档文件路径

    返回:
        str: 基于LLM的智能分析结果
    """
    if not UNIVERSAL_ANALYZER_AVAILABLE:
        return "[错误] 通用文档分析功能不可用"

    try:
        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return f"[错误] 文件不存在: {file_path}"

        # 检查文件格式是否支持
        if not parser.is_supported(file_path):
            ext = os.path.splitext(file_path)[1].lower()
            supported_formats = list(parser.supported_formats.keys())
            return f"[错误] 不支持的文件格式: {ext}\n支持的格式: {', '.join(supported_formats)}"

        print(f"[MCP服务器] 开始通用智能分析: {os.path.basename(file_path)}")

        # 解析文档
        content = await parser.parse_document(file_path)

        if not content:
            return "[错误] 文档解析失败"

        # 转换为字典格式（兼容通用分析器）
        parsed_content = {
            'text_content': content.text_content,
            'tables': [{'data': table} for table in content.tables] if content.tables else [],
            'metadata': content.metadata,
            'file_type': content.file_type
        }

        # 使用通用分析器进行智能分析
        agent_client = document_qa_agent if AGENT_AVAILABLE else None
        report_path = await universal_analyzer.analyze_document(
            file_path, parsed_content, agent_client
        )

        if not report_path:
            return "[错误] 智能分析失败"

        # 自动加载到向量数据库
        if AGENT_AVAILABLE and content.text_content:
            try:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                chunks_added = await vector_store.add_document(
                    file_path=file_path,
                    content=content.text_content,
                    metadata={
                        'file_type': content.file_type,
                        'tables_count': len(content.tables) if content.tables else 0,
                        'file_size': content.metadata.get('file_size', 0),
                        'analyzed_time': timestamp,
                        'auto_loaded': True,
                        'source': 'analyze_document'
                    }
                )
                vector_load_msg = f"[智能] 已自动加载到向量数据库: {chunks_added} 个片段\n"
            except Exception as e:
                vector_load_msg = f"[警告] 向量数据库加载失败: {str(e)}\n"
        else:
            vector_load_msg = ""

        # 读取分析报告的前部分作为预览
        try:
            with open(report_path, 'r', encoding='utf-8') as f:
                report_content = f.read()

            # 提取报告的主要部分（去掉YAML头部）
            if report_content.startswith('---'):
                parts = report_content.split('---', 2)
                if len(parts) >= 3:
                    report_preview = parts[2].strip()
                else:
                    report_preview = report_content
            else:
                report_preview = report_content

            # 限制预览长度
            if len(report_preview) > 2000:
                report_preview = report_preview[:2000] + "\n\n[报告内容较长，已截断显示]"

            result = f"[成功] 通用智能文档分析完成: {os.path.basename(file_path)}\n"
            result += f"{'='*60}\n\n"
            result += f"[分析报告] {os.path.basename(report_path)}\n"
            result += f"[存储位置] ./analysis_reports/\n"
            result += f"[分析类型] 基于LLM的智能分析\n"
            result += vector_load_msg
            result += f"\n[报告预览]\n"
            result += f"{'-'*40}\n"
            result += f"{report_preview}\n"
            result += f"{'-'*40}\n\n"
            result += f"[提示] 完整报告已保存为Markdown文件，可直接查看\n"
            result += f"[建议] 使用智能问答功能进行更深入的分析\n"

            print(f"[MCP服务器] 通用智能分析完成")
            return result

        except Exception as e:
            print(f"[MCP服务器] 读取分析报告失败: {str(e)}")
            return f"[成功] 分析完成，报告已保存: {os.path.basename(report_path)}\n{vector_load_msg}"

    except Exception as e:
        print(f"[MCP服务器] 通用智能分析失败: {str(e)}")
        return f"[错误] 智能分析失败: {str(e)}"

@mcp.tool()
async def clear_document_cache() -> str:
    """
    清理文档解析缓存

    返回:
        str: 清理结果
    """
    try:
        cache_dir = "./document_cache"
        if not os.path.exists(cache_dir):
            return "[缓存] 缓存目录不存在，无需清理"

        cache_files = [f for f in os.listdir(cache_dir) if f.endswith('.json')]

        if not cache_files:
            return "[缓存] 缓存目录为空，无需清理"

        # 删除缓存文件
        deleted_count = 0
        for cache_file in cache_files:
            try:
                os.remove(os.path.join(cache_dir, cache_file))
                deleted_count += 1
            except Exception:
                pass

        result = f"[清理] 缓存清理完成\n"
        result += f"  - 删除文件数: {deleted_count}\n"
        result += f"  - 缓存目录: {cache_dir}\n"

        return result

    except Exception as e:
        return f"[错误] 缓存清理失败: {str(e)}"

# ==================== Agent智能体工具 ====================

@mcp.tool()
async def ask_document(question: str, file_path: str = None) -> str:
    """
    基于文档内容回答问题 - Agent智能体功能

    参数:
        question (str): 用户问题
        file_path (str, optional): 指定文档路径，如果不指定则搜索所有文档

    返回:
        str: AI生成的回答
    """
    if not AGENT_AVAILABLE:
        return "[错误] Agent功能不可用，请检查依赖安装"

    try:
        # 处理相对路径
        if file_path and not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在（如果指定了文件路径）
        if file_path and not os.path.exists(file_path):
            return f"[错误] 文件不存在: {file_path}"

        # 调用问答Agent
        context = {'file_path': file_path} if file_path else {}
        response = await document_qa_agent.process(question, context)

        if response.success:
            result = f"[问答] AI回答:\n{response.content}\n\n"

            # 添加元数据信息
            if response.metadata:
                result += f"[来源] 参考了 {response.metadata.get('source_chunks', 0)} 个文档片段\n"
                if response.metadata.get('context_files'):
                    files = [os.path.basename(f) for f in response.metadata['context_files']]
                    result += f"[文档] 来源文档: {', '.join(files)}\n"

            return result
        else:
            return response.content

    except Exception as e:
        return f"[错误] 文档问答失败: {str(e)}"

@mcp.tool()
async def load_document_to_vector_db(file_path: str) -> str:
    """
    将文档加载到向量数据库中，用于后续的智能问答

    参数:
        file_path (str): 文档文件路径

    返回:
        str: 加载结果
    """
    if not AGENT_AVAILABLE:
        return "[错误] Agent功能不可用，请检查依赖安装"

    try:
        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return f"[错误] 文件不存在: {file_path}"

        # 检查文件格式是否支持
        if not parser.is_supported(file_path):
            ext = os.path.splitext(file_path)[1].lower()
            supported_formats = list(parser.supported_formats.keys())
            return f"[错误] 不支持的文件格式: {ext}\n支持的格式: {', '.join(supported_formats)}"

        # 解析文档
        content = await parser.parse_document(file_path)

        # 添加到向量数据库
        chunks_count = await vector_store.add_document(
            file_path=file_path,
            content=content.text_content,
            metadata={
                'file_type': content.file_type,
                'tables_count': len(content.tables),
                'file_size': content.metadata.get('file_size', 0)
            }
        )

        result = f"[向量库] 文档加载成功: {os.path.basename(file_path)}\n"
        result += f"[统计] 生成了 {chunks_count} 个文档片段\n"
        result += f"[类型] {content.file_type}\n"

        if content.tables:
            result += f"[表格] 包含 {len(content.tables)} 个表格\n"

        result += f"[提示] 现在可以使用 'ask_document' 工具对此文档进行问答\n"

        return result

    except Exception as e:
        return f"[错误] 文档加载失败: {str(e)}"

@mcp.tool()
async def get_vector_db_stats() -> str:
    """
    获取向量数据库统计信息

    返回:
        str: 数据库统计信息
    """
    if not AGENT_AVAILABLE:
        return "[错误] Agent功能不可用，请检查依赖安装"

    try:
        stats = vector_store.get_stats()

        result = f"[向量库] 数据库统计信息:\n"
        result += f"  - 文档数量: {stats.get('total_documents', 0)}\n"
        result += f"  - 文档片段: {stats.get('total_chunks', 0)}\n"
        result += f"  - 存储路径: {stats.get('storage_path', 'Unknown')}\n"
        result += f"  - 集合名称: {stats.get('collection_name', 'Unknown')}\n"

        return result

    except Exception as e:
        return f"[错误] 获取统计信息失败: {str(e)}"

# Excel数据分析功能已移除，请使用通用智能分析：智能分析 文件路径

# 图表生成功能已移除，请使用通用智能分析：智能分析 文件路径

# HTML报告生成功能已移除，请使用通用智能分析：智能分析 文件路径

# PDF导出功能已移除，请使用通用智能分析：智能分析 文件路径

@mcp.tool()
async def batch_intelligent_analysis(folder_path: str) -> str:
    """
    批量智能文档分析

    参数:
        folder_path (str): 文档文件夹路径

    返回:
        str: 批量分析结果摘要
    """
    if not UNIVERSAL_ANALYZER_AVAILABLE:
        return "[错误] 通用文档分析功能不可用"

    try:
        # 处理相对路径
        if not os.path.isabs(folder_path):
            folder_path = os.path.abspath(folder_path)

        # 检查文件夹是否存在
        if not os.path.exists(folder_path):
            return f"[错误] 文件夹不存在: {folder_path}"

        if not os.path.isdir(folder_path):
            return f"[错误] 路径不是文件夹: {folder_path}"

        print(f"[MCP服务器] 开始批量智能分析: {os.path.basename(folder_path)}")

        # 获取所有支持的文档文件
        supported_files = []
        for file_name in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file_name)
            if os.path.isfile(file_path) and parser.is_supported(file_path):
                supported_files.append(file_path)

        if not supported_files:
            return f"[警告] 文件夹中没有找到支持的文档文件"

        print(f"[MCP服务器] 找到 {len(supported_files)} 个支持的文档文件")

        # 批量分析
        agent_client = document_qa_agent if AGENT_AVAILABLE else None
        results = await universal_analyzer.batch_analyze_documents(
            supported_files, parser, agent_client
        )

        # 生成摘要报告
        summary = universal_analyzer.get_analysis_summary(results)

        # 保存摘要报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        summary_filename = f"batch_analysis_summary_{timestamp}.md"
        summary_path = os.path.join(universal_analyzer.analysis_dir, summary_filename)

        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write(summary)

        # 格式化返回结果
        success_count = len([r for r in results if r['status'] == 'success'])
        total_count = len(results)

        result = f"[成功] 批量智能分析完成: {os.path.basename(folder_path)}\n"
        result += f"{'='*60}\n\n"
        result += f"[处理统计]\n"
        result += f"  - 总文档数: {total_count}\n"
        result += f"  - 成功分析: {success_count}\n"
        result += f"  - 分析失败: {total_count - success_count}\n"
        result += f"  - 成功率: {success_count/total_count*100:.1f}%\n\n"

        result += f"[分析报告]\n"
        for i, res in enumerate(results[:5], 1):  # 显示前5个结果
            status_icon = "✅" if res['status'] == 'success' else "❌"
            file_name = os.path.basename(res['file_path'])
            result += f"  {status_icon} {file_name}\n"

        if len(results) > 5:
            result += f"  ... 还有 {len(results) - 5} 个文件\n"

        result += f"\n[摘要报告] {summary_filename}\n"
        result += f"[存储位置] ./analysis_reports/\n"
        result += f"[报告格式] Markdown\n\n"
        result += f"[提示] 查看摘要报告了解详细分析结果\n"
        result += f"[建议] 使用智能问答功能对特定文档进行深度分析\n"

        print(f"[MCP服务器] 批量智能分析完成")
        return result

    except Exception as e:
        print(f"[MCP服务器] 批量智能分析失败: {str(e)}")
        return f"[错误] 批量智能分析失败: {str(e)}"

@mcp.resource("documents://library")
def get_document_library() -> str:
    """
    获取文档库中所有已处理文档的列表
    
    此资源提供文档库的完整概览，包括已解析和已分析的文档
    """
    try:
        # 获取已解析的文档
        parsed_files = []
        if os.path.exists(PARSED_DIR):
            for file_path in glob.glob(os.path.join(PARSED_DIR, "*.json")):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        parsed_files.append({
                            'file': data.get('file_path', ''),
                            'type': data.get('file_type', ''),
                            'parsed_time': os.path.basename(file_path).split('_')[-1].replace('.json', ''),
                            'size': data.get('metadata', {}).get('file_size', 0)
                        })
                except:
                    continue

         # 创建markdown格式的内容
        content = "# 📚 智能文档处理库\n\n"
        content += f"📊 **统计信息**:\n"
        content += f"- 已解析文档: {len(parsed_files)} 个\n"
        content += f"- 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        if parsed_files:
            content += "## 📄 已解析文档\n\n"
            content += "| 文档名称 | 文档类型 | 解析时间 | 文件大小 |\n"
            content += "|---------|---------|---------|----------|\n"
            for doc in sorted(parsed_files, key=lambda x: x['parsed_time'], reverse=True):
                file_name = os.path.basename(doc['file'])
                size_mb = doc['size'] / 1024 / 1024 if doc['size'] > 0 else 0
                content += f"| {file_name} | {doc['type']} | {doc['parsed_time']} | {size_mb:.2f}MB |\n"
            content += "\n"
        else:
            content += "## 📄 文档库为空\n\n"
            content += "暂无已解析的文档。\n\n"
            content += "💡 **提示**: 使用 `parse_document` 工具解析文档后，这里将显示文档信息。\n\n"
        
        content += "## 💡 使用提示\n\n"
        content += "- 使用 `@documents/library` 访问此文档库概览\n"
        content += "- 使用工具函数进行文档解析和智能分析\n"
        content += "- 支持批量处理和智能问答功能\n"
        
        return content

    except Exception as e:
            return f"# ❌ 文档库访问错误\n\n获取文档库信息时发生错误: {str(e)}"
    
@mcp.resource("documents://parsed/{document_name}")
def get_parsed_document(document_name: str) -> str:
    """
    获取特定已解析文档的详细信息
    
    Args:
        document_name: 文档名称（不含扩展名）
    """
    try:
         # 查找匹配的解析文件
        pattern = os.path.join(PARSED_DIR, f"parsed_{document_name}_*.json")
        matching_files = glob.glob(pattern)

        if not matching_files:
            return f"# ❌ 文档未找到\n\n未找到名为 '{document_name}' 的已解析文档。\n\n💡 **提示**: 使用 `@documents/library` 查看所有可用文档。"

        # 使用最新的解析文件
        latest_file = max(matching_files, key=os.path.getmtime)

        with open(latest_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 创建详细的markdown内容
        content = f"# 📄 {document_name} - 解析结果\n\n"
        content += f"**文件路径**: `{data.get('file_path', 'N/A')}`\n\n"
        content += f"**文档类型**: {data.get('file_type', 'N/A')}\n\n"
        content += f"**解析时间**: {os.path.basename(latest_file).split('_')[-1].replace('.json', '')}\n\n"

        # 元数据信息
        metadata = data.get('metadata', {})
        if metadata:
            content += "## 📋 文档元数据\n\n"
            for key, value in metadata.items():
                content += f"- **{key}**: {value}\n"
            content += "\n"

        # 文本内容预览
        text_content = data.get('text_content', '')
        if text_content:
            content += "## 📝 文本内容\n\n"
            if len(text_content) > 1500:
                content += f"{text_content[:1500]}...\n\n"
                content += f"*（内容已截断，完整内容共 {len(text_content)} 字符）*\n\n"
            else:
                content += f"{text_content}\n\n"

        # 表格信息
        tables = data.get('tables', [])
        if tables:
            content += "## 📊 表格数据\n\n"
            for i, table in enumerate(tables):
                content += f"### 表格 {i+1}\n\n"
                if 'sheet_name' in table:
                    content += f"**工作表**: {table['sheet_name']}\n\n"
                content += f"**尺寸**: {table.get('shape', ['N/A', 'N/A'])[0]} 行 x {table.get('shape', ['N/A', 'N/A'])[1]} 列\n\n"
        
        return content

    except Exception as e:
        return f"# ❌ 文档访问错误\n\n访问文档 '{document_name}' 时发生错误: {str(e)}"


@mcp.prompt()
def generate_document_analysis_prompt(document_name: str, analysis_type: str = "comprehensive") -> str:
    """为AI生成文档深度分析的提示模板"""
    
    # 根据分析类型选择不同的分析框架
    analysis_frameworks = {
        "comprehensive": {
            "title": "全面文档分析",
            "focus": "对文档进行全方位的深度分析",
            "sections": [
                "📋 文档概览与基本信息",
                "🎯 核心内容提取与总结", 
                "📊 结构化信息分析",
                "💡 关键洞察与发现",
                "🔍 专业观点与建议",
                "📈 数据趋势分析（如适用）",
                "🎨 格式与呈现质量评估"
            ]
        },
        "summary": {
            "title": "文档摘要分析",
            "focus": "快速提取文档的核心要点",
            "sections": [
                "📋 文档基本信息",
                "🎯 核心内容摘要",
                "💡 关键要点提取"
            ]
        },
        "technical": {
            "title": "技术文档分析", 
            "focus": "专注于技术内容的深度分析",
            "sections": [
                "🔧 技术规格与参数",
                "⚙️ 实现方案分析",
                "🚀 技术创新点",
                "⚠️ 技术风险与挑战",
                "📚 技术依赖与要求"
            ]
        }
    }
    
    framework = analysis_frameworks.get(analysis_type, analysis_frameworks["comprehensive"])
    
    prompt = f"""🔍 **{framework['title']}任务**

请对文档 '{document_name}' 进行{framework['focus']}，并按照以下详细框架执行：

## 📋 执行步骤

### 1️⃣ 获取文档信息
- 使用资源访问: `@documents/parsed/{document_name}`
- 仔细阅读文档的完整内容、元数据和结构信息

### 2️⃣ 深度分析框架
请按照以下结构进行分析：

"""

    for i, section in enumerate(framework['sections'], 1):
        prompt += f"#### {i}. {section}\n"
        if "概览" in section or "基本信息" in section:
            prompt += "- 文档类型、来源、创建时间等基础信息\n"
            prompt += "- 文档规模、结构特点\n"
        elif "核心内容" in section or "摘要" in section:
            prompt += "- 主要内容的精准提取和总结\n"
            prompt += "- 核心观点和论述逻辑\n"
        elif "结构化信息" in section:
            prompt += "- 表格、图表、列表等结构化数据分析\n"
            prompt += "- 数据的准确性和完整性评估\n"
        elif "洞察" in section or "要点" in section:
            prompt += "- 隐含信息的挖掘和解读\n"
            prompt += "- 重要结论和关键发现\n"
        elif "专业观点" in section:
            prompt += "- 基于内容的专业判断和建议\n"
            prompt += "- 潜在问题和改进方向\n"
        elif "数据趋势" in section:
            prompt += "- 数值数据的趋势分析\n"
            prompt += "- 统计信息的解读\n"
        elif "格式" in section:
            prompt += "- 文档格式的专业性评估\n"
            prompt += "- 信息呈现的清晰度分析\n"
        elif "技术" in section:
            prompt += "- 技术细节的准确性和完整性\n"
            prompt += "- 技术方案的可行性分析\n"
        prompt += "\n"

    prompt += f"""### 3️⃣ 结果呈现要求

请使用以下结构化格式组织分析结果：

```markdown
# {document_name} - {framework['title']}报告

## 📊 分析概览
[整体评估和核心发现]

"""

    for section in framework['sections']:
        prompt += f"## {section}\n[详细分析内容]\n\n"

    prompt += """## 💡 总结与建议
[综合结论和actionable建议]
```

### 4️⃣ 质量标准
- ✅ 确保分析的准确性和客观性
- ✅ 提供具体的事实支撑，避免空泛描述
- ✅ 突出文档的独特价值和特点
- ✅ 给出实用的洞察和建议

开始执行文档分析任务！"""

    return prompt

@mcp.prompt()
def generate_qa_optimization_prompt(document_name: str, question: str, context_type: str = "general") -> str:
    """为AI生成优化的文档问答提示模板"""

    return f"""🤖 **智能文档问答任务**

针对文档 '{document_name}' 的问题进行专业回答。

## � 任务设置

**用户问题**: {question}
**文档来源**: {document_name}
**上下文类型**: {context_type}

## 🔍 执行步骤

### 1️⃣ 文档信息获取
- 访问文档资源: `@documents/parsed/{document_name}`
- 全面理解文档内容和结构

### 2️⃣ 问题分析
- 识别问题的核心意图和关键词
- 确定需要查找的信息类型
- 评估问题的复杂度和范围

### 3️⃣ 信息检索与分析
- 在文档中定位相关信息
- 提取准确的事实和数据
- 分析信息的上下文关系

### 4️⃣ 答案构建
请按照以下格式提供回答：

```markdown
## 🎯 直接回答
[针对问题的直接、准确回答]

## 📚 详细说明
[基于文档内容的详细解释]

## 📊 支撑信息
[相关的数据、图表、引用等]

## 💡 补充洞察
[额外的相关信息和建议]

## 📍 信息来源
[在文档中的具体位置或章节]
```

## ✅ 回答质量要求

- **准确性**: 基于文档内容，避免臆测
- **完整性**: 全面回答问题的各个方面
- **相关性**: 紧密围绕用户问题
- **可读性**: 结构清晰，表达简洁
- **实用性**: 提供actionable的信息

## ⚠️ 特别注意

- 如果文档中没有相关信息，请明确说明
- 区分确定信息和推测内容
- 提供具体的文档引用和位置
- 保持客观中立的分析态度

开始执行智能问答任务！"""

# 启动服务器
if __name__ == "__main__":
    print("[MCP服务器] 正在启动智能文档处理服务器...", flush=True)
    try:
        # 使用HTTP传输解决Windows stdio问题
        print("[MCP服务器] 使用HTTP传输模式（解决Windows兼容性问题）", flush=True)
        mcp.run(transport="http", host="127.0.0.1", port=8002)
    except Exception as e:
        print(f"[MCP服务器] 启动失败: {str(e)}", flush=True)
        import traceback
        traceback.print_exc()
