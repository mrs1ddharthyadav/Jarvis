# Troubleshooting

Find your problem below. Each one has the cause and a step-by-step fix.

**First, check the log.** Paste `%APPDATA%\Jarvis\jarvis.log` into the File Explorer address bar and press Enter. It records everything from the last session, including errors. When you ask for help, include the last 20–30 lines.

**Quick jump:**
[Install & startup](#install--startup) · [Microphone & hearing](#microphone--hearing) · [Wake word & hotkey](#wake-word--hotkey) · [Voice & speaking](#voice--speaking) · [App & PC commands](#app--pc-commands) · [Online features](#online-features) · [Performance](#performance) · [Running from source](#running-from-source) · [Getting help](#getting-help)

---

## Install & startup

### "Windows protected your PC" / SmartScreen

**Why:** `Jarvis.exe` isn't signed with a paid code-signing certificate, so Windows doesn't recognize the publisher yet. This is normal for free, open-source apps.

**Fix:**
1. In the blue window, click **More info**.
2. Click **Run anyway**.

Windows remembers your choice for this copy. If you'd rather not trust a downloaded `.exe`, you can [run from source](DEVELOPER.md#run-from-source) instead and read every line of code first.

### Antivirus blocks or deletes Jarvis.exe

**Why:** Jarvis is built with PyInstaller, and some antivirus engines flag *all* PyInstaller apps as suspicious (a well-known false positive). Jarvis also uses a keyboard hook (for the hotkey) and UI Automation, which can look unusual to heuristics.

**Fix (Windows Security):**
1. Open **Windows Security → Virus & threat protection → Protection history**.
2. Find the Jarvis item → **Actions → Restore** (or **Allow on device**).
3. Go to **Virus & threat protection settings → Manage settings → Exclusions → Add or remove exclusions → Add an exclusion → Folder**, and choose your `Jarvis` folder.

For other antivirus software (McAfee, Avast, Norton…), look for "Quarantine" and "Exclusions" in its settings.

### "Windows cannot find Jarvis.exe" / it closes instantly

- **Make sure you extracted the zip.** Running from inside a zip doesn't work. Right-click the zip → **Extract All…**, then run `Jarvis.exe` from the extracted folder.
- **Keep the folder together.** `Jarvis.exe` needs the `_internal` and `models` folders next to it. Don't move `Jarvis.exe` alone; make a shortcut instead (right-click → **Send to → Desktop**).
- Check `%APPDATA%\Jarvis\jarvis.log` for an error.

### The window is blank, black, or never opens

**Why:** the HUD uses **Microsoft Edge WebView2**, which is built into Windows 11 but can be missing on older Windows 10.

**Fix:**
1. Download the **Evergreen Bootstrapper** from the [WebView2 Runtime page](https://developer.microsoft.com/microsoft-edge/webview2/) and install it.
2. Start Jarvis again.

If it's still blank: update your graphics driver, and check that `Jarvis\_internal\assistant\web\index.html` exists (re-extract the zip if it doesn't).

### It's stuck on "BOOTING" / first start is slow

**Normal:** 20–40 seconds on the first start while the offline speech engine (Whisper) and wake-word model load. Later starts are faster.

**If it's stuck for over 2 minutes:**
- Check the log for errors.
- Low-RAM PCs (4 GB): close other apps, or switch to a lighter model with `offline_model = "tiny.en"` in `config.toml`.
- If your antivirus is scanning the hundreds of files in `_internal`, add the folder exclusion described above.

### Settings changes don't take effect

- **Restart Jarvis** after editing `config.toml`.
- Edit the `config.toml` **next to `Jarvis.exe`**, not a copy somewhere else.
- Keep the quotes: `hotkey = "ctrl+shift+j"`, not `hotkey = ctrl+shift+j`.
- Use double backslashes in paths: `"C:\\Tools\\app.exe"`.
- If you broke the file, re-copy it from the release zip.

---

## Microphone & hearing

### No microphone / mic shows "NO MIC"

**Fix:**
1. **Settings → Privacy & security → Microphone**:
   - turn on **Microphone access**
   - turn on **Let apps access your microphone**
   - scroll down and turn on **Let desktop apps access your microphone**
2. **Settings → System → Sound → Input**: make sure a microphone is selected and the level bar moves when you talk.
3. Plug in the headset **before** starting Jarvis, or restart Jarvis after connecting it.
4. Restart Jarvis.

### It never hears me / "Sorry, I didn't catch that"

**Why:** the mic signal is too quiet for the speech detector, or Jarvis is listening to the wrong mic.

**Fix:**
1. Look at the **mic name** in the HUD's top bar. Is it the mic you're using?
2. To choose a mic, set part of its name in `config.toml`:
   ```toml
   [speech]
   input_device = "Microphone Array"   # laptop's built-in mic
   # input_device = "Headset"          # your headset
   ```
3. If it's quiet, raise the boost: `mic_gain = 4` (up to `6`).
4. In **Settings → System → Sound → Input → your mic → Properties**, set the input volume to 80–100%.
5. Start speaking **right after the beep**. If you wait 6 seconds, Jarvis gives up.
6. Running from source? `.\run.bat --mic-test` shows a live level meter; you should see **SPEECH** when you talk.

### It cuts me off mid-sentence

Raise the pause it waits for: `silence_seconds = 1.5` (or `2.0`) in `[speech]`.

### It keeps listening after I stop talking

Background noise (fan, TV, AC) is louder than the speech threshold.
- Move away from the noise, or use a headset.
- Set a fixed threshold: `energy_threshold = 500` (raise until it stops in time). `0` means auto.
- Lower `mic_gain`.

### It mishears what I say

- **Online** (Google): set your accent's language code, e.g. `language = "en-IN"` (India), `"en-US"`, `"en-GB"`, or `"hi-IN"` for Hindi.
- **Offline** (Whisper): use a more accurate model, `offline_model = "small.en"` (slower, needs about 1 GB RAM). On first use, it downloads once and then works offline.
- Check the **comms log** to see exactly what Jarvis heard.
- Speak a little slower, and keep the mic 10–20 cm from your mouth.

### Bluetooth headset mic is very quiet

**Why:** when a Bluetooth headset's mic is used, Windows switches it to "hands-free" mode: lower quality and quieter. Your music also sounds worse while the mic is in use.

**Fix:**
- Jarvis boosts quiet mics by default (`mic_gain = 3`). Raise it to `5`.
- Better: use the laptop's built-in mic for Jarvis (`input_device = "Microphone Array"`) and keep the headset for listening. Your music then stays in high quality.
- A USB or wired mic gives the best results.

---

## Wake word & hotkey

### The wake word "Hey Jarvis" doesn't respond

- Say it clearly as two words: **"Hey… Jarvis"**.
- Make it more sensitive: `wake_threshold = 0.35` in `[activation]`.
- It only works while the HUD shows **ONLINE**, not while Jarvis is speaking or processing.
- Make sure `wake_word = true`.
- Check the log for `[wake] Wake word disabled`. If you see it, the wake-word model couldn't load. Re-extract the release zip; the hotkey still works.
- Fix microphone problems first (see above): the wake word needs to hear you too.

### The wake word triggers by itself

Make it stricter: `wake_threshold = 0.65`. Or turn it off (`wake_word = false`) and use the hotkey.

### The hotkey doesn't work

- **In admin windows** (Task Manager, admin terminals, some games), Windows blocks normal apps from seeing your keys. Run Jarvis as administrator (click **USER** in the HUD).
- **Another app uses the same shortcut.** Change it: `hotkey = "ctrl+shift+j"` (or `"f9"`, `"ctrl+alt+j"`).
- **Two copies of Jarvis are running** and both react. Close one (check Task Manager for `Jarvis.exe`).
- Some laptops' **Fn/Media keys** interfere. Pick a different shortcut.

---

## Voice & speaking

### Jarvis doesn't speak (but shows replies)

- Check the volume and output device (headset vs speakers).
- You may have started it with `--mute`.
- Offline voice: open **Settings → Time & language → Speech** and make sure a voice is installed.
- Online voice failures fall back to the offline voice automatically; the log shows `[tts] Online voice failed`.

### I want a different voice

Set `online_voice` in `[voice]`. Good options: `en-GB-RyanNeural` (British, movie-Jarvis), `en-US-GuyNeural`, `en-US-AriaNeural`, `en-IN-PrabhatNeural`, `hi-IN-MadhurNeural`. Offline speed: `offline_rate = 2` (−10 to 10).

### It talks too slowly / too long

Online voice speed comes from the voice itself. Try another voice. With Claude, replies are kept to one or two sentences.

---

## App & PC commands

### App commands ("bookmark this tab", "bold") don't work

1. **The app must be open.** Jarvis says *"Google Chrome isn't open"* if it isn't.
2. **Short commands need the app in front.** *"Bold"*, *"next"*, *"pause"* go to the window you're using. Click the app once, then speak.
3. **Name the app** to be explicit: *"new tab in edge"*, *"bookmark this tab in chrome"*.
4. **YouTube commands** need the YouTube tab to be the browser's active tab.
5. **Admin apps:** if the app runs as administrator, Jarvis must too.
6. **Changed shortcuts:** if you changed an app's keyboard shortcuts, Jarvis's pack won't match. Use *"what can I click"* / *"click …"* instead.

### "Download this page" doesn't save

Jarvis presses **Ctrl+S**, waits for the *Save As* window and presses Enter, which saves to your browser's default folder (usually Downloads). If your browser is set to **"Ask where to save each file"** with a different dialog, or the dialog is slow to open, press Enter yourself. It's safe.

### "Hide bookmarks" does the opposite

Jarvis reads the browser's settings file to know whether the bar is showing. That file updates a few seconds after you change the bar by hand. Wait a moment and try again, or say the opposite command.

### "Remove the X extension" doesn't remove it

- Say *"list my extensions"* to hear the exact names, then use one.
- Jarvis opens the extension page and clicks **Remove**. If the browser's layout changed, it leaves the page open. Click **Remove extension** yourself.
- Extensions installed by your organization (policy) can't be removed.

### "What can I click" / "click …" finds nothing

- The window must be **in front**.
- Some apps (games, Java and Electron apps with accessibility off) don't expose their buttons to Windows.
- Try a different word from the button's label, or a key combination: *"press ctrl s"*.

### "Open X" opens the wrong thing or nothing

- Jarvis searches your Start menu apps. Use the name as it appears there (*"open visual studio code"*).
- Add your own name in `config.toml`:
  ```toml
  [apps]
  "my editor" = "C:\\Program Files\\Notepad++\\notepad++.exe"
  ```
- Websites: *"open github.com"* or *"open youtube"*.

### Volume / brightness commands fail

- **Brightness** works on laptop screens and some external monitors (those supporting DDC/CI). Desktop monitors often need their own buttons.
- **Volume** controls the default playback device. Check **Settings → System → Sound → Output**.

### Wi-Fi / Bluetooth on/off doesn't work

- Make sure the device has a Wi-Fi/Bluetooth radio and that Airplane mode is off.
- Some company-managed PCs block radio control. Use *"wifi settings"* instead.
- *"Turn off bluetooth"* asks first because it disconnects Bluetooth headsets, including the mic Jarvis may be using.

### Timers/alarms didn't ring

They only work while Jarvis is running, and they're lost when you close it. Keep Jarvis open (minimized is fine).

### "I need administrator rights for that"

Click **USER** in the HUD (or right-click `Jarvis.exe` → **Run as administrator**). Needed for: restart Wi-Fi adapter, restart audio, renewing your IP address, and cleaning Windows Temp.

### Shutdown started by mistake

Say **"cancel shutdown"** within 15 seconds, or press **Win + R**, type `shutdown /a`, and press Enter.

---

## Online features

### Claude (online brain) problems

| Message / symptom | Cause | Fix |
|---|---|---|
| Top bar says **LOCAL CORE**, hover says *no ANTHROPIC_API_KEY* | No key found | Create `.env` next to `Jarvis.exe` with `ANTHROPIC_API_KEY=sk-ant-…` and restart |
| *"…the Anthropic account has no credits"* | Account balance is zero | Add credits at platform.claude.com → **Billing**, then restart Jarvis |
| *"…the API key was rejected"* | Wrong, expired or deleted key | Create a new key and replace it in `.env` |
| `.env` doesn't work | Saved as `.env.txt` | In File Explorer → **View → Show → File name extensions**, then rename to exactly `.env` |
| Slow replies | Network or effort setting | Keep `effort = "low"`; simple commands run locally anyway |
| *"Learning a new app needs my online brain"* | Claude not available | Fix the key/credits first |

### Weather doesn't show / is the wrong city

- It needs internet, and updates every 30 minutes.
- Set your city: `city = "Mumbai"` in `[weather]`.
- `mode = "offline"` turns weather off.

### "That needs the internet, and I'm set to offline mode"

You set `mode = "offline"`. Change it to `"auto"` for web search, Wikipedia, weather and definitions.

### Online speech recognition stopped working

Jarvis switches to offline Whisper automatically. If it happens often, your network may be blocking Google's speech service. Set `mode = "offline"` for consistent behavior.

---

## Performance

### High CPU or memory use

- The HUD updates every second; minimizing it reduces work.
- Use `offline_model = "tiny.en"` (lighter, slightly less accurate).
- Turn off the wake word (`wake_word = false`) and use the hotkey. The wake-word detector runs continuously.

### The HUD feels laggy

Update your graphics driver, close other heavy apps, or keep Jarvis minimized when you don't need the HUD.

---

## Running from source

### `setup.ps1` won't run: "running scripts is disabled"

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

### Installing packages fails

Use **Python 3.12** (some speech libraries don't support newer versions yet). `setup.ps1` creates a 3.12 environment for you with `uv` if it's installed, or `py -3.12` otherwise. Install Python 3.12 from python.org if neither works.

### `build.ps1` fails with "Access is denied" on `dist\Jarvis`

`Jarvis.exe` is still running, or a terminal/Explorer window is open inside `dist\Jarvis`. Close them and build again.

### Ctrl+C prints "forrtl: error (200)"

Harmless: a math library reporting the exit. `run.bat` already suppresses it. Say "goodbye" to exit cleanly.

---

## Getting help

1. Reproduce the problem, close Jarvis, and open `%APPDATA%\Jarvis\jarvis.log`.
2. [Open an issue](https://github.com/mrs1ddharthyadav/Jarvis/issues/new) with:
   - your Windows version (Win + R → `winver`)
   - what you said or did, what you expected, and what happened
   - the last 20–30 lines of the log
3. **Remove personal information first**: the log can contain window titles, Wi-Fi names and things you said. **Never paste your API key.**
