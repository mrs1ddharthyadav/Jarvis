# Developer Guide

How to run Jarvis from source, build `Jarvis.exe`, and add your own features.

## Run from source

**Requirements:** Windows 10/11, Python **3.12** (some speech libraries don't support newer versions yet), Git. [`uv`](https://docs.astral.sh/uv/) is optional but makes setup faster.

```powershell
git clone https://github.com/mrs1ddharthyadav/Jarvis.git
cd Jarvis
powershell -ExecutionPolicy Bypass -File .\setup.ps1   # creates .venv (Python 3.12) and installs requirements
copy .env.example .env                                  # optional: add ANTHROPIC_API_KEY for Claude
.\run.bat                                               # HUD
```

| Command | What it does |
|---|---|
| `.\run.bat` | HUD window (default) |
| `.\run.bat --console` | Voice mode in the terminal, no HUD (prints a command cheat sheet) |
| `.\run.bat --text` | Type commands in the terminal: no mic, good for testing |
| `.\run.bat -c "volume 50"` | Run one command and exit |
| `.\run.bat --mic-test` | Live microphone level meter |
| `.\run.bat --mute`, `--mode offline`, `--config file.toml`, `--debug`, `--log` | See `--help` |
| `.\run_admin.bat` | Start elevated (asks Windows once) |
| `install_autostart.bat` / `uninstall_autostart.bat` | Start elevated at sign-in via Task Scheduler |

## Build `Jarvis.exe`

```powershell
.\build.ps1              # → dist\Jarvis\Jarvis.exe (~570 MB unpacked)
.\build.ps1 -Shortcuts   # also adds Desktop + Start Menu shortcuts on this PC
```

The script draws the icon, runs PyInstaller (one-folder, windowed), copies `config.toml` and the docs, bundles the offline Whisper model into `dist\Jarvis\models\`, and copies your local `.env` to `%APPDATA%\Jarvis\.env`. That keeps the `dist\Jarvis` folder free of secrets and safe to share.

**Publishing a release:**
```powershell
python -c "import shutil; shutil.make_archive(r'dist\Jarvis-Windows-v1.0.0', 'zip', root_dir='dist', base_dir='Jarvis')"
git tag -a v1.0.0 -m "v1.0.0"; git push origin v1.0.0
```
Then on GitHub: **Releases → Draft a new release → choose the tag → attach the zip → Publish release**. Release files can be up to 2 GB; normal repository files are limited to 100 MB, so the build never goes into git.

## Project structure

```
assistant/
  __main__.py       CLI entry point (HUD by default; --console/--text/-c)
  gui.py            HUD window (pywebview + Edge WebView2) and its JS API
  web/index.html    The HUD itself: HTML/CSS/JS, no build step
  core.py           Assistant loop: activate → listen → understand → act → speak
  audio.py          Microphone stream, speech recording, wake word, hotkey
  stt.py            Speech-to-text: Google online, faster-whisper offline
  tts.py            Text-to-speech: edge-tts online, Windows SAPI offline
  offline_brain.py  Regex command matcher (works with no internet)
  online_brain.py   Claude tool-use loop + "learn <app>" skill-pack generator
  actions.py        Every PC action (also exposed to Claude as tools)
  apps.py           Installed-app discovery (Get-StartApps), window list/focus/switch
  skills.py         Skill-pack engine: matching, focusing the right window, running steps
  packs.py          Built-in skill packs (Chrome/Edge/Brave, YouTube, Office, …)
  uia.py            Windows UI Automation: "what can I click" / "click X"
  sysinfo.py        Live telemetry for the HUD
  config.py         Loads config.toml and .env
  cheatsheet.py     Console command sheet
packaging/          PyInstaller launcher + icon generator
build.ps1           Builds dist\Jarvis\Jarvis.exe
config.toml         User settings (shipped next to the exe)
```

### How a command is understood

1. `core.handle()` gets the text (from speech or the HUD).
2. Special intents first: quit, dictation, learn app.
3. **Skill packs** (`skills.SkillEngine.match`): an app named in the text, then the foreground app, then "anywhere" commands for open apps.
4. **Offline matcher** (`offline_brain.OfflineBrain.parse`) → an `Intent(action, args)`.
5. With Claude available, anything not matched locally goes to `online_brain.ClaudeBrain.handle`, which can call every action in `actions.REGISTRY`, plus `app_command`, as tools.

## Add a PC action

In `assistant/actions.py`:

```python
@action("open_calculator_history", "Open the calculator and show its history.")
def open_calculator_history() -> str:
    os.startfile("calculator:")
    return "Calculator is open."
```

- The decorator registers it for **Claude automatically** (name, description and JSON-schema `params`).
- Mark risky actions `dangerous=True` (Jarvis asks first) and internet ones `online=True`.
- Return a short sentence; it gets spoken.

To make it work **offline**, add a pattern in `offline_brain.py` → `parse()`:

```python
if re.fullmatch(r"(?:open|show) (?:the )?calculator history", t):
    return Intent("open_calculator_history")
```

`t` is already normalized: lowercase, no punctuation, no "hey jarvis / please / can you".

## Add an app skill pack

Add a dict to `PACKS` in `assistant/packs.py`:

```python
dict(id="obs", name="OBS Studio", aliases=["obs"], processes=["obs64.exe"],
     install_names=["OBS Studio"], commands=[
    dict(id="record", desc="start or stop recording",
         phrases=[r"(?:start|stop) recording"], steps="ctrl+shift+r", say="Done.", anywhere=True),
    dict(id="scene", desc="switch to a scene by name",
         phrases=[r"switch (?:to )?scene (?P<arg>.+)"], steps="ctrl+shift+s | wait 0.4 | type {arg} | enter",
         say="Switched to {arg}."),
]),
```

| Field | Meaning |
|---|---|
| `processes` | Lowercase exe names (find them in Task Manager → Details) |
| `install_names` | Names in the Start menu; the pack shows as "online" when one is installed |
| `title_contains` | Only active when the window title contains this (e.g. YouTube) |
| `aliases` | Words that name the app in a command ("in obs") |
| `phrases` | Regexes that must **fully match** the normalized text; `(?P<arg>…)` captures a value |
| `steps` | `ctrl+shift+r` keys · `wait 0.5` · `type {arg}` · `url x://y` (browser address bar) · `call fn` (Python in `skills.SPECIALS`), separated by `|` |
| `anywhere` | Allowed while another app is in front (Jarvis brings this app forward first) |
| `confirm` | A question to ask before running |
| `needs_window` | `False` for commands that don't touch the window (e.g. reading settings files) |

Learned packs (from *"learn <app>"*) use the same format as JSON in `%APPDATA%\Jarvis\skills\*.json`. You can hand-write those too, without rebuilding.

## Tests you can run without a mic

```powershell
.\run.bat --text --mute --mode offline
```
Then type commands. Or check the matcher directly:
```powershell
.venv\Scripts\python.exe -c "from assistant.offline_brain import OfflineBrain; print(OfflineBrain('Jarvis').parse('set volume to 40'))"
```

## Tech used

[faster-whisper](https://github.com/SYSTRAN/faster-whisper) (offline STT) · [SpeechRecognition](https://github.com/Uberi/speech_recognition) (Google STT) · [openWakeWord](https://github.com/dscripka/openWakeWord) (wake word) · [edge-tts](https://github.com/rany2/edge-tts) (neural voice) · [pywebview](https://pywebview.flowrl.com/) (HUD window) · [uiautomation](https://github.com/yinkaisheng/Python-UIAutomation-for-Windows) (click anything) · [pycaw](https://github.com/AndreMiras/pycaw) (volume) · [psutil](https://github.com/giampaolo/psutil) (system stats) · [Anthropic SDK](https://github.com/anthropics/anthropic-sdk-python) (Claude) · [PyInstaller](https://pyinstaller.org/) (packaging)
