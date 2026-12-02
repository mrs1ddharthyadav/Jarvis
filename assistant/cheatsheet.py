"""The command cheat sheet printed every time the assistant starts."""

SECTIONS = [
    ("APPS & WEB", ["open chrome / notepad / spotify", "close chrome", "open youtube / gmail",
                    "search for <anything>", "play <song> on youtube"]),
    ("WINDOWS", ["show desktop", "minimize / maximize", "snap left / snap right", "switch window",
                 "close this window", "full screen"]),
    ("KEYBOARD", ["copy / paste / undo / save", "select all", "press enter", "new tab / close tab",
                  "refresh / go back", "scroll down / go to the top"]),
    ("TYPE & READ", ["start dictation / stop dictation", "type <text>", "read this out loud",
                     "read my clipboard"]),
    ("SOUND & SCREEN", ["volume 50 / volume up / mute", "pause / next song", "brightness 70",
                        "dark mode / light mode"]),
    ("WI-FI & POWER", ["turn on/off wifi", "turn on bluetooth", "lock / sleep",
                       "shut down / restart", "cancel shutdown", "power saver mode"]),
    ("FILES", ["open downloads / documents", "open my latest download", "find file <name>",
               "open / empty recycle bin"]),
    ("INFO", ["what time is it / date", "battery / system status", "how much disk space",
              "weather in <city>", "what's my ip"]),
    ("TIME SAVERS", ["set a timer for 5 minutes", "remind me in 20 minutes to <x>",
                     "wake me up at 6 am", "take a note <text>", "take a screenshot"]),
    ("SMART", ["what is 25 times 4", "who is <person>", "define <word>", "tell me a joke"]),
    ("FIX MY PC", ["fix internet", "restart wifi adapter *", "clean temp files",
                   "kill frozen apps", "restart taskbar", "restart audio *"]),
]


def render(name: str, admin: bool, hotkey: str = "", width: int = 108) -> str:
    col_w = width // 3
    lines = []
    bar = "=" * width
    press = f"press {hotkey.upper()}" if hotkey else "press the hotkey"
    lines.append(bar)
    lines.append(f"VOICE COMMANDS  -  say 'hey {name.lower()}' or {press}, wait for the beep, then speak".center(width))
    lines.append(bar)
    # Lay sections out in 3 columns
    for i in range(0, len(SECTIONS), 3):
        row = SECTIONS[i:i + 3]
        height = max(len(items) for _, items in row) + 1
        cells = []
        for title, items in row:
            cells.append([f"[{title}]"] + [f"  {item}" for item in items] + [""] * (height - len(items) - 1))
        for r in range(height):
            lines.append("".join(c[r][:col_w - 1].ljust(col_w) for c in cells).rstrip())
        lines.append("")
    note = "* needs admin" + ("  (you ARE running as admin)" if admin else "  -> start with run_admin.bat")
    lines.append(f" {note}    |    'show commands' opens the full list    |    'help' / 'goodbye'")
    lines.append(bar)
    return "\n".join(lines)
