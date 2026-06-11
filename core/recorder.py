from pynput import mouse, keyboard
from PyQt5.QtCore import QThread, pyqtSignal
from typing import List
import time
import sys


class RecordingListener(QThread):
    """录制监听器，在独立线程中监听鼠标和键盘事件"""
    
    mouse_clicked = pyqtSignal(int, int, str)  # x, y, button_name
    right_clicked = pyqtSignal()  # 右键单击信号，用于触发框选
    key_pressed = pyqtSignal(str)
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self._running = False
        self._ctrl_pressed = False
        
        # 左键状态
        self._left_pressed = False
        self._left_press_x = 0
        self._left_press_y = 0
        
        # 右键状态
        self._right_pressed = False
        self._right_press_x = 0
        self._right_press_y = 0
        
        # 是否正在框选（框选期间暂停监听）
        self._selecting_region = False
        
        # 监听器引用
        self._mouse_listener = None
        self._keyboard_listener = None
        
    def pause_for_region_selection(self):
        """暂停监听以便进行区域选择"""
        self._selecting_region = True
        
    def resume_after_region_selection(self):
        """区域选择完成后恢复监听"""
        self._selecting_region = False
        
    def _create_mouse_listener(self):
        """创建鼠标监听器"""
        def on_click(x, y, button, pressed):
            if not self._running:
                return
            
            # 框选期间不处理鼠标事件
            if self._selecting_region:
                return
            
            button_name = str(button).split('.')[-1]
            
            if button_name == 'left':
                # 左键点击不再记录坐标（点击操作依据框选区域进行）
                # 只跟踪左键状态用于区分拖拽和单击
                if pressed:
                    self._left_pressed = True
                    self._left_press_x = x
                    self._left_press_y = y
                else:
                    self._left_pressed = False
                    
            elif button_name == 'right':
                if pressed:
                    # 右键按下
                    self._right_pressed = True
                    self._right_press_x = x
                    self._right_press_y = y
                else:
                    # 右键释放
                    if self._right_pressed:
                        # 计算移动距离
                        distance = ((x - self._right_press_x) ** 2 + 
                                    (y - self._right_press_y) ** 2) ** 0.5
                        if distance < 10:
                            # 右键单击，触发框选模式
                            self.right_clicked.emit()
                    self._right_pressed = False
        
        return mouse.Listener(on_click=on_click)
    
    def _create_keyboard_listener(self):
        """创建键盘监听器"""
        def on_press(key):
            if not self._running:
                return
            
            # 框选期间不处理键盘事件
            if self._selecting_region:
                return
            
            key_name = None
            key_char = None
            
            try:
                key_char = key.char
            except AttributeError:
                key_name = str(key).replace('Key.', '')
            
            # ESC 键 - 最高优先级，直接停止录制
            if key_name == 'esc' or str(key) == 'Key.esc':
                self.stop()
                return
            
            # Ctrl 组合键
            if self._ctrl_pressed and key_char:
                if key_char == 'c':
                    self.key_pressed.emit('[CTRL+C]')
                    return
                elif key_char == 'v':
                    self.key_pressed.emit('[CTRL+V]')
                    return
                elif key_char == 'a':
                    self.key_pressed.emit('[CTRL+A]')
                    return
                elif key_char == 'x':
                    self.key_pressed.emit('[CTRL+X]')
                    return
            
            # 检查是否是特殊键
            if key_name:
                # Ctrl 键状态
                if key_name == 'ctrl_l' or key_name == 'ctrl_r':
                    self._ctrl_pressed = True
                    return
                
                # Ctrl+空格 - 区域OCR识别
                if key_name == 'space' and self._ctrl_pressed:
                    self.key_pressed.emit('[CTRL+SPACE]')
                    return
                
                # 空格键 - 全局OCR识别
                if key_name == 'space':
                    self.key_pressed.emit('[SPACE]')
                    return
                
                # 其他特殊键（忽略）
                return
            
            # 普通字符输入
            if key_char:
                self.key_pressed.emit(key_char)
        
        def on_release(key):
            if not self._running:
                return
            
            try:
                key_name = str(key).replace('Key.', '')
                if key_name == 'ctrl_l' or key_name == 'ctrl_r':
                    self._ctrl_pressed = False
            except AttributeError:
                pass
        
        return keyboard.Listener(on_press=on_press, on_release=on_release)
    
    def run(self):
        """在线程中运行监听器"""
        try:
            mouse_listener = self._create_mouse_listener()
            keyboard_listener = self._create_keyboard_listener()
            
            # 保存引用以便于停止
            self._mouse_listener = mouse_listener
            self._keyboard_listener = keyboard_listener
            
            mouse_listener.start()
            keyboard_listener.start()
            
            # 等待两个监听器结束
            while self._running:
                mouse_listener.join(timeout=0.1)
                keyboard_listener.join(timeout=0.1)
            
            # 录制停止时，强制停止监听器
            try:
                mouse_listener.stop()
                keyboard_listener.stop()
            except:
                pass
            
        except Exception as e:
            print(f"Recording error: {e}", file=sys.stderr)
    
    def start_recording(self):
        """开始录制"""
        self._running = True
        self._ctrl_pressed = False
        self._left_pressed = False
        self._right_pressed = False
        self.recording_started.emit()
        
        if not self.isRunning():
            self.start()
    
    def stop(self):
        """停止录制"""
        self._running = False
        self.recording_stopped.emit()


class OperationRecorder:
    """操作录制器，管理录制的操作"""
    
    def __init__(self):
        self.actions: List[dict] = []
        self._start_time = 0
        self._listener = None
        self._pending_keys = ""
        self._region_select_count = 0
        self._last_region = None
        
    def set_listener(self, listener: RecordingListener):
        """设置监听器"""
        self._listener = listener
        # 移除鼠标点击事件的连接（点击操作依据框选区域进行）
        self._listener.key_pressed.connect(self._on_key_pressed)
    
    def add_region_select(self, x: int, y: int, width: int, height: int):
        """添加框选区域（由主窗口调用）"""
        self._region_select_count += 1
        
        action = {
            'type': 'region_select',
            'count': self._region_select_count,
            'start_x': x,
            'start_y': y,
            'end_x': x + width,
            'end_y': y + height,
            'width': width,
            'height': height,
            'timestamp': time.time() - self._start_time
        }
        self.actions.append(action)
        
        # 更新最后一个框选区域
        self._last_region = action
        self._pending_keys = ""
    
    def _on_key_pressed(self, key: str):
        """处理键盘按键"""
        if key == '[SPACE]':
            # 空格 = 全局OCR识别
            self._flush_pending_keys()
            action = {
                'type': 'ocr',
                'scope': 'fullscreen',
                'timestamp': time.time() - self._start_time
            }
            self.actions.append(action)
            
        elif key == '[CTRL+SPACE]':
            # Ctrl+空格 = 区域OCR识别（使用最后框选的区域）
            self._flush_pending_keys()
            action = {
                'type': 'ocr',
                'scope': 'region',
                'timestamp': time.time() - self._start_time
            }
            # 如果有最后框选的区域，添加区域信息
            if self._last_region:
                action['roi_x'] = self._last_region['start_x']
                action['roi_y'] = self._last_region['start_y']
                action['roi_width'] = self._last_region['width']
                action['roi_height'] = self._last_region['height']
            self.actions.append(action)
            
        elif key == '[CTRL+C]':
            # Ctrl+C = 复制OCR结果
            self._flush_pending_keys()
            action = {
                'type': 'copy_ocr',
                'timestamp': time.time() - self._start_time
            }
            self.actions.append(action)
            
        elif key == '[CTRL+V]':
            # Ctrl+V = 粘贴
            self._flush_pending_keys()
            action = {
                'type': 'paste',
                'timestamp': time.time() - self._start_time
            }
            self.actions.append(action)
            
        elif key == '[CTRL+A]':
            # Ctrl+A = 全选（不添加操作，但清空输入）
            self._flush_pending_keys()
            
        elif key == '[CTRL+X]':
            # Ctrl+X = 剪切（不添加操作，但清空输入）
            self._flush_pending_keys()
            
        else:
            # 普通字符输入
            self._pending_keys += key
    
    def _flush_pending_keys(self):
        """刷新累积的键盘输入"""
        if self._pending_keys:
            action = {
                'type': 'input',
                'text': self._pending_keys,
                'timestamp': time.time() - self._start_time
            }
            self.actions.append(action)
            self._pending_keys = ""
    
    def start(self):
        """开始录制"""
        self.actions.clear()
        self._start_time = time.time()
        self._pending_keys = ""
        self._region_select_count = 0
        self._last_region = None
        
        if self._listener:
            self._listener.start_recording()
    
    def stop(self):
        """停止录制"""
        self._flush_pending_keys()
        
        if self._listener:
            self._listener.stop()
    
    def get_actions(self) -> List[dict]:
        """获取录制的操作"""
        return self.actions.copy()
    
    def get_last_region(self):
        """获取最后一个框选区域"""
        return self._last_region
