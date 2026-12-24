"""热点操作后端：全部走 NetworkManager（nmcli），不依赖 netsh/ICS。"""
import os
import re
import shutil
import subprocess
import time

CON_NAME = "WiFiHotspot"
DNS_SERVERS = "223.5.5.5 119.29.29.29"


class CommandError(Exception):
    pass


def _which(name):
    return shutil.which(name) is not None


class Backend(object):
    def __init__(self, log_func=None):
        self._log_func = log_func
        self._last_traffic = {}

    # ---------- 基础 ----------
    def log(self, text):
        if self._log_func:
            self._log_func(text)

    def _run(self, args, timeout=30):
        cmd = list(args)
        if os.geteuid() != 0:
            if _which("sudo"):
                cmd = ["sudo", "-n"] + cmd
            else:
                raise CommandError("需要管理员权限（请用管理员账号启动）")
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    universal_newlines=True)
            out, err = proc.communicate(timeout=timeout)
            return proc.returncode, out.strip(), err.strip()
        except subprocess.TimeoutExpired:
            proc.kill()
            raise CommandError("命令超时：%s" % " ".join(args))
        except FileNotFoundError:
            raise CommandError("找不到命令：%s" % args[0])

    def nmcli_available(self):
        return _which("nmcli")

    # ---------- 网卡 ----------
    def wireless_devices(self):
        rc, out, err = self._run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device"])
        result = []
        for line in out.splitlines():
            parts = line.split(":")
            if len(parts) >= 3 and parts[1] == "wifi":
                if parts[2] not in ("unavailable", "unmanaged"):
                    result.append(parts[0])
        return result

    def uplink_device(self):
        rc, out, _ = self._run(["ip", "route", "show", "default"])
        line = out.splitlines()[0] if out.splitlines() else ""
        m = re.search(r"default\s+.*\sdev\s+(\S+)", line)
        return m.group(1) if m else None

    def ap_device(self):
        """当前承载热点的那块无线网卡。"""
        rc, out, _ = self._run(["nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active"])
        for line in out.splitlines():
            parts = line.split(":")
            if parts and parts[0] == CON_NAME and len(parts) > 1:
                return parts[1]
        devices = self.wireless_devices()
        return devices[0] if devices else None

    # ---------- 热点开关 ----------
    def _profile_exists(self):
        rc, out, _ = self._run(["nmcli", "-t", "-f", "NAME", "connection", "show"])
        return CON_NAME in [x.strip() for x in out.splitlines()]

    def is_running(self):
        rc, out, _ = self._run(["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"])
        return CON_NAME in [x.strip() for x in out.splitlines()]

    def start(self, ssid, key):
        devices = self.wireless_devices()
        if not devices:
            raise CommandError("没有找到可用的无线网卡（需要支持 AP 模式的无线网卡）")
        iface = devices[0]
        if not self._profile_exists():
            rc, out, err = self._run(["nmcli", "-w", "30", "connection", "add",
                                      "type", "wifi", "ifname", iface,
                                      "con-name", CON_NAME, "ssid", ssid])
            if rc != 0:
                raise CommandError(err or out or "创建热点配置失败")
        rc, out, err = self._run(["nmcli", "connection", "modify", CON_NAME,
                                  "802-11-wireless.ssid", ssid,
                                  "802-11-wireless.mode", "ap",
                                  "802-11-wireless.band", "bg",
                                  "ipv4.method", "shared",
                                  "ipv6.method", "none",
                                  "wifi-sec.key-mgmt", "wpa-psk",
                                  "wifi-sec.psk", key])
        if rc != 0:
            raise CommandError(err or out or "写入热点配置失败")
        rc, out, err = self._run(["nmcli", "-w", "40", "connection", "up", CON_NAME])
        if rc != 0:
            raise CommandError(err or out or "启动热点失败")
        self.log("[HOTSPOT] 已启动 SSID=%s 网卡=%s" % (ssid, iface))
        return iface

    def stop(self):
        rc, out, err = self._run(["nmcli", "connection", "down", CON_NAME])
        self.log("[HOTSPOT] 已关闭")
        return rc == 0 or "not active" in (err + out).lower()

    def restart(self, ssid, key):
        try:
            self.stop()
        except CommandError:
            pass
        time.sleep(1)
        return self.start(ssid, key)

    # ---------- 已连设备 ----------
    def clients(self):
        iface = self.ap_device()
        if not iface:
            return []
        rc, out, _ = self._run(["ip", "neigh", "show", "dev", iface])
        result = []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 3:
                continue
            ip, mac = parts[0], parts[2]
            if not re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
                continue
            if mac in ("00:00:00:00:00:00",):
                continue
            state = parts[-1].upper()
            if state in ("FAILED", "INCOMPLETE"):
                continue
            result.append({"ip": ip, "mac": mac.upper(), "state": state})
        return result

    def block_client(self, ip, block=True):
        if not _which("iptables"):
            raise CommandError("系统没有 iptables，无法单独断网")
        rule_args = ["-s", ip, "-j", "DROP"]
        action = "-I" if block else "-D"
        self._run(["iptables", action, "FORWARD"] + rule_args)
        self._run(["iptables", action, "INPUT"] + rule_args)
        self.log("[CLIENT] %s %s" % ("已断开" if block else "已恢复", ip))

    # ---------- 流量 ----------
    def traffic(self, iface):
        if not iface:
            return 0, 0
        path = "/proc/net/dev"
        try:
            with open(path, "r") as f:
                for line in f:
                    if ":" not in line:
                        continue
                    name, data = line.split(":", 1)
                    if name.strip() != iface:
                        continue
                    fields = data.split()
                    rx = int(fields[0])
                    tx = int(fields[8])
                    prev = self._last_traffic.get(iface)
                    self._last_traffic[iface] = (rx, tx, time.time())
                    if not prev:
                        return 0, 0
                    dt = max(0.5, time.time() - prev[2])
                    return (rx - prev[0]) / dt, (tx - prev[1]) / dt
        except (IOError, OSError, IndexError):
            pass
        return 0, 0

    # ---------- DNS ----------
    def set_dns(self, enabled):
        uplink = self.uplink_device()
        if not uplink:
            raise CommandError("没有检测到有线/无线上网网卡")
        rc, out, _ = self._run(["nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active"])
        conn = None
        for line in out.splitlines():
            parts = line.split(":")
            if len(parts) >= 2 and parts[1] == uplink:
                conn = parts[0]
                break
        if not conn:
            raise CommandError("找不到上网网卡的连接配置")
        if enabled:
            self._run(["nmcli", "connection", "modify", conn,
                       "ipv4.dns", DNS_SERVERS, "ipv4.ignore-auto-dns", "yes"])
        else:
            self._run(["nmcli", "connection", "modify", conn,
                       "ipv4.dns", "", "ipv4.ignore-auto-dns", "no"])
        self._run(["nmcli", "device", "reapply", uplink])
        self.log("[DNS] %s" % ("已启用安全 DNS" if enabled else "已恢复自动 DNS"))


def format_speed(value):
    """字节/秒 -> 人类可读。"""
    if value < 1024:
        return "%d B/s" % int(value)
    if value < 1024 * 1024:
        return "%.2f K/s" % (value / 1024.0)
    return "%.2f M/s" % (value / 1024.0 / 1024.0)
