"""J.A.R.V.I.S. HUD: a desktop window (Edge WebView2) showing live system info and the assistant."""
import ctypes
import itertools
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import actions, apps
from .config import ROOT

WEB = Path(__file__).resolve().parent / "web"
SELF_PROCESSES = {"python.exe", "pythonw.exe", "jarvis.exe", "msedgewebview2.exe"}


class HudUI:
    """Receives assistant events and forwards them to the web page."""

    def __init__(self):
        self.window = None
        self.state_name = "booting"
        self.history: list[dict] = []
        self._pending: dict[int, list] = {}
        self._ids = itertools.count(1)

    def _emit(self, event: dict) -> None:
        if self.window is None:
            return
        try:
            self.window.evaluate_js(f"window.jarvisEvent && window.jarvisEvent({json.dumps(event)})")
        except Exception:  # noqa: BLE001 - window may be closing
            pass

    def state(self, state: str) -> None:
        self.state_name = state
        self._emit({"type": "state", "state": state})

    def log(self, who: str, text: str) -> None:
        entry = {"type": "log", "who": who, "text": text, "time": time.strftime("%H:%M")}
        print(f"[{entry['time']}] {who}: {text}", flush=True)
        self.history.append(entry)
        self.history = self.history[-200:]
        self._emit(entry)

    def ask(self, question: str) -> bool:
        qid = next(self._ids)
        waiter = threading.Event()
        self._pending[qid] = [waiter, False]
        self._emit({"type": "ask", "id": qid, "question": question})
        waiter.wait(90)
        answer = self._pending.pop(qid, [None, False])[1]
        self._emit({"type": "ask_done", "id": qid})
        return bool(answer)

    def answer(self, qid: int, value: bool) -> None:
        if qid in self._pending:
            self._pending[qid][1] = value
            self._pending[qid][0].set()


class Api:
    """Methods the web page can call (window.pywebview.api.*). Attributes stay private."""

    def __init__(self, hud: HudUI, monitor, cfg: dict):
        self._hud = hud
        self._monitor = monitor
        self._cfg = cfg
        self._assistant = None
        self._last_fg = ("", "")

    # ---------------------------------------------------------------- data
    def get_static(self) -> dict:
        a = self._assistant
        skills = actions.skills()
        packs = [{"id": p.id, "name": p.name, "count": len(p.commands), "learned": p.learned}
                 for p in skills.installed_packs()]
        claude_ok = bool(a and a.claude and a.claude.available)
        return {
            "name": self._cfg["assistant"]["name"],
            "mode": self._cfg["assistant"]["mode"],
            "admin": actions.is_admin(),
            "brain": (f"CLAUDE · {a.claude.model}" if claude_ok else "LOCAL CORE"),
            "brain_note": "" if claude_ok else (a.claude.disabled_reason if a and a.claude else "offline mode"),
            "mic": (a.mic.name if a and a.mic else "NO MIC"),
            "hotkey": (a.activator.hotkey if a and a.mic and a.activator.hotkey else "").upper(),
            "wake": bool(a and a.mic and a.activator.wake),
            "apps": len(apps.installed().names()),
            "packs": packs,
            "actions": len(actions.REGISTRY),
            "ready": a is not None,
            "state": self._hud.state_name,
        }

    def get_state(self) -> dict:
        d = self._monitor.snapshot()
        proc, title = d.get("fg_process", ""), d.get("fg_title", "")
        if proc and proc not in SELF_PROCESSES:
            self._last_fg = (proc, title)
        proc, title = self._last_fg
        d["active"] = {"process": proc, "title": title, "app": None, "commands": []}
        for pack in actions.skills().packs:
            if proc in pack.processes and (not pack.title_contains or pack.title_contains.lower() in title.lower()):
                d["active"]["app"] = pack.name
                d["active"]["pack"] = pack.id
                d["active"]["commands"] = [{"id": c.id, "desc": c.desc} for c in pack.commands
                                           if "(?P<arg>" not in "".join(c.phrases)][:14]
                break
        d["state"] = self._hud.state_name
        return d

    def get_log(self) -> list:
        return self._hud.history

    # ------------------------------------------------------------- actions
    def command(self, text: str) -> bool:
        if not self._assistant or not text.strip():
            return False
        threading.Thread(target=self._assistant.submit, args=(text.strip(),), daemon=True).start()
        return True

    def run_skill(self, pack_id: str, command_id: str) -> bool:
        a = self._assistant
        if not a:
            return False

        def go():
            with a.lock:
                win = apps.find_window(self._last_fg[0].removesuffix(".exe")) if self._last_fg[0] else None
                if win:
                    apps.focus(win.hwnd)
                    time.sleep(0.3)
                a.say(a.skills.run_by_id(pack_id, command_id, "", a.confirm))

        threading.Thread(target=go, daemon=True).start()
        return True

    def listen(self) -> bool:
        a = self._assistant
        if a and a.mic:
            a.activator._event.set()
            return True
        return False

    def answer(self, qid: int, value: bool) -> None:
        self._hud.answer(int(qid), bool(value))

    def open_commands(self) -> None:
        subprocess.Popen(["notepad.exe", str(ROOT / "VOICE_COMMANDS.md")])

    def open_config(self) -> None:
        subprocess.Popen(["notepad.exe", str(ROOT / "config.toml")])

    def restart_admin(self) -> None:
        if getattr(sys, "frozen", False):
            exe, params = sys.executable, ""
        else:
            exe, params = sys.executable, "-m assistant"
        ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, str(ROOT), 1)
        self.close()

    # -------------------------------------------------------------- window
    def minimize(self) -> None:
        self._hud.window.minimize()

    def toggle_maximize(self) -> None:
        w = self._hud.window
        if getattr(self, "_maxed", False):
            w.restore()
            self._maxed = False
        else:
            w.maximize()
            self._maxed = True

    def close(self) -> None:
        threading.Thread(target=lambda: (time.sleep(0.2), os._exit(0)), daemon=True).start()
        try:
            self._hud.window.destroy()
        except Exception:  # noqa: BLE001
            pass


def main(cfg: dict, mute: bool = False, debug: bool = False) -> None:
    import faulthandler
    import logging
    import traceback

    from .config import DATA_DIR

    # Without a console (Jarvis.exe), keep all output in a log file instead.
    # Must happen before importing webview so its logger writes here too.
    if sys.stdout is None or getattr(sys, "frozen", False) or "--log" in sys.argv:
        log = open(DATA_DIR / "jarvis.log", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stderr = log
        faulthandler.enable(log)  # native crashes get a stack trace too
        logging.basicConfig(stream=log, level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    def excepthook(args):
        print("[thread crash]", "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))

    threading.excepthook = excepthook

    import webview

    from .core import Assistant
    from .sysinfo import SystemMonitor

    hud = HudUI()
    monitor = SystemMonitor(cfg["weather"]["city"], cfg["assistant"]["mode"] == "offline")
    api = Api(hud, monitor, cfg)
    apps.installed()  # start scanning installed apps in the background

    def boot():
        time.sleep(0.8)  # let the page draw first
        hud.log("SYSTEM", "Initializing core systems...")
        try:
            assistant = Assistant(cfg, text_mode=False, mute=mute, ui=hud)
        except Exception as e:  # noqa: BLE001
            hud.log("SYSTEM", f"Startup failed: {e}")
            return
        api._assistant = assistant
        hud._emit({"type": "ready", "static": api.get_static()})
        hud.state("idle")
        try:
            assistant.run(show_cheatsheet=False)
        except Exception as e:  # noqa: BLE001
            hud.log("SYSTEM", f"Voice loop stopped: {e}")

    window = webview.create_window(
        "J.A.R.V.I.S.", url=str(WEB / "index.html"), js_api=api,
        width=1480, height=920, min_size=(1180, 740), frameless=True, easy_drag=False,
        background_color="#02070d", text_select=False,
    )
    hud.window = window
    try:
        webview.start(boot, gui="edgechromium", debug=debug)
        print("[hud] window closed", flush=True)
    except Exception:  # noqa: BLE001
        print("[hud] window failed:\n" + traceback.format_exc(), flush=True)
    os._exit(0)
