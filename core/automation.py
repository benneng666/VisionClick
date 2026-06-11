import time
import pyautogui
import pyperclip
from PIL import Image
from typing import Tuple, Optional, Dict
import sys
import ctypes
from ctypes import windll


class Automation:
    @staticmethod
    def _get_screen_scale() -> float:
        """获取屏幕缩放比例"""
        try:
            # 尝试获取实际的 DPI 缩放比例
            user32 = ctypes.windll.user32
            # 获取系统 DPI
            dpi = windll.shcore.GetDpiForSystem() if hasattr(windll.shcore, 'GetDpiForSystem') else 96
            return dpi / 96.0
        except:
            # 回退方案：使用 pyautogui 计算
            try:
                return pyautogui.screenshot().size[0] / pyautogui.size()[0]
            except:
                return 1.0

    # 缓存缩放比例
    _screen_scale = None

    @staticmethod
    def _get_cached_scale() -> float:
        """获取缓存的屏幕缩放比例"""
        if Automation._screen_scale is None:
            Automation._screen_scale = Automation._get_screen_scale()
        return Automation._screen_scale

    @staticmethod
    def _scale_coordinate(x: int, y: int) -> Tuple[int, int]:
        """将 Qt 坐标转换为 pyautogui 坐标（处理 DPI 缩放）"""
        scale = Automation._get_cached_scale()
        return (int(x * scale), int(y * scale))

    @staticmethod
    def click(x: int, y: int, click_type: str = "single", long_press_ms: int = 1000):
        x, y = Automation._scale_coordinate(x, y)
        if click_type == "single":
            pyautogui.click(x, y)
        elif click_type == "double":
            pyautogui.doubleClick(x, y)
        elif click_type == "long":
            pyautogui.mouseDown(x, y)
            time.sleep(long_press_ms / 1000)
            pyautogui.mouseUp(x, y)

    @staticmethod
    def slide(start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5):
        start_x, start_y = Automation._scale_coordinate(start_x, start_y)
        end_x, end_y = Automation._scale_coordinate(end_x, end_y)
        pyautogui.moveTo(start_x, start_y, duration=0.1)
        time.sleep(0.05)
        pyautogui.mouseDown(button='left', x=start_x, y=start_y)
        time.sleep(0.05)
        pyautogui.moveTo(end_x, end_y, duration=duration)
        time.sleep(0.05)
        pyautogui.mouseUp(button='left', x=end_x, y=end_y)

    @staticmethod
    def write_text(text: str, interval_ms: int = 50):
        if text:
            original_clipboard = pyperclip.paste()
            try:
                pyperclip.copy(text)
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(0.2)
            finally:
                pyperclip.copy(original_clipboard)
        time.sleep(interval_ms / 1000)

    @staticmethod
    def hotkey(keys: list):
        pyautogui.hotkey(*keys)

    @staticmethod
    def screenshot(region: Optional[Dict[str, int]] = None) -> Image.Image:
        """
        获取屏幕截图。

        Args:
            region: 可选，指定区域 {"x": int, "y": int, "width": int, "height": int}
                   如果为 None，则截取整个屏幕

        Returns:
            PIL Image 对象
        """
        # 设置 pyautogui 的 Pause 为 0，避免延迟
        pyautogui.PAUSE = 0

        if region:
            x, y, w, h = region["x"], region["y"], region["width"], region["height"]

            # 处理 DPI 缩放：确保使用物理像素而非逻辑像素
            scale = Automation._get_cached_scale()

            # 如果有缩放，需要调整区域坐标
            if scale != 1.0:
                # 使用缩放后的坐标
                x, y = int(x * scale), int(y * scale)
                w, h = int(w * scale), int(h * scale)

            # 使用 region 参数直接截取指定区域
            return pyautogui.screenshot(region=(x, y, w, h))
        else:
            # 全屏截图
            img = pyautogui.screenshot()

            # 如果有 DPI 缩放，可能需要调整图像大小
            # 确保返回的图像尺寸与预期一致
            try:
                screen_size = pyautogui.size()
                if img.size != screen_size:
                    # 图像尺寸与屏幕尺寸不一致，可能需要调整
                    # 保持原样，因为 pyautogui 已经处理了缩放
                    pass
            except:
                pass

            return img

    @staticmethod
    def get_region_center(roi: Dict[str, int]) -> Tuple[int, int]:
        """获取区域的中心坐标"""
        x = roi["x"] + roi["width"] // 2
        y = roi["y"] + roi["height"] // 2
        return (x, y)

    @staticmethod
    def move_to(x: int, y: int):
        x, y = Automation._scale_coordinate(x, y)
        pyautogui.moveTo(x, y)

    @staticmethod
    def press(key: str):
        pyautogui.press(key)

    @staticmethod
    def sleep(ms: int):
        time.sleep(ms / 1000)
