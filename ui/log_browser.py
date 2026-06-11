from PyQt5.QtWidgets import QTextEdit, QScrollBar
from PyQt5.QtCore import Qt, pyqtSlot


class LogBrowser(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setLineWrapMode(QTextEdit.NoWrap)
        
    @pyqtSlot(str)
    def append_log(self, text: str):
        self.append(text)
        scroll_bar = self.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.maximum())