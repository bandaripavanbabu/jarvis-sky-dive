"""jarvis sky dive. Plan independent requests together, forward only validated local
commands to the original session's single, cancellable action queue.

The site table and search grammar adapt OsmoDive Sites.swift (MIT, Shrey
Vaughn, 2026, fa243ca). See OSMODIVE-LICENSE. Open lists use Live.swift's
idea of named app leads. Never execute on a partial transcript.
"""

from __future__ import annotations

import asyncio
import operator
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import instant, voice_routes
from .open_links import link_error

# No inferred domains, shell commands, account IDs or custom URL handlers.
_SITES = {
    "google": ("www.google.com", "/search?q="),
    "youtube": ("www.youtube.com", "/results?search_query="),
    "wikipedia": ("en.wikipedia.org", "/w/index.php?search="),
    "reddit": ("www.reddit.com", "/search/?q="),
    "github": ("github.com", "/search?q="),
    "amazon": ("www.amazon.com", "/s?k="),
    "linkedin": ("www.linkedin.com", "/search/results/all/?keywords="),
    "maps": ("www.google.com", "/maps/search/"),
    "gmail": ("mail.google.com", "/mail/u/0/#search/"),
}
_ALIASES = {
    "you tube": "youtube",
    "git hub": "github",
    "google maps": "maps",
    "linked in": "linkedin",
    "the web": "google",
    "web": "google",
}
_APPS = {
    a.lower(): a
    for a in (
        "Notepad",
        "Paint",
        "File Explorer",
        "Safari",
        "Notes",
        "Calendar",
        "Calculator",
        "Finder",
        "Reminders",
        "Music",
        "Mail",
        "Messages",
        "Photos",
        "Preview",
        "Numbers",
        "Pages",
        "Keynote",
        "WhatsApp",
        "Discord",
        "Slack",
        "Google Chrome",
        "ChatGPT",
        "Codex",
        "System Settings",
        "Spotify",
        "Visual Studio Code",
        "FaceTime",
        "Maps",
    )
}
_APPS.update(
    {"chrome": "Google Chrome", "chat gpt": "ChatGPT", "vs code": "Visual Studio Code"}
)
_ZONES = {
    "london": "Europe/London",
    "paris": "Europe/Paris",
    "berlin": "Europe/Berlin",
    "dubai": "Asia/Dubai",
    "singapore": "Asia/Singapore",
    "tokyo": "Asia/Tokyo",
    "sydney": "Australia/Sydney",
    "toronto": "America/Toronto",
    "utc": "UTC",
    "chicago": "America/Chicago",
    "new york": "America/New_York",
    **dict.fromkeys(("los angeles", "san francisco", "seattle"), "America/Los_Angeles"),
    **dict.fromkeys(
        (
            "india",
            "hyderabad",
            "mumbai",
            "bengaluru",
            "bangalore",
            "delhi",
            "new delhi",
            "chennai",
            "kolkata",
        ),
        "Asia/Kolkata",
    ),
}
_NUMBER = r"(?:\d{1,9}(?:\.\d{1,6})?)"
_MATH = re.compile(
    rf"(?:(?:what is|what's|calculate|how much is) )?({_NUMBER})\s*"
    rf"(plus|minus|times|multiplied by|divided by|percent of|% of|[+×*/÷x-])\s*({_NUMBER})"
)
_OPS = {
    "plus": operator.add,
    "+": operator.add,
    "minus": operator.sub,
    "-": operator.sub,
    **dict.fromkeys(("times", "multiplied by", "×", "x", "*"), operator.mul),
    **dict.fromkeys(("divided by", "÷", "/"), operator.truediv),
    "percent of": lambda a, b: a * b / 100,
    "% of": lambda a, b: a * b / 100,
}
# Independent clauses only. Unclear, sequential or dependent requests use
# the existing visual planner as a whole. Never run just a prefix.
_SPLIT = re.compile(
    r"(?:[?,.;!]+\s+(?:and\s+)?|\s+(?:and|plus also)\s+)(?:also\s+)?", re.I
)
_OPEN = re.compile(
    r"(?:open up|open|launch|start|bring up) (?:the |my )?(.+?)(?: app)?", re.I
)
_CLOCK = re.compile(
    r"(?:what(?:'s| is) the (?:current )?time|what time is it|time|tell me the time) in ([a-z ]+?)(?: right now| now)?"
)
# Keep general, current, personal, safety-sensitive and screen questions on
# the normal planner. Only short, standalone encyclopedic facts qualify.
_FACT = re.compile(
    r"(?:what (?:is|was) the (?:capital|currency|population|height|area|length|diameter|distance|speed|symbol|meaning) of |"
    r"what's the (?:capital|currency|meaning) of |who (?:invented|wrote|painted|discovered|was) |"
    r"where is |define )[\w' -]{2,66}",
    re.I,
)
_DEPENDENT = re.compile(
    r"\b(?:then|after|before|instead|except|unless|actually|if|it|those|these|this|above|that|there|previous|last|current|today|now|selected|first|second|third|its|he|she|they|him|her|them|his|their|screen|cursor|app|menu|button|tab|folder|link|document|password|secret|pin|token|key|passcode|address|code|you|your|i|we|us|do not|don't|not)\b",
    re.I,
)


def screen_question(text: str) -> bool:
    """Keep these on the visual planner, but speak even a summary-only reply."""
    clean = voice_routes.without_address(text).lower().replace("’", "'").rstrip("?.! ")
    return bool(
        re.fullmatch(
            r"(?:(?:what is|what's|what do you see|what can you see) (?:visible )?on (?:my |the |this )?screen"
            r"|what am i looking at|(?:describe|read) (?:my |the |this )?screen)",
            clean,
        )
    )


def local(text: str) -> str | None:
    if reply := voice_routes.local_reply(text):
        return reply
    low = text.lower().strip().replace("’", "'").rstrip("?.! ")
    if low in {
        "what version are you",
        "which version are you",
        "are you running v3",
        "are you running version three",
        "are you running v2",
        "are you running version two",
        "what version of jarvis is this",
    }:
        return "Jarvis version three is online."
    if (clock := _CLOCK.fullmatch(low)) and (zone := _ZONES.get(clock[1])):
        try:
            now = datetime.now(ZoneInfo(zone))
        except ZoneInfoNotFoundError:
            return None
        place = clock[1].title() if zone != "UTC" else zone
        return f"It's {now.strftime('%I:%M %p').lstrip('0')} in {place}."
    if match := _MATH.fullmatch(low):
        left, op, right = match.groups()
        a, b = Decimal(left), Decimal(right)
        if not b and _OPS[op] is operator.truediv:
            return "Division by zero is undefined."
        if op == "-" and not low.startswith(
            ("calculate ", "what is ", "what's ", "how much is ")
        ):
            return None  # date or range
        with localcontext() as ctx:
            ctx.prec = 32
            result = _OPS[op](a, b)
            short = format(result, ".8f").rstrip("0").rstrip(".")
            if Decimal(short) != result:
                return (
                    "Approximately "
                    + (short if Decimal(short) else format(result, ".6g"))
                    + "."
                )
            return short + "."
    return None


def site(text: str) -> str | None:
    # A request to search a named service is explicit. Do not infer that an
    # unqualified question should send its contents to a search engine.
    if text.lower() in _ALIASES:
        return None
    for pattern, rev in (
        (r"(?:search|find|look up) (?:on |in )?(.+?) for (.+)", False),
        (r"(?:search|find|look up) (?:for )?(.+) (?:on|in) (.+?)", True),
        (
            r"(?:open|launch|go to) (.+?)(?:,? and|,? then|,) (?:search|look up|find)(?: for)? (.+)",
            False,
        ),
        (r"(google) (.+)", False),
    ):
        if not (m := re.fullmatch(pattern, text, re.I)):
            continue
        name, q = (m[2], m[1]) if rev else (m[1], m[2])
        name = _ALIASES.get(name.lower(), name.lower())
        if name not in _SITES:
            continue
        if not re.fullmatch(r"[\w +.'-]{1,90}", q) or re.search(
            r"\b(?:and|then|or|after|before|instead|also|unless|except|if|password|token|secret|credentials|private|my|this|that|these|those|it|them|here)\b",
            q,
            re.I,
        ):
            return None
        host, path = _SITES[name]
        url = f"https://{host}{path}{quote(q, safe='')}"
        if len(url) <= 190 and not link_error(url):
            return url
    return None


@dataclass(frozen=True)
class Batch:
    parts: tuple[instant.Intent, ...]
    kind: str = "jarvis_v2"

    async def run(self, answer, dispatch):
        # Do not touch the desktop until the whole utterance was understood.
        # Only a leading group of explicit opens can overlap independent facts.
        split = 0
        for part in self.parts:
            if part.kind != "open":
                break
            split += 1
        if not split or not any(p.kind == "fact" for p in self.parts):
            await dispatch(await self.prepare(answer))
            return
        pending = asyncio.create_task(Batch(self.parts[split:]).prepare(answer))
        try:
            if await dispatch(self.parts[:split]):
                await dispatch(await pending)
        finally:
            if not pending.done():
                pending.cancel()
            await asyncio.gather(pending, return_exceptions=True)

    async def prepare(self, answer):
        # Each answer gets a separate read-only, text-only model thread.
        # Limit the fan-out per session; cancelling the parent cancels them all.
        async def one(part):
            if part.kind != "fact":
                return part
            try:
                async with asyncio.timeout(12):
                    words = " ".join((await answer(part.text)).split())
                if words and len(words) <= 320 and words.isprintable():
                    return instant.Intent("say", text=words)
            except Exception as exc:
                # One failed lane must not suppress the other answers or leak query text.
                import logging

                logging.getLogger(__name__).warning(
                    "V2 short answer failed (%s)", type(exc).__name__
                )
            return instant.Intent(
                "say", text="I couldn't get an answer to that question."
            )

        async with asyncio.TaskGroup() as group:
            pending = [group.create_task(one(part)) for part in self.parts]
        # Only literal speech from the model can reach the executor. Local open
        # actions are derived solely from the exact words in the user's input.
        result = []
        for job in pending:
            item = job.result()
            if result and item.kind == result[-1].kind == "say":
                result[-1] = instant.Intent(
                    "say", text=result[-1].text + " " + item.text
                )
            else:
                result.append(item)
        return result


def route(text: str, *, facts: bool) -> Batch | None:
    if not text.isprintable() or len(text) > 360:
        return None
    clean = voice_routes.local_language(voice_routes.without_address(text).strip().rstrip("?.!। "))
    clean = re.sub(r"^(?:please |could you |can you )+", "", clean, flags=re.I)
    if url := site(clean):
        return Batch((instant.Intent("open", text=url),))
    clauses = _SPLIT.split(clean)
    if not 1 <= len(clauses) <= 3:
        return None
    parts = []
    for clause in clauses:
        s = clause.strip().rstrip("?.! ")
        if reply := local(s):
            parts.append(instant.Intent("say", text=reply))
            continue
        if (
            facts
            and len(s.split()) <= 12
            and not voice_routes._COMPLEX.search(s)
            and _FACT.fullmatch(s)
            and not _DEPENDENT.search(s)
        ):
            parts.append(instant.Intent("fact", text=s))
            continue
        if url := site(s):
            parts.append(instant.Intent("open", text=url))
            continue
        op = _OPEN.fullmatch(s)
        if op or (parts and parts[-1].kind == "open"):
            name = (op[1] if op else s).lower()
            if name in _APPS:
                parts.append(instant.Intent("open", text=_APPS[name]))
                continue
            alias = _ALIASES.get(name, name)
            if alias in _SITES:
                parts.append(
                    instant.Intent(
                        "open",
                        text="https://"
                        + _SITES[alias][0]
                        + ("/maps" if alias == "maps" else "/"),
                    )
                )
                continue
        return None
    return Batch(tuple(parts))
