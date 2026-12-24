/* WiFi 热点主窗渲染逻辑（复刻 PyQt5 界面，后端走 netsh + ICS） */

const DEFAULTS = {
  ssid: "",
  key: "12345678",
  float: false,
  taskbar: true,
  news: true,
  anti_leech: true,
  dns: false,
  fx: 300,
  fy: 120,
};

let cfg = loadConfig();
let running = false;
let busy = false;
let hasAdmin = false;
let pollTimer = null;

function loadConfig() {
  const cfg = Object.assign({}, DEFAULTS);
  try {
    const raw = localStorage.getItem("wifi-hotspot-cfg");
    if (raw) {
      const data = JSON.parse(raw);
      Object.keys(DEFAULTS).forEach((k) => {
        if (data[k] !== undefined && data[k] !== null) cfg[k] = data[k];
      });
    }
  } catch (e) {}
  if (!cfg.ssid) cfg.ssid = defaultSsid();
  return cfg;
}

function saveConfig() {
  localStorage.setItem("wifi-hotspot-cfg", JSON.stringify(cfg));
}

function defaultSsid() {
  const tail = "1A";
  return "WiFi-" + tail;
}

const $ = (id) => document.getElementById(id);

function refreshNames() {
  $("ssidValue").textContent = cfg.ssid;
  $("keyValue").textContent = cfg.key;
}

function setUIState(isRunning, clients) {
  running = isRunning;
  $("bigToggle").classList.toggle("on", isRunning);
  if (isRunning) {
    $("stateLabel").textContent = "安全防护中";
    $("stateLabel").classList.add("on");
    $("hintLabel").textContent = "点击圆标可关闭热点";
    $("statusLabel").textContent = "已开启 · 已连接 " + clients + " 台设备";
  } else {
    $("stateLabel").textContent = "热点未开启";
    $("stateLabel").classList.remove("on");
    $("hintLabel").textContent = "点击上面的圆标开启热点";
    $("statusLabel").textContent = "未开启";
  }
}

async function refreshStatus() {
  if (busy) return;
  try {
    const st = await window.api.run("status");
    hasAdmin = await window.api.isAdmin();
    const clients = st.Clients || 0;
    setUIState(!!st.Running, clients);
    if (!hasAdmin) {
      $("statusLabel").textContent = "未提权 · 需管理员才能开关热点";
    } else if (st.PrivateSharing === false && st.PublicSharing === true) {
      // ICS 私有侧未绑定（网卡能力限制），在状态栏提示
      $("statusLabel").textContent = "已广播 · 私有共享未绑定";
    }
  } catch (e) {
    setUIState(false, 0);
  }
}

function friendlyBackendError(res) {
  const raw = (res.Errors && res.Errors.join("; ")) || res.Error || "";
  const bits = [];
  if (/0x80040201/i.test(raw) || /private ICS/i.test(raw)) bits.push("私有侧共享被系统拒绝（常见于老无线网卡/驱动不支持）");
  if (/arguments|Invoke|ICS init/i.test(raw)) bits.push("未取得管理员权限，或互联网连接共享组件不可用");
  if (/uplink adapter not found/i.test(raw)) bits.push("未检测到可共享上网的上行网卡");
  if (/hosted adapter not found/i.test(raw)) bits.push("未找到无线承载虚拟网卡");
  return bits.length ? bits.join("；") + "\n\n详情：" + raw : raw || "未知错误";
}

async function toggleHotspot() {
  if (busy) return;
  if (!running && !hasAdmin) {
    alert("当前不是管理员，无法开启热点。\n请关闭程序后，右键选择「以管理员身份运行」。");
    return;
  }
  busy = true;
  $("stateLabel").textContent = running ? "正在关闭…" : "正在开启…";
  try {
    if (running) {
      await window.api.run("stop");
    } else {
      const res = await window.api.run("start", [cfg.ssid, cfg.key]);
      if (!res.Ok) {
        alert("开启失败：" + friendlyBackendError(res));
      }
    }
  } catch (e) {
    alert("操作失败：" + e.message);
  }
  busy = false;
  await refreshStatus();
}

/* ---------- 复制 ---------- */
function copyText(text) {
  navigator.clipboard.writeText(text);
}

/* ---------- 弹窗 ---------- */
function showOverlay(id) { $(id).classList.add("show"); }
function hideOverlay(id) { $(id).classList.remove("show"); }

/* ---------- 设置 ---------- */
function openSettings() {
  $("ssidEdit").value = cfg.ssid;
  $("pwdEdit").value = cfg.key;
  $("chkTaskbar").checked = !!cfg.taskbar;
  $("chkFloat").checked = !!cfg.float;
  $("chkNews").checked = !!cfg.news;
  $("swDns").classList.toggle("on", !!cfg.dns);
  $("swLeech").classList.toggle("on", !!cfg.anti_leech);
  $("radioPwd").checked = true;
  loadDisks();
  showOverlay("settingsOverlay");
}

async function loadDisks() {
  const box = $("diskList");
  box.innerHTML = "";
  try {
    const res = await window.api.run("disks");
    (res.Disks || []).forEach((d) => {
      const lab = document.createElement("label");
      lab.className = "check";
      lab.innerHTML = '<input type="checkbox" checked /> ' + d;
      box.appendChild(lab);
    });
  } catch (e) {}
  if (!box.children.length) {
    box.innerHTML = '<div class="sub-label">未检测到磁盘</div>';
  }
}

function switchPage(idx) {
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.classList.toggle("active", Number(b.dataset.page) === idx);
  });
  document.querySelectorAll(".settings-page").forEach((p) => {
    p.classList.toggle("active", Number(p.dataset.page) === idx);
  });
}

async function applySettings() {
  const ssid = $("ssidEdit").value.trim();
  let key = $("pwdEdit").value.trim();
  if (!ssid) { alert("网络名称不能为空"); return; }
  if ($("radioNopwd").checked) {
    alert("当前方案暂不支持无密码模式，请使用密码连接。");
    return;
  }
  if ($("radioPwd").checked) {
    if (key.length < 8) { alert("WiFi 密码至少 8 位"); return; }
  } else {
    key = key || cfg.key;
  }

  const oldSsid = cfg.ssid;
  const oldKey = cfg.key;
  cfg.ssid = ssid;
  cfg.key = key;
  cfg.taskbar = $("chkTaskbar").checked;
  cfg.float = $("chkFloat").checked;
  cfg.news = $("chkNews").checked;
  cfg.anti_leech = $("swLeech").classList.contains("on");

  const dnsNew = $("swDns").classList.contains("on");
  if (dnsNew !== !!cfg.dns) {
    cfg.dns = dnsNew;
    try { await window.api.run("dns", [dnsNew ? "on" : "off"]); }
    catch (e) { alert("DNS 设置失败：" + e.message); }
  }
  saveConfig();
  refreshNames();

  if (running && (ssid !== oldSsid || key !== oldKey)) {
    try {
      await window.api.run("restart", [ssid, key]);
    } catch (e) { alert("热点重启失败：" + e.message); }
  }
  hideOverlay("settingsOverlay");
  applyFloat();
}

/* ---------- 设备列表 ---------- */
async function openClients() {
  showOverlay("clientsOverlay");
  await refreshClients();
}

async function refreshClients() {
  const res = await window.api.run("clients");
  const list = res.Clients || [];
  $("clientsTitle").textContent = list.length ? "已连接 " + list.length + " 台设备" : "暂无设备连接";
  const box = $("clientsList");
  box.innerHTML = "";
  list.forEach((c) => {
    const div = document.createElement("div");
    div.className = "client-item";
    div.textContent = c.Ip + "    " + c.Mac;
    box.appendChild(div);
  });
}

/* ---------- 扫码 ---------- */
function wifiPayload(ssid, key) {
  return "WIFI:T:WPA;S:" + ssid + ";P:" + key + ";;";
}

async function openQr() {
  $("qrName").textContent = "WiFi：" + cfg.ssid;
  $("qrPwd").textContent = "密码：" + cfg.key;
  const box = $("qrBox");
  box.innerHTML = "";
  showOverlay("qrOverlay");
  try {
    const url = await window.api.getQr(wifiPayload(cfg.ssid, cfg.key));
    if (url) {
      const img = document.createElement("img");
      img.src = url;
      box.appendChild(img);
      return;
    }
  } catch (e) {}
  const fallback = document.createElement("div");
  fallback.className = "sub-label";
  fallback.textContent = "二维码生成失败\n可直接看下方名称密码";
  fallback.style.whiteSpace = "pre-line";
  box.appendChild(fallback);
}

/* ---------- 悬浮窗 ---------- */
function applyFloat() {
  window.api.setFloat(!!cfg.float && running, { x: cfg.fx, y: cfg.fy });
}

/* ---------- 事件绑定 ---------- */
$("bigToggle").addEventListener("click", toggleHotspot);
$("copySsid").addEventListener("click", () => copyText(cfg.ssid));
$("copyKey").addEventListener("click", () => copyText(cfg.key));
$("lnkSettings").addEventListener("click", openSettings);
$("lnkQr").addEventListener("click", openQr);
$("lnkClients").addEventListener("click", openClients);
$("trayLink").addEventListener("click", () => { window.api.hideMain(); });

document.querySelectorAll(".nav-btn").forEach((b) => {
  b.addEventListener("click", () => switchPage(Number(b.dataset.page)));
});
$("btnOk").addEventListener("click", applySettings);
$("btnCancel").addEventListener("click", () => hideOverlay("settingsOverlay"));
$("hidePwd").addEventListener("click", () => {
  const ed = $("pwdEdit");
  const show = ed.type === "password";
  ed.type = show ? "text" : "password";
  $("hidePwd").textContent = show ? "显示密码" : "隐藏密码";
});
$("swDns").addEventListener("click", () => $("swDns").classList.toggle("on"));
$("swLeech").addEventListener("click", () => $("swLeech").classList.toggle("on"));
$("copyQr").addEventListener("click", () => copyText(wifiPayload(cfg.ssid, cfg.key)));

// 点击遮罩关闭（设置除外）
["qrOverlay", "clientsOverlay"].forEach((id) => {
  $(id).addEventListener("click", (e) => {
    if (e.target === $(id)) hideOverlay(id);
  });
});

/* ---------- 启动 ---------- */
refreshNames();
refreshStatus();
pollTimer = setInterval(refreshStatus, 2000);
setInterval(refreshClients, 3000);
applyFloat();
