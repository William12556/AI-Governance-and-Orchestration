"""
Tests of change-ed2e387d (open_review refused for an archived session;
_log_url cuts at the last '@' first; composer disabled style),
prompt-ed2e387d R1 to R4. R5 is P1 of test_webui_load_error_log.py (FR-04).

R1      POST /api/reviews for an archived item session gives 409 and writes
        nothing; after Restore the same request gives 201 (FR-01;
        audit-dc05ba17 F-01, probe P-B). Edge case: an archived session that
        already holds an open review gives 409 too.
R2, R3  _log_url and the DEBUG lines of both live context-window queries hold
        no userinfo when it contains '/', '?' or '#', or the scheme has one
        slash (FR-02; audit-dc05ba17 O-01)
R4      static check of app.css: the composer's disabled rule (FR-03;
        audit-dc05ba17 O-04)

No network and no model: the provider is chat_support.StubProvider; the live
queries go to addresses urllib cannot open. Route requests go through
aiohttp's TestServer with the session cookie, the X-AIGO-Token header and the
GUI's Origin, as in test_webui_approvals.py.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

import pytest

import providers

from chat_support import StubProvider, factory_for, text_reply
from proposal_support import create, project as proposal_project
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import reviews

ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
U = "f0f0f0f1"
SID = f"item-{U}"
ARCHIVED = "The session is archived; restore it first"
SECRETS = ("pa/ss", "pa?ss", "pa#ss", "s3cret", "user:")


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    """A fixture project whose work item U has a committed proposed change (stage change needs approval)."""
    r = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", r / "ai" / "core")
    create(r, "change", U)
    fx.git(r, "add", "-A", "ai/workspace")
    fx.git(r, "commit", "-q", "-m", f"change {U}")
    return r


def make_app(server, root, provider):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider)
    svc.window_query = lambda m, u: None
    return app, svc


def snapshot(root: Path) -> dict[str, bytes]:
    f = root / "ai" / "chat" / "sessions"
    return {p.name: p.read_bytes() for p in sorted(f.glob("*"))}


async def wait_idle(svc, timeout: float = 15.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


def archive_item_session(svc) -> None:
    """The item session archived directly in the store, as audit-dc05ba17 probe P-B set it up."""
    svc.open_item(U)
    svc.store.update(SID, {"archived": True})


# --- R1 (FR-01): open_review refuses an archived session ---

def test_r1_archived_session_refuses_open_review(server, root):
    provider = StubProvider(script=[text_reply("Assessed.")])
    app, svc = make_app(server, root, provider)
    archive_item_session(svc)
    before = snapshot(root)

    async def go(client):
        out = {}
        r = await client.post("/api/reviews", headers=post_headers(), json={"uuid": U, "stage": "change"})
        out["refused"] = (r.status, await r.json())
        out["after"] = snapshot(root)
        out["calls"] = len(provider.calls)
        r = await client.post(f"/api/chat/sessions/{SID}/archive", headers=post_headers(), json={"archived": False})
        out["restore"] = r.status
        r = await client.post("/api/reviews", headers=post_headers(), json={"uuid": U, "stage": "change"})
        out["after-restore"] = (r.status, await r.json())
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    assert out["refused"] == (409, {"error": ARCHIVED})
    assert out["after"] == before
    assert out["calls"] == 0
    assert out["restore"] == 200
    status, body = out["after-restore"]
    assert status == 201 and body["review"]["state"] == "open"
    events, _ = svc.store.visible(SID)
    assert [e["type"] for e in events].count("review") == 1


def test_r1_edge_archived_session_with_open_review(server, root):
    provider = StubProvider()
    app, svc = make_app(server, root, provider)
    svc.open_item(U)
    reviews.record_review(svc.store, SID, {"id": "r-0000ed2e", "uuid": U, "stage": "change", "documents": [],
                                           "findings": [], "engine": None, "planner": False, "state": "open"})
    svc.store.update(SID, {"archived": True})
    before = snapshot(root)

    async def go(client):
        r = await client.post("/api/reviews", headers=post_headers(), json={"uuid": U, "stage": "change"})
        return r.status, await r.json()

    assert with_client(app, go) == (409, {"error": ARCHIVED})
    assert snapshot(root) == before
    assert provider.calls == []


# --- R2, R3 (FR-02): _log_url residual forms ---

@pytest.mark.parametrize("url", [
    "user:pa/ss@127.0.0.1/v1",
    "user:pa?ss@127.0.0.1/v1",
    "user:pa#ss@127.0.0.1/v1",
    "http:/user:s3cret@127.0.0.1/v1",
])
def test_r2_log_url_last_at_first(url):
    assert providers._log_url(url) == "127.0.0.1/v1"


@pytest.mark.parametrize("base", ["user:pa?ss@127.0.0.1/v1", "http:/user:s3cret@127.0.0.1/v1"])
def test_r3_live_queries_log_no_credential(caplog, base):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="engine")
    assert providers.query_omlx_context_window("m1", base) is None
    assert providers.query_models_api_context_window(base, "", "m1") is None
    texts = [r.getMessage() for r in caplog.records]
    assert any(t.startswith("querying oMLX admin API: ") for t in texts), texts
    assert any(t.startswith("querying Models API: ") for t in texts), texts
    for text in texts:
        for secret in SECRETS:
            assert secret not in text, (secret, text)


# --- R4 (FR-03): app.css ---

def test_r4_composer_disabled_style():
    text = (STATIC / "app.css").read_text()
    assert "change-ed2e387d" in text.split("*/")[0]
    rule = ".composer textarea:disabled,.ctool select:disabled{opacity:.65;cursor:not-allowed}"
    assert text.count(rule) == 1
    assert text.index(".composer textarea:focus-visible{") < text.index(rule)
