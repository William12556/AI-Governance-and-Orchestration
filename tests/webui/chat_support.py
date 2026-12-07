"""Stubs for the planner chat tests (change-e534ddb0).

StubProvider streams scripted replies without a network or a model; each
script entry is a list of StreamEvent objects or an exception to raise.
StubModels answers GET /models. Nothing here starts an MCP server.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import webui_support  # noqa: F401  puts ai/core/src and ai/webui/src on sys.path

from providers import REDACTED, StreamEvent, ToolCall

PLANNER_MODEL = "planner-model"
OTHER_MODEL = "other-model"


def text_reply(text: str, reasoning: str = "") -> list[StreamEvent]:
    events = []
    if reasoning:
        events.append(StreamEvent(kind="reasoning", text=reasoning))
    events += [StreamEvent(kind="text", text=text[:3]), StreamEvent(kind="text", text=text[3:])]
    events.append(StreamEvent(kind="done", finish_reason="stop", usage={"input_tokens": 10, "output_tokens": 5},
                              stats={"prompt_tokens": 10, "completion_tokens": 5, "duration_s": 0.5,
                                     "tokens_per_s": 10.0}))
    return events


def tool_reply(name: str, arguments: dict, call_id: str = "call00001") -> list[StreamEvent]:
    return [StreamEvent(kind="tool_call", tool_call=ToolCall(id=call_id, name=name, arguments=arguments)),
            StreamEvent(kind="done", finish_reason="tool_calls", usage=None,
                        stats={"prompt_tokens": None, "completion_tokens": None, "duration_s": 0.1,
                               "tokens_per_s": None})]


class StubModels:
    def __init__(self, ids: list[str] | None = None, error: Exception | None = None) -> None:
        self.ids = ids or []
        self.error = error

    async def list(self):
        if self.error:
            raise self.error
        return SimpleNamespace(data=[SimpleNamespace(id=i) for i in self.ids])


class StubProvider:
    """A provider with stream(), redact() and a client answering models.list()."""

    def __init__(self, script: list[Any] | None = None, models: list[str] | None = None,
                 secret: str = "", redact: bool = True, gate: asyncio.Event | None = None,
                 default: Any = None) -> None:
        self.script = list(script or [])
        self.default = default
        self.calls: list[dict] = []
        self.secret = secret
        self.do_redact = redact
        self.gate = gate
        self.kind = "omlx"
        self.client = SimpleNamespace(models=StubModels(models or [PLANNER_MODEL, OTHER_MODEL]))

    def redact(self, text: str) -> str:
        if self.secret and self.do_redact:
            return text.replace(self.secret, REDACTED)
        return text

    async def stream(self, model, messages, tools, sampling=None, max_tokens=None):
        self.calls.append({"model": model, "messages": messages, "tools": tools, "sampling": sampling})
        if self.gate is not None:
            await self.gate.wait()
        step = self.script.pop(0) if self.script else self.default
        if callable(step):
            step = step(tools)
        if isinstance(step, BaseException):
            raise step
        for event in step or text_reply("done"):
            yield event


def factory_for(provider: Any):
    """A make_provider stand-in returning provider for every name."""
    def factory(name: str, pcfg: dict) -> Any:
        return provider
    return factory


CONFIG = f"""\
providers:
  local:
    kind: omlx
    base_url: "http://127.0.0.1:9/v1"
webui:
  planner: {{ provider: local, model: "{PLANNER_MODEL}" }}
context:
  model_context_windows:
    {PLANNER_MODEL}: 32768
"""


# --- change-6f872f37 ---

def slow_factory_for(provider: Any, seconds: float = 0.5, made: list | None = None):
    """A make_provider stand-in that blocks its thread for seconds (a slow Keychain read)."""
    import time

    def factory(name: str, pcfg: dict) -> Any:
        if made is not None:
            made.append(name)
        time.sleep(seconds)
        return provider
    return factory


class LoopLag:
    """The largest gap between ticks of a 10 ms task on the running loop."""

    def __init__(self, interval: float = 0.01) -> None:
        self.interval = interval
        self.largest = 0.0
        self._task: asyncio.Task | None = None
        self._last = 0.0

    async def _tick(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            await asyncio.sleep(self.interval)
            now = loop.time()
            self.largest = max(self.largest, now - self._last)
            self._last = now

    async def __aenter__(self) -> "LoopLag":
        self._last = asyncio.get_running_loop().time()
        self._task = asyncio.create_task(self._tick())
        await asyncio.sleep(0)
        return self

    async def __aexit__(self, *exc: Any) -> None:
        assert self._task is not None
        # the gap up to now counts too: a block just before exit may leave no tick after it
        self.largest = max(self.largest, asyncio.get_running_loop().time() - self._last)
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass


# --- change-b6ea5352 (prompt-b6ea5352 T6, T12): a stub oMLX admin server ---

class StubAdmin:
    """
    An oMLX admin API stand-in: aiohttp on a free 127.0.0.1 port, in its own
    thread and event loop, so blocking urllib calls reach it from any thread.

    models: the answer of GET /admin/api/models. answers: (action, model) ->
    (status, body) for POST .../<model>/<action>; default 200. delay: seconds
    each POST waits. requests: (method, path, Authorization header or None).
    """

    def __init__(self, models: list[dict] | None = None, delay: float = 0.0) -> None:
        self.models = models or []
        self.answers: dict[tuple[str, str], tuple[int, dict]] = {}
        self.delay = delay
        self.requests: list[tuple[str, str, str | None]] = []
        self.port = 0
        self._loop: asyncio.AbstractEventLoop | None = None
        self._runner = None
        self._thread = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _app(self):
        from aiohttp import web

        async def list_models(request):
            self.requests.append(("GET", request.raw_path, request.headers.get("Authorization")))
            return web.json_response({"models": self.models})

        async def action(request):
            self.requests.append(("POST", request.raw_path, request.headers.get("Authorization")))
            if self.delay:
                await asyncio.sleep(self.delay)
            model, act = request.match_info["model"], request.match_info["action"]
            status, body = self.answers.get((act, model), (200, {"status": "ok", "model_id": model,
                                                                   "message": f"{act} done"}))
            return web.json_response(body, status=status)

        app = web.Application()
        app.router.add_get("/admin/api/models", list_models)
        app.router.add_post("/admin/api/models/{model}/{action}", action)
        return app

    def __enter__(self) -> "StubAdmin":
        import threading
        from aiohttp import web

        ready = threading.Event()

        def run() -> None:
            loop = asyncio.new_event_loop()
            self._loop = loop
            asyncio.set_event_loop(loop)
            runner = web.AppRunner(self._app())
            loop.run_until_complete(runner.setup())
            site = web.TCPSite(runner, "127.0.0.1", 0)
            loop.run_until_complete(site.start())
            self.port = site._server.sockets[0].getsockname()[1]
            self._runner = runner
            ready.set()
            loop.run_forever()
            loop.run_until_complete(runner.cleanup())
            loop.close()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        assert ready.wait(10), "stub oMLX admin server did not start"
        return self

    def __exit__(self, *exc: Any) -> None:
        assert self._loop is not None and self._thread is not None
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(10)
