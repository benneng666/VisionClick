import sys
import os

# 解决 OpenMP 冲突问题
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

# ========== 显式导入所有项目模块（PyInstaller 静态分析会扫描这些 import）==========
try:
    # UI 模块
    from PyQt5.QtWidgets import QApplication
    from ui.main_window import MainWindow
    from ui.action_edit_dialog import ActionEditDialog
    from ui.log_browser import LogBrowser
    from ui.point_picker import PointPicker
    from ui.region_selector import RegionSelector
    from ui.step_list_widget import StepListWidget

    # Core 模块
    from core.action_executor import ActionExecutor
    from core.automation import Automation
    from core.executor import ExecutorThread
    from core.hotkey_listener import HotkeyListener
    from core.ocr_engine import OCREngine
    from core.recorder import OperationRecorder
    from core.step_data import ActionType, Action, Step

    # 标记为已使用，防止 PyInstaller 优化掉
    _ = (
        QApplication, MainWindow, ActionEditDialog, LogBrowser, PointPicker,
        RegionSelector, StepListWidget,
        ActionExecutor, Automation, ExecutorThread, HotkeyListener, OCREngine,
        OperationRecorder, ActionType, Action, Step,
    )
except Exception as e:
    print(f"导入错误: {e}")
    sys.exit(1)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
