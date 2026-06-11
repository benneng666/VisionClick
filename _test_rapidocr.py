from rapidocr_onnxruntime import RapidOCR
from PIL import Image, ImageDraw, ImageFont
import tempfile, os

ocr = RapidOCR()
print('初始化 RapidOCR 成功')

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

result, elapse = ocr(path)
print('识别耗时: %.2f 秒' % elapse)
print('结果数量:', len(result) if result else 0)
if result:
    for i, (box, text, conf) in enumerate(result[:10]):
        print('  [%d] text=%r conf=%.2f' % (i, text, conf))
