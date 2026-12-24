"""自绘控件：开关、胶囊按钮、左侧导航按钮。"""
from PyQt5.QtCore import Qt, QRectF, pyqtSignal, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QPainterPath
from PyQt5.QtWidgets import QWidget, QPushButton, QSizePolicy, QLabel

from . import theme


class ToggleSwitch(QWidget):
    """44x22 的绿色开关，跟 Windows 版观感一致。"""

    toggled = pyqtSignal(bool)

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self._checked = bool(checked)
        self.setFixedSize(44, 22)
        self.setCursor(Qt.PointingHandCursor)
        self._enabled_look = True

    def isChecked(self):
        return self._checked

    def setChecked(self, value, emit=False):
        value = bool(value)
        if value == self._checked:
            return
        self._checked = value
        self.update()
        if emit:
            self.toggled.emit(value)

    def setEnabledLook(self, enabled):
        self._enabled_look = bool(enabled)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._enabled_look:
            self._checked = not self._checked
            self.update()
            self.toggled.emit(self._checked)
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        track = QRectF(0, 0, self.width(), self.height())
        radius = self.height() / 2.0
        if self._enabled_look and self._checked:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(theme.GREEN))
            p.drawRoundedRect(track, radius, radius)
            # 白色对勾
            pen = QPen(QColor(255, 255, 255))
            pen.setWidthF(1.8)
            p.setPen(pen)
            w = self.width() * 0.18
            h = self.height()
            path = QPainterPath()
            path.moveTo(QPointF(w, h * 0.52))
            path.lineTo(QPointF(w * 1.15, h * 0.72))
            path.lineTo(QPointF(w * 1.95, h * 0.30))
            p.drawPath(path)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(214, 214, 214)))
            p.drawRoundedRect(track, radius, radius)
        # 滑块
        knob = self.height() - 4
        x = self.width() - knob - 2 if self._checked else 2
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawEllipse(QRectF(x, 2, knob, knob))
        p.end()


class PillButton(QPushButton):
    """胶囊按钮：primary 绿色实心，ghost 白底灰边。"""

    def __init__(self, text, kind="primary", width=62, height=26, parent=None):
        super().__init__(text, parent)
        self.kind = kind
        self.setFixedSize(width, height)
        self.setCursor(Qt.PointingHandCursor)
        self.setFlat(True)
        self.setStyleSheet("background: transparent; border: none;")
        font = theme.qfont(9)
        self.setFont(font)
        self._hover = False

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        radius = rect.height() / 2.0
        if self.kind == "primary":
            base = theme.GREEN if not self._hover else QColor(70, 168, 70)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(base))
            p.drawRoundedRect(rect, radius, radius)
            p.setPen(QPen(QColor(255, 255, 255)))
        else:
            p.setBrush(QBrush(QColor(255, 255, 255)))
            border = theme.GREEN if self._hover else QColor(203, 203, 203)
            p.setPen(QPen(border, 1))
            p.drawRoundedRect(rect, radius, radius)
            p.setPen(QPen(QColor(90, 90, 90) if not self._hover else theme.GREEN_DARK))
        p.setFont(self.font())
        p.drawText(rect, Qt.AlignCenter, self.text())
        p.end()


class NavButton(QWidget):
    """左侧导航：图标在上、文字在下，选中时白底圆角 + 绿色。"""

    clicked = pyqtSignal()

    def __init__(self, kind, text, index, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.text = text
        self.index = index
        self._active = False
        self.setFixedHeight(62)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def setActive(self, active):
        self._active = bool(active)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if self._active:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 14, 14)
        color = theme.GREEN if self._active else QColor(150, 150, 150)
        icon_rect = QRectF((self.width() - 26) / 2.0, 6, 26, 26)
        theme.draw_icon(p, icon_rect, self.kind, color)
        p.setPen(QPen(color))
        p.setFont(theme.qfont(9, self._active))
        p.drawText(QRectF(0, 36, self.width(), 20), Qt.AlignCenter, self.text)
        p.end()


class LinkLabel(QLabel):
    """颜色可控、可点击的文字链接。"""

    clicked = pyqtSignal()

    def __init__(self, text, color=None, size=8.5, parent=None):
        super().__init__(text, parent)
        color = color or theme.GREEN_LINK
        self.setFont(theme.qfont(size))
        self.setStyleSheet("color: %s; background: transparent;" % QColor(color).name())
        self.setCursor(Qt.PointingHandCursor)
        self._enabled = True

    def setEnabledLook(self, enabled):
        self._enabled = bool(enabled)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._enabled:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


def hline():
    w = QWidget()
    w.setFixedHeight(1)
    w.setStyleSheet("background: #%02X%02X%02X;" % (theme.LINE_GRAY.red(), theme.LINE_GRAY.green(), theme.LINE_GRAY.blue()))
    return w
