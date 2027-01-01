import json
from urllib.parse import unquote, urlsplit

import pytest

from freefall import jarvis_v2, visuals
from freefall.audio.utterance import is_stop


def test_atlas_uses_public_place_fields_only():
    route = visuals.display("Jarvis, draw a line from Hyderabad to London on the map.")
    assert route["km"] == 7719
    assert route["names"] == ["Hyderabad", "London"]
    assert len(route["coords"]) == 4
    url = urlsplit(visuals.viewer_url({**route, "prompt": "private input"}))
    assert url.scheme == "file" and url.path.endswith("/atlas/index.html")
    assert set(json.loads(unquote(url.fragment))) == {"view", "names", "coords", "km"}
    assert visuals.display("locate Tokyo on the globe")["names"] == ["Tokyo"]
    assert visuals.display("London to London")["km"] == 0
    assert visuals.distance(["A", 0, 0], ["B", 180, 0]) == 20015


@pytest.mark.parametrize("text", [
    "don't show the globe", "show globe and close apps", "type Hey Ultron",
    "show a route from Nowhereville to London", "open https://example.org",
    "locate <script> on the globe", "hey jarvis\nopen globe", "x" * 200,
])
def test_no_display_match(text):
    assert visuals.display(text) is None


@pytest.mark.parametrize("text, view", [
    ("hey Ultron", "red"), ("arise", "red"), ("the world needs saving", "red"),
    ("Hey Jarvis!", "blue"), ("show me the globe", "globe"), ("open hologram", "inspect"),
    ("break it apart", "split"), ("put it back together", "join"), ("close globe", "close"),
])
def test_local_display(text, view):
    assert visuals.display(text)["view"] == view


def test_language_aliases():
    for request in ("जार्विस, कैलकुलेटर खोलो।", "Calculator khol do"):
        part, = jarvis_v2.route(request, facts=False).parts
        assert (part.kind, part.text) == ("open", "Calculator")
    assert jarvis_v2.route("calculator mat kholo", facts=False) is None
    for phrase in ("Ultron, ruko!", "बस करो", "adios Jarvis", "bye my man", "see you later"):
        assert is_stop(phrase)
    assert not is_stop("type see you later")
