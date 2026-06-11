"""快速功能测试。"""
import os
import sys

os.chdir(r'C:\Users\25871\Desktop\ocr网页')
sys.path.insert(0, r'C:\Users\25871\Desktop\ocr网页')

from PIL import Image, ImageDraw, ImageFont

# 重建 OCR 引擎（清除旧实例）
import core.ocr_engine as oe
oe.OCREngine._instance = None

from core.ocr_engine import OCREngine

ocr = OCREngine.get_instance()
print('引擎:', ocr._tesseract_dir)
print('语言:', ocr._lang)

# 测试1: 中文多行
print('\n=== 测试1: 中文+英文+数字 ===')
img = Image.new('RGB', (800, 250), color=(255, 255, 255))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 28)
except Exception:
    font = ImageFont.load_default()
draw.text((30, 20), '第一行测试文字 Hello 123', font=font, fill=(0, 0, 0))
draw.text((30, 70), '登录成功 VisionClick 456', font=font, fill=(0, 0, 0))
draw.text((30, 120), '第三行文字 Test 789', font=font, fill=(0, 0, 0))
results = ocr.recognize(img)
print('识别到 %d 个词' % len(results))

# 用 action_executor 的行分组逻辑
sorted_r = sorted(results, key=lambda r: (r[0][0][1] // 20, r[0][0][0]))
rows = []
cy = None
line = []
for box, text, conf in sorted_r:
    k = box[0][1] // 20
    if k != cy:
        if line:
            rows.append(''.join(line))
        cy = k
        line = [text]
    else:
        line.append(text)
if line:
    rows.append(''.join(line))
print('按行输出:')
for i, r in enumerate(rows):
    print('  [%d] %s' % (i, r))

# 测试2: 小字号
print('\n=== 测试2: 较小字号（更真实的屏幕截图） ===')
img2 = Image.new('RGB', (600, 200), color=(245, 245, 245))
draw2 = ImageDraw.Draw(img2)
try:
    font2 = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
except Exception:
    font2 = ImageFont.load_default()
draw2.text((20, 20), '用户名', font=font2, fill=(50, 50, 50))
draw2.text((20, 50), '密码', font=font2, fill=(50, 50, 50))
draw2.text((20, 80), '登录 Login 2024', font=font2, fill=(50, 50, 50))
results2 = ocr.recognize(img2)
sorted_r2 = sorted(results2, key=lambda r: (r[0][0][1] // 20, r[0][0][0]))
rows2 = []
cy2 = None
line2 = []
for box, text, conf in sorted_r2:
    k = box[0][1] // 20
    if k != cy2:
        if line2:
            rows2.append(''.join(line2))
        cy2 = k
        line2 = [text]
    else:
        line2.append(text)
if line2:
    rows2.append(''.join(line2))
print('按行输出:')
for i, r in enumerate(rows2):
    print('  [%d] %s' % (i, r))

print('\n✅ 测试完成')
