"""The main assistant loop: activate -> listen -> understand -> act -> speak."""
import random
import re

from . import actions, net
from .offline_brain import HELP_TEXT, Intent, OfflineBrain
from .online_brain import ClaudeBrain
from .tts import TextToSpeech

YES = re.compile(r"\b(?:yes|yeah|yep|yup|sure|ok|okay|do it|go ahead|confirm|haan|ha)\b")


class ConsoleUI:
    """Default UI hooks (the HUD replaces these)."""

    def state(self, state: str) -> None: ...
    def log(self, who: str, text: str) -> None: ...
    def ask(self, question: str) -> bool | None:
        return None  # None = ask by voice instead


class Assistant:
    def __init__(self, cfg: dict, text_mode: bool = False, mute: bool = False, ui=None):
        import threading

        self.cfg = cfg
        self.name = cfg["assistant"]["name"]
        self.mode = cfg["assistant"]["mode"]
        self.prefer_local = cfg["assistant"]["prefer_local_for_simple"]
        self.text_mode = text_mode
        self.ui = ui or ConsoleUI()
        self.lock = threading.RLock()  # one command at a time (voice + typed)
        self.from_voice = False
        self.tts = TextToSpeech(cfg, silent=mute)
        actions.configure(cfg, alert=self.say)
        self.skills = actions.skills()
        self.local = OfflineBrain(self.name)
        self.claude = ClaudeBrain(cfg, self.skills) if self.mode != "offline" else None
        self.mic = None
        self.mic_error = ""

        if not text_mode:
            from .audio import Activator, Microphone, WakeWord
            from .stt import SpeechToText

            sp = cfg["speech"]
            try:
                self.mic = Microphone(sp["input_device"], sp["mic_gain"])
            except Exception as e:  # noqa: BLE001
                self.mic_error = str(e)
                print(f"[mic] No microphone: {e}")
            if self.mic:
                self.stt = SpeechToText(cfg)
                self.threshold = sp["energy_threshold"] or self.mic.calibrate()
                act = cfg["activation"]
                wake = WakeWord(act["wake_word_model"], act["wake_threshold"]) if act["wake_word"] else None
                self.activator = Activator(self.mic, act["hotkey"], wake)

    # ------------------------------------------------------------ helpers

    def say(self, text: str) -> None:
        if not text:
            return
        self.ui.log(self.name, text)
        self.ui.state("speaking")
        try:
            self.tts.say(text)
        finally:
            self.ui.state("idle")

    def online_brain_ready(self) -> bool:
        return bool(self.claude and self.claude.available and net.is_online())

    def listen(self) -> str:
        if self.text_mode:
            try:
                return input("You: ").strip()
            except EOFError:
                return "exit"
        from .audio import beep

        if not self.mic:
            return ""
        sp = self.cfg["speech"]
        self.ui.state("listening")
        beep("listen")
        audio = self.mic.record_utterance(self.threshold, sp["silence_seconds"], sp["max_seconds"])
        beep("done")
        if audio is None:
            self.ui.state("idle")
            return ""
        self.ui.state("thinking")
        text, engine = self.stt.transcribe(audio)
        self.ui.state("idle")
        if text:
            print(f"You ({engine}): {text}")
            self.ui.log("You", text)
        return text

    def confirm(self, question: str) -> bool:
        if not self.from_voice or not self.mic:
            answer = self.ui.ask(question)  # on-screen Yes/No in the HUD
            if answer is not None:
                self.ui.log(self.name, f"{question} -> {'Yes' if answer else 'No'}")
                return answer
        self.say(question)
        answer = self.listen().lower()
        return bool(YES.search(answer))

    def run_tool(self, name: str, args: dict) -> tuple[str, bool]:
        return actions.execute(name, args, confirm=self.confirm)

    # -------------------------------------------------------- understanding

    def submit(self, text: str, from_voice: bool = False) -> bool:
        """Thread-safe entry point (voice loop and the HUD's text box)."""
        with self.lock:
            self.from_voice = from_voice
            if not from_voice:
                self.ui.log("You", text)
            self.ui.state("thinking")
            try:
                return self.handle(text)
            finally:
                self.ui.state("idle")

    def handle(self, text: str) -> bool:
        """Process one command. Returns False when the user wants to quit."""
        online = self.online_brain_ready()
        intent = self.local.parse(text, strict=online)

        if intent and intent.action == "quit":
            self.say("Goodbye!")
            return False
        if intent and intent.action == "dictation":
            self.dictate()
            return True
        if intent and intent.action == "learn_app":
            self.say(self.learn_app(intent.args["name"]))
            return True

        # App skills ("bookmark this tab", "bold", "next slide") beat generic commands
        if not (intent and intent.action in ("help", "greet", "thanks", "say")):
            skill = self.skills.match(self.local.normalize(text))
            if skill:
                try:
                    self.say(self.skills.run(skill, self.confirm))
                except Exception as e:  # noqa: BLE001
                    self.say(f"That didn't work: {e}")
                return True

        if intent and (not online or self.prefer_local):
            self.say(self.run_intent(intent))
            return True

        if online:
            try:
                self.say(self.claude.handle(text, self.run_tool))
                return True
            except Exception as e:  # noqa: BLE001
                import anthropic

                print(f"[claude] {type(e).__name__}: {e}")
                if isinstance(e, anthropic.APIConnectionError):
                    net.mark_offline()
                if not self.claude.available:
                    print(f"[claude] Online brain disabled: {self.claude.disabled_reason}.")
                intent = intent or self.local.parse(text, strict=False)
                if intent:
                    self.say(self.run_intent(intent))
                elif not self.claude.available:
                    self.say("My online brain isn't working right now because "
                             f"{self.claude.disabled_reason}. I can still do my offline commands.")
                else:
                    self.say("I couldn't reach my online brain, and I don't know that one offline.")
                return True

        self.say("Sorry, I didn't get that. Say help to hear what I can do offline.")
        return True

    def learn_app(self, name: str) -> str:
        """Ask Claude to build a skill pack for an installed app, then use it offline forever."""
        from . import apps

        if not self.online_brain_ready():
            return ("Learning a new app needs my online brain. Add credits to your Anthropic account, "
                    "then ask me again.")
        app_id = apps.installed().find(name)
        display = apps.installed().display.get(name.lower(), name)
        if app_id is None:
            return f"I can't find {name} installed on this PC."
        self.say(f"Learning {display}. This takes about half a minute.")
        win = apps.find_window(name)
        process = win.process if win else (app_id.split("\\")[-1].lower() if app_id.lower().endswith(".exe") else "")
        try:
            pack = self.claude.learn_app(display, process)
            saved = self.skills.save_learned(pack)
            self.claude.system = self.claude._system_prompt()
        except Exception as e:  # noqa: BLE001
            return f"I couldn't learn {display}: {e}"
        examples = ", ".join(c.desc for c in saved.commands[:3])
        return f"I learned {len(saved.commands)} commands for {saved.name}, like {examples}."

    def run_intent(self, intent: Intent) -> str:
        if intent.action == "help":
            return HELP_TEXT
        if intent.action == "greet":
            return random.choice(["Hello! How can I help?", "Hi there! What can I do for you?"])
        if intent.action == "thanks":
            return random.choice(["You're welcome!", "Happy to help!", "Anytime."])
        if intent.action == "say":
            return intent.args["text"]
        result, _ = self.run_tool(intent.action, intent.args)
        return result

    # ----------------------------------------------------------- dictation

    DICTATION_STOP = re.compile(r"^\W*(?:stop|end|finish|exit|quit) (?:dictation|dictating|typing)\W*$|^\W*stop\W*$", re.I)
    DICTATION_WORDS = [
        (r"\s*\b(?:full stop|period)\b", "."), (r"\s*\bcomma\b", ","),
        (r"\s*\bquestion mark\b", "?"), (r"\s*\bexclamation (?:mark|point)\b", "!"),
        (r"\s*\bcolon\b", ":"), (r"\s*\bnew line\b\s*", "\n"), (r"\s*\bnew paragraph\b\s*", "\n\n"),
    ]

    def dictate(self) -> None:
        """Type everything the user says into the focused window until they say 'stop dictation'."""
        import keyboard

        self.say("Dictation on. Click where you want the text, then speak. Say stop dictation when you're done.")
        misses = 0
        while misses < 3:
            text = self.listen()
            if not text:
                misses += 1
                continue
            misses = 0
            if self.DICTATION_STOP.match(text):
                break
            if re.fullmatch(r"\W*(?:delete|undo) that\W*", text, re.I):
                keyboard.send("ctrl+z")
                continue
            for pattern, repl in self.DICTATION_WORDS:
                text = re.sub(pattern, repl, text, flags=re.I)
            if not self.text_mode:
                keyboard.write(text if text.endswith("\n") else text.strip() + " ", delay=0.005)
            else:
                print(f"  [typed] {text}")
        self.say("Dictation off.")

    # ----------------------------------------------------------- main loop

    def status_line(self) -> str:
        if self.mode == "offline":
            brain = "offline only"
        elif self.claude and self.claude.available:
            brain = f"Claude ({self.claude.model}) when online, local commands offline"
        else:
            reason = self.claude.disabled_reason if self.claude else ""
            brain = f"local commands only ({reason})"
        admin = "yes" if actions.is_admin() else "no"
        return f"Mode: {self.mode} | Internet: {'yes' if net.is_online() else 'no'} | Admin: {admin} | Brain: {brain}"

    def run(self, show_cheatsheet: bool = True) -> None:
        from .cheatsheet import render

        if show_cheatsheet:
            hotkey = "" if self.text_mode or not self.mic else (self.activator.hotkey or "")
            print()
            print(render(self.name, actions.is_admin(), hotkey))
        print(self.status_line())
        if self.text_mode:
            print("Text mode: type commands, or 'exit' to quit.\n")
            self.say(f"{self.name} here.")
            while True:
                text = self.listen()
                if text and not self.submit(text):
                    return
        if not self.mic:
            self.say(f"{self.name} is online. I can't find a microphone, so type your commands.")
            return

        act = self.activator
        how = []
        if act.hotkey:
            how.append(f"press {act.hotkey.upper()}")
        if act.wake:
            how.append(f"say '{act.wake.model_name.replace('_', ' ')}'")
        print(f"Microphone: {self.mic.name} (speech threshold {self.threshold:.0f})")
        print("To talk: " + " or ".join(how) + ". Ctrl+C here to quit.\n")
        import datetime as dt

        hour = dt.datetime.now().hour
        part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
        self.say(f"Good {part}. {self.name} is online and all systems are running.")
        try:
            while True:
                act.wait()
                with self.lock:
                    text = self.listen()
                if not text:
                    self.say("Sorry, I didn't catch that.")
                    continue
                if not self.submit(text, from_voice=True):
                    return
        finally:
            self.mic.close()
