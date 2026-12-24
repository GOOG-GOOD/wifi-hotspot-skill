# 运行与使用（Windows 10）

## 目录

- 运行方式（免安装产物 / 源码）
- 管理员权限与提权
- 后端动作与 JSON 字段契约
- 配置位置
- 功能对照

## 运行方式

### 免安装产物

打包后产物在 `dist\win-unpacked\`：

- **整个文件夹必须保留**，只拷贝里面的 `WiFi热点.exe` 会因缺 `resources\app.asar`、`resources\backend` 而打不开。
- 双击 `WiFi热点.exe` 开窗；需要开关热点时右键「以管理员身份运行」。

### 从源码运行（开发态，需 Node.js）

```powershell
cd assets/app
npm install
npm start
```

## 管理员权限与提权

- 程序以 `asInvoker` 启动，不在启动阶段强制提权重启（避免 UAC 未交互时主实例自杀后无窗口）。
- 需要管理员的后端动作：`start`、`stop`、`dns`、`block`、`unblock`、`restart`。非提权下这些动作会失败，前端弹窗提示右键「以管理员身份运行」。
- 主进程 `isAdmin()` 通过 `net session` 检测；状态栏显示是否已提权。
- 后端 COM（`HNetCfg`）在非提权下枚举会报 `Cannot process argument because the value of argument "arguments" is null`，这是权限导致的枚举失败，不代表共享未绑定。

## 后端动作与 JSON 契约

入口：`backend\hotspot.ps1`，由 Electron 主进程 `powershell -NoProfile -ExecutionPolicy Bypass -File hotspot.ps1 <action> [args...]` 调用，stdout 为纯 JSON（非 ASCII 已转义 `\uXXXX`）。

| 动作 | 参数 | 说明 |
|---|---|---|
| `status` | — | 读取承载网络状态、上行网卡、ICS 双侧共享状态 |
| `start` | `<ssid> <key>` | 设承载网络 SSID/密码并启动，随后绑定 ICS |
| `stop` | — | 解绑 ICS 并停止承载网络 |
| `clients` | — | 按邻居表列出已连设备 |
| `traffic` | — | 读取承载网卡上下行字节数 |
| `dns` | `on` / `off` | 上行网卡写入/重置安全 DNS（`223.5.5.5`、`119.29.29.29`） |
| `block` | `<ip>` | 新增防火墙入站阻断规则 `wifi-block-<ip>` |
| `unblock` | `<ip>` | 移除对应阻断规则 |
| `restart` | `<ssid> <key>` | 停掉后以新参数重新 `start` |
| `disks` | — | 列出本地磁盘（供设置窗展示） |

### `status` 返回字段

| 字段 | 含义 |
|---|---|
| `Running` | 承载网络是否 Started |
| `Ssid` / `Bssid` / `Channel` | 网络名、BSSID、信道 |
| `Clients` | netsh 口径客户端数（**常为 0**，与 `clients` 动作口径不一致） |
| `HostedIp` | 承载网卡 IPv4（通常 `192.168.137.1`） |
| `Uplink` | 上行网卡 `Name / InterfaceDescription / InterfaceGuid` |
| `PublicSharing` / `PrivateSharing` | ICS 公共侧 / 私有侧是否 Enabled |
| `IcsError` | 非提权下 COM 枚举报错原文 |

### `clients` 返回

`{ Clients: [ { Ip, Mac, State } ] }`，`Mac` 为大写冒号分隔，`State` 为邻居表状态。

## 配置位置

- 渲染层配置存浏览器 `localStorage`（key `wifi-hotspot-cfg`）：SSID、密码、悬浮窗、任务栏图标、快报、防蹭网、DNS、悬浮窗坐标。
- 默认占位密码 `12345678`，首次使用应在设置窗修改。
- 后端不写独立配置文件；承载网络参数由 `netsh wlan set hostednetwork ... keyusage=persistent` 持久化。

## 功能对照

| 功能 | 实现方式 |
|---|---|
| 开/关热点 | `netsh wlan start/stop hostednetwork` |
| 网络共享 | `HNetCfg.HNetShare` COM：上行 `EnableSharing(0)`、承载网卡 `EnableSharing(1)`，系统 NAT + DHCP |
| 主窗 | 355×498，绿色圆标开关、名称/密码卡片、状态条 |
| 设置窗 | 559×361，WiFi / 快传 / 安全 / 高级四页签 |
| 托盘 | 原生 Tray，右键菜单 + 双击打开主窗 |
| 悬浮胶囊 | 124×50，显示设备数与上下行速率，点击回主窗，可拖拽 |
| 扫码连接 | `qrcode` 生成 WPA 连接二维码；失败时降级显示名称密码 |
| 设备列表 | 邻居表在线条目（IP + MAC）；单设备阻断走 Windows 防火墙规则 |
| DNS 防劫持 | 上行网卡写入阿里/腾讯安全 DNS，关闭时重置自动 DNS |
