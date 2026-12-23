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
from chat import omlx_admin, runner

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



@pytest.mark.parametrize("at", range(440, 520, 8))
def test_j3_a_value_at_the_place_of_the_cut(server, root, stub, at):  # noqa: F811
    """A long answer is cut after its text is redacted, so no part of a value is left."""
    bound_config(root, f"{stub.base_url}?token={PLAIN['query']}-and-more-of-it")
    stub.answer = lambda path: (500, {"error": "x" * at + f" {PLAIN['query']}-and-more-of-it " + "y" * 3000})
    app, _ = with_real_provider(server, root)

    async def go(client):
        return (await get(client, "/api/chat/model?model=local/p"),
                await post(client, "/api/chat/model/load", {"model": "local/p"}))

    for _, body in with_client(app, go):
        assert DUMMY not in json.dumps(body) and P.REDACTED in json.dumps(body) and len(json.dumps(body)) < 3000


# --- J4 (FR-03; audit-ee853b77 F-01): a malformed oMLX model list ---

LISTS = [5, True, 1.5, "a string", {"p": {"loaded": True}}, None, ..., [5, None, "p", ["p"]]]
RIGHT = {"models": [{"id": "p", "loaded": True}, {"id": "w", "is_loading": True}, {"id": "r", "loaded": False}]}


def loads(body: dict) -> list[str]:
    return [body[role]["load"] for role in ("planner", "worker", "reviewer")]


@pytest.mark.parametrize("models", LISTS, ids=lambda m: "missing" if m is ... else type(m).__name__)
def test_j4_a_malformed_list(server, root, stub, monkeypatch, models):  # noqa: F811
    monkeypatch.setattr(runner, "BOUND_TTL", 0.3)
    bound_config(root, stub.base_url)
    app, _ = with_real_provider(server, root)
    stub.answer = lambda path: (200, {} if models is ... else {"models": models})

    async def go(client):
        first = await get(client, "/api/chat/bound")
        one = await get(client, "/api/chat/model?model=local/p")
        stub.answer = lambda path: (200, RIGHT)
        kept = await get(client, "/api/chat/bound")  # within BOUND_TTL: the same answer
        await asyncio.sleep(0.35)
        return first, one, kept, await get(client, "/api/chat/bound")

    first, one, kept, later = with_client(app, go)
    assert first[0] == 200 and loads(first[1]) == ["unknown"] * 3 and first[1]["notices"] == []
    assert kept == first
    assert one[0] == 200 and one[1]["load"] == {"state": "unknown", "error": "oMLX does not list the model p"}
    assert later[0] == 200 and loads(later[1]) == ["loaded", "loading", "unloaded"]


@pytest.mark.parametrize("listing", [None, 5, "models", [{"id": "p", "loaded": True}], *(
    {"models": m} for m in LISTS if m is not ...)], ids=repr)
def test_j4_the_state_from_any_listing(listing):
    assert omlx_admin.load_state(listing, "p")["state"] == "unknown"


def test_j4_an_unexpected_error_is_not_kept(server, root, stub, monkeypatch):  # noqa: F811
    monkeypatch.setattr(runner, "BOUND_TTL", 0.3)
    bound_config(root, stub.base_url)
    stub.answer = lambda path: (200, RIGHT)
    app, svc = with_real_provider(server, root)
    real = omlx_admin.load_state

    def broken(listing, model):
        raise RuntimeError("an unexpected error")

    async def go(client):
        monkeypatch.setattr(omlx_admin, "load_state", broken)
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await svc.bound_models()
        asked = len(stub.paths)
        monkeypatch.setattr(omlx_admin, "load_state", real)
        await asyncio.sleep(0.35)
        return asked, await get(client, "/api/chat/bound")

    asked, (status, body) = with_client(app, go)
    assert asked == 1 and status == 200 and loads(body) == ["loaded", "loading", "unloaded"]


# --- J5 (FR-03): every configuration that YAML can express ---

ODD = {
    "keys of two types": "{1: a, b: c, null: d, true: e, 1.5: f}",
    "a date as a key": "{2026-12-23: a, 2026-12-23 10:00:00: b, c: d}",
    "an alias to its own list": "&own [1, *own]",
    "an alias to its own mapping": "&own {b: *own, 1: *own}",
    "a set, bytes and no number": "[!!set {a, b}, !!binary aGVsbG8=, .nan, .inf]",
}


@pytest.mark.parametrize("odd", list(ODD))
def test_j5_a_configuration_with_odd_values(server, root, stub, odd):  # noqa: F811
    bound_config(root, stub.base_url)
    path = root / "ai" / "config.yaml"
    path.write_text(path.read_text() + f"odd: {ODD[odd]}\n")
    stub.answer = lambda path: (200, RIGHT)
    app, _ = with_real_provider(server, root)

    async def go(client):
        out = [await get(client, "/api/chat/bound")]
        path.write_text(path.read_text() + "# a comment changes no value\n")
        out.append(await get(client, "/api/chat/bound"))
        asked = len(stub.paths)
        path.write_text(path.read_text() + "more: 1\n")
        return *out, asked, await get(client, "/api/chat/bound"), len(stub.paths)

    first, second, asked, changed, asked_again = with_client(app, go)
    assert first[0] == 200 and loads(first[1]) == ["loaded", "loading", "unloaded"]
    assert second == first and asked == 1  # the kept answer
    assert changed == first and asked_again == 2


@pytest.mark.parametrize("line", ["odd: 2026-13-45", "odd: [", "odd: {? [1] : 2}", "providers: 5",
                                  "odd: " + "[" * 3000 + "]" * 3000], ids=["date", "open", "key", "providers", "deep"])
def test_j5_a_configuration_that_cannot_be_used(server, root, line):  # noqa: F811
    (root / "ai" / "config.yaml").write_text(line + "\n")
    app, _ = with_real_provider(server, root)
    status, body = with_client(app, lambda c: get(c, "/api/chat/bound"))
    assert status == 200 and body == {"planner": None, "worker": None, "reviewer": None, "notices": []}


@pytest.mark.parametrize("odd", ["1: a, b: c", "odd: &own [*own]", "2026-12-23: a, z: b"])
def test_j5_odd_values_in_the_provider(server, root, stub, odd):  # noqa: F811
    """The provider cannot be compared with the one kept, so its models are unknown."""
    bound_config(root, stub.base_url)
    path = root / "ai" / "config.yaml"
    path.write_text(path.read_text().replace("{kind: omlx, ", f"{{kind: omlx, {odd}, "))
    app, _ = with_real_provider(server, root)

    async def go(client):
        return (await get(client, "/api/chat/bound"), await get(client, "/api/chat/model?model=local/p"),
                await post(client, "/api/chat/model/load", {"model": "local/p"}))

    bound, model, load = with_client(app, go)
    assert bound[0] == 200 and loads(bound[1]) == ["unknown"] * 3
    assert model[0] == 200 and model[1]["load"]["state"] == "unknown"
    assert load[0] == 400


@pytest.mark.parametrize("kind", ["2026-12-23", "5", "[1]", "&own [*own]"])
def test_j5_a_kind_that_is_no_text(server, root, kind):  # noqa: F811
    bound_config(root, "http://127.0.0.1:9/v1")
    path = root / "ai" / "config.yaml"
    path.write_text(path.read_text().replace("kind: omlx", f"kind: {kind}"))
    app, _ = with_real_provider(server, root)
    status, body = with_client(app, lambda c: get(c, "/api/chat/bound"))
    assert status == 200 and body["planner"] == {"provider": "local", "model": "p", "kind": None, "load": None}
