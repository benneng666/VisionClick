from PyQt5.QtWidgets import (
    QDialog, QFormLayout, QComboBox, QSpinBox, QLineEdit,
    QPushButton, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QApplication, QSizePolicy
)
from PyQt5.QtCore import Qt
from core.step_data import ActionType, Action


class ActionEditDialog(QDialog):
    def __init__(self, action: Action = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("编辑操作")
        self.setModal(True)

        self.action = action if action else Action(ActionType.WAIT)

        self.layout = QFormLayout(self)
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(10)

        self._init_ui()

        # 按钮框（在所有控件构建完成后加）
        button_box = QHBoxLayout()
        button_box.addStretch()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        button_box.addWidget(ok_btn)
        button_box.addWidget(cancel_btn)
        self.layout.addRow(button_box)

        # 构建完成后让对话框自动计算合适大小，不加固定尺寸限制
        self.adjustSize()

    def _init_ui(self):
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setValue(self.action.delay_after_ms)
        self.layout.addRow("操作后延迟(ms):", self.delay_spin)

        action_type = self.action.type

        if action_type == ActionType.OCR:
            self._init_ocr_ui()
        elif action_type == ActionType.CLICK:
            self._init_click_ui()
        elif action_type == ActionType.INPUT:
            self._init_input_ui()
        elif action_type == ActionType.COPY_OCR_RESULT:
            self._init_copy_ocr_ui()
        elif action_type == ActionType.WAIT:
            self._init_wait_ui()

    def _init_ocr_ui(self):
        self.scope_combo = QComboBox()
        self.scope_combo.addItems(["全屏", "区域"])
        scope_map = {"fullscreen": "全屏", "region": "区域"}
        current_scope = self.action.params.get("scope", "region")
        self.scope_combo.setCurrentText(scope_map.get(current_scope, "区域"))
        self.layout.addRow("识别范围:", self.scope_combo)

        self.target_text_edit = QLineEdit()
        self.target_text_edit.setText(self.action.params.get("target_text", ""))
        self.layout.addRow("目标文字（留空不判断）:", self.target_text_edit)

        self.match_mode_combo = QComboBox()
        self.match_mode_combo.addItems(["包含", "精确"])
        match_map = {"contains": "包含", "exact": "精确"}
        current_match = self.action.params.get("match_mode", "contains")
        self.match_mode_combo.setCurrentText(match_map.get(current_match, "包含"))
        self.layout.addRow("匹配模式:", self.match_mode_combo)

    def _init_click_ui(self):
        self.target_source_combo = QComboBox()
        self.target_source_combo.addItems(["OCR 结果", "绝对坐标", "区域中心"])
        target_map = {"ocr_result": "OCR 结果", "absolute": "绝对坐标", "region_center": "区域中心"}
        current_target = self.action.params.get("target_source", "ocr_result")
        self.target_source_combo.setCurrentText(target_map.get(current_target, "OCR 结果"))
        self.layout.addRow("点击目标:", self.target_source_combo)

        self.ocr_index_spin = QSpinBox()
        self.ocr_index_spin.setRange(0, 100)
        self.ocr_index_spin.setValue(self.action.params.get("ocr_index", 0))
        self.layout.addRow("OCR 结果索引:", self.ocr_index_spin)

        # 绝对坐标 + 点选按钮
        coord_layout = QHBoxLayout()
        coord_layout.setSpacing(6)

        self.click_x_spin = QSpinBox()
        self.click_x_spin.setRange(0, 4000)
        self.click_x_spin.setValue(self.action.params.get("click_x", 0))
        coord_layout.addWidget(self.click_x_spin)

        self.click_y_spin = QSpinBox()
        self.click_y_spin.setRange(0, 4000)
        self.click_y_spin.setValue(self.action.params.get("click_y", 0))
        coord_layout.addWidget(self.click_y_spin)

        click_pick_button = QPushButton("点选")
        click_pick_button.clicked.connect(self._on_pick_click_coordinate)
        coord_layout.addWidget(click_pick_button)

        self.click_coord_widget = QWidget()
        self.click_coord_widget.setLayout(coord_layout)
        self.layout.addRow("绝对坐标(X,Y):", self.click_coord_widget)

        self._update_click_coord_visibility()
        self.target_source_combo.currentTextChanged.connect(self._update_click_coord_visibility)

        self.click_type_combo = QComboBox()
        self.click_type_combo.addItems(["单击", "双击", "长按", "滑动"])
        click_map = {"single": "单击", "double": "双击", "long": "长按", "slide": "滑动"}
        current_click = self.action.params.get("click_type", "single")
        self.click_type_combo.setCurrentText(click_map.get(current_click, "单击"))
        self.layout.addRow("点击类型:", self.click_type_combo)

        self.long_press_spin = QSpinBox()
        self.long_press_spin.setRange(100, 10000)
        self.long_press_spin.setValue(self.action.params.get("long_press_ms", 1000))
        self.long_press_widget = QWidget()
        lp_layout = QHBoxLayout()
        lp_layout.addWidget(self.long_press_spin)
        self.long_press_widget.setLayout(lp_layout)
        self.layout.addRow("长按时长(ms):", self.long_press_widget)

        self._update_long_press_visibility()
        self.click_type_combo.currentTextChanged.connect(self._update_long_press_visibility)

    def _init_input_ui(self):
        self.text_source_combo = QComboBox()
        self.text_source_combo.addItems(["自定义", "剪贴板", "OCR结果"])
        text_map = {"custom": "自定义", "clipboard": "剪贴板", "ocr_result": "OCR结果"}
        current_text = self.action.params.get("text_source", "custom")
        self.text_source_combo.setCurrentText(text_map.get(current_text, "自定义"))
        self.layout.addRow("文字来源:", self.text_source_combo)

        self.custom_text_edit = QLineEdit()
        self.custom_text_edit.setText(self.action.params.get("custom_text", ""))
        self.layout.addRow("自定义文本:", self.custom_text_edit)

        self.ocr_index_spin = QSpinBox()
        self.ocr_index_spin.setRange(0, 100)
        self.ocr_index_spin.setValue(self.action.params.get("ocr_index", 0))
        self.layout.addRow("OCR结果索引:", self.ocr_index_spin)

        self.input_position_combo = QComboBox()
        self.input_position_combo.addItems(["OCR结果", "绝对坐标", "区域中心"])
        pos_map = {"ocr_result": "OCR结果", "absolute": "绝对坐标", "region_center": "区域中心"}
        current_pos = self.action.params.get("input_position", "region_center")
        self.input_position_combo.setCurrentText(pos_map.get(current_pos, "区域中心"))
        self.layout.addRow("输入位置:", self.input_position_combo)

        # 绝对坐标 + 点选按钮
        coord_layout = QHBoxLayout()
        coord_layout.setSpacing(6)

        self.absolute_x_spin = QSpinBox()
        self.absolute_x_spin.setRange(0, 4000)
        self.absolute_x_spin.setValue(self.action.params.get("absolute_x", 0))
        coord_layout.addWidget(self.absolute_x_spin)

        self.absolute_y_spin = QSpinBox()
        self.absolute_y_spin.setRange(0, 4000)
        self.absolute_y_spin.setValue(self.action.params.get("absolute_y", 0))
        coord_layout.addWidget(self.absolute_y_spin)

        pick_coord_button = QPushButton("点选")
        pick_coord_button.clicked.connect(self._on_pick_coordinate)
        coord_layout.addWidget(pick_coord_button)

        self.coord_widget = QWidget()
        self.coord_widget.setLayout(coord_layout)
        self.layout.addRow("绝对坐标(X,Y):", self.coord_widget)

        self._update_coord_visibility()
        self.input_position_combo.currentTextChanged.connect(self._update_coord_visibility)

        self.offset_x_spin = QSpinBox()
        self.offset_x_spin.setRange(-1000, 1000)
        self.offset_x_spin.setValue(self.action.params.get("offset_x", 0))
        self.layout.addRow("水平偏移:", self.offset_x_spin)

        self.offset_y_spin = QSpinBox()
        self.offset_y_spin.setRange(-1000, 1000)
        self.offset_y_spin.setValue(self.action.params.get("offset_y", 0))
        self.layout.addRow("垂直偏移:", self.offset_y_spin)

        self.input_interval_spin = QSpinBox()
        self.input_interval_spin.setRange(10, 500)
        self.input_interval_spin.setValue(self.action.params.get("input_interval_ms", 50))
        self.layout.addRow("输入间隔(ms):", self.input_interval_spin)

    def _update_coord_visibility(self):
        show = self.input_position_combo.currentText() == "绝对坐标"
        self.coord_widget.setVisible(show)

    def _update_click_coord_visibility(self):
        show = self.target_source_combo.currentText() == "绝对坐标"
        self.click_coord_widget.setVisible(show)

    def _update_long_press_visibility(self):
        show = self.click_type_combo.currentText() == "长按"
        self.long_press_widget.setVisible(show)

    def _on_pick_click_coordinate(self):
        from ui.point_picker import PointPicker
        picker = PointPicker()
        picker.point_selected.connect(self._on_click_point_selected)
        picker.exec_()

    def _on_click_point_selected(self, point):
        if point.x() != 0 or point.y() != 0:
            self.click_x_spin.setValue(point.x())
            self.click_y_spin.setValue(point.y())
            self.target_source_combo.setCurrentText("绝对坐标")

    def _on_pick_coordinate(self):
        from ui.point_picker import PointPicker
        picker = PointPicker()
        picker.point_selected.connect(self._on_point_selected)
        picker.exec_()

    def _on_point_selected(self, point):
        if point.x() != 0 or point.y() != 0:
            self.absolute_x_spin.setValue(point.x())
            self.absolute_y_spin.setValue(point.y())
            self.input_position_combo.setCurrentText("绝对坐标")

    def _init_copy_ocr_ui(self):
        self.ocr_index_spin = QSpinBox()
        self.ocr_index_spin.setRange(0, 100)
        self.ocr_index_spin.setValue(self.action.params.get("ocr_index", 0))
        self.layout.addRow("OCR结果索引:", self.ocr_index_spin)

    def _init_wait_ui(self):
        self.wait_ms_spin = QSpinBox()
        self.wait_ms_spin.setRange(10, 60000)
        self.wait_ms_spin.setValue(self.action.params.get("wait_ms", 1000))
        self.layout.addRow("等待时间(ms):", self.wait_ms_spin)

    def get_action(self) -> Action:
        action = Action(self.action.type, self.delay_spin.value())

        action_type = self.action.type

        if action_type == ActionType.OCR:
            scope_map = {"全屏": "fullscreen", "区域": "region"}
            action.params["scope"] = scope_map.get(self.scope_combo.currentText(), "fullscreen")
            action.params["target_text"] = self.target_text_edit.text()
            match_map = {"包含": "contains", "精确": "exact"}
            action.params["match_mode"] = match_map.get(self.match_mode_combo.currentText(), "contains")
        elif action_type == ActionType.CLICK:
            target_map = {"OCR 结果": "ocr_result", "绝对坐标": "absolute", "区域中心": "region_center"}
            action.params["target_source"] = target_map.get(self.target_source_combo.currentText(), "ocr_result")
            action.params["ocr_index"] = self.ocr_index_spin.value()
            action.params["click_x"] = self.click_x_spin.value()
            action.params["click_y"] = self.click_y_spin.value()
            click_map = {"单击": "single", "双击": "double", "长按": "long", "滑动": "slide"}
            action.params["click_type"] = click_map.get(self.click_type_combo.currentText(), "single")
            action.params["long_press_ms"] = self.long_press_spin.value()
        elif action_type == ActionType.INPUT:
            text_map = {"自定义": "custom", "剪贴板": "剪贴板", "OCR结果": "ocr_result"}
            action.params["text_source"] = text_map.get(self.text_source_combo.currentText(), "custom")
            action.params["custom_text"] = self.custom_text_edit.text()
            action.params["ocr_index"] = self.ocr_index_spin.value()
            pos_map = {"OCR结果": "ocr_result", "绝对坐标": "absolute", "区域中心": "region_center"}
            action.params["input_position"] = pos_map.get(self.input_position_combo.currentText(), "region_center")
            action.params["offset_x"] = self.offset_x_spin.value()
            action.params["offset_y"] = self.offset_y_spin.value()
            action.params["input_interval_ms"] = self.input_interval_spin.value()
            action.params["absolute_x"] = self.absolute_x_spin.value()
            action.params["absolute_y"] = self.absolute_y_spin.value()
        elif action_type == ActionType.COPY_OCR_RESULT:
            action.params["ocr_index"] = self.ocr_index_spin.value()
        elif action_type == ActionType.WAIT:
            action.params["wait_ms"] = self.wait_ms_spin.value()

        return action
