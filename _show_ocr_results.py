"""OCR识别结果可视化工具 - 显示每个文本块的位置和索引"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== OCR识别结果可视化 ===")
print("等待3秒后截图...")
time.sleep(3)

# 初始化OCR
ocr = OCREngine()

# 全屏截图
screenshot = Automation.screenshot()
print(f"截图尺寸: {screenshot.size}")

# 识别
results = ocr.recognize(screenshot)
print(f"识别到 {len(results)} 个文本块\n")

# 显示所有识别结果
print("=" * 80)
print(f"{'索引':^6} | {'文字':^30} | {'位置(X,Y)':^15} | {'置信度':^8}")
print("=" * 80)

for i, (box, text, conf) in enumerate(results):
    x_center = (box[0][0] + box[2][0]) // 2
    y_center = (box[0][1] + box[2][1]) // 2
    text_display = text if len(text) <= 30 else text[:27] + "..."
    
    # 高亮包含"work"或"Work"的结果
    highlight = ""
    if "work" in text.lower():
        highlight = " <<< 包含 work"
    
    print(f"{i:^6} | {text_display:^30} | ({x_center:4d},{y_center:4d})   | {conf:^8.2f}{highlight}")

print("=" * 80)
print("\n使用方法:")
print("1. 在VisionClick中添加 'OCR识别' 操作（全屏模式）")
print("2. 添加 '复制OCR结果' 操作")
print("3. 设置 'OCR结果索引' 为上表中对应的索引")
print("\n例如：如果 'Work' 在索引5，就设置索引为5")
