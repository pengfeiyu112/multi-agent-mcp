"""
智能文档解析器

支持多种文档格式的解析和内容提取，为RAG系统提供结构化数据。

支持的文档格式：
- Microsoft Word (.docx, .doc)
- Microsoft Excel (.xlsx, .xls)
- PDF文档 (.pdf)
- PowerPoint演示文稿 (.pptx)
- Markdown文档 (.md)
- 纯文本文件 (.txt)

主要功能：
- 文本内容提取
- 表格数据解析
- 元数据提取
- 结构化数据转换
- 内容统计分析

技术实现：
- 使用专业的文档处理库
- 统一的数据结构输出
- 异步处理支持
- 错误处理和回退机制
"""

import os
import json
import hashlib
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

import pandas as pd

# 尝试导入可选依赖
try:
    import pdfplumber
    PDF_PLUMBER_AVAILABLE = True
except ImportError:
    PDF_PLUMBER_AVAILABLE = False

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from pptx import Presentation
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False

# 导入图像文档解析器
try:
    from image_document_parser import image_parser, IMAGE_PARSER_AVAILABLE
    if IMAGE_PARSER_AVAILABLE:
        print("[文档解析器] 图像处理功能已集成")
    else:
        print("[文档解析器] 图像处理功能不可用 - OCR引擎未初始化")
except ImportError as e:
    IMAGE_PARSER_AVAILABLE = False
    image_parser = None
    print(f"[文档解析器] 图像处理功能不可用 - 导入失败: {str(e)}")

try:
    import xlrd
    XLS_AVAILABLE = True
except ImportError:
    XLS_AVAILABLE = False

try:
    import subprocess
    SUBPROCESS_AVAILABLE = True
except ImportError:
    SUBPROCESS_AVAILABLE = False

@dataclass
class DocumentContent:
    file_path: str
    file_type: str
    text_content: str
    tables: List[Dict] = None
    slides: List[Dict] = None
    images: List[Dict] = None
    metadata: Dict = None
    
    def __post_init__(self):
        if self.tables is None:
            self.tables = []
        if self.slides is None:
            self.slides = []
        if self.images is None:
            self.images = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    def get_summary(self) -> str:
        word_count = len(self.text_content.split()) if self.text_content else 0
        char_count = len(self.text_content) if self.text_content else 0

        # 计算中文字符数
        chinese_chars = len([c for c in self.text_content if '\u4e00' <= c <= '\u9fff']) if self.text_content else 0

        summary = f"文件类型: {self.file_type}\n"
        summary += f"文字统计: {word_count} 词, {char_count} 字符"
        if chinese_chars > 0:
            summary += f" (含中文 {chinese_chars} 字)"
        summary += "\n"

        summary += f"表格数量: {len(self.tables)}\n"
        summary += f"图片数量: {len(self.images)}\n"

        if self.slides:
            summary += f"幻灯片数量: {len(self.slides)}\n"

        # 添加文件大小信息
        if 'file_size' in self.metadata:
            file_size = self.metadata['file_size']
            summary += f"文件大小: {file_size:,} 字节 ({file_size/1024:.1f} KB)\n"

        return summary

    def get_detailed_analysis(self) -> Dict:
        """获取详细的文档分析"""
        analysis = {
            'basic_stats': {
                'word_count': len(self.text_content.split()) if self.text_content else 0,
                'char_count': len(self.text_content) if self.text_content else 0,
                'chinese_chars': len([c for c in self.text_content if '\u4e00' <= c <= '\u9fff']) if self.text_content else 0,
                'line_count': len(self.text_content.splitlines()) if self.text_content else 0
            },
            'structure': {
                'tables_count': len(self.tables),
                'images_count': len(self.images),
                'slides_count': len(self.slides) if self.slides else 0
            },
            'content_type': self.file_type,
            'metadata': self.metadata
        }

        # 表格详细信息
        if self.tables:
            analysis['tables_detail'] = []
            for i, table in enumerate(self.tables):
                table_info = {
                    'table_id': i + 1,
                    'shape': table.get('shape', 'Unknown'),
                    'columns': table.get('columns', [])
                }
                if 'sheet_name' in table:
                    table_info['sheet_name'] = table['sheet_name']
                analysis['tables_detail'].append(table_info)

        return analysis

class DocumentParser:
    def __init__(self, enable_cache: bool = True):
        self.supported_formats = {
            '.txt': self._parse_text,
            '.md': self._parse_markdown,
            '.xlsx': self._parse_excel,
            '.docx': self._parse_word
        }

        # 缓存设置
        self.enable_cache = enable_cache
        self.cache_dir = "./document_cache"
        if enable_cache:
            os.makedirs(self.cache_dir, exist_ok=True)

        # 根据可用库动态添加支持的格式
        if PDF_PLUMBER_AVAILABLE or PDF_AVAILABLE:
            self.supported_formats['.pdf'] = self._parse_pdf

        if PPTX_AVAILABLE:
            self.supported_formats['.pptx'] = self._parse_powerpoint

        if XLS_AVAILABLE:
            self.supported_formats['.xls'] = self._parse_excel_xls

        # 添加旧格式的基础支持
        self.supported_formats['.doc'] = self._parse_word_doc

        # 添加图像格式支持
        if IMAGE_PARSER_AVAILABLE:
            image_formats = image_parser.get_supported_formats()
            for fmt in image_formats:
                self.supported_formats[fmt] = self._parse_image
            print(f"[文档解析器] 已添加图像格式支持: {', '.join(image_formats)}")
    
    def is_supported(self, file_path: str) -> bool:
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.supported_formats
    
    def _get_file_hash(self, file_path: str) -> str:
        """计算文件哈希值用于缓存"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def _get_cache_path(self, file_path: str) -> str:
        """获取缓存文件路径"""
        file_hash = self._get_file_hash(file_path)
        file_name = os.path.basename(file_path)
        cache_filename = f"{file_hash}_{file_name}.json"
        return os.path.join(self.cache_dir, cache_filename)

    def _load_from_cache(self, file_path: str) -> Optional[DocumentContent]:
        """从缓存加载文档内容"""
        if not self.enable_cache:
            return None

        try:
            cache_path = self._get_cache_path(file_path)
            if os.path.exists(cache_path):
                with open(cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return DocumentContent(**data)
        except Exception:
            pass
        return None

    def _save_to_cache(self, file_path: str, content: DocumentContent):
        """保存文档内容到缓存"""
        if not self.enable_cache:
            return

        try:
            cache_path = self._get_cache_path(file_path)
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(content.to_dict(), f, ensure_ascii=False, indent=2, default=str)
        except Exception:
            pass

    async def parse_document(self, file_path: str, use_cache: bool = True) -> DocumentContent:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        # 尝试从缓存加载
        if use_cache:
            cached_content = self._load_from_cache(file_path)
            if cached_content:
                print(f"[缓存] 从缓存加载: {os.path.basename(file_path)}")
                return cached_content

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.supported_formats:
            raise ValueError(f"不支持的文件格式: {ext}")

        # 解析文档
        parser_func = self.supported_formats[ext]
        content = await parser_func(file_path)

        # 保存到缓存
        if use_cache:
            self._save_to_cache(file_path, content)

        return content
    
    async def _parse_text(self, file_path: str) -> DocumentContent:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='gbk') as f:
                content = f.read()
        
        return DocumentContent(
            file_path=file_path,
            file_type='Text Document (.txt)',
            text_content=content,
            metadata={'file_size': os.path.getsize(file_path)}
        )
    
    async def _parse_markdown(self, file_path: str) -> DocumentContent:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='gbk') as f:
                content = f.read()
        
        return DocumentContent(
            file_path=file_path,
            file_type='Markdown Document (.md)',
            text_content=content,
            metadata={'file_size': os.path.getsize(file_path)}
        )
    
    async def _parse_excel(self, file_path: str) -> DocumentContent:
        try:
            excel_file = pd.ExcelFile(file_path)
            tables = []
            text_content = f"Excel文件包含 {len(excel_file.sheet_names)} 个工作表:\n\n"
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                if not df.empty:
                    tables.append({
                        'sheet_name': sheet_name,
                        'data': df.to_dict('records'),
                        'columns': df.columns.tolist(),
                        'shape': df.shape
                    })
                    
                    text_content += f"工作表: {sheet_name}\n"
                    text_content += f"  - 行数: {df.shape[0]}, 列数: {df.shape[1]}\n"
                    text_content += f"  - 列名: {', '.join(df.columns.tolist())}\n\n"
            
            return DocumentContent(
                file_path=file_path,
                file_type='Excel Spreadsheet (.xlsx)',
                text_content=text_content,
                tables=tables,
                metadata={'sheets_count': len(excel_file.sheet_names)}
            )
        except Exception as e:
            raise Exception(f"解析Excel失败: {str(e)}")

    async def _parse_image(self, file_path: str) -> DocumentContent:
        """解析图像文档 - 使用OCR提取文字"""
        if not IMAGE_PARSER_AVAILABLE:
            return DocumentContent(
                file_path=file_path,
                file_type='Image Document (OCR不可用)',
                text_content='[图像文档处理功能不可用，请安装PaddleOCR]',
                metadata={'error': 'Image parser not available'}
            )

        try:
            # 调用图像解析器
            return await image_parser.parse_image_document(file_path)
        except Exception as e:
            raise Exception(f"解析图像文档失败: {str(e)}")
    
    async def _parse_word(self, file_path: str) -> DocumentContent:
        try:
            from docx import Document
            doc = Document(file_path)
            
            text_content = '\n'.join([para.text for para in doc.paragraphs if para.text.strip()])
            
            tables = []
            for table in doc.tables:
                table_data = []
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells]
                    table_data.append(row_data)
                
                if table_data and len(table_data) > 1:
                    df = pd.DataFrame(table_data[1:], columns=table_data[0])
                    tables.append({
                        'data': df.to_dict('records'),
                        'columns': df.columns.tolist(),
                        'shape': df.shape
                    })
            
            return DocumentContent(
                file_path=file_path,
                file_type='Word Document (.docx)',
                text_content=text_content,
                tables=tables,
                metadata={
                    'paragraphs_count': len(doc.paragraphs),
                    'tables_count': len(doc.tables)
                }
            )
        except ImportError:
            return DocumentContent(
                file_path=file_path,
                file_type='Word Document (.docx)',
                text_content='[需要安装python-docx库来解析Word文档]',
                metadata={'error': 'python-docx not installed'}
            )
        except Exception as e:
            raise Exception(f"解析Word失败: {str(e)}")

    async def _parse_word_doc(self, file_path: str) -> DocumentContent:
        """解析Word .doc文档（旧格式，增强支持）"""
        try:
            file_size = os.path.getsize(file_path)

            # 尝试使用antiword提取文本（如果可用）
            text_content = await self._extract_doc_text_with_antiword(file_path)

            if not text_content:
                text_content = ('[.doc格式文档，建议转换为.docx格式以获得完整解析]\n'
                              '提示：可以安装antiword工具来提取.doc文档的文本内容\n'
                              '或者将文档转换为.docx格式')

            return DocumentContent(
                file_path=file_path,
                file_type='Word Document (.doc) - Legacy',
                text_content=text_content,
                metadata={
                    'file_size': file_size,
                    'format': 'Microsoft Word 97-2003',
                    'note': '建议将.doc文件转换为.docx格式以获得更好的解析效果'
                }
            )
        except Exception as e:
            raise Exception(f"解析.doc文档失败: {str(e)}")

    async def _extract_doc_text_with_antiword(self, file_path: str) -> str:
        """尝试使用antiword提取.doc文档文本"""
        if not SUBPROCESS_AVAILABLE:
            return ""

        try:
            # 尝试调用antiword命令
            result = subprocess.run(
                ['antiword', file_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            pass

        return ""

    async def _parse_pdf(self, file_path: str) -> DocumentContent:
        """解析PDF文档 - 优先使用pdfplumber，回退到PyPDF2"""

        # 优先使用pdfplumber（更好的中文支持）
        if PDF_PLUMBER_AVAILABLE:
            return await self._parse_pdf_with_pdfplumber(file_path)
        elif PDF_AVAILABLE:
            return await self._parse_pdf_with_pypdf2(file_path)
        else:
            return DocumentContent(
                file_path=file_path,
                file_type='PDF Document (.pdf)',
                text_content='[需要安装pdfplumber或PyPDF2库来解析PDF文档]',
                metadata={'error': 'PDF libraries not installed'}
            )

    async def _parse_pdf_with_pdfplumber(self, file_path: str) -> DocumentContent:
        """使用pdfplumber解析PDF（更好的中文支持）"""
        try:
            text_content = ""
            tables = []
            metadata = {}

            with pdfplumber.open(file_path) as pdf:
                # 提取元数据
                if pdf.metadata:
                    metadata = {
                        'title': pdf.metadata.get('Title', ''),
                        'author': pdf.metadata.get('Author', ''),
                        'creator': pdf.metadata.get('Creator', ''),
                        'producer': pdf.metadata.get('Producer', ''),
                        'creation_date': str(pdf.metadata.get('CreationDate', '')),
                        'pages_count': len(pdf.pages)
                    }

                # 提取文本内容和表格
                for page_num, page in enumerate(pdf.pages):
                    try:
                        # 提取文本
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            text_content += f"\n--- 第 {page_num + 1} 页 ---\n"
                            text_content += page_text + "\n"

                        # 提取表格
                        page_tables = page.extract_tables()
                        if page_tables:
                            for table_num, table in enumerate(page_tables):
                                if table and len(table) > 1:
                                    # 转换为DataFrame
                                    df = pd.DataFrame(table[1:], columns=table[0])
                                    tables.append({
                                        'page': page_num + 1,
                                        'table_number': table_num + 1,
                                        'data': df.to_dict('records'),
                                        'columns': df.columns.tolist(),
                                        'shape': df.shape
                                    })

                    except Exception as e:
                        text_content += f"\n--- 第 {page_num + 1} 页 (解析失败) ---\n"
                        text_content += f"[页面解析错误: {str(e)}]\n"

            return DocumentContent(
                file_path=file_path,
                file_type='PDF Document (.pdf) - Enhanced',
                text_content=text_content,
                tables=tables,
                metadata=metadata
            )

        except Exception as e:
            raise Exception(f"解析PDF文档失败 (pdfplumber): {str(e)}")

    async def _parse_pdf_with_pypdf2(self, file_path: str) -> DocumentContent:
        """使用PyPDF2解析PDF（回退方案）"""
        try:
            text_content = ""
            metadata = {}

            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                # 提取元数据
                if pdf_reader.metadata:
                    metadata = {
                        'title': pdf_reader.metadata.get('/Title', ''),
                        'author': pdf_reader.metadata.get('/Author', ''),
                        'creator': pdf_reader.metadata.get('/Creator', ''),
                        'producer': pdf_reader.metadata.get('/Producer', ''),
                        'creation_date': str(pdf_reader.metadata.get('/CreationDate', '')),
                        'pages_count': len(pdf_reader.pages)
                    }

                # 提取文本内容
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_content += f"\n--- 第 {page_num + 1} 页 ---\n"
                            text_content += page_text + "\n"
                    except Exception as e:
                        text_content += f"\n--- 第 {page_num + 1} 页 (解析失败) ---\n"
                        text_content += f"[页面解析错误: {str(e)}]\n"

            return DocumentContent(
                file_path=file_path,
                file_type='PDF Document (.pdf) - Basic',
                text_content=text_content,
                metadata=metadata
            )

        except Exception as e:
            raise Exception(f"解析PDF文档失败 (PyPDF2): {str(e)}")

    async def _parse_powerpoint(self, file_path: str) -> DocumentContent:
        """解析PowerPoint文档"""
        if not PPTX_AVAILABLE:
            return DocumentContent(
                file_path=file_path,
                file_type='PowerPoint Presentation (.pptx)',
                text_content='[需要安装python-pptx库来解析PowerPoint文档]',
                metadata={'error': 'python-pptx not installed'}
            )

        try:
            prs = Presentation(file_path)

            slides_content = []
            all_text = ""

            for slide_num, slide in enumerate(prs.slides):
                slide_text = ""

                # 提取文本
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        slide_text += shape.text + "\n"

                slides_content.append({
                    'slide_number': slide_num + 1,
                    'text': slide_text,
                    'layout': 'Unknown'
                })

                all_text += f"幻灯片 {slide_num + 1}:\n{slide_text}\n\n"

            metadata = {
                'total_slides': len(prs.slides)
            }

            return DocumentContent(
                file_path=file_path,
                file_type='PowerPoint Presentation (.pptx)',
                text_content=all_text,
                slides=slides_content,
                metadata=metadata
            )

        except Exception as e:
            raise Exception(f"解析PowerPoint文档失败: {str(e)}")

    async def _parse_excel_xls(self, file_path: str) -> DocumentContent:
        """解析Excel .xls文档（旧格式）"""
        if not XLS_AVAILABLE:
            return DocumentContent(
                file_path=file_path,
                file_type='Excel Spreadsheet (.xls)',
                text_content='[需要安装xlrd库来解析.xls文档]',
                metadata={'error': 'xlrd not installed'}
            )

        try:
            # 使用xlrd读取.xls文件
            workbook = xlrd.open_workbook(file_path)
            sheets_data = {}
            tables = []

            for sheet_name in workbook.sheet_names():
                sheet = workbook.sheet_by_name(sheet_name)

                # 读取数据
                data = []
                for row_idx in range(sheet.nrows):
                    row = [sheet.cell_value(row_idx, col_idx) for col_idx in range(sheet.ncols)]
                    data.append(row)

                if data:
                    # 转换为DataFrame
                    if len(data) > 1:
                        df = pd.DataFrame(data[1:], columns=data[0])
                    else:
                        df = pd.DataFrame(data)

                    sheets_data[sheet_name] = df
                    tables.append({
                        'sheet_name': sheet_name,
                        'data': df.to_dict('records'),
                        'columns': df.columns.tolist() if len(data) > 1 else [f'Column_{i}' for i in range(len(data[0]))],
                        'shape': df.shape
                    })

            # 生成文本描述
            text_content = f"Excel文件(.xls)包含 {len(sheets_data)} 个工作表:\n\n"
            for sheet_name, df in sheets_data.items():
                text_content += f"工作表: {sheet_name}\n"
                text_content += f"  - 行数: {df.shape[0]}, 列数: {df.shape[1]}\n\n"

            metadata = {
                'sheets_count': len(sheets_data),
                'sheet_names': list(sheets_data.keys()),
                'file_format': '.xls (旧格式)'
            }

            return DocumentContent(
                file_path=file_path,
                file_type='Excel Spreadsheet (.xls)',
                text_content=text_content,
                tables=tables,
                metadata=metadata
            )

        except Exception as e:
            raise Exception(f"解析.xls文档失败: {str(e)}")

# 创建全局实例
parser = DocumentParser()
