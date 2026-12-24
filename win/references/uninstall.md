# 卸载与残留检查（Windows）

## 卸载步骤

1. 在程序托盘菜单选「退出」，或任务管理器结束 `WiFi热点.exe`。
2. 先在程序内执行一次「关闭热点」（后端 `stop` 动作）：停用承载网络并解绑 ICS。
3. 删除免安装目录 `dist\win-unpacked\`（或自行打包出的程序文件夹）。
4. 浏览器 localStorage 中的本程序配置随应用数据目录清除；若需要彻底清理，见下。

## 残留检查清单

| 检查项 | 命令 / 位置 | 预期 |
|---|---|---|
| 承载网络是否停止 | `netsh wlan show hostednetwork` | Status 不为 Started |
| ICS 双侧共享是否解绑 | `HNetCfg.HNetShare` 枚举，上行/承载网卡 `SharingEnabled=False` | 均未共享 |
| 阻断防火墙规则 | `Get-NetFirewallRule -DisplayName 'wifi-block-*'` | 无残留规则 |
| 程序文件 | `dist\win-unpacked\`、源码工程目录 | 按需删除 |
| localStorage 配置 | 渲染层浏览器数据（key `wifi-hotspot-cfg`） | 卸载程序目录后随应用数据清除 |

## 彻底清理（确认不再使用后，需管理员）

```powershell
# 停止并解绑承载网络
powershell -NoProfile -ExecutionPolicy Bypass -File backend\hotspot.ps1 stop

# 删除本程序创建的单设备阻断规则
Get-NetFirewallRule -DisplayName 'wifi-block-*' | Remove-NetFirewallRule
```

- 承载网络参数由 `netsh wlan set hostednetwork ... keyusage=persistent` 持久化；如需彻底清除承载配置，手动执行 `netsh wlan set hostednetwork mode=disallow`。
- 删除程序文件夹前确认没有其它程序依赖该目录。

## 注意

- 卸载不会改动系统其它 WiFi/有线连接配置，不会重置本机网络。
- 涉及删除文件、防火墙规则、网络配置的操作，执行前应向用户确认。
- 若 ICS 双侧共享在卸载后仍保持绑定，手动在「控制面板 → 网络连接」对应网卡属性 → 共享 中取消勾选，或用 `HNetCfg` `DisableSharing()` 解绑。
