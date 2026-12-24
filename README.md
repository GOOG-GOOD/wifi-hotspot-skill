# wifi-hotspot-skill

统信 UOS / Deepin / Debian / Ubuntu 系 Linux 上的 WiFi 热点桌面工具技能包：把有线网络一键共享成 WiFi 热点，附带安装、打包、卸载与排障说明。

- 技术栈：Python 3 + PyQt5 + NetworkManager（`nmcli`）
- 架构：amd64 / arm64
- 版本：1.0.0

## 目录结构

```
wifi-hotspot-skill/
├── SKILL.md                    # 技能入口：触发条件、流程与关键事实
├── references/
│   ├── install.md              # 安装、提权、配置/日志、开机自启
│   ├── packaging.md            # deb 打包方式、产物结构与校验项
│   ├── uninstall.md            # 卸载与残留检查清单
│   └── troubleshooting.md      # 报错现象对照处理
├── scripts/
│   ├── build_deb.py            # 纯 Python 打包（无需 dpkg-deb）
│   └── restore_assets.py       # 克隆后从 gzip+base64 分段还原图标 PNG
└── assets/
    ├── build.sh                # Linux 一键打包脚本
    ├── icon/parts/             # 图标 gzip+base64 分段（part_00.txt …）
    └── app-root/               # deb 数据根与控制信息（源码 + desktop + 图标 + DEBIAN）
```

## 快速开始

安装（按架构选 deb）：

```bash
sudo apt install ./wifi-hotspot_1.0.0_amd64.deb   # x86_64
sudo apt install ./wifi-hotspot_1.0.0_arm64.deb   # aarch64
```

打包：

```bash
# Linux（有 dpkg-deb）
bash assets/build.sh

# 任意 Python3 环境（无 dpkg-deb）
python3 scripts/build_deb.py
```

卸载：

```bash
sudo apt remove wifi-hotspot
```

## 前置条件

- 系统由 NetworkManager 管理，`nmcli` 可用。
- 无线网卡支持 AP 模式（`iw list` 可见 `AP`）。
- 依赖：`python3 (>=3.7)`、`python3-pyqt5`、`network-manager`；可选 `python3-qrcode`。

## 已知限制

- 固定 2.4GHz（`band bg`）以保证老网卡兼容，未开放 5GHz。
- 开发机为 Windows，deb 未在真机 Linux 完整安装验证；首次使用请先看 `references/troubleshooting.md`。
- 默认密码 `12345678`，首次使用应立即修改。

## License

MIT，见 [LICENSE](LICENSE)。
