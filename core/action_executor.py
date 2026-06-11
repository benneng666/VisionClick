"""VisionClick 动作执行器 - 执行 OCR/点击/输入/复制/粘贴/等待 等自动化动作。"""
import logging
import time
import pyperclip
from typing import Dict, Any, Optional, Tuple

from core.step_data import ActionType, Action
from core.ocr_engine import OCREngine
from core.automation import Automation

logger = logging.getLogger(__name__)

# 文本块合并参数
MERGE_DISTANCE_THRESHOLD = 20  # 像素，小于此距离的相邻文本块会被合并
LINE_HEIGHT_THRESHOLD = 15     # 像素，用于判断是否在同一行


class ActionExecutorError(Exception):
    """动作执行时发生的可预期错误（会显示给用户但不中断程序）。"""
    pass


# 向后兼容的异常别名
OCRFailureException = ActionExecutorError
TargetNotFoundException = ActionExecutorError


class ActionExecutor:
    def __init__(self, ocr_engine: OCREngine):
        self.ocr_engine = ocr_engine
        self.context: Dict[str, Any] = {}

    # --------------------------------------------------------------
    # 入口
    # --------------------------------------------------------------
    def execute(self, action: Action, step_roi: Dict[str, int], global_delay_ms: int) -> bool:
        """执行单个动作。返回 True（继续执行后续动作）或 False。"""
        self.context.setdefault("skip_remaining_actions", False)
        if self.context["skip_remaining_actions"]:
            return True

        action_type = action.type
        try:
            if action_type == ActionType.OCR:
                self._exec_ocr(action.params, step_roi)
            elif action_type == ActionType.CLICK:
                self._exec_click(action.params, step_roi)
            elif action_type == ActionType.INPUT:
                self._exec_input(action.params, step_roi)
            elif action_type == ActionType.COPY:
                self._exec_copy()
            elif action_type == ActionType.PASTE:
                self._exec_paste()
            elif action_type == ActionType.COPY_OCR_RESULT:
                self._exec_copy_ocr_result(action.params)
            elif action_type == ActionType.WAIT:
                self._exec_wait(action.params)

            # 动作后延时
            delay_ms = int(action.params.get("delay_after_ms", global_delay_ms or 0))
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)
            return True

        except ActionExecutorError as e:
            logger.warning(str(e))
            return True  # 可预期的错误不中断流程
        except Exception as e:
            logger.exception("执行动作出错: %s", e)
            return True  # 其它错误也不中断，记录日志即可

    # --------------------------------------------------------------
    # OCR 识别
    # --------------------------------------------------------------
    def _exec_ocr(self, params: Dict[str, Any], step_roi: Dict[str, int]) -> None:
        scope = params.get("scope", "fullscreen")

        # ---- 确定截图区域 ----
        # 动作级 ROI 优先级最高
        roi_x = params.get("roi_x")
        roi_y = params.get("roi_y")
        roi_width = params.get("roi_width")
        roi_height = params.get("roi_height")
        has_action_roi = (
            roi_x is not None and roi_y is not None
            and roi_width is not None and roi_height is not None
            and roi_width > 0 and roi_height > 0
        )

        offset_x, offset_y = 0, 0  # 屏幕坐标偏移
        if has_action_roi:
            # 使用动作级 ROI
            roi = {"x": roi_x, "y": roi_y, "width": roi_width, "height": roi_height}
            offset_x, offset_y = roi_x, roi_y
            image = Automation.screenshot(roi)
        elif scope == "fullscreen":
            # -------- 全屏模式：忽略 step_roi --------
            image = Automation.screenshot()
        elif scope == "region":
            # 区域模式：使用步骤级 ROI
            sw = step_roi.get("width", 0) or 0
            sh = step_roi.get("height", 0) or 0
            if sw > 0 and sh > 0:
                offset_x, offset_y = step_roi.get("x", 0), step_roi.get("y", 0)
                image = Automation.screenshot(step_roi)
            else:
                # 区域模式但未选区域：回退到全屏，不报错
                logger.warning("OCR 区域模式未设置区域，回退到全屏识别")
                image = Automation.screenshot()
        else:
            # 默认全屏
            image = Automation.screenshot()

        # ---- 识别文字 ----
        if not self.ocr_engine.is_initialized:
            raise ActionExecutorError("OCR 引擎未初始化")

        results = self.ocr_engine.recognize_with_offset(image, offset_x, offset_y)
        
        # 文本块合并：根据间距合并相邻的文本块
        merged_results = self._merge_text_blocks(results)
        logger.info("OCR 识别完成 - 原始 %d 个文本块，合并后 %d 个", len(results), len(merged_results))
        
        self.context["last_ocr_results"] = merged_results

        # ---- 文字条件判断 ----
        target_text = (params.get("target_text") or "").strip()
        match_mode = params.get("match_mode", "contains")

        if target_text and merged_results:
            # 大小写不敏感匹配
            target_lower = target_text.lower()
            matched = False
            matched_index = -1  # 记录匹配到的文本块索引
            
            if match_mode == "exact":
                # 精确匹配：找到任何一个完全相等的文本块
                for idx, (_, text, _) in enumerate(merged_results):
                    if text.strip().lower() == target_lower:
                        matched = True
                        matched_index = idx
                        break
            elif match_mode == "contains":
                # 包含匹配：找到任何一个包含目标文字的文本块
                for idx, (_, text, _) in enumerate(merged_results):
                    if target_lower in text.lower():
                        matched = True
                        matched_index = idx
                        break
            
            self.context["ocr_matched"] = matched
            self.context["ocr_matched_index"] = matched_index  # 保存匹配到的索引
            if not matched:
                # 收集所有识别到的文本用于日志
                all_texts = [text for _, text, _ in results]
                logger.info("OCR 条件不匹配 - 目标: %s, 匹配模式: %s, 识别到的文本: %s", 
                          target_text, match_mode, ", ".join(all_texts[:10]))
                self.context["skip_remaining_actions"] = True
            else:
                logger.info("OCR 条件匹配成功 - 目标: %s, 匹配到索引: %d, 文字: %s", 
                          target_text, matched_index, results[matched_index][1])

        logger.info("OCR 识别完成 - 共 %d 个文本块", len(results))

    # --------------------------------------------------------------
    # 点击
    # --------------------------------------------------------------
    def _exec_click(self, params: Dict[str, Any], step_roi: Dict[str, int]) -> None:
        target_source = params.get("target_source", "ocr_result")
        # 优先使用OCR匹配到的索引，如果没有则使用用户指定的索引
        ocr_index = self.context.get("ocr_matched_index", int(params.get("ocr_index", 0)))
        click_type = params.get("click_type", "single")
        long_press_ms = int(params.get("long_press_ms", 1000))

        # ---- 滑动操作需要区域 ----
        if click_type == "slide":
            sw = step_roi.get("width", 0) or 0
            sh = step_roi.get("height", 0) or 0
            if sw <= 0 or sh <= 0:
                raise ActionExecutorError("滑动操作需要设置区域（选取区域）")
            x0 = step_roi.get("x", 0)
            y0 = step_roi.get("y", 0)
            y_mid = y0 + sh // 2
            Automation.slide(x0 + sw, y_mid, x0, y_mid)
            return

        # ---- 普通点击：计算目标坐标 ----
        x, y = self._get_target_coordinates(target_source, ocr_index, step_roi, params)
        logger.info("点击 (%d, %d), 模式=%s", x, y, click_type)
        Automation.click(x, y, click_type, long_press_ms)

    # --------------------------------------------------------------
    # 输入文字
    # --------------------------------------------------------------
    def _exec_input(self, params: Dict[str, Any], step_roi: Dict[str, int]) -> None:
        text_source = params.get("text_source", "custom")
        custom_text = params.get("custom_text", "")
        ocr_index = int(params.get("ocr_index", 0))
        input_position = params.get("input_position", "region_center")

        # 准备要输入的文字
        if text_source == "clipboard":
            text = pyperclip.paste() or ""
        elif text_source == "ocr_result":
            last = self.context.get("last_ocr_results", [])
            if ocr_index < len(last):
                text = last[ocr_index][1]
            else:
                raise ActionExecutorError(f"OCR 结果索引 {ocr_index} 越界（共 {len(last)} 条）")
        else:  # custom
            text = custom_text or ""

        if not text:
            raise ActionExecutorError("输入文字为空，跳过输入")

        # 先点击目标位置，再输入
        x, y = self._get_target_coordinates(input_position, ocr_index, step_roi, params)

        # 支持坐标偏移
        x += int(params.get("offset_x", 0) or 0)
        y += int(params.get("offset_y", 0) or 0)

        logger.info("在 (%d, %d) 输入文字: %s", x, y, text[:30])
        Automation.click(x, y)
        Automation.write_text(text, int(params.get("input_interval_ms", 50)))

    # --------------------------------------------------------------
    # 复制 / 粘贴 / 复制 OCR 结果 / 等待
    # --------------------------------------------------------------
    def _exec_copy(self) -> None:
        Automation.hotkey(["ctrl", "c"])
        logger.info("执行复制 (Ctrl+C)")

    def _exec_paste(self) -> None:
        Automation.hotkey(["ctrl", "v"])
        logger.info("执行粘贴 (Ctrl+V)")

    def _exec_copy_ocr_result(self, params: Dict[str, Any]) -> None:
        # 优先使用OCR匹配到的索引，如果没有则使用用户指定的索引
        index = self.context.get("ocr_matched_index", int(params.get("ocr_index", 0)))
        last = self.context.get("last_ocr_results", [])
        if index >= len(last):
            raise ActionExecutorError(f"OCR 结果索引 {index} 越界（共 {len(last)} 条）")
        text = last[index][1]
        pyperclip.copy(text)
        logger.info("已复制 OCR 结果 [%d]: %s", index, text)

    def _exec_wait(self, params: Dict[str, Any]) -> None:
        ms = int(params.get("wait_ms", 1000))
        time.sleep(ms / 1000.0)
        logger.info("等待 %d ms", ms)

    # --------------------------------------------------------------
    # 辅助：计算目标坐标
    # --------------------------------------------------------------
    def _get_target_coordinates(
        self,
        target_source: str,
        ocr_index: int,
        step_roi: Dict[str, int],
        params: Dict[str, Any] = None,
    ) -> Tuple[int, int]:
        params = params or {}

        if target_source == "ocr_result":
            last = self.context.get("last_ocr_results", [])
            if not last:
                raise ActionExecutorError("没有可用的 OCR 识别结果，请先执行 OCR 识别")
            if ocr_index >= len(last):
                raise ActionExecutorError(f"OCR 结果索引 {ocr_index} 越界（共 {len(last)} 条）")
            box = last[ocr_index][0]
            x = (box[0][0] + box[2][0]) // 2
            y = (box[0][1] + box[2][1]) // 2
            return (x, y)

        if target_source == "absolute":
            # 点击操作用 click_x/click_y；输入操作用 absolute_x/absolute_y
            x = int(params.get("click_x", params.get("absolute_x", 0)) or 0)
            y = int(params.get("click_y", params.get("absolute_y", 0)) or 0)
            if x <= 0 and y <= 0:
                raise ActionExecutorError("绝对坐标未设置，请先使用点选功能选择位置")
            return (x, y)

        if target_source == "region_center":
            sw = step_roi.get("width", 0) or 0
            sh = step_roi.get("height", 0) or 0
            if sw <= 0 or sh <= 0:
                raise ActionExecutorError("区域未设置，请先点击步骤的'选取区域'按钮选择区域")
            return Automation.get_region_center(step_roi)

        # 默认回退到屏幕中央
        raise ActionExecutorError(f"未知的目标来源: {target_source}")

    def clear_context(self) -> None:
        self.context = {}

    # --------------------------------------------------------------
    # 文本块合并算法
    # --------------------------------------------------------------
    def _merge_text_blocks(self, results):
        """
        根据文本块的位置和间距合并相邻的文本块。
        
        算法逻辑：
        1. 按行分组：根据文本块的y坐标和高度，将同一行的文本块分到一组
        2. 按x坐标排序：每行内的文本块按x坐标从小到大排序
        3. 合并判断：计算相邻文本块的间距，如果小于阈值则合并
        
        Args:
            results: OCR识别结果列表，每个元素为 (box, text, confidence)
                    box格式: [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
        
        Returns:
            合并后的文本块列表
        """
        if not results:
            return results
        
        # 第一步：按行分组
        rows = []
        for box, text, confidence in results:
            # 获取文本块的边界框信息
            x1, y1 = box[0]
            x2, y2 = box[2]
            block_center_y = (y1 + y2) / 2
            block_height = y2 - y1
            
            # 查找属于同一行的组
            found_row = False
            for row in rows:
                # 计算该行已有文本块的平均中心y坐标
                row_center_y = sum((b[0][2][1] + b[0][0][1]) / 2 for b in row) / len(row)
                
                # 如果当前文本块的中心y与行中心y的距离小于阈值，则属于同一行
                if abs(block_center_y - row_center_y) < LINE_HEIGHT_THRESHOLD:
                    row.append((box, text, confidence))
                    found_row = True
                    break
            
            # 如果没有找到匹配的行，创建新行
            if not found_row:
                rows.append([(box, text, confidence)])
        
        # 第二步：合并每行内的文本块
        merged_results = []
        for row in rows:
            # 按x坐标排序
            row.sort(key=lambda item: item[0][0][0])
            
            if len(row) == 1:
                # 只有一个文本块，直接添加
                merged_results.append(row[0])
                continue
            
            # 合并相邻且距离小于阈值的文本块
            merged_block = row[0]
            for i in range(1, len(row)):
                prev_box, prev_text, prev_conf = merged_block
                curr_box, curr_text, curr_conf = row[i]
                
                # 计算两个文本块之间的水平距离
                # prev_box的右边到curr_box的左边
                prev_right = prev_box[1][0]  # 右上角x坐标
                curr_left = curr_box[0][0]   # 左上角x坐标
                distance = curr_left - prev_right
                
                if distance < MERGE_DISTANCE_THRESHOLD:
                    # 合并这两个文本块
                    merged_text = prev_text + curr_text
                    # 计算合并后的边界框
                    new_box = [
                        [min(prev_box[0][0], curr_box[0][0]), min(prev_box[0][1], curr_box[0][1])],
                        [max(prev_box[1][0], curr_box[1][0]), min(prev_box[1][1], curr_box[1][1])],
                        [max(prev_box[2][0], curr_box[2][0]), max(prev_box[2][1], curr_box[2][1])],
                        [min(prev_box[3][0], curr_box[3][0]), max(prev_box[3][1], curr_box[3][1])]
                    ]
                    merged_block = (new_box, merged_text, (prev_conf + curr_conf) / 2)
                else:
                    # 距离太大，不合并，添加当前合并块并开始新的合并
                    merged_results.append(merged_block)
                    merged_block = row[i]
            
            # 添加最后一个合并块
            merged_results.append(merged_block)
        
        return merged_results
