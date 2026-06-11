from PyQt5.QtWidgets import QApplication, QDialog
from PyQt5.QtGui import QPainter, QColor, QPen, QCursor, QFont
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal


class PointPicker(QDialog):
    """屏幕点选器，用于通过鼠标点击选取屏幕上的一个点"""
    
    point_selected = pyqtSignal(QPoint)

    def __init__(self):
        super().__init__()
        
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
        
        # 设置窗口为完全透明背景（关键：去掉任何背景填充）
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        
        # 设置窗口位置和大小
        self.setGeometry(geometry)
        
        # 设置光标为十字光标
        self.setCursor(Qt.CrossCursor)
        
        # 初始化结果
        self.result = QPoint(0, 0)
        
        # 开启鼠标追踪
        self.setMouseTracking(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 完全不绘制背景，保持完全透明
        
        # 获取鼠标当前位置（全局坐标）
        global_pos = QCursor.pos()
        pos = self.mapFromGlobal(global_pos)
        
        # 绘制十字准星线 - 青色虚线
        pen = QPen(QColor(0, 255, 255), 1, Qt.DashLine)
        painter.setPen(pen)
        
        # 水平十字线
        painter.drawLine(0, pos.y(), self.width(), pos.y())
        # 垂直十字线
        painter.drawLine(pos.x(), 0, pos.x(), self.height())
        
        # 绘制中心点标记 - 红色圆点
        pen = QPen(QColor(255, 0, 0), 2)
        painter.setPen(pen)
        painter.drawEllipse(pos.x() - 5, pos.y() - 5, 10, 10)
        
        # 显示坐标信息
        info_text = f"X: {global_pos.x()}  Y: {global_pos.y()}"
        text_rect = QRect(pos.x() + 15, pos.y() + 15, 150, 25)
        painter.fillRect(text_rect, QColor(0, 0, 0, 180))
        painter.setPen(QPen(QColor(255, 255, 255), 1))
        painter.drawText(text_rect, Qt.AlignCenter, info_text)
        
        # 显示提示文字
        painter.setPen(QPen(QColor(255, 255, 0), 2))
        font = QFont()
        font.setPointSize(18)
        font.setBold(True)
        painter.setFont(font)
        text = "点击左键选择坐标，按Esc取消"
        painter.drawText(self.rect(), Qt.AlignBottom | Qt.AlignCenter, text)

    def mouseMoveEvent(self, event):
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.result = event.globalPos()
            self.point_selected.emit(self.result)
            self.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.result = QPoint(0, 0)
            self.point_selected.emit(self.result)
            self.reject()

    def get_result(self):
        return self.result
