# -*- mode: python ; coding: utf-8 -*-
"""VisionClick PyInstaller 打包脚本（基于 RapidOCR/ONNX 版）。

策略:
1. rapidocr_onnxruntime 自动被 PyInstaller 作为模块收集
2. 手动把 ONNX 模型文件（rapidocr_onnxruntime/models/*.onnx）
   作为 data 打包，运行时解压到 _MEIPASS/rapidocr_models/
3. 只排除明确不需要的大型依赖
"""
import os
import sys

project_root = os.path.abspath(os.path.dirname(SPEC))

# ==== datas ====
datas = []

# rapidocr 完整包（包括 config.yaml 和所有组件）
try:
    import rapidocr_onnxruntime
    rapidocr_pkg_dir = os.path.dirname(os.path.abspath(rapidocr_onnxruntime.__file__))
    if os.path.isdir(rapidocr_pkg_dir):
        # 打包整个 rapidocr_onnxruntime 目录到 _MEIPASS/rapidocr_onnxruntime/
        datas.append((rapidocr_pkg_dir, 'rapidocr_onnxruntime'))
        print(f'  + 打包 RapidOCR 完整包: {rapidocr_pkg_dir}')
    else:
        print(f'  ! 警告: 找不到 rapidocr_onnxruntime 目录: {rapidocr_pkg_dir}')
except Exception as e:
    print(f'  ! 警告: 无法定位 rapidocr_onnxruntime: {e}')

# 项目配置文件
config_json = os.path.join(project_root, 'config.json')
if os.path.isfile(config_json):
    datas.append((config_json, '.'))

# ==== excludes: 明确不需要的大型模块 ====
excludes = [
    # 旧的 OCR 依赖（已被 RapidOCR 替代，但 RapidOCR 需要 cv2！）
    'easyocr', 'torch', 'torchvision', 'torchaudio',
    # 'cv2', 'opencv_python', 'opencv_python_headless',  # RapidOCR 需要 cv2，不能排除！
    'scipy', 'scikit_image', 'skimage', 'matplotlib', 'pandas',
    # tesseract 相关（不再使用）
    'pytesseract', 'tesseract',
    # PyQt5 中未使用的大型模块
    'PyQt5.QtWebEngineWidgets', 'PyQt5.QtWebEngineCore',
    'PyQt5.QtWebEngine', 'PyQt5.QtWebChannel',
    'PyQt5.QtWebKit', 'PyQt5.QtWebKitWidgets',
    'PyQt5.QtQml', 'PyQt5.QtQuick', 'PyQt5.QtQuickWidgets',
    'PyQt5.QtSql', 'PyQt5.QtXml', 'PyQt5.QtXmlPatterns',
    'PyQt5.QtBluetooth', 'PyQt5.QtNfc',
    'PyQt5.QtPositioning', 'PyQt5.QtLocation',
    'PyQt5.QtMultimedia', 'PyQt5.QtMultimediaWidgets',
    'PyQt5.QtSensors', 'PyQt5.QtSerialPort',
    'PyQt5.QtOpenGL', 'PyQt5.QtPdf', 'PyQt5.QtPdfWidgets',
    'PyQt5.QtTest',
    # Tkinter（界面用 Qt）
    'tkinter', 'Tkinter', '_tkinter', 'tcl', 'tk',
    # 调试/测试
    'unittest', 'pytest', 'pydoc', 'doctest', 'lib2to3',
    'IPython', 'ipykernel', 'jupyter', 'notebook',
]

hiddenimports = [
    'pynput._util.win32',
    'rapidocr_onnxruntime',
    # 项目内的包（PyInstaller 静态分析可能漏检）
    'core',
    'core.action_executor',
    'core.automation',
    'core.executor',
    'core.hotkey_listener',
    'core.ocr_engine',
    'core.recorder',
    'core.step_data',
    'ui',
    'ui.action_edit_dialog',
    'ui.log_browser',
    'ui.main_window',
    'ui.point_picker',
    'ui.region_selector',
    'ui.step_list_widget',
]

a = Analysis(
    ['main.py'],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

# ==== 过滤 datas: 删除不需要的 Qt 资源 ====
data_blacklist_keywords = [
    'qtwebengine', 'qtquick', 'qtqml', 'qtsql', 'qtlocation',
    'qtmultimedia', 'qtsensors', 'qtserialport', 'qtbluetooth',
    'nfc', 'qtpositioning',
]

filtered_datas = []
for dest, src, typecode in a.datas:
    dest_lower = str(dest).lower()
    skip = False
    for kw in data_blacklist_keywords:
        if kw in dest_lower:
            skip = True
            break
    if not skip:
        filtered_datas.append((dest, src, typecode))

a.datas = filtered_datas

print(f'=== 打包统计 ===')
print(f'binaries: {len(a.binaries)} 项')
print(f'datas: {len(a.datas)} 项')

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='VisionClick',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 关闭控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
