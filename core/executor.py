import time
from typing import List
from PyQt5.QtCore import QThread, pyqtSignal, QWaitCondition, QMutex

from core.step_data import Step, Action
from core.action_executor import ActionExecutor, OCRFailureException, TargetNotFoundException
from core.ocr_engine import OCREngine


class ExecutorThread(QThread):
    log_signal = pyqtSignal(str)
    step_started = pyqtSignal(str)
    step_finished = pyqtSignal(str)
    action_started = pyqtSignal(str)
    action_finished = pyqtSignal(str)
    ocr_failed_signal = pyqtSignal()
    execution_finished = pyqtSignal(bool)

    def __init__(self, steps: List[Step], global_delay_ms: int = 100):
        super().__init__()
        self.steps = steps
        self.global_delay_ms = global_delay_ms
        self._stop_flag = False
        self._pause_flag = False
        self._wait_for_user_flag = False
        self._user_continue = False
        
        self._mutex = QMutex()
        self._condition = QWaitCondition()
        
        self.ocr_engine = OCREngine.get_instance()
        self.action_executor = ActionExecutor(self.ocr_engine)
        self.action_executor.context = {}

    def run(self):
        self._stop_flag = False
        self._pause_flag = False
        
        # 清除上次执行留下的上下文状态
        self.action_executor.clear_context()
        
        for step_index, step in enumerate(self.steps):
            if self._stop_flag:
                break
            
            self._wait_if_paused()
            
            self.step_started.emit(f"步骤 {step_index + 1}: {step.name}")
            self.log_signal.emit(f"开始执行步骤: {step.name}")
            
            for action_index, action in enumerate(step.actions):
                if self._stop_flag or self._pause_flag:
                    break
                
                # 检查是否需要跳过后续操作（由OCR条件判断设置）
                skip_remaining = self.action_executor.context.get("skip_remaining_actions", False)
                if skip_remaining:
                    self.log_signal.emit("检测到跳过标志，跳过当前步骤的剩余操作")
                    # 清除跳过标志，以便下一个步骤正常执行
                    self.action_executor.context["skip_remaining_actions"] = False
                    break
                
                self.action_started.emit(f"操作 {action_index + 1}: {action.type.value}")
                self.log_signal.emit(f"执行操作: {action.type.value}")
                
                try:
                    self.action_executor.execute(action, step.roi, self.global_delay_ms)
                except OCRFailureException:
                    self.log_signal.emit("OCR识别失败，等待用户决策...")
                    self.ocr_failed_signal.emit()
                    
                    self._wait_for_user_decision()
                    
                    if not self._user_continue:
                        self.log_signal.emit("用户选择终止流程")
                        self._stop_flag = True
                        break
                    else:
                        self.log_signal.emit("用户选择继续，跳过当前操作")
                        continue
                except TargetNotFoundException as e:
                    self.log_signal.emit(f"目标未找到: {str(e)}")
                    self.ocr_failed_signal.emit()
                    
                    self._wait_for_user_decision()
                    
                    if not self._user_continue:
                        self.log_signal.emit("用户选择终止流程")
                        self._stop_flag = True
                        break
                    else:
                        self.log_signal.emit("用户选择继续，跳过当前操作")
                        continue
                
                action_delay = action.delay_after_ms if action.delay_after_ms else self.global_delay_ms
                self._sleep(action_delay)
                
                self.action_finished.emit(f"操作 {action_index + 1}: {action.type.value}")
            
            if not self._stop_flag:
                step_delay = step.delay_after_step_ms if step.delay_after_step_ms else self.global_delay_ms
                self._sleep(step_delay)
                
                self.step_finished.emit(f"步骤 {step_index + 1}: {step.name}")
                self.log_signal.emit(f"步骤完成: {step.name}")
        
        self.execution_finished.emit(not self._stop_flag)

    def stop(self):
        self._mutex.lock()
        self._stop_flag = True
        self._pause_flag = False
        self._user_continue = True
        self._condition.wakeAll()
        self._mutex.unlock()

    def pause(self):
        self._mutex.lock()
        self._pause_flag = True
        self._mutex.unlock()

    def resume(self):
        self._mutex.lock()
        self._pause_flag = False
        self._condition.wakeAll()
        self._mutex.unlock()

    def _wait_if_paused(self):
        self._mutex.lock()
        while self._pause_flag and not self._stop_flag:
            self._condition.wait(self._mutex)
        self._mutex.unlock()

    def _wait_for_user_decision(self):
        self._mutex.lock()
        self._wait_for_user_flag = True
        while self._wait_for_user_flag and not self._stop_flag:
            self._condition.wait(self._mutex)
        self._mutex.unlock()

    def set_user_decision(self, continue_flag: bool):
        self._mutex.lock()
        self._user_continue = continue_flag
        self._wait_for_user_flag = False
        self._condition.wakeAll()
        self._mutex.unlock()

    def _sleep(self, ms: int):
        start = time.time()
        while (time.time() - start) * 1000 < ms:
            if self._stop_flag or self._pause_flag:
                break
            time.sleep(0.01)