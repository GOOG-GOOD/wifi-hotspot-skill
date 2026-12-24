"""主窗 355x498：绿色圆标 + 名称/密码 + 三个入口 + 底部状态条。"""
from PyQt5.QtCore import Qt, pyqtSignal, QRectF, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QPainterPath
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QFrame, QSizePolicy)

from . import theme, widgets


class BigToggle(QWidget):
    """大圆标：点击开关热点。"""

    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(112, 112)
        self.setCursor(Qt.PointingHandCursor)
        self._on = False

    def set_on(self, on):
        self._on = bool(on)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(6, 6, self.width() - 12, self.height() - 12)
        if self._on:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(theme.GREEN))
        else:
            p.setPen(QPen(QColor(206, 206, 206), 1))
            p.setBrush(QBrush(QColor(244, 244, 244)))
        p.drawEllipse(rect)
        color = QColor(255, 255, 255) if self._on else QColor(150, 150, 150)
        theme.draw_wifi_glyph(p, QRectF(rect.left() + rect.width() * 0.24,
                                        rect.top() + rect.height() * 0.26,
                                        rect.width() * 0.52, rect.height() * 0.48), color, 0.07)
        if self._on:
            badge = QRectF(rect.right() - 30, rect.bottom() - 30, 22, 22)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.drawEllipse(badge)
            p.setPen(QPen(theme.GREEN))
            path = QPainterPath()
            path.moveTo(badge.left() + 4, badge.center().y())
            path.lineTo(badge.left() + 9, badge.bottom() - 5)
            path.lineTo(badge.right() - 3, badge.top() + 5)
            p.drawPath(path)
        p.end()


class InfoRow(QWidget):
    """一行：左侧灰色项目名，右侧值，最右可选链接。"""

    def __init__(self, name, value, link_text=None, link_color=theme.GREEN_LINK, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lab = QLabel(name)
        lab.setFont(theme.qfont(8.5))
        lab.setStyleSheet("color: #8C8C8C;")
        lab.setFixedWidth(38)
        lay.addWidget(lab)
        self.value = QLabel(value)
        self.value.setFont(theme.qfont(9, True))
        self.value.setStyleSheet("color: #333333;")
        lay.addWidget(self.value, 1)
        self.link = None
        if link_text:
            self.link = widgets.LinkLabel(link_text, link_color, 8)
            lay.addWidget(self.link)

    def set_value(self, text):
        self.value.setText(text)


class MainWindow(QWidget):
    requestToggle = pyqtSignal()
    openSettings = pyqtSignal()
    openQr = pyqtSignal()
    openClients = pyqtSignal()
    hiddenToTray = pyqtSignal()

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("WiFi 热点")
        self.setFixedSize(355, 498)
        self.setStyleSheet("QWidget { background: #FFFFFF; }")
        self.setWindowIcon(theme.app_icon())

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(22, 18, 22, 10)
        body_lay.setSpacing(10)

        self.big = BigToggle()
        self.big.clicked.connect(self.requestToggle)
        row_icon = QHBoxLayout()
        row_icon.addStretch(1)
        row_icon.addWidget(self.big)
        row_icon.addStretch(1)
        body_lay.addLayout(row_icon)

        self.state_label = QLabel("未开启热点")
        self.state_label.setAlignment(Qt.AlignCenter)
        self.state_label.setFont(theme.qfont(9.5, True))
        self.state_label.setStyleSheet("color: #9C9C9C;")
        body_lay.addWidget(self.state_label)

        self.hint_label = QLabel("点击上面的圆标开启热点")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setFont(theme.qfont(8))
        self.hint_label.setStyleSheet("color: #A8A8A8;")
        body_lay.addWidget(self.hint_label)
        body_lay.addSpacing(6)

        card = QFrame()
        card.setStyleSheet("QFrame { background: #FAFAFA; border-radius: 10px; }")
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(16, 12, 16, 12)
        card_lay.setSpacing(10)
        self.row_ssid = InfoRow("名称", cfg.get("ssid", ""), "复制")
        self.row_key = InfoRow("密码", cfg.get("key", ""), "复制")
        card_lay.addWidget(self.row_ssid)
        card_lay.addWidget(self.row_key)
        body_lay.addWidget(card)

        links = QHBoxLayout()
        links.setSpacing(18)
        self.lnk_settings = widgets.LinkLabel("设置", theme.GREEN_LINK, 8.5)
        self.lnk_qr = widgets.LinkLabel("二维码", theme.GREEN_LINK, 8.5)
        self.lnk_clients = widgets.LinkLabel("已连设备", theme.GREEN_LINK, 8.5)
        links.addStretch(1)
        links.addWidget(self.lnk_settings)
        links.addWidget(self.lnk_qr)
        links.addWidget(self.lnk_clients)
        links.addStretch(1)
        body_lay.addLayout(links)
        body_lay.addStretch(1)
        lay.addWidget(body, 1)

        status = QFrame()
        status.setFixedHeight(34)
        status.setStyleSheet("QFrame { background: #F7F7F7; border-top: 1px solid #EDEDED; }")
        status_lay = QHBoxLayout(status)
        status_lay.setContentsMargins(14, 0, 10, 0)
        self.status_label = QLabel("未开启")
        self.status_label.setFont(theme.qfont(8))
        self.status_label.setStyleSheet("color: #7A7A7A;")
        status_lay.addWidget(self.status_label)
        status_lay.addStretch(1)
        self.tray_link = widgets.LinkLabel("隐藏到托盘", QColor(150, 150, 150).name(), 8)
        status_lay.addWidget(self.tray_link)
        lay.addWidget(status)

        self.row_ssid.link.clicked.connect(self._copy_ssid)
        self.row_key.link.clicked.connect(self._copy_key)
        self.lnk_settings.clicked.connect(self.openSettings.emit)
        self.lnk_qr.clicked.connect(self.openQr.emit)
        self.lnk_clients.clicked.connect(self.openClients.emit)
        self.tray_link.clicked.connect(self.hide_to_tray)

    # ---------- 状态 ----------
    def set_state(self, running, clients, ap_iface=None):
        self.big.set_on(running)
        if running:
            self.state_label.setText("安全防护中")
            self.state_label.setStyleSheet("color: #%02X%02X%02X;" % (
                theme.GREEN_DARK.red(), theme.GREEN_DARK.green(), theme.GREEN_DARK.blue()))
            self.hint_label.setText("点击圆标可关闭热点")
            self.status_label.setText("已开启 · 已连接 %d 台设备" % clients)
        else:
            self.state_label.setText("热点未开启")
            self.state_label.setStyleSheet("color: #9C9C9C;")
            self.hint_label.setText("点击上面的圆标开启热点")
            self.status_label.setText("未开启")

    def update_names(self, ssid, key):
        self.row_ssid.set_value(ssid)
        self.row_key.set_value(key)

    # ---------- 剪贴板 ----------
    def _copy_ssid(self):
        from PyQt5.QtWidgets import QApplication
        QApplication.clipboard().setText(self.cfg.get("ssid", ""))

    def _copy_key(self):
        from PyQt5.QtWidgets import QApplication
        QApplication.clipboard().setText(self.cfg.get("key", ""))

    def hide_to_tray(self):
        self.hide()
        self.hiddenToTray.emit()

    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.hiddenToTray.emit()
