"""VisionClick 一键打包脚本。

用法:
    python build_exe.py

步骤:
    1. 检查 Python & PyInstaller 是否可用
    2. 检查 tesseract 目录是否存在
    3. 清理旧的 build/dist 目录
    4. 执行 pyinstaller 打包
    5. 报告产物大小
"""
import os
import shutil
import subprocess
import sys


def run(cmd, **kwargs):
    print(f'\n>>> {cmd}')
    result = subprocess.run(cmd, shell=True, **kwargs)
    return result


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    print('=' * 60)
    print('VisionClick 打包工具')
    print('=' * 60)

    # 1. 检查 Python
    print(f'\n[1/5] 检查 Python 环境: {sys.version}')

    # 2. 检查 PyInstaller
    try:
        import PyInstaller
        print(f'      PyInstaller 已安装: v{PyInstaller.__version__}')
    except ImportError:
        print('      [警告] PyInstaller 未安装，正在安装...')
        run('python -m pip install pyinstaller')

    # 3. 检查 tesseract 目录
    tesseract_dir = os.path.join(script_dir, 'tesseract')
    tess_exe = os.path.join(tesseract_dir, 'tesseract.exe')
    if os.path.isfile(tess_exe):
        size_mb = os.path.getsize(tess_exe) / 1024 / 1024
        print(f'      tesseract.exe 存在 ({size_mb:.1f} MB)')
    else:
        print('      [警告] tesseract/tesseract.exe 不存在')
        print('      OCR 功能将不可用（GUI 仍可运行）')

    # 检查语言包
    tessdata_dir = os.path.join(tesseract_dir, 'tessdata')
    if os.path.isdir(tessdata_dir):
        langs = []
        for f in os.listdir(tessdata_dir):
            if f.endswith('.traineddata'):
                langs.append(f.replace('.traineddata', ''))
        if langs:
            print(f'      可用语言: {", ".join(langs)}')
        else:
            print('      [警告] 未找到任何 .traineddata 语言包')
    else:
        print('      [警告] tessdata/ 目录不存在')

    # 4. 清理旧产物
    print('\n[2/5] 清理旧的 build/dist 目录...')
    for name in ('build', 'dist'):
        path = os.path.join(script_dir, name)
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
            print(f'      已删除 {name}/')

    # 5. 执行打包
    print('\n[3/5] 执行 PyInstaller 打包...')
    print('      这可能需要几分钟时间...')
    result = run('python -m PyInstaller VisionClick.spec --clean')
    if result.returncode != 0:
        print(f'\n[错误] 打包失败，退出码: {result.returncode}')
        sys.exit(1)

    # 6. 报告产物
    print('\n[4/5] 检查打包产物...')
    dist_dir = os.path.join(script_dir, 'dist')
    exe_path = os.path.join(dist_dir, 'VisionClick.exe')
    if os.path.isfile(exe_path):
        size_mb = os.path.getsize(exe_path) / 1024 / 1024
        print(f'      ✓ VisionClick.exe 生成成功: {exe_path}')
        print(f'      ✓ 体积: {size_mb:.1f} MB')

        # 目标体积对照
        if size_mb <= 60:
            verdict = '优秀 ✨'
        elif size_mb <= 100:
            verdict = '良好 ✓'
        elif size_mb <= 150:
            verdict = '一般，可接受'
        else:
            verdict = '偏大，建议进一步精简'
        print(f'      ✓ 体积评级: {verdict}')
    else:
        print('      [错误] 未找到 VisionClick.exe')
        print('      dist/ 目录内容:', os.listdir(dist_dir))

    print('\n[5/5] 完成！')
    print('=' * 60)
    print(f'可执行文件位置: {exe_path}')
    print('双击运行即可启动 VisionClick')
    print('=' * 60)


if __name__ == '__main__':
    main()
