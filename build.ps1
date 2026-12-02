# Builds dist\Jarvis\Jarvis.exe (a self-contained app folder you can copy to any Windows 10/11 PC).
#   .\build.ps1              build
#   .\build.ps1 -Shortcuts   build, then add Desktop + Start Menu shortcuts on this PC
param([switch]$Shortcuts)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = ".venv\Scripts\python.exe"

Write-Host "1/5 Drawing the icon..."
& $py packaging\make_icon.py packaging\jarvis.ico

Write-Host "2/5 Packaging with PyInstaller (takes a few minutes)..."
$collect = @("faster_whisper", "ctranslate2", "onnxruntime", "openwakeword", "webview", "speech_recognition",
             "uiautomation", "sounddevice", "_sounddevice_data", "clr_loader", "pythonnet", "edge_tts",
             "screen_brightness_control", "tokenizers")
$piArgs = @("-m", "PyInstaller", "--noconfirm", "--windowed", "--name", "Jarvis",
          "--icon", "$PSScriptRoot\packaging\jarvis.ico", "--add-data", "$PSScriptRoot\assistant\web;assistant\web",
          "--collect-submodules", "comtypes", "--collect-submodules", "pycaw", "--collect-submodules", "assistant",
          "--hidden-import", "anthropic", "--distpath", "dist", "--workpath", "build\pyinstaller", "--specpath", "build")
foreach ($c in $collect) { $piArgs += @("--collect-all", $c) }
$piArgs += "packaging\jarvis_launcher.py"
& $py @piArgs
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$app = "dist\Jarvis"
Write-Host "3/5 Copying settings and docs..."
Copy-Item config.toml, VOICE_COMMANDS.md, README.md, .env.example -Destination $app -Force
Copy-Item packaging\jarvis.png "$app\jarvis.png" -Force

Write-Host "4/5 Bundling the offline speech model..."
$model = (Get-Content config.toml | Select-String '^offline_model\s*=\s*"(.+)"').Matches.Groups[1].Value
& $py -c "from faster_whisper.utils import download_model; import shutil; p = download_model('$model'); shutil.copytree(p, r'$app\models\faster-whisper-$model', dirs_exist_ok=True); print('model:', p)"

Write-Host "5/5 Keeping your API key in your user profile (not in the shareable app folder)..."
$userData = "$env:APPDATA\Jarvis"
New-Item -ItemType Directory -Force $userData | Out-Null
if ((Test-Path .env) -and -not (Test-Path "$userData\.env")) { Copy-Item .env "$userData\.env" }

if ($Shortcuts) {
    $exe = (Resolve-Path "$app\Jarvis.exe").Path
    $shell = New-Object -ComObject WScript.Shell
    foreach ($lnk in @("$([Environment]::GetFolderPath('Desktop'))\Jarvis.lnk",
                       "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Jarvis.lnk")) {
        $s = $shell.CreateShortcut($lnk)
        $s.TargetPath = $exe; $s.WorkingDirectory = Split-Path $exe; $s.IconLocation = "$exe,0"
        $s.Description = "J.A.R.V.I.S. voice assistant"; $s.Save()
        Write-Host "Shortcut: $lnk"
    }
}

$size = [math]::Round(((Get-ChildItem $app -Recurse | Measure-Object Length -Sum).Sum / 1MB))
Write-Host "`nDone: $app\Jarvis.exe  ($size MB). Copy the whole dist\Jarvis folder to use it on another PC."


