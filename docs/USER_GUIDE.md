# Jarvis User Guide

Everything Jarvis can do, and how to set it up the way you like.

**Contents**

1. [How Jarvis works](#1-how-jarvis-works)
2. [Starting and stopping](#2-starting-and-stopping)
3. [Talking to Jarvis](#3-talking-to-jarvis)
4. [The HUD, panel by panel](#4-the-hud-panel-by-panel)
5. [Controlling your apps (skill packs)](#5-controlling-your-apps-skill-packs)
6. [Controlling any app (click anything)](#6-controlling-any-app-click-anything)
7. [Windows controls](#7-windows-controls)
8. [Typing by voice (dictation)](#8-typing-by-voice-dictation)
9. [Timers, reminders, alarms and notes](#9-timers-reminders-alarms-and-notes)
10. ["Fix my PC" commands and admin mode](#10-fix-my-pc-commands-and-admin-mode)
11. [Safety: what Jarvis asks before doing](#11-safety-what-jarvis-asks-before-doing)
12. [The online brain (Claude) and learning new apps](#12-the-online-brain-claude-and-learning-new-apps)
13. [Settings reference (`config.toml`)](#13-settings-reference-configtoml)
14. [Start Jarvis automatically](#14-start-jarvis-automatically)
15. [Using Jarvis on another PC](#15-using-jarvis-on-another-pc)
16. [Files and folders Jarvis uses](#16-files-and-folders-jarvis-uses)
17. [Tips for best results](#17-tips-for-best-results)

---

## 1. How Jarvis works

Every command goes through the same five steps:

```
 Activate          Listen              Understand                Act                 Reply
 ─────────         ──────────          ───────────────           ──────────          ─────────
 "Hey Jarvis"  →   record until    →   1. app skill packs    →   run the action  →   speak +
 Ctrl+Alt+Space    you pause           2. built-in commands      in Windows or       show in
 mic button                            3. Claude (if online)     the right app       the HUD
 typed command     Google (online)
                   Whisper (offline)
```

- **Offline** (no internet, or `mode = "offline"`): Whisper recognizes speech on your PC, the built-in command matcher understands it, and the Windows voice replies.
- **Online**: Google recognizes speech (faster, handles accents well), simple commands still run instantly on your PC, anything else goes to Claude (if you added a key), and a Microsoft neural voice replies.
- If anything online fails, Jarvis automatically falls back to offline.

---

## 2. Starting and stopping

| To… | Do this |
|---|---|
| Start | Double-click `Jarvis.exe` (or your shortcut) |
| Start as administrator | Right-click `Jarvis.exe` → **Run as administrator**, or click the **USER** badge in the HUD |
| Minimize / maximize | The **—** and **▢** buttons, top right. Drag the top bar to move the window |
| Stop | Say **"goodbye"** or **"exit"**, or click **✕** |

The first start takes 20–40 seconds while the offline speech engine loads. The reactor shows **BOOTING**, then **ONLINE** when ready.

**Command-line options** (for shortcuts or a terminal):

| Option | Effect |
|---|---|
| `--mute` | Show replies without speaking them |
| `--mode offline` | Never use the internet (overrides `config.toml`) |
| `--mode online` | Prefer online services |
| `--config path\to\file.toml` | Use a different settings file |
| `--mic-test` | Live microphone level meter (source version, in a terminal) |
| `--debug` | Open the HUD with web developer tools |

---

## 3. Talking to Jarvis

**Three ways to activate:**

1. **Wake word:** say **"Hey Jarvis"**. Detection runs entirely on your PC.
2. **Hotkey:** **Ctrl + Alt + Space** from any app (change it in `config.toml`).
3. **Mic button** in the HUD.

After the **beep**, speak your command. Jarvis stops recording after about 1 second of silence (`silence_seconds`), or after 12 seconds at most (`max_seconds`). A lower beep means it stopped listening.

**You can also type** commands in the HUD's command box, or click the quick-command buttons under it.

**Speaking tips:**

- Start your command right after the beep.
- Natural phrasing works: *"Jarvis, can you please open Chrome"* becomes "open chrome".
- Name the app to be specific: *"new tab in Edge"*, *"bookmark this tab in Chrome"*.
- Confirmation questions accept *yes, yeah, sure, okay, go ahead, haan* or *no*. If you typed the command, the HUD shows **YES / NO** buttons instead.

---

## 4. The HUD, panel by panel

| Panel | Details |
|---|---|
| **Top bar** | Clock and date. **ONLINE/OFFLINE** internet status. **LOCAL CORE / CLAUDE** shows which brain is active (hover for the reason if Claude is off). **USER/ADMIN** (click USER to restart as admin). **Mic**: which microphone Jarvis is using. |
| **System vitals** | Gauges for CPU, memory, disk C: and battery (amber above 65%, red above 85%; battery inverted). Bars show load per CPU thread. Below: clock speed, memory, storage, power state, uptime. |
| **Network** | Download and upload speed, a 60-second traffic graph (cyan = down, amber = up), Wi-Fi name and signal, local IP. |
| **Environment** | Weather for your city (online), volume and brightness levels, number of open windows, number of installed apps. |
| **Arc reactor** | Jarvis's state: **ONLINE** (idle), **LISTENING** (speak now), **PROCESSING** (understanding/acting), **SPEAKING**. |
| **Command box** | Type any command and press **EXECUTE** or Enter. The mic button starts listening. |
| **Quick commands** | One-click common commands. |
| **Skills online** | Skill packs loaded for apps installed on this PC, with how many commands each has. Green ones were learned with Claude. |
| **Active window** | The app you're using right now, its window title, and buttons for that app's commands. Click one to run it in that app. |
| **Comms log** | Everything you said and everything Jarvis replied. |
| **Top processes** | The six programs using the most CPU, with their memory use. |

---

## 5. Controlling your apps (skill packs)

On startup, Jarvis scans every app installed on your PC (including Microsoft Store apps) and loads **skill packs** for the ones it knows.

**How Jarvis picks the right app:**

1. **If you name it** ("*bookmark this tab in Chrome*"), it uses that app.
2. **Otherwise it uses the app in front.** "*Bold*" works in Word, "*next tab*" in your browser.
3. **Clear app commands work from anywhere.** "*Hide bookmarks*" or "*mute myself*" while you're in another app: Jarvis brings the right window forward, does it, and tells you.
4. If the app isn't open, Jarvis says so (*"Microsoft PowerPoint isn't open"*).

**Built-in packs:**

| App | Highlights |
|---|---|
| **Chrome, Edge, Brave** (41 each) | bookmark this tab / all tabs · hide or show bookmarks bar (checks its current state) · download/save this page (straight to Downloads) · switch to *name* tab · tab 1–8 / last tab · reopen closed tab · duplicate tab · incognito · copy link · go to *site.com* · find *text* on page · history · downloads · clear browsing data · passwords · **list my extensions** · **remove the *name* extension** · dev tools |
| **YouTube** (12) | pause/play · skip ahead/back · full screen · theater mode · captions · next video · faster/slower · restart · miniplayer *(a YouTube tab must be the active tab)* |
| **File Explorer** (15) | new folder · rename · go up · search for *x* · properties · details/large icons · show/hide hidden files · show/hide file extensions · delete selected *(asks first)* |
| **VS Code** (15) | command palette · open file *x* · terminal · sidebar · format document · comment lines · save all · split editor · go to line *n* · search project · run · zen mode |
| **Word** (16) | bold · italic · underline · align left/center/right/justify · bigger/smaller font · heading · bullets · page break · word count · spelling · save as |
| **Excel** (11) | autosum · new sheet · filters · insert/delete row · today's date · format cells · make a chart · next/previous sheet |
| **PowerPoint** (5 + 4 in slideshow) | start the slideshow · from this slide · new slide · next/previous · black screen · end slideshow |
| **Spotify** (6) | like this song · shuffle · repeat · search for *x* · volume |
| **VLC** (8) | play/pause · full screen · skip · faster/slower · subtitles · snapshot |
| **Teams / Zoom** (4 / 5) | mute myself · camera on/off · raise hand · share screen · leave meeting *(Teams asks first)* |
| **Notepad** (4) | new tab · close tab · insert time and date · save as |

**Removing a browser extension:** say *"list my extensions"* to hear their exact names, then *"remove the Cookie Editor extension"*. Jarvis asks you to confirm, opens the extension's page and clicks Remove. If the browser layout has changed, it leaves the page open for you to click **Remove** yourself.

---

## 6. Controlling any app (click anything)

For apps without a skill pack, Jarvis reads the window through **Windows UI Automation** (the same technology screen readers use):

| Say | What happens |
|---|---|
| **"What can I click?"** | Reads out the buttons, menus, tabs and links in the front window |
| **"Click save"** / **"click the file menu"** / **"press OK"** | Finds the best-matching element and presses it, without moving your mouse |
| **"Switch to Excel"** / **"go to notepad"** / **"bring up the budget window"** | Brings that window to the front (by app name or words in its title) |
| **"List open windows"** | Names the windows that are open |
| **"Press ctrl shift escape"** | Presses any key combination |

**Tips:** names don't have to be exact; *"click download"* matches a button called "Download file". If nothing matches, ask *"what can I click"* first. Some apps (games, some Java apps) don't expose their buttons to Windows, so this won't work there.

---

## 7. Windows controls

| Area | Commands |
|---|---|
| **Apps** | open/close *any app* · open youtube/gmail/github/instagram (websites) · open *site.com* |
| **Windows** | show desktop · minimize · maximize · snap left/right · switch window · show all windows · close this window · full screen |
| **Editing** | copy · paste · cut · undo · redo · select all · save · print · find on page · press enter/escape/space/backspace · delete that |
| **Browsing** | new tab · close tab · next/previous tab · refresh · go back/forward · zoom in/out/reset |
| **Scrolling** | scroll up/down · scroll down a lot · page down · go to the top/bottom |
| **Panels** | start menu · windows search · notifications · quick settings · emoji panel · clipboard history · snip the screen · project screen · voice typing |
| **Sound** | volume 50 · volume up/down · louder/quieter · mute/unmute · pause/play · next/previous song |
| **Display** | brightness 70 · brighter/dimmer · dark mode · light mode · take a screenshot (saved to Pictures\Screenshots) |
| **Connections** | turn on/off wifi · turn on/off bluetooth · is wifi on · wifi/bluetooth settings |
| **Folders** | open downloads/documents/desktop/pictures/music/videos · open my latest download · find file *name* · open/empty recycle bin |
| **Info** | time · date · battery · system status · disk space · uptime · my IP · weather (in *city*) |
| **Settings pages** | wifi/bluetooth/display/sound/battery/update/apps/privacy/notifications/wallpaper/storage/mouse/keyboard/language settings |
| **Power** | lock · sleep · restart · shut down (15-second delay) · cancel shutdown · power saver/balanced/high performance mode |

---

## 8. Typing by voice (dictation)

1. Click where you want the text (an email, a document, a chat box).
2. Say **"start dictation"**.
3. Speak naturally. After each pause, Jarvis types what you said.

| Say | Types |
|---|---|
| comma · full stop / period · question mark · exclamation mark · colon | , . ? ! : |
| new line · new paragraph | line breaks |
| delete that / undo that | undoes the last sentence |
| **stop dictation** | ends dictation |

Dictation also ends after three silent turns in a row. For a single line, use **"type hello how are you"**.

---

## 9. Timers, reminders, alarms and notes

| Say | Result |
|---|---|
| set a timer for 5 minutes · 10 minute timer | Beeps and announces when time is up |
| remind me in 20 minutes to drink water · remind me to call mom in 2 hours | Beeps and says *"Reminder: drink water"* |
| set alarm for 7 30 am · wake me up at 6 pm | Rings at that time (tomorrow if it has already passed today) |
| take a note buy milk · remember that the meeting is at 4 | Saves to `Documents\assistant_notes.txt` with the date and time |
| read my notes | Reads your 5 latest notes |

⚠️ Timers, reminders and alarms only ring **while Jarvis is running**, and they're forgotten if you close it.

---

## 10. "Fix my PC" commands and admin mode

| Say | What it does | Admin needed |
|---|---|---|
| fix internet | Flushes the DNS cache (and renews your IP address as admin) | partly |
| restart wifi adapter | Turns the Wi-Fi adapter off and on | ✅ |
| clean temp files | Deletes temporary files older than 1 hour (and Windows Temp as admin), and says how much space was freed | partly |
| kill frozen apps | Force-closes apps that are *Not Responding* | ❌ |
| restart taskbar | Restarts Windows Explorer when the taskbar or Start menu freezes | ❌ |
| restart audio | Restarts the Windows audio service | ✅ |
| power saver / balanced / high performance mode | Switches the power plan (if your laptop has it) | ❌ |

**Running as administrator:** click **USER** in the HUD, or right-click `Jarvis.exe` → **Run as administrator**. Windows asks once.

**What admin can never do, by Windows design:** type your password on the lock screen, unlock the PC, or click "Yes" on a UAC prompt.

---

## 11. Safety: what Jarvis asks before doing

These always ask **"Are you sure?"** first (by voice, or with YES/NO buttons if you typed the command):

- Shut down, restart, sleep (shutdown and restart also wait 15 seconds; say *"cancel shutdown"*)
- Empty the Recycle Bin
- Remove a browser extension
- Turn off Bluetooth (it would disconnect a Bluetooth headset and its mic)
- Delete files in File Explorer
- Restart the Wi-Fi adapter, fix internet, clean temp files, kill frozen apps, restart taskbar or audio
- Leave a Teams meeting

Other protections:

- Jarvis won't close core Windows processes (like `explorer.exe` or `winlogon.exe`) with *"close …"*.
- Closing an app asks it politely, so unsaved-work prompts still appear.
- When reading the clipboard or selected text aloud, anything that looks like a password or API key is replaced with *"hidden secret"*.
- `mode = "offline"` blocks every internet feature, including Wikipedia and weather.

---

## 12. The online brain (Claude) and learning new apps

With an Anthropic API key (see the [README](../README.md#turn-on-the-online-brain-optional)), Jarvis gains:

- **Free-form requests**: *"make it quieter and open my downloads"*, *"close everything except Chrome"*.
- **Multi-step tasks**: Claude chains Jarvis's tools (app commands, clicking, key presses, switching windows).
- **General questions**: facts, explanations, maths, advice, in short spoken answers.
- **Conversation memory**: it remembers context for 5 minutes (`memory_minutes`).
- **Learning new apps**: say **"learn *app name*"** (e.g. *"learn Photoshop"*). Claude writes a skill pack of that app's real keyboard shortcuts, Jarvis checks it for safety, and saves it to `%APPDATA%\Jarvis\skills`. It then **works offline forever** and shows in green under *Skills online*.

Simple commands still run instantly on your PC even when Claude is on (`prefer_local_for_simple = true`), so they're fast and free.

**Cost:** you pay Anthropic per use. Typical voice commands cost a fraction of a cent; learning an app costs a few cents. If your credits run out, Jarvis says so once and continues offline.

---

## 13. Settings reference (`config.toml`)

Open `config.toml` (next to `Jarvis.exe`) in Notepad, change values, save, and **restart Jarvis**.

### `[assistant]`
| Setting | Default | Meaning |
|---|---|---|
| `name` | `"Jarvis"` | Name used in replies and the HUD (the wake word stays "hey jarvis") |
| `mode` | `"auto"` | `auto` = online when possible · `online` = prefer online · `offline` = never use the internet |
| `prefer_local_for_simple` | `true` | Run simple commands locally even when Claude is available |

### `[activation]`
| Setting | Default | Meaning |
|---|---|---|
| `hotkey` | `"ctrl+alt+space"` | Global shortcut to start listening, e.g. `"ctrl+shift+j"`, `"f9"` |
| `wake_word` | `true` | Listen for the spoken wake word |
| `wake_word_model` | `"hey_jarvis"` | Also available: `"alexa"`, `"hey_mycroft"`, `"hey_rhasspy"` |
| `wake_threshold` | `0.5` | Lower (0.3–0.4) = triggers more easily; higher (0.6–0.7) = fewer false triggers |

### `[speech]`
| Setting | Default | Meaning |
|---|---|---|
| `input_device` | `""` | Part of a microphone's name, e.g. `"Microphone Array"` (laptop) or `"Headset"`. Empty = Windows default |
| `mic_gain` | `3.0` | Boost for quiet microphones (1 = none, 3–6 for Bluetooth headsets) |
| `language` | `"en-IN"` | Online recognition language: `en-US`, `en-GB`, `hi-IN`, … |
| `offline_model` | `"base.en"` | Whisper model: `tiny.en` (fastest), `base.en`, `small.en` (most accurate, slower). Non-`.en` versions are multilingual |
| `offline_language` | `"en"` | Language hint for Whisper (`""` = auto-detect, multilingual models only) |
| `silence_seconds` | `1.0` | Pause length that ends your command. Raise to 1.5 if it cuts you off |
| `max_seconds` | `12` | Longest a single command can be |
| `energy_threshold` | `0` | Loudness that counts as speech. `0` = measure the room at startup |

### `[voice]`
| Setting | Default | Meaning |
|---|---|---|
| `online_tts` | `true` | Use the natural Microsoft neural voice when online |
| `online_voice` | `"en-IN-NeerjaNeural"` | Try `en-US-GuyNeural`, `en-GB-RyanNeural` (very Jarvis), `en-US-AriaNeural`, `hi-IN-MadhurNeural` |
| `offline_rate` | `1` | Windows voice speed, −10 to 10 |

### `[claude]`
| Setting | Default | Meaning |
|---|---|---|
| `model` | `"claude-opus-5-5"` | Claude model |
| `effort` | `"low"` | `low` = fastest replies (best for voice) · `medium` / `high` = more careful |
| `memory_minutes` | `5` | Forget the conversation after this many idle minutes |

### `[weather]`
| Setting | Default | Meaning |
|---|---|---|
| `city` | `""` | Your city for weather. Empty = guessed from your internet connection |

### `[apps]`
Your own names for apps:
```toml
[apps]
"my editor" = "C:\\Program Files\\Notepad++\\notepad++.exe"
"work chat" = "msteams:"
```
Then say *"open my editor"*. Use double backslashes in paths.

---

## 14. Start Jarvis automatically

**Option A, Startup folder (simplest, normal rights):**
1. Press **Win + R**, type `shell:startup`, press Enter.
2. Right-click inside that folder → **New → Shortcut** → browse to `Jarvis.exe` → Finish.

**Option B, as administrator at sign-in:** open **Task Scheduler** → **Create Task**:
- General: name `Jarvis`, tick **Run with highest privileges**
- Triggers: **At log on** (add a 15-second delay so Bluetooth devices connect first)
- Actions: **Start a program** → `Jarvis.exe`, and set **Start in** to the Jarvis folder
- Settings: untick **Stop the task if it runs longer than…**

*(If you run from source, `install_autostart.bat` does Option B for you, and `uninstall_autostart.bat` removes it.)*

---

## 15. Using Jarvis on another PC

Copy the whole `Jarvis` folder (or download the release zip again) to the other PC and run `Jarvis.exe`. The offline speech model is included, so it works without internet.

What does **not** travel with the folder:
- Your API key (it's stored in `%APPDATA%\Jarvis\.env` on the original PC). Add a `.env` file next to `Jarvis.exe` on the new PC.
- Skills learned with Claude (`%APPDATA%\Jarvis\skills`). Copy that folder over to keep them.

Jarvis scans the new PC's apps on first start and loads the right skill packs automatically.

---

## 16. Files and folders Jarvis uses

| Location | Contents |
|---|---|
| `Jarvis\Jarvis.exe` | The app |
| `Jarvis\config.toml` | Your settings |
| `Jarvis\.env` | Your API key (optional; you create it) |
| `Jarvis\models\` | Offline speech model |
| `Jarvis\VOICE_COMMANDS.md` | Command list ("show commands" opens it) |
| `%APPDATA%\Jarvis\jarvis.log` | Log of the last session (attach it when reporting problems) |
| `%APPDATA%\Jarvis\installed_apps.json` | Cache of your installed apps |
| `%APPDATA%\Jarvis\skills\` | Skill packs learned with Claude |
| `%APPDATA%\Jarvis\.env` | API key copied there by the build script (source version) |
| `Documents\assistant_notes.txt` | Your voice notes |
| `Pictures\Screenshots\` | Screenshots taken by voice |

---

## 17. Tips for best results

- **Use a decent microphone.** A USB mic or a wired headset beats a Bluetooth headset (Bluetooth mics switch to low-quality "hands-free" mode).
- **Speak right after the beep** and pause briefly when you're done.
- **Keep the app you mean in front** for short commands like "bold" or "next".
- **Name the app** when two could match: *"new tab in Edge"*.
- **Check the comms log.** If Jarvis misheard you, you'll see exactly what it heard.
- **Prefer the hotkey in noisy rooms**, and raise `wake_threshold` if the wake word triggers by itself.
- **Choose a voice you like** with `online_voice`. `en-GB-RyanNeural` sounds the most like the movies.
