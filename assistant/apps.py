"""Installed-app discovery and window control (find, focus, switch)."""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import threading
import time
from dataclasses import dataclass

from .config import DATA_DIR

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

CACHE = DATA_DIR / "installed_apps.json"


# ------------------------------------------------------------ installed apps

class InstalledApps:
    """Every launchable app (classic + Microsoft Store), from Windows' own Start list."""

    def __init__(self):
        self.apps: dict[str, str] = {}  # lowercase name -> AppID
        self.display: dict[str, str] = {}  # lowercase name -> display name
        self.ready = threading.Event()
        if CACHE.exists():
            try:
                self._set(json.loads(CACHE.read_text(encoding="utf-8")))
                self.ready.set()
            except (OSError, ValueError):
                pass
        threading.Thread(target=self.refresh, daemon=True).start()

    def _set(self, items: list[dict]) -> None:
        apps, display = {}, {}
        for item in items:
            name, app_id = (item.get("Name") or "").strip(), item.get("AppID") or ""
            if name and app_id and "uninstall" not in name.lower():
                apps[name.lower()] = app_id
                display[name.lower()] = name
        self.apps, self.display = apps, display

    def refresh(self) -> None:
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress"],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            items = json.loads(r.stdout) if r.stdout.strip() else []
            if isinstance(items, dict):
                items = [items]
            self._set(items)
            CACHE.write_text(json.dumps(items), encoding="utf-8")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
        self.ready.set()

    def names(self) -> list[str]:
        return sorted(self.display.values(), key=str.lower)

    def find(self, name: str) -> str | None:
        """Best AppID for a spoken name."""
        import difflib

        key = name.lower().strip()
        if key in self.apps:
            return self.apps[key]
        starts = [n for n in self.apps if n.startswith(key)]
        if starts:
            return self.apps[min(starts, key=len)]
        words = [n for n in self.apps if all(w in n.split() for w in key.split())]
        if words:
            return self.apps[min(words, key=len)]
        close = difflib.get_close_matches(key, self.apps.keys(), n=1, cutoff=0.8)
        return self.apps[close[0]] if close else None

    def has(self, *names: str) -> bool:
        return any(n.lower() in self.apps for n in names)

    @staticmethod
    def launch(app_id: str) -> None:
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"])


INSTALLED: InstalledApps | None = None


def installed() -> InstalledApps:
    global INSTALLED
    if INSTALLED is None:
        INSTALLED = InstalledApps()
    return INSTALLED


# ------------------------------------------------------------------ windows

@dataclass
class Window:
    hwnd: int
    title: str
    pid: int
    process: str  # lowercase exe name, e.g. "chrome.exe"


def _process_name(pid: int) -> str:
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(handle)


def _info(hwnd: int) -> Window:
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return Window(hwnd, buf.value, pid.value, _process_name(pid.value))


def foreground() -> Window | None:
    hwnd = user32.GetForegroundWindow()
    return _info(hwnd) if hwnd else None


def list_windows() -> list[Window]:
    """Visible app windows, front-most first."""
    result: list[Window] = []
    GWL_EXSTYLE, WS_EX_TOOLWINDOW = -20, 0x80

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def callback(hwnd, _):
        if (user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0
                and not user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW
                and not user32.GetWindow(hwnd, 4)):  # GW_OWNER: skip dialogs owned by others
            win = _info(hwnd)
            if win.title not in ("Program Manager", "Windows Input Experience"):
                result.append(win)
        return True

    user32.EnumWindows(callback, 0)
    return result


def windows_of(processes: list[str], title_contains: str = "") -> list[Window]:
    procs = {p.lower() for p in processes}
    return [w for w in list_windows() if w.process in procs
            and (not title_contains or title_contains.lower() in w.title.lower())]


def focus(hwnd: int) -> bool:
    """Bring a window to the front (works around Windows' focus-stealing protection)."""
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    my_thread = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(my_thread, fg_thread, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    finally:
        user32.AttachThreadInput(my_thread, fg_thread, False)
    time.sleep(0.15)
    if user32.GetForegroundWindow() != hwnd:
        # Fallback: a synthetic Alt press lets us take the foreground
        user32.keybd_event(0x12, 0, 0, 0)
        user32.SetForegroundWindow(hwnd)
        user32.keybd_event(0x12, 0, 2, 0)
        time.sleep(0.1)
    return user32.GetForegroundWindow() == hwnd


def find_window(query: str) -> Window | None:
    """A window whose app or title matches what the user said."""
    q = query.lower().strip()
    wins = list_windows()
    for w in wins:  # exe name, e.g. "chrome" -> chrome.exe
        if w.process.removesuffix(".exe") == q.replace(" ", ""):
            return w
    words = q.split()
    for w in wins:
        if all(word in w.title.lower() for word in words):
            return w
    return None
