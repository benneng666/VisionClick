"""测试新 OCR 引擎的路径解析和识别能力。"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== 测试 OCR 引擎初始化 ===")
ocr = OCREngine()
print(f"OCR 初始化: {ocr.is_initialized}")
print(f"OCR 后端: {ocr.backend}")
print(f"OCR 错误: {ocr.last_error}")

if not ocr.is_initialized:
    print("OCR 引擎初始化失败！")
    sys.exit(1)

print("\n=== 测试 OCR 识别（全屏） ===")
time.sleep(2)
screenshot = Automation.screenshot()
print(f"截图: {screenshot.size}")

results = ocr.recognize(screenshot)
print(f"识别到 {len(results)} 个文本块")

if results:
    for i, (box, text, conf) in enumerate(results[:10]):
        print(f"  [{i}] '{text}' (置信度={conf:.2f})")

print("\n=== 测试 OCR 识别（带偏移） ===")
results_with_offset = ocr.recognize_with_offset(screenshot, 100, 200)
if results_with_offset:
    box, text, conf = results_with_offset[0]
    print(f"  第一个文本: '{text}'")
    print(f"  原坐标: ({results[0][0][0][0]}, {results[0][0][0][1]})")
    print(f"  偏移后: ({box[0][0]}, {box[0][1]})")

print("\n=== 测试通过 ===")
