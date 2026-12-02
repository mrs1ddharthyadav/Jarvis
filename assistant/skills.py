"""App skill engine: understands app-specific commands and runs them in the right window."""
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import apps
from .config import DATA_DIR
from .packs import PACKS

LEARNED_DIR = DATA_DIR / "skills"
LEARNED_DIR.mkdir(parents=True, exist_ok=True)

ORDINALS = {"one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3, "four": 4, "fourth": 4,
            "five": 5, "fifth": 5, "six": 6, "sixth": 6, "seven": 7, "seventh": 7, "eight": 8, "eighth": 8,
            "last": 9}


@dataclass
class Command:
    id: str
    desc: str
    phrases: list
    steps: str
    say: str = ""
    anywhere: bool = False
    confirm: str = ""
    needs_window: bool = True


@dataclass
class Pack:
    id: str
    name: str
    aliases: list
    processes: list
    commands: list = field(default_factory=list)
    title_contains: str = ""
    install_names: list = field(default_factory=list)
    family: str = ""
    user_data: str = ""
    scheme: str = ""
    window_class: str = ""
    learned: bool = False
    _mention: re.Pattern | None = None

    def mention_regex(self) -> re.Pattern | None:
        if self._mention is None and self.aliases:
            names = "|".join(re.escape(a) for a in sorted(self.aliases, key=len, reverse=True))
            self._mention = re.compile(
                rf"\s*\b(?:(?:in|on|from|of|inside|using|for) (?:the |my )?)?(?:{names})(?:'s)?\b\s*")
        return self._mention

    def windows(self) -> list[apps.Window]:
        return apps.windows_of(self.processes, self.title_contains)


@dataclass
class Match:
    pack: Pack
    command: Command
    arg: str = ""


def _load_pack(d: dict, learned: bool = False) -> Pack:
    cmds = [Command(**{k: v for k, v in c.items() if k in Command.__dataclass_fields__}) for c in d["commands"]]
    fields = {k: v for k, v in d.items() if k in Pack.__dataclass_fields__ and k != "commands"}
    return Pack(**fields, commands=cmds, learned=learned)


class SkillEngine:
    def __init__(self):
        self.packs: list[Pack] = [_load_pack(p) for p in PACKS]
        self.load_learned()

    def load_learned(self) -> None:
        self.packs = [p for p in self.packs if not p.learned]
        for f in sorted(LEARNED_DIR.glob("*.json")):
            try:
                self.packs.append(_load_pack(json.loads(f.read_text(encoding="utf-8")), learned=True))
            except (OSError, ValueError, TypeError, KeyError) as e:
                print(f"[skills] Skipping {f.name}: {e}")

    def get(self, pack_id: str) -> Pack | None:
        return next((p for p in self.packs if p.id == pack_id), None)

    def installed_packs(self) -> list[Pack]:
        inst = apps.installed()
        result = []
        for p in self.packs:
            if p.learned or not p.install_names or p.id in ("explorer",) or inst.has(*p.install_names):
                result.append(p)
        return result

    # ----------------------------------------------------------- matching

    @staticmethod
    def _match_cmd(pack: Pack, text: str, only_anywhere: bool = False) -> Match | None:
        for cmd in pack.commands:
            if only_anywhere and not cmd.anywhere:
                continue
            for phrase in cmd.phrases:
                m = re.fullmatch(phrase, text)
                if m:
                    arg = (m.groupdict().get("arg") or "").strip()
                    return Match(pack, cmd, arg)
        return None

    def match(self, text: str) -> Match | None:
        """Find the app command the user meant, or None."""
        fg = apps.foreground()
        # 1. App named explicitly: "bookmark this tab in chrome"
        for pack in self.packs:
            rx = pack.mention_regex()
            if rx and rx.search(text):
                stripped = rx.sub(" ", text).strip()
                m = self._match_cmd(pack, stripped) or self._match_cmd(pack, text)
                if m:
                    return m
        # 2. App in front: "bold" while Word is open
        if fg:
            for pack in self.packs:
                if fg.process in pack.processes and (not pack.title_contains or pack.title_contains.lower() in fg.title.lower()):
                    if pack.window_class and not _has_class(fg.hwnd, pack.window_class):
                        continue
                    m = self._match_cmd(pack, text)
                    if m:
                        return m
        # 3. Clear app commands that work from anywhere: "hide bookmarks" while in another app
        ranked = []
        z_order = {w.hwnd: i for i, w in enumerate(apps.list_windows())}
        installed_ids = {p.id for p in self.installed_packs()}
        for pack in self.packs:
            m = self._match_cmd(pack, text, only_anywhere=True)
            if not m:
                continue
            wins = pack.windows()
            if wins or not m.command.needs_window:
                ranked.append((min((z_order.get(w.hwnd, 999) for w in wins), default=1000), m))
            elif pack.id in installed_ids and not pack.title_contains:
                ranked.append((2000, m))  # installed but closed: run() will say "X isn't open"
        if ranked:
            return min(ranked, key=lambda r: r[0])[1]
        return None

    # ---------------------------------------------------------- running

    def run(self, m: Match, confirm: Callable[[str], bool]) -> str:
        pack, cmd = m.pack, m.command
        if cmd.confirm and not confirm(cmd.confirm):
            return "Cancelled."
        if cmd.needs_window:
            fg = apps.foreground()
            in_front = fg and fg.process in pack.processes and (
                not pack.title_contains or pack.title_contains.lower() in fg.title.lower())
            if not in_front:
                wins = pack.windows()
                if not wins:
                    return f"{pack.name} isn't open." if not pack.title_contains else f"I can't find an open {pack.name} window."
                apps.focus(wins[0].hwnd)
                time.sleep(0.35)
        ctx = {"pack": pack, "arg": m.arg, "confirm": confirm, "reply": cmd.say}
        for step in [s.strip() for s in cmd.steps.split("|") if s.strip()]:
            result = _run_step(step, ctx)
            if result is not None:  # a special function decided the reply
                ctx["reply"] = result
        return (ctx["reply"] or "Done.").replace("{arg}", m.arg)

    # --------------------------------------------------------- for Claude

    def describe_for_claude(self) -> str:
        lines = []
        for p in self.installed_packs():
            cmds = ", ".join(f"{c.id}" + (" <arg>" if "(?P<arg>" in "".join(c.phrases) else "") for c in p.commands)
            lines.append(f"- {p.id} ({p.name}): {cmds}")
        return "\n".join(lines)

    def run_by_id(self, pack_id: str, command_id: str, arg: str, confirm) -> str:
        pack = self.get(pack_id)
        if not pack:
            return f"I don't have skills for {pack_id}."
        cmd = next((c for c in pack.commands if c.id == command_id), None)
        if not cmd:
            return f"{pack.name} has no command {command_id}."
        return self.run(Match(pack, cmd, arg), confirm)

    def save_learned(self, data: dict) -> Pack:
        path = LEARNED_DIR / f"{re.sub(r'[^a-z0-9_]+', '_', data['id'].lower())}.json"
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.load_learned()
        return self.get(data["id"])


# ------------------------------------------------------------- step runner

def _run_step(step: str, ctx: dict) -> str | None:
    import keyboard

    word, _, rest = step.partition(" ")
    arg = ctx["arg"]
    if word == "wait":
        time.sleep(float(rest))
    elif word == "type":
        keyboard.write(rest.replace("{arg}", arg), delay=0.01)
    elif word == "url":
        keyboard.send("ctrl+l")
        time.sleep(0.2)
        keyboard.write(rest.replace("{arg}", arg), delay=0.005)
        time.sleep(0.1)
        keyboard.send("enter")
    elif word == "call":
        return SPECIALS[rest](ctx)
    else:
        keyboard.send(step)
        time.sleep(0.08)
    return None


def _has_class(hwnd: int, cls: str) -> bool:
    import ctypes

    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetClassNameW(hwnd, buf, 256)
    return buf.value == cls


# ------------------------------------------------------- special functions

def _profile_dir(pack: Pack) -> Path | None:
    base = Path(os.environ.get("LOCALAPPDATA", "")) / pack.user_data
    if not base.exists():
        return None
    profile = "Default"
    try:
        state = json.loads((base / "Local State").read_text(encoding="utf-8"))
        profile = state.get("profile", {}).get("last_used") or "Default"
    except (OSError, ValueError):
        pass
    return base / profile


def _read_prefs(pack: Pack) -> dict:
    d = _profile_dir(pack)
    try:
        return json.loads((d / "Preferences").read_text(encoding="utf-8")) if d else {}
    except (OSError, ValueError):
        return {}


def _bookmarks_bar_visible(pack: Pack) -> bool | None:
    prefs = _read_prefs(pack)
    if not prefs:
        return None
    return bool(prefs.get("bookmark_bar", {}).get("show_on_all_tabs", False))


def bookmarks_bar_hide(ctx):
    import keyboard

    visible = _bookmarks_bar_visible(ctx["pack"])
    if visible is False:
        return "The bookmarks bar is already hidden."
    keyboard.send("ctrl+shift+b")
    return "Bookmarks bar hidden."


def bookmarks_bar_show(ctx):
    import keyboard

    visible = _bookmarks_bar_visible(ctx["pack"])
    if visible is True:
        return "The bookmarks bar is already showing."
    keyboard.send("ctrl+shift+b")
    return "Bookmarks bar is showing."


def _extensions(pack: Pack) -> dict[str, str]:
    """name -> extension id for the browser's current profile."""
    d = _profile_dir(pack)
    result: dict[str, str] = {}
    if not d or not (d / "Extensions").exists():
        return result
    for ext_dir in (d / "Extensions").iterdir():
        versions = sorted((v for v in ext_dir.iterdir() if v.is_dir()), key=lambda v: v.name)
        if not versions:
            continue
        v = versions[-1]
        try:
            manifest = json.loads((v / "manifest.json").read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        name = manifest.get("name", "")
        if name.startswith("__MSG_"):
            key = name[6:-2]
            locale = manifest.get("default_locale", "en")
            for loc in ("en", "en_US", "en_GB", locale):
                try:
                    msgs = json.loads((v / "_locales" / loc / "messages.json").read_text(encoding="utf-8-sig"))
                    entry = msgs.get(key) or next((m for k, m in msgs.items() if k.lower() == key.lower()), None)
                    if entry:
                        name = entry["message"]
                        break
                except (OSError, ValueError):
                    continue
        if name and not name.startswith("__MSG_") and ext_dir.name not in BUILTIN_EXTENSIONS:
            result[name] = ext_dir.name
    return result


# Component extensions every Chromium profile has; never offer to remove these
BUILTIN_EXTENSIONS = {"nmmhkkegccagdldgiimedpiccmgmieda", "ghbmnnjooekpmoecnnnilnnbdlolhkhi",
                      "mhjfbmdgcfjbbpaeojofohoefgiehjai", "jmjflgjpcpepeafmmgdpfkogkghcpiha"}


def list_extensions(ctx):
    names = sorted(_extensions(ctx["pack"]))
    if not names:
        return f"I didn't find any extensions in {ctx['pack'].name}."
    return f"You have {len(names)} extensions: " + ", ".join(names[:12]) + "."


def remove_extension(ctx):
    import difflib

    import keyboard

    pack, query = ctx["pack"], ctx["arg"].lower()
    exts = _extensions(pack)
    if not exts:
        return f"I didn't find any extensions in {pack.name}."
    lower = {n.lower(): n for n in exts}
    hit = next((lower[n] for n in lower if query in n), None)
    if not hit:
        close = difflib.get_close_matches(query, lower.keys(), n=1, cutoff=0.5)
        hit = lower[close[0]] if close else None
    if not hit:
        return f"I couldn't find an extension called {ctx['arg']}. You have: " + ", ".join(sorted(exts)[:8]) + "."
    if not ctx["confirm"](f"Remove the {hit} extension from {pack.name}?"):
        return "Okay, I kept it."
    keyboard.send("ctrl+t")
    time.sleep(0.4)
    _run_step(f"url {pack.scheme}://extensions/?id={exts[hit]}", ctx)
    time.sleep(1.8)
    from . import uia

    if uia.click("Remove extension", partial=True) and (time.sleep(1.0) or uia.click("Remove", exact=True, any_window=True)):
        return f"Removed {hit}."
    return f"I opened the {hit} page. Click Remove extension to finish."


def wait_save_dialog(ctx):
    """Wait for the Save As dialog to appear before pressing Enter."""
    for _ in range(30):
        fg = apps.foreground()
        if fg and fg.title.lower().startswith("save as"):
            time.sleep(0.4)
            return None
        time.sleep(0.15)
    return None


def switch_tab_number(ctx):
    import keyboard

    a = ctx["arg"]
    n = int(a) if a.isdigit() else ORDINALS.get(a, 1)
    keyboard.send(f"ctrl+{min(max(n, 1), 9)}")
    return "Last tab." if n == 9 else f"Tab {n}."


def _explorer_setting(name: str, value: int, reply: str):
    import ctypes
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, value)
    # Ask open Explorer windows to refresh
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    for w in apps.windows_of(["explorer.exe"]):
        if _has_class(w.hwnd, "CabinetWClass"):
            ctypes.windll.user32.PostMessageW(w.hwnd, 0x0111, 41504, 0)  # refresh command
    return reply


SPECIALS = {
    "bookmarks_bar_hide": bookmarks_bar_hide,
    "bookmarks_bar_show": bookmarks_bar_show,
    "list_extensions": list_extensions,
    "remove_extension": remove_extension,
    "wait_save_dialog": wait_save_dialog,
    "switch_tab_number": switch_tab_number,
    "explorer_hidden_on": lambda ctx: _explorer_setting("Hidden", 1, "Hidden files are now visible."),
    "explorer_hidden_off": lambda ctx: _explorer_setting("Hidden", 2, "Hidden files are hidden again."),
    "explorer_ext_on": lambda ctx: _explorer_setting("HideFileExt", 0, "File extensions are now visible."),
    "explorer_ext_off": lambda ctx: _explorer_setting("HideFileExt", 1, "File extensions are hidden."),
}
