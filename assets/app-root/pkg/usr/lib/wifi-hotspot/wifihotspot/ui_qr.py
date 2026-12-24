"""扫码连接弹窗：用 python3-qrcode 生成二维码，没有该库时退回文字显示。"""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QImage, QPainter, QColor
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QHBoxLayout, QApplication

from . import theme, widgets


def wifi_payload(ssid, key):
    return "WIFI:T:WPA;S:%s;P:%s;;" % (ssid, key)


def make_qr_image(text, size=300):
    try:
        import qrcode
    except ImportError:
        return None
    img = qrcode.make(text, box_size=10, border=2)
    pil = img.get_image().convert("RGB").resize((size, size))
    data = pil.tobytes("raw", "RGB")
    qimg = QImage(data, size, size, size * 3, QImage.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


class QrDialog(QDialog):
    def __init__(self, ssid, key, parent=None):
        super().__init__(parent)
        self.ssid = ssid
        self.key = key
        self.setWindowTitle("扫码连 WiFi")
        self.setFixedSize(340, 430)
        self.setStyleSheet("QDialog { background: #FFFFFF; }")
        self.setWindowIcon(theme.app_icon())

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)

        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignCenter)
        pix = make_qr_image(wifi_payload(ssid, key), 280)
        if pix is not None:
            self.qr_label.setPixmap(pix)
        else:
            self.qr_label.setText("未安装 python3-qrcode\n可直接看下方名称密码")
            self.qr_label.setFont(theme.qfont(9))
            self.qr_label.setStyleSheet("color: #8C8C8C;")
        lay.addWidget(self.qr_label, 1)

        name = QLabel("WiFi：%s" % ssid)
        name.setAlignment(Qt.AlignCenter)
        name.setFont(theme.qfont(9, True))
        name.setStyleSheet("color: #333333;")
        lay.addWidget(name)

        pwd = QLabel("密码：%s" % key)
        pwd.setAlignment(Qt.AlignCenter)
        pwd.setFont(theme.qfont(7.5))
        pwd.setStyleSheet("color: #666666;")
        lay.addWidget(pwd)

        row = QHBoxLayout()
        row.addStretch(1)
        self.copy_btn = widgets.PillButton("复制连接信息", "primary", 118, 28)
        self.copy_btn.setFont(theme.qfont(8.5))
        self.copy_btn.clicked.connect(self._copy)
        row.addWidget(self.copy_btn)
        row.addStretch(1)
        lay.addLayout(row)

    def _copy(self):
        QApplication.clipboard().setText(wifi_payload(self.ssid, self.key))


def show_qr(parent, ssid, key):
    dlg = QrDialog(ssid, key, parent)
    dlg.exec_()
