"""EXE环境OCR诊断程序"""
import sys
import os
import time
import tempfile
import traceback

os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

if getattr(sys, 'frozen', False):
    print("[EXE模式]")
    if hasattr(sys, '_MEIPASS'):
        print(f"  临时目录: {sys._MEIPASS}")
        sys.path.insert(0, sys._MEIPASS)
else:
    print("[开发模式]")

print("=" * 60)
print(" EXE环境OCR诊断程序")
print("=" * 60)

try:
    print("\n[1] 导入rapidocr_onnxruntime...")
    from rapidocr_onnxruntime import RapidOCR
    print("    ✓ 模块导入成功")

    print("\n[2] 初始化RapidOCR...")
    ocr = RapidOCR()
    print("    ✓ 初始化成功")

    print("\n[3] 测试截图...")
    import pyautogui
    screenshot = pyautogui.screenshot()
    print(f"    ✓ 截图: {screenshot.size}")

    tmp_dir = tempfile.mkdtemp(prefix='vcdiag_')
    img_path = os.path.join(tmp_dir, 'test_input.png')
    screenshot.save(img_path)
    print(f"    ✓ 已保存: {img_path}")

    print("\n[4] 执行OCR识别...")
    result = ocr(img_path)
    if isinstance(result, tuple) and len(result) > 0:
        raw = result[0]
    else:
        raw = result

    if raw:
        print(f"    ✓ 识别到 {len(raw)} 个文本块")
        for i, item in enumerate(raw[:10]):
            try:
                box, text, conf = item
                print(f"       [{i}] '{text}'")
            except:
                pass
    else:
        print("    ✗ 未识别到任何文字")
        print(f"    原始结果: {result}")

except Exception as e:
    print(f"\n    ✗ 错误: {e}")
    traceback.print_exc()

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)

if getattr(sys, 'frozen', False):
    print("\n按任意键退出...")
    try:
        input()
    except:
        pass
