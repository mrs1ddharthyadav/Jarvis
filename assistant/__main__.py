import argparse
import os
import sys

# Stop the Intel math library used by offline Whisper from printing a
# "forrtl: error (200)" crash report when you press Ctrl+C. Must be set
# before that library loads.
os.environ.setdefault("FOR_DISABLE_CONSOLE_CTRL_HANDLER", "1")

from .config import load_config
from .core import Assistant


def main() -> None:
    parser = argparse.ArgumentParser(prog="assistant", description="Hybrid offline/online Windows voice assistant")
    parser.add_argument("--text", action="store_true", help="type commands instead of speaking (no microphone)")
    parser.add_argument("--mute", action="store_true", help="print replies without speaking them")
    parser.add_argument("--mode", choices=["auto", "online", "offline"], help="override the mode in config.toml")
    parser.add_argument("--config", help="path to a config file (default: config.toml)")
    parser.add_argument("-c", "--command", help="run a single command and exit")
    parser.add_argument("--mic-test", action="store_true", help="show a live microphone level meter")
    parser.add_argument("--console", action="store_true", help="voice mode in this console, without the HUD window")
    parser.add_argument("--debug", action="store_true", help="HUD with web developer tools")
    parser.add_argument("--log", action="store_true", help="HUD: write output to %%APPDATA%%\\Jarvis\\jarvis.log")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.mic_test:
        from .audio import mic_test

        mic_test(cfg["speech"]["input_device"], cfg["speech"]["mic_gain"])
        return
    if args.mode:
        cfg["assistant"]["mode"] = args.mode

    if not (args.text or args.command or args.console):
        from .gui import main as hud_main

        hud_main(cfg, mute=args.mute, debug=args.debug)
        return

    assistant = Assistant(cfg, text_mode=args.text or bool(args.command), mute=args.mute)
    if args.command:
        print(assistant.status_line())
        assistant.handle(args.command)
        return
    try:
        assistant.run()
    except KeyboardInterrupt:
        print("\nBye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
