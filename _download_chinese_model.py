"""下载 tesseract 中文语言模型 chi_sim.traineddata。"""
import os
import sys
import urllib.request

tessdata_dir = r'C:\Users\25871\Desktop\ocr网页\tesseract\tessdata'
target_file = os.path.join(tessdata_dir, 'chi_sim.traineddata')

sources = [
    ('gitcode 国内镜像', 'https://gitcode.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata'),
    ('github 主库', 'https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata'),
    ('tessdata_fast 精简版', 'https://github.com/tesseract-ocr/tessdata_fast/raw/main/chi_sim.traineddata'),
]

def download(url, desc):
    print(f'[{desc}] {url}')
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=60) as response:
            total = response.headers.get('Content-Length')
            total = int(total) if total else 0
            data = response.read()
        with open(target_file + '.downloading', 'wb') as f:
            f.write(data)
        os.replace(target_file + '.downloading', target_file)
        size_mb = os.path.getsize(target_file) / 1024 / 1024
        print('  完成！大小: {:.1f} MB'.format(size_mb))
        return True
    except Exception as e:
        print('  失败:', str(e)[:120])
        if os.path.isfile(target_file + '.downloading'):
            os.remove(target_file + '.downloading')
        return False

print('开始下载 chi_sim.traineddata (中文简体模型)...')
print('目标目录:', tessdata_dir)
print()

for name, url in sources:
    if download(url, name):
        print('\n✓ 中文模型下载完成！')
        print('文件位置:', target_file)
        sys.exit(0)

print('\n✗ 自动下载失败。')
print()
print('请手动下载:')
print('  浏览器打开任一地址，另存为 chi_sim.traineddata:')
for name, url in sources:
    print(f'    {name}: {url}')
print('  保存到:', tessdata_dir)
print('  保存完成后，告诉我"已下载"，我帮你重新打包。')
print()
print('或者，你可直接在浏览器里打开:')
print('  https://github.com/tesseract-ocr/tessdata/blob/main/chi_sim.traineddata')
print('  (页面右上角有 Download 按钮，约 40-50 MB)')
