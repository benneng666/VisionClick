"""测试 OCR 引擎是否正常工作"""
import sys
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine, _find_rapidocr_models_dir, _ensure_models_dir
from PIL import Image, ImageDraw, ImageFont
import tempfile
import os

# 查找模型目录
models_dir = _find_rapidocr_models_dir()
print(f"找到模型目录: {models_dir}")

if models_dir:
    files = os.listdir(models_dir)
    print(f"模型文件列表: {files}")

# 确保模型目录
deploy_dir = _ensure_models_dir()
print(f"部署目录: {deploy_dir}")

# 创建测试图像
test_img = Image.new('RGB', (400, 100), color=(255, 255, 255))
draw = ImageDraw.Draw(test_img)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 36)
except:
    font = ImageFont.load_default()
draw.text((20, 30), '测试文字 Test 123', font=font, fill=(0, 0, 0))

# 保存测试图像
tmp_path = os.path.join(tempfile.gettempdir(), 'test_ocr.png')
test_img.save(tmp_path)
print(f"测试图像已保存: {tmp_path}")

# 初始化 OCR 引擎
ocr = OCREngine()
print(f"OCR 初始化状态: {ocr.is_initialized}")
print(f"OCR 后端: {ocr.backend}")
print(f"OCR 错误: {ocr.last_error}")

# 测试识别
if ocr.is_initialized:
    results = ocr.recognize(test_img)
    print(f"识别结果: {results}")
else:
    print("OCR 引擎未初始化")
