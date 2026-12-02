"""Offline command understanding: fast pattern matching, no internet needed."""
import re
from dataclasses import dataclass, field

from . import actions


@dataclass
class Intent:
    action: str  # an action name, or "quit" / "help" / "greet" / "thanks"
    args: dict = field(default_factory=dict)


NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
    "a": 1, "an": 1, "half": 50, "full": 100, "max": 100, "maximum": 100,
}

FILLER = re.compile(
    r"^(?:(?:hey|hi|ok|okay)\s+)?(?:{name}\s+)?(?:(?:can|could|would|will) you\s+)?(?:please\s+)?"
)


SHORTCUT_PHRASES = [
    (r"(?:show (?:the )?desktop|minimi[sz]e (?:all|everything)(?: windows)?|go to (?:the )?desktop|hide (?:all )?windows)", "show_desktop"),
    (r"minimi[sz]e(?: (?:this|the|that))?(?: window| app)?", "minimize_window"),
    (r"maximi[sz]e(?: (?:this|the|that))?(?: window| app)?", "maximize_window"),
    (r"(?:snap|move)(?: (?:this|the))?(?: window)? (?:to the )?left", "snap_left"),
    (r"(?:snap|move)(?: (?:this|the))?(?: window)? (?:to the )?right", "snap_right"),
    (r"(?:switch|change) (?:the )?(?:window|app|apps|windows)|next window|alt tab", "switch_window"),
    (r"close (?:this |the |that )?window|close (?:this|that|it)", "close_window"),
    (r"(?:show (?:all )?(?:my )?windows|task view|show (?:open|all) apps)", "task_view"),
    (r"(?:open )?(?:a )?new window", "new_window"),
    (r"(?:go |toggle |make it )?full ?screen|exit full ?screen", "full_screen"),
    (r"copy(?: (?:this|that|it|text))?", "copy"),
    (r"paste(?: (?:this|that|it|here))?", "paste"),
    (r"cut(?: (?:this|that|it))?", "cut"),
    (r"undo(?: (?:this|that|it))?", "undo"),
    (r"redo(?: (?:this|that|it))?", "redo"),
    (r"select (?:all|everything)", "select_all"),
    (r"save(?: (?:this|that|it|the file|file|my work))?", "save"),
    (r"find (?:on|in) (?:this |the )?page|search (?:on|in) (?:this |the )?page", "find_on_page"),
    (r"print(?: (?:this|that|it|page|the page))?", "print"),
    (r"(?:press |hit )?enter", "enter"),
    (r"press escape|escape|press esc", "escape"),
    (r"press space|hit space", "space"),
    (r"press backspace|backspace", "backspace"),
    (r"press delete|delete (?:this|that|it)", "delete"),
    (r"(?:open (?:a )?)?new tab", "new_tab"),
    (r"close (?:this |the |that )?tab", "close_tab"),
    (r"(?:reopen|restore|open closed) (?:the )?(?:closed |last )?tab", "reopen_tab"),
    (r"next tab|switch tab", "next_tab"),
    (r"previous tab|last tab", "previous_tab"),
    (r"refresh(?: (?:this|the) page)?|reload(?: (?:this|the) page)?", "refresh"),
    (r"go back|back|previous page", "back"),
    (r"go forward|forward|next page", "forward"),
    (r"zoom in", "zoom_in"),
    (r"zoom out", "zoom_out"),
    (r"reset zoom|normal zoom|actual size", "reset_zoom"),
    (r"(?:open )?(?:the )?start menu|open start", "start_menu"),
    (r"(?:open )?windows search", "windows_search"),
    (r"(?:show |open )?(?:my )?notifications?(?: (?:center|panel))?", "notifications"),
    (r"(?:open |show )?quick settings|action center", "quick_settings"),
    (r"(?:open )?(?:the )?emoji(?: panel| picker| keyboard)?", "emoji_panel"),
    (r"(?:show |open )?clipboard history", "clipboard_history"),
    (r"(?:screen ?snip|snip (?:the )?screen|snip|capture (?:an )?area)", "screen_snip"),
    (r"(?:project (?:the )?screen|second screen|display mode|duplicate screen|extend screen)", "project_screen"),
    (r"(?:windows )?voice typing", "voice_typing"),
]

WEBSITES = {
    "youtube": "youtube.com", "google": "google.com", "gmail": "mail.google.com",
    "google drive": "drive.google.com", "drive": "drive.google.com", "google maps": "maps.google.com",
    "facebook": "facebook.com", "instagram": "instagram.com", "twitter": "x.com", "x": "x.com",
    "linkedin": "linkedin.com", "github": "github.com", "netflix": "netflix.com", "amazon": "amazon.in",
    "flipkart": "flipkart.com", "chatgpt": "chatgpt.com", "claude": "claude.ai",
    "whatsapp web": "web.whatsapp.com", "reddit": "reddit.com", "wikipedia": "wikipedia.org",
    "stack overflow": "stackoverflow.com", "hotstar": "hotstar.com", "prime video": "primevideo.com",
}

_MATH_WORDS = [
    (r"\bmultiplied by\b|\btimes\b|\binto\b|×", "*"), (r"\bdivided by\b|\bover\b|÷", "/"),
    (r"\bplus\b|\badd\b", "+"), (r"\bminus\b|\bsubtract\b", "-"),
    (r"\bto the power of\b|\bpower\b|\braised to\b", "**"), (r"\bmod(?:ulo)?\b", "%"),
    (r"\bsquared\b", "**2"), (r"\bcubed\b", "**3"),
]


def _math_expression(t: str) -> str | None:
    """'what is 25 times 4' -> '25*4'. Returns None if it isn't arithmetic."""
    m = re.fullmatch(r"(?:what(?:'s| is)|calculate|compute|how much is|solve)\s+(.+)", t)
    if not m:
        return None
    expr = m.group(1)
    pct = re.fullmatch(r"([\d.]+) ?(?:%|percent) of ([\d.]+)", expr)
    if pct:
        return f"{pct.group(1)}/100*{pct.group(2)}"
    expr = re.sub(r"(?:the )?square root of ([\d.]+)", r"sqrt(\1)", expr)
    for pattern, sym in _MATH_WORDS:
        expr = re.sub(pattern, sym, expr)
    expr = expr.replace(" ", "")
    if re.search(r"\d", expr) and re.fullmatch(r"[\d.+\-*/%()sqrt]+", expr) and re.search(r"[+\-*/%]|sqrt", expr):
        return expr
    return None


def _num(text: str) -> int | None:
    text = text.strip()
    if text.isdigit():
        return int(text)
    return NUMBER_WORDS.get(text)


def _seconds(amount: str, unit: str) -> int | None:
    n = _num(amount)
    if n is None:
        return None
    unit = unit.rstrip("s")
    return n * {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600}.get(unit, 60)


class OfflineBrain:
    def __init__(self, assistant_name: str):
        self.filler = re.compile(FILLER.pattern.format(name=re.escape(assistant_name.lower())))

    def normalize(self, text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"[^\w\s%.\-']", " ", text)
        text = re.sub(r"\s+", " ", text).strip(" .")
        text = self.filler.sub("", text)
        return re.sub(r"\s+(?:please|for me|now)$", "", text).strip()

    def parse(self, raw: str, strict: bool = False) -> Intent | None:
        """Understand a command. With strict=True (online brain available) only return
        an intent we're confident about, so anything fuzzy goes to Claude instead."""
        t = self.normalize(raw)
        if not t:
            return None

        # --- assistant control
        if re.fullmatch(r"(?:stop listening|exit|quit|goodbye|bye|go to sleep jarvis|shut up)", t):
            return Intent("quit")
        if re.fullmatch(r"(?:help|what can you do|what are your commands)", t):
            return Intent("help")
        if re.fullmatch(r"(?:hello|hi|hey|good (?:morning|afternoon|evening))", t):
            return Intent("greet")
        if re.fullmatch(r"(?:thanks|thank you|thank you so much|nice|great|cool)", t):
            return Intent("thanks")

        if re.fullmatch(r"(?:start |begin )?(?:dictation|dictating)(?: mode)?|take dictation|start typing(?: mode)?", t):
            return Intent("dictation")

        # --- window & keyboard shortcuts (before "close X" app matching)
        for pattern, name in SHORTCUT_PHRASES:
            if re.fullmatch(pattern, t):
                return Intent("shortcut", {"name": name})
        m = re.fullmatch(r"scroll (up|down)(?: (a lot|a little|more))?", t)
        if m:
            amount = {"a lot": 15, "a little": 2}.get(m.group(2) or "", 5)
            return Intent("scroll", {"direction": m.group(1), "amount": amount})
        m = re.fullmatch(r"(?:scroll |go )?to (?:the )?(top|bottom)(?: of the page)?|page (up|down)", t)
        if m:
            if m.group(1):
                return Intent("scroll", {"direction": m.group(1)})
            return Intent("scroll", {"direction": m.group(2), "amount": 10})
        m = re.fullmatch(r"press (.+)", t)
        if m and m.group(1) not in ("enter", "escape", "space"):
            return Intent("press_keys", {"keys": m.group(1).replace(" plus ", "+").replace(" ", "+")})

        # --- clipboard
        if re.fullmatch(r"read (?:my |the )?clipboard|what(?:'s| is) (?:in|on) (?:my |the )?clipboard", t):
            return Intent("read_clipboard")
        if re.fullmatch(r"read (?:this|that|it|selected text|the selected text|the selection|selection)(?: out)?(?: loud| aloud)?", t):
            return Intent("read_selection")

        # --- wifi / bluetooth / theme / recycle bin
        m = re.fullmatch(r"(?:turn |switch )?(on|off) (?:the )?(wi-?fi|wifi|bluetooth)|(?:turn |switch )?(?:the )?(wi-?fi|wifi|bluetooth) (on|off)", t) \
            or re.fullmatch(r"(enable|disable) (?:the )?(wi-?fi|wifi|bluetooth)", t)
        if m:
            g = [x for x in m.groups() if x]
            state = next(x for x in g if x in ("on", "off", "enable", "disable"))
            radio = next(x for x in g if x not in ("on", "off", "enable", "disable"))
            state = {"enable": "on", "disable": "off"}.get(state, state)
            return Intent("bluetooth" if radio == "bluetooth" else "wifi", {"state": state})
        m = re.fullmatch(r"is (?:the )?(wi-?fi|wifi|bluetooth) (?:on|off)|(wi-?fi|wifi|bluetooth) status", t)
        if m:
            radio = m.group(1) or m.group(2)
            return Intent("bluetooth" if radio == "bluetooth" else "wifi", {"state": "status"})
        if re.fullmatch(r"(?:turn on |enable |switch to |activate )?dark (?:mode|theme)(?: on)?|turn off light (?:mode|theme)", t):
            return Intent("dark_mode", {"on": True})
        if re.fullmatch(r"(?:turn on |enable |switch to |activate )?light (?:mode|theme)(?: on)?|turn off dark (?:mode|theme)|dark mode off", t):
            return Intent("dark_mode", {"on": False})
        if re.fullmatch(r"(?:empty|clear|clean) (?:the |my )?recycle ?bin", t):
            return Intent("empty_recycle_bin")
        if re.fullmatch(r"(?:open|show) (?:the |my )?recycle ?bin", t):
            return Intent("open_recycle_bin")

        # --- files
        if re.fullmatch(r"open (?:my |the )?(?:latest|last|newest|recent|most recent) download(?:ed file)?", t):
            return Intent("open_latest_download")
        m = re.fullmatch(r"(?:find|search for|look for|open|locate) (?:the |my )?(?:file|document|pdf|photo) (?:called |named )?(.+)", t) \
            or re.fullmatch(r"(?:find|search) (?:my )?files? (?:for )?(.+)", t)
        if m and not m.group(1).startswith(("explorer", "manager")):
            return Intent("find_file", {"name": m.group(1)})

        # --- any-app control, windows, installed apps, learning
        m = re.fullmatch(r"(?:learn|study|teach yourself|learn how to use|learn to use|add skills for) (?:the )?(.+?)(?: app| application| software)?", t)
        if m:
            return Intent("learn_app", {"name": m.group(1)})
        if re.fullmatch(r"what can (?:i|you) click(?: here)?|(?:list|read|show) (?:the |all )?(?:buttons|options|menu items)(?: here| on (?:the |this )?screen)?|what(?:'s| is) on (?:the |this )?screen", t):
            return Intent("list_clickable")
        m = re.fullmatch(r"(?:click|press|tap|select|hit) (?:on )?(?:the )?(.+?)(?: button| menu| tab| link| option| icon)?", t)
        if m and m.group(1) not in ("enter", "escape", "space", "backspace", "delete"):
            return Intent("click", {"name": m.group(1)})
        if re.fullmatch(r"(?:what|which) (?:windows|apps|programs) are (?:open|running)|list (?:the |my )?(?:open )?windows", t):
            return Intent("list_windows")
        m = re.fullmatch(r"(?:do i have|is) (.+?) installed|(?:is|are) there (?:any )?(.+?) apps?", t)
        if m:
            return Intent("installed_apps", {"search": m.group(1) or m.group(2)})
        if re.fullmatch(r"(?:what|which) apps (?:are|do i have) installed|list (?:my |all )?(?:installed )?apps|how many apps (?:do i have|are installed)", t):
            return Intent("installed_apps")

        # --- admin & maintenance
        if re.fullmatch(r"(?:show|open|list)(?: me)?(?: the| all| all the| your)? (?:voice )?commands|command list", t):
            return Intent("show_commands")
        if re.fullmatch(r"(?:restart|reset|reboot) (?:the )?(?:wi-?fi|wifi|network|wireless)(?: adapter| card)?", t):
            return Intent("restart_wifi_adapter")
        if re.fullmatch(r"(?:fix|repair|troubleshoot) (?:the |my )?(?:internet|network|connection)|flush dns", t):
            return Intent("fix_internet")
        if re.fullmatch(r"(?:clean|clear|delete) (?:up )?(?:the |my )?(?:temp|temporary|junk) files|(?:clean up|free up) (?:disk |some )?space|clean (?:my )?(?:pc|computer|laptop)", t):
            return Intent("clean_temp_files")
        if re.fullmatch(r"(?:kill|close|end) (?:all )?(?:frozen|not responding|stuck|hung) (?:apps|programs|applications|windows)", t):
            return Intent("kill_not_responding")
        if re.fullmatch(r"(?:restart|reset|fix) (?:the )?(?:windows )?(?:explorer|taskbar|start menu)", t):
            return Intent("restart_explorer")
        if re.fullmatch(r"(?:restart|reset|fix) (?:the )?(?:audio|sound)(?: service)?", t):
            return Intent("restart_audio")
        m = re.fullmatch(r"(?:switch to |turn on |enable |set )?(power saver|power saving|battery saver|balanced|high performance|performance)(?: mode| plan)?", t)
        if m:
            plan = {"power saving": "power saver", "battery saver": "power saver", "performance": "high performance"}.get(m.group(1), m.group(1))
            return Intent("power_plan", {"plan": plan})

        # --- more system info
        if re.search(r"\b(?:disk space|storage left|free space|how much (?:space|storage))\b", t):
            return Intent("disk_space")
        if re.fullmatch(r"uptime|how long (?:has|have) (?:my |the )?(?:laptop|pc|computer|system) been (?:on|running)", t):
            return Intent("uptime")
        if re.fullmatch(r"(?:what(?:'s| is) )?my ip(?: address)?|ip address", t):
            return Intent("ip_address")

        # --- reminders & alarms
        m = re.fullmatch(r"remind me (?:in|after) (\w+) (seconds?|secs?|minutes?|mins?|hours?) (?:to |that |about )?(.+)", t)
        if m and _seconds(m.group(1), m.group(2)):
            return Intent("set_reminder", {"seconds": _seconds(m.group(1), m.group(2)), "text": m.group(3)})
        m = re.fullmatch(r"remind me (?:to |that |about )?(.+?) (?:in|after) (\w+) (seconds?|secs?|minutes?|mins?|hours?)", t)
        if m and _seconds(m.group(2), m.group(3)):
            return Intent("set_reminder", {"seconds": _seconds(m.group(2), m.group(3)), "text": m.group(1)})
        m = re.fullmatch(r"(?:set (?:an |the )?alarm (?:for |at )?|wake me (?:up )?(?:at )?)(\d{1,2})(?:[ :](\d{2}))? ?(am|pm|a\.?m|p\.?m)?", t)
        if m:
            hour, minute = int(m.group(1)), int(m.group(2) or 0)
            ampm = (m.group(3) or "").replace(".", "")
            if ampm == "pm" and hour < 12:
                hour += 12
            if ampm == "am" and hour == 12:
                hour = 0
            if hour < 24 and minute < 60:
                return Intent("set_alarm", {"time": f"{hour:02d}:{minute:02d}"})

        # --- maths
        expr = _math_expression(t)
        if expr:
            return Intent("calculate", {"expression": expr})

        # --- fun & speech
        if re.search(r"\b(?:tell|say|know) (?:me )?(?:a |another |some )?joke\b|^joke$|make me laugh", t):
            return Intent("tell_joke")
        if re.fullmatch(r"(?:flip|toss) a coin|heads or tails", t):
            return Intent("flip_coin")
        if re.fullmatch(r"roll (?:a |the )?(?:dice|die)", t):
            return Intent("roll_dice")
        m = re.fullmatch(r"(?:say|repeat after me|repeat) (.+)", t)
        if m and m.group(1) not in ("that", "it", "again"):
            return Intent("say", {"text": m.group(1)})

        # --- dictionary
        m = re.fullmatch(r"define (.+)|(?:what is |what's )?(?:the )?meaning of (.+)|what does (.+) mean", t)
        if m:
            return Intent("define_word", {"word": next(g for g in m.groups() if g)})

        # --- power (check "cancel" first)
        if re.search(r"\b(?:cancel|abort|stop) (?:the )?(?:shutdown|restart)\b", t):
            return Intent("cancel_shutdown")
        if re.fullmatch(r"(?:shut ?down|turn off|power off)(?: the)?(?: computer| pc| laptop| system)?", t):
            return Intent("shutdown")
        if re.fullmatch(r"(?:restart|reboot)(?: the)?(?: computer| pc| laptop| system)?", t):
            return Intent("restart")
        if re.fullmatch(r"(?:lock)(?: the)?(?: computer| pc| laptop| screen| system)?", t):
            return Intent("lock")
        if re.fullmatch(r"(?:sleep|put (?:the )?(?:computer|pc|laptop) to sleep)", t):
            return Intent("sleep")

        # --- volume
        if re.fullmatch(r"unmute(?: the)?(?: sound| volume| audio)?", t):
            return Intent("mute", {"on": False})
        if re.fullmatch(r"mute(?: the)?(?: sound| volume| audio)?", t):
            return Intent("mute", {"on": True})
        m = re.fullmatch(r"(?:set |change |make )?(?:the )?volume (?:to |at )?(\w+)(?: ?%| percent)?", t)
        if m and _num(m.group(1)) is not None:
            return Intent("set_volume", {"level": _num(m.group(1))})
        if re.fullmatch(r"(?:turn |increase |raise )?(?:the )?volume up|(?:increase|raise) (?:the )?volume|louder", t):
            return Intent("change_volume", {"amount": 10})
        if re.fullmatch(r"(?:turn |decrease |lower )?(?:the )?volume down|(?:decrease|lower|reduce) (?:the )?volume|quieter|softer", t):
            return Intent("change_volume", {"amount": -10})

        # --- brightness
        m = re.fullmatch(r"(?:set |change |make )?(?:the )?(?:screen )?brightness (?:to |at )?(\w+)(?: ?%| percent)?", t)
        if m and _num(m.group(1)) is not None:
            return Intent("set_brightness", {"level": _num(m.group(1))})
        if re.fullmatch(r"(?:increase |raise )(?:the )?brightness|brightness up|brighter", t):
            return Intent("change_brightness", {"amount": 15})
        if re.fullmatch(r"(?:decrease |lower |reduce )(?:the )?brightness|brightness down|dimmer|dim (?:the )?screen", t):
            return Intent("change_brightness", {"amount": -15})

        # --- media
        if re.fullmatch(r"(?:pause|resume|play|stop)(?: the)?(?: music| song| video| media)?", t):
            return Intent("media", {"command": "play_pause"})
        if re.fullmatch(r"(?:next|skip)(?: the)?(?: song| track| video)?", t):
            return Intent("media", {"command": "next"})
        if re.fullmatch(r"(?:previous|last|go back)(?: song| track| video)", t):
            return Intent("media", {"command": "previous"})

        # --- info
        if re.search(r"\b(?:what(?:'s| is) the time|what time is it|tell me the time|current time)\b", t) or t == "time":
            return Intent("get_time")
        if re.search(r"\b(?:what(?:'s| is) (?:the |today's )?date|what day is (?:it|today)|today's date)\b", t) or t == "date":
            return Intent("get_date")
        if re.search(r"\bbattery\b", t) and "setting" not in t:
            return Intent("battery")
        if re.fullmatch(r"(?:system status|system info|how(?:'s| is) (?:my |the )?(?:pc|computer|system)(?: doing)?|cpu usage|ram usage|memory usage)", t):
            return Intent("system_status")
        if re.fullmatch(r"(?:take a |take |capture (?:a )?)?screenshot|screen ?shot", t):
            return Intent("screenshot")
        m = re.fullmatch(r"(?:what(?:'s| is) the )?weather(?: like)?(?: (?:in|at|for) (.+?))?(?: today| now)?", t)
        if m:
            return Intent("weather", {"city": m.group(1) or ""})

        # --- timers & notes
        m = re.fullmatch(r"(?:set (?:a |an )?)?timer (?:for )?(\w+) (seconds?|secs?|minutes?|mins?|hours?)", t) \
            or re.fullmatch(r"(?:set (?:a |an )?)?(\w+) (seconds?|secs?|minutes?|mins?|hours?) timer", t)
        if m and _seconds(m.group(1), m.group(2)):
            return Intent("set_timer", {"seconds": _seconds(m.group(1), m.group(2))})
        m = re.fullmatch(r"(?:take|make|write|save|add) (?:a )?note(?: that| saying)?:? (.+)|note(?: that)? (.+)|remember(?: that)? (.+)", t)
        if m:
            return Intent("take_note", {"text": next(g for g in m.groups() if g)})
        if re.fullmatch(r"(?:read|show|what are) (?:my )?(?:notes|last notes)", t):
            return Intent("read_notes")
        m = re.fullmatch(r"type (.+)", t)
        if m:
            return Intent("type_text", {"text": raw.strip().split(" ", 1)[1] if raw.lower().startswith("type ") else m.group(1)})

        # --- web
        m = re.fullmatch(r"play (.+?) on youtube|(?:search )?youtube (?:for )?(.+)|search (.+?) on youtube", t)
        if m:
            return Intent("youtube", {"query": next(g for g in m.groups() if g)})
        m = re.fullmatch(r"(?:search(?: google)?|google|look up)(?: for)? (.+?)(?: on google)?", t)
        if m:
            return Intent("web_search", {"query": m.group(1)})

        # --- settings, folders, websites, apps
        m = re.fullmatch(r"(?:open )?(.+?) settings", t)
        if m and m.group(1) in actions.SETTINGS_PAGES:
            return Intent("open_settings", {"page": m.group(1)})
        m = re.fullmatch(r"(?:open|launch|start|run|show)(?: the| my)? (.+)", t)
        if m:
            target = m.group(1).removesuffix(" app").removesuffix(" application").strip()
            if actions._known_folder(target):
                return Intent("open_folder", {"name": target})
            if re.search(r"\.(?:com|org|net|in|io|dev|co)\b| dot (?:com|org|net|in|io)|website", target):
                return Intent("open_website", {"site": target.replace(" website", "")})
            if target in WEBSITES and not actions.find_app(target):
                return Intent("open_website", {"site": WEBSITES[target]})
            if not strict or actions.find_app(target):
                return Intent("open_app", {"name": target})
        m = re.fullmatch(r"(?:close|quit|exit|kill)(?: the)? (.+)", t)
        if m:
            return Intent("close_app", {"name": m.group(1).removesuffix(" app")})
        m = re.fullmatch(r"(?:switch|go|change|jump) (?:back )?to (?:the |my )?(.+?)(?: window| app)?|bring (?:up )?(?:the |my )?(.+?)(?: window)?(?: to (?:the )?front)?|show me (?:the |my )?(.+?) window", t)
        if m:
            return Intent("switch_to", {"name": next(g for g in m.groups() if g)})

        # --- general knowledge via Wikipedia (only when Claude isn't available to answer)
        if not strict:
            m = re.fullmatch(r"(?:who|what) (?:is|was|are|were) (?:a |an |the )?(.+)|tell me about (.+)|(?:search )?wikipedia (?:for )?(.+)", t)
            if m:
                return Intent("wikipedia", {"topic": next(g for g in m.groups() if g)})

        return None


HELP_TEXT = (
    "I can open and close apps, websites, files and folders; control windows, tabs and "
    "keyboard shortcuts; set volume, brightness, Wi-Fi, Bluetooth and dark mode; control music; "
    "tell the time, battery, storage and weather; set timers, reminders and alarms; take notes "
    "and screenshots; do maths; look things up on Wikipedia; type what you dictate; and lock, "
    "sleep, restart or shut down the PC. The full list is in VOICE_COMMANDS.md."
)
