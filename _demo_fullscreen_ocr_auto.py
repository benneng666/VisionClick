"""全屏OCR演示 - 自动运行版本"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== VisionClick 全屏OCR演示 ===")
print("\n[1/3] 初始化OCR引擎...")

# 初始化OCR引擎
ocr = OCREngine()
print(f"      OCR引擎状态: {'就绪' if ocr.is_initialized else '未就绪'}")

if not ocr.is_initialized:
    print("错误：OCR引擎未初始化")
    sys.exit(1)

# 全屏截图
print("\n[2/3] 正在进行全屏截图...")
time.sleep(1)  # 给用户时间切换窗口
screenshot = Automation.screenshot()
print(f"      屏幕分辨率: {screenshot.size}")

# 识别文字
print("\n[3/3] 正在识别屏幕文字...")
results = ocr.recognize(screenshot)

if not results:
    print("未识别到任何文字")
    sys.exit(1)

print(f"\n=== 识别结果 ===")
print(f"共识别到 {len(results)} 个文本块\n")

# 显示识别结果
for i, (box, text, conf) in enumerate(results[:15]):
    x, y = box[0][0], box[0][1]
    x_center = (box[0][0] + box[2][0]) // 2
    y_center = (box[0][1] + box[2][1]) // 2
    print(f"  [{i:2d}] '{text}'")
    print(f"     位置: ({x_center}, {y_center})")
    print(f"     置信度: {conf:.2f}\n")

if len(results) > 15:
    print(f"  ... 还有 {len(results) - 15} 个结果未显示")

print("\n=== 如何在VisionClick中使用 ===")
print("1. 添加步骤 -> 添加操作 -> OCR识别（全屏模式）")
print("2. 添加操作 -> 点击 -> 目标选择 'OCR结果'")
print("3. 设置 'OCR结果索引' 选择要点击的文字")
print("4. 运行步骤，自动识别全屏文字并点击\n")
print("示例工作流程:")
print("  步骤1: OCR识别（全屏）")
print("  操作1: 点击 OCR结果[0]（点击第一个识别到的文字）")
print("  操作2: 输入文字（使用OCR识别到的文字）")