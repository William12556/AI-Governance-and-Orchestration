"""Shared helpers for the web GUI server tests (change-12dc7ae4).

Adds ai/core/src and ai/webui/src to sys.path. The server module is loaded
under the name webui_server, because tests/engine imports engine-mcp's
server.py as 'server'.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from typing import Any, Awaitable, Callable

REPO = Path(__file__).resolve().parents[2]
WEBUI_SRC = REPO / "ai" / "webui" / "src"
CORE_SRC = REPO / "ai" / "core" / "src"
for _p in (str(CORE_SRC), str(WEBUI_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TOKEN = "test-token-0123456789"
PORT = 8731
HOST_HEADER = f"127.0.0.1:{PORT}"


def load_server():
    """ai/webui/src/server.py as module webui_server."""
    if "webui_server" in sys.modules:
        return sys.modules["webui_server"]
    spec = importlib.util.spec_from_file_location("webui_server", WEBUI_SRC / "server.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["webui_server"] = module
    spec.loader.exec_module(module)
    return module


def headers(cookie: str | None = TOKEN, host: str | None = HOST_HEADER, **extra: str) -> dict[str, str]:
    """Request headers: Host and the session cookie, plus extras."""
    out: dict[str, str] = {}
    if host is not None:
        out["Host"] = host
    if cookie is not None:
        out["Cookie"] = f"aigo_token={cookie}"
    out.update(extra)
    return out


def with_client(app, fn: Callable[[Any], Awaitable[Any]]) -> Any:
    """Run fn(client) against app on 127.0.0.1 with aiohttp's TestServer."""
    from aiohttp.test_utils import TestClient, TestServer

    async def go():
        async with TestClient(TestServer(app, host="127.0.0.1")) as client:
            return await fn(client)

    return asyncio.run(go())


def write_plugin(folder: Path, name: str, *, plugin_id: str | None = None, label: str = "Label",
                 order: Any = 10, screen: str = "screen.js", routes: str | None = None,
                 routes_body: str | None = None, files: dict[str, str] | None = None) -> Path:
    """Write a fixture plugin folder."""
    d = folder / name
    d.mkdir(parents=True, exist_ok=True)
    lines = [f"id: {plugin_id or name}", f"label: {label!s}", f"order: {order}", f"screen: {screen}"]
    if routes is not None:
        lines.append(f"routes: {routes}")
    (d / "plugin.yaml").write_text("\n".join(lines) + "\n")
    if screen.endswith(".js") and "/" not in screen:
        (d / screen).write_text("export function render(api) { api.element.textContent = 'x'; }\n")
    if routes is not None and routes_body is not None:
        (d / routes).write_text(routes_body)
    for rel, text in (files or {}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text)
    return d


ECHO_ROUTES = '''\
from aiohttp import web


async def echo(request):
    return web.json_response({"ok": True, "method": request.method})


def register(app, ctx):
    app.router.add_get("/echo", echo)
    app.router.add_post("/echo", echo)
'''
