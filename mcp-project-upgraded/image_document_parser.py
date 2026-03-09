"""
图像文档解析器 - 多模态文档处理

基于PaddleOCR的图像文字识别功能，支持从图片中提取文字内容。
为智能文档处理系统添加多模态处理能力。

支持的图像格式：
- JPEG/JPG: 常见的照片格式
- PNG: 支持透明背景的图片
- BMP: Windows位图格式
- TIFF: 高质量图像格式
- WEBP: 现代Web图像格式

主要功能：
- OCR文字识别：从图像中提取文字
- 图像预处理：提升识别准确率
- 多语言支持：中英文混合识别
- 结果后处理：文本清理和格式化

技术实现：
- PaddleOCR: 百度开源的OCR识别引擎
- OpenCV: 图像预处理和增强
- PIL: 图像格式转换和基础处理

设计原则：
- 模块化: 独立的图像处理模块
- 兼容性: 与现有文档解析器集成
- 容错性: 优雅处理各种异常情况
- 可扩展: 为后续功能扩展预留接口
"""

import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

# 尝试导入 PaddleOCR（优先）
try:
    from paddleocr import PaddleOCR
    PADDLEOCR_AVAILABLE = True
    print("[图像解析器] PaddleOCR库加载成功")
except ImportError:
    PADDLEOCR_AVAILABLE = False
    print("[图像解析器] PaddleOCR库未安装")

# 尝试导入 Tesseract OCR（备用/更兼容）
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
    print("[图像解析器] TesseractOCR 可用")
except ImportError:
    TESSERACT_AVAILABLE = False
    print("[图像解析器] TesseractOCR 不可用（可在 venv 中 pip install pytesseract）")

# 为了避免循环导入，我们在这里重新定义DocumentContent
# 或者在运行时导入
DocumentContent = None

@dataclass
class OCRResult:
    """OCR识别结果数据结构"""
    text: str                    # 识别出的文字
    confidence: float            # 识别置信度 (0-1)
    bbox: List[List[int]]       # 文字区域坐标
    line_number: int            # 行号

class ImageDocumentParser:
    """图像文档解析器"""
    
    def __init__(self, use_gpu: bool = False, lang: str = 'ch'):
        """
        初始化图像文档解析器

        参数:
            use_gpu (bool): 是否使用GPU加速 (需要GPU版本的PaddlePaddle)
            lang (str): 识别语言 ('ch'=中英文, 'en'=英文, 'japan'=日文等)
        """
        self.use_gpu = use_gpu
        self.lang = lang
        self.ocr_engine = None

        # 支持的图像格式
        self.supported_formats = {
            '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'
        }

        # 运行时导入DocumentContent以避免循环导入
        self._import_document_content()

        # 初始化OCR引擎
        self._init_ocr_engine()

    def _import_document_content(self):
        """初始化/定义 DocumentContent

        说明：避免与 document_parser 产生循环导入（image_document_parser → document_parser → image_document_parser）。
        这里直接定义一个最小兼容版的数据结构，满足当前项目 parse_* 返回契约。
        """
        global DocumentContent
        if DocumentContent is not None:
            return

        from dataclasses import dataclass
        from typing import Dict, List, Optional

        @dataclass
        class DocumentContent:
            file_path: str
            file_type: str
            text_content: str
            metadata: Dict
            tables: Optional[List] = None

            def get_summary(self) -> str:
                return f"文件: {self.file_path}\n类型: {self.file_type}\n内容长度: {len(self.text_content)} 字符"

            def to_dict(self) -> Dict:
                return {
                    'file_path': self.file_path,
                    'file_type': self.file_type,
                    'text_content': self.text_content,
                    'metadata': self.metadata,
                    'tables': self.tables,
                    'summary': self.get_summary(),
                }

        # 赋值到模块级全局
        globals()['DocumentContent'] = DocumentContent
        
    def _init_ocr_engine(self):
        """初始化 OCR 引擎（优先 PaddleOCR，否则使用 Tesseract）"""
        # 1) 优先 PaddleOCR
        if PADDLEOCR_AVAILABLE:
            try:
                # 抑制PaddleOCR的详细输出，避免编码问题
                import logging
                logging.getLogger('ppocr').setLevel(logging.ERROR)

                self.ocr_engine = PaddleOCR(
                    use_textline_orientation=True,
                    lang=self.lang
                )
                print(f"[图像解析器] PaddleOCR 引擎初始化成功 (语言: {self.lang})")
                return
            except Exception as e:
                print(f"[图像解析器] PaddleOCR 初始化失败: {str(e)}")
                try:
                    self.ocr_engine = PaddleOCR(lang=self.lang)
                    print(f"[图像解析器] PaddleOCR 引擎初始化成功 (简化配置)")
                    return
                except Exception as e2:
                    print(f"[图像解析器] PaddleOCR 初始化完全失败: {str(e2)}")

        # 2) 备用 Tesseract：这里不需要 engine 对象，保持 None，解析时走 pytesseract
        if TESSERACT_AVAILABLE:
            print("[图像解析器] 将使用 TesseractOCR 进行识别")
            self.ocr_engine = None
            return

        print("[图像解析器] 无可用OCR后端（PaddleOCR/Tesseract 都不可用）")
        self.ocr_engine = None
    
    def is_supported(self, file_path: str) -> bool:
        """检查文件格式是否支持"""
        file_ext = os.path.splitext(file_path)[1].lower()
        return file_ext in self.supported_formats
    
    async def parse_image_document(self, file_path: str) -> DocumentContent:
        """
        解析图像文档
        
        参数:
            file_path (str): 图像文件路径
            
        返回:
            DocumentContent: 解析后的文档内容
        """
        # PaddleOCR 不可用时，尝试走 Tesseract
        if not self.ocr_engine and TESSERACT_AVAILABLE:
            try:
                print(f"[图像解析器] (Tesseract) 开始处理图像: {os.path.basename(file_path)}")

                # lang 映射：Paddle 的 'ch' 约等于 tesseract 的 'chi_sim+eng'
                tess_lang = 'chi_sim+eng' if self.lang in ('ch', 'chi', 'zh') else 'eng'
                img = Image.open(file_path)
                text_content = pytesseract.image_to_string(img, lang=tess_lang).strip()

                if not text_content:
                    text_content = "[未识别到文字内容]"

                metadata = {
                    'total_chars': len(text_content),
                    'file_size': os.path.getsize(file_path),
                    'image_format': self._get_image_format(file_path),
                    'ocr_engine': 'Tesseract',
                    'language': tess_lang,
                }

                return DocumentContent(
                    file_path=file_path,
                    file_type=f'Image Document ({self._get_image_format(file_path)})',
                    text_content=text_content,
                    metadata=metadata
                )
            except Exception as e:
                return DocumentContent(
                    file_path=file_path,
                    file_type='Image Document (Tesseract处理失败)',
                    text_content=f'[图像处理失败: {str(e)}]',
                    metadata={'error': str(e), 'ocr_engine': 'Tesseract'}
                )

        if not self.ocr_engine:
            return DocumentContent(
                file_path=file_path,
                file_type='Image Document (OCR不可用)',
                text_content='[OCR功能不可用：PaddleOCR未安装或初始化失败，且Tesseract不可用]',
                metadata={'error': 'OCR backend not available'}
            )

        try:
            print(f"[图像解析器] (PaddleOCR) 开始处理图像: {os.path.basename(file_path)}")

            # 直接使用文件路径进行OCR识别（新版本PaddleOCR推荐方式）
            ocr_results = self._perform_ocr(file_path)

            # 结果后处理
            text_content, metadata = self._postprocess_results(ocr_results, file_path)
            
            print(f"[图像解析器] 识别完成，提取文字 {len(text_content)} 个字符")
            
            return DocumentContent(
                file_path=file_path,
                file_type=f'Image Document ({self._get_image_format(file_path)})',
                text_content=text_content,
                metadata=metadata
            )
            
        except Exception as e:
            print(f"[图像解析器] 处理失败: {str(e)}")
            return DocumentContent(
                file_path=file_path,
                file_type='Image Document (处理失败)',
                text_content=f'[图像处理失败: {str(e)}]',
                metadata={'error': str(e)}
            )
    
    def _preprocess_image(self, file_path: str) -> np.ndarray:
        """
        图像预处理 - 提升OCR识别效果
        
        预处理步骤：
        1. 读取图像
        2. 灰度转换
        3. 噪声去除
        4. 对比度增强
        5. 二值化处理
        """
        # 使用OpenCV读取图像
        image = cv2.imread(file_path)
        if image is None:
            raise ValueError(f"无法读取图像文件: {file_path}")
        
        # 转换为灰度图像
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 噪声去除 - 使用高斯滤波
        denoised = cv2.GaussianBlur(gray, (3, 3), 0)
        
        # 对比度增强 - 使用CLAHE (限制对比度自适应直方图均衡化)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        # 可选：二值化处理 (对于某些图像效果更好)
        # _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return enhanced
    
    def _perform_ocr(self, image_path: str) -> List[OCRResult]:
        """执行OCR识别"""
        # 使用新版本PaddleOCR的predict方法
        results = self.ocr_engine.predict(image_path)

        ocr_results = []
        line_number = 1

        # 处理识别结果 - 新版本返回的是字典列表
        if results and len(results) > 0:
            result = results[0]  # 取第一页的结果

            # 获取识别的文字和置信度
            if 'rec_texts' in result and 'rec_scores' in result:
                texts = result['rec_texts']
                scores = result['rec_scores']
                bboxes = result.get('rec_polys', [])

                for i, (text, score) in enumerate(zip(texts, scores)):
                    if text.strip():  # 只处理非空文字
                        bbox = bboxes[i] if i < len(bboxes) else []

                        ocr_results.append(OCRResult(
                            text=text.strip(),
                            confidence=float(score),
                            bbox=bbox.tolist() if hasattr(bbox, 'tolist') else bbox,
                            line_number=line_number
                        ))
                        line_number += 1

        return ocr_results
    
    def _postprocess_results(self, ocr_results: List[OCRResult], file_path: str) -> Tuple[str, Dict]:
        """
        结果后处理
        
        处理步骤：
        1. 按位置排序文字
        2. 合并文本内容
        3. 清理和格式化
        4. 生成元数据
        """
        if not ocr_results:
            return "[未识别到文字内容]", {
                'total_chars': 0,
                'total_lines': 0,
                'average_confidence': 0.0,
                'file_size': os.path.getsize(file_path)
            }
        
        # 按行号排序
        ocr_results.sort(key=lambda x: x.line_number)
        
        # 合并文本内容
        text_lines = []
        total_confidence = 0.0
        
        for result in ocr_results:
            # 清理文本 - 去除多余空格
            cleaned_text = ' '.join(result.text.split())
            if cleaned_text:  # 只添加非空文本
                text_lines.append(cleaned_text)
                total_confidence += result.confidence
        
        # 合并所有文本行
        text_content = '\n'.join(text_lines)
        
        # 计算平均置信度
        average_confidence = total_confidence / len(ocr_results) if ocr_results else 0.0
        
        # 生成元数据
        metadata = {
            'total_chars': len(text_content),
            'total_lines': len(text_lines),
            'total_text_blocks': len(ocr_results),
            'average_confidence': round(average_confidence, 3),
            'file_size': os.path.getsize(file_path),
            'image_format': self._get_image_format(file_path),
            'ocr_engine': 'PaddleOCR',
            'language': self.lang
        }
        
        return text_content, metadata
    
    def _get_image_format(self, file_path: str) -> str:
        """获取图像格式"""
        file_ext = os.path.splitext(file_path)[1].lower()
        format_map = {
            '.jpg': 'JPEG', '.jpeg': 'JPEG',
            '.png': 'PNG', '.bmp': 'BMP',
            '.tiff': 'TIFF', '.tif': 'TIFF',
            '.webp': 'WebP'
        }
        return format_map.get(file_ext, 'Unknown')
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的图像格式列表"""
        return list(self.supported_formats)

# 创建全局图像解析器实例
image_parser = ImageDocumentParser()

# 检查功能可用性
# - PaddleOCR: 需要成功初始化引擎
# - Tesseract: 只要 pytesseract 可用即可
IMAGE_PARSER_AVAILABLE = (PADDLEOCR_AVAILABLE and image_parser.ocr_engine is not None) or TESSERACT_AVAILABLE

if IMAGE_PARSER_AVAILABLE:
    backend = "PaddleOCR" if (PADDLEOCR_AVAILABLE and image_parser.ocr_engine is not None) else "Tesseract"
    print(f"[图像解析器] 图像文档处理功能已就绪 (backend={backend})")
else:
    print("[图像解析器] 图像文档处理功能不可用（PaddleOCR/Tesseract 均不可用）")
