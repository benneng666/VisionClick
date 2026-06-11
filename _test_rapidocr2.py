from rapidocr_onnxruntime import RapidOCR
from PIL import Image, ImageDraw, ImageFont
import tempfile, os

ocr = RapidOCR()

tmp = tempfile.mkdtemp()
img = Image.new('RGB', (800, 300), color=(255, 255, 255))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 28)
except Exception:
    font = ImageFont.load_default()
draw.text((30, 30), '第一行测试文字 Hello 123', font=font, fill=(0, 0, 0))
draw.text((30, 90), '登录成功 VisionClick 456', font=font, fill=(0, 0, 0))
draw.text((30, 150), '用户名: admin 密码: 123456', font=font, fill=(0, 0, 0))
path = os.path.join(tmp, 'test.png')
img.save(path)

# 测试 RapidOCR 的各种 API
print('=== 直接调用 ocr(path) ===')
result = ocr(path)
print('返回类型:', type(result))
print('返回是 tuple?', isinstance(result, tuple))
print('长度:', len(result) if isinstance(result, (list, tuple)) else 'N/A')
if isinstance(result, tuple):
    for i, r in enumerate(result):
        print('  [%d] type=%s, sample=%s' % (i, type(r), str(r)[:200]))
