"""流量悬浮胶囊：124x50 白底圆角，悬停展开显示名称和密码。"""
from PyQt5.QtCore import Qt, QRectF, QPoint, QTimer, pyqtSignal, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFontMetrics
from PyQt5.QtWidgets import QWidget, QLabel, QApplication

from . import theme, backend as backend_mod


class FloatWindow(QWidget):
    clicked = pyqtSignal()

    def __init__(self, cfg, backend, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.backend = backend
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(124, 50)
        self.setCursor(Qt.PointingHandCursor)

        self.speed_label = QLabel(self)
        self.speed_label.setFont(theme.qfont(7.5, True))
        self.speed_label.setStyleSheet("color: #%02X%02X%02X; background: transparent;" % (
            theme.ORANGE.red(), theme.ORANGE.green(), theme.ORANGE.blue()))
        self.speed_label.move(62, 7)
        self.speed_label.setFixedWidth(58)
        self.speed_label.setText("0 B/s")

        self.count_label = QLabel(self)
        self.count_label.setFont(theme.qfont(7.5))
        self.count_label.setStyleSheet("color: #8C8C8C; background: transparent;")
        self.count_label.move(57, 24)
        self.count_label.setFixedWidth(40)
        self.count_label.setText("0")

        self._expanded = False
        self._drag_from = None
        self._moved = False
        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(200)
        self._hover_timer.timeout.connect(self._check_hover)
        self._speed_timer = QTimer(self)
        self._speed_timer.setInterval(1500)
        self._speed_timer.timeout.connect(self._refresh_speed)
        self._clients = 0

        self.move(int(cfg.get("fx", 300)), int(cfg.get("fy", 120)))

    # ---------- 显示 ----------
    def show_pill(self):
        self.collapse()
        self.show()
        self.raise_()
        self._hover_timer.start()
        self._speed_timer.start()
        self._refresh_speed()

    def hide_pill(self):
        self._hover_timer.stop()
        self._speed_timer.stop()
        self.collapse()
        self.hide()

    # ---------- 展开/收起 ----------
    def expand(self):
        ssid = str(self.cfg.get("ssid", ""))
        key = str(self.cfg.get("key", ""))
        width = 42 + max(self._text_width(ssid, True), self._text_width(key, False)) + 16
        width = max(124, min(240, width))
        self._expanded = True
        self.setFixedSize(width, 50)
        self.speed_label.move(42, 7)
        self.speed_label.setFixedWidth(width - 48)
        self.speed_label.setText(ssid)
        self.speed_label.setFont(theme.qfont(8, True))
        self.speed_label.setStyleSheet("color: #333333; background: transparent;")
        self.count_label.move(42, 26)
        self.count_label.setFixedWidth(width - 48)
        self.count_label.setText(key)
        self.count_label.setFont(theme.qfont(7.5))
        self.count_label.setStyleSheet("color: #9A9A9A; background: transparent;")
        self.update()

    def collapse(self):
        if not self._expanded:
            return
        self._expanded = False
        self.setFixedSize(124, 50)
        self.speed_label.move(62, 7)
        self.speed_label.setFixedWidth(58)
        self.speed_label.setFont(theme.qfont(7.5, True))
        self.speed_label.setStyleSheet("color: #%02X%02X%02X; background: transparent;" % (
            theme.ORANGE.red(), theme.ORANGE.green(), theme.ORANGE.blue()))
        self.count_label.move(42, 26)
        self.count_label.setFixedWidth(80)
        self.count_label.setFont(theme.qfont(7.5))
        self.count_label.setStyleSheet("color: #8C8C8C; background: transparent;")
        self.update()
        self._refresh_speed()

    def _text_width(self, text, bold):
        metrics = QFontMetrics(theme.qfont(8 if bold else 7.5, bold))
        return metrics.horizontalAdvance(text)

    def _check_hover(self):
        try:
            from PyQt5.QtGui import QCursor
            local = self.mapFromGlobal(QCursor.pos())
        except Exception:
            return
        inside = self.rect().contains(local)
        if inside and not self._expanded:
            self.expand()
        elif self._expanded and not inside:
            self.collapse()

    # ---------- 数据 ----------
    def _refresh_speed(self):
        if self._expanded:
            return
        iface = self.backend.ap_device()
        rx, tx = self.backend.traffic(iface)
        self._tx_text = backend_mod.format_speed(tx)
        self.speed_label.setText(self._tx_text)
        self.count_label.setText(str(self._clients))

    def set_clients(self, count):
        self._clients = int(count)
        if not self._expanded:
            self.count_label.setText(str(self._clients))

    # ---------- 绘制 ----------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setPen(QPen(QColor(226, 226, 226), 1))
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawRoundedRect(rect, self.height() / 2.0, self.height() / 2.0)
        badge = QRectF(8, 9, 32, 32)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(theme.GREEN_PILL))
        p.drawEllipse(badge)
        theme.draw_wifi_glyph(p, QRectF(badge.left() + 7, badge.top() + 8, 18, 15),
                              QColor(255, 255, 255), 0.10)

        if not self._expanded:
            # 绿色上行箭头 / 橙色下行箭头
            p.setPen(QPen(theme.GREEN))
            p.setFont(theme.qfont(7.5, True))
            p.drawText(QRectF(42, 4, 10, 14), Qt.AlignCenter, "↑")
            p.setPen(QPen(theme.ORANGE))
            p.drawText(QRectF(52, 4, 10, 14), Qt.AlignCenter, "↓")
            # 第二行设备小图标
            p.setPen(QPen(QColor(150, 150, 150)))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(43, 28, 11, 8), 1.5, 1.5)
            p.drawRect(QRectF(46, 25, 5, 3))
        p.end()

    # ---------- 鼠标 ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_from = event.globalPos() - self.pos()
            self._moved = False

    def mouseMoveEvent(self, event):
        if self._drag_from is None:
            return
        delta = event.globalPos() - self._drag_from - self.pos()
        if abs(delta.x()) > 2 or abs(delta.y()) > 2:
            self._moved = True
        self.move(event.globalPos() - self._drag_from)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if not self._moved:
                self.clicked.emit()
            else:
                self.cfg["fx"] = self.x()
                self.cfg["fy"] = self.y()
                from . import config
                config.save(self.cfg)
        self._drag_from = None
        self._moved = False

    def enterEvent(self, event):
        super().enterEvent(event)
