"""配置与日志文件位置（遵循 XDG 规范）。"""
import json
import os
import socket
import time

APP_DIR = os.path.expanduser("~/.config/wifi-hotspot")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
DATA_DIR = os.path.expanduser("~/.local/share/wifi-hotspot")
LOG_PATH = os.path.join(DATA_DIR, "hotspot.log")

DEFAULTS = {
    "ssid": "",
    "key": "12345678",
    "float": False,
    "taskbar": True,
    "news": True,
    "anti_leech": True,
    "dns": False,
    "fx": 300,
    "fy": 120,
}


def _default_ssid():
    host = socket.gethostname()
    tail = host.strip().upper()[-4:]
    return "WiFi-%s" % tail if tail else "WiFi-Free"


def ensure_dirs():
    for path in (APP_DIR, DATA_DIR):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass


def log(text):
    ensure_dirs()
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("%s  %s\n" % (stamp, text))
    except OSError:
        pass


def load():
    cfg = dict(DEFAULTS)
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key in DEFAULTS:
                if key in data and data[key] is not None:
                    cfg[key] = data[key]
        except (ValueError, OSError):
            pass
    if not cfg.get("ssid"):
        cfg["ssid"] = _default_ssid()
    return cfg


def save(cfg):
    ensure_dirs()
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return True
    except OSError as exc:
        log("[CONFIG] 保存失败: %s" % exc)
        return False
