<div align="center">

<img src="docs/icon.png" width="110" alt="Jarvis icon">

# J.A.R.V.I.S. for Windows

**A voice assistant that controls your whole Windows PC, with a live Iron Man-style system HUD.**
Works fully offline. Gets smarter when you're online.

[![Download](https://img.shields.io/badge/Download-Jarvis%20for%20Windows-29e6ff?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/mrs1ddharthyadav/Jarvis/releases/latest)

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Offline ready](https://img.shields.io/badge/Offline-ready-3dffa8)
![Actions](https://img.shields.io/badge/PC%20actions-65-29e6ff)
![App commands](https://img.shields.io/badge/App%20commands-228-29e6ff)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

<img src="docs/hud.png" alt="Jarvis HUD showing system vitals, network, the arc reactor, active window commands and the conversation log" width="100%">

</div>

---

## Contents

- [What it does](#what-it-does)
- [Download and install (2 minutes)](#download-and-install-2-minutes)
- [First run: talking to Jarvis](#first-run-talking-to-jarvis)
- [Things to try](#things-to-try)
- [Turn on the online brain (optional)](#turn-on-the-online-brain-optional)
- [Common problems and fixes](#common-problems-and-fixes)
- [Privacy: what stays on your PC](#privacy-what-stays-on-your-pc)
- [System requirements](#system-requirements)
- [Uninstall](#uninstall)
- [Full documentation](#full-documentation)
- [Run from source / build it yourself](#run-from-source--build-it-yourself)

---

## What it does

| | |
|---|---|
| 🎙️ **Hands-free** | Say **"Hey Jarvis"**, press **Ctrl+Alt+Space**, or click the mic. Jarvis beeps, listens and replies out loud. |
| 🖥️ **Live HUD** | CPU, memory, disk, battery, per-core load, network graph, Wi-Fi, weather, volume, brightness, top processes, the window you're using, and a conversation log, updating every second. |
| 🧩 **Knows your apps** | It scans your PC for installed apps and loads **skill packs** for the ones it knows: Chrome, Edge, Brave, YouTube, File Explorer, VS Code, Word, Excel, PowerPoint, Spotify, VLC, Teams, Zoom and Notepad. |
| 🖱️ **Works in any app** | "What can I click?" reads the buttons, menus and tabs of whatever window is in front. "Click Save" presses one, even in apps without a skill pack. |
| ⚙️ **Controls Windows** | Apps, windows, tabs, volume, brightness, Wi-Fi, Bluetooth, dark mode, power plans, screenshots, timers, reminders, alarms, notes, dictation, lock, sleep, restart, shut down. |
| 🔌 **Offline first** | Wake word, speech recognition (Whisper) and every command work with no internet. Online, it switches to faster recognition, a natural neural voice and (optionally) Claude AI. |
| 🛡️ **Safe by default** | Risky actions (shutdown, emptying the Recycle Bin, removing extensions, turning off Bluetooth) always ask **"Are you sure?"** first. |

**A few things you can just say:**

> *"Bookmark this tab"* · *"Hide the bookmarks bar"* · *"Download this page"* · *"Switch to the Wikipedia tab"* · *"Remove the Grammarly extension"* · *"Make it bold"* · *"Start the slideshow"* · *"Mute myself"* · *"What can I click?"* · *"Click Save"* · *"Volume 40"* · *"Turn off Wi-Fi"* · *"Remind me in 20 minutes to drink water"* · *"Who is APJ Abdul Kalam?"* · *"What is 15 percent of 200?"* · *"Start dictation"*

---

## Download and install (2 minutes)

1. **Download** `Jarvis-Windows-v1.0.0.zip` from the **[latest release](https://github.com/mrs1ddharthyadav/Jarvis/releases/latest)** (about 320 MB, because the offline speech model is included).
2. **Unzip it** to a permanent place, for example `C:\Jarvis` or your `Documents` folder.
   *Right-click the zip → **Extract All…** Don't run it from inside the zip.*
3. Open the **`Jarvis`** folder and double-click **`Jarvis.exe`**.
4. **"Windows protected your PC"?** Click **More info → Run anyway**. This appears because the app isn't code-signed (a paid certificate). It's a normal warning for free, open-source apps. [Details](docs/TROUBLESHOOTING.md#windows-protected-your-pc--smartscreen)
5. Wait about **20–40 seconds** on the first start while the speech engine loads. Jarvis says: *"Good evening. Jarvis is online and all systems are running."*

**Optional:** right-click `Jarvis.exe` → **Send to → Desktop (create shortcut)** so you can start it from your desktop.

> 💡 Nothing is installed into Windows. Everything lives in that folder, plus a small settings folder at `%APPDATA%\Jarvis`.

---

## First run: talking to Jarvis

1. **Activate it** in one of three ways:
   - Say **"Hey Jarvis"** (wake word, works offline)
   - Press **Ctrl + Alt + Space** from anywhere in Windows
   - Click the **mic button** in the HUD
2. Wait for the **beep**, then speak normally. Jarvis stops listening when you pause for about a second.
3. Or **type** a command into the box at the bottom of the HUD and press **EXECUTE**.

**Reading the HUD**

| Area | What it shows |
|---|---|
| Top bar | Clock, internet status, which brain is active (local or Claude), admin status, microphone |
| Left | System vitals (CPU/RAM/disk/battery gauges, per-core load), network speed graph, Wi-Fi and IP, weather, volume and brightness |
| Center | The arc reactor shows Jarvis's state: **ONLINE** (idle), **LISTENING**, **PROCESSING**, **SPEAKING**. Below it: what you said, the command box, quick commands and loaded skill packs |
| Right | **Active window**: the app you're using and buttons for its commands (click one to run it). **Comms log**: the conversation. **Top processes**: what's using your CPU |

Click the **USER** badge in the top bar to restart Jarvis **as administrator** (needed for a few "fix my PC" commands).

---

## Things to try

| Category | Say… |
|---|---|
| **Apps** | open chrome · close spotify · switch to excel · list open windows · do I have VLC installed |
| **Browser** | bookmark this tab · hide bookmarks · download this page · switch to the YouTube tab · go to tab 3 · reopen closed tab · list my extensions · remove the X extension · open incognito |
| **YouTube** *(tab in front)* | pause · skip ahead · captions · theater mode · next video · speed up |
| **Office** | bold · center · bigger font · word count · autosum · insert row · start the slideshow · next slide |
| **Any app** | what can I click · click file · click the settings button |
| **Windows** | show desktop · snap left · maximize · copy · paste · undo · save · scroll down · new tab · zoom in |
| **Settings** | volume 50 · mute · brightness 70 · turn off wifi · turn on bluetooth · dark mode · power saver mode |
| **Files** | open downloads · open my latest download · find file resume · empty the recycle bin |
| **Info** | what time is it · battery · system status · how much disk space · weather in Delhi · what's my IP |
| **Productivity** | set a timer for 5 minutes · remind me in 20 minutes to stretch · wake me up at 7 am · take a note buy milk · take a screenshot · start dictation |
| **Knowledge** | what is 25 times 4 · who is Virat Kohli · define serendipity · tell me a joke |
| **Fix my PC** | fix internet · clean temp files · kill frozen apps · restart taskbar · restart audio |
| **Power** | lock · sleep · restart · shut down · cancel shutdown |

📖 **[All commands → VOICE_COMMANDS.md](VOICE_COMMANDS.md)** (or say **"show commands"**)

---

## Turn on the online brain (optional)

Without it, Jarvis understands the commands above. With **Claude** (Anthropic's AI), it also understands free-form requests (*"make it quieter and open my downloads"*), multi-step tasks and general questions, and it can **learn new apps** (*"learn Photoshop"*).

1. Create an API key at **[platform.claude.com](https://platform.claude.com/settings/keys)** and add credits (it's pay-per-use; voice commands cost fractions of a cent).
2. In the `Jarvis` folder, create a file named **`.env`** (with the dot, no `.txt`) containing:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   ```
   Easiest way: copy `.env.example`, rename the copy to `.env`, and paste your key after the `=`.
3. Restart Jarvis. The top bar changes from **LOCAL CORE** to **CLAUDE**.

> 🔒 Never share your `.env` file or post your key online. Anyone with it can spend your credits.

---

## Common problems and fixes

The top 10 are below. **[See the full troubleshooting guide →](docs/TROUBLESHOOTING.md)**

| Problem | Fix |
|---|---|
| **"Windows protected your PC"** | Click **More info → Run anyway**. The app isn't code-signed. [More](docs/TROUBLESHOOTING.md#windows-protected-your-pc--smartscreen) |
| **Antivirus deletes or blocks Jarvis.exe** | A false positive common with Python-built apps. Restore it and add the `Jarvis` folder as an exclusion. [More](docs/TROUBLESHOOTING.md#antivirus-blocks-or-deletes-jarvisexe) |
| **Window opens blank or doesn't open** | Install the free [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) (already on Windows 11). [More](docs/TROUBLESHOOTING.md#the-window-is-blank-black-or-never-opens) |
| **"Sorry, I didn't catch that" every time** | The mic is too quiet or the wrong one. Set `mic_gain = 4` or pick a mic with `input_device` in `config.toml`. [More](docs/TROUBLESHOOTING.md#it-never-hears-me--sorry-i-didnt-catch-that) |
| **No microphone found** | Settings → Privacy & security → Microphone → turn on **Let desktop apps access your microphone**. [More](docs/TROUBLESHOOTING.md#no-microphone--mic-shows-no-mic) |
| **"Hey Jarvis" doesn't work** | Speak clearly and a little louder, or lower `wake_threshold` to `0.35`. The hotkey always works. [More](docs/TROUBLESHOOTING.md#the-wake-word-hey-jarvis-doesnt-respond) |
| **Hotkey does nothing in some windows** | Windows blocks normal apps from admin windows. Start Jarvis as admin (click **USER**). [More](docs/TROUBLESHOOTING.md#the-hotkey-doesnt-work) |
| **First start takes long** | Normal: 20–40 s to load the offline speech engine. Later starts are faster. |
| **"My online brain isn't working… no credits"** | Your Anthropic account needs credits. Everything else still works offline. [More](docs/TROUBLESHOOTING.md#claude-online-brain-problems) |
| **App commands don't work** (e.g. "bookmark this tab") | The app must be open. Click its window once, then try again. [More](docs/TROUBLESHOOTING.md#app-commands-bookmark-this-tab-bold-dont-work) |

**Still stuck?** Check the log at `%APPDATA%\Jarvis\jarvis.log` (paste that into the Explorer address bar), then [open an issue](https://github.com/mrs1ddharthyadav/Jarvis/issues) with the error lines.

---

## Privacy: what stays on your PC

| Feature | Where it runs |
|---|---|
| Wake word, offline speech recognition, all PC and app commands, HUD | **On your PC only** |
| Online speech recognition | Your recorded command (after the beep) goes to Google's free speech service. Switch to offline with `mode = "offline"`. |
| Neural voice | The reply text goes to Microsoft's text-to-speech service. Turn off with `online_tts = false`. |
| Claude brain *(only if you add a key)* | Your spoken command and the tool results go to Anthropic. |
| Weather / Wikipedia / dictionary | Only the city, topic or word you asked about. |

Jarvis never records in the background. Only the wake-word detector listens, locally, and audio is captured only after the beep. Set `mode = "offline"` in `config.toml` and Jarvis never uses the internet at all.

---

## System requirements

- **Windows 10 (version 1903+) or Windows 11**, 64-bit
- **4 GB RAM** minimum (8 GB recommended), about **1 GB** free disk space
- A **microphone** (laptop mic, USB mic or headset). Bluetooth headsets work but are quieter; see [tips](docs/TROUBLESHOOTING.md#bluetooth-headset-mic-is-very-quiet)
- **Microsoft Edge WebView2 Runtime** (built into Windows 11 and most up-to-date Windows 10 PCs)
- Internet is **optional**

---

## Uninstall

1. Close Jarvis (say **"goodbye"** or click ✕).
2. If you enabled auto-start: run `uninstall_autostart.bat` (source version), or delete the **WinAssistent** task in Task Scheduler.
3. Delete the `Jarvis` folder.
4. Delete `%APPDATA%\Jarvis` (settings, learned skills, log, and your key if stored there).

---

## Full documentation

| Guide | What's inside |
|---|---|
| 📘 **[User Guide](docs/USER_GUIDE.md)** | Every feature explained, all settings in `config.toml`, admin mode, auto-start, app skills, learning new apps, dictation, tips |
| 🛠️ **[Troubleshooting](docs/TROUBLESHOOTING.md)** | 30+ problems with step-by-step fixes: install, mic, wake word, voice, apps, Wi-Fi, Claude, performance |
| 🗣️ **[Voice Commands](VOICE_COMMANDS.md)** | The complete list of phrases |
| 👩‍💻 **[Developer Guide](docs/DEVELOPER.md)** | Run from source, build `Jarvis.exe`, project structure, add your own commands and skill packs |
| 🤝 **[Contributing](CONTRIBUTING.md)** | How to report bugs, request apps, and send improvements |
| 📝 **[Changelog](CHANGELOG.md)** | What's new in each version |

---

## Run from source / build it yourself

```powershell
git clone https://github.com/mrs1ddharthyadav/Jarvis.git
cd Jarvis
.\setup.ps1          # creates .venv with Python 3.12 and installs everything
.\run.bat            # starts the HUD
.\build.ps1          # builds dist\Jarvis\Jarvis.exe
```

Details, options and how to add features: **[Developer Guide](docs/DEVELOPER.md)**.

---

<div align="center">

Built with Python · faster-whisper · openWakeWord · pywebview · Windows UI Automation · Claude

Released under the [MIT License](LICENSE). Free to use, modify and share; keep the copyright notice.

*If Jarvis is useful to you, give the repo a ⭐. It helps others find it.*

</div>
