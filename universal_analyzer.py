"""
通用文档分析器

基于LLM的自然语言文档分析系统，支持所有文档类型的智能分析。

核心特性：
- 基于大语言模型的自然语言分析
- 通用prompt模板，适用于所有文档类型
- 结构化Markdown输出
- 自适应分析策略
- 支持Word、Excel、PDF、PowerPoint、文本等所有格式

技术实现：
- 利用现有的Agent系统进行LLM调用
- 设计通用的分析prompt模板
- 根据文档类型和内容自动调整分析策略
- 生成结构化的Markdown分析报告
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

class UniversalDocumentAnalyzer:
    """通用文档分析器"""
    
    def __init__(self):
        """初始化通用文档分析器"""
        self.analysis_dir = "./analysis_reports"
        os.makedirs(self.analysis_dir, exist_ok=True)
        
        # 分析模板配置
        self.analysis_templates = self._load_analysis_templates()
        
        print(f"[通用分析器] 初始化完成")
        print(f"[通用分析器] 分析报告存储路径: {self.analysis_dir}")
        print(f"[通用分析器] 支持文档类型: Word, Excel, PDF, PowerPoint, 文本, Markdown")
    
    def _load_analysis_templates(self) -> Dict[str, str]:
        """加载分析模板"""
        return {
            'universal': """请对以下文档进行全面深入的分析，并按照指定格式输出结构化的分析报告。

# 文档信息
- 文档名称: {document_name}
- 文档类型: {document_type}
- 文档大小: {document_size}
- 分析时间: {analysis_time}

# 文档内容
{document_content}

# 分析要求
请基于文档内容，生成一份专业的分析报告，包含以下部分：

## 1. 文档概览
- 文档主题和核心内容
- 文档结构和组织方式
- 内容的完整性和质量评估

## 2. 内容分析
- 关键信息提取和总结
- 主要观点和结论
- 数据和事实的分析（如果有）
- 逻辑结构和论证方式

## 3. 特征识别
- 文档类型特有的特征分析
- 格式和样式特点
- 信息密度和复杂度
- 专业性和技术性评估

## 4. 价值评估
- 信息价值和实用性
- 目标受众分析
- 应用场景和用途
- 改进建议（如果适用）

## 5. 关键洞察
- 重要发现和亮点
- 潜在问题或风险
- 趋势和模式识别
- 战略性建议

请确保分析客观、准确、深入，并使用清晰的Markdown格式输出。""",

            'excel_focused': """请对以下Excel文档进行专业的数据分析，重点关注数据特征和业务洞察。

# 文档信息
- 文档名称: {document_name}
- 文档类型: {document_type}
- 工作表数量: {sheet_count}
- 数据行数: {row_count}
- 数据列数: {column_count}

# 数据内容
{document_content}

# 分析要求
请基于Excel数据，生成专业的数据分析报告：

## 1. 数据概览
- 数据集基本信息和结构
- 数据质量评估
- 缺失值和异常值情况

## 2. 业务分析
- 关键业务指标识别
- 数据趋势和模式
- 业务逻辑和关联关系

## 3. 统计洞察
- 重要统计特征
- 数据分布特点
- 相关性和依赖关系

## 4. 风险与机会
- 数据中反映的风险点
- 潜在的业务机会
- 改进建议

## 5. 行动建议
- 基于数据的决策建议
- 后续分析方向
- 数据优化建议""",

            'text_focused': """请对以下文本文档进行深入的内容分析和语义理解。

# 文档信息
- 文档名称: {document_name}
- 文档类型: {document_type}
- 字符数: {char_count}
- 段落数: {paragraph_count}

# 文档内容
{document_content}

# 分析要求
请对文本内容进行全面分析：

## 1. 内容摘要
- 核心主题和要点
- 文档目的和意图
- 主要论点和结论

## 2. 结构分析
- 文档组织结构
- 逻辑脉络和论证方式
- 信息层次和重要性

## 3. 语言特征
- 写作风格和语调
- 专业术语和概念
- 表达方式和修辞手法

## 4. 深度洞察
- 隐含信息和深层含义
- 观点的客观性和可信度
- 潜在影响和价值

## 5. 应用建议
- 实际应用场景
- 目标读者群体
- 后续行动建议"""
        }
    
    def _detect_document_type(self, file_path: str, parsed_content: Dict) -> str:
        """检测文档类型"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        type_mapping = {
            '.xlsx': 'Excel表格',
            '.xls': 'Excel表格',
            '.docx': 'Word文档',
            '.doc': 'Word文档',
            '.pdf': 'PDF文档',
            '.pptx': 'PowerPoint演示文稿',
            '.txt': '文本文档',
            '.md': 'Markdown文档'
        }
        
        return type_mapping.get(file_ext, '未知文档')
    
    def _select_analysis_template(self, document_type: str, parsed_content: Dict) -> str:
        """选择合适的分析模板"""
        if 'Excel' in document_type and parsed_content.get('tables'):
            return 'excel_focused'
        elif document_type in ['文本文档', 'Markdown文档']:
            return 'text_focused'
        else:
            return 'universal'
    
    def _prepare_document_content(self, parsed_content: Dict, max_length: int = 8000) -> str:
        """准备文档内容用于分析"""
        content_parts = []
        
        # 添加文本内容
        if parsed_content.get('text_content'):
            text = parsed_content['text_content']
            if len(text) > max_length:
                text = text[:max_length] + "\n\n[内容已截断，显示前8000字符]"
            content_parts.append(f"## 文本内容\n{text}")
        
        # 添加表格内容
        if parsed_content.get('tables'):
            content_parts.append("## 表格数据")
            for i, table in enumerate(parsed_content['tables'][:3]):  # 最多显示3个表格
                if isinstance(table, dict) and 'data' in table:
                    content_parts.append(f"### 表格 {i+1}")
                    # 简化表格显示
                    if isinstance(table['data'], list) and len(table['data']) > 0:
                        # 显示表头和前几行数据
                        if isinstance(table['data'][0], dict):
                            headers = list(table['data'][0].keys())
                            content_parts.append(f"列名: {', '.join(headers)}")
                            content_parts.append(f"数据行数: {len(table['data'])}")
                            # 显示前3行数据作为示例
                            for j, row in enumerate(table['data'][:3]):
                                row_str = ', '.join([f"{k}: {v}" for k, v in row.items()])
                                content_parts.append(f"行{j+1}: {row_str}")
                        else:
                            content_parts.append(f"表格数据: {str(table['data'])[:500]}...")
        
        # 添加元数据
        if parsed_content.get('metadata'):
            metadata = parsed_content['metadata']
            content_parts.append("## 文档元数据")
            for key, value in metadata.items():
                if key not in ['file_path', 'parse_time']:  # 排除不必要的元数据
                    content_parts.append(f"- {key}: {value}")
        
        return "\n\n".join(content_parts)
    
    def _extract_document_stats(self, file_path: str, parsed_content: Dict) -> Dict:
        """提取文档统计信息"""
        stats = {
            'file_size': os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            'char_count': len(parsed_content.get('text_content', '')),
            'word_count': len(parsed_content.get('text_content', '').split()) if parsed_content.get('text_content') else 0,
            'table_count': len(parsed_content.get('tables', [])),
            'sheet_count': 1,  # 默认值
            'row_count': 0,
            'column_count': 0,
            'paragraph_count': parsed_content.get('text_content', '').count('\n\n') + 1 if parsed_content.get('text_content') else 0
        }
        
        # Excel特定统计
        if parsed_content.get('tables'):
            tables = parsed_content['tables']
            if tables and isinstance(tables[0], dict) and 'data' in tables[0]:
                table_data = tables[0]['data']
                if isinstance(table_data, list) and len(table_data) > 0:
                    stats['row_count'] = len(table_data)
                    if isinstance(table_data[0], dict):
                        stats['column_count'] = len(table_data[0].keys())
        
        return stats
    
    async def analyze_document(self, file_path: str, parsed_content: Dict, 
                             agent_client=None) -> Optional[str]:
        """分析文档并生成Markdown报告"""
        try:
            print(f"[通用分析器] 开始分析文档: {os.path.basename(file_path)}")
            
            # 检测文档类型
            document_type = self._detect_document_type(file_path, parsed_content)
            
            # 选择分析模板
            template_key = self._select_analysis_template(document_type, parsed_content)
            template = self.analysis_templates[template_key]
            
            # 提取文档统计信息
            stats = self._extract_document_stats(file_path, parsed_content)
            
            # 准备文档内容
            document_content = self._prepare_document_content(parsed_content)
            
            # 构建分析prompt
            analysis_prompt = template.format(
                document_name=os.path.basename(file_path),
                document_type=document_type,
                document_size=f"{stats['file_size'] / 1024:.1f} KB",
                analysis_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                document_content=document_content,
                sheet_count=stats.get('sheet_count', 1),
                row_count=stats.get('row_count', 0),
                column_count=stats.get('column_count', 0),
                char_count=stats.get('char_count', 0),
                paragraph_count=stats.get('paragraph_count', 0)
            )
            
            print(f"[通用分析器] 使用模板: {template_key}")
            print(f"[通用分析器] 文档类型: {document_type}")
            print(f"[通用分析器] 内容长度: {len(document_content)} 字符")
            
            # 调用LLM进行分析
            if agent_client:
                print(f"[通用分析器] 调用LLM进行分析...")
                response = await agent_client.process(analysis_prompt)

                if response and response.success and response.content:
                    analysis_result = response.content
                    print(f"[通用分析器] LLM分析成功，结果长度: {len(analysis_result)} 字符")
                else:
                    error_msg = response.error if response and response.error else "未知错误"
                    print(f"[通用分析器] LLM分析失败: {error_msg}")
                    analysis_result = self._generate_basic_analysis(file_path, parsed_content, stats)
            else:
                # 如果没有Agent客户端，生成基础分析
                print(f"[通用分析器] Agent客户端不可用，使用基础分析")
                analysis_result = self._generate_basic_analysis(file_path, parsed_content, stats)
            
            # 保存分析报告
            report_path = await self._save_analysis_report(file_path, analysis_result, stats)
            
            print(f"[通用分析器] 分析完成，报告已保存: {os.path.basename(report_path)}")
            return report_path
            
        except Exception as e:
            print(f"[通用分析器] 分析失败: {str(e)}")
            return None

    def _generate_basic_analysis(self, file_path: str, parsed_content: Dict, stats: Dict) -> str:
        """生成基础分析报告（当LLM不可用时）"""
        document_name = os.path.basename(file_path)
        document_type = self._detect_document_type(file_path, parsed_content)

        analysis = f"""# {document_name} - 文档分析报告

## 基本信息
- **文档名称**: {document_name}
- **文档类型**: {document_type}
- **文件大小**: {stats['file_size'] / 1024:.1f} KB
- **分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 内容统计
- **字符数**: {stats['char_count']:,}
- **词数**: {stats['word_count']:,}
- **段落数**: {stats['paragraph_count']}
- **表格数**: {stats['table_count']}

## 文档概览
"""

        # 添加文本内容摘要
        if parsed_content.get('text_content'):
            text = parsed_content['text_content']
            # 提取前200字符作为摘要
            summary = text[:200] + "..." if len(text) > 200 else text
            analysis += f"""
### 内容摘要
{summary}
"""

        # 添加表格信息
        if parsed_content.get('tables'):
            analysis += f"""
### 表格数据
- 发现 {len(parsed_content['tables'])} 个表格
"""
            for i, table in enumerate(parsed_content['tables'][:3]):
                if isinstance(table, dict) and 'data' in table:
                    analysis += f"- 表格 {i+1}: "
                    if isinstance(table['data'], list):
                        analysis += f"{len(table['data'])} 行数据\n"

        # 添加基础建议
        analysis += f"""
## 分析建议
- 这是一个{document_type}，包含{stats['char_count']}个字符的内容
- 建议配置LLM API以获得更深入的智能分析
- 可以使用智能问答功能对文档内容进行详细询问

## 注意事项
本报告为基础分析版本。要获得更专业的分析结果，请：
1. 配置DashScope或OpenAI API密钥
2. 使用智能问答功能进行深度分析
3. 针对具体问题进行专项分析
"""

        return analysis

    async def _save_analysis_report(self, file_path: str, analysis_result: str, stats: Dict) -> str:
        """保存分析报告"""
        try:
            # 生成报告文件名
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_filename = f"{base_name}_analysis_{timestamp}.md"
            report_path = os.path.join(self.analysis_dir, report_filename)

            # 添加报告头部信息
            report_header = f"""---
title: "{os.path.basename(file_path)} 分析报告"
generated_at: "{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
source_file: "{os.path.basename(file_path)}"
file_size: "{stats['file_size'] / 1024:.1f} KB"
analysis_type: "通用文档分析"
---

"""

            # 保存完整报告
            full_report = report_header + analysis_result

            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(full_report)

            return report_path

        except Exception as e:
            print(f"[通用分析器] 保存报告失败: {str(e)}")
            return None

    async def batch_analyze_documents(self, file_paths: List[str],
                                    document_parser, agent_client=None) -> List[Dict]:
        """批量分析文档"""
        results = []

        print(f"[通用分析器] 开始批量分析 {len(file_paths)} 个文档")

        for i, file_path in enumerate(file_paths, 1):
            try:
                print(f"[通用分析器] 处理文档 {i}/{len(file_paths)}: {os.path.basename(file_path)}")

                # 解析文档
                parsed_content = await document_parser.parse_document(file_path)

                if parsed_content:
                    # 分析文档
                    report_path = await self.analyze_document(file_path, parsed_content, agent_client)

                    results.append({
                        'file_path': file_path,
                        'status': 'success' if report_path else 'failed',
                        'report_path': report_path,
                        'error': None
                    })
                else:
                    results.append({
                        'file_path': file_path,
                        'status': 'failed',
                        'report_path': None,
                        'error': '文档解析失败'
                    })

            except Exception as e:
                results.append({
                    'file_path': file_path,
                    'status': 'failed',
                    'report_path': None,
                    'error': str(e)
                })

        print(f"[通用分析器] 批量分析完成")
        return results

    def get_analysis_summary(self, results: List[Dict]) -> str:
        """生成批量分析摘要"""
        total = len(results)
        success = len([r for r in results if r['status'] == 'success'])
        failed = total - success

        summary = f"""# 批量文档分析摘要

## 处理统计
- **总文档数**: {total}
- **成功分析**: {success}
- **分析失败**: {failed}
- **成功率**: {success/total*100:.1f}%

## 分析结果
"""

        for result in results:
            status_icon = "✅" if result['status'] == 'success' else "❌"
            file_name = os.path.basename(result['file_path'])

            if result['status'] == 'success':
                report_name = os.path.basename(result['report_path']) if result['report_path'] else 'Unknown'
                summary += f"{status_icon} **{file_name}** → `{report_name}`\n"
            else:
                error_msg = result['error'] or 'Unknown error'
                summary += f"{status_icon} **{file_name}** → 失败: {error_msg}\n"

        summary += f"""
## 报告位置
所有分析报告保存在: `{self.analysis_dir}/`

## 使用建议
1. 查看生成的Markdown报告文件
2. 使用智能问答功能进行深度分析
3. 根据分析结果制定后续行动计划
"""

        return summary

# 创建全局实例
try:
    universal_analyzer = UniversalDocumentAnalyzer()
    UNIVERSAL_ANALYZER_AVAILABLE = True
except Exception as e:
    print(f"[通用分析器] 初始化失败: {str(e)}")
    UNIVERSAL_ANALYZER_AVAILABLE = False
    universal_analyzer = None
