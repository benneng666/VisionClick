# -*- mode: python ; coding: utf-8 -*-
"""VisionClick PyInstaller 打包脚本 - onedir 版本（用于分析体积）。"""
import os

project_root = os.path.abspath(os.path.dirname(SPEC))

datas = []
tesseract_dir = os.path.join(project_root, 'tesseract')
if os.path.isdir(tesseract_dir):
    datas.append((tesseract_dir, 'tesseract'))

config_json = os.path.join(project_root, 'config.json')
if os.path.isfile(config_json):
    datas.append((config_json, '.'))

excludes = [
    'easyocr', 'torch', 'torchvision', 'torchaudio',
    'cv2', 'opencv_python', 'opencv_python_headless',
    'numpy', 'scipy', 'scikit_image', 'skimage',
    'matplotlib', 'pandas',
    'PyQt5.QtWebEngineWidgets', 'PyQt5.QtWebEngineCore',
    'PyQt5.QtWebEngine', 'PyQt5.QtWebChannel',
    'PyQt5.QtWebKit', 'PyQt5.QtWebKitWidgets',
    'PyQt5.QtQml', 'PyQt5.QtQuick', 'PyQt5.QtQuickWidgets',
    'PyQt5.QtSql', 'PyQt5.QtXml', 'PyQt5.QtXmlPatterns',
    'PyQt5.QtBluetooth', 'PyQt5.QtNfc',
    'PyQt5.QtPositioning', 'PyQt5.QtLocation',
    'PyQt5.QtMultimedia', 'PyQt5.QtMultimediaWidgets',
    'PyQt5.QtSensors', 'PyQt5.QtSerialPort', 'PyQt5.QtOpenGL',
    'unittest', 'pytest', 'pydoc', 'doctest', 'lib2to3',
]

a = Analysis(
    ['main.py'],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='VisionClick',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='VisionClick_dir',
)
