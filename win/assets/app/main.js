const { app, BrowserWindow, Tray, Menu, ipcMain } = require("electron");
const path = require("path");
const { spawn, execSync } = require("child_process");
const QRCode = require("qrcode");

let mainWin = null;
let floatWin = null;
let tray = null;

const backendDir = app.isPackaged
  ? path.join(process.resourcesPath, "backend")
  : path.join(__dirname, "backend");

function isAdmin() {
  try {
    execSync("net session", { stdio: "ignore" });
    return true;
  } catch (e) {
    return false;
  }
}

function relaunchElevated() {
  const exe = process.execPath;
  spawn("powershell.exe", [
    "-NoProfile",
    "-Command",
    `Start-Process -FilePath '${exe}' -Verb RunAs`,
  ], { windowsHide: true });
  app.quit();
}

function runBackend(action, args) {
  args = args || [];
  return new Promise((resolve) => {
    const ps1 = path.join(backendDir, "hotspot.ps1");
    const child = spawn(
      "powershell.exe",
      ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1, action, ...args],
      { windowsHide: true, encoding: "utf8", env: { ...process.env, PYTHONIOENCODING: "utf-8" } }
    );
    let out = "";
    let err = "";
    child.stdout.on("data", (d) => (out += d));
    child.stderr.on("data", (d) => (err += d));
    child.on("close", () => {
      const text = out.trim();
      try {
        resolve(JSON.parse(text));
      } catch (e) {
        resolve({ Ok: false, Error: (err || text || "parse failed").toString() });
      }
    });
  });
}

function createMainWindow() {
  mainWin = new BrowserWindow({
    width: 355,
    height: 498,
    resizable: false,
    title: "WiFi 热点",
    backgroundColor: "#FFFFFF",
    icon: path.join(__dirname, "app", "assets", "icon.png"),
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  mainWin.setMenuBarVisibility(false);
  mainWin.loadFile(path.join(__dirname, "app", "index.html"));
  mainWin.webContents.on("console-message", (_e, level, message) => console.log("[renderer] " + message));
  mainWin.on("close", (e) => {
    if (!app.isQuitting) {
      e.preventDefault();
      mainWin.hide();
    }
  });
  mainWin.on("closed", () => {
    mainWin = null;
  });
}

function createFloatWindow() {
  if (floatWin) return floatWin;
  floatWin = new BrowserWindow({
    width: 124,
    height: 50,
    frame: false,
    resizable: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    backgroundColor: "#FFFFFF",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  floatWin.setAlwaysOnTop(true, "screen-saver");
  floatWin.loadFile(path.join(__dirname, "app", "float.html"));
  floatWin.on("closed", () => {
    floatWin = null;
  });
  return floatWin;
}

function setupTray() {
  tray = new Tray(path.join(__dirname, "app", "assets", "icon.png"));
  tray.setToolTip("WiFi 热点");
  const menu = Menu.buildFromTemplate([
    { label: "打开主界面", click: () => showMain() },
    { type: "separator" },
    { label: "退出", click: () => { app.isQuitting = true; app.quit(); } },
  ]);
  tray.setContextMenu(menu);
  tray.on("double-click", () => showMain());
}

function showMain() {
  if (!mainWin) createMainWindow();
  mainWin.show();
  mainWin.focus();
}

ipcMain.handle("backend:run", (_e, action, args) => runBackend(action, args || []));
ipcMain.handle("win:float", async (_e, visible, pos) => {
  if (visible) {
    const w = createFloatWindow();
    if (pos) w.setPosition(pos.x, pos.y);
    w.show();
  } else if (floatWin) {
    floatWin.hide();
  }
});
ipcMain.handle("win:main", () => showMain());
ipcMain.handle("win:hide", () => { if (mainWin) mainWin.hide(); });
ipcMain.handle("app:isAdmin", () => isAdmin());
ipcMain.handle("qr:data", async (_e, text) => {
  try {
    return await QRCode.toDataURL(String(text), { width: 280, margin: 2, color: { dark: "#1A1A1A", light: "#FFFFFF" } });
  } catch (e) {
    return null;
  }
});

app.whenReady().then(() => {
  // 不在这里强制提权重启：asInvoker 直接开窗，避免 UAC 未交互时主实例自杀后无窗口。
  // 需要管理员的后端动作（start/stop/dns/block）在执行失败时由前端提示。
  createMainWindow();
  setupTray();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createMainWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
