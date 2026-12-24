const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("api", {
  run: (action, args) => ipcRenderer.invoke("backend:run", action, args),
  setFloat: (visible, pos) => ipcRenderer.invoke("win:float", visible, pos),
  showMain: () => ipcRenderer.invoke("win:main"),
  hideMain: () => ipcRenderer.invoke("win:hide"),
  isAdmin: () => ipcRenderer.invoke("app:isAdmin"),
  getQr: (text) => ipcRenderer.invoke("qr:data", text),
});
