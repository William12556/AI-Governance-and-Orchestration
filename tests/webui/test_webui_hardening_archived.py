"""
Tests of change-dc05ba17 (log URL for every base_url form; strict id
patterns; archived sessions read-only), prompt-dc05ba17 Q1 to Q6.

Q1, Q2  _log_url and the DEBUG lines of both live context-window queries hold
        no userinfo, query or fragment, with or without '//' (FR-01;
        audit-e7d4d183 O-01)
Q3      ID_PATTERN and UUID_PATTERN reject a trailing newline (FR-02;
        audit-d94195f2 O-02)
Q4, Q5  writes to an archived session are refused with 409 through the
        routes and nothing is appended; after Restore a message is accepted
        (FR-03; audit-d94195f2 O-03)
Q6      static check of chat.js: the archived session is shown read-only
        (FR-04)

No network and no model: the provider is chat_support.StubProvider; the live
queries go to addresses urllib cannot open. Route requests go through
aiohttp's TestServer with the session cookie, the X-AIGO-Token header and the
GUI's Origin, as in test_webui_session_archive.py.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path

import pytest

import providers

from chat_support import CONFIG, StubProvider, factory_for, text_reply
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import reviews, sessions
from manifest import load_manifest, locate_manifest

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
NEW = "new-0000dc05"
ARCHIVED = "The session is archived; restore it first"
SECRETS = ("s3cret", "token=", "user:")


# --- Q1, Q2 (FR-01): _log_url and the live queries' log lines ---

@pytest.mark.parametrize("url, expected", [
    ("user:s3cret@127.0.0.1/v1/models/m1", "127.0.0.1/v1/models/m1"),
    ("omlx.local/v1?token=s3cret#f", "omlx.local/v1"),
    ("user:s3cret@omlx.local/admin/api/models?model_id=m1", "omlx.local/admin/api/models"),
    ("http://user:s3cret@127.0.0.1:9/v1?token=s3cret", "http://127.0.0.1:9/v1"),
])
def test_q1_log_url(url, expected):
    assert providers._log_url(url) == expected


@pytest.mark.parametrize("base", ["user:s3cret@127.0.0.1/v1", "omlx.local/v1?token=s3cret"])
def test_q2_live_queries_log_no_credential(caplog, base):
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


# --- Q3 (FR-02): no trailing newline ---

def test_q3_patterns_reject_trailing_newline():
    for sid in ("project", "new-0000abcd", "item-0000abcd"):
        assert sessions.valid_id(sid) is True
        assert sessions.valid_id(sid + "\n") is False
    assert sessions.UUID_PATTERN.match("0000abcd")
    assert not sessions.UUID_PATTERN.match("0000abcd\n")


# --- Q4, Q5 (FR-03): writes to an archived session ---

def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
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


def proposal_event(pid: str) -> dict:
    return {"type": "proposal", "proposal": {"id": pid, "kind": "document", "op": "create", "uuid": None,
                                             "doc": "issue", "fields": {}, "groups": {}, "summary": "s",
                                             "state": "pending"}}


def seed_archived(svc) -> tuple[list[str], str, str]:
    """An archived session with q1, a1, a pending proposal and an open review: (event ids, p-id, r-id)."""
    store = svc.store
    store.create(NEW)
    store.append(NEW, {"type": "message", "role": "user", "content": "q1"})
    store.append(NEW, {"type": "message", "role": "assistant", "content": "a1"})
    pid, rid = "p-0000dc05", "r-0000dc05"
    store.append(NEW, proposal_event(pid))
    reviews.record_review(store, NEW, {"id": rid, "uuid": fx.A, "stage": "change", "documents": [],
                                       "findings": [], "engine": None, "planner": False, "state": "open"})
    store.update(NEW, {"archived": True})  # archived after the proposal and review, as the store allows
    events, _ = store.visible(NEW)
    return [e["id"] for e in events if e.get("type") == "message"], pid, rid


async def wait_idle(svc, timeout: float = 5.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


def test_q4_q5_archived_session_refuses_writes(server, root):
    provider = StubProvider(script=[text_reply("answer")])
    app, svc = make_app(server, root, provider)
    (q1, _a1), pid, rid = seed_archived(svc)
    base = f"/api/chat/sessions/{NEW}"
    writes = [
        ("message", f"{base}/messages", {"content": "q2"}),
        ("regenerate", f"{base}/regenerate", {}),
        ("delete", f"{base}/delete", {"event": q1}),
        ("edit", f"{base}/edit", {"event": q1}),
        ("settings", f"{base}/settings", {"max_rounds": 3}),
        ("accept", f"/api/proposals/{pid}/accept", {"session": NEW}),
        ("reject", f"/api/proposals/{pid}/reject", {"session": NEW, "reason": "no"}),
        ("edit-proposal", f"/api/proposals/{pid}/edit", {"session": NEW, "fields": {}}),
        ("approve", "/api/approvals", {"uuid": fx.A, "stage": "change", "session": NEW, "review": rid}),
    ]
    before = snapshot(root)

    async def go(client):
        out = {}
        for name, url, body in writes:
            r = await client.post(url, headers=post_headers(), json=body)
            out[name] = (r.status, await r.json())
        out["after-refusals"] = snapshot(root)
        out["calls-after-refusals"] = len(provider.calls)
        # Q5: Restore, then a message is accepted and answered
        r = await client.post(f"{base}/archive", headers=post_headers(), json={"archived": False})
        out["restore"] = r.status
        r = await client.post(f"{base}/messages", headers=post_headers(), json={"content": "q2"})
        out["message-after-restore"] = (r.status, await r.json())
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    for name, _, _ in writes:
        assert out[name] == (409, {"error": ARCHIVED}), (name, out[name])
    assert out["after-refusals"] == before
    assert out["calls-after-refusals"] == 0
    assert out["restore"] == 200
    status, body = out["message-after-restore"]
    assert status == 202 and isinstance(body["reply"], str)
    events, _ = svc.store.visible(NEW)
    texts = [e.get("content") for e in events if e.get("type") == "message"]
    assert texts[-2:] == ["q2", "answer"]


def test_q4_service_helper_and_unchanged_archive(server, root):
    _, svc = make_app(server, root, StubProvider())
    svc._check_writable({"id": NEW})
    svc._check_writable({"id": NEW, "archived": None})
    with pytest.raises(Exception) as info:
        svc._check_writable({"id": NEW, "archived": True})
    assert (info.value.status, info.value.message) == (409, ARCHIVED)
    # archive() and remove() do not call it: an archived session is restored or removed as before
    svc.store.create(NEW)
    svc.store.update(NEW, {"archived": True})
    assert asyncio.run(svc.remove(NEW)) == {"removed": NEW}


# --- Q6 (FR-04): chat.js ---

def _function(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n  }\n", start)
    return source[start:end]


def test_q6_chat_js_read_only_archived_session():
    chat = (STATIC / "chat.js").read_text()
    assert "change-dc05ba17" in chat.split("*/")[0]
    assert ("return Boolean(state.view && state.view.session && state.view.session.archived);"
            in _function(chat, "isArchived"))
    sync = _function(chat, "syncSend")
    assert "const archived = isArchived();" in sync
    for line in ("send.disabled ||= archived;", "modelSel.disabled ||= archived;",
                 "profileSel.disabled = archived;", "input.disabled = archived;"):
        assert line in sync, line
    notices = _function(chat, "renderNotices")
    first = "if (isArchived()) texts.push('This session is archived. Restore it to continue.');"
    assert first in notices
    assert notices.index(first) < notices.index("if (state.unavailable)")
    events = _function(chat, "renderEvents")
    assert "const archived = isArchived();" in events
    assert "proposalCard(e, running || archived)" in events and "reviewCard(e, running || archived)" in events
    assert "if (!archived) buttons.push(deleteAction(target.e, false));" in events
    assert "if (last && !archived) buttons.push(regenerateAction());" in events
    assert "if (archived && !isReviewRequest(x.e)) return;" in events
    assert "&& !archived) buttons.push(regenerateAction());" in events.split("shown.forEach")[1]
    # the drawn-data comparison holds the whole session view, with its archived flag
    assert "view: state.view" in _function(chat, "drawKey")
    assert "innerHTML" not in chat and not re.search(r"\.style\b|setAttribute\('style'|<script", chat)
