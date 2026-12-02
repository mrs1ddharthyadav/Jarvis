# One-time setup: creates .venv with Python 3.12 and installs everything.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (Get-Command uv -ErrorAction SilentlyContinue) {
    if (-not (Test-Path .venv)) { uv venv .venv --python 3.12 }
    uv pip install -r requirements.txt --python .venv\Scripts\python.exe
} else {
    if (-not (Test-Path .venv)) { py -3.12 -m venv .venv }
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\python.exe -m pip install -r requirements.txt
}

if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Write-Host "`nSetup done. Put your Anthropic API key in .env for the online brain, then run: .\run.bat"
