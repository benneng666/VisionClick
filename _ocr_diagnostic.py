"""OCR诊断工具 - 测试全屏识别和点击精度"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=" * 60)
print("VisionClick OCR诊断工具")
print("=" * 60)

# 初始化
ocr = OCREngine()
print(f"\n[1] OCR引擎状态: {'就绪' if ocr.is_initialized else '未就绪'}")

if not ocr.is_initialized:
    print("错误：OCR引擎未初始化")
    sys.exit(1)

# 全屏截图
print("\n[2] 全屏截图...")
time.sleep(2)
screenshot = Automation.screenshot()
print(f"    屏幕分辨率: {screenshot.size[0]}x{screenshot.size[1]}")

# 识别
print("\n[3] OCR识别中...")
results = ocr.recognize(screenshot)

if not results:
    print("    警告：未识别到任何文字！")
    sys.exit(1)

print(f"    识别到 {len(results)} 个文本块")

# 显示所有结果
print("\n" + "=" * 60)
print("识别结果列表（用于测试点击）")
print("=" * 60)

for i, (box, text, conf) in enumerate(results):
    # 计算文本块的中心坐标和边界
    x_min = min(pt[0] for pt in box)
    y_min = min(pt[1] for pt in box)
    x_max = max(pt[0] for pt in box)
    y_max = max(pt[1] for pt in box)

    x_center = (x_min + x_max) // 2
    y_center = (y_min + y_max) // 2

    print(f"\n[{i:2d}] 文字: '{text}'")
    print(f"     置信度: {conf:.2f}")
    print(f"     边界: 左上({x_min},{y_min}) 右下({x_max},{y_max})")
    print(f"     中心: ({x_center},{y_center})")

# 测试点击
print("\n" + "=" * 60)
print("点击测试")
print("=" * 60)
print("\n将依次点击识别到的前5个文字的位置...")
print("按 Ctrl+C 停止测试\n")

time.sleep(2)

for i, (box, text, conf) in enumerate(results[:5]):
    x_min = min(pt[0] for pt in box)
    y_min = min(pt[1] for pt in box)
    x_max = max(pt[0] for pt in box)
    y_max = max(pt[1] for pt in box)

    x_center = (x_min + x_max) // 2
    y_center = (y_min + y_max) // 2

    print(f"点击 [{i}] '{text}' @ ({x_center},{y_center})")

    # 移动鼠标
    Automation.move_to(x_center, y_center)
    time.sleep(1.5)

    # 单击
    Automation.click(x_center, y_center)
    time.sleep(1)

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)
print("\n如果点击位置与文字不匹配，可能是：")
print("1. DPI缩放设置问题")
print("2. 坐标基准不一致")
print("3. 多显示器配置问题")
