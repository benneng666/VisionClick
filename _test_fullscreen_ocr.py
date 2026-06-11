"""测试全屏OCR识别功能"""
import sys
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== 全屏OCR测试 ===")

# 初始化OCR引擎
ocr = OCREngine()
print(f"OCR引擎初始化: {ocr.is_initialized}")
print(f"OCR后端: {ocr.backend}")

if not ocr.is_initialized:
    print("错误：OCR引擎未初始化")
    sys.exit(1)

# 全屏截图
print("\n正在进行全屏截图...")
screenshot = Automation.screenshot()
print(f"截图尺寸: {screenshot.size}")

# 识别文字
print("\n正在识别文字...")
results = ocr.recognize(screenshot)

if results:
    print(f"\n识别到 {len(results)} 个文本块:")
    for i, (box, text, conf) in enumerate(results):
        x, y = box[0][0], box[0][1]
        print(f"  [{i}] '{text}' (置信度: {conf:.2f}) 位置: ({x}, {y})")
        
        if i >= 10:
            print(f"  ... 还有 {len(results) - 10} 个结果")
            break
    
    print(f"\n=== 测试坐标有效性 ===")
    # 第一个识别到的文字坐标
    if results:
        first_box = results[0][0]
        x_center = (first_box[0][0] + first_box[2][0]) // 2
        y_center = (first_box[0][1] + first_box[2][1]) // 2
        print(f"第一个文字中心坐标: ({x_center}, {y_center})")
        print(f"文字内容: '{results[0][1]}'")
        
else:
    print("未识别到任何文字")

print("\n=== 测试完成 ===")
