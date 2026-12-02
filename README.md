# J.A.R.V.I.S. for Windows

A desktop voice assistant with a live system HUD. It knows your installed apps and controls them by voice.

- **HUD**: CPU, memory, disk, battery, network graph, Wi-Fi, weather, volume, brightness, top processes, the active window and its commands, and a conversation log.
- **App skill packs**: Chrome/Edge/Brave (tabs, bookmarks, extensions, save page), YouTube, File Explorer, VS Code, Word, Excel, PowerPoint, Spotify, VLC, Teams, Zoom, Notepad.
- **Any app**: "what can I click" / "click Save" uses Windows UI Automation, so it works in software with no skill pack.
- **Learns**: with Claude, "learn <app>" writes a new skill pack for any installed app (saved in `%APPDATA%\Jarvis\skills`).

### Build the app

```powershell
.\build.ps1 -Shortcuts
```

This creates `dist\Jarvis\Jarvis.exe` (with the offline speech model inside) plus Desktop and Start Menu shortcuts. To use it on another laptop, copy the whole `dist\Jarvis` folder. Your API key stays in `%APPDATA%\Jarvis\.env` on this PC and is not in that folder. On the other laptop, put a key in `.env` next to `Jarvis.exe`.

Run from source: `.\run.bat` (HUD), `.\run.bat --console` (voice in the terminal), `.\run.bat --text` (typing).

---

# WinAssistent (details)

A voice assistant for Windows that works **offline** and gets smarter **online**.

| Part | Online | Offline |
|---|---|---|
| Wake word | — | openWakeWord ("hey Jarvis") + hotkey `Ctrl+Alt+Space` |
| Speech → text | Google speech (free, no key) | Whisper (`faster-whisper`) |
| Understanding | Claude (free-form requests, multi-step, general questions) | Fast built-in command matcher |
| Text → speech | Microsoft neural voice (`edge-tts`) | Built-in Windows voice |

It picks the best engine automatically and falls back to offline when the internet or an online service fails.

## Setup

```powershell
.\setup.ps1
```

Then open `.env` and paste your Anthropic API key (`ANTHROPIC_API_KEY=...`) to enable the Claude brain. Without a key everything still works with the offline command matcher.

The first run downloads the Whisper model (~150 MB) and the wake-word model (~5 MB). After that, offline mode needs no internet.

## Run

```powershell
.\run.bat                      # voice mode
.\run.bat --text               # type commands instead of speaking
.\run.bat --mode offline       # never use the internet
.\run.bat -c "volume 50"       # run one command and exit
```

Say **"Hey Jarvis"** or press **Ctrl+Alt+Space**, wait for the beep, then speak. A cheat sheet of commands is shown every time it starts.

### Run as administrator / start automatically

| File | What it does |
|---|---|
| `run_admin.bat` | Starts the assistant with admin rights (Windows asks once). Needed for the 🔒 commands and for controlling admin windows. |
| `install_autostart.bat` | Starts it as admin automatically 15 seconds after you sign in. |
| `uninstall_autostart.bat` | Turns auto-start off again. |

Even as admin, Windows never lets any program type your password on the lock screen or click "Yes" on UAC prompts.

## What it can do

51 actions. The full list of phrases is in [VOICE_COMMANDS.md](VOICE_COMMANDS.md).

- Apps, websites, folders, files (`find file resume`, `open my latest download`)
- Window control and keyboard shortcuts (minimize, snap, switch, copy/paste, tabs, zoom, scroll)
- Dictation: type anything by voice, with spoken punctuation
- Read selected text or the clipboard aloud (anything that looks like a secret key is hidden)
- Volume, media keys, brightness, Wi-Fi, Bluetooth, dark mode
- Time, date, battery, disk space, uptime, IP, weather
- Timers, reminders, alarms, notes, screenshots
- Maths, Wikipedia answers, word definitions, jokes
- Lock, sleep, restart, shut down, empty Recycle Bin (risky actions ask "are you sure?" first)
- With Claude: free-form requests ("make it quieter and open my downloads"), and general questions

## How a command flows

1. Hotkey or wake word → beep → record until you pause.
2. Speech → text (Google if online, otherwise Whisper).
3. Simple commands run instantly on the local matcher. Anything else goes to Claude (if online), which calls the same actions as tools.
4. The reply is spoken (neural voice online, Windows voice offline).

## Customize

- **`config.toml`**: name, mode, hotkey, wake word, languages, voices, Claude model/effort, your own app names.
- **Add a skill**: write a function in `assistant/actions.py` with the `@action(...)` decorator. Claude can use it immediately; add a pattern in `assistant/offline_brain.py` to make it work offline too.

## Notes

- Brightness works on laptop screens (and some external monitors).
- Run as a normal user. If a hotkey doesn't work inside an admin app, run the assistant as administrator.
- Claude requests use the `claude-opus-5-5` model at low effort for quick replies. Change `[claude]` in `config.toml` to tune speed vs. smarts.
