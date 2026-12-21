import asyncio
import pytest
from freefall import instant, voice_routes
from freefall.audio import local_speech
from freefall.audio.utterance import is_stop
from test_instant import client, send, until, ack, NoNetwork


@pytest.mark.parametrize("text", [
    "Jarvis, open Safari.", "Hey Jarvis, can you open Safari?",
    "Oy Jarvis, please launch Safari!", "Could you open Safari?",
])
def test_fast_open(text):
    assert instant.match(text) == instant.Intent("open",text="Safari")


def test_normalization_keeps_safety_and_dictation():
    assert is_stop("Hey Jarvis, stop!")
    assert instant.match("Jarvis, type “Where is it?”").text == "Where is it?"
    assert instant.match("Jarvis, open Safari and send a message") is None
    assert instant.match("Jarvis, next tab", app="Terminal") is not None  # Ctrl-tab is global
    assert instant.match("Jarvis, go back", app="Terminal") is None
    assert instant.match("Jarvis, could you scroll down?").kind == "scroll"
    assert instant.match("What time is it in Paris?") is None
    assert instant.match("What day is it today?").kind == "say"
    assert instant.match("Jarvis, what time is it?").kind == "say"
    assert instant.match("Jarvis, can you hear me?").kind == "say"


def test_same_plan_only_for_simple_facts():
    for q in ["What is the capital of France?", "How many minutes are in two hours?", "Jarvis, who was Einstein?"]:
        assert voice_routes.simple_question(q)
    for q in ["What is on my screen?", "How much is my balance?", "Open a browser", "What is 2 plus 2 and then open Notes?"]:
        assert not voice_routes.simple_question(q)


def test_mlx_stays_local_on_decode_failure(monkeypatch):
    class Broken:
        spec = "whisper:turbo"
        def transcribe(self, *args):
            raise RuntimeError("decode")
    class Backup:
        def __init__(self, spec):
            self.spec = spec
        def transcribe(self, pcm, rate, hint):
            return 'local backup'
    monkeypatch.setattr(local_speech.jarvis_mlx, "Turbo", Broken)
    monkeypatch.setattr(local_speech, "_model", Broken())
    monkeypatch.setattr(local_speech, "Model", Backup)
    assert local_speech._run("whisper:turbo", b"hello") == "local backup"
    assert isinstance(local_speech._model, Backup)


def test_offline_voice_answer(monkeypatch):
    net=NoNetwork(monkeypatch)
    async def run():
        async with client("dry-run") as (ws,s):
            await send(ws,"input.text.append",text="Jarvis, what time is it?",spoken=True)
            data=await until(ws,"say")
            assert data["text"].startswith("It's ")
            c=(await until(ws,"computer.commands"))["cmds"][0]
            assert c["line"].startswith("say ")
            await ack(ws,c)
            await asyncio.wait_for(s.job,2)
    asyncio.run(run())
    assert not net.calls


@pytest.mark.parametrize("fast,spoken,model", [(True,True,"gpt-6.2-sol"), (False,True,"default"),(True,False,"default")])
def test_spoken_routing_and_summary_only_reply(monkeypatch,fast,spoken,model):
    built=[]
    class Planner:
        name = "fake:test"
        timing = None
        async def warm(self):
            return None
        async def offers_model(self,name):
            return fast
        async def stream(self,*a,**kw):
            yield 'done "Paris."\n'
    def planner(spec,*args):
        built.append(spec)
        return Planner()
    monkeypatch.setattr("freefall.server.session.get_provider",planner)
    async def run():
        async with client("dry-run",provider="chatgpt:default",decider="fake") as (ws,s):
            await s.warming
            await send(ws,"input.text.append",text="What is the capital of France?",spoken=spoken)
            if spoken:
                assert (await until(ws,"say"))["text"] == "Paris."
            c=(await until(ws,"computer.commands"))["cmds"][0]
            await ack(ws,c)
            await asyncio.wait_for(s.job,3)
            assert built[-1] == "chatgpt:" + model
    asyncio.run(run())
