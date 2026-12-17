"""
Tests of change-fede76db (web GUI Model tab defect bundle), K1 to K11.

K1, K2   static checks of chat.js and chat-settings.js (FR-01, FR-02)
K3       a parent key the line model cannot find is refused (FR-03)
K4, K5   the check of write_atomic immediately before the rename (FR-04)
K6       no credential in the live context-window query log lines (FR-05)
K7, K8   the re-read refusal and the engine check under the lock (FR-06; audit-b5ecda1f A1, A2, A11)
K9, K10  the GUI window cache and the worker-thread calls (FR-06; audit-0ba10345 C1 to C5, C8)
K11      the cut of a session whose first entry is an assistant message (FR-06; audit-c618f79d B3, B10)

K12 is test_t7_context_for_item_session in test_webui_chat_services.py.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

import atomic
import providers
from chat import context, runner
from services import config_writer as cw

from test_webui_model_tab_roles import (M6, M8, PROVIDERS, SOLAX, _function, cfg_root, make_app, post_headers,
                                        proj, read, refused, role, running, window)  # noqa: F401 (proj fixture)
from webui_support import REPO, with_client

STATIC = REPO / "ai" / "webui" / "static"
UNFOUND = "written in a form the GUI cannot edit (a quoted key or a byte order mark); edit ai/config.yaml by hand"


# --- K1, K2 (FR-01, FR-02): static checks ---

def _state_handler(text: str) -> str:
    start = text.index("on('state', data => {")
    return text[start:text.index("\n  });", start)]


def test_k1_chat_redraws_model_tab():
    chat = (STATIC / "chat.js").read_text()
    assert "change-fede76db" in chat.split("*/")[0]
    handler = _state_handler(chat)
    assert "if (areas.includes('config')) settings.configChanged();" in handler
    assert "if (areas.includes('engine') && !areas.includes('config')) settings.configChanged();" in handler
    on_message = _function(chat, "onMessage")
    inside = on_message[on_message.index("if (data.session === state.current) {"):on_message.index("loadList();")]
    assert inside.index("loadSession();") < inside.index("settings.configChanged();")
    settings = (STATIC / "chat-settings.js").read_text()
    changed = _function(settings, "configChanged")
    for guard in ("drawer.hidden", "view.tab !== 'model'", "afterInteraction(", "INPUT|SELECT|TEXTAREA"):
        assert guard in changed


def test_k2_load_disabled_while_unknown():
    text = (STATIC / "chat-settings.js").read_text()
    assert "change-fede76db" in text.split("*/")[0]
    draw = _function(text, "drawLoad")
    assert "|| state === 'unknown';" in draw
    assert "if (state === 'unknown') load.title = 'oMLX is not reachable or does not list this model';" in draw
    assert "unload.disabled = state !== 'loaded';" in draw
    assert "innerHTML" not in text


# --- K3 (FR-03): a parent key the line model cannot find ---

@pytest.mark.parametrize("text,change,key", [
    (PROVIDERS + '"webui":\n  planner: { provider: omlx, model: a }\n',
     {"kind": "planner", "provider": "omlx", "model": "b"}, "webui"),
    ("\ufeffwebui:\n  port: 8731\n" + PROVIDERS, {"kind": "planner", "provider": "omlx", "model": "b"}, "webui"),
    (PROVIDERS + '"roles":\n  worker: { provider: omlx, model: a }\n  reviewer: { provider: omlx, model: a }\n',
     role("worker", "b"), "roles"),
    (PROVIDERS + '"context":\n  model_context_windows:\n    m: 10\n', window("m", 20), "context"),
], ids=["quoted-webui", "bom-webui", "quoted-roles", "quoted-context"])
def test_k3_unfound_parent_refused(tmp_path, text, change, key):
    root = cfg_root(tmp_path, text)
    error = refused(root, change, f"{key}: {UNFOUND}")
    assert error.status == 409 and error.key == key
    assert "legacy" not in error.message


# --- K4, K5 (FR-04): the check immediately before the rename ---

def test_k4_check_raises_target_unchanged(tmp_path):
    target = tmp_path / "file.txt"
    target.write_bytes(b"old\n")
    seen = []

    def check():
        temps = [p for p in tmp_path.iterdir() if p.name.startswith(".file.txt.") and p.name.endswith(".tmp")]
        assert len(temps) == 1 and temps[0].read_bytes() == b"new\n"
        seen.append(temps[0])
        raise RuntimeError("refused")

    with pytest.raises(RuntimeError, match="refused"):
        atomic.write_atomic(target, "new\n", check=check)
    assert len(seen) == 1
    assert target.read_bytes() == b"old\n"
    assert [p.name for p in tmp_path.iterdir()] == ["file.txt"]
    atomic.write_atomic(target, "new\n", check=lambda: None)
    assert target.read_bytes() == b"new\n"


def test_k5_hand_edit_in_the_check_window(tmp_path, monkeypatch):
    root = cfg_root(tmp_path, SOLAX)
    path = root / "ai" / "config.yaml"
    hand = SOLAX.replace("8731", "9999")
    real = cw.write_atomic

    def racing(target, data, check=None):
        Path(target).write_text(hand)  # an editor save after apply's re-read
        real(target, data, check=check)

    monkeypatch.setattr(cw, "write_atomic", racing)
    with pytest.raises(cw.ConfigWriteError) as info:
        cw.apply(root, role("worker", M6))
    assert info.value.message == cw.CONCURRENT and info.value.status == 409
    assert read(root) == hand
    assert [p.name for p in path.parent.iterdir()] == ["config.yaml"]


# --- K6 (FR-05): no credential in the query log lines ---

class _Stub(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = json.dumps({"models": [{"id": "m1", "settings": {"max_context_window": 5}}],
                           "max_context_length": 7}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def test_k6_query_logs_without_credentials(caplog):
    stub = HTTPServer(("127.0.0.1", 0), _Stub)
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    port = stub.server_address[1]
    try:
        base = f"http://user:pw@127.0.0.1:{port}/v1?token=abc#f"
        with caplog.at_level(logging.DEBUG, logger="engine"):
            providers.query_models_api_context_window(base, "", "m1")
            providers.query_omlx_context_window("m1", base)
    finally:
        stub.shutdown()
        stub.server_close()
    texts = [r.getMessage() for r in caplog.records]
    debug = [t for r, t in zip(caplog.records, texts) if r.levelno == logging.DEBUG]
    assert f"querying Models API: http://127.0.0.1:{port}/v1" in debug
    assert f"querying oMLX admin API: http://127.0.0.1:{port}/v1" in debug
    for text in texts:
        for secret in ("user", "pw", "token", "abc", "#f"):
            assert secret not in text, (secret, text)
    assert providers._log_url(f"http://127.0.0.1:{port}/v1/models/m1") == f"http://127.0.0.1:{port}/v1/models/m1"
    assert providers._log_url("http://[::1]:8000/v1?k=v") == "http://[::1]:8000/v1"
    assert providers._log_url("http://host:bad/") == "<url>"


# --- K7, K8 (FR-06; audit-b5ecda1f A1, A2, A11) ---

def test_k7_hand_edit_before_the_reread(tmp_path, monkeypatch):
    """The re-read refuses before write_atomic is called (A1); FR-04's check alone would refuse later."""
    root = cfg_root(tmp_path, SOLAX)
    hand = SOLAX.replace("8731", "9999")
    writes = []
    real = cw.write_atomic

    def recording(*args, **kwargs):
        writes.append(args[0])
        real(*args, **kwargs)

    monkeypatch.setattr(cw, "write_atomic", recording)

    def check():
        (root / "ai" / "config.yaml").write_text(hand)

    with pytest.raises(cw.ConfigWriteError) as info:
        cw.apply(root, role("worker", M6), check)
    assert info.value.message == cw.CONCURRENT and info.value.status == 409
    assert read(root) == hand
    assert writes == []


def test_k8_engine_started_before_the_lock(server, proj, monkeypatch):
    states = iter(["idle", "running"])
    calls = []

    def engine_state(*args, **kwargs):
        calls.append(args)
        return {"status": next(states)}

    monkeypatch.setattr(runner.engine_control, "engine_state", engine_state)
    app, _ = make_app(server, proj)
    path = proj / "ai" / "config.yaml"
    before = path.read_bytes()

    async def go(client):
        r = await client.post("/api/chat/roles", headers=post_headers(), json={"role": "worker", "model": f"omlx/{M6}"})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 409, body
    assert "Role change refused: an engine run is in progress" in json.dumps(body)
    assert len(calls) == 2
    assert path.read_bytes() == before


# --- K9, K10 (FR-06; audit-0ba10345 C1 to C5, C8) ---

def test_k9_window_cache(server, proj, monkeypatch):
    app, svc = make_app(server, proj)
    queries = []

    def live(model, provider_name):
        queries.append((provider_name, model))
        return 4096

    svc.window_query = live
    now = [1000.0]
    monkeypatch.setattr(runner.time, "monotonic", lambda: now[0])

    async def go(client):
        out = [await svc.window("omlx", "w-model"), await svc.window("omlx", "w-model")]
        out.append(await svc.window("mistral", "w-model"))
        now[0] += runner.WINDOW_TTL - 1
        out.append(await svc.window("omlx", "w-model"))
        now[0] += 2
        out.append(await svc.window("omlx", "w-model"))
        return out

    assert with_client(app, go) == [4096] * 5
    assert queries == [("omlx", "w-model"), ("mistral", "w-model"), ("omlx", "w-model")]


def test_k10_window_off_the_event_loop(server, proj, monkeypatch):
    app, svc = make_app(server, proj)
    threads = {}
    real_window, real_source = context.context_window, context.context_window_source

    def recording(name, real):
        def wrapped(*args, **kwargs):
            threads[name] = threading.get_ident()
            return real(*args, **kwargs)
        return wrapped

    monkeypatch.setattr(runner.context, "context_window", recording("window", real_window))
    monkeypatch.setattr(runner.context, "context_window_source", recording("source", real_source))

    async def unknown(*args):
        return {"state": "unknown"}

    svc.load_state = unknown

    async def go(client):
        loop_thread = threading.get_ident()
        await svc.window("omlx", "t-model")
        await svc.model_info(None, f"omlx/{M8}")
        return loop_thread

    loop_thread = with_client(app, go)
    assert set(threads) == {"window", "source"}
    assert threads["window"] != loop_thread and threads["source"] != loop_thread


# --- K11 (FR-06; audit-c618f79d B3, B10): a session that starts with an assistant message ---

def test_k11_cut_after_leading_assistant_message():
    def msg(role_name, content, minute):
        return {"type": "message", "role": role_name, "content": content,
                "time": f"2026-12-17T10:{minute:02d}:00+00:00"}

    events = [msg("assistant", "a" * 2000, 0), msg("user", "Q.", 1), msg("assistant", "Answer.", 2),
              msg("user", "Next.", 3)]
    built = context.build("SYSTEM PROMPT", "BLOCK", events, 600)
    assert built["summarised"] == 1
    counted = [m for m in built["messages"] if m["role"] != "system"]
    assert [m["content"] for m in counted] == ["Q.", "Answer.", "Next."]
