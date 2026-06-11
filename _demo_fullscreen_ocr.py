"""全屏OCR完整演示 - 识别屏幕文字并进行操作"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=== VisionClick 全屏OCR演示 ===")
print("此演示展示如何：")
print("1. 全屏截图并识别所有文字")
print("2. 查找指定文字")
print("3. 基于OCR结果进行点击操作\n")

# 初始化OCR引擎
ocr = OCREngine()
print(f"[1/3] 初始化OCR引擎...")
print(f"      OCR引擎状态: {'就绪' if ocr.is_initialized else '未就绪'}")

if not ocr.is_initialized:
    print("错误：OCR引擎未初始化")
    sys.exit(1)

# 等待用户准备
input("请切换到要识别的窗口，然后按 Enter 键继续...")

# 全屏截图
print("\n[2/3] 正在进行全屏截图...")
screenshot = Automation.screenshot()
print(f"      屏幕分辨率: {screenshot.size}")

# 识别文字
print("\n[3/3] 正在识别屏幕文字...")
results = ocr.recognize(screenshot)

if not results:
    print("未识别到任何文字")
    sys.exit(1)

print(f"\n识别完成！共识别到 {len(results)} 个文本块")
print("\n--- 识别结果摘要 ---")
for i, (box, text, conf) in enumerate(results[:20]):
    x, y = box[0][0], box[0][1]
    print(f"  [{i:2d}] '{text}' @ ({x:4d}, {y:4d}) [{conf:.2f}]")
if len(results) > 20:
    print(f"  ... 还有 {len(results) - 20} 个结果")

# 搜索功能演示
print("\n--- 搜索演示 ---")
search_query = input("请输入要搜索的文字: ").strip()

if search_query:
    found_items = []
    for i, (box, text, conf) in enumerate(results):
        if search_query in text:
            x_center = (box[0][0] + box[2][0]) // 2
            y_center = (box[0][1] + box[2][1]) // 2
            found_items.append((i, text, x_center, y_center, conf))
    
    if found_items:
        print(f"\n找到 {len(found_items)} 个匹配:")
        for i, text, x, y, conf in found_items:
            print(f"  [{i}] '{text}' @ ({x}, {y})")
        
        # 自动点击第一个匹配
        first_item = found_items[0]
        print(f"\n3秒后将点击第一个匹配项 '{first_item[1]}'...")
        time.sleep(3)
        
        Automation.move_to(first_item[2], first_item[3])
        time.sleep(0.5)
        Automation.click(first_item[2], first_item[3])
        print(f"已点击位置 ({first_item[2]}, {first_item[3]})")
    else:
        print(f"未找到包含 '{search_query}' 的文字")

print("\n=== 演示完成 ===")
print("\n在VisionClick软件中使用方法：")
print("1. 添加步骤 -> 添加操作 -> OCR识别（保持默认全屏模式）")
print("2. 添加操作 -> 点击 -> 选择目标为 'OCR结果'")
print("3. 设置 'OCR结果索引' 来选择要点击的文字（从0开始）")
print("4. 运行步骤，软件会自动识别全屏文字并点击指定索引的文字")