/* 悬浮胶囊：显示设备数与流量，点击回主窗，可拖拽 */
const pill = document.getElementById("pill");
const speedEl = document.getElementById("speed");
const countEl = document.getElementById("count");

function formatSpeed(value) {
  if (value < 1024) return Math.round(value) + " B/s";
  if (value < 1024 * 1024) return (value / 1024).toFixed(2) + " K/s";
  return (value / 1024 / 1024).toFixed(2) + " M/s";
}

let prev = null;

async function refresh() {
  try {
    const st = await window.api.run("traffic");
    const tx = st.TxBytes || 0;
    if (prev) {
      const dt = Math.max(0.5, (Date.now() - prev.t) / 1000);
      speedEl.textContent = formatSpeed((tx - prev.tx) / dt);
    }
    prev = { tx, t: Date.now() };
    const cl = await window.api.run("clients");
    countEl.textContent = String((cl.Clients || []).length);
  } catch (e) {}
}

refresh();
setInterval(refresh, 1500);

let dragFrom = null;
let moved = false;
pill.addEventListener("mousedown", (e) => {
  dragFrom = { x: e.screenX, y: e.screenY };
  moved = false;
});
window.addEventListener("mousemove", (e) => {
  if (!dragFrom) return;
  if (Math.abs(e.screenX - dragFrom.x) > 2 || Math.abs(e.screenY - dragFrom.y) > 2) moved = true;
});
pill.addEventListener("mouseup", () => {
  if (!moved) window.api.showMain();
  dragFrom = null;
});
