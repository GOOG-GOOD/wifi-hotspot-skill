# 排障指南

先看日志：`~/.local/share/wifi-hotspot/hotspot.log`。下表按报错现象对照处理。

## 目录

- 热点开不起来
- 提权相关
- 依赖与运行环境
- 已连设备 / 防蹭网
- DNS 相关
- 界面与二维码
- 通用排查顺序

## 热点开不起来

| 现象 / 报错 | 原因 | 处理 |
|---|---|---|
| 「没有找到可用的无线网卡（需要支持 AP 模式的无线网卡）」 | 无 wifi 设备，或网卡被标记 unavailable/unmanaged | `nmcli device` 查看无线网卡状态；`iw list | grep -A2 "AP"` 确认网卡支持 AP |
| 「创建热点配置失败」「写入热点配置失败」 | NM 拒绝连接配置；频段/加密参数不被支持 | 确认 NM 服务运行中（`systemctl status NetworkManager`）；手动 `nmcli connection add type wifi ...` 复现报错 |
| 「启动热点失败」 | 网卡被占用、驱动报错或上行链路异常 | 重启 NM：`sudo systemctl restart NetworkManager`；断开其它无线连接后重试 |
| 能连上但上不了网 | 上行链路未共享成功 / NAT 未生效 | 确认上行网卡默认路由存在：`ip route show default`；检查 `ipv4.method=shared` 是否写入；`journalctl -u NetworkManager` 看 NM 日志 |
| 5GHz 设备搜不到热点 | 本版固定 2.4GHz（`band bg`） | 属预期行为；老网卡兼容性优先，需要 5GHz 需改 `backend.py` 启动参数并验证驱动 |

## 提权相关

| 现象 | 处理 |
|---|---|
| 提示「需要管理员权限运行：sudo wifi-hotspot」 | 系统无 pkexec；用 `sudo -E wifi-hotspot` 启动 |
| pkexec 弹窗不出现 / 提权失败 | 检查 `polkit` 服务与会话环境变量 `DISPLAY`、`XAUTHORITY`；终端 `sudo wifi-hotspot` 验证是否仅提权环节异常 |
| 程序内执行命令报权限错误 | 确认进程实际以 root 运行：`ps -ef | grep wifihotspot` |

## 依赖与运行环境

| 现象 | 处理 |
|---|---|
| `ModuleNotFoundError: No module named 'PyQt5'` | `sudo apt install python3-pyqt5` |
| 找不到 `nmcli` | `sudo apt install network-manager`；确认 NM 未被 systemd-networkd 独占 |
| 二维码弹窗显示「未安装 python3-qrcode」 | `sudo apt install python3-qrcode`；不装不影响热点本身 |
| 「系统没有 iptables，无法单独断网」 | 单设备断网功能不可用，其余功能正常；按需安装 iptables |

## 已连设备 / 防蹭网

- 设备列表来自 `ip neigh show <iface>`，未完成邻居解析（FAILED / INCOMPLETE）不展示。
- 设备只显示 IP 不显示名称属正常；MAC 地址已转大写。
- 误封设备：在设备列表恢复，或 `sudo iptables -D FORWARD -s <IP> -j DROP`、`sudo iptables -D INPUT -s <IP> -j DROP`。

## DNS 相关

- 开启安全 DNS 后若解析异常，在设置窗关闭 DNS 开关；程序会清空 `ipv4.dns` 并 `device reapply` 恢复自动 DNS。
- 找不到上行连接时会报「找不到上网网卡的连接配置」：先确认默认路由存在。

## 界面与二维码

| 现象 | 处理 |
|---|---|
| 图标 / 字体显示异常 | 刷新图标缓存：`gtk-update-icon-cache -f -t /usr/share/icons/hicolor`；确认桌面环境为 GNOME/UKUI 系 |
| 二维码不显示 | 缺 `python3-qrcode`，按上表安装；弹窗仍会显示 SSID 与密码文本 |
| 托盘图标不出现 | 检查设置窗「托盘常驻」开关；部分桌面环境需在系统托盘设置中允许 |

## 通用排查顺序

1. 读 `hotspot.log` 最后 30 行，定位失败环节。
2. `nmcli device`、`nmcli connection show --active` 核对设备与连接状态。
3. `ip route show default` 确认上行链路。
4. 终端以前台方式启动 `sudo -E wifi-hotspot`，观察控制台报错。
5. 对照上表处理；仍无法定位时，记录：系统版本、`uname -m`、无线网卡型号（`lspci | grep -i network` / `lsusb`）、日志尾部。
