# 打包 Electron 免安装目录（Windows x64）

## 目录

- 打包前提
- 一键打包
- electron-builder 配置说明
- 产物结构与校验项
- 离线 / 无网络环境
- 修改版本号与产物

## 打包前提

- Node.js（含 npm）；开发机实测 Node v22.23.2、npm 10.9.8。
- 依赖：`electron ^31.7.6`、`electron-builder ^25.1.8`（devDependencies），`qrcode ^1.5.4`（dependencies）。
- 不需要 Python；不依赖系统 Python。

## 一键打包

在 `assets/app/` 下（脚本会先还原图标）：

```powershell
# 先还原图标（仓库内以分段文本存储，二进制不入库）
powershell -ExecutionPolicy Bypass -File scripts\restore_assets.ps1

npm install
npm run build
```

`npm run build` 等价于 `electron-builder --win --dir`，产物输出到 `dist\win-unpacked\`。

也可从仓库根目录运行封装脚本（含还原步骤）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

## electron-builder 配置说明

配置写在 `assets/app/package.json` 的 `build` 段：

| 配置 | 作用 |
|---|---|
| `appId` / `productName` | 应用标识与产物名（`WiFi热点`） |
| `directories.output` | 输出目录 `dist` |
| `files` | 打进 `app.asar` 的文件：`main.js`、`preload.js`、`app/**/*` |
| `extraResources` | `backend/` 原样拷到 `resources/backend/`（不进 asar，便于 PowerShell 脚本独立读取） |
| `win.target` | `dir` 目标、`x64` 架构 |
| `requestedExecutionLevel` | `asInvoker`（不在 exe manifest 强制管理员；非提权由前端提示右键运行） |
| `signAndEditExecutable` | `false`（无代码签名时关闭可执行文件改写） |
| `nsis` | 预留安装包选项；当前默认只出免安装 `dir` 产物 |

## 产物结构与校验项

`dist\win-unpacked\` 必须整体保留：

```
dist/win-unpacked/
├── WiFi热点.exe              # 入口（依赖同目录 resources，不可单独拷贝）
├── resources/
│   ├── app.asar             # 主进程 + 渲染层
│   └── backend/hotspot.ps1 # 后端 PowerShell 脚本
└── （Electron 运行时 dll / 资源）
```

打包后核对：

1. 双击 exe 能开窗，标题「WiFi 热点」，不闪退、不自杀重启。
2. `resources\app.asar` 存在且包含 `main.js`、`preload.js`、`app/`。
3. `resources\backend\hotspot.ps1` 与源码哈希一致，可被 `powershell -File` 调用并返回 JSON。
4. 右键「以管理员身份运行」后，`status` 能读到上行网卡与 ICS 状态。
5. 后端 JSON 无中文乱码（控制台按 UTF-8 解码，脚本已把非 ASCII 转义 `\uXXXX`）。

## 离线 / 无网络环境

- `.npmrc` 已配置国内镜像（npmmirror）：registry、electron、electron-builder-binaries。
- 无网络时可复用同版本参照工程的 `node_modules`（electron 与 electron-builder 版本需一致），拷贝后再执行 `npm run build`；不要混用不同大版本。
- 打包前确认 Electron 二进制缓存完整；若 `electron-builder` 下载未完成，先在有网环境补齐。

## 修改版本号与产物

- 版本号：改 `assets/app/package.json` 的 `version`；`productName` 决定 exe 与窗口名。
- 新增后端脚本/资源：加到 `extraResources`；新增渲染文件：确认落在 `app/**/*` 匹配范围。
- 如需 NSIS 安装包：把 `win.target` 的 `dir` 改为同时输出 `nsis`，`nsis` 段已预留 `oneClick: false`、允许改安装目录。
