# wifi-hotspot-win-skill

Windows 10 上的 WiFi 热点桌面工具技能包：把有线网络一键共享成 WiFi 热点，附带运行、打包、卸载与排障说明。

- 技术栈：Electron 31 + Node（前端），PowerShell 后端（`netsh` 承载网络 + ICS 互联网连接共享）
- 目标系统：Windows 10 x64
- 版本：1.0.0

## 目录结构

```
wifi-hotspot-win-skill/
├── SKILL.md                    # 技能入口：触发条件、流程与关键事实
├── README.md
├── LICENSE
├── references/
│   ├── install.md              # 运行、提权、后端动作与字段契约
│   ├── packaging.md            # Electron/electron-builder 打包方式、产物结构与校验项
│   ├── uninstall.md           # 卸载与残留检查清单
│   └── troubleshooting.md     # 报错现象对照处理（含手机连上但上不了网）
├── scripts/
│   ├── build.ps1               # 一键打包封装脚本（先还原图标）
│   └── restore_assets.ps1      # 从 gzip+base64 分段还原图标 PNG
└── assets/
    ├── icon/parts/             # 图标 gzip+base64 分段（part_00.txt …）
    └── app/                    # Electron 工程源码
        ├── main.js / preload.js / package.json / .npmrc
        ├── backend/hotspot.ps1
        └── app/                # 渲染层 html / css / js / 图标
```

## 快速开始

克隆后先还原图标（仓库内图标以分段文本存储，二进制不直接入库）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\restore_assets.ps1
```

开发态运行（需 Node.js）：

```powershell
cd assets/app
npm install
npm start
```

打包免安装目录：

```powershell
npm run build        # 等价 electron-builder --win --dir，产出 dist\win-unpacked\
```

或一键脚本：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

> 免安装目录 `dist\win-unpacked\` 必须整个保留，不能只拷贝里面的 exe。开关热点需右键「以管理员身份运行」。

## 前置条件

- Windows 10 x64；开关热点、绑定 ICS、改防火墙规则需要管理员权限。
- 无线网卡驱动支持承载网络（SoftAP）：`netsh wlan show drivers` 中「支持的承载网络」为「是」。
- 上行网卡已有可访问互联网的连接（脚本按默认网关自动选上行）。
- 打包需 Node.js + npm；本机不依赖 Python。

## 已知限制

- 老 Ralink/802.11n 网卡可能不支持承载网络，或私有侧 ICS 被系统拒绝（`0x80040201`）。
- `status` 的设备计数取 netsh 口径（常为 0），设备弹窗按邻居表列在线条目，两者口径待统一。
- 预留的「主人确认连接 / 无密码 / 校园网模式 / 隐藏 WiFi / 恶意链接拦截」为禁用态，尚未实现。
- 默认密码 `12345678` 为出厂占位，首次使用应立即修改。

## License

MIT，见 [LICENSE](LICENSE)。
