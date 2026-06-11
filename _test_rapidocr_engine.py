from core.ocr_engine import OCREngine
from PIL import Image, ImageDraw, ImageFont
import tempfile, os

# 测试开发模式下能否正常工作
ocr = OCREngine.get_instance()
print('=== OCR 引擎状态 ===')
print('is_initialized:', ocr.is_initialized)
print('backend:', ocr.backend)
print('models_dir:', ocr._models_dir)
print('last_error:', ocr.last_error)

if not ocr.is_initialized:
    print('OCR 初始化失败，无法继续')
    exit(1)

print('\n=== 开始测试识别 ===')
img = Image.new('RGB', (800, 350), color=(255, 255, 255))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 32)
except Exception:
    font = ImageFont.load_default()

draw.text((30, 20), '第一行中文测试 Hello 123', font=font, fill=(0, 0, 0))
draw.text((30, 80), '登录成功 VisionClick 456', font=font, fill=(0, 0, 0))
draw.text((30, 140), '用户名: admin 密码: 7890', font=font, fill=(0, 0, 0))
draw.text((30, 200), '标点符号测试：，。！？、；：', font=font, fill=(0, 0, 0))

results = ocr.recognize(img)
print('识别到 %d 个文本块:' % len(results))
for i, (box, text, conf) in enumerate(results):
    print('  [%d] text=%r (conf=%.2f, box=%s)' % (i, text, conf, box))

print('\n=== 测试完成 ===')
