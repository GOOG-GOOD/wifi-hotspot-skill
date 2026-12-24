#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从分段存储的 gzip+base64 文本还原二进制图标。

克隆仓库后、打包 deb 前执行一次：
    python3 scripts/restore_assets.py

图标先 gzip 压缩再做 base64，切分为 assets/icon/parts/part_00.txt … 等分段，
避免纯文本通道损坏二进制，也消除长随机串在中转时被去重的风险；
还原后得到与原始 PNG 一致的图标文件。
"""
import base64
import gzip
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS_DIR = os.path.join(ROOT, "assets", "icon", "parts")
DST = os.path.join(
    ROOT, "assets", "app-root", "pkg", "usr", "share", "icons",
    "hicolor", "256x256", "apps", "wifi-hotspot.png",
)


def main():
    files = sorted(glob.glob(os.path.join(PARTS_DIR, "part_*.txt")))
    if not files:
        raise SystemExit("未找到图标分段：%s" % PARTS_DIR)

    b64_parts = []
    for f in files:
        text = open(f, encoding="utf-8").read()
        b64_parts.append(re.sub(r"\s+", "", text))
    payload = base64.b64decode("".join(b64_parts))
    data = gzip.decompress(payload)

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "wb") as out:
        out.write(data)
    print("restored: %s (%d bytes)" % (DST, len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
