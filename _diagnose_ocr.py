"""OCR 诊断测试：检查 tesseract 的原始输出和多种参数。"""
import os
import sys
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'C:\Users\25871\Desktop\ocr网页')

from core.ocr_engine import OCREngine

ocr = OCREngine.get_instance()
print(f'Tesseract 目录: {ocr._tesseract_dir}')
print(f'Tesseract exe:  {ocr._tesseract_exe}')
print(f'语言:           {ocr._lang}')
print()

# 测试 1：生成一张包含多个文字的测试图片
tmp = tempfile.mkdtemp(prefix='dtest_')
img_path = os.path.join(tmp, 'test.png')
out_base = os.path.join(tmp, 'result')

# 测试图 1：一行英文
img1 = Image.new('RGB', (600, 120), color=(255, 255, 255))
draw = ImageDraw.Draw(img1)
font = ImageFont.truetype('arial.ttf', 36)
draw.text((20, 30), 'Hello World VisionClick Test', font=font, fill=(0, 0, 0))
img1.save(img_path)

env = os.environ.copy()
env['PATH'] = ocr._tesseract_dir + os.pathsep + env.get('PATH', '')

# 测试不同 PSM 值
for psm in ['3', '6', '7', '11', '13']:
    print(f'\n--- PSM {psm} (tesseract 默认文本块识别) ---')
    args = [ocr._tesseract_exe, img_path, out_base,
            '-l', ocr._lang, '--psm', psm,
            '--tessdata-dir', ocr._tessdata_dir, 'tsv']
    try:
        r = subprocess.run(args, capture_output=True, timeout=30,
                         cwd=ocr._tesseract_dir, env=env)
        tsv = out_base + '.tsv'
        if os.path.isfile(tsv):
            with open(tsv, 'r', encoding='utf-8') as f:
                content = f.read()
            lines = content.strip().split('\n')
            print(f'TSV 行数: {len(lines)}')
            # 分析 level=5 (word level)
            words = []
            for line in lines[1:]:
                parts = line.split('\t')
                if len(parts) >= 12:
                    level = parts[0]
                    text = parts[11].strip()
                    if text:
                        words.append((level, text, parts[6]))
            print(f'识别到 {len(words)} 个文字:')
            for lvl, txt, conf in words:
                print(f'  [level={lvl}] "{txt}" (conf={conf})')
        else:
            print(f'未生成 tsv，stderr: {r.stderr.decode("utf-8", errors="ignore")[:200]}')
    except Exception as e:
        print(f'错误: {e}')

# 测试 2：OCR 引擎 API 的实际返回
print(f'\n=== OCREngine.recognize() API 返回 ===')
results = ocr.recognize(img1)
print(f'results 数量: {len(results)}')
for i, (box, text, conf) in enumerate(results):
    print(f'  [{i}] text="{text}", conf={conf:.2f}, box={box}')

# 测试 3：多文本块（多行）
print(f'\n=== 测试多行文本 ===')
img2 = Image.new('RGB', (600, 300), color=(255, 255, 255))
draw = ImageDraw.Draw(img2)
draw.text((20, 20), 'First Line of Text', font=font, fill=(0, 0, 0))
draw.text((20, 80), 'Second Line Here', font=font, fill=(0, 0, 0))
draw.text((20, 140), 'Third Line 12345', font=font, fill=(0, 0, 0))
img2.save(img_path)

results2 = ocr.recognize(img2)
print(f'results 数量: {len(results2)}')
for i, (box, text, conf) in enumerate(results2):
    print(f'  [{i}] text="{text}", conf={conf:.2f}')

print('\n诊断完成')
