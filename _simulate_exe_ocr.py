"""模拟VisionClick EXE中的OCR调用流程"""
import sys
import time
sys.path.insert(0, 'C:/Users/25871/Desktop/ocr网页')

from core.ocr_engine import OCREngine
from core.automation import Automation
from core.action_executor import ActionExecutor

print("=" * 60)
print("模拟VisionClick EXE中的OCR调用流程")
print("=" * 60)

# 初始化OCR引擎
print("\n[步骤1] 初始化OCR引擎...")
ocr = OCREngine()
print(f"       OCR初始化: {ocr.is_initialized}")

# 创建执行器
print("\n[步骤2] 创建ActionExecutor...")
executor = ActionExecutor(ocr)
print("       执行器已创建")

# 模拟OCR操作参数（从编辑框获取）
print("\n[步骤3] 准备OCR操作参数...")
params = {
    "scope": "fullscreen",      # 全屏模式（选择"全屏"时保存的值）
    "target_text": "",          # 没有设置目标文字
    "match_mode": "contains",
    "delay_after_ms": 0
}
print(f"       参数: {params}")

# 模拟步骤ROI（没有设置区域）
step_roi = {"x": 0, "y": 0, "width": 0, "height": 0}
print(f"       步骤ROI: {step_roi}")

# 执行OCR
print("\n[步骤4] 执行OCR识别...")
print("       等待3秒后截图...")
time.sleep(3)

try:
    result = executor._exec_ocr(params, step_roi)
    print(f"\n[结果] OCR执行成功: {result}")
    print(f"       识别结果数量: {len(executor.context.get('last_ocr_results', []))}")

    # 显示前10个结果
    results = executor.context.get('last_ocr_results', [])
    if results:
        print("\n       前10个识别结果:")
        for i, (box, text, conf) in enumerate(results[:10]):
            x = (box[0][0] + box[2][0]) // 2
            y = (box[0][1] + box[2][1]) // 2
            print(f"         [{i}] '{text}' @ ({x}, {y})")
except Exception as e:
    print(f"\n[错误] OCR执行失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
