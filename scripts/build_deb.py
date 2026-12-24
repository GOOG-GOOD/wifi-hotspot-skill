#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""不依赖 dpkg-deb 的 deb 打包脚本：Windows 或任意装有 Python3 的机器都能跑。

用法：
    python3 scripts/build_deb.py            # 同时打 amd64 和 arm64
    python3 scripts/build_deb.py amd64      # 只打一个架构

产物：dist/wifi-hotspot_1.0.0_<arch>.deb
"""
import io
import os
import sys
import tarfile

VERSION = "1.0.0"
PACKAGE = "wifi-hotspot"

# 脚本位于 <skill>/scripts/，应用根位于 <skill>/assets/app-root/
SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ROOT = os.path.join(SKILL_ROOT, "assets", "app-root")
PKG_DIR = os.path.join(APP_ROOT, "pkg")
META_DIR = os.path.join(APP_ROOT, "deb", "DEBIAN")
DIST_DIR = os.path.join(SKILL_ROOT, "dist")


def rel_files(root):
    entries = []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        files = sorted(f for f in files if not f.endswith((".pyc", ".pyo")))
        rel_base = os.path.relpath(base, root).replace(os.sep, "/")
        if rel_base != ".":
            entries.append(rel_base)
        for name in files:
            entries.append(name if rel_base == "." else rel_base + "/" + name)
    return entries


def is_exec(rel):
    return rel.startswith(("usr/bin/", "etc/init.d/")) or rel.endswith(".sh")


def _tarinfo(name, mode, size=0, is_dir=False):
    info = tarfile.TarInfo(name)
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = 0
    info.mode = mode
    info.size = size
    info.type = tarfile.DIRTYPE if is_dir else tarfile.REGTYPE
    return info


def _new_tar():
    buf = io.BytesIO()
    tar = tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT)
    return buf, tar


def build_data_tar():
    buf, tar = _new_tar()
    for rel in rel_files(PKG_DIR):
        full = os.path.join(PKG_DIR, *rel.split("/"))
        if os.path.isdir(full):
            tar.addfile(_tarinfo("./" + rel, 0o755, is_dir=True))
            continue
        with open(full, "rb") as f:
            data = f.read()
        tar.addfile(_tarinfo("./" + rel, 0o755 if is_exec(rel) else 0o644, len(data)),
                    io.BytesIO(data))
    tar.close()
    return buf.getvalue()


def installed_size_kb():
    total = 0
    for base, dirs, files in os.walk(PKG_DIR):
        if "__pycache__" in base:
            continue
        for name in files:
            if name.endswith((".pyc", ".pyo")):
                continue
            total += os.path.getsize(os.path.join(base, name))
    return max(1, (total + 1023) // 1024)


def build_control_tar(arch):
    with open(os.path.join(META_DIR, "control"), "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("__ARCH__", arch).replace("__SIZE__", str(installed_size_kb()))
    control = text.encode("utf-8")

    buf, tar = _new_tar()
    tar.addfile(_tarinfo("./control", 0o644, len(control)), io.BytesIO(control))
    for name in ("postinst", "postrm"):
        with open(os.path.join(META_DIR, name), "rb") as f:
            data = f.read()
        tar.addfile(_tarinfo("./" + name, 0o755, len(data)), io.BytesIO(data))
    tar.close()
    return buf.getvalue()


def ar_member(name, data, mode=0o100644):
    header = "{0:<16}{1:<12}{2:<6}{3:<6}{4:<8}{5:<10}`\n".format(
        name + "/", "0", "0", "0", "%o" % mode, str(len(data)))
    out = header.encode("ascii") + data
    if len(data) % 2:
        out += b"\n"
    return out


def build(arch):
    os.makedirs(DIST_DIR, exist_ok=True)
    out_path = os.path.join(DIST_DIR, "%s_%s_%s.deb" % (PACKAGE, VERSION, arch))
    with open(out_path, "wb") as f:
        f.write(b"!<arch>\n")
        f.write(ar_member("debian-binary", b"2.0\n"))
        f.write(ar_member("control.tar.gz", build_control_tar(arch)))
        f.write(ar_member("data.tar.gz", build_data_tar()))
    print("built: %s (%.1f KB)" % (out_path, os.path.getsize(out_path) / 1024.0))
    return out_path


def main(argv):
    archs = [a for a in argv[1:] if a in ("amd64", "arm64")] or ["amd64", "arm64"]
    for arch in archs:
        build(arch)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
