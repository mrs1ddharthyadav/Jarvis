"""Text-to-speech: Microsoft neural voices online, built-in Windows voice offline."""
import asyncio
import ctypes
import os
import tempfile
import threading

from . import net


class TextToSpeech:
    def __init__(self, cfg: dict, silent: bool = False):
        v = cfg["voice"]
        self.mode = cfg["assistant"]["mode"]
        self.online_enabled = v["online_tts"] and self.mode != "offline"
        self.online_voice = v["online_voice"]
        self.rate = int(v["offline_rate"])
        self.name = cfg["assistant"]["name"]
        self.silent = silent
        self._lock = threading.Lock()  # one voice at a time (timers speak from threads)

    def say(self, text: str) -> None:
        if not text:
            return
        print(f"{self.name}: {text}")
        if self.silent:
            return
        with self._lock:
            if self.online_enabled and net.is_online():
                try:
                    self._say_online(text)
                    return
                except Exception as e:  # noqa: BLE001
                    print(f"[tts] Online voice failed ({e}); using offline voice.")
            self._say_offline(text)

    def _say_offline(self, text: str) -> None:
        import comtypes
        import comtypes.client

        comtypes.CoInitialize()  # safe to call repeatedly / from any thread
        voice = comtypes.client.CreateObject("SAPI.SpVoice")
        voice.Rate = max(-10, min(10, self.rate))
        voice.Speak(text)

    def _say_online(self, text: str) -> None:
        import edge_tts

        fd, path = tempfile.mkstemp(suffix=".mp3", prefix="winassist_")
        os.close(fd)
        try:
            async def synth():
                await edge_tts.Communicate(text, self.online_voice).save(path)

            asyncio.run(asyncio.wait_for(synth(), timeout=10))
            _play_mp3(path)
        finally:
            try:
                os.remove(path)
            except OSError:
                pass


def _play_mp3(path: str) -> None:
    """Play an mp3 with the Windows MCI API (no extra libraries)."""
    winmm = ctypes.windll.winmm
    alias = f"tts{threading.get_ident()}"

    def mci(cmd: str) -> None:
        err = winmm.mciSendStringW(cmd, None, 0, None)
        if err:
            buf = ctypes.create_unicode_buffer(256)
            winmm.mciGetErrorStringW(err, buf, 255)
            raise RuntimeError(buf.value)

    mci(f'open "{path}" type mpegvideo alias {alias}')
    try:
        mci(f"play {alias} wait")
    finally:
        winmm.mciSendStringW(f"close {alias}", None, 0, None)
