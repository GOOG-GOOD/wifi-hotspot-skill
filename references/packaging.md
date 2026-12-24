# 打包 deb（amd64 / arm64）

## 目录

- 目录结构
- 方式一：build.sh（Linux，优先 dpkg-deb）
- 方式二：build_deb.py（纯 Python，无 dpkg-deb）
- 产物结构与校验项
- 修改版本号 / 依赖
- 已知限制

## 目录结构

```
assets/app-root/
├── pkg/                        # deb 数据根（安装后对应 /）
│   └── usr/
│       ├── bin/wifi-hotspot    # 启动器，0755
│       ├── lib/wifi-hotspot/wifihotspot/   # Python 包
│       └── share/
│           ├── applications/wifi-hotspot.desktop
│           └── icons/hicolor/256x256/apps/wifi-hotspot.png
└── deb/DEBIAN/
    ├── control                 # __ARCH__ / __SIZE__ 占位符由脚本替换
    ├── postinst                # 0755，刷新图标缓存与桌面库
    └── postrm                  # 0755，卸载时删除 WiFiHotspot 连接
```

## 克隆后先还原图标（仅一次）

图标先 gzip 压缩再做 base64，切分为 `assets/icon/parts/part_00.txt …` 分段存储；打包前先还原：

```bash
python3 scripts/restore_assets.py
```

## 方式一：build.sh（Linux，优先 dpkg-deb）

```bash
bash assets/build.sh            # 两个架构都打
bash assets/build.sh amd64      # 只打 amd64
bash assets/build.sh arm64      # 只打 arm64
```

脚本逻辑：优先 `dpkg-deb --build --root-owner-group`；检测不到 dpkg-deb 时自动 `exec python3 scripts/build_deb.py`。

## 方式二：build_deb.py（纯 Python，无 dpkg-deb）

任意装有 Python3 的机器（包括 Windows）：

```bash
python3 scripts/build_deb.py            # amd64 + arm64
python3 scripts/build_deb.py amd64
```

脚本手工写 ar 头与两个 tar.gz，不调用系统打包工具：

- ar 成员顺序：`debian-binary`、`control.tar.gz`、`data.tar.gz`
- tar 内路径带 `./` 前缀，属主 root:root，mtime 固定
- 可执行位：`usr/bin/`、`etc/init.d/` 下文件与 `.sh` 为 0755，其余 0644
- `control` 中 `__ARCH__` 替换为目标架构，`__SIZE__` 替换为安装大小（KB）

## 产物结构与校验项

产物在 `dist/wifi-hotspot_1.0.0_<arch>.deb`。打包后可核对：

1. ar 头为 `!<arch>\n`，三个成员齐全且顺序正确。
2. `data.tar.gz` 内 Python 包、启动器、desktop、图标齐全。
3. 启动器权限 0755；`postinst`、`postrm` 权限 0755。
4. `control` 的 `Architecture` 已替换为目标架构，`Installed-Size` 为正整数。
5. 在目标架构机器上 `sudo apt install ./xxx.deb` 可正常补依赖并启动。

## 修改版本号 / 依赖

- 版本号：`scripts/build_deb.py` 顶部 `VERSION`，以及 `assets/build.sh` 内 `VERSION`，两处保持一致。
- 包名：两脚本顶部 `PACKAGE`，与 `control` 的 `Package:` 对应。
- 依赖：改 `assets/app-root/deb/DEBIAN/control` 的 `Depends` / `Recommends`。
- 控制信息说明：`Depends` 为强制依赖；`Recommends` 建议依赖（`python3-qrcode` 缺装时程序降级运行）。

## 已知限制

- 开发机为 Windows，deb 未在真机 Linux 完整安装验证；首次出包后建议在目标机走一遍安装 → 开启热点 → 卸载流程。
- 5GHz 未开放，固定 2.4GHz（`band bg`）以保证老网卡兼容。
- 图标 PNG 先 gzip 压缩再 base64，分段存放于 `assets/icon/parts/`，由 `scripts/restore_assets.py` 还原；仓库内不直接存放二进制 PNG。
