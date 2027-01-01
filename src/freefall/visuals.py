"""Local presentation requests. No user-supplied URLs, files or executable actions."""
from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from .voice_routes import without_address

_HERE = Path(__file__).resolve().parent
_ROUTE = re.compile(
    r"(?:(?:show|plot|draw|map|trace|connect|point)(?: me)? )?"
    r"(?:(?:a |the )?(?:flight path|line|route|distance|arc) )?(?:from |between )?"
    r"(.{1,50}?) (?:to|and) (.{1,50}?)(?: on (?:the )?(?:map|globe))?"
)
_MODES = {
    "arise": "red", "hey ultron": "red", "the world needs saving": "red",
    "ultron mode": "red", "hey jarvis": "blue", "oy jarvis": "blue", "jarvis mode": "blue",
}


@lru_cache(maxsize=1)
def cities():
    return json.loads((_HERE / "cities.json").read_text(encoding="utf-8"))


def city(name):
    if not re.fullmatch(r"[\w .’'-]+", name):
        return None
    ascii_name = unicodedata.normalize("NFKD", name)
    plain = "".join(ch for ch in ascii_name if not unicodedata.combining(ch))
    if not plain.replace("’", "'").isascii():
        return None
    return cities().get(" ".join(re.findall("[a-z0-9]+", plain)))


def distance(a, b):
    _, lon, lat = a
    _, x, y = b
    h = math.sin(math.radians(y - lat) / 2) ** 2
    h += math.cos(math.radians(y)) * math.cos(math.radians(lat)) * math.sin(math.radians(x - lon) / 2) ** 2
    return round(12742 * math.asin(math.sqrt(min(1, h))))


def display(text: str) -> dict | None:
    if len(text) > 180 or not text.isprintable():
        return None
    phrase = " ".join(text.casefold().split()).strip(" .!?।")
    if mode := _MODES.get(phrase.replace("hey, ", "hey ")):
        return {"view": mode, "reply": "I have come to save the world." if mode == "red" else "At your service."}
    s = re.sub(r"^(?:please |can you |could you )", "", without_address(phrase))
    if re.fullmatch(r"(?:(?:open|show|display)(?: me)? )?(?:the |a )?(?:3d |holographic )?(?:globe|earth|atlas)", s):
        return {"view": "globe", "reply": "Globe ready."}
    if s in {"close globe", "hide globe", "close atlas", "close the globe", "close hologram"}:
        return {"view": "close", "reply": ""}
    if s in {"open hologram", "inspect an image", "open image inspector", "make a hologram"}:
        return {"view": "inspect", "reply": "Choose an image in Atlas."}
    if s in {"break it apart", "explode the hologram", "put it back together", "reassemble it"}:
        return {"view": "split" if s.startswith(("break", "explode")) else "join", "reply": ""}
    if m := re.fullmatch(r"(?:show|locate|find) (.{1,50}) on (?:the )?globe", s):
        if p := city(m[1]):
            return {"view": "globe", "names": [p[0]], "coords": p[1:], "reply": p[0] + "."}
    if " to " in s or s.startswith(("distance between ", "connect ", "draw a line between ")):
        if m := _ROUTE.fullmatch(s):
            a, b = map(city, m.groups())
            if a and b:
                km = distance(a, b)
                return {"view": "globe", "names": [a[0], b[0]], "coords": a[1:] + b[1:], "km": km,
                        "reply": f"{a[0]} to {b[0]}. Approximately {km:,} kilometers."}
    return None


def viewer_url(event):
    # Only normalized public location data enters browser history.
    data = {k: event[k] for k in ("view", "names", "coords", "km") if k in event}
    return (_HERE / "atlas/index.html").as_uri() + "#" + quote(json.dumps(data), safe="")
