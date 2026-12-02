"""Entry point for Jarvis.exe."""
import os
import sys

os.environ.setdefault("FOR_DISABLE_CONSOLE_CTRL_HANDLER", "1")

if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    from assistant.__main__ import main

    sys.exit(main())
