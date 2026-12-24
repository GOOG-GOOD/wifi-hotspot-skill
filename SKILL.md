---
name: wifi-hotspot-skill
description: 统信 UOS / Deepin / Debian / Ubuntu 系 Linux 上把有线网络一键共享为 WiFi 热点的桌面工具（Python3 + PyQt5 + NetworkManager/nmcli）的安装、部署、打包、卸载与排障。当用户要在这些系统上安装或打包 wifi-hotspot、开启/关闭热点、排查热点开不起来、无线网卡不支持 AP 模式、pkexec 提权失败、二维码库缺失、已连设备断网、DNS 防劫持等问题时使用。
---

# WiFi 热点（UOS/Linux 版）

## 这个工具是什么

- 把当前机器的有线（或已有）网络共享成 WiFi AP，供手机/平板连接。
- 技术栈：Python 3 + PyQt5，热点由 NetworkManager（`nmcli`）以 `ipv4.method=shared` 实现，不依赖 Windows netsh / ICS。
- 适用系统：统信 UOS、Deepin、Debian、Ubuntu 系；架构 amd64 与 arm64。
- 版本 1.0.0。

## 前置条件（先确认再动手）

1. 系统由 NetworkManager 管理（`nmcli` 可用）；若被 systemd-networkd 独占，先切回 NM。
2. 无线网卡支持 AP 模式：`iw list` 输出里能看到 `AP`，否则开启会报「没有找到可用的无线网卡」。
3. 依赖：`python3 (>=3.7)`、`python3-pyqt5`、`network-manager`；可选 `python3-qrcode`（缺库时扫码弹窗降级为文字显示名称密码）。
4. 建热点需要 root：启动器检测到非 root 时经 `pkexec` 弹密码框提权；没有 pkexec 则退回 `sudo -E`。

## 标准流程

### 安装（目标机）

按机器架构选 deb，`apt install ./xxx.deb` 会自动补依赖：

```bash
sudo apt install ./wifi-hotspot_1.0.0_amd64.deb   # Intel/AMD
sudo apt install ./wifi-hotspot_1.0.0_arm64.deb   # 飞腾/鲲鹏等 ARM
```

装完在应用菜单搜「WiFi 热点」，或终端执行 `wifi-hotspot`。详细步骤、开机自启、配置与日志位置见 `references/install.md`。

### 打包（构建机）

源码与 deb 元数据在 `assets/app-root/`：`pkg/` 是 deb 数据根，`deb/DEBIAN/` 是控制信息。

- 在装有 dpkg-deb 的 Linux 上：`bash assets/build.sh [amd64|arm64]`
- 没有 dpkg-deb（含 Windows + Python3）：`python3 scripts/build_deb.py [amd64|arm64]`

打包细节、产物结构、校验项见 `references/packaging.md`。

### 卸载

```bash
sudo apt remove wifi-hotspot
```

postrm 会删除本程序创建的 `WiFiHotspot` 连接，不动其它连接。残留检查清单见 `references/uninstall.md`。

### 排障

先看日志 `~/.local/share/wifi-hotspot/hotspot.log`。常见报错与处理对照见 `references/troubleshooting.md`。

## 源码与产物对照

| 路径 | 内容 |
|---|---|
| `assets/app-root/pkg/usr/bin/wifi-hotspot` | 启动器：非 root 自动 pkexec 提权后 `python3 -m wifihotspot` |
| `assets/app-root/pkg/usr/lib/wifi-hotspot/wifihotspot/` | Python 包：入口 `__main__.py`、主窗/设置窗/胶囊/二维码 UI、`backend.py`（nmcli/iptables/流量/DNS）、`config.py`（XDG 配置与日志） |
| `assets/app-root/pkg/usr/share/applications/wifi-hotspot.desktop` | 应用菜单入口 |
| `assets/app-root/pkg/usr/share/icons/.../wifi-hotspot.png` | 256 图标 |
| `assets/app-root/deb/DEBIAN/control` | 包名 `wifi-hotspot`、版本、依赖（`__ARCH__`/`__SIZE__` 由打包脚本替换） |
| `assets/app-root/deb/DEBIAN/postinst` / `postrm` | 刷新图标缓存/桌面库；卸载时清理 `WiFiHotspot` 连接 |
| `scripts/build_deb.py` | 纯 Python 手写 ar 归档，无需 dpkg-deb |
| `scripts/restore_assets.py` | 克隆后从 gzip+base64 分段还原图标 PNG（打包前执行一次） |
| `assets/icon/parts/` | 图标的 gzip+base64 分段（part_00.txt … part_07.txt） |
| `assets/build.sh` | Linux 一键打包，优先 dpkg-deb，缺失时退回纯 Python 脚本 |

## 关键实现事实（改代码前先核对）

- 热点连接固定名 `WiFiHotspot`；频段固定 `band bg`（2.4GHz，兼容性优先）；加密 WPA-PSK；IPv6 关闭。
- 默认配置：密码 `12345678`；SSID 缺省取主机名后 4 位大写拼成 `WiFi-XXXX`；配置存 `~/.config/wifi-hotspot/config.json`。
- 安全 DNS（可选）：上行连接写入 `223.5.5.5 119.29.29.29`，关闭时清空并恢复自动 DNS。
- 已连设备来自 `ip neigh`；单设备断网走 iptables FORWARD/INPUT DROP。
- 未在真机 Linux 上完整验证过（开发机为 Windows）；首次安装如报错，以日志和 `references/troubleshooting.md` 为准。

## 红线

- 不做内网穿透 / 公网隧道 / 热点对外暴露的配置。
- 不在代码、文档或仓库里写死个人凭据、密码 token；默认密码仅为出厂占位，应提醒用户首次使用即修改。
- 不自动降级系统安全策略（如免密 pkexec 授权）；需要免密由管理员在系统侧自行配置。
