"""Live system telemetry for the HUD (refreshed in a background thread)."""
import re
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request

import psutil

from . import apps, net


class SystemMonitor:
    def __init__(self, city: str = "", offline_only: bool = False):
        self.city = city
        self.offline_only = offline_only
        self.data: dict = {}
        self._lock = threading.Lock()
        self._last_net = psutil.net_io_counters()
        self._last_t = time.time()
        self._slow_t = 0.0
        self._weather_t = 0.0
        psutil.cpu_percent(percpu=True)
        threading.Thread(target=self._loop, daemon=True).start()
        threading.Thread(target=self._slow_loop, daemon=True).start()

    def snapshot(self) -> dict:
        with self._lock:
            return dict(self.data)

    def _loop(self):
        while True:
            try:
                self._tick()
            except Exception as e:  # noqa: BLE001 - never let the HUD die
                print(f"[sysinfo] {e}")
            time.sleep(1.0)

    def _slow_loop(self):
        """Things that take seconds to read: processes, volume, brightness, Wi-Fi."""
        try:
            import comtypes

            comtypes.CoInitialize()
        except (ImportError, OSError):
            pass
        n = 0
        while True:
            try:
                self._slow(with_brightness=(n % 4 == 0))
            except Exception as e:  # noqa: BLE001
                print(f"[sysinfo] {e}")
            n += 1
            time.sleep(4.0)

    def _tick(self):
        now = time.time()
        d: dict = {}
        cores = psutil.cpu_percent(percpu=True)
        d["cpu"] = round(sum(cores) / max(len(cores), 1), 1)
        d["cores"] = [round(c) for c in cores]
        try:
            freq = psutil.cpu_freq()
            d["cpu_ghz"] = round(freq.current / 1000, 2) if freq else None
        except Exception:  # noqa: BLE001
            d["cpu_ghz"] = None
        vm = psutil.virtual_memory()
        d["ram"] = vm.percent
        d["ram_used"] = round(vm.used / 1e9, 1)
        d["ram_total"] = round(vm.total / 1e9, 1)
        du = psutil.disk_usage("C:\\")
        d["disk"] = du.percent
        d["disk_free"] = round(du.free / 1e9)
        d["disk_total"] = round(du.total / 1e9)
        b = psutil.sensors_battery()
        d["battery"] = round(b.percent) if b else None
        d["plugged"] = bool(b.power_plugged) if b else True
        d["battery_left"] = (b.secsleft if b and b.secsleft not in (psutil.POWER_TIME_UNLIMITED,
                                                                     psutil.POWER_TIME_UNKNOWN) else None)
        io = psutil.net_io_counters()
        dt = max(now - self._last_t, 0.001)
        d["net_down"] = round((io.bytes_recv - self._last_net.bytes_recv) / dt)
        d["net_up"] = round((io.bytes_sent - self._last_net.bytes_sent) / dt)
        self._last_net, self._last_t = io, now
        d["uptime"] = int(now - psutil.boot_time())
        d["time"] = time.strftime("%H:%M:%S")
        d["date"] = time.strftime("%A, %d %B %Y")
        fg = apps.foreground()
        d["fg_process"] = fg.process if fg else ""
        d["fg_title"] = fg.title if fg else ""

        with self._lock:
            self.data.update(d)

        if not self.offline_only and now - self._weather_t > 1800:
            self._weather_t = now
            threading.Thread(target=self._weather, daemon=True).start()

    def _slow(self, with_brightness: bool = True):
        d: dict = {}
        procs = []
        for p in psutil.process_iter(["name", "memory_info"]):
            try:
                cpu = p.cpu_percent(None)
                if p.info["name"] and p.info["name"] not in ("System Idle Process", "System"):
                    procs.append((cpu, p.info["name"], (p.info["memory_info"].rss if p.info["memory_info"] else 0)))
            except psutil.Error:
                continue
        ncpu = psutil.cpu_count() or 1
        procs.sort(reverse=True)
        d["top"] = [{"name": n.removesuffix(".exe"), "cpu": round(c / ncpu, 1), "mem": round(m / 1e6)}
                    for c, n, m in procs[:6]]
        d["proc_count"] = len(procs)
        try:
            from .actions import _get_volume

            d["volume"] = _get_volume()
        except Exception:  # noqa: BLE001
            d["volume"] = None
        if with_brightness:
            try:
                import screen_brightness_control as sbc

                d["brightness"] = sbc.get_brightness()[0]
            except Exception:  # noqa: BLE001
                d["brightness"] = None
        d.update(self._wifi())
        d["online"] = net.is_online()
        d["ip"] = _local_ip()
        d["windows"] = len(apps.list_windows())
        with self._lock:
            self.data.update(d)

    @staticmethod
    def _wifi() -> dict:
        try:
            out = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True,
                                 timeout=5, creationflags=subprocess.CREATE_NO_WINDOW).stdout
        except (OSError, subprocess.TimeoutExpired):
            return {"ssid": None, "signal": None}
        ssid = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
        signal = re.search(r"^\s*Signal\s*:\s*(\d+)%", out, re.M)
        return {"ssid": ssid.group(1).strip() if ssid else None, "signal": int(signal.group(1)) if signal else None}

    def _weather(self):
        if not net.is_online():
            self._weather_t = 0
            return
        try:
            url = "https://wttr.in/" + urllib.parse.quote(self.city) + "?format=%c|%t|%C|%l"
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
            with urllib.request.urlopen(req, timeout=8) as r:
                icon, temp, cond, loc = (r.read().decode("utf-8").strip().split("|") + ["", "", "", ""])[:4]
            with self._lock:
                self.data["weather"] = {"icon": icon.strip(), "temp": temp.strip().replace("+", ""),
                                        "cond": cond.strip(), "loc": loc.split(",")[0].strip()}
        except Exception:  # noqa: BLE001
            self._weather_t = time.time() - 1500  # retry in ~5 minutes


def _local_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return None
