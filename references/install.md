# 安装与使用（UOS / Deepin / Debian / Ubuntu）

## 目录

- 架构选择
- 安装命令
- 首次启动与提权
- 配置与日志位置
- 开机自启（可选）
- 功能对照
- 从源码直接运行（不打 deb）

## 架构选择

| 机器 | 安装包 |
|---|---|
| Intel / AMD（x86_64） | `wifi-hotspot_1.0.0_amd64.deb` |
| 飞腾 / 鲲鹏 / 麒麟等 ARM | `wifi-hotspot_1.0.0_arm64.deb` |

不确定架构：`uname -m`，输出 `x86_64` 选 amd64，`aarch64` 选 arm64。

## 安装命令

`apt install ./xxx.deb` 会自动补装 `python3-pyqt5`、`network-manager` 等依赖：

```bash
sudo apt install ./wifi-hotspot_1.0.0_<arch>.deb
```

若用 `sudo dpkg -i xxx.deb` 后报依赖缺失，执行：

```bash
sudo apt -f install
```

## 首次启动与提权

- 应用菜单搜「WiFi 热点」，或终端执行 `wifi-hotspot`。
- 程序检测到非 root 时，启动器用 `pkexec` 弹一次管理员密码框；`pkexec` 不存在时退回 `sudo -E`。建热点要改 NetworkManager 配置，必须 root。
- 每次启动输一次密码；不想输需由管理员在系统侧配置 NM/pkexec 免密，本包不自动降级安全策略。

## 配置与日志位置

- 配置：`~/.config/wifi-hotspot/config.json`
- 日志：`~/.local/share/wifi-hotspot/hotspot.log`
- 默认密码 `12345678`，首次使用应在设置窗修改。
- 默认 SSID：主机名后 4 位大写拼成 `WiFi-XXXX`，无有效尾部时为 `WiFi-Free`。

## 开机自启（可选）

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/wifi-hotspot.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=WiFi 热点
Exec=wifi-hotspot --autostart
X-GNOME-Autostart-enabled=true
EOF
```

`--autostart` 表示启动后若热点未运行则自动开启；不加该参数只常驻托盘。

## 功能对照

| 功能 | 实现方式 |
|---|---|
| 开/关热点 | `nmcli` 建 AP，`ipv4.method=shared`，NM 自动做 dnsmasq + NAT |
| 主窗 | 355×498，绿色圆标开关、名称/密码卡片 |
| 设置窗 | 559×361，WiFi / 转发 / 安全 / 高级四页签 |
| 托盘 | QSystemTrayIcon，右键菜单 + 双击打开主窗 |
| 流量胶囊 | 124×50，悬停就地展开 SSID/密码，200ms 轮询 |
| 扫码连接 | `python3-qrcode` 生成二维码；缺库时降级显示名称密码 |
| 防蹭网 | 已连设备列表（IP + MAC），单设备 iptables 断网/恢复 |
| DNS 防劫持 | 修改上行连接 `ipv4.dns`，写入 `223.5.5.5 119.29.29.29` |

## 从源码直接运行（调试用）

不打 deb 时，在源码根目录设置 PYTHONPATH 后以 Python 模块方式启动：

```bash
export PYTHONPATH="assets/app-root/pkg/usr/lib/wifi-hotspot"
sudo -E python3 -m wifihotspot
```

依赖未装齐时先：

```bash
sudo apt install python3-pyqt5 network-manager python3-qrcode
```
