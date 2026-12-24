"""程序入口：托盘常驻 + 主窗 + 悬浮胶囊。"""
import os
import sys
import threading

from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtWidgets import (QApplication, QSystemTrayIcon, QMenu, QAction,
                             QMessageBox, QWidget, QLabel, QVBoxLayout)

from . import config, theme, backend as backend_mod
from .ui_main import MainWindow
from .ui_settings import SettingsDialog
from .ui_float import FloatWindow
from .ui_qr import show_qr


class Poller(QThread):
    tick = pyqtSignal(bool, int)

    def __init__(self, backend, parent=None):
        super().__init__(parent)
        self.backend = backend
        self._stop = False

    def run(self):
        import time
        while not self._stop:
            try:
                running = self.backend.is_running()
                count = len(self.backend.clients()) if running else 0
                self.tick.emit(running, count)
            except Exception:
                self.tick.emit(False, 0)
            for _ in range(20):
                if self._stop:
                    return
                time.sleep(0.1)

    def stop(self):
        self._stop = True


class ToggleTask(QThread):
    done = pyqtSignal(bool, str)

    def __init__(self, backend, action, ssid, key, parent=None):
        super().__init__(parent)
        self.backend = backend
        self.action = action
        self.ssid = ssid
        self.key = key

    def run(self):
        try:
            if self.action == "start":
                self.backend.start(self.ssid, self.key)
            else:
                self.backend.stop()
            self.done.emit(True, "")
        except Exception as exc:  # noqa: BLE001
            self.done.emit(False, str(exc))


class ClientsWindow(QWidget):
    """已连设备列表（简化版：IP + MAC）。"""

    def __init__(self, backend, parent=None):
        super().__init__(parent)
        self.backend = backend
        self.setWindowTitle("已连设备")
        self.setFixedSize(300, 260)
        self.setStyleSheet("QWidget { background: #FFFFFF; }")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)
        self.list_layout = lay
        self.title = QLabel("暂无设备连接")
        self.title.setFont(theme.qfont(9, True))
        self.title.setStyleSheet("color: #333333;")
        lay.addWidget(self.title)
        lay.addStretch(1)
        self.items = []

    def refresh(self):
        for lab in self.items:
            lab.deleteLater()
        self.items = []
        clients = self.backend.clients()
        self.title.setText("已连接 %d 台设备" % len(clients) if clients else "暂无设备连接")
        for item in clients:
            lab = QLabel("%s    %s" % (item["ip"], item["mac"]))
            lab.setFont(theme.qfont(8.5))
            lab.setStyleSheet("color: #555555;")
            self.layout().insertWidget(self.layout().count() - 1, lab)
            self.items.append(lab)


class Application(object):
    def __init__(self, argv):
        config.ensure_dirs()
        self.cfg = config.load()
        self.backend = backend_mod.Backend(log_func=config.log)
        self.app = QApplication(argv)
        self.app.setApplicationName("WiFi 热点")
        self.app.setWindowIcon(theme.app_icon())
        self.app.setQuitOnLastWindowClosed(False)

        self.main = MainWindow(self.cfg)
        self.float = FloatWindow(self.cfg, self.backend)
        self.clients_win = ClientsWindow(self.backend)

        self.main.requestToggle.connect(self.toggle_hotspot)
        self.main.openSettings.connect(self.open_settings)
        self.main.openQr.connect(self.open_qr)
        self.main.openClients.connect(self.open_clients)
        self.main.hiddenToTray.connect(self.on_main_hidden)
        self.float.clicked.connect(self.show_main)

        self.tray = QSystemTrayIcon(theme.app_icon(), self.app)
        self.tray.setToolTip("WiFi 热点")
        menu = QMenu()
        act_open = QAction("打开主界面", menu)
        act_open.triggered.connect(self.show_main)
        act_quit = QAction("退出", menu)
        act_quit.triggered.connect(self.quit)
        menu.addAction(act_open)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        if self.cfg.get("taskbar", True):
            self.tray.show()

        self.poller = Poller(self.backend)
        self.poller.tick.connect(self.on_tick)
        self.poller.start()

        self._running = False
        self._busy = False
        self._last_state = None

        self.main.show()
        QTimer.singleShot(1200, self._maybe_autostart)

    # ---------- 状态 ----------
    def on_tick(self, running, count):
        if self._busy:
            return
        self._running = running
        self.main.set_state(running, count)
        self.float.set_clients(count)
        if running != self._last_state:
            self._last_state = running
            if running and self.cfg.get("float", False) and not self.main.isVisible():
                self.float.show_pill()
            elif not running:
                self.float.hide_pill()

    def _maybe_autostart(self):
        if "--autostart" in sys.argv[1:]:
            if not self.backend.is_running():
                self.toggle_hotspot()

    # ---------- 开关 ----------
    def toggle_hotspot(self):
        if self._busy:
            return
        self._busy = True
        action = "stop" if self._running else "start"
        self.main.state_label.setText("正在%s…" % ("关闭" if action == "stop" else "开启"))
        self.task = ToggleTask(self.backend, action, self.cfg.get("ssid"), self.cfg.get("key"))
        self.task.done.connect(self._toggle_done)
        self.task.start()

    def _toggle_done(self, ok, message):
        self._busy = False
        if not ok:
            self.main.set_state(self._running, 0)
            QMessageBox.warning(self.main, "开启失败", message or "未知错误")
            config.log("[ERROR] 开关热点失败: %s" % message)
            return
        running = self.backend.is_running()
        self._running = running
        self._last_state = running
        self.on_tick(running, len(self.backend.clients()) if running else 0)
        if running and self.cfg.get("float", False) and not self.main.isVisible():
            self.float.show_pill()

    # ---------- 窗口 ----------
    def show_main(self):
        self.float.hide_pill()
        self.main.update_names(self.cfg.get("ssid", ""), self.cfg.get("key", ""))
        self.main.show()
        self.main.raise_()
        self.main.activateWindow()

    def on_main_hidden(self):
        if self.cfg.get("float", False) and self._running:
            self.float.show_pill()

    def open_settings(self, page=0):
        dlg = SettingsDialog(self.cfg, self.backend, page, self.main)
        dlg.applied.connect(self._settings_applied)
        dlg.exec_()

    def _settings_applied(self):
        self.main.update_names(self.cfg.get("ssid", ""), self.cfg.get("key", ""))
        if self.cfg.get("taskbar", True):
            self.tray.show()
        else:
            self.tray.hide()
        if self.cfg.get("float", False) and self._running and not self.main.isVisible():
            self.float.show_pill()
        elif not self.cfg.get("float", False):
            self.float.hide_pill()

    def open_qr(self):
        show_qr(self.main, self.cfg.get("ssid", ""), self.cfg.get("key", ""))

    def open_clients(self):
        self.clients_win.refresh()
        self.clients_win.show()
        self.clients_win.raise_()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_main()

    def quit(self):
        self.poller.stop()
        self.float.hide_pill()
        self.tray.hide()
        self.app.quit()

    def run(self):
        return self.app.exec_()


def main():
    if os.geteuid() != 0:
        # 普通用户下由启动器 pkexec 提权，这里只提示
        pass
    app = Application(sys.argv)
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
