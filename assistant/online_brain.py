"""Online brain: Claude understands free-form requests and calls the PC actions as tools."""
import os
import time
from typing import Callable

from . import actions

SYSTEM_PROMPT = """You are {name}, a voice assistant running on the user's Windows PC.

Your replies are spoken aloud by a text-to-speech voice, so:
- Keep replies to one or two short sentences unless the user asks for detail.
- Never use markdown, bullet points, code blocks, emojis, or URLs.
- Write numbers and times the way a person would say them.

Use the tools to act on the computer whenever the user asks for something a tool can do. \
You may call several tools in a row for multi-step requests. After acting, confirm briefly \
in your own words. Tools that shut down, restart, or sleep the PC ask the user for \
confirmation themselves, so just call them when asked. If a tool fails, say so plainly \
and suggest one alternative. If a request is unclear, ask one short question.

For general questions (facts, explanations, maths, advice), answer directly and concisely.

To act inside an app, prefer app_command with one of these installed app skill packs \
(app id: command ids):
{skills}

For anything else inside an app, use list_clickable to see the buttons in the front window \
and click to press one. Use switch_to to bring a window forward first. Use press_keys for \
well-known shortcuts that no command covers."""

LEARN_PROMPT = """Create a voice-control skill pack for the Windows desktop app "{name}" \
(process name: {process}).

Use ONLY the app's real, documented keyboard shortcuts on Windows. Include 10 to 30 of the \
most useful commands a person would say out loud.

Rules for each command:
- id: short snake_case
- desc: what it does, a few words
- phrases: 1-3 Python regexes that must FULL-match a lowercase spoken command with no \
punctuation, e.g. "(?:make it )?bold". Use (?P<arg>.+) to capture a spoken value.
- steps: keys separated by " | ", using names like ctrl+shift+n, alt+f4, f5, enter, esc, \
space, up, down, left, right, pagedown. Use "wait 0.5" between steps when a dialog opens, \
and "type {{arg}}" to type the captured value. Nothing else is allowed.
- say: a 1-4 word spoken confirmation
- anywhere: true only if the phrase is clearly about this app (so it can run while another \
app is in front); otherwise false.

Never include shortcuts that delete data, close without saving, or change account settings."""

PACK_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "name", "aliases", "processes", "commands"],
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "aliases": {"type": "array", "items": {"type": "string"}},
        "processes": {"type": "array", "items": {"type": "string"}},
        "commands": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "desc", "phrases", "steps", "say", "anywhere"],
                "properties": {
                    "id": {"type": "string"},
                    "desc": {"type": "string"},
                    "phrases": {"type": "array", "items": {"type": "string"}},
                    "steps": {"type": "string"},
                    "say": {"type": "string"},
                    "anywhere": {"type": "boolean"},
                },
            },
        },
    },
}

CREDENTIAL_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


class ClaudeBrain:
    def __init__(self, cfg: dict, skills=None):
        c = cfg["claude"]
        self.model = c["model"]
        self.effort = c["effort"]
        self.memory_seconds = float(c["memory_minutes"]) * 60
        self.skills = skills
        self.name = cfg["assistant"]["name"]
        self.system = self._system_prompt()
        self.tools = actions.tool_schemas()
        self.messages: list = []
        self.last_used = 0.0
        self.client = None
        self.disabled_reason = ""
        if not any(os.environ.get(v) for v in CREDENTIAL_VARS):
            self.disabled_reason = "no ANTHROPIC_API_KEY in .env"
            return
        try:
            import anthropic

            self.client = anthropic.Anthropic(timeout=45.0, max_retries=1)
        except Exception as e:  # noqa: BLE001
            self.disabled_reason = str(e)

    def _system_prompt(self) -> str:
        skills = self.skills.describe_for_claude() if self.skills else "(none)"
        return SYSTEM_PROMPT.format(name=self.name, skills=skills)

    @property
    def available(self) -> bool:
        return self.client is not None

    def learn_app(self, app_name: str, process: str) -> dict:
        """Have Claude write a skill pack for an app, then validate it strictly."""
        import json
        import re

        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            output_config={
                "effort": "medium",
                "format": {"type": "json_schema", "schema": PACK_SCHEMA},
            },
            messages=[{"role": "user", "content": LEARN_PROMPT.format(name=app_name, process=process or "unknown")}],
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("the request was declined")
        text = next(b.text for b in response.content if b.type == "text")
        pack = json.loads(text)

        key = re.compile(r"^(?:(?:ctrl|alt|shift|windows)\+)*[a-z0-9`\-=\[\];',./\\]+$|^(?:(?:ctrl|alt|shift|windows)\+)*"
                         r"(?:f\d{1,2}|enter|esc|escape|space|tab|up|down|left|right|home|end|pageup|pagedown|delete|backspace|insert)$")
        commands = []
        for cmd in pack["commands"][:40]:
            steps = [s.strip() for s in cmd["steps"].split("|") if s.strip()]
            ok = all(key.match(s) or re.fullmatch(r"wait \d+(?:\.\d+)?", s) or s == "type {arg}" for s in steps)
            try:
                for p in cmd["phrases"]:
                    re.compile(p)
            except re.error:
                ok = False
            if ok and steps and "alt+f4" not in steps:
                commands.append(cmd)
        if not commands:
            raise RuntimeError("no usable commands came back")
        pack["commands"] = commands
        pack["id"] = re.sub(r"[^a-z0-9_]+", "_", pack["id"].lower()).strip("_") or "app"
        pack["processes"] = [p.lower() for p in pack["processes"]] or ([process] if process else [])
        if process and process not in pack["processes"]:
            pack["processes"].append(process)
        self.system = self._system_prompt()
        return pack

    def reset(self) -> None:
        self.messages = []

    def handle(self, text: str, run_tool: Callable[[str, dict], tuple[str, bool]]) -> str:
        """Send one user utterance; run any tools Claude asks for; return the spoken reply."""
        import anthropic

        if time.monotonic() - self.last_used > self.memory_seconds or len(self.messages) > 60:
            self.reset()  # start a fresh conversation after idle time
        self.last_used = time.monotonic()
        self.messages.append({"role": "user", "content": text})

        try:
            for _ in range(8):  # max tool rounds per request
                response = self.client.beta.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    system=self.system,
                    tools=self.tools,
                    messages=self.messages,
                    output_config={"effort": self.effort},
                    # If a safety classifier declines, retry on a fallback model automatically.
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                )
                # Keep the full content (including thinking blocks) so the history stays valid.
                self.messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason == "refusal":
                    return "Sorry, I can't help with that one."
                if response.stop_reason == "pause_turn":
                    continue

                tool_calls = [b for b in response.content if b.type == "tool_use"]
                if not tool_calls:
                    reply = " ".join(b.text for b in response.content if b.type == "text").strip()
                    return reply or "Done."

                results = []
                for call in tool_calls:
                    output, is_error = run_tool(call.name, dict(call.input or {}))
                    print(f"  [tool] {call.name}({call.input}) -> {output}")
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": call.id,
                        "content": output,
                        "is_error": is_error,
                    })
                self.messages.append({"role": "user", "content": results})
            return "That took too many steps, so I stopped."
        except anthropic.AuthenticationError:
            self.client = None
            self.disabled_reason = "the API key was rejected"
            self.reset()
            raise
        except anthropic.BadRequestError as e:
            if "credit balance" in str(e).lower():
                # No point retrying every command; use offline mode until restart.
                self.client = None
                self.disabled_reason = "the Anthropic account has no credits"
            self.reset()
            raise
        except Exception:
            # Don't leave a half-finished tool exchange in the history.
            self.reset()
            raise
