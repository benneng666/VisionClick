# -*- mode: python ; coding: utf-8 -*-
import os
import rapidocr_onnxruntime

block_cipher = None

rapidocr_pkg_dir = os.path.dirname(os.path.abspath(rapidocr_onnxruntime.__file__))
print(f"打包RapidOCR: {rapidocr_pkg_dir}")

# 手动收集rapidocr文件
rapidocr_datas = []
for root, dirs, files in os.walk(rapidocr_pkg_dir):
    for f in files:
        src = os.path.join(root, f)
        rel = os.path.relpath(src, rapidocr_pkg_dir)
        dst = os.path.join('rapidocr_onnxruntime', os.path.dirname(rel))
        rapidocr_datas.append((src, dst))

a = Analysis(
    ['_ocr_diagnostic_exe.py'],
    pathex=[],
    binaries=[],
    datas=rapidocr_datas,
    hiddenimports=['rapidocr_onnxruntime'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'scipy', 'pandas', 'numpy.f2py', 'IPython', 'PySide2', 'PySide6', 'PyQt6', 'pytest', 'tornado', 'sympy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='OCR_Diagnostic',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
