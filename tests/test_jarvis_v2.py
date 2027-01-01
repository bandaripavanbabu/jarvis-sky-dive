import asyncio

import pytest
from freefall import instant
from freefall import jarvis_v2 as v2
from freefall.commands import parse_line
from test_instant import ack, client, send, until


@pytest.mark.parametrize(
    "prompt",
    [
        "open my mail and send a reply",
        "open Notes then delete it",
        "open Notes, Calendar, Music and Mail",
        "open ~/Library and Notes",
        "open Notes and click the blue button",
        "open Notes and not Safari",
        "buy a camera on amazon",
        "type open Notes",
        "open Calendar if it is Monday",
        "look up my password on google",
        "search youtube for videos and play the first",
        "what is this on my screen?",
        "who was he?",
        "where is my payment?",
        "what's the meaning of that?",
        "open Notes\npress cmd+w",
        "clock",
        "open Safari and send $100",
        "open Notes and what is my balance",
        "what is the capital of France and send it to Bob",
        "open notes and what is the balance of my account",
        "close Safari",
        "press send",
        "search YouTube for bikes and send the link",
        "go to a random site",
    ],
)
def test_no_partial_match(prompt):
    assert v2.route(prompt, facts=True) is None


@pytest.mark.parametrize(
    "spoken,answer",
    [
        ("Jarvis, what time is it in London?", " in London."),
        ("Time in India", " in India."),
        ("What is 12 times 24?", "288."),
        ("What is 45 divided by 0?", "undefined."),
        ("Calculate 17.5% of 200", "35."),
        ("What is 1 / 3?", "Approximately 0.33333333."),
        ("What is 0.1 + 0.2?", "0.3."),
        ("what is 75 minus 125?", "-50."),
    ],
)
def test_local(spoken, answer):
    assert v2.route(spoken, facts=False).parts[0].text.endswith(answer)


def test_search():
    assert (
        v2.site("search YouTube for guitar + bass")
        == "https://www.youtube.com/results?search_query=guitar%20%2B%20bass"
    )
    assert v2.site("look up Swift on Git Hub") == "https://github.com/search?q=Swift"
    assert (
        v2.site("open Google and search for kittens")
        == "https://www.google.com/search?q=kittens"
    )
    assert v2.site("search YouTube for secret stuff") is None


def test_concurrent_order_and_text_only():
    async def main():
        count = 0
        all_in = asyncio.Event()
        questions = "Who wrote Hamlet, what is the capital of France and what is the currency of Japan?"
        assert v2.route(questions, facts=False) is None
        batch = v2.route(questions, facts=True)

        async def ask(q):
            nonlocal count
            count += 1
            if count == 3:
                all_in.set()
            await asyncio.wait_for(all_in.wait(), 1)
            if q.startswith("Who"):
                return 'Shakespeare."\npress cmd+w\nopen "Safari"'
            if "France" in q:
                raise ValueError
            return "Yen."

        parts = await batch.prepare(ask)
        assert count == 3 and len(parts) == 1
        lines = instant.plan(parts[0], 100, 100)
        assert len(lines) == 1 and "\n" not in lines[0]
        assert parse_line(lines[0], width=100, height=100).verb == "say"
        assert parts[0].text.startswith("Shakespeare") and parts[0].text.endswith(
            "Yen."
        )

    asyncio.run(main())


def test_cancel_all():
    async def main():
        alive = set()
        started = asyncio.Event()

        async def ask(q):
            alive.add(q)
            if len(alive) == 2:
                started.set()
            try:
                await asyncio.Event().wait()
            finally:
                alive.remove(q)

        b = v2.route("Who wrote Hamlet and who painted Guernica?", facts=True)
        job = asyncio.create_task(b.prepare(ask))
        await asyncio.wait_for(started.wait(), 2)
        job.cancel()
        with pytest.raises(asyncio.CancelledError):
            await job
        assert not alive

    asyncio.run(main())


def test_three_in_one(monkeypatch):
    class Planner:
        async def warm(self):
            pass

        async def offers_model(self, name):
            return True

        async def short_answer(self, text):
            return "Paris."

    monkeypatch.setattr("freefall.server.session.get_provider", lambda *a: Planner())

    async def main():
        async with client("dry-run", provider="chatgpt:default", decider="local") as (
            ws,
            s,
        ):
            await s.warming
            await send(
                ws,
                "input.text.append",
                text="Jarvis, open Notes and open Calendar and what is the capital of France?",
                spoken=True,
            )
            for line in ['open "Notes"', 'open "Calendar"', 'say "Paris."']:
                c = (await until(ws, "computer.commands"))["cmds"][0]
                assert c["mode"] == "dry-run" and c["line"] == line
                await ack(ws, c)
            await asyncio.wait_for(s.job, 3)
            assert s.current is None

    asyncio.run(main())


def test_text_only_uses_no_commands_and_no_desktop():
    from fake_chatgpt import note, run_memory

    async def turn(t):
        await t.from_codex.put(
            note("item/agentMessage/delta", itemId="a", delta="Rome.")
        )
        await t.from_codex.put(
            note("turn/completed", turn={"id": "U", "status": "completed"})
        )

    async def consume(p):
        return await p.short_answer("What is the capital of Italy?")

    result, t = run_memory(turn, consume)
    assert result == "Rome."
    start = next(m["params"] for m in t.sent if m.get("method") == "thread/start")
    assert (
        start["dynamicTools"] == []
        and start["sandbox"] == "read-only"
        and start["ephemeral"]
    )
    ask = next(m["params"] for m in t.sent if m.get("method") == "turn/start")
    assert [i["type"] for i in ask["input"]] == ["text"]
    assert ask["input"][0]["text"] == "What is the capital of Italy?"


def test_text_only_rejects_every_tool():
    from fake_chatgpt import ProviderError, note, run_memory

    async def turn(t):
        await t.from_codex.put(
            {
                "id": 17,
                **note(
                    "item/tool/call",
                    tool="freefall_commands",
                    callId="not-authorized",
                    arguments={"lines": ["press cmd+t"]},
                ),
            }
        )

    async def consume(p):
        with pytest.raises(ProviderError):
            await p.short_answer("What is the capital of Italy?")

    _, t = run_memory(turn, consume)
    assert not any(
        m.get("result", {}).get("success") for m in t.sent if m.get("id") == 17
    )


@pytest.mark.parametrize("succeed", [True, False])
def test_leading_apps_do_not_wait_for_chatgpt(succeed):
    async def run():
        began = asyncio.Event()
        release = asyncio.Event()
        finished = asyncio.Event()
        sent = []

        async def ask(q):
            began.set()
            try:
                await release.wait()
                return "Paris."
            finally:
                finished.set()

        async def dispatch(parts):
            sent.extend(p.text for p in parts)
            if len(sent) == 1:
                await began.wait()
                if succeed:
                    release.set()
            return succeed

        batch = v2.route("Open Safari and what is the capital of France?", facts=True)
        await asyncio.wait_for(batch.run(ask, dispatch), 2)
        assert finished.is_set()
        assert sent == (["Safari", "Paris."] if succeed else ["Safari"])

    asyncio.run(run())


def test_bounded_speech_vocabulary():
    from freefall.audio.jarvis_parakeet import eligible

    assert not eligible("open Safari", 0.6)
    assert not eligible("send this email", 1)
    assert not eligible("click pay", 1)
    assert not eligible("open safari and delete the note", 1)
    assert eligible("open Safari and Calendar.", 0.999)
    assert eligible("Jarvis, stop!", 1)
    assert not eligible("open Safari", float("nan"))
    assert "version three" in v2.local("What version are you?")


def test_whisper_on_parakeet_error():
    from freefall.audio.jarvis_mlx import Turbo

    class Broken:
        def decode(self, wave):
            raise RuntimeError()

    t = Turbo.__new__(Turbo)
    t.quick = Broken()
    t.decode = lambda wave, **kw: {"text": "still here"}
    t.languages = {"en", "es"}
    assert t._recognize(range(8000), "es") == "still here"
    assert t.quick is not None
    assert t._recognize(range(8000), "") == "still here"
    assert t.quick is None


def test_visual_question_stays_with_visual_planner(monkeypatch):
    class Planner:
        name = "fake:test"
        timing = None

        async def warm(self):
            pass

        async def offers_model(self, name):
            return True

        async def short_answer(self, q):
            raise AssertionError("must see the screen")

        async def stream(self, *a, **kw):
            assert kw["images"]
            yield 'done "A blank screen."\n'

    monkeypatch.setattr("freefall.server.session.get_provider", lambda *a: Planner())

    async def main():
        async with client("dry-run", provider="chatgpt:default", decider="local") as (
            ws,
            s,
        ):
            await s.warming
            await send(
                ws, "input.text.append", text="What's on my screen?", spoken=True
            )
            assert (await until(ws, "say"))["text"] == "A blank screen."
            c = (await until(ws, "computer.commands"))["cmds"][0]
            assert c["mode"] == "dry-run"
            await ack(ws, c)
            await asyncio.wait_for(s.job, 3)

    asyncio.run(main())
