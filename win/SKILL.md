---
name: wifi-hotspot-win-skill
description: Windows 10 上把有线网络一键共享为 WiFi 热点的桌面工具（Electron + Node，后端 PowerShell 调 netsh 承载网络 + ICS 互联网连接共享）的运行、打包、卸载与排障。当用户要在 Windows 上开启/关闭 WiFi 热点、把网络共享给手机平板、打包免安装目录或安装包、排查热点广播后手机上不了网、ICS 共享未绑定、提权失败、无线网卡不支持 AP/承载网络、设备列表与计数不一致等问题时使用。
---

# WiFi 热点（Windows 版）

## 这个工具是什么

- 把当前机器的有线（或已有）网络共享成 WiFi AP，供手机/平板连接。
- 技术栈：Electron 31 + Node 渲染主窗/悬浮窗/设置/扫码/设备弹窗；后端由 `backend/hotspot.ps1` 调 `netsh wlan hostednetwork` 建立承载网络，再经 `HNetCfg` COM（互联网连接共享 ICS）把上行网卡设为公共侧、承载虚拟网卡设为私有侧，由系统 NAT 转发。
- 适用系统：Windows 10（x64）；承载网络（SoftAP）依赖无线网卡及驱动支持。
- 版本 1.0.0。

## 前置条件（先确认再动手）

1. Windows 10；开启/关闭热点、绑定 ICS、改防火墙规则都需要**管理员权限**。程序以 asInvoker 启动，非提权下开关热点会弹窗提示右键「以管理员身份运行」。
2. 无线网卡驱动支持承载网络（SoftAP/Hosted Network）。命令行 `netsh wlan show drivers` 里「支持的承载网络」需为「是」；老 Ralink/802.11n 网卡常见不支持，或虚拟适配器被禁用（设备管理器里 `CM_PROB_DISABLED`）。
3. 打包（构建机）需要 Node.js（含 npm）、Electron 与 electron-builder；本机无 Python，不依赖 Python。
4. 上行网卡必须已有可访问互联网的连接（有线优先；脚本按默认网关自动选上行）。

## 标准流程

### 运行（开发机 / 免安装产物）

- 开发态：在 `assets/app/` 下 `npm install` 后 `npm start`。
- 免安装产物：`dist\win-unpacked\` 整个目录必须保留（不能只拷里面的 exe），双击 `WiFi热点.exe`；需要开关热点时右键「以管理员身份运行」。
- 详细步骤、配置与日志位置见 `references/install.md`。

### 打包（构建机）

源码在 `assets/app/`。离线/国内镜像配置见 `assets/app/.npmrc`。

- `npm install` 安装依赖（electron、electron-builder、qrcode）。
- `npm run build`（即 `electron-builder --win --dir`）产出 `dist\win-unpacked\` 免安装目录。
- 打包脚本 `scripts/build.ps1` 封装了上述步骤；产物结构、校验项见 `references/packaging.md`。

### 卸载

- 免安装目录：直接删除程序文件夹；后端 `stop` 动作会停用承载网络并解绑 ICS。
- 残留检查：`netsh wlan show hostednetwork` 是否已停止；`HNetCfg` 双侧共享是否已解绑；防火墙 `wifi-block-*` 规则是否清除。清单见 `references/uninstall.md`。

### 排障

先看后端返回的 JSON `Errors`/`IcsError` 与 `references/troubleshooting.md` 的报错对照。常见：手机已连但无法上网（ICS 双侧共享 Disabled、NAT 未建立）、私有侧 `0x80040201` 被拒、非提权 COM 枚举报错、JSON 中文乱码。

## 源码与产物对照

| 路径 | 内容 |
|---|---|
| `assets/app/main.js` | Electron 主进程：主窗/悬浮窗/托盘、IPC 注册、后端脚本 spawn、二维码生成、提权自检 |
| `assets/app/preload.js` | contextBridge 暴露 `window.api`（run/setFloat/showMain/hideMain/isAdmin/getQr） |
| `assets/app/package.json` | 名称、版本、electron/electron-builder 依赖、electron-builder 打包配置（asInvoker、dir 目标、extraResources 拷 backend） |
| `assets/app/.npmrc` | npm/electron/electron-builder 国内镜像 |
| `assets/app/backend/hotspot.ps1` | 后端 PowerShell：status/start/stop/clients/traffic/dns/block/unblock/restart/disks，netsh 承载网络 + HNetCfg COM 绑定 ICS + 防火墙规则 |
| `assets/app/app/index.html` | 主窗、设置四页、扫码弹窗、设备弹窗结构 |
| `assets/app/app/float.html` | 悬浮胶囊窗结构 |
| `assets/app/app/js/main.js` | 主窗渲染逻辑：状态轮询、开关、设置、设备列表、扫码、错误友好提示 |
| `assets/app/app/js/float.js` | 悬浮胶囊：设备数、上下行速率、点击回主窗、拖拽 |
| `assets/app/app/css/app.css` | 全部界面配色与布局 |
| `assets/app/app/assets/icon.png` | 托盘/窗口图标（由 `scripts/restore_assets.ps1` 从分段还原，仓库内不存二进制） |
| `assets/icon/parts/` | 图标 gzip+base64 分段（part_00.txt …） |
| `scripts/build.ps1` | 一键打包封装脚本（先还原图标再安装打包） |
| `scripts/restore_assets.ps1` | 从分段文本还原图标 PNG，还原后与原始哈希一致 |

## 关键实现事实（改代码前先核对）

- 后端脚本纯 ASCII 字面量；输出 JSON 时把非 ASCII 转义为 `\uXXXX`，避免 PowerShell 5.1 GBK/UTF-8 编码不一致导致中文乱码。
- ICS 绑定顺序：先 `DisableSharing` 清空旧绑定 → 上行网卡 `EnableSharing(0)`（公共侧）→ 承载虚拟网卡 `EnableSharing(1)`（私有侧）。
- 适配器按接口 GUID / 描述匹配，不写死中文名；上行网卡取 `0.0.0.0/0` 默认网关所在接口。
- 后端动作与 JSON 字段契约见 `references/install.md`；`status` 的 `Clients` 取 netsh 口径（常为 0），`clients` 动作按 `Get-NetNeighbor` 列在线条目，两者口径不一致（待统一）。
- 默认占位密码 `12345678`，出厂占位，首次使用应提醒用户修改。
- 未在所有无线网卡上完整验证；老网卡/驱动限制可能导致承载网络起不来或私有侧共享被拒。

## 红线

- 不做内网穿透 / 公网隧道 / 热点对外暴露的配置。
- 不在代码、文档或仓库里写死个人凭据、token；默认密码仅为占位。
- 不自动降级系统安全策略；需要免密提权由管理员在系统侧自行配置。
- 删除文件、清理防火墙规则、改动系统网络配置前需向用户确认。
