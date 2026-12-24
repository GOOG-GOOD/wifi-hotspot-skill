# 排障指南（Windows 10）

先跑后端只读状态：`powershell -NoProfile -ExecutionPolicy Bypass -File backend\hotspot.ps1 status`，看 `Running`、`PublicSharing`、`PrivateSharing`、`IcsError`、`Errors`。下表按现象对照处理。

## 目录

- 手机已连上但无法访问互联网（最常见）
- 热点开不起来 / 绑定被拒
- 提权与权限
- 后端 JSON 与中文乱码
- 程序打不开 / 闪退
- 设备列表与计数
- DNS 与单设备阻断
- 通用排查顺序

## 手机已连上但无法访问互联网

手机拿到 IP（通常 `192.168.137.x`）却上不了网，根因通常是 **ICS 共享 NAT 没建立**，不是无线广播问题。

**诊断步骤（只读）**：

1. 本机先自测：`Test-Connection 223.5.5.5`、`Resolve-DnsName www.baidu.com`，确认本机以太网本身能上网。
2. 提权枚举 ICS 绑定状态：`HNetCfg.HNetShare` 里上行网卡应为 `Enabled=True Type=0`（公共侧），承载虚拟网卡应为 `Enabled=True Type=1`（私有侧）。两侧都 `Enabled=False` 即 NAT 未建立。
3. 检查承载网卡与上行网卡 `Get-NetIPInterface` 的 `Forwarding` 是否为 `Enabled`；DHCP UDP 67 是否在 `192.168.137.1` 监听；`SharedAccess`、`ALG` 服务是否 Running。

**修复（需管理员，弹 UAC 点是）**：

1. 重启共享服务：`Stop-Service SharedAccess,ALG -Force` → `Start-Service ALG`、`Start-Service SharedAccess`。
2. 清空旧绑定：遍历 `EnumPublicConnections` / `EnumPrivateConnections` 逐个 `DisableSharing()`。
3. 先绑公共侧：上行网卡 `EnableSharing(0)`；再绑私有侧：承载虚拟网卡 `EnableSharing(1)`。
4. 绑完复查双侧 `Enabled/Type`；手机在 WiFi 列表**忽略/断开后重新连接**，获取新租约（旧租约网关/DNS 可能不对），再试开网页。

> 服务处于半残状态（DHCP 在发地址但共享规则被清空）时，重启 SharedAccess/ALG 后重绑往往可恢复。

## 热点开不起来 / 绑定被拒

| 现象 / 报错 | 原因 | 处理 |
|---|---|---|
| 承载网络起不来、无虚拟网卡 | 网卡/驱动不支持 SoftAP 或承载适配器被禁用 | `netsh wlan show drivers` 看「支持的承载网络」是否为「是」；设备管理器查看无线虚拟适配器是否 `CM_PROB_DISABLED`，尝试启用 |
| 公共侧 `EnableSharing(0)` 失败 | 上行网卡不是可共享连接、链路异常 | 确认默认路由存在；换其它上行连接重试 |
| 私有侧 `0x80040201`（事件无法调用任何订户） | 老无线网卡/驱动不支持承载虚拟网卡做 ICS 私有侧 | 属网卡能力限制，不要反复重试 COM 绑定；可重启电脑后再试，或更换支持 Wi-Fi Direct / Win10 移动热点的无线网卡 |
| `uplink adapter not found for ICS` | 没找到默认网关所在接口 | 确认本机已有可上网连接 |
| `hosted adapter not found for ICS` | 承载虚拟网卡未创建 | 先让 `netsh wlan start hostednetwork` 成功，再绑 ICS |

## 提权与权限

| 现象 | 处理 |
|---|---|
| 前端提示「当前不是管理员，无法开启热点」 | 关闭程序后右键「以管理员身份运行」 |
| `IcsError: Cannot process argument because the value of argument "arguments" is null` | 这是**非提权**下 COM 枚举失败，不代表共享没绑；用提权方式重新枚举核实 |
| 改防火墙规则 / DNS 静默失败 | 动作需管理员；非提权下 `dns off` 等可能不生效，以提权运行结果为准 |
| 程序以 `asInvoker` 启动，不在 exe manifest 强制提权 | 设计如此：避免 UAC 未交互时主实例自杀后无窗口；需要管理员的动作失败时再提示 |

## 后端 JSON 与中文乱码

- 脚本顶部强制控制台 UTF-8；`Out-Json` 把非 ASCII 转义为 `\uXXXX`，使跨进程边界为纯 ASCII。
- Node 侧 `spawn` 显式 `encoding: "utf8"`；前端 `friendlyBackendError` 把常见 HResult 映射成中文提示并附原始详情。
- 若仍出现乱码：确认 `powershell.exe` 输出编码未被系统配置覆盖；不要在 ps1 里写非 ASCII 字面量。

## 程序打不开 / 闪退

| 现象 | 处理 |
|---|---|
| 双击 exe 无窗口、进程很快退出 | 不要在启动阶段检测非管理员就 `Start-Process -Verb RunAs` 拉起提权实例并 `app.quit()`：UAC 未交互/被拒时主实例已退出，表现为打不开。改为 asInvoker 直接开窗，需要管理员的动作失败时再提示 |
| 只拷了 exe 打开失败 | 必须保留整个 `dist\win-unpacked\`，缺 `resources\app.asar`、`resources\backend` 会异常 |
| 窗口出现后后端无响应 | 确认 `resources\backend\hotspot.ps1` 存在且可被 `powershell -File` 调用 |

## 设备列表与计数

- 设备弹窗用 `clients` 动作（`Get-NetNeighbor`）列在线条目，能读到已连手机；`status.Clients` 取 netsh「Number of clients」口径，老驱动常返回 0，两者不一致。
- 邻居表 `00-00-00-00-00-00`、组播 `224./239./255.`、链路本地 `169.254.`、广播 `FF-FF-FF` 前缀被过滤。
- 只显示 IP 不显示设备名属正常；MAC 已转大写冒号分隔。

## DNS 与单设备阻断

- 安全 DNS：上行网卡写入 `223.5.5.5`、`119.29.29.29`；关闭时 `Set-DnsClientServerAddress -ResetServerAddresses` 恢复自动 DNS。
- 单设备阻断：规则名 `wifi-block-<ip>`，入站方向 Block；解除走 `unblock <ip>` 或删除同名防火墙规则。
- 误封设备：在设备列表解除，或 `Remove-NetFirewallRule -DisplayName wifi-block-<ip>`。

## 通用排查顺序

1. `hotspot.ps1 status` 看运行状态、双侧共享、IcsError。
2. 本机自测网关/公网/DNS，排除上行链路本身故障。
3. 提权枚举 ICS 双侧 `Enabled/Type`，确认 NAT 是否建立。
4. 承载网卡 `Forwarding`、DHCP 67、`SharedAccess`/`ALG` 服务逐项核对。
5. 终端前台启动程序观察控制台报错；必要时记录：Windows 版本、无线网卡型号（`Get-NetAdapter`）、`netsh wlan show drivers`、后端 JSON 原始返回。
