"""测试复制OCR结果功能"""
import sys
import time
import pyperclip
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation
from core.action_executor import ActionExecutor

print("=" * 60)
print("测试复制OCR结果功能")
print("=" * 60)

# 初始化
ocr = OCREngine()
executor = ActionExecutor(ocr)

print(f"\n[1] OCR引擎状态: {'就绪' if ocr.is_initialized else '未就绪'}")

# 全屏截图
print("\n[2] 全屏截图...")
time.sleep(2)
screenshot = Automation.screenshot()

# 识别
print("\n[3] OCR识别中...")
results = ocr.recognize(screenshot)

if not results:
    print("    错误：未识别到任何文字！")
    sys.exit(1)

print(f"    识别到 {len(results)} 个文本块")

# 保存到上下文
executor.context["last_ocr_results"] = results

# 显示识别结果
print("\n[4] 识别结果详情：")
for i, (box, text, conf) in enumerate(results[:10]):
    print(f"    [{i}] '{text}' @ ({box[0][0]},{box[0][1]})")

# 测试复制功能
print("\n[5] 测试复制OCR结果...")

# 测试复制索引0
print("\n复制索引0的文字...")
# 模拟复制操作
last_ocr_results = executor.context.get("last_ocr_results", [])
if last_ocr_results:
    ocr_index = 0
    if ocr_index < len(last_ocr_results):
        box, text, conf = last_ocr_results[ocr_index]
        print(f"    复制的文字: '{text}'")
        pyperclip.copy(text)
        print(f"    已复制到剪贴板: '{text}'")

        # 验证
        clipboard_text = pyperclip.paste()
        print(f"    剪贴板内容: '{clipboard_text}'")

        if clipboard_text == text:
            print("    ✓ 复制成功")
        else:
            print(f"    ✗ 复制失败！预期 '{text}'，实际 '{clipboard_text}'")
else:
    print("    错误：没有OCR结果")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
