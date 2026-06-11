import os
from PyQt5.QtWidgets import (
    QMainWindow, QSplitter, QListWidget, QListWidgetItem,
    QToolBar, QAction, QStatusBar, QMessageBox, QApplication,
    QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PyQt5.QtGui import QDrag
from PyQt5.QtCore import Qt, QMimeData, pyqtSlot
from core.step_data import Action, ActionType, Step
from core.executor import ExecutorThread
from core.hotkey_listener import HotkeyListener
from ui.step_list_widget import StepListWidget
from ui.log_browser import LogBrowser
from utils.file_io import save_steps, load_steps, load_config


class ActionLibraryWidget(QListWidget):
    """操作库控件，支持拖拽操作类型到步骤列表"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
    
    def startDrag(self, supportedActions):
        item = self.currentItem()
        if item:
            action_type = item.data(Qt.UserRole)
            if action_type:
                mimeData = QMimeData()
                mimeData.setText(action_type.value)
                drag = QDrag(self)
                drag.setMimeData(mimeData)
                drag.exec_(supportedActions)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VisionClick 桌面自动化编排工具")
        self.setGeometry(100, 100, 1000, 700)
        
        self.script_loaded = False
        self.executor = None
        
        self.config = load_config()
        self.global_delay_ms = self.config.get("global_delay_ms", 100)
        
        # 快速区域选择器
        self._quick_region_selector = None
        
        self._init_ui()
        
        self.hotkey_listener = HotkeyListener()
        self.hotkey_listener.set_on_f1(self._on_f1_pressed)
        self.hotkey_listener.set_on_f2(self._on_f2_pressed)
        self.hotkey_listener.start()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        self.toolbar = QToolBar()
        self.addToolBar(Qt.TopToolBarArea, self.toolbar)
        
        self.new_action = QAction("新建", self)
        self.new_action.triggered.connect(self._on_new)
        self.toolbar.addAction(self.new_action)
        
        self.open_action = QAction("打开", self)
        self.open_action.triggered.connect(self._on_open)
        self.toolbar.addAction(self.open_action)
        
        self.save_action = QAction("保存", self)
        self.save_action.triggered.connect(self._on_save)
        self.toolbar.addAction(self.save_action)
        
        self.toolbar.addSeparator()
        
        self.add_step_action = QAction("添加步骤", self)
        self.add_step_action.triggered.connect(self._on_add_step)
        self.toolbar.addAction(self.add_step_action)
        
        self.toolbar.addSeparator()
        
        self.start_action = QAction("开始执行", self)
        self.start_action.triggered.connect(self._on_start)
        self.toolbar.addAction(self.start_action)
        
        self.pause_action = QAction("暂停", self)
        self.pause_action.triggered.connect(self._on_pause)
        self.pause_action.setEnabled(False)
        self.toolbar.addAction(self.pause_action)
        
        self.stop_action = QAction("停止", self)
        self.stop_action.triggered.connect(self._on_stop)
        self.stop_action.setEnabled(False)
        self.toolbar.addAction(self.stop_action)
        
        self.splitter = QSplitter(Qt.Horizontal)
        
        self.action_library = ActionLibraryWidget()
        self.action_library.setFixedWidth(150)
        
        action_items = [
            (ActionType.OCR, "OCR识别"),
            (ActionType.CLICK, "点击"),
            (ActionType.INPUT, "输入文字"),
            (ActionType.COPY, "复制"),
            (ActionType.PASTE, "粘贴"),
            (ActionType.COPY_OCR_RESULT, "复制OCR结果"),
            (ActionType.WAIT, "等待")
        ]
        
        for action_type, name in action_items:
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, action_type)
            self.action_library.addItem(item)
        
        self.splitter.addWidget(self.action_library)
        
        self.step_list = StepListWidget()
        self.splitter.addWidget(self.step_list)
        
        self.log_browser = LogBrowser()
        self.log_browser.setFixedHeight(150)
        
        main_layout.addWidget(self.splitter)
        main_layout.addWidget(self.log_browser)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        
        self.action_library.setDragEnabled(True)
        
    def _on_new(self):
        self.step_list.clear()
        self.log_browser.clear()
        self.script_loaded = False
        self.status_bar.showMessage("新建脚本")

    def _on_add_step(self):
        self.step_list._on_add_step()

    def _on_open(self):
        from PyQt5.QtWidgets import QFileDialog
        try:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "打开脚本", "", "JSON文件 (*.json)",
                options=QFileDialog.DontUseNativeDialog
            )
            if filepath:
                steps = load_steps(filepath)
                self.step_list.load_steps(steps)
                self.script_loaded = True
                self.status_bar.showMessage("已加载: {}".format(os.path.basename(filepath)))
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "错误", "打开时发生错误:\n{}".format(str(e)))

    def _on_save(self):
        from PyQt5.QtWidgets import QFileDialog
        try:
            filepath, _ = QFileDialog.getSaveFileName(
                self, "保存脚本", "", "JSON文件 (*.json)",
                options=QFileDialog.DontUseNativeDialog  # 使用 Qt 自带对话框，避免系统对话框在 EXE 环境下崩溃
            )
            if filepath:
                if not filepath.endswith(".json"):
                    filepath += ".json"
                steps = self.step_list.get_steps()
                if save_steps(steps, filepath):
                    self.script_loaded = True
                    self.status_bar.showMessage("已保存: {}".format(os.path.basename(filepath)))
                else:
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.warning(self, "保存失败", "无法写入文件，请检查路径权限。")
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "错误", "保存时发生错误:\n{}".format(str(e)))

    def _on_start(self):
        steps = self.step_list.get_steps()
        if not steps:
            QMessageBox.warning(self, "警告", "请先添加步骤")
            return
        
        self.executor = ExecutorThread(steps, self.global_delay_ms)
        
        self.executor.log_signal.connect(self.log_browser.append_log)
        self.executor.step_started.connect(self._on_step_started)
        self.executor.step_finished.connect(self._on_step_finished)
        self.executor.action_started.connect(self._on_action_started)
        self.executor.action_finished.connect(self._on_action_finished)
        self.executor.ocr_failed_signal.connect(self._on_ocr_failed)
        self.executor.execution_finished.connect(self._on_execution_finished)
        
        self.executor.start()
        
        self.start_action.setEnabled(False)
        self.pause_action.setEnabled(True)
        self.stop_action.setEnabled(True)
        self.status_bar.showMessage("执行中...")

    def _on_pause(self):
        if self.executor:
            self.executor.pause()
            self.pause_action.setText("继续")
            self.pause_action.triggered.disconnect()
            self.pause_action.triggered.connect(self._on_resume)
            self.status_bar.showMessage("已暂停")

    def _on_resume(self):
        if self.executor:
            self.executor.resume()
            self.pause_action.setText("暂停")
            self.pause_action.triggered.disconnect()
            self.pause_action.triggered.connect(self._on_pause)
            self.status_bar.showMessage("执行中...")

    def _on_stop(self):
        if self.executor:
            self.executor.stop()
            self.executor.wait()
        
        self._reset_ui()
        self.status_bar.showMessage("已停止")

    def _on_f1_pressed(self):
        if not self.script_loaded:
            return
        
        if self.executor and self.executor.isRunning():
            if self.pause_action.text() == "暂停":
                self._on_pause()
            else:
                self._on_resume()

    def _on_f2_pressed(self):
        if not self.script_loaded:
            return
        
        if self.executor and self.executor.isRunning():
            self._on_stop()

    def keyPressEvent(self, event):
        """处理键盘事件"""
        from PyQt5.QtCore import Qt
        
        # 空格键 - 快速框选区域并绑定到最新步骤
        if event.key() == Qt.Key_Space:
            # 检查是否有步骤
            if self.step_list.step_widgets:
                # 获取最新的步骤（最后一个步骤）
                latest_step_widget = self.step_list.step_widgets[-1]
                
                # 隐藏主窗口
                self.hide()
                
                # 创建区域选择器
                from ui.region_selector import RegionSelector
                self._quick_region_selector = RegionSelector()
                self._quick_region_selector.region_selected.connect(
                    lambda rect: self._on_quick_region_selected(rect, latest_step_widget)
                )
                self._quick_region_selector.show()
            else:
                self.status_bar.showMessage("请先添加步骤")
        
        super().keyPressEvent(event)

    def _on_quick_region_selected(self, rect, step_widget):
        """快速区域选择完成"""
        # 恢复主窗口
        self.show()
        self.raise_()
        self.activateWindow()
        
        if rect.width() > 10 and rect.height() > 10:
            # 设置区域到指定步骤
            step_widget.step.roi = {
                "x": rect.x(),
                "y": rect.y(),
                "width": rect.width(),
                "height": rect.height()
            }
            self.log_browser.append_log(f"[快速框选] 已为步骤 '{step_widget.step.name}' 设置区域: ({rect.x()}, {rect.y()}) - {rect.width()}x{rect.height()}")
            self.status_bar.showMessage(f"已为步骤 '{step_widget.step.name}' 设置区域")
        
        self._quick_region_selector = None

    @pyqtSlot(str)
    def _on_step_started(self, step_name):
        self.log_browser.append_log(f"[步骤开始] {step_name}")

    @pyqtSlot(str)
    def _on_step_finished(self, step_name):
        self.log_browser.append_log(f"[步骤完成] {step_name}")

    @pyqtSlot(str)
    def _on_action_started(self, action_name):
        self.log_browser.append_log(f"  [操作开始] {action_name}")

    @pyqtSlot(str)
    def _on_action_finished(self, action_name):
        self.log_browser.append_log(f"  [操作完成] {action_name}")

    @pyqtSlot()
    def _on_ocr_failed(self):
        result = QMessageBox.question(
            self,
            "OCR识别失败",
            "未能识别到任何文字。\n\n选择\"继续\"将跳过当前操作，选择\"终止\"将停止整个流程。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if result == QMessageBox.Yes:
            self.executor.set_user_decision(True)
        else:
            self.executor.set_user_decision(False)

    @pyqtSlot(bool)
    def _on_execution_finished(self, success):
        if success:
            self.log_browser.append_log("[执行完成] 流程执行成功")
            self.status_bar.showMessage("执行完成")
        else:
            self.log_browser.append_log("[执行终止] 流程被终止")
            self.status_bar.showMessage("执行终止")
        
        self._reset_ui()

    def _reset_ui(self):
        self.start_action.setEnabled(True)
        self.pause_action.setEnabled(False)
        self.pause_action.setText("暂停")
        self.pause_action.triggered.disconnect()
        self.pause_action.triggered.connect(self._on_pause)
        self.stop_action.setEnabled(False)

    def closeEvent(self, event):
        if self.executor and self.executor.isRunning():
            self.executor.stop()
            self.executor.wait()
        
        self.hotkey_listener.stop()
        event.accept()