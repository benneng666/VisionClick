"""VisionClick OCR 引擎 - 基于 PaddleOCR (RapidOCR/ONNX 版)。

特点:
- 中文识别精度高 (ch_PP-OCRv4 模型)
- 轻量（3 个 ONNX 模型共约 16 MB）
- 支持中英文、数字、标点混合识别
- 兼容 PyInstaller EXE 打包（通过 sys._MEIPASS 定位配置和模型）

返回格式与 action_executor 兼容:
    [ ([[x1,y1],[x2,y2],[x3,y3],[x4,y4]], 'text', confidence), ... ]
"""
import os
import sys
import logging
import tempfile
import shutil
from typing import List, Optional, Tuple

from PIL import Image

logger = logging.getLogger(__name__)


def _resolve_ocr_kwargs() -> dict:
    """构造 RapidOCR 初始化参数（兼容 EXE/开发环境）。"""
    kwargs = {}

    # 尝试从 sys._MEIPASS 找到打包进去的 rapidocr 目录（EXE 模式）
    candidate_dirs = []
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        candidate_dirs.append(os.path.join(sys._MEIPASS, 'rapidocr_onnxruntime'))

    # 退回到开发环境：用模块自身的路径
    try:
        import rapidocr_onnxruntime
        pkg_dir = os.path.dirname(os.path.abspath(rapidocr_onnxruntime.__file__))
        candidate_dirs.append(pkg_dir)
    except Exception:
        pass

    # 如果当前工作目录下也有一份，尝试使用（用于调试）
    candidate_dirs.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rapidocr_onnxruntime'))

    for pkg_dir in candidate_dirs:
        if not os.path.isdir(pkg_dir):
            continue
        config_path = os.path.join(pkg_dir, 'config.yaml')
        if not os.path.isfile(config_path):
            continue
        models_dir = os.path.join(pkg_dir, 'models')
        if not os.path.isdir(models_dir):
            continue

        # 列出可用的 ONNX 模型文件，避免硬编码版本号
        try:
            model_files = os.listdir(models_dir)
        except OSError:
            continue

        det_models = [f for f in model_files if 'det' in f.lower() and f.endswith('.onnx')]
        rec_models = [f for f in model_files if 'rec' in f.lower() and f.endswith('.onnx')]
        cls_models = [f for f in model_files if 'cls' in f.lower() and f.endswith('.onnx')]

        if not (det_models and rec_models and cls_models):
            continue

        kwargs['config_path'] = config_path
        kwargs['det_model_path'] = os.path.join(models_dir, det_models[0])
        kwargs['rec_model_path'] = os.path.join(models_dir, rec_models[0])
        kwargs['cls_model_path'] = os.path.join(models_dir, cls_models[0])

        logger.info('OCR 数据目录: %s', pkg_dir)
        logger.info('  Det: %s', kwargs['det_model_path'])
        logger.info('  Rec: %s', kwargs['rec_model_path'])
        logger.info('  Cls: %s', kwargs['cls_model_path'])
        return kwargs

    logger.warning('未能定位 rapidocr 数据目录，将使用默认初始化')
    return kwargs


class OCREngine:
    _instance = None

    def __new__(cls, model_path: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super(OCREngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_path: Optional[str] = None):
        if self._initialized:
            return
        self._initialized = True

        try:
            from rapidocr_onnxruntime import RapidOCR

            ocr_kwargs = _resolve_ocr_kwargs()
            self._ocr = RapidOCR(**ocr_kwargs)
            logger.info('OCR 引擎初始化成功 (RapidOCR)')
        except Exception as e:
            logger.error('初始化 RapidOCR 失败: %s', e)
            self._ocr = None

    def recognize(self, image: Image.Image) -> List[tuple]:
        """识别图像中的文字。"""
        if not self._ocr:
            logger.warning('OCR 引擎未初始化，跳过识别')
            return []

        if image.mode != 'RGB':
            image = image.convert('RGB')

        tmp_dir = tempfile.mkdtemp(prefix='vcocr_')
        try:
            img_path = os.path.join(tmp_dir, 'input.png')
            image.save(img_path)

            try:
                result = self._ocr(img_path)
            except Exception as e:
                logger.warning('OCR 识别异常: %s', e)
                return []

            # RapidOCR 返回 (result_list, elapse_list) 或直接 result_list
            raw = result
            if isinstance(result, tuple) and len(result) > 0:
                raw = result[0]

            if not raw:
                return []

            results = []
            for item in raw:
                try:
                    box, text, conf = item
                    box_int = [[int(round(float(pt[0]))), int(round(float(pt[1])))] for pt in box]
                    results.append((box_int, str(text).strip(), float(conf)))
                except Exception as e:
                    logger.debug('解析 OCR 结果项失败: %s', e)
                    continue

            # 按 y 再按 x 排序
            results.sort(key=lambda r: (r[0][0][1], r[0][0][0]))

            logger.info('OCR 识别: 共 %d 个文本块', len(results))
            for i, (box, text, conf) in enumerate(results[:30]):
                logger.info('  [%d] text=%r (conf=%.2f) at (%d,%d)', i, text, conf, box[0][0], box[0][1])

            return results

        finally:
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass

    def recognize_with_offset(self, image: Image.Image, offset_x: int = 0, offset_y: int = 0) -> List[tuple]:
        """识别图像中的文字，并把坐标加上偏移量（区域截图→屏幕坐标）。"""
        results = self.recognize(image)
        if (offset_x != 0 or offset_y != 0) and results:
            results = [
                ([[pt[0] + offset_x, pt[1] + offset_y] for pt in box], text, conf)
                for (box, text, conf) in results
            ]
        return results

    @property
    def is_initialized(self) -> bool:
        return self._ocr is not None

    @property
    def backend(self) -> Optional[str]:
        return 'rapidocr' if self._ocr else None

    @property
    def last_error(self) -> Optional[str]:
        if not self._ocr:
            return 'OCR 引擎未初始化（请检查模型文件或打包配置）'
        return None

    @classmethod
    def get_instance(cls, model_path: Optional[str] = None) -> 'OCREngine':
        if cls._instance is None:
            cls(model_path)
        return cls._instance
