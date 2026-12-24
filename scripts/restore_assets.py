#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 base64 文本还原二进制图标。

克隆仓库后、打包 deb 前执行一次：
    python3 scripts/restore_assets.py

图标以 base64 文本入库，避免纯文本通道损坏二进制；还原后得到与原始 PNG 一致的图标文件。
"""
import base64
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "icon", "wifi-hotspot.png.b64")
DST = os.path.join(
    ROOT, "assets", "app-root", "pkg", "usr", "share", "icons",
    "hicolor", "256x256", "apps", "wifi-hotspot.png",
)


def main():
    data = base64.b64decode(open(SRC, encoding="utf-8").read().strip())
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "wb") as f:
        f.write(data)
    print("restored: %s (%d bytes)" % (DST, len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
