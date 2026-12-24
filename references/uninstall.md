# 卸载与残留检查

## 卸载命令

```bash
sudo apt remove wifi-hotspot
```

`postrm` 自动执行：

1. `nmcli connection delete WiFiHotspot`（只删本程序创建的热点连接，不动其它连接）。
2. 刷新图标缓存与桌面应用库。

## 残留检查清单

卸载后逐项确认：

| 检查项 | 命令 / 路径 | 预期 |
|---|---|---|
| 包是否已移除 | `dpkg -l | grep wifi-hotspot` | 无输出 |
| 热点连接是否删除 | `nmcli connection show | grep WiFiHotspot` | 无输出 |
| 程序文件是否清除 | `ls /usr/lib/wifi-hotspot`、`ls /usr/bin/wifi-hotspot` | 不存在 |
| 桌面入口是否清除 | `ls /usr/share/applications/wifi-hotspot.desktop` | 不存在 |
| 图标是否清除 | `/usr/share/icons/hicolor/256x256/apps/wifi-hotspot.png` | 不存在 |
| 用户配置（按需保留） | `~/.config/wifi-hotspot/config.json` | apt remove 保留；要彻底清除再手动删 |
| 用户日志（按需保留） | `~/.local/share/wifi-hotspot/hotspot.log` | 同上 |
| 开机自启项（若加过） | `~/.config/autostart/wifi-hotspot.desktop` | 手动删除 |

## 彻底清理（确认不再使用后）

```bash
rm -rf ~/.config/wifi-hotspot ~/.local/share/wifi-hotspot
rm -f ~/.config/autostart/wifi-hotspot.desktop
```

## 注意

- 卸载不会关闭系统网络、不会删除用户其它 WiFi/有线连接配置。
- iptables 中为本程序插入的单设备 DROP 规则，卸载时随连接清理；若手动加过规则，用 `sudo iptables -L FORWARD -n --line-numbers` 核对后自行删除。
