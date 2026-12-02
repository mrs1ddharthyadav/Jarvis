"""Speech-to-text: Google (online, free) with Whisper (offline) fallback."""
import threading

import numpy as np

from . import net
from .audio import SAMPLE_RATE


class SpeechToText:
    def __init__(self, cfg: dict):
        self.mode = cfg["assistant"]["mode"]
        sp = cfg["speech"]
        self.language = sp["language"]
        self.offline_model_name = sp["offline_model"]
        self.offline_language = sp["offline_language"] or None
        self._whisper = None
        self._whisper_lock = threading.Lock()
        # Load Whisper in the background so the first offline command is fast.
        if self.mode != "online":
            threading.Thread(target=self._load_whisper, daemon=True).start()

    def _load_whisper(self):
        with self._whisper_lock:
            if self._whisper is None:
                from faster_whisper import WhisperModel

                from .config import ROOT

                # A model shipped next to Jarvis.exe works with no internet at all
                bundled = ROOT / "models" / f"faster-whisper-{self.offline_model_name}"
                source = str(bundled) if bundled.exists() else self.offline_model_name
                print(f"[stt] Loading offline Whisper model '{self.offline_model_name}'...")
                self._whisper = WhisperModel(source, device="cpu", compute_type="int8")
                print("[stt] Offline speech recognition ready.")
        return self._whisper

    def transcribe(self, audio: np.ndarray) -> tuple[str, str]:
        """Returns (text, engine_used)."""
        if self.mode != "offline" and net.is_online():
            try:
                return self._google(audio), "online"
            except _OnlineFailed:
                net.mark_offline()
        return self._offline(audio), "offline"

    def _google(self, audio: np.ndarray) -> str:
        import speech_recognition as sr

        data = sr.AudioData(audio.tobytes(), SAMPLE_RATE, 2)
        try:
            return sr.Recognizer().recognize_google(data, language=self.language)
        except sr.UnknownValueError:
            return ""
        except (sr.RequestError, OSError) as e:
            print(f"[stt] Online recognition failed ({e}); using offline.")
            raise _OnlineFailed from e

    def _offline(self, audio: np.ndarray) -> str:
        try:
            model = self._load_whisper()
        except Exception as e:  # noqa: BLE001
            print(f"[stt] Offline model unavailable: {e}")
            return ""
        samples = audio.astype(np.float32) / 32768.0
        segments, _ = model.transcribe(
            samples, language=self.offline_language, beam_size=1, vad_filter=True
        )
        return " ".join(s.text.strip() for s in segments).strip()


class _OnlineFailed(Exception):
    pass
