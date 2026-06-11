"""深入诊断 OCR 只输出一个字的问题。"""
import os
import sys
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'C:\Users\25871\Desktop\ocr网页')
from core.ocr_engine import OCREngine

ocr = OCREngine.get_instance()
print(f'Tesseract 语言: {ocr._lang}')
print(f'Tesseract 目录: {ocr._tesseract_dir}')

env = os.environ.copy()
env['PATH'] = ocr._tesseract_dir + os.pathsep + env.get('PATH', '')

tmp = tempfile.mkdtemp(prefix='ocr2_')

# ====== 测试 1：一行中文 ======
print('\n======== 测试 1：一行中文（默认字体、较大字号）========')
img = Image.new('RGB', (800, 120), color=(255, 255, 255))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 48)
except Exception:
    font = ImageFont.load_default()
draw.text((20, 30), '你好世界 测试文字 123', font=font, fill=(0, 0, 0))
img.save(os.path.join(tmp, 'test1.png'))

# 测试多个 PSM
for psm in ['3', '6', '7', '11', '12', '13']:
    out = os.path.join(tmp, f'test1_psm{psm}')
    args = [ocr._tesseract_exe, os.path.join(tmp, 'test1.png'), out,
            '-l', ocr._lang, '--psm', psm,
            '--tessdata-dir', ocr._tessdata_dir, 'tsv']
    r = subprocess.run(args, capture_output=True, timeout=30,
                       cwd=ocr._tesseract_dir, env=env)
    tsv = out + '.tsv'
    words = []
    if os.path.isfile(tsv):
        with open(tsv, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) >= 12 and parts[11].strip():
                words.append((parts[0], parts[11].strip()))
    joined = ' '.join(w for _, w in words)
    print(f'  PSM {psm:>2}: words={len(words):>3} | "{joined}"')

# ====== 测试 2：小字号中文 ======
print('\n======== 测试 2：较小字号中文（更接近真实截图）========')
img2 = Image.new('RGB', (600, 80), color=(255, 255, 255))
draw2 = ImageDraw.Draw(img2)
try:
    font2 = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 22)
except Exception:
    font2 = ImageFont.load_default()
draw2.text((10, 20), '登录成功 欢迎使用', font=font2, fill=(0, 0, 0))
img2.save(os.path.join(tmp, 'test2.png'))

for psm in ['3', '6', '11', '12']:
    out = os.path.join(tmp, f'test2_psm{psm}')
    args = [ocr._tesseract_exe, os.path.join(tmp, 'test2.png'), out,
            '-l', ocr._lang, '--psm', psm,
            '--tessdata-dir', ocr._tessdata_dir, 'tsv']
    r = subprocess.run(args, capture_output=True, timeout=30,
                       cwd=ocr._tesseract_dir, env=env)
    tsv = out + '.tsv'
    words = []
    if os.path.isfile(tsv):
        with open(tsv, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) >= 12 and parts[11].strip():
                words.append((parts[0], parts[11].strip()))
    joined = ' '.join(w for _, w in words)
    print(f'  PSM {psm:>2}: words={len(words):>3} | "{joined}"')

# ====== 测试 3：小字号 + 图像放大 ======
print('\n======== 测试 3：小字号中文 + 2倍放大 ======')
# 把 test2 图片放大 2 倍再识别（模拟屏幕截图较小的情况）
img2_small = Image.open(os.path.join(tmp, 'test2.png'))
w, h = img2_small.size
img2_big = img2_small.resize((w * 2, h * 2), Image.LANCZOS)
img2_big.save(os.path.join(tmp, 'test2_big.png'))

for psm in ['3', '6', '11', '12']:
    out = os.path.join(tmp, f'test2big_psm{psm}')
    args = [ocr._tesseract_exe, os.path.join(tmp, 'test2_big.png'), out,
            '-l', ocr._lang, '--psm', psm,
            '--tessdata-dir', ocr._tessdata_dir, 'tsv']
    r = subprocess.run(args, capture_output=True, timeout=30,
                       cwd=ocr._tesseract_dir, env=env)
    tsv = out + '.tsv'
    words = []
    if os.path.isfile(tsv):
        with open(tsv, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) >= 12 and parts[11].strip():
                words.append((parts[0], parts[11].strip()))
    joined = ' '.join(w for _, w in words)
    print(f'  PSM {psm:>2}: words={len(words):>3} | "{joined}"')

# ====== 测试 4：真实截图模拟（灰色背景+常见网页风格） ======
print('\n======== 测试 4：模拟网页背景（灰色背景 + 深灰文字） ======')
img3 = Image.new('RGB', (600, 100), color=(245, 245, 245))
draw3 = ImageDraw.Draw(img3)
try:
    font3 = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
except Exception:
    font3 = font2
draw3.text((20, 30), '用户名 密码 登录', font=font3, fill=(50, 50, 50))
# 放大 2 倍后识别
img3_big = img3.resize((img3.size[0]*2, img3.size[1]*2), Image.LANCZOS)
img3_big.save(os.path.join(tmp, 'test3.png'))

for psm in ['3', '6', '11', '12']:
    out = os.path.join(tmp, f'test3_psm{psm}')
    args = [ocr._tesseract_exe, os.path.join(tmp, 'test3.png'), out,
            '-l', ocr._lang, '--psm', psm,
            '--tessdata-dir', ocr._tessdata_dir, 'tsv']
    r = subprocess.run(args, capture_output=True, timeout=30,
                       cwd=ocr._tesseract_dir, env=env)
    tsv = out + '.tsv'
    words = []
    if os.path.isfile(tsv):
        with open(tsv, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        for line in lines[1:]:
            parts = line.split('\t')
            if len(parts) >= 12 and parts[11].strip():
                words.append((parts[0], parts[11].strip()))
    joined = ' '.join(w for _, w in words)
    print(f'  PSM {psm:>2}: words={len(words):>3} | "{joined}"')

# ====== 测试 5：OCREngine API 验证 ======
print('\n======== 测试 5：OCREngine API 直接调用 ======')
# 较大字号中文
test_img = Image.new('RGB', (600, 120), color=(255, 255, 255))
draw_t = ImageDraw.Draw(test_img)
try:
    font_t = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 36)
except Exception:
    font_t = ImageFont.load_default()
draw_t.text((20, 30), '测试文本 Hello 123', font=font_t, fill=(0, 0, 0))
results = ocr.recognize(test_img)
print(f'API 返回: {len(results)} 个结果')
for i, (box, text, conf) in enumerate(results):
    print(f'  [{i}] text="{text}", conf={conf:.2f}')

print('\n诊断完成！')
