"""测试程序能否正常启动"""
import sys
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

print("[1] 导入核心模块...")

try:
    from core.ocr_engine import OCREngine
    print("  ✓ OCREngine 导入成功")
except Exception as e:
    print(f"  ✗ OCREngine 导入失败: {e}")
    sys.exit(1)

try:
    from core.action_executor import ActionExecutor, ActionExecutorError
    print("  ✓ ActionExecutor 导入成功")
except Exception as e:
    print(f"  ✗ ActionExecutor 导入失败: {e}")
    sys.exit(1)

try:
    from core.automation import Automation
    print("  ✓ Automation 导入成功")
except Exception as e:
    print(f"  ✗ Automation 导入失败: {e}")
    sys.exit(1)

try:
    from core.step_data import ActionType, Action
    print("  ✓ StepData 导入成功")
except Exception as e:
    print(f"  ✗ StepData 导入失败: {e}")
    sys.exit(1)

print("\n[2] 初始化 OCR 引擎...")
try:
    ocr = OCREngine()
    print(f"  OCR 初始化: {ocr.is_initialized}")
    print(f"  OCR 后端: {ocr.backend}")
    if not ocr.is_initialized:
        print(f"  OCR 错误: {ocr.last_error}")
except Exception as e:
    print(f"  ✗ OCR 初始化失败: {e}")
    import traceback
    traceback.print_exc()

print("\n[3] 创建 ActionExecutor...")
try:
    executor = ActionExecutor(ocr)
    print("  ✓ ActionExecutor 创建成功")
except Exception as e:
    print(f"  ✗ ActionExecutor 创建失败: {e}")
    import traceback
    traceback.print_exc()

print("\n[4] 测试全屏 OCR...")
try:
    from core.automation import Automation
    screenshot = Automation.screenshot()
    print(f"  截图尺寸: {screenshot.size}")
    results = ocr.recognize(screenshot)
    print(f"  识别到 {len(results)} 个文本块")
except Exception as e:
    print(f"  ✗ OCR 识别失败: {e}")
    import traceback
    traceback.print_exc()

print("\n[5] 测试 PyQt5 UI...")
try:
    from PyQt5.QtWidgets import QApplication, QWidget
    app = QApplication([])
    print("  ✓ PyQt5 导入成功")
except Exception as e:
    print(f"  ✗ PyQt5 导入失败: {e}")
    import traceback
    traceback.print_exc()

try:
    from ui.main_window import MainWindow
    print("  ✓ MainWindow 导入成功")
except Exception as e:
    print(f"  ✗ MainWindow 导入失败: {e}")
    import traceback
    traceback.print_exc()

print("\n=== 测试完成 ===")
