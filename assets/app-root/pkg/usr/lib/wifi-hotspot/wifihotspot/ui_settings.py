"""设置窗：559x361，左侧四个页签，跟 Windows 版一致的四页内容。"""
import os

from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QRadioButton, QCheckBox,
                             QMessageBox, QStackedWidget, QSizePolicy,
                             QScrollArea, QFrame)

from . import theme, widgets


def title_label(text, size=8.5):
    lab = QLabel(text)
    lab.setFont(theme.qfont(size, True))
    lab.setStyleSheet("color: %s;" % theme.GREEN_DARK.name())
    return lab


def plain_label(text, size=8, color=None, bold=False, wrap=True):
    lab = QLabel(text)
    lab.setFont(theme.qfont(size, bold))
    lab.setStyleSheet("color: %s;" % (color or theme.GRAY_TEXT).name())
    lab.setWordWrap(wrap)
    return lab


def line_edit(text="", width=190):
    edit = QLineEdit(text)
    edit.setFont(theme.qfont(9))
    edit.setFixedHeight(24)
    if width:
        edit.setFixedWidth(width)
    edit.setStyleSheet(
        "QLineEdit { border: 1px solid #D5D5D5; border-radius: 3px;"
        " padding: 1px 6px; background: #FFFFFF; color: #333333; }"
        "QLineEdit:focus { border-color: #5CB85C; }")
    return edit


class SettingRow(QWidget):
    """标题 + 灰色说明 + 右侧开关。"""

    def __init__(self, title, desc, checked=False, parent=None, enabled=True):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(10)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.title = title_label(title, 9)
        texts.addWidget(self.title)
        if desc:
            texts.addWidget(plain_label(desc, 8, theme.GRAY_SUB))
        lay.addLayout(texts, 1)
        self.switch = widgets.ToggleSwitch(checked)
        self.switch.setEnabledLook(enabled)
        lay.addWidget(self.switch, 0, Qt.AlignVCenter)


class SettingsDialog(QDialog):
    applied = pyqtSignal()

    def __init__(self, cfg, backend, page=0, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.backend = backend
        self.setWindowTitle("WiFi 热点设置")
        self.setFixedSize(559, 361)
        self.setStyleSheet("QDialog { background: #FFFFFF; }")
        self.setWindowIcon(theme.app_icon())

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 左侧导航
        side = QWidget()
        side.setFixedWidth(96)
        side.setStyleSheet("background: #%02X%02X%02X;" % (
            theme.SIDE_GRAY.red(), theme.SIDE_GRAY.green(), theme.SIDE_GRAY.blue()))
        side_lay = QVBoxLayout(side)
        side_lay.setContentsMargins(4, 14, 4, 8)
        side_lay.setSpacing(2)
        self.nav_buttons = []
        nav_items = [("wifi", "WiFi设置"), ("plane", "快传设置"),
                     ("shield", "安全防护"), ("gear", "高级设置")]
        for idx, (kind, text) in enumerate(nav_items):
            btn = widgets.NavButton(kind, text, idx)
            btn.clicked.connect(lambda i=idx: self.switch_page(i))
            self.nav_buttons.append(btn)
            side_lay.addWidget(btn)
        side_lay.addStretch(1)
        root.addWidget(side)

        # 右侧内容
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(14, 8, 14, 10)
        right_lay.setSpacing(6)

        self.stack = QStackedWidget()
        self.pages = [self._build_page1(), self._build_page2(),
                      self._build_page3(), self._build_page4()]
        for page_widget in self.pages:
            self.stack.addWidget(page_widget)
        right_lay.addWidget(self.stack, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        footer.addStretch(1)
        self.btn_ok = widgets.PillButton("确 定", "primary")
        self.btn_cancel = widgets.PillButton("取 消", "ghost")
        self.btn_ok.clicked.connect(self._apply)
        self.btn_cancel.clicked.connect(self.reject)
        footer.addWidget(self.btn_ok)
        footer.addWidget(self.btn_cancel)
        right_lay.addLayout(footer)

        root.addWidget(right, 1)
        self.switch_page(page)

    # ---------------- 页 1 ----------------
    def _build_page1(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 4, 2, 0)
        lay.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(title_label("网络名称："))
        self.ssid_edit = line_edit(self.cfg.get("ssid", ""), 190)
        row.addWidget(self.ssid_edit)
        row.addSpacing(8)
        row.addWidget(widgets.LinkLabel("找不到此WiFi?", theme.GRAY_SUB, 8))
        row.addStretch(1)
        lay.addLayout(row)

        row_more = QHBoxLayout()
        row_more.setContentsMargins(0, 0, 0, 0)
        row_more.addSpacing(64)
        self.more_link = widgets.LinkLabel("更多好玩的WiFi名称", theme.GREEN_LINK, 8.5)
        row_more.addWidget(self.more_link)
        row_more.addStretch(1)
        arrow = QLabel("▼")
        arrow.setFont(theme.qfont(7.5))
        arrow.setStyleSheet("color: #8C8C8C;")
        row_more.addWidget(arrow)
        lay.addLayout(row_more)

        lay.addWidget(widgets.hline())
        lay.addWidget(title_label("连接方式："))

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.radio_pwd = QRadioButton("密码连接")
        self.radio_pwd.setFont(theme.qfont(9))
        self.radio_pwd.setChecked(True)
        row1.addWidget(self.radio_pwd)
        self.pwd_edit = line_edit(self.cfg.get("key", ""), 176)
        row1.addWidget(self.pwd_edit)
        self.hide_link = widgets.LinkLabel("隐藏密码", theme.BLUE_LINK, 8)
        row1.addWidget(self.hide_link)
        row1.addStretch(1)
        lay.addLayout(row1)

        self.radio_confirm = QRadioButton("主人确认连接")
        self.radio_confirm.setFont(theme.qfont(9))
        lay.addWidget(self.radio_confirm)
        desc1 = plain_label("连接时在电脑上提示您，同意后才可接入", 8, theme.GRAY_SUB)
        desc1.setContentsMargins(22, 0, 0, 0)
        lay.addWidget(desc1)

        row3 = QHBoxLayout()
        row3.setSpacing(8)
        self.radio_nopwd = QRadioButton("无密码")
        self.radio_nopwd.setFont(theme.qfont(9))
        row3.addWidget(self.radio_nopwd)
        risk = plain_label("（存在安全风险，不推荐）", 8, theme.RED_RISK, wrap=False)
        row3.addWidget(risk)
        row3.addStretch(1)
        lay.addLayout(row3)
        desc2 = plain_label("没有密码，连接成功即可上网", 8, theme.GRAY_SUB)
        desc2.setContentsMargins(22, 0, 0, 0)
        lay.addWidget(desc2)
        lay.addStretch(1)

        self.radio_group = (self.radio_pwd, self.radio_confirm, self.radio_nopwd)
        for r in self.radio_group:
            r.toggled.connect(self._sync_radio)
        self.hide_link.clicked.connect(self._toggle_pwd_visible)
        self._pwd_visible = True
        return page

    # ---------------- 页 2 ----------------
    def _build_page2(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 4, 2, 0)
        lay.setSpacing(6)

        row = QHBoxLayout()
        row.addWidget(title_label("允许新增手机控制电脑"))
        hint = QLabel("（暂未开发）")
        hint.setFont(theme.qfont(7.5))
        hint.setStyleSheet("color: #A0A0A0;")
        row.addWidget(hint)
        row.addStretch(1)
        phone_switch = widgets.ToggleSwitch(False)
        phone_switch.setEnabledLook(False)
        row.addWidget(phone_switch)
        lay.addLayout(row)
        lay.addWidget(plain_label("关闭后，只有已开启 WiFi 快传功能的手机可以控制电脑", 8, theme.GRAY_SUB))
        lay.addSpacing(6)
        lay.addWidget(title_label("手机可查看的电脑位置："))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: #FFFFFF; border: none; }"
                             "QScrollArea > QWidget > QWidget { background: #FFFFFF; }")
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(0, 0, 0, 0)
        inner_lay.setSpacing(4)
        self.drive_boxes = []
        for name in self._list_disks():
            box = QCheckBox(name)
            box.setFont(theme.qfont(8.5))
            box.setChecked(True)
            self.drive_boxes.append(box)
            inner_lay.addWidget(box)
        inner_lay.addStretch(1)
        scroll.setWidget(inner)
        scroll.viewport().setStyleSheet("background: #FFFFFF;")
        inner.setStyleSheet("background: #FFFFFF;")
        lay.addWidget(scroll, 1)
        return page

    def _list_disks(self):
        names = []
        try:
            with open("/proc/mounts", "r") as f:
                for line in f:
                    dev, mount = line.split()[0], line.split()[1]
                    if not dev.startswith("/dev/"):
                        continue
                    if mount in ("/", "/boot", "/boot/efi"):
                        label = "%s (%s)" % (dev.split("/")[-1], mount)
                    elif mount.startswith(("/media", "/mnt", "/run/media")):
                        label = "%s (%s)" % (dev.split("/")[-1], mount)
                    else:
                        continue
                    if label not in names:
                        names.append(label)
        except (IOError, OSError, IndexError):
            pass
        if len(names) < 3:
            try:
                with open("/proc/partitions", "r") as f:
                    for line in f:
                        parts = line.split()
                        if len(parts) < 4:
                            continue
                        name = parts[3]
                        if not name.startswith(("sd", "nvme", "vd")):
                            continue
                        if not name[-1].isdigit():
                            continue
                        if name not in names:
                            names.append(name)
            except (IOError, OSError):
                pass
        return names[:8] or ["sda1 (/)"]

    # ---------------- 页 3 ----------------
    def _build_page3(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 2, 0)
        lay.setSpacing(10)

        self.row_dns = SettingRow("DNS防劫持",
                                  "使用安全 DNS 检测网址可靠性，杜绝钓鱼和欺诈网站",
                                  bool(self.cfg.get("dns")), enabled=True)
        self.row_leech = SettingRow("防蹭网",
                                    "有新设备上线时自动弹窗提醒，防止黑客入侵",
                                    bool(self.cfg.get("anti_leech")))
        lay.addWidget(self.row_dns)
        lay.addWidget(widgets.hline())
        lay.addWidget(self.row_leech)
        lay.addWidget(widgets.hline())
        self.row_link = SettingRow("恶意链接拦截",
                                   "手机联网时智能分析链接中恶意代码，防止隐私泄露",
                                   False, enabled=True)
        lay.addWidget(self.row_link)
        self.row_link.switch.toggled.connect(self._link_guard_hint)
        lay.addStretch(1)
        return page

    def _link_guard_hint(self, _checked):
        self.row_link.switch.setChecked(False)
        QMessageBox.information(self, "提示", "恶意链接拦截需要配套的云端过滤服务，暂未开发。")

    # ---------------- 页 4 ----------------
    def _build_page4(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 2, 0)
        lay.setSpacing(7)
        lay.addWidget(title_label("高级设置"))
        self.chk_taskbar = self._check("显示任务栏图标", self.cfg.get("taskbar", True))
        lay.addWidget(self.chk_taskbar)
        self.chk_float = self._check("显示流量悬浮窗", self.cfg.get("float", False))
        lay.addWidget(self.chk_float)
        self.chk_news = self._check("展示WiFi快报弹窗", self.cfg.get("news", True))
        lay.addWidget(self.chk_news)
        self.chk_school = self._check("开启校园网模式", False, enabled=False)
        lay.addWidget(self.chk_school)
        desc = plain_label("当受到校园网客户端限制无法使用时，请勾选开启此项", 7.5, theme.GRAY_SUB)
        desc.setContentsMargins(22, 0, 0, 0)
        lay.addWidget(desc)
        self.chk_hidden = self._check("隐藏WiFi", False, enabled=False)
        lay.addWidget(self.chk_hidden)
        desc2 = plain_label("隐藏后，未连接的手机将无法找到此网络", 7.5, theme.GRAY_SUB)
        desc2.setContentsMargins(22, 0, 0, 0)
        lay.addWidget(desc2)
        lay.addStretch(1)
        return page

    def _check(self, text, checked, enabled=True):
        box = QCheckBox(text)
        box.setFont(theme.qfont(8.5))
        box.setChecked(bool(checked))
        box.setEnabled(enabled)
        return box

    # ---------------- 交互 ----------------
    def switch_page(self, index):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setActive(i == index)

    def _sync_radio(self, checked):
        if checked:
            self.pwd_edit.setEnabled(self.radio_pwd.isChecked())

    def _toggle_pwd_visible(self):
        self._pwd_visible = not self._pwd_visible
        if self._pwd_visible:
            self.pwd_edit.setEchoMode(QLineEdit.Normal)
            self.hide_link.setText("隐藏密码")
        else:
            self.pwd_edit.setEchoMode(QLineEdit.Password)
            self.hide_link.setText("显示密码")

    def _apply(self):
        ssid = self.ssid_edit.text().strip()
        key = self.pwd_edit.text().strip()
        if not ssid:
            QMessageBox.warning(self, "提示", "网络名称不能为空")
            return
        if self.radio_nopwd.isChecked():
            QMessageBox.information(self, "提示", "当前方案暂不支持无密码模式，请使用密码连接。")
            return
        if self.radio_pwd.isChecked():
            if len(key) < 8:
                QMessageBox.warning(self, "提示", "WiFi 密码至少 8 位")
                return
        else:
            key = key or self.cfg.get("key", "")

        old_ssid = self.cfg.get("ssid")
        old_key = self.cfg.get("key")
        self.cfg["ssid"] = ssid
        self.cfg["key"] = key
        self.cfg["taskbar"] = self.chk_taskbar.isChecked()
        self.cfg["float"] = self.chk_float.isChecked()
        self.cfg["news"] = self.chk_news.isChecked()
        self.cfg["anti_leech"] = self.row_leech.switch.isChecked()
        dns_new = self.row_dns.switch.isChecked()
        if dns_new != bool(self.cfg.get("dns")):
            self.cfg["dns"] = dns_new
            try:
                self.backend.set_dns(dns_new)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "提示", "DNS 设置失败：%s" % exc)
        from . import config
        config.save(self.cfg)

        if self.backend.is_running() and (ssid != old_ssid or key != old_key):
            try:
                self.backend.restart(ssid, key)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "提示", "热点重启失败：%s" % exc)
        self.applied.emit()
        self.accept()


def open_settings(parent, cfg, backend, page=0):
    dlg = SettingsDialog(cfg, backend, page, parent)
    return dlg.exec_()
