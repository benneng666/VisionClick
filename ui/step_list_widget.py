from typing import List
from PyQt5.QtWidgets import (
    QListWidget, QListWidgetItem, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QSpinBox, QLabel, QToolButton, QScrollArea,
    QFrame, QApplication
)
from PyQt5.QtCore import Qt, QMimeData, pyqtSignal, QSize
from PyQt5.QtGui import QDrag
from core.step_data import Step, Action, ActionType
from ui.action_edit_dialog import ActionEditDialog
from ui.region_selector import RegionSelector
from utils.constants import ACTION_TYPE_DISPLAY


class StepWidget(QFrame):
    """步骤组件，支持拖拽排序"""
    
    moved_up = pyqtSignal(int)
    moved_down = pyqtSignal(int)
    deleted = pyqtSignal(int)
    
    def __init__(self, step: Step, index: int = 0, parent=None):
        super().__init__(parent)
        self.step = step
        self.index = index
        
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setLineWidth(1)
        
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(4, 4, 4, 4)
        self.layout.setSpacing(4)
        self.setLayout(self.layout)
        
        self.header_layout = QHBoxLayout()
        self.header_layout.setSpacing(8)
        
        # 拖拽手柄
        self.drag_handle = QLabel("⋮⋮")
        self.drag_handle.setStyleSheet("color: #888; font-size: 14px;")
        self.header_layout.addWidget(self.drag_handle)
        
        self.name_edit = QLineEdit(step.name)
        self.name_edit.setMinimumWidth(150)
        self.name_edit.textChanged.connect(self._on_name_changed)
        self.header_layout.addWidget(self.name_edit)
        
        self.delay_label = QLabel("延迟:")
        self.header_layout.addWidget(self.delay_label)
        
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setValue(step.delay_after_step_ms)
        self.delay_spin.setFixedWidth(100)
        self.delay_spin.valueChanged.connect(self._on_delay_changed)
        self.header_layout.addWidget(self.delay_spin)
        
        self.region_button = QPushButton("选取区域")
        self.region_button.clicked.connect(self._on_select_region)
        self.header_layout.addWidget(self.region_button)
        
        # 上下移动按钮
        self.up_button = QToolButton()
        self.up_button.setText("↑")
        self.up_button.setToolTip("上移步骤")
        self.up_button.clicked.connect(lambda: self.moved_up.emit(self.index))
        self.header_layout.addWidget(self.up_button)
        
        self.down_button = QToolButton()
        self.down_button.setText("↓")
        self.down_button.setToolTip("下移步骤")
        self.down_button.clicked.connect(lambda: self.moved_down.emit(self.index))
        self.header_layout.addWidget(self.down_button)
        
        # 删除步骤按钮
        self.delete_button = QToolButton()
        self.delete_button.setText("×")
        self.delete_button.setToolTip("删除步骤")
        self.delete_button.setStyleSheet("color: red; font-weight: bold;")
        self.delete_button.clicked.connect(lambda: self.deleted.emit(self.index))
        self.header_layout.addWidget(self.delete_button)
        
        self.layout.addLayout(self.header_layout)
        
        self.actions_layout = QVBoxLayout()
        self.actions_layout.setSpacing(2)
        self.layout.addLayout(self.actions_layout)
        
        self.add_action_button = QPushButton("添加操作")
        self.add_action_button.clicked.connect(self._on_add_action)
        self.layout.addWidget(self.add_action_button)
        
        self.drag_start_position = None
        
        self._update_actions()
    
    def set_index(self, index: int):
        """设置步骤索引"""
        self.index = index
    
    def sizeHint(self):
        return QSize(400, self.layout.sizeHint().height())

    def _on_name_changed(self, text):
        self.step.name = text

    def _on_delay_changed(self, value):
        self.step.delay_after_step_ms = value

    def _on_select_region(self):
        main_window = self.window()
        if main_window:
            main_window.hide()
        
        self.region_selector = RegionSelector()
        self.region_selector.region_selected.connect(lambda rect: self._on_region_selected(rect, main_window))
        self.region_selector.show()

    def _on_region_selected(self, rect, main_window=None):
        if rect.width() > 10 and rect.height() > 10:
            self.step.roi = {
                "x": rect.x(),
                "y": rect.y(),
                "width": rect.width(),
                "height": rect.height()
            }
        
        if main_window:
            main_window.show()
            main_window.raise_()
            main_window.activateWindow()

    def _on_add_action(self):
        action_types = [
            ("OCR识别", ActionType.OCR),
            ("点击", ActionType.CLICK),
            ("输入文字", ActionType.INPUT),
            ("复制", ActionType.COPY),
            ("粘贴", ActionType.PASTE),
            ("复制OCR结果", ActionType.COPY_OCR_RESULT),
            ("等待", ActionType.WAIT)
        ]
        
        from PyQt5.QtWidgets import QMenu
        from PyQt5.QtWidgets import QAction as QtAction
        
        menu = QMenu(self)
        for name, action_type in action_types:
            action = QtAction(name, menu)
            action.triggered.connect(lambda checked, at=action_type: self._create_action(at))
            menu.addAction(action)
        
        menu.exec_(self.add_action_button.mapToGlobal(self.add_action_button.rect().bottomLeft()))

    def _create_action(self, action_type):
        action = Action(action_type)
        dialog = ActionEditDialog(action)
        if dialog.exec_() == dialog.Accepted:
            self.step.actions.append(dialog.get_action())
            self._update_actions()
            self.updateGeometry()

    def _update_actions(self):
        while self.actions_layout.count() > 0:
            item = self.actions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        for i, action in enumerate(self.step.actions):
            action_widget = ActionWidget(action, i, len(self.step.actions))
            action_widget.removed.connect(lambda idx=i: self._handle_action_removed(idx))
            action_widget.moved_up.connect(lambda idx=i: self._move_action_up(idx))
            action_widget.moved_down.connect(lambda idx=i: self._move_action_down(idx))
            self.actions_layout.addWidget(action_widget)
        self.updateGeometry()
    
    def _handle_action_removed(self, index):
        """处理操作删除 - 从列表中移除并刷新UI"""
        if 0 <= index < len(self.step.actions):
            del self.step.actions[index]
            self._update_actions()
            self.updateGeometry()

    def _move_action_up(self, index):
        if index > 0:
            self.step.actions[index], self.step.actions[index-1] = \
                self.step.actions[index-1], self.step.actions[index]
            self._update_actions()

    def _move_action_down(self, index):
        if index < len(self.step.actions) - 1:
            self.step.actions[index], self.step.actions[index+1] = \
                self.step.actions[index+1], self.step.actions[index]
            self._update_actions()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.drag_handle.underMouse():
            self.drag_start_position = event.pos()

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.LeftButton):
            return
        if self.drag_start_position is None:
            return
        if (event.pos() - self.drag_start_position).manhattanLength() < QApplication.startDragDistance():
            return
        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setText(f"step_{self.index}")
        drag.setMimeData(mime_data)
        drag.exec_(Qt.MoveAction)


class ActionWidget(QWidget):
    removed = pyqtSignal()
    moved_up = pyqtSignal(int)
    moved_down = pyqtSignal(int)
    
    def __init__(self, action: Action, index: int, total_count: int, parent=None):
        super().__init__(parent)
        self.action = action
        self.index = index
        self.total_count = total_count
        
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(4, 2, 4, 2)
        self.layout.setSpacing(4)
        
        self.label = QLabel(ACTION_TYPE_DISPLAY.get(action.type.value, action.type.value))
        self.label.setMinimumWidth(80)
        self.layout.addWidget(self.label)
        
        self.edit_button = QToolButton()
        self.edit_button.setText("编辑")
        self.layout.addWidget(self.edit_button)
        self.edit_button.clicked.connect(self._on_edit)
        
        self.up_button = QToolButton()
        self.up_button.setText("↑")
        self.up_button.setEnabled(index > 0)
        self.up_button.clicked.connect(lambda: self.moved_up.emit(index))
        self.layout.addWidget(self.up_button)
        
        self.down_button = QToolButton()
        self.down_button.setText("↓")
        self.down_button.setEnabled(index < total_count - 1)
        self.down_button.clicked.connect(lambda: self.moved_down.emit(index))
        self.layout.addWidget(self.down_button)
        
        self.delete_button = QToolButton()
        self.delete_button.setText("删除")
        self.delete_button.clicked.connect(self._on_delete)
        self.layout.addWidget(self.delete_button)

    def _on_edit(self):
        dialog = ActionEditDialog(self.action)
        if dialog.exec_() == dialog.Accepted:
            updated_action = dialog.get_action()
            self.action.type = updated_action.type
            self.action.delay_after_ms = updated_action.delay_after_ms
            self.action.params = updated_action.params
            self.label.setText(ACTION_TYPE_DISPLAY.get(self.action.type.value, self.action.type.value))

    def _on_delete(self):
        self.removed.emit()


class StepListWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setAcceptDrops(True)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(4)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        
        self.scroll_content = QWidget()
        self.scroll_content.setAcceptDrops(True)
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(4, 4, 4, 4)
        self.scroll_layout.setSpacing(4)
        
        self.scroll_area.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll_area)
        
        self.add_step_button = QPushButton("添加步骤")
        self.add_step_button.clicked.connect(self._on_add_step)
        self.layout.addWidget(self.add_step_button)
        
        self.step_widgets = []
    
    def _on_add_step(self):
        step = Step(name=f"步骤 {len(self.step_widgets) + 1}")
        step_widget = StepWidget(step, len(self.step_widgets))
        step_widget.moved_up.connect(self._move_step_up)
        step_widget.moved_down.connect(self._move_step_down)
        step_widget.deleted.connect(self._delete_step)
        self.step_widgets.append(step_widget)
        self.scroll_layout.addWidget(step_widget)
        step_widget.setVisible(True)
    
    def _move_step_up(self, index):
        if index > 0:
            self.step_widgets[index], self.step_widgets[index-1] = \
                self.step_widgets[index-1], self.step_widgets[index]
            self._reorder_layout()
            self._update_step_indices()
    
    def _move_step_down(self, index):
        if index < len(self.step_widgets) - 1:
            self.step_widgets[index], self.step_widgets[index+1] = \
                self.step_widgets[index+1], self.step_widgets[index]
            self._reorder_layout()
            self._update_step_indices()
    
    def _delete_step(self, index):
        if 0 <= index < len(self.step_widgets):
            widget = self.step_widgets.pop(index)
            widget.deleteLater()
            self._reorder_layout()
            self._update_step_indices()
    
    def _reorder_layout(self):
        while self.scroll_layout.count() > 0:
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
        
        for widget in self.step_widgets:
            self.scroll_layout.addWidget(widget)
    
    def _update_step_indices(self):
        for i, widget in enumerate(self.step_widgets):
            widget.set_index(i)
    
    def get_steps(self):
        return [widget.step for widget in self.step_widgets]
    
    def load_steps(self, steps: List[Step]):
        """加载步骤（与 set_steps 功能相同，提供别名方便调用）"""
        self.set_steps(steps)
    
    def set_steps(self, steps: List[Step]):
        while self.scroll_layout.count() > 0:
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.step_widgets.clear()
        
        for i, step in enumerate(steps):
            step_widget = StepWidget(step, i)
            step_widget.moved_up.connect(self._move_step_up)
            step_widget.moved_down.connect(self._move_step_down)
            step_widget.deleted.connect(self._delete_step)
            self.step_widgets.append(step_widget)
            self.scroll_layout.addWidget(step_widget)
            step_widget.setVisible(True)
    
    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def dragMoveEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def dropEvent(self, event):
        action_type_str = event.mimeData().text()
        try:
            if action_type_str.startswith("step_"):
                source_index = int(action_type_str.split("_")[1])
                target_index = -1
                
                # 找到鼠标下方的步骤
                for i, widget in enumerate(self.step_widgets):
                    widget_rect = widget.rect()
                    global_pos = event.globalPos()
                    widget_global_pos = widget.mapToGlobal(widget_rect.topLeft())
                    widget_bottom = widget_global_pos.y() + widget_rect.height()
                    
                    # 检查鼠标是否在这个widget上方一半（插入到前面）或下方一半（插入到后面）
                    if widget_global_pos.y() <= global_pos.y() <= widget_bottom:
                        # 根据鼠标位置决定插入位置
                        widget_center_y = widget_global_pos.y() + widget_rect.height() / 2
                        if global_pos.y() < widget_center_y:
                            target_index = i
                        else:
                            target_index = i + 1
                        break
                
                # 如果没有找到目标，插入到末尾
                if target_index == -1:
                    target_index = len(self.step_widgets)
                
                if source_index != target_index:
                    # 处理索引变化
                    step = self.step_widgets.pop(source_index)
                    # 如果目标索引大于源索引，需要调整（因为我们已经移除了源）
                    if target_index > source_index:
                        target_index -= 1
                    self.step_widgets.insert(target_index, step)
                    self._update_step_layouts()
                    event.setDropAction(Qt.MoveAction)
                    event.accept()
                    return
            
            action_type = ActionType(action_type_str)
            
            selected_step_widget = None
            for widget in self.step_widgets:
                if widget.hasFocus() or widget.underMouse():
                    selected_step_widget = widget
                    break
            
            if selected_step_widget:
                action = Action(action_type)
                selected_step_widget.step.actions.append(action)
                selected_step_widget._update_actions()
            elif len(self.step_widgets) > 0:
                action = Action(action_type)
                self.step_widgets[-1].step.actions.append(action)
                self.step_widgets[-1]._update_actions()
            else:
                self._add_step_with_action(action_type)
            
            event.setDropAction(Qt.CopyAction)
            event.accept()
        except ValueError:
            event.ignore()
    
    def _add_step_with_action(self, action_type):
        step = Step(name=f"步骤 {len(self.step_widgets) + 1}")
        action = Action(action_type)
        step.actions.append(action)
        
        step_widget = StepWidget(step, len(self.step_widgets))
        step_widget.moved_up.connect(self._move_step_up)
        step_widget.moved_down.connect(self._move_step_down)
        step_widget.deleted.connect(self._delete_step)
        self.step_widgets.append(step_widget)
        self.scroll_layout.addWidget(step_widget)
        step_widget.setVisible(True)
    
    def _update_step_layouts(self):
        self._reorder_layout()
        self._update_step_indices()