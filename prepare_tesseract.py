#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""获取 tesseract Windows 二进制——无需管理员权限。
步骤：
  1) 下载 7z 的 MSI 包，用 msiexec /a 做"管理安装"（无需提升），得到 7z.exe
  2) 用 7z.exe 解析 tesseract NSIS 安装包，提取 tesseract.exe + DLL
  3) 下载中文/英文语言包
  4) 结果放在 ./tesseract/
"""
import os
import sys
import shutil
import subprocess
import urllib.request
import ssl
import time

TMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TESS_DIR = os.path.join(BASE_DIR, 'tesseract')

INSTALLER_URL = 'https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe'
CHI_SIM_URL = 'https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata'
ENG_URL = 'https://github.com/tesseract-ocr/tessdata/raw/main/eng.traineddata'
Z7_MSI_URL = 'https://www.7-zip.org/a/7z2408.msi'


def download(url, out_path, max_retries=10):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    print(f'[下载] {os.path.basename(out_path)}')
    ctx = ssl.create_default_context()
    for attempt in range(max_retries):
        try:
            existing = os.path.getsize(out_path) if os.path.exists(out_path) else 0
            req = urllib.request.Request(url)
            if existing > 0:
                req.add_header('Range', f'bytes={existing}-')
            with urllib.request.urlopen(req, context=ctx, timeout=600) as resp:
                mode = 'ab' if existing > 0 and resp.status == 206 else 'wb'
                if mode == 'wb':
                    existing = 0
                total = int(resp.headers.get('Content-Length', 0)) + existing
                with open(out_path, mode) as f:
                    downloaded = existing
                    block = 8192 * 32
                    last_print = time.time()
                    while True:
                        chunk = resp.read(block)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        if time.time() - last_print > 3 and total:
                            pct = 100.0 * downloaded / total
                            print(f'  {downloaded/1024/1024:.1f} / {total/1024/1024:.1f} MB  ({pct:.0f}%)')
                            last_print = time.time()
            return True
        except Exception as e:
            print(f'  [尝试 {attempt+1}/{max_retries}] {e}')
            time.sleep(3)
    return False


def get_7z_exe():
    """用 msiexec /a 做 7z 的管理安装，无需管理员权限，得到 7z.exe。"""
    seven_zip_dir = os.path.join(TMP_DIR, '7z_install')
    seven_zip_exe = os.path.join(seven_zip_dir, 'Files\7-Zip\7z.exe')
    # 不同 MSI 版本的目录结构可能不同，先尝试常见的
    alt1 = os.path.join(seven_zip_dir, '7z.exe')
    alt2 = os.path.join(seven_zip_dir, 'Program Files\7-Zip\7z.exe')
    alt3 = os.path.join(seven_zip_dir, 'PFiles\7-Zip\7z.exe')
    for p in [seven_zip_exe, alt1, alt2, alt3]:
        if os.path.exists(p):
            return p

    # 系统是否已有 7z？
    for p in [r'C:\Program Files\7-Zip\7z.exe',
              r'C:\Program Files (x86)\7-Zip\7z.exe']:
        if os.path.exists(p):
            return p

    # 下载 7z MSI 包，然后管理安装
    msi = os.path.join(TMP_DIR, '7z.msi')
    if not (os.path.exists(msi) and os.path.getsize(msi) > 1024 * 1024):
        if not download(Z7_MSI_URL, msi):
            return None
    print(f'[7z] 用 msiexec /a 提取 7z 到 {seven_zip_dir}（无需管理员权限）')
    os.makedirs(seven_zip_dir, exist_ok=True)
    try:
        r = subprocess.run(
            ['msiexec', '/a', msi, '/qn', f'TARGETDIR={seven_zip_dir}'],
            capture_output=True, text=True, timeout=300,
        )
        print(f'  msiexec 退出码: {r.returncode}')
    except Exception as e:
        print(f'  失败: {e}')
        return None

    time.sleep(2)
    # 再次尝试查找
    for root, _, files in os.walk(seven_zip_dir):
        if '7z.exe' in files:
            return os.path.join(root, '7z.exe')
    return None


def extract_nsis(seven_zip, installer, out_dir):
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    print(f'[提取] 用 {os.path.basename(seven_zip)} 解析 NSIS 安装包 -> {out_dir}')
    r = subprocess.run([seven_zip, 'x', '-y', f'-o{out_dir}', installer],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        print(f'  7z 返回码 {r.returncode}，输出: {(r.stdout or "")[-500:]} {(r.stderr or "")[-500:]}')
        return False
    return True


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    installer = os.path.join(TMP_DIR, 'tesseract-setup.exe')

    # ========== 1) 下载 tesseract NSIS 安装包 ==========
    if not (os.path.exists(installer) and os.path.getsize(installer) > 18 * 1024 * 1024):
        if not download(INSTALLER_URL, installer):
            print('[X] 安装包下载失败')
            sys.exit(1)
    print(f'[OK] tesseract 安装包 {os.path.getsize(installer)/1024/1024:.1f} MB')

    # ========== 2) 获取 7z.exe ==========
    seven_zip = get_7z_exe()
    if not seven_zip:
        print('[X] 无法获取 7z.exe。请手动安装 7-Zip 后重试。')
        sys.exit(2)
    print(f'[OK] 7z 工具: {seven_zip}')

    # ========== 3) 解析 NSIS ==========
    extracted = os.path.join(TMP_DIR, 'tesseract_extracted')
    if not os.path.exists(os.path.join(extracted, 'tesseract.exe')):
        if not extract_nsis(seven_zip, installer, extracted):
            # 再次尝试 —— NSIS 有时要先解一层
            inner = os.path.join(extracted, '$PLUGINSDIR')
            print(f'  尝试在 {inner} 中查找内嵌的 7z...')

    # 查找 tesseract.exe（7z 对 NSIS 的解压结果目录结构不固定）
    te_exe = None
    if os.path.exists(extracted):
        for root, dirs, files in os.walk(extracted):
            # 跳过 plugin 目录（NSIS 安装程序自身文件）
            dirs[:] = [d for d in dirs if 'plugin' not in d.lower()]
            if 'tesseract.exe' in files:
                te_exe = os.path.join(root, 'tesseract.exe')
                print(f'[OK] 找到 tesseract.exe: {te_exe}')
                break

    if te_exe is None:
        print(f'[!] 7z 直接解析未找到 tesseract.exe。NSIS 结构可能需要特殊处理。')
        print('    打印目录树以调试：')
        if os.path.exists(extracted):
            for root, dirs, files in os.walk(extracted):
                level = root.replace(extracted, '').count(os.sep)
                indent = ' ' * 2 * level
                print(f'{indent}{os.path.basename(root)}/')
                subindent = ' ' * 2 * (level + 1)
                for fn in files[:20]:
                    print(f'{subindent}{fn}')

        # ========== 回退方案：直接请求用户允许 UAC ==========
        print('[提示] 7z 解析受限，尝试 PowerShell 提升权限安装 NSIS ...')
        manual_dir = os.path.join(TMP_DIR, 'tesseract_manual')
        if os.path.exists(manual_dir):
            shutil.rmtree(manual_dir)
        os.makedirs(manual_dir, exist_ok=True)

        ps_script = f'''
$installer = "{installer}"
$dest = "{manual_dir}"
if (-not (Test-Path $dest)) {{ New-Item -ItemType Directory -Path $dest -Force | Out-Null }}
Write-Host "Starting NSIS installer: $installer"
Write-Host "请在弹出的 UAC 对话框点击 是"
$proc = Start-Process -FilePath $installer -ArgumentList "/S","/D=$dest" -Verb RunAs -PassThru
$proc.WaitForExit(60000)
Write-Host "ExitCode: $($proc.ExitCode)"
Start-Sleep -Seconds 3
$exe = Get-ChildItem $dest -Recurse -Filter "tesseract.exe" -ErrorAction SilentlyContinue
if ($exe) {{ Write-Host "Found: $($exe.FullName)" }} else {{ Write-Host "NOT FOUND" }}
'''
        ps_file = os.path.join(TMP_DIR, 'run_nsis.ps1')
        with open(ps_file, 'w', encoding='utf-8') as f:
            f.write(ps_script)

        print(f'[运行] {ps_file} (需要您点击 UAC "是")')
        try:
            r = subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass',
                                '-NonInteractive', '-File', ps_file],
                               capture_output=True, text=True, timeout=180)
            print('  stdout:', (r.stdout or '')[:800])
            print('  stderr:', (r.stderr or '')[:500])
        except Exception as e:
            print(f'  失败: {e}')

        for root, dirs, files in os.walk(manual_dir):
            if 'tesseract.exe' in files:
                te_exe = os.path.join(root, 'tesseract.exe')
                break
        if te_exe:
            print(f'[OK] 交互式安装找到: {te_exe}')

    if te_exe is None:
        print('\n[!] 无法自动获取 tesseract.exe。建议手动：')
        print(f'    1) 双击 {installer} 安装 tesseract 到任意目录')
        print(f'    2) 把 tesseract.exe 及所在目录复制到 {os.path.join(TMP_DIR, "tesseract_installed")}')
        print('    3) 重新运行本脚本')
        sys.exit(3)

    # ========== 4) 复制核心文件 ==========
    tesseract_root = os.path.dirname(te_exe)
    if os.path.exists(TESS_DIR):
        shutil.rmtree(TESS_DIR)
    os.makedirs(TESS_DIR, exist_ok=True)

    for name in os.listdir(tesseract_root):
        src = os.path.join(tesseract_root, name)
        if os.path.isdir(src):
            if name.lower() == 'tessdata':
                shutil.copytree(src, os.path.join(TESS_DIR, name))
            continue
        lower = name.lower()
        if lower == 'tesseract.exe' or lower.endswith('.dll'):
            shutil.copy2(src, os.path.join(TESS_DIR, name))

    # ========== 5) 下载中文/英文 traineddata ==========
    tessdata_dir = os.path.join(TESS_DIR, 'tessdata')
    os.makedirs(tessdata_dir, exist_ok=True)

    for label, url, fname in [
        ('英文', ENG_URL, 'eng.traineddata'),
        ('简体中文', CHI_SIM_URL, 'chi_sim.traineddata'),
    ]:
        out = os.path.join(tessdata_dir, fname)
        if not (os.path.exists(out) and os.path.getsize(out) > 500 * 1024):
            if not download(url, out):
                print(f'  警告: {label} 语言包下载失败')
        else:
            print(f'[跳过] {fname} ({os.path.getsize(out)/1024/1024:.1f} MB)')

    # ========== 6) 验证 tesseract ==========
    print('[验证] tesseract --version ...')
    te = os.path.join(TESS_DIR, 'tesseract.exe')
    try:
        env = os.environ.copy()
        env['TESSDATA_PREFIX'] = tessdata_dir
        r = subprocess.run([te, '--version'], capture_output=True, text=True, timeout=30, env=env)
        print('  version:', (r.stdout or '').strip())
    except Exception as e:
        print(f'  警告: {e}')

    # ========== 7) 打印结果 ==========
    total = sum(os.path.getsize(os.path.join(r, f))
                for r, _, fs in os.walk(TESS_DIR) for f in fs)
    print(f'\n[完成] {TESS_DIR}  总大小: {total/1024/1024:.1f} MB')
    for root, _, files in os.walk(TESS_DIR):
        for fn in sorted(files):
            fp = os.path.join(root, fn)
            sz_kb = os.path.getsize(fp) / 1024
            if sz_kb > 1024:
                print(f'  {os.path.relpath(fp, TESS_DIR)} ({sz_kb/1024:.1f} MB)')
            else:
                print(f'  {os.path.relpath(fp, TESS_DIR)} ({sz_kb:.0f} KB)')


if __name__ == '__main__':
    main()
