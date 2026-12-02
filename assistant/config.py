import copy
import os
import sys
import tomllib
from pathlib import Path

# Folder with config.toml / .env: next to Jarvis.exe when packaged, else the project folder.
if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
    BUNDLE = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    ROOT = Path(__file__).resolve().parent.parent
    BUNDLE = ROOT

# Per-user data: app cache, learned skills
DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Jarvis"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DEFAULTS = {
    "assistant": {"name": "Jarvis", "mode": "auto", "prefer_local_for_simple": True},
    "activation": {
        "hotkey": "ctrl+alt+space",
        "wake_word": True,
        "wake_word_model": "hey_jarvis",
        "wake_threshold": 0.5,
    },
    "speech": {
        "input_device": "",
        "mic_gain": 1.0,
        "language": "en-IN",
        "offline_model": "base.en",
        "offline_language": "en",
        "silence_seconds": 1.0,
        "max_seconds": 12,
        "energy_threshold": 0,
    },
    "voice": {"online_tts": True, "online_voice": "en-IN-NeerjaNeural", "offline_rate": 1},
    "claude": {"model": "claude-opus-5-5", "effort": "low", "memory_minutes": 5},
    "weather": {"city": ""},
    "apps": {},
}


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def _merge(base: dict, override: dict) -> dict:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | None = None) -> dict:
    _load_dotenv(ROOT / ".env")
    _load_dotenv(DATA_DIR / ".env")  # per-user key, kept out of the app folder
    # Quiet harmless model-download warnings on Windows.
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
    cfg = copy.deepcopy(DEFAULTS)
    cfg_path = Path(path) if path else ROOT / "config.toml"
    if cfg_path.exists():
        # utf-8-sig: tolerate the BOM some editors (and PowerShell) add
        _merge(cfg, tomllib.loads(cfg_path.read_text(encoding="utf-8-sig")))
    return cfg
