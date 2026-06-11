"""测试全屏OCR + 点击操作"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== 全屏OCR + 点击操作测试 ===")

# 初始化OCR引擎
ocr = OCREngine()
print(f"OCR引擎初始化: {ocr.is_initialized}")

if not ocr.is_initialized:
    print("错误：OCR引擎未初始化")
    sys.exit(1)

# 全屏截图
print("\n1. 正在进行全屏截图...")
screenshot = Automation.screenshot()
print(f"截图尺寸: {screenshot.size}")

# 识别文字
print("\n2. 正在识别文字...")
results = ocr.recognize(screenshot)

if not results:
    print("未识别到任何文字")
    sys.exit(1)

print(f"识别到 {len(results)} 个文本块")

# 显示部分识别结果
print("\n3. 识别结果示例:")
for i, (box, text, conf) in enumerate(results[:15]):
    x, y = box[0][0], box[0][1]
    print(f"  [{i}] '{text}' (置信度: {conf:.2f}) 位置: ({x}, {y})")

# 查找特定文字并点击
target_text = "自动化"
print(f"\n4. 查找并点击 '{target_text}'...")

found = False
for box, text, conf in results:
    if target_text in text:
        # 计算文字中心坐标
        x_center = (box[0][0] + box[2][0]) // 2
        y_center = (box[0][1] + box[2][1]) // 2
        
        print(f"找到 '{text}'，位置: ({x_center}, {y_center})")
        print("5秒后将点击该位置...")
        
        time.sleep(5)
        
        # 移动鼠标到目标位置
        Automation.move_to(x_center, y_center)
        time.sleep(0.5)
        
        # 点击
        Automation.click(x_center, y_center)
        print(f"已点击 ({x_center}, {y_center})")
        found = True
        break

if not found:
    print(f"未找到 '{target_text}'")

print("\n=== 测试完成 ===")
