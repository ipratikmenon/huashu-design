"""The chat window — the entire UI (PRD §8), rendered as a line REPL.

Grayscale, text-only, no chrome (PRD §19.4). Strips render as a header
line; the quiet-queue indicator sits in the prompt. M5 swaps this layer
for a TUI without touching intent/bridge/backends.
"""

import sys

try:
    import readline  # noqa: F401 — gives ↑ history recall/edit in interactive shells (PRD §19.3)
except ImportError:
    pass

from . import contacts, intent
from .bridge import Bridge
from .contacts import Contact
from .intent import Clarify, Correction, MacroDefine, Quit, Say, ToolCall
from .memory import SessionMemory
from .notifications import QuietQueue


class Shell:
    def __init__(self) -> None:
        self.memory = SessionMemory()
        self.queue = QuietQueue()
        self.bridge = Bridge(self.memory, self.queue)
        self.echo_input = not sys.stdin.isatty()

    # ----- one turn of the single loop (PRD §3) -----

    def handle(self, raw: str) -> str | None:
        """Returns response text, or None to quit."""
        text = raw.strip()
        low = text.lower()

        if low in ("/again", "/redo"):
            if not self.memory.last_raw:
                return "Nothing to redo yet."
            return self.handle(self.memory.last_raw)

        if text.startswith("/sim "):           # dev-only: simulate inbound event
            return self._simulate(text[5:])

        if self.memory.pending:
            resolved = self._fill_pending(text)
            if resolved is not None:
                self.memory.last_raw = text
                return resolved

        if low in self.memory.macros:
            self.memory.last_raw = text
            return self._run_macro(low)

        self.memory.last_raw = text
        result = intent.parse(raw, self.memory)
        if isinstance(result, Quit):
            return None
        if isinstance(result, Say):
            return result.text
        if isinstance(result, Clarify):
            self.memory.pending = result.pending
            return self._render_clarify(result)
        if isinstance(result, ToolCall):
            return self.bridge.dispatch(result.tool, result.args)
        if isinstance(result, Correction):
            return self.bridge.dispatch("_correct", {"value": result.value})
        if isinstance(result, MacroDefine):
            self.memory.macros[result.name] = result.commands
            steps = "; ".join(result.commands)
            return f"Got it — typing '{result.name}' will now: {steps}."
        return ""

    # ----- macros (PRD §19.3) -----

    def _run_macro(self, name: str) -> str:
        lines: list[str] = []
        for cmd in self.memory.macros[name]:
            result = intent.parse(cmd, self.memory)
            if isinstance(result, ToolCall):
                lines.append(self.bridge.dispatch(result.tool, result.args))
            elif isinstance(result, Correction):
                lines.append(self.bridge.dispatch("_correct", {"value": result.value}))
            elif isinstance(result, Clarify):
                lines.append(result.question)
            elif isinstance(result, Say) and result.text:
                lines.append(result.text)
        return "\n".join(lines)

    # ----- pending-slot filling (disambiguation chips, message body) -----

    def _fill_pending(self, raw: str) -> str | None:
        pending = self.memory.pending
        assert pending is not None
        text = raw.strip()

        if pending.missing == "contact":
            choice = self._pick_option(text, pending.options)
            if choice is None:
                self.memory.pending = None
                return None  # not a chip answer — fall through, parse as new command
            pending.args["contact"] = choice
            if pending.tool == "send_message":
                if pending.args.get("channel") is None:
                    pending.args["channel"] = self.memory.channel_prefs.get(choice.name, "sms")
                if "body" not in pending.args:
                    pending.missing = "body"
                    return "What should it say?"
            self.memory.pending = None
            return self.bridge.dispatch(pending.tool, pending.args)

        if pending.missing == "body":
            self.memory.pending = None
            pending.args["body"] = text
            return self.bridge.dispatch(pending.tool, pending.args)

        self.memory.pending = None
        return None

    @staticmethod
    def _pick_option(text: str, options: list[Contact]) -> Contact | None:
        if text in ("1", "2") and int(text) <= len(options):
            return options[int(text) - 1]
        low = text.lower()
        named = [c for c in options if low in c.name.lower()]
        return named[0] if len(named) == 1 else None

    @staticmethod
    def _render_clarify(result: Clarify) -> str:
        if result.options:
            chips = "   ".join(
                f"[{i}] {c.name}" for i, c in enumerate(result.options, 1)
            )
            return f"{result.question}\n  {chips}"
        return result.question

    def _simulate(self, spec: str) -> str:
        kind, _, rest = spec.partition(" ")
        source, _, preview = rest.partition(":")
        source, preview = source.strip(), preview.strip()
        matches, _ = contacts.resolve(source.lower().split())
        if len(matches) == 1:
            self.memory.last_inbound_contact = matches[0]
            label = matches[0].name
        else:
            label = source.title()
        if kind == "call" and not preview:
            preview = "missed call"
        self.queue.push(kind, label, preview)
        return ""  # quiet by design — only the indicator changes (PRD §19.1)

    # ----- rendering -----

    def prompt(self) -> str:
        indicator = self.queue.indicator()
        return f"{indicator} > " if indicator else "> "

    def header(self) -> str:
        strips = self.bridge.strips()
        return "\n".join(f"  {s}" for s in strips)


def run() -> None:
    shell = Shell()
    print("typirOS shell 0.1 — type what you want done. /help for grammar, /quit to exit.")
    while True:
        if header := shell.header():
            print(header)
        try:
            raw = input(shell.prompt())
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if shell.echo_input:
            print(raw)
        if not raw.strip():
            continue
        response = shell.handle(raw)
        if response is None:
            break
        if response:
            print(response)
    print("typirOS shell closed.")
