import asyncio
from freefall.providers import chatgpt
from freefall.providers.base import ProviderError

class MemoryTransport(chatgpt.Transport):
    """Codex on the other end of two queues, driven by a test coroutine."""

    def __init__(self):
        self.to_codex: asyncio.Queue = asyncio.Queue()
        self.from_codex: asyncio.Queue = asyncio.Queue()
        self.sent: list[dict] = []

    async def send(self, msg):
        self.sent.append(msg)
        await self.to_codex.put(msg)

    async def recv(self):
        return await self.from_codex.get()

    async def close(self):
        await self.from_codex.put(None)


async def fake_codex(t: MemoryTransport, on_turn):
    while True:
        msg = await t.to_codex.get()
        m, rid = msg.get("method"), msg.get("id")
        if m == "initialize":
            await t.from_codex.put({"id": rid, "result": {}})
        elif m == "account/read":
            await t.from_codex.put({"id": rid, "result": {"account": {"type": "chatgpt", "planType": "plus"}}})
        elif m == "mcpServerStatus/list":
            await t.from_codex.put({"id": rid, "result": {"data": [], "nextCursor": None}})
        elif m == "thread/start":
            await t.from_codex.put({"id": rid, "result": {"thread": {"id": "T"}}})
        elif m == "turn/start":
            await t.from_codex.put({"id": rid, "result": {"turn": {"id": "U", "status": "inProgress", "items": []}}})
            await on_turn(t)
        elif m == "turn/interrupt":
            await t.from_codex.put({"id": rid, "result": {}})


def run_memory(on_turn, consume):
    async def go():
        t = MemoryTransport()
        peer = asyncio.create_task(fake_codex(t, on_turn))
        p = chatgpt.ChatGPTProvider("", argv=["codex", "app-server"], transport_factory=lambda argv, cwd: t)
        try:
            return await consume(p), t
        finally:
            peer.cancel()
            await chatgpt.close_all()

    return asyncio.run(go())


def note(method, **params):
    return {"method": method, "params": {"threadId": "T", "turnId": "U", **params}}
