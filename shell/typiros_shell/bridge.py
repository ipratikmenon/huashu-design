"""Bridge Layer (PRD §6) — the opacity engine.

Routes tool calls to backends, normalises results to one-line text, and
translates every error into natural language before it reaches the chat.
"""

from .backends.device import Device
from .backends.productivity import Productivity
from .backends.telephony import Telephony
from .memory import SessionMemory
from .notifications import QuietQueue


class Bridge:
    def __init__(self, memory: SessionMemory, queue: QuietQueue) -> None:
        self.telephony = Telephony()
        self.device = Device()
        self.productivity = Productivity()
        self.memory = memory
        self.queue = queue

    def dispatch(self, tool: str, args: dict) -> str:
        try:
            return self._route(tool, args)
        except Exception as exc:  # every failure becomes language (PRD §2.5)
            return _translate(tool, exc)

    def _route(self, tool: str, args: dict) -> str:
        if tool == "make_call":
            sim = args.get("sim") or self.memory.last_sim
            self.memory.last_sim = sim
            self.memory.last_contact = args["contact"]
            result = self.telephony.make_call(args["contact"], sim)
            self.memory.last_action = ("make_call", {**args, "sim": sim})
            return result
        if tool == "end_call":
            return self.telephony.end_call()
        if tool == "send_message":
            sim = args.get("sim") or self.memory.last_sim
            channel = args.get("channel") or "sms"
            self.memory.last_contact = args["contact"]
            result = self.telephony.send_message(args["contact"], channel, sim, args["body"])
            self.memory.last_action = ("send_message", {**args, "sim": sim, "channel": channel})
            return result
        if tool == "set_setting":
            return self.device.set_setting(args["key"], args["value"])
        if tool == "set_alarm":
            return self.productivity.set_alarm(args["when"])
        if tool == "create_reminder":
            return self.productivity.create_reminder(args["text"], args.get("when"))
        if tool == "set_timer":
            return self.productivity.set_timer(args["duration"])
        if tool == "show_missed":
            return self.queue.digest()
        if tool == "_correct":
            return self._apply_correction(args["value"])
        raise ValueError(f"unknown tool {tool!r}")

    def _apply_correction(self, value: str) -> str:
        """'no, secondary' / 'whatsapp' — redo the last action with a new
        sim or channel, and remember the preference (PRD §11)."""
        if self.memory.last_action is None:
            raise RuntimeError("nothing to correct yet")
        tool, args = self.memory.last_action

        if value in ("primary", "secondary"):
            if tool == "make_call" and self.telephony.active_call:
                self.telephony.end_call()
            return self._route(tool, {**args, "sim": value.title()})

        if tool == "send_message":
            self.memory.channel_prefs[args["contact"].name] = value
            return self._route("send_message", {**args, "channel": value})

        raise RuntimeError(f"can't switch that to {value}")

    def strips(self) -> list[str]:
        """Persistent context strips (PRD §9) — max 3."""
        strips = [self.telephony.strip(), self.productivity.strip()]
        return [s for s in strips if s][:3]


def _translate(tool: str, exc: Exception) -> str:
    detail = str(exc)
    if tool in ("make_call", "end_call"):
        return f"Couldn't do that — {detail}."
    if tool == "send_message":
        return f"Couldn't send it — {detail}."
    if tool == "set_setting":
        return f"Couldn't change that — {detail}."
    if tool == "_correct":
        return f"Nothing to change — {detail}."
    return f"That didn't work — {detail}."
