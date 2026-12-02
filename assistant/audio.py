"""Microphone capture, speech recording, and wake-word detection."""
import queue
import threading
import winsound
from collections import deque

import numpy as np

SAMPLE_RATE = 16000
FRAME = 1280  # 80 ms at 16 kHz - the frame size openWakeWord expects
FRAME_SECONDS = FRAME / SAMPLE_RATE


def rms(frame: np.ndarray) -> float:
    return float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))


def normalize(audio: np.ndarray, target_peak: float = 0.7, max_gain: float = 30.0) -> np.ndarray:
    """Boost quiet recordings (e.g. Bluetooth headset mics) so speech recognition hears them."""
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    if peak < 1:
        return audio
    gain = min(max_gain, target_peak * 32767 / peak)
    if gain <= 1.0:
        return audio
    return np.clip(audio.astype(np.float32) * gain, -32768, 32767).astype(np.int16)


def mic_test(device: str = "", gain: float = 1.0, seconds: float = 15.0) -> None:
    """Live level meter so you can see whether the mic hears you."""
    import time

    print("Microphones:")
    for index, name in list_microphones():
        print(f"  - {name}")
    mic = Microphone(device, gain)
    print(f"\nUsing: {mic.name}")
    threshold = mic.calibrate()
    print(f"Speech threshold: {threshold:.0f}. Talk now for {seconds:.0f} seconds...\n")
    end = time.time() + seconds
    loudest = 0.0
    while time.time() < end:
        frame = mic.read()
        if frame is None:
            continue
        level = rms(frame)
        loudest = max(loudest, level)
        bar = "#" * min(60, int(level / 20))
        print(f"\r{level:6.0f} {'SPEECH' if level > threshold else '      '} {bar:<60}", end="", flush=True)
    mic.close()
    print(f"\n\nLoudest level: {loudest:.0f}")
    if loudest < threshold * 1.5:
        print("Your voice barely registers. Try another mic (input_device in config.toml) "
              "or raise mic_gain, e.g. mic_gain = 4.")
    else:
        print("The mic hears you fine.")


def list_microphones() -> list[tuple[int, str]]:
    """Input devices (MME API, which handles 16 kHz resampling for us)."""
    import sounddevice as sd

    mme = next(i for i, api in enumerate(sd.query_hostapis()) if api["name"] == "MME")
    return [(i, d["name"]) for i, d in enumerate(sd.query_devices())
            if d["max_input_channels"] > 0 and d["hostapi"] == mme and "Mapper" not in d["name"]]


def find_microphone(name: str) -> int | None:
    """Device index whose name contains `name` (case-insensitive), or None for the Windows default."""
    if not name:
        return None
    for index, dev_name in list_microphones():
        if name.lower() in dev_name.lower():
            return index
    print(f"[mic] No microphone matching '{name}'; using the Windows default.")
    return None


class Microphone:
    """Keeps one input stream open and hands out 80 ms int16 frames."""

    def __init__(self, device: str = "", gain: float = 1.0):
        import sounddevice as sd

        self.gain = float(gain)
        index = find_microphone(device)
        info = sd.query_devices(index if index is not None else sd.default.device[0])
        self.name = info["name"]
        self._q: queue.Queue = queue.Queue(maxsize=250)  # ~20 s buffer
        self._stream = sd.InputStream(
            device=index,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=FRAME,
            callback=self._callback,
        )
        self._stream.start()

    def _callback(self, indata, frames, time_info, status):
        frame = indata[:, 0].copy()
        if self.gain != 1.0:
            frame = np.clip(frame.astype(np.float32) * self.gain, -32768, 32767).astype(np.int16)
        try:
            self._q.put_nowait(frame)
        except queue.Full:  # drop the oldest audio rather than block
            try:
                self._q.get_nowait()
            except queue.Empty:
                pass
            self._q.put_nowait(frame)

    def read(self, timeout: float = 1.0) -> np.ndarray | None:
        try:
            return self._q.get(timeout=timeout)
        except queue.Empty:
            return None

    def clear(self) -> None:
        while True:
            try:
                self._q.get_nowait()
            except queue.Empty:
                return

    def calibrate(self, seconds: float = 0.8) -> float:
        """Measure background noise and return a speech threshold."""
        self.clear()
        levels = []
        for _ in range(int(seconds / FRAME_SECONDS)):
            frame = self.read()
            if frame is not None:
                levels.append(rms(frame))
        ambient = float(np.median(levels)) if levels else 30.0
        # 3x the room noise, but never so low that tiny clicks count as speech.
        return max(ambient * 3.0, 60.0)

    def record_utterance(self, threshold: float, silence_s: float, max_s: float,
                         start_timeout: float = 6.0) -> np.ndarray | None:
        """Wait for speech, record until the speaker pauses. Returns int16 audio or None."""
        self.clear()
        pre_roll: deque = deque(maxlen=4)  # keep ~0.3 s before speech starts
        frames: list[np.ndarray] = []
        started, silent, elapsed = False, 0.0, 0.0
        while True:
            frame = self.read(timeout=2.0)
            if frame is None:
                return None
            elapsed += FRAME_SECONDS
            loud = rms(frame) > threshold
            if not started:
                pre_roll.append(frame)
                if loud:
                    started = True
                    frames.extend(pre_roll)
                    elapsed = 0.0
                elif elapsed > start_timeout:
                    return None
                continue
            frames.append(frame)
            silent = 0.0 if loud else silent + FRAME_SECONDS
            if silent >= silence_s or elapsed >= max_s:
                break
        return normalize(np.concatenate(frames))

    def close(self):
        self._stream.stop()
        self._stream.close()


class WakeWord:
    """Offline wake word using openWakeWord. Disabled gracefully if unavailable."""

    def __init__(self, model_name: str, threshold: float):
        self.model_name = model_name
        self.threshold = threshold
        self.model = None
        try:
            import openwakeword
            from openwakeword.model import Model

            try:
                openwakeword.utils.download_models([model_name])
            except Exception:
                pass  # already downloaded, or offline - Model() will tell us
            self.model = Model(wakeword_models=[model_name], inference_framework="onnx")
        except Exception as e:  # noqa: BLE001
            print(f"[wake] Wake word disabled ({e}). Use the hotkey instead.")

    @property
    def available(self) -> bool:
        return self.model is not None

    def detected(self, frame: np.ndarray) -> bool:
        scores = self.model.predict(frame)
        return any(score >= self.threshold for score in scores.values())

    def reset(self):
        if self.model is not None:
            self.model.reset()


class Activator:
    """Blocks until the hotkey is pressed or the wake word is heard."""

    def __init__(self, mic: Microphone, hotkey: str, wake: WakeWord | None):
        self.mic = mic
        self.wake = wake if wake and wake.available else None
        self._event = threading.Event()
        self.hotkey = hotkey
        try:
            import keyboard

            keyboard.add_hotkey(hotkey, self._event.set)
        except Exception as e:  # noqa: BLE001
            print(f"[hotkey] Could not register {hotkey}: {e}")
            self.hotkey = None

    def wait(self) -> None:
        self._event.clear()
        self.mic.clear()
        if self.wake:
            self.wake.reset()
        while not self._event.is_set():
            frame = self.mic.read(timeout=0.2)
            if frame is not None and self.wake and self.wake.detected(frame):
                break
            if not self.wake:
                self._event.wait(0.2)
        self._event.clear()


def beep(kind: str = "listen") -> None:
    try:
        if kind == "listen":
            winsound.Beep(880, 110)
        else:
            winsound.Beep(520, 90)
    except RuntimeError:
        pass
