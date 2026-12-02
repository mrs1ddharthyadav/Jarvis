"""Everything the assistant can do on the PC.

Each action is registered once and shared by both brains: the offline matcher
calls them directly and Claude sees them as tools. To add a skill, write a
function and decorate it with @action.
"""
import ctypes
import datetime as dt
import difflib
import os
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import net


@dataclass
class Action:
    name: str
    description: str
    func: Callable[..., str]
    params: dict = field(default_factory=dict)
    required: list = field(default_factory=list)
    dangerous: bool = False  # ask the user to confirm first
    online: bool = False  # needs internet


REGISTRY: dict[str, Action] = {}
_settings: dict = {"apps": {}, "city": "", "alert": print}


def action(name, description, params=None, required=None, dangerous=False, online=False):
    def deco(fn):
        REGISTRY[name] = Action(name, description, fn, params or {}, required or [], dangerous, online)
        return fn

    return deco


def configure(cfg: dict, alert: Callable[[str], None]) -> None:
    _settings["apps"] = {k.lower(): v for k, v in cfg.get("apps", {}).items()}
    _settings["city"] = cfg.get("weather", {}).get("city", "")
    _settings["alert"] = alert
    _settings["offline_only"] = cfg.get("assistant", {}).get("mode") == "offline"


def tool_schemas() -> list[dict]:
    """Action registry in Claude tool format."""
    return [
        {
            "name": a.name,
            "description": a.description,
            "input_schema": {
                "type": "object",
                "properties": a.params,
                "required": a.required,
                "additionalProperties": False,
            },
        }
        for a in REGISTRY.values()
    ]


def execute(name: str, args: dict, confirm: Callable[[str], bool]) -> tuple[str, bool]:
    """Run an action. Returns (result_text, is_error)."""
    act = REGISTRY.get(name)
    if act is None:
        return f"Unknown action {name}.", True
    if act.online and _settings.get("offline_only"):
        return "That needs the internet, and I'm set to offline mode.", True
    if act.online and not net.is_online():
        return "That needs an internet connection, and I'm offline right now.", True
    needs_ok = act.dangerous or (name == "bluetooth" and args.get("state") == "off")
    if needs_ok and not confirm(_confirm_question(name, args)):
        return "Cancelled. The user said no.", False
    try:
        import comtypes

        comtypes.CoInitialize()  # actions may run on a worker thread (GUI mode)
    except (ImportError, OSError):
        pass
    try:
        import inspect

        if "confirm" in inspect.signature(act.func).parameters:
            args = {**args, "confirm": confirm}
        return act.func(**args), False
    except Exception as e:  # noqa: BLE001
        return f"That failed: {e}", True


def _confirm_question(name: str, args: dict) -> str:
    return {
        "shutdown": "Shut down the computer?",
        "restart": "Restart the computer?",
        "sleep": "Put the computer to sleep?",
        "empty_recycle_bin": "Permanently delete everything in the Recycle Bin?",
        "restart_wifi_adapter": "Restart the Wi-Fi adapter? You'll be offline for a few seconds.",
        "fix_internet": "Reset your network connection? It may drop for a moment.",
        "clean_temp_files": "Delete temporary files?",
        "kill_not_responding": "Force-close all frozen apps? Unsaved work in them will be lost.",
        "restart_explorer": "Restart Windows Explorer? The taskbar will disappear for a second.",
        "restart_audio": "Restart the audio service? Sound will stop for a moment.",
        "bluetooth": "Turning off Bluetooth will disconnect your Bluetooth headset and its microphone. Continue?",
    }.get(name, f"Are you sure you want to {name.replace('_', ' ')}?")


# --------------------------------------------------------------------- apps

BUILTIN_APPS = {
    "notepad": "notepad", "calculator": "calc", "calc": "calc", "paint": "mspaint",
    "command prompt": "cmd", "cmd": "cmd", "terminal": "wt", "powershell": "powershell",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "task manager": "taskmgr", "settings": "ms-settings:", "control panel": "control",
    "chrome": "chrome", "google chrome": "chrome", "edge": "msedge", "microsoft edge": "msedge",
    "firefox": "firefox", "brave": "brave", "word": "winword", "excel": "excel",
    "powerpoint": "powerpnt", "outlook": "outlook", "vs code": "code", "visual studio code": "code",
    "spotify": "spotify:", "camera": "microsoft.windows.camera:", "store": "ms-windows-store:",
    "microsoft store": "ms-windows-store:", "snipping tool": "snippingtool", "clock": "ms-clock:",
    "alarms": "ms-clock:", "calendar": "outlookcal:", "mail": "outlookmail:", "photos": "ms-photos:",
    "whatsapp": "whatsapp:", "maps": "bingmaps:",
}

# Spoken name -> process image name, for closing apps
PROCESS_NAMES = {
    "chrome": "chrome.exe", "google chrome": "chrome.exe", "edge": "msedge.exe",
    "microsoft edge": "msedge.exe", "firefox": "firefox.exe", "notepad": "notepad.exe",
    "calculator": "CalculatorApp.exe", "paint": "mspaint.exe", "word": "WINWORD.EXE",
    "excel": "EXCEL.EXE", "powerpoint": "POWERPNT.EXE", "vs code": "Code.exe",
    "visual studio code": "Code.exe", "spotify": "Spotify.exe", "task manager": "Taskmgr.exe",
    "whatsapp": "WhatsApp.exe", "outlook": "OUTLOOK.EXE", "brave": "brave.exe",
}

PROTECTED_PROCESSES = {
    "system", "svchost.exe", "csrss.exe", "winlogon.exe", "lsass.exe", "services.exe",
    "smss.exe", "wininit.exe", "dwm.exe", "explorer.exe", "python.exe", "pythonw.exe",
}

_shortcut_cache: dict[str, Path] | None = None


def _start_menu_shortcuts() -> dict[str, Path]:
    global _shortcut_cache
    if _shortcut_cache is None:
        _shortcut_cache = {}
        roots = [
            Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
            Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        ]
        for root in roots:
            if root.exists():
                for lnk in root.rglob("*.lnk"):
                    name = lnk.stem.lower()
                    if "uninstall" not in name:
                        _shortcut_cache.setdefault(name, lnk)
    return _shortcut_cache


def find_app(name: str) -> str | None:
    """Resolve a spoken app name to something we can launch, or None."""
    key = name.lower().strip()
    if key in _settings["apps"]:
        return _settings["apps"][key]
    if key in BUILTIN_APPS:
        return BUILTIN_APPS[key]
    shortcuts = _start_menu_shortcuts()
    if key in shortcuts:
        return str(shortcuts[key])
    starts = [n for n in shortcuts if n.startswith(key)]
    if starts:
        return str(shortcuts[min(starts, key=len)])
    close = difflib.get_close_matches(key, shortcuts.keys(), n=1, cutoff=0.75)
    if close:
        return str(shortcuts[close[0]])
    if shutil.which(key):
        return key
    return None


def _launch(target: str) -> None:
    if target.endswith(":") or "://" in target or os.path.exists(target):
        os.startfile(target)
        return
    found = shutil.which(target)
    if found:
        os.startfile(found)
    else:
        os.startfile(target)  # lets Windows resolve App Paths (chrome, winword, ...)


@action("open_app", "Open an application on the PC by name, e.g. 'chrome', 'notepad', 'spotify'.",
        {"name": {"type": "string", "description": "The app name as the user said it."}}, ["name"])
def open_app(name: str) -> str:
    from . import apps

    key = name.lower().strip()
    target = _settings["apps"].get(key) or BUILTIN_APPS.get(key)
    if not target:
        app_id = apps.installed().find(key)  # every installed app, including Store apps
        if app_id:
            apps.InstalledApps.launch(app_id)
            return f"Opening {name}."
    target = target or find_app(name) or name
    try:
        _launch(target)
    except OSError:
        return f"I couldn't find an app called {name}."
    return f"Opening {name}."


# ------------------------------------------------- any-app control & windows

@action("switch_to", "Bring an open app or window to the front, e.g. 'chrome', 'word', or words from its title.",
        {"name": {"type": "string"}}, ["name"])
def switch_to(name: str) -> str:
    from . import apps

    win = apps.find_window(name)
    if win is None:
        app_alias = {"word": "winword", "powerpoint": "powerpnt", "vs code": "code", "edge": "msedge",
                     "file explorer": "explorer", "teams": "ms-teams"}.get(name.lower().strip())
        win = apps.find_window(app_alias) if app_alias else None
    if win is None:
        return f"{name} isn't open."
    apps.focus(win.hwnd)
    return f"Switched to {win.title[:60]}."


@action("list_windows", "List the app windows that are currently open.")
def list_windows() -> str:
    from . import apps

    wins = apps.list_windows()
    if not wins:
        return "No windows are open."
    titles = [w.title.split(" - ")[-1][:40] for w in wins[:10]]
    return f"You have {len(wins)} windows open: " + ", ".join(titles) + "."


@action("click", "Click a button, menu, tab or link by its visible name in the window that's in front. "
        "Works in any app. Call list_clickable first if you don't know the exact name.",
        {"name": {"type": "string"}}, ["name"])
def click(name: str) -> str:
    from . import uia

    hit = uia.click(name)
    return f"Clicked {hit}." if hit else f"I couldn't find {name} in this window."


@action("list_clickable", "List the buttons, menus, tabs and links that can be clicked in the window that's in front.")
def list_clickable() -> str:
    from . import uia

    names = uia.list_clickable()
    if not names:
        return "I can't see any buttons in this window."
    return "I can click: " + ", ".join(names[:25]) + "."


@action("installed_apps", "List or search the apps installed on this PC.",
        {"search": {"type": "string", "description": "optional filter"}})
def installed_apps(search: str = "") -> str:
    from . import apps

    names = apps.installed().names()
    if search:
        names = [n for n in names if search.lower() in n.lower()]
        return (f"Found: {', '.join(names[:15])}." if names else f"No installed app matches {search}.")
    return f"You have {len(names)} apps installed, including " + ", ".join(names[:15]) + "."


@action("close_app", "Close a running application by name (asks it to close politely, so unsaved work prompts appear).",
        {"name": {"type": "string"}}, ["name"])
def close_app(name: str) -> str:
    import psutil

    key = name.lower().strip()
    image = PROCESS_NAMES.get(key)
    if image is None:
        compact = key.replace(" ", "")
        for p in psutil.process_iter(["name"]):
            pname = (p.info["name"] or "").lower()
            if pname.removesuffix(".exe") == compact or pname.startswith(compact):
                image = p.info["name"]
                break
    if image is None:
        return f"{name} doesn't seem to be running."
    if image.lower() in PROTECTED_PROCESSES:
        return f"I won't close {image}, it's part of Windows."
    result = subprocess.run(["taskkill", "/IM", image], capture_output=True, text=True)
    if result.returncode != 0:
        return f"{name} doesn't seem to be running."
    return f"Closing {name}."


# ------------------------------------------------------------ folders/settings

def _known_folder(name: str) -> Path | None:
    name = name.lower().strip().removesuffix(" folder")
    aliases = {"download": "Downloads", "downloads": "Downloads", "documents": "Documents",
               "document": "Documents", "desktop": "Desktop", "pictures": "Pictures",
               "photos folder": "Pictures", "music": "Music", "videos": "Videos", "home": ""}
    if name not in aliases:
        return None
    home = Path.home()
    for base in (home, home / "OneDrive"):
        p = base / aliases[name]
        if p.exists():
            return p
    return None


@action("open_folder", "Open a common folder: downloads, documents, desktop, pictures, music, videos, home.",
        {"name": {"type": "string"}}, ["name"])
def open_folder(name: str) -> str:
    path = _known_folder(name)
    if path is None:
        p = Path(os.path.expandvars(name)).expanduser()
        if not p.exists():
            return f"I couldn't find the {name} folder."
        path = p
    os.startfile(path)
    return f"Opening {path.name or 'your home folder'}."


SETTINGS_PAGES = {
    "wifi": "network-wifi", "wi-fi": "network-wifi", "network": "network", "bluetooth": "bluetooth",
    "display": "display", "sound": "sound", "battery": "batterysaver", "power": "powersleep",
    "update": "windowsupdate", "windows update": "windowsupdate", "apps": "appsfeatures",
    "privacy": "privacy", "notifications": "notifications", "wallpaper": "personalization-background",
    "personalization": "personalization", "storage": "storagesense", "mouse": "mousetouchpad",
    "keyboard": "keyboard", "date": "dateandtime", "time": "dateandtime", "language": "regionlanguage",
}


@action("open_settings", "Open a Windows Settings page, e.g. wifi, bluetooth, display, sound, battery, update, apps, privacy.",
        {"page": {"type": "string", "enum": sorted(set(SETTINGS_PAGES))}}, ["page"])
def open_settings(page: str) -> str:
    os.startfile(f"ms-settings:{SETTINGS_PAGES.get(page.lower(), '')}")
    return f"Opening {page} settings."


# ------------------------------------------------------------------- audio

def _endpoint_volume():
    from pycaw.pycaw import AudioUtilities

    speakers = AudioUtilities.GetSpeakers()
    ev = getattr(speakers, "EndpointVolume", None)  # newer pycaw
    if ev is not None:
        return ev
    from ctypes import POINTER, cast

    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume

    iface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(iface, POINTER(IAudioEndpointVolume))


def _get_volume() -> int:
    return round(_endpoint_volume().GetMasterVolumeLevelScalar() * 100)


@action("set_volume", "Set the system volume to an exact percentage.",
        {"level": {"type": "integer", "minimum": 0, "maximum": 100}}, ["level"])
def set_volume(level: int) -> str:
    level = max(0, min(100, int(level)))
    ev = _endpoint_volume()
    ev.SetMute(0, None)
    ev.SetMasterVolumeLevelScalar(level / 100, None)
    return f"Volume set to {level} percent."


@action("change_volume", "Raise or lower the volume by some percentage points (negative to lower).",
        {"amount": {"type": "integer", "minimum": -100, "maximum": 100}}, ["amount"])
def change_volume(amount: int) -> str:
    return set_volume(_get_volume() + int(amount))


@action("mute", "Mute or unmute the system sound.", {"on": {"type": "boolean"}}, ["on"])
def mute(on: bool) -> str:
    _endpoint_volume().SetMute(1 if on else 0, None)
    return "Muted." if on else "Unmuted."


VK = {"play_pause": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}


def _press_key(vk: int) -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0, 0, 0)
    user32.keybd_event(vk, 0, 2, 0)  # KEYEVENTF_KEYUP


@action("media", "Control whatever music or video is playing.",
        {"command": {"type": "string", "enum": list(VK)}}, ["command"])
def media(command: str) -> str:
    _press_key(VK[command])
    return {"play_pause": "Done.", "next": "Next track.", "previous": "Previous track.", "stop": "Stopped."}[command]


# --------------------------------------------------------------- display

@action("set_brightness", "Set the screen brightness percentage (works on laptop screens).",
        {"level": {"type": "integer", "minimum": 0, "maximum": 100}}, ["level"])
def set_brightness(level: int) -> str:
    import screen_brightness_control as sbc

    level = max(0, min(100, int(level)))
    sbc.set_brightness(level)
    return f"Brightness set to {level} percent."


@action("change_brightness", "Raise or lower screen brightness by some percentage points (negative to lower).",
        {"amount": {"type": "integer", "minimum": -100, "maximum": 100}}, ["amount"])
def change_brightness(amount: int) -> str:
    import screen_brightness_control as sbc

    current = sbc.get_brightness()[0]
    return set_brightness(current + int(amount))


@action("screenshot", "Take a screenshot and save it to Pictures\\Screenshots.")
def screenshot() -> str:
    from PIL import ImageGrab

    folder = (_known_folder("pictures") or Path.home()) / "Screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"assistant_{dt.datetime.now():%Y%m%d_%H%M%S}.png"
    ImageGrab.grab(all_screens=True).save(path)
    return "Screenshot saved in your Screenshots folder."


# ------------------------------------------------------------------ power

@action("lock", "Lock the PC.")
def lock() -> str:
    ctypes.windll.user32.LockWorkStation()
    return "Locking."


@action("sleep", "Put the PC to sleep.", dangerous=True)
def sleep() -> str:
    threading.Timer(2, lambda: ctypes.windll.powrprof.SetSuspendState(0, 0, 0)).start()
    return "Going to sleep."


@action("shutdown", "Shut down the PC (after a 15 second delay that can be cancelled).", dangerous=True)
def shutdown() -> str:
    subprocess.run(["shutdown", "/s", "/t", "15"], check=True)
    return "Shutting down in 15 seconds. Say cancel shutdown to stop it."


@action("restart", "Restart the PC (after a 15 second delay that can be cancelled).", dangerous=True)
def restart() -> str:
    subprocess.run(["shutdown", "/r", "/t", "15"], check=True)
    return "Restarting in 15 seconds. Say cancel shutdown to stop it."


@action("cancel_shutdown", "Cancel a pending shutdown or restart.")
def cancel_shutdown() -> str:
    r = subprocess.run(["shutdown", "/a"], capture_output=True)
    return "Shutdown cancelled." if r.returncode == 0 else "There's no shutdown to cancel."


# ------------------------------------------------------------------- info

@action("get_time", "Get the current local time.")
def get_time() -> str:
    return f"It's {dt.datetime.now():%I:%M %p}.".replace(" 0", " ")


@action("get_date", "Get today's date and weekday.")
def get_date() -> str:
    now = dt.datetime.now()
    return f"Today is {now:%A}, {now.day} {now:%B %Y}."


@action("system_status", "Report battery, CPU and memory usage.")
def system_status() -> str:
    import psutil

    parts = []
    battery = psutil.sensors_battery()
    if battery:
        plug = "charging" if battery.power_plugged else "on battery"
        parts.append(f"battery is at {round(battery.percent)} percent, {plug}")
    parts.append(f"CPU is at {round(psutil.cpu_percent(interval=0.4))} percent")
    parts.append(f"memory use is {round(psutil.virtual_memory().percent)} percent")
    text = ", ".join(parts)
    return text[0].upper() + text[1:] + "."


@action("battery", "Report the battery level.")
def battery() -> str:
    import psutil

    b = psutil.sensors_battery()
    if not b:
        return "This PC doesn't report a battery."
    return f"Battery is at {round(b.percent)} percent{', charging' if b.power_plugged else ''}."


# -------------------------------------------------------------------- web

@action("web_search", "Search Google in the browser.", {"query": {"type": "string"}}, ["query"], online=True)
def web_search(query: str) -> str:
    webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote_plus(query))
    return f"Searching for {query}."


@action("youtube", "Search YouTube for a song or video and open the results.",
        {"query": {"type": "string"}}, ["query"], online=True)
def youtube(query: str) -> str:
    webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query))
    return f"Here's {query} on YouTube."


@action("open_website", "Open a website, e.g. 'github.com' or 'youtube'.",
        {"site": {"type": "string"}}, ["site"], online=True)
def open_website(site: str) -> str:
    site = site.strip().lower().replace(" dot ", ".").replace(" ", "")
    if "." not in site:
        site += ".com"
    url = site if site.startswith(("http://", "https://")) else "https://" + site
    webbrowser.open(url)
    return f"Opening {site}."


@action("weather", "Get the current weather. Leave city empty for the user's location.",
        {"city": {"type": "string"}}, online=True)
def weather(city: str = "") -> str:
    city = city or _settings["city"]
    url = "https://wttr.in/" + urllib.parse.quote(city) + "?format=%l:+%C,+%t,+feels+like+%f,+humidity+%h"
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        text = resp.read().decode("utf-8").strip()
    return text.replace("+", "").replace("°C", " degrees")


# ------------------------------------------------------------- productivity

@action("set_timer", "Start a countdown timer that announces when it finishes.",
        {"seconds": {"type": "integer", "minimum": 1}, "label": {"type": "string"}}, ["seconds"])
def set_timer(seconds: int, label: str = "") -> str:
    seconds = int(seconds)

    def done():
        try:
            import winsound

            for _ in range(3):
                winsound.Beep(1000, 250)
                time.sleep(0.15)
        except RuntimeError:
            pass
        _settings["alert"](f"Time's up{': ' + label if label else ''}!")

    threading.Timer(seconds, done).start()
    return f"Timer set for {_human_duration(seconds)}."


def _human_duration(seconds: int) -> str:
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    parts = [f"{v} {u}{'s' if v != 1 else ''}" for v, u in ((h, "hour"), (m, "minute"), (s, "second")) if v]
    return " and ".join(parts) or "0 seconds"


@action("take_note", "Save a note to the user's notes file (Documents\\assistant_notes.txt).",
        {"text": {"type": "string"}}, ["text"])
def take_note(text: str) -> str:
    path = (_known_folder("documents") or Path.home()) / "assistant_notes.txt"
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{dt.datetime.now():%Y-%m-%d %H:%M}] {text}\n")
    return "Noted."


@action("read_notes", "Read back the user's most recent saved notes.")
def read_notes() -> str:
    path = (_known_folder("documents") or Path.home()) / "assistant_notes.txt"
    if not path.exists():
        return "You don't have any notes yet."
    lines = path.read_text(encoding="utf-8").strip().splitlines()[-5:]
    return "Your latest notes: " + ". ".join(line.split("] ", 1)[-1] for line in lines)


@action("type_text", "Type text into whatever window is focused, as if on the keyboard.",
        {"text": {"type": "string"}}, ["text"])
def type_text(text: str) -> str:
    import keyboard

    time.sleep(0.3)
    keyboard.write(text, delay=0.01)
    return "Typed it."


# ------------------------------------------------- windows & keyboard shortcuts

SHORTCUTS = {
    # windows
    "show_desktop": ("windows+d", "Showing the desktop."),
    "minimize_window": ("windows+down", "Minimized."),
    "maximize_window": ("windows+up", "Maximized."),
    "snap_left": ("windows+left", "Snapped left."),
    "snap_right": ("windows+right", "Snapped right."),
    "switch_window": ("alt+tab", "Switched."),
    "close_window": ("alt+f4", "Closed the window."),
    "task_view": ("windows+tab", "Here are your windows."),
    "new_window": ("ctrl+n", "New window."),
    "full_screen": ("f11", "Toggled full screen."),
    # editing
    "copy": ("ctrl+c", "Copied."),
    "paste": ("ctrl+v", "Pasted."),
    "cut": ("ctrl+x", "Cut."),
    "undo": ("ctrl+z", "Undone."),
    "redo": ("ctrl+y", "Redone."),
    "select_all": ("ctrl+a", "Selected everything."),
    "save": ("ctrl+s", "Saved."),
    "find_on_page": ("ctrl+f", "Find is open."),
    "print": ("ctrl+p", "Opening print."),
    "enter": ("enter", "Done."),
    "escape": ("esc", "Done."),
    "space": ("space", "Done."),
    "backspace": ("backspace", "Done."),
    "delete": ("delete", "Deleted."),
    # browser
    "new_tab": ("ctrl+t", "New tab."),
    "close_tab": ("ctrl+w", "Closed the tab."),
    "reopen_tab": ("ctrl+shift+t", "Reopened the tab."),
    "next_tab": ("ctrl+tab", "Next tab."),
    "previous_tab": ("ctrl+shift+tab", "Previous tab."),
    "refresh": ("f5", "Refreshed."),
    "back": ("alt+left", "Going back."),
    "forward": ("alt+right", "Going forward."),
    "zoom_in": ("ctrl+=", "Zoomed in."),
    "zoom_out": ("ctrl+-", "Zoomed out."),
    "reset_zoom": ("ctrl+0", "Zoom reset."),
    # windows features
    "start_menu": ("windows", "Start menu."),
    "windows_search": ("windows+s", "Search is open."),
    "notifications": ("windows+n", "Here are your notifications."),
    "quick_settings": ("windows+a", "Quick settings."),
    "emoji_panel": ("windows+.", "Emoji panel."),
    "clipboard_history": ("windows+v", "Clipboard history."),
    "screen_snip": ("windows+shift+s", "Select an area to snip."),
    "project_screen": ("windows+p", "Display options."),
    "voice_typing": ("windows+h", "Windows voice typing."),
}


@action("shortcut", "Press a keyboard shortcut in the focused window: window control (minimize, maximize, "
        "snap, switch, close), editing (copy, paste, undo, save), browser tabs and navigation, and "
        "Windows panels.", {"name": {"type": "string", "enum": list(SHORTCUTS)}}, ["name"])
def shortcut(name: str) -> str:
    import keyboard

    keys, reply = SHORTCUTS[name]
    time.sleep(0.15)
    keyboard.send(keys)
    return reply


@action("scroll", "Scroll the window under the mouse.",
        {"direction": {"type": "string", "enum": ["up", "down", "top", "bottom"]},
         "amount": {"type": "integer", "minimum": 1, "maximum": 20, "description": "notches, default 5"}},
        ["direction"])
def scroll(direction: str, amount: int = 5) -> str:
    if direction in ("top", "bottom"):
        import keyboard

        keyboard.send("ctrl+home" if direction == "top" else "ctrl+end")
        return f"Went to the {direction}."
    delta = 120 * int(amount) * (1 if direction == "up" else -1)
    ctypes.windll.user32.mouse_event(0x0800, 0, 0, delta, 0)  # MOUSEEVENTF_WHEEL
    return "Scrolled."


@action("press_keys", "Press any key combination, e.g. 'ctrl+shift+esc' or 'alt+f4'. Prefer the shortcut tool when it fits.",
        {"keys": {"type": "string"}}, ["keys"])
def press_keys(keys: str) -> str:
    import keyboard

    time.sleep(0.15)
    keyboard.send(keys.lower().replace(" plus ", "+").replace("win+", "windows+"))
    return "Done."


# --------------------------------------------------------- clipboard & reading

def _clipboard_text() -> str:
    import re

    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, encoding="utf-8", timeout=10)
    text = (r.stdout or "").strip()
    # Never read out (or send to the online brain) things that look like keys or passwords.
    return re.sub(r"\b(?:sk|pk|rk|ghp|gho|xox[bp]|AKIA)[-_A-Za-z0-9]{16,}|\b[A-Za-z0-9_\-]{40,}\b",
                  "[hidden secret]", text)


@action("read_clipboard", "Read out the text currently on the clipboard.")
def read_clipboard() -> str:
    text = _clipboard_text()
    return text[:600] if text else "Your clipboard is empty."


@action("read_selection", "Read out the text the user has selected in the focused window.")
def read_selection() -> str:
    import keyboard

    keyboard.send("ctrl+c")
    time.sleep(0.4)
    text = _clipboard_text()
    return text[:600] if text else "I couldn't find any selected text."


# --------------------------------------------------------- wifi / bluetooth

_RADIO_SCRIPT = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($task, $type) {
  $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($task)); $t.Wait(-1) | Out-Null; $t.Result }
[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Radios.RadioState,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
$radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
$radio = $radios | Where-Object { $_.Kind -eq '__KIND__' } | Select-Object -First 1
if (-not $radio) { Write-Output 'MISSING'; exit }
if ('__STATE__' -ne '') {
  Await ($radio.SetStateAsync('__STATE__')) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null }
Write-Output $radio.State
"""


def _radio(kind: str, state: str = "") -> str:
    import base64

    script = _RADIO_SCRIPT.replace("__KIND__", kind).replace("__STATE__", state)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                       capture_output=True, text=True, timeout=30)
    return (r.stdout or "").strip().splitlines()[-1] if r.stdout.strip() else "ERROR"


@action("wifi", "Turn Wi-Fi on or off, or check its state.",
        {"state": {"type": "string", "enum": ["on", "off", "status"]}}, ["state"])
def wifi(state: str) -> str:
    result = _radio("WiFi", "" if state == "status" else state.capitalize())
    if result in ("MISSING", "ERROR"):
        return "I couldn't control Wi-Fi on this PC."
    return f"Wi-Fi is {result.lower()}."


@action("bluetooth", "Turn Bluetooth on or off, or check its state. Turning it off disconnects Bluetooth headsets.",
        {"state": {"type": "string", "enum": ["on", "off", "status"]}}, ["state"])
def bluetooth(state: str) -> str:
    result = _radio("Bluetooth", "" if state == "status" else state.capitalize())
    if result in ("MISSING", "ERROR"):
        return "I couldn't control Bluetooth on this PC."
    return f"Bluetooth is {result.lower()}."


# ------------------------------------------------------------- appearance

@action("dark_mode", "Switch Windows between dark mode and light mode.", {"on": {"type": "boolean"}}, ["on"])
def dark_mode(on: bool) -> str:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 0 if on else 1)
    # Tell open apps the theme changed
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "ImmersiveColorSet", 2, 3000, None)
    return "Dark mode on." if on else "Light mode on."


# ------------------------------------------------------------- recycle bin

@action("empty_recycle_bin", "Permanently delete everything in the Recycle Bin.", dangerous=True)
def empty_recycle_bin() -> str:
    result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)  # no confirm/progress/sound
    if result != 0:
        return "The Recycle Bin is already empty."
    return "Recycle Bin emptied."


@action("open_recycle_bin", "Open the Recycle Bin.")
def open_recycle_bin() -> str:
    os.startfile("shell:RecycleBinFolder")
    return "Opening the Recycle Bin."


# ------------------------------------------------------------------- files

def _search_roots() -> list[Path]:
    roots = [_known_folder(n) for n in ("desktop", "documents", "downloads", "pictures", "music", "videos")]
    return [r for r in dict.fromkeys(roots) if r]


@action("find_file", "Find a file by name in the user's Desktop, Documents, Downloads, Pictures, Music and "
        "Videos folders, and open the best match.", {"name": {"type": "string"}}, ["name"])
def find_file(name: str) -> str:
    words = [w for w in name.lower().replace(".", " ").split() if w not in ("file", "the", "my", "a")]
    if not words:
        return "Which file should I look for?"
    matches: list[Path] = []
    scanned = 0
    for root in _search_roots():
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "node_modules", "$"))]
            for fn in filenames:
                scanned += 1
                low = fn.lower()
                if all(w in low for w in words):
                    matches.append(Path(dirpath) / fn)
            if scanned > 60000:
                break
    if not matches:
        return f"I couldn't find a file called {name}."
    best = max(matches, key=lambda p: p.stat().st_mtime)
    os.startfile(best)
    extra = f" I found {len(matches)} matches and opened the newest." if len(matches) > 1 else ""
    return f"Opening {best.name}.{extra}"


@action("open_latest_download", "Open the most recently downloaded file.")
def open_latest_download() -> str:
    folder = _known_folder("downloads")
    files = [p for p in folder.iterdir() if p.is_file() and not p.name.endswith((".crdownload", ".part", ".tmp"))] if folder else []
    if not files:
        return "Your Downloads folder is empty."
    latest = max(files, key=lambda p: p.stat().st_mtime)
    os.startfile(latest)
    return f"Opening {latest.name}."


# ------------------------------------------------------------ more system info

@action("disk_space", "Report free space on the C drive.")
def disk_space() -> str:
    import psutil

    u = psutil.disk_usage("C:\\")
    return f"You have {u.free / 1e9:.0f} gigabytes free out of {u.total / 1e9:.0f} on the C drive."


@action("uptime", "Report how long the PC has been running since it was turned on.")
def uptime() -> str:
    import psutil

    secs = int(time.time() - psutil.boot_time())
    return f"Your PC has been on for {_human_duration(secs - secs % 60 or secs)}."


@action("ip_address", "Report the PC's local network IP address.")
def ip_address() -> str:
    import socket

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # no data is sent
            ip = s.getsockname()[0]
    except OSError:
        return "You're not connected to a network."
    return f"Your local IP address is {ip}."


# ------------------------------------------------------- reminders & alarms

@action("set_reminder", "Remind the user about something after a delay.",
        {"seconds": {"type": "integer", "minimum": 1}, "text": {"type": "string"}}, ["seconds", "text"])
def set_reminder(seconds: int, text: str) -> str:
    _schedule(int(seconds), f"Reminder: {text}")
    return f"Okay, I'll remind you in {_human_duration(int(seconds))}."


@action("set_alarm", "Set an alarm for a clock time today (or tomorrow if that time has passed), "
        "in 24-hour HH:MM format.", {"time": {"type": "string", "description": "HH:MM, 24-hour"},
                                     "label": {"type": "string"}}, ["time"])
def set_alarm(time: str, label: str = "") -> str:  # noqa: A002 - tool parameter name
    hour, minute = (int(x) for x in time.split(":"))
    now = dt.datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += dt.timedelta(days=1)
    _schedule(int((target - now).total_seconds()), f"Alarm{': ' + label if label else ''}! It's {target:%I:%M %p}.")
    return f"Alarm set for {target:%I:%M %p}".replace(" 0", " ") + ". Keep me running so I can ring it."


def _schedule(seconds: int, message: str, beeps: int = 3) -> None:
    def fire():
        try:
            import winsound

            for _ in range(beeps):
                winsound.Beep(1000, 250)
                time.sleep(0.15)
        except RuntimeError:
            pass
        _settings["alert"](message)

    t = threading.Timer(seconds, fire)
    t.daemon = True
    t.start()


# --------------------------------------------------------------- maths

@action("calculate", "Evaluate an arithmetic expression like '25*4+3', '2**10', or 'sqrt(81)'.",
        {"expression": {"type": "string"}}, ["expression"])
def calculate(expression: str) -> str:
    value = _safe_eval(expression)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, float):
        value = round(value, 4)
    return f"It's {value}."


def _safe_eval(expr: str):
    import ast
    import math
    import operator as op

    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
           ast.Pow: op.pow, ast.Mod: op.mod, ast.FloorDiv: op.floordiv, ast.USub: op.neg, ast.UAdd: op.pos}
    funcs = {"sqrt": math.sqrt, "abs": abs, "round": round}

    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("number too large")
            return ops[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs:
            return funcs[node.func.id](*[ev(a) for a in node.args])
        raise ValueError("I can only do arithmetic")

    return ev(ast.parse(expr.replace("^", "**").replace("x", "*"), mode="eval").body)


# ---------------------------------------------------- knowledge (no Claude needed)

def _get_json(url: str):
    import json

    req = urllib.request.Request(url, headers={"User-Agent": "WinAssistent/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


@action("wikipedia", "Look up a person, place or thing on Wikipedia and give a short summary.",
        {"topic": {"type": "string"}}, ["topic"], online=True)
def wikipedia(topic: str) -> str:
    import re

    found = _get_json("https://en.wikipedia.org/w/api.php?action=opensearch&limit=1&format=json&search="
                      + urllib.parse.quote(topic))
    if not found[1]:
        return f"I couldn't find anything about {topic}."
    title = found[1][0]
    summary = _get_json("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_")))
    text = re.sub(r"\s*\([^)]*\)", "", summary.get("extract", ""))  # drop pronunciations/dates in brackets
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(sentences[:2]) or f"I couldn't find a summary for {title}."


@action("define_word", "Give the dictionary meaning of an English word.", {"word": {"type": "string"}}, ["word"], online=True)
def define_word(word: str) -> str:
    try:
        data = _get_json("https://api.dictionaryapi.dev/api/v2/entries/en/" + urllib.parse.quote(word.strip()))
    except urllib.error.HTTPError:
        return f"I couldn't find the word {word}."
    meaning = data[0]["meanings"][0]
    return f"{word}, {meaning['partOfSpeech']}: {meaning['definitions'][0]['definition']}"


# ------------------------------------------------------------ app skills

_skills = None


def skills():
    global _skills
    if _skills is None:
        from .skills import SkillEngine

        _skills = SkillEngine()
    return _skills


@action("app_command", "Run a built-in command inside a specific app (browser tabs, bookmarks, extensions, "
        "YouTube, Word, Excel, VS Code, Spotify, File Explorer, meetings...). The available apps and command "
        "ids are listed in the system prompt.",
        {"app": {"type": "string", "description": "app id, e.g. chrome"},
         "command": {"type": "string", "description": "command id, e.g. bookmark"},
         "argument": {"type": "string", "description": "value for commands that take one (tab name, URL, extension name)"}},
        ["app", "command"])
def app_command(app: str, command: str, argument: str = "", confirm=None) -> str:
    return skills().run_by_id(app, command, argument, confirm or (lambda q: False))


# ------------------------------------------------------- admin & maintenance

def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


NEED_ADMIN = "I need administrator rights for that. Close me and start me with run_admin.bat."


def _ps(command: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                          capture_output=True, text=True, timeout=timeout)


@action("restart_wifi_adapter", "Restart the Wi-Fi network adapter to fix a stuck or slow connection "
        "(needs admin; disconnects for a few seconds).", dangerous=True)
def restart_wifi_adapter() -> str:
    if not is_admin():
        return NEED_ADMIN
    r = _ps("$a = Get-NetAdapter | Where-Object { $_.Status -ne 'Disabled' -and "
            "($_.PhysicalMediaType -match '802.11' -or $_.Name -match 'Wi-?Fi|Wireless') } | Select-Object -First 1; "
            "if (-not $a) { 'NONE' } else { Restart-NetAdapter -Name $a.Name -Confirm:$false; $a.Name }")
    out = r.stdout.strip()
    if r.returncode != 0 or not out or out == "NONE":
        return "I couldn't find a Wi-Fi adapter to restart."
    return f"Restarted {out}. It will reconnect in a few seconds."


@action("fix_internet", "Try to fix internet problems: flush the DNS cache and renew the IP address.", dangerous=True)
def fix_internet() -> str:
    subprocess.run(["ipconfig", "/flushdns"], capture_output=True)
    if is_admin():
        subprocess.run(["ipconfig", "/release"], capture_output=True, timeout=30)
        subprocess.run(["ipconfig", "/renew"], capture_output=True, timeout=60)
        return "I flushed the DNS cache and renewed your IP address."
    return "I flushed the DNS cache. Run me as administrator to also renew your IP address."


@action("clean_temp_files", "Delete temporary files to free disk space (Windows Temp needs admin).", dangerous=True)
def clean_temp_files() -> str:
    folders = [Path(os.environ.get("TEMP", ""))]
    if is_admin():
        folders.append(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Temp")
    freed, skipped = 0, 0
    cutoff = time.time() - 3600  # leave files touched in the last hour alone
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            try:
                if path.is_file() and path.stat().st_mtime < cutoff:
                    size = path.stat().st_size
                    path.unlink()
                    freed += size
            except OSError:
                skipped += 1  # in use or protected
    extra = "" if is_admin() else " Run me as administrator to clean Windows Temp too."
    return f"Freed {freed / 1e6:.0f} megabytes of temporary files.{extra}"


@action("kill_not_responding", "Force-close every app that is frozen (Not Responding). Unsaved work in them is lost.",
        dangerous=True)
def kill_not_responding() -> str:
    r = subprocess.run(["taskkill", "/F", "/FI", "STATUS eq NOT RESPONDING"], capture_output=True, text=True)
    killed = r.stdout.count("SUCCESS")
    if killed == 0:
        return "No apps are frozen right now."
    return f"Closed {killed} frozen app{'s' if killed != 1 else ''}."


@action("restart_explorer", "Restart Windows Explorer to fix a frozen taskbar, Start menu or desktop.", dangerous=True)
def restart_explorer() -> str:
    subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"], capture_output=True)
    time.sleep(1)
    subprocess.Popen(["explorer.exe"])
    return "Restarted Windows Explorer."


@action("restart_audio", "Restart the Windows audio service to fix sound problems (needs admin).", dangerous=True)
def restart_audio() -> str:
    if not is_admin():
        return NEED_ADMIN
    r = _ps("Restart-Service -Name Audiosrv -Force", timeout=60)
    return "Restarted the audio service." if r.returncode == 0 else "I couldn't restart the audio service."


POWER_PLANS = {"power saver": "SCHEME_MAX", "balanced": "SCHEME_BALANCED", "high performance": "SCHEME_MIN"}


@action("power_plan", "Switch the Windows power plan.",
        {"plan": {"type": "string", "enum": list(POWER_PLANS)}}, ["plan"])
def power_plan(plan: str) -> str:
    r = subprocess.run(["powercfg", "/setactive", POWER_PLANS[plan]], capture_output=True, text=True)
    if r.returncode != 0:
        return f"This laptop doesn't have a {plan} plan. Try saying battery settings instead."
    return f"Switched to the {plan} power plan."


@action("show_commands", "Open the full list of voice commands on screen.")
def show_commands() -> str:
    from .config import ROOT

    subprocess.Popen(["notepad.exe", str(ROOT / "VOICE_COMMANDS.md")])
    return "Here's the full list of commands."


# --------------------------------------------------------------------- fun

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I told my computer I needed a break, and it said: no problem, I'll go to sleep.",
    "Why was the computer cold? It left its Windows open.",
    "Why did the laptop go to the doctor? It had a virus.",
    "There are 10 kinds of people: those who understand binary and those who don't.",
    "Why don't keyboards ever sleep? They have two shifts.",
    "My Wi-Fi went down for five minutes, so I talked to my family. They seem like nice people.",
    "Why did the PowerPoint presentation cross the road? To get to the other slide.",
]


@action("tell_joke", "Tell a short clean joke.")
def tell_joke() -> str:
    import random

    return random.choice(JOKES)


@action("flip_coin", "Flip a coin.")
def flip_coin() -> str:
    import random

    return f"It's {random.choice(['heads', 'tails'])}."


@action("roll_dice", "Roll a six-sided die.")
def roll_dice() -> str:
    import random

    return f"You rolled a {random.randint(1, 6)}."
