"""
Findings of audit-ee853b77 against the RC1 gate, web GUI part (change-9981cccd
FR-02, FR-03; prompt-9981cccd J1 of the chat and J3 to J5). J1 of the engine,
J2 and J6 to J8 are in tests/engine/test_rc1_state_reads.py.

No network beyond a stub server on this machine, no model; the tokens are
dummies.
"""

from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from test_webui_commit_first import events_of, make_app, wait_idle
from test_webui_rc1_completion import bound_config, get, post, root  # noqa: F401 - fixture
from webui_support import with_client

import providers as P

# --- J1, J3 (FR-02; audit-ee853b77 F-03, O-01): a server that repeats parts of its address ---

DUMMY = "Zq9"  # in each credential part of the address; in no other text
PLAIN = {"param": "Zq9a:p@ram", "query": "Zq9b:qu@ry", "fragment": "Zq9c:fr@gm"}
ENCODED = {name: text.replace(":", "%3A").replace("@", "%40") for name, text in PLAIN.items()}


class _Stub(BaseHTTPRequestHandler):
    """Answers every request with the status and the body that server.answer(path) gives."""

    def _answer(self):
        if length := int(self.headers.get("Content-Length") or 0):
            self.rfile.read(length)
        self.server.paths.append(self.path)
        status, body = self.server.answer(self.path)
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _answer  # noqa: N815

    def log_message(self, *args):
        pass


@pytest.fixture
def stub():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Stub)
    srv.paths, srv.answer = [], lambda path: (200, {})
    srv.base_url = f"http://127.0.0.1:{srv.server_address[1]}/v1"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def repeats(path: str) -> str:
    return " | ".join([f"cannot serve {path} here", *PLAIN.values(), *ENCODED.values(),
                       *(f"token={v} is unknown" for v in (*PLAIN.values(), *ENCODED.values()))])


def with_real_provider(server, root: Path):  # noqa: F811
    """The application whose providers make_provider builds, as in use."""
    app, svc = make_app(server, root)
    svc.providers.factory = P.make_provider
    return app, svc


@pytest.mark.parametrize("parts", [PLAIN, ENCODED], ids=["plain", "encoded"])
@pytest.mark.parametrize("status", [404, 401, 500])
def test_j1_j3_the_answers_of_the_chat(server, root, stub, parts, status, caplog):  # noqa: F811
    bound_config(root, f"{stub.base_url};token={parts['param']}?token={parts['query']}&x=1#token={parts['fragment']}")
    stub.answer = lambda path: (status, {"detail": repeats(path), "error": {"message": repeats(path)}})
    app, svc = with_real_provider(server, root)

    async def go(client):
        out = {"model": await get(client, "/api/chat/model?model=local/p"),
               "load": await post(client, "/api/chat/model/load", {"model": "local/p"}),
               "unload": await post(client, "/api/chat/model/unload", {"model": "local/p"}),
               "models": await get(client, "/api/chat/models?refresh=1"),
               "bound": await get(client, "/api/chat/bound")}
        assert (await post(client, "/api/chat/sessions/project/messages", {"content": "hello"}))[0] == 202
        await wait_idle(svc)
        out["session"] = await get(client, "/api/chat/sessions/project")
        return out

    got = with_client(app, go)
    assert not [name for name, answer in got.items() if DUMMY in json.dumps(answer)]
    assert DUMMY not in caplog.text and [p for p in stub.paths if DUMMY in p]
    http = status if status < 500 else 502
    assert [got[k][0] for k in ("model", "load", "unload", "models", "bound", "session")] == [
        200, http, http, 200, 200, 200]
    local = next(p for p in got["models"][1]["providers"] if p["name"] == "local")
    errors = {"model": got["model"][1]["load"]["error"], "load": json.dumps(got["load"][1]),
              "models": local["error"], "chat": events_of(root, "project")[-1]["text"]}
    for name, text in errors.items():  # the text is shown, with its status and without the parts
        assert P.REDACTED in text and str(status) in text and "cannot serve /v1;" in text, name
    assert got["model"][1]["load"]["state"] == "unknown"
