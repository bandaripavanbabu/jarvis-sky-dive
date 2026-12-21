"""Short spoken requests. Leave ambiguous requests and multi-step work with the default planner."""
from __future__ import annotations

import re
from datetime import datetime

FAST_MODEL = "gpt-6.2-sol"
_ADDRESS = re.compile(r"^(?:(?:hey|oy|hi|okay|ok)[,\s]+)?jarvis(?:[,:.!?\s]+|$)", re.I)
_LEAD = re.compile(r"^(?:(?:can|could|would) you\s+|please\s+)+", re.I)
_CLOCK = {
    "what time is it", "what time is it now", "what's the time", "what is the time",
    "tell me the time", "tell me what time it is", "what is the current time",
}
_DATE = {"what's the date", "what is the date", "what's today's date", "what is today's date",
         "what day is it", "what day is it today", "what's the date today", "what is the date today"}
# Simple factual queries only. No task verbs, account information, or on-screen references.
_FACT = re.compile(
    r"(?:(?:what(?:'s| is| are)|where is|who (?:is|was)|how (?:many|much|long|far|tall|old)|"
    r"when (?:is|was|did)|define|what does) [\w' .%+*/-]+)", re.I)
_COMPLEX = re.compile(
    r"\b(?:and|then|after|before|compare|analyse|analyze|research|explain|why|my|our|me|this|that|it|these|those|"
    r"here|screen|window|page|file|email|account|payment|finance|transactions?|balance|tax|legal|medical|dose|"
    r"open|send|delete|close|click|buy|sell|run|write|search|find|create|show|check|change|update)\b", re.I)


def without_address(text: str) -> str:
    return _ADDRESS.sub("", text.strip(), count=1)


def local_reply(text: str) -> str | None:
    raw = without_address(text).lower().replace("’", "'").rstrip("?.! ")
    s = _LEAD.sub("", raw)
    if s in _CLOCK:
        return datetime.now().strftime("It's %I:%M %p.").replace("It's 0", "It's ")
    if s in _DATE:
        return datetime.now().strftime("Today is %A, %B %d, %Y.").replace(" 0", " ")
    if raw in {"are you there", "are you listening", "are you ready", "can you hear me"}:
        return "I'm here, sir."
    return None


def simple_question(text: str) -> bool:
    if len(text) > 100:
        return False
    s = without_address(text).replace("’", "'").rstrip("?.! ")
    return len(s.split()) <= 12 and not _COMPLEX.search(s) and bool(_FACT.fullmatch(s))
