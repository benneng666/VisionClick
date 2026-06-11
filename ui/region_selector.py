from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5.QtGui import QPainter, QColor, QPen
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal


class RegionSelector(QWidget):
    """屏幕区域选择器，用于通过鼠标拖拽选取屏幕区域"""
    
    region_selected = pyqtSignal(QRect)

    def __init__(self):
        super().__init__()
        
        # 获取屏幕尺寸
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.geometry()
        else:
            geometry = QApplication.desktop().screenGeometry()
        
        # 设置窗口为全屏无边框，保持在最上层
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        
        # 设置窗口为透明背景
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 设置窗口位置和大小
        self.setGeometry(geometry)
        
        # 初始化状态
        self.start = QPoint()
        self.end = QPoint()
        self.selecting = False
        
        # 设置光标
        self.setCursor(Qt.CrossCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 绘制1%透明度的黑色背景，确保窗口能接收鼠标事件
        painter.fillRect(self.rect(), QColor(0, 0, 0, 1))
        
        if self.selecting:
            rect = self.getSelectionRect()
            
            # 绘制高亮边框 - 青色
            pen = QPen(QColor(0, 255, 255), 2)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
            
            # 绘制四个角标记
            corner_size = 15
            pen = QPen(QColor(255, 255, 0), 2)
            painter.setPen(pen)
            
            # 左上角
            painter.drawLine(rect.left(), rect.top(), rect.left() + corner_size, rect.top())
            painter.drawLine(rect.left(), rect.top(), rect.left(), rect.top() + corner_size)
            # 右上角
            painter.drawLine(rect.right(), rect.top(), rect.right() - corner_size, rect.top())
            painter.drawLine(rect.right(), rect.top(), rect.right(), rect.top() + corner_size)
            # 左下角
            painter.drawLine(rect.left(), rect.bottom(), rect.left() + corner_size, rect.bottom())
            painter.drawLine(rect.left(), rect.bottom(), rect.left(), rect.bottom() - corner_size)
            # 右下角
            painter.drawLine(rect.right(), rect.bottom(), rect.right() - corner_size, rect.bottom())
            painter.drawLine(rect.right(), rect.bottom(), rect.right(), rect.bottom() - corner_size)
            
            # 显示坐标和尺寸信息
            info_text = f"{rect.width()} x {rect.height()}"
            text_rect = QRect(rect.left() + 5, rect.top() - 25, 120, 20)
            painter.fillRect(text_rect, QColor(0, 0, 0, 180))
            painter.setPen(QPen(QColor(255, 255, 255), 1))
            painter.drawText(text_rect, Qt.AlignCenter, info_text)
        else:
            # 未选择时，显示提示文字
            painter.setPen(QPen(QColor(255, 255, 0), 2))
            font = painter.font()
            font.setPointSize(18)
            font.setBold(True)
            painter.setFont(font)
            text = "按住鼠标左键拖拽选择区域，按Esc取消"
            painter.drawText(self.rect(), Qt.AlignCenter, text)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start = event.globalPos()
            self.end = self.start
            self.selecting = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.selecting:
            self.end = event.globalPos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.selecting:
            self.selecting = False
            rect = self.getSelectionRect()
            
            if rect.width() > 10 and rect.height() > 10:
                self.region_selected.emit(rect)
            
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.region_selected.emit(QRect(0, 0, 0, 0))
            self.close()
        elif event.key() == Qt.Key_Space:
            # 空格键快速确认当前选择
            if self.selecting:
                rect = self.getSelectionRect()
                if rect.width() > 10 and rect.height() > 10:
                    self.region_selected.emit(rect)
                    self.close()
            else:
                # 如果没有选择区域，则选择全屏
                self.region_selected.emit(self.rect())
                self.close()

    def closeEvent(self, event):
        self.region_selected.emit(QRect(0, 0, 0, 0))
        event.accept()

    def getSelectionRect(self):
        x1 = min(self.start.x(), self.end.x())
        y1 = min(self.start.y(), self.end.y())
        x2 = max(self.start.x(), self.end.x())
        y2 = max(self.start.y(), self.end.y())
        return QRect(x1, y1, x2 - x1, y2 - y1)