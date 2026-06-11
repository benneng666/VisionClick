"""OCR功能完整测试工具"""
import sys
import time
import pyperclip
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation

print("=" * 70)
print(" VisionClick OCR功能测试工具")
print("=" * 70)

# 初始化
ocr = OCREngine()
print(f"\n[1] OCR引擎: {'就绪' if ocr.is_initialized else '未就绪'}")

if not ocr.is_initialized:
    sys.exit(1)

# 全屏截图
print("\n[2] 准备全屏截图...")
print("    请在3秒内切换到要测试的窗口...")
time.sleep(3)

print("    正在截图...")
screenshot = Automation.screenshot()
print(f"    屏幕: {screenshot.size[0]}x{screenshot.size[1]}")

# 识别
print("\n[3] OCR识别中...")
results = ocr.recognize(screenshot)

if not results:
    print("    错误：未识别到文字！")
    sys.exit(1)

print(f"    识别到 {len(results)} 个文本块")

# 显示完整结果（带索引）
print("\n" + "=" * 70)
print(" 完整OCR识别结果（按索引顺序）")
print("=" * 70)

for i, (box, text, conf) in enumerate(results):
    x_center = (box[0][0] + box[2][0]) // 2
    y_center = (box[0][1] + box[2][1]) // 2

    # 高亮显示置信度
    conf_str = f"{conf:.2f}"
    if conf >= 0.95:
        conf_str = f"★{conf:.2f}"  # 高置信度

    print(f"\n索引[{i:2d}] | 文字: {text:40s} | 位置: ({x_center:4d},{y_center:4d}) | 置信: {conf_str}")

print("\n" + "=" * 70)

# 测试复制功能
print("\n测试复制功能：")
print("-" * 70)

# 清空剪贴板
pyperclip.copy("")

# 测试复制索引0, 1, 2
for test_index in [0, 1, 2]:
    if test_index < len(results):
        text = results[test_index][1]
        pyperclip.copy(text)
        time.sleep(0.1)
        clipboard_content = pyperclip.paste()

        match = "✓" if clipboard_content == text else "✗"
        print(f"  复制索引[{test_index}]: '{text}' -> 剪贴板: '{clipboard_content}' {match}")
    else:
        print(f"  复制索引[{test_index}]: 超出范围")

print("\n" + "=" * 70)
print(" 使用说明：")
print("-" * 70)
print(" 1. 在VisionClick中添加 'OCR识别' 步骤（全屏模式）")
print(" 2. 添加 '点击' 步骤，设置:")
print("    - 目标: OCR结果")
print("    - 索引: 0-N（参考上表）")
print(" 3. 添加 '复制OCR结果' 步骤，设置索引")
print("")
print(" 注意：索引从0开始，按从上到下、从左到右顺序排列")
print("=" * 70)
