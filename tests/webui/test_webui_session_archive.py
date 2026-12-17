"""Session archive, restore and permanent delete (change-d94195f2; prompt-d94195f2 V1 to V10).

No network and no model: the provider is chat_support.StubProvider. Route
requests go through aiohttp's TestServer with the session cookie, the
X-AIGO-Token header and the GUI's Origin. The fixture project's work item
aaaaaaa1 is open and ccccccc3 is closed (fixture_project.py).
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest

from chat_support import CONFIG, StubProvider, factory_for
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import proposals, reviews, runner, sessions
from manifest import load_manifest, locate_manifest

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
NEW = "new-0000a0a1"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    return r


def make_app(server, root):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(StubProvider())
    svc.window_query = lambda m, u: None
    published: list[tuple[str, object]] = []
    original = svc.publish

    def publish(kind, data):
        published.append((kind, data))
        original(kind, data)

    svc.publish = publish
    return app, svc, published


def folder(root: Path) -> Path:
    return root / "ai" / "chat" / "sessions"


def lines(root: Path, sid: str) -> list[str]:
    return (folder(root) / f"{sid}.jsonl").read_text().splitlines()


def snapshot(root: Path) -> dict[str, bytes]:
    f = folder(root)
    return {p.name: p.read_bytes() for p in sorted(f.glob("*"))} if f.is_dir() else {}


def seed(store: sessions.SessionStore, sid: str) -> None:
    store.create(sid)
    store.append(sid, {"type": "message", "role": "user", "content": "q1"})
    store.append(sid, {"type": "message", "role": "assistant", "content": "a1"})


def ids(entries: list[dict]) -> list[str]:
    return [e["id"] for e in entries]


def refused(coro) -> tuple[int, str]:
    with pytest.raises(runner.RequestError) as info:
        asyncio.run(coro)
    return info.value.status, info.value.message


# --- V1, V2 (FR-01): archive and restore in the store ---

def test_v1_archive_hides_the_session(tmp_path):
    store = sessions.SessionStore(tmp_path)
    seed(store, NEW)
    before = lines(tmp_path, NEW)
    entry = store.update(NEW, {"archived": True})
    assert entry["archived"] is True
    after = lines(tmp_path, NEW)
    assert after[:len(before)] == before and len(after) == len(before) + 1
    added = json.loads(after[-1])
    assert added["type"] == "settings" and added["archived"] is True and set(added) == {"type", "archived", "time"}
    assert NEW not in ids(store.list())
    assert ids(store.list(archived=True)) == [NEW]
    assert ids(store.list("q1", archived=True)) == [NEW]           # the title is the first message
    assert ids(store.list("nomatch", archived=True)) == []


def test_v2_restore_and_rebuild(tmp_path):
    store = sessions.SessionStore(tmp_path)
    seed(store, NEW)
    last_use = store.get(NEW)["last_use"]
    store.update(NEW, {"archived": True})
    assert store.get(NEW)["last_use"] == last_use                  # a settings event is not use
    (tmp_path / sessions.SESSIONS_REL / sessions.INDEX).unlink()
    rebuilt = {e["id"]: e for e in store.rebuild_index()}
    assert rebuilt[NEW]["archived"] is True
    assert NEW not in ids(store.list())

    entry = store.update(NEW, {"archived": None})
    assert "archived" not in entry
    assert json.loads(lines(tmp_path, NEW)[-1])["archived"] is None
    assert ids(store.list()) == [NEW] and store.list(archived=True) == []
    (tmp_path / sessions.SESSIONS_REL / sessions.INDEX).unlink()
    rebuilt = {e["id"]: e for e in store.rebuild_index()}
    assert "archived" not in rebuilt[NEW]
    assert ids(store.list()) == [NEW]


# --- V3 (FR-02): permanent delete in the store ---

def test_v3_remove(tmp_path):
    store = sessions.SessionStore(tmp_path)
    seed(store, NEW)
    seed(store, "new-0000a0a2")
    path = tmp_path / sessions.SESSIONS_REL / f"{NEW}.jsonl"

    before = path.read_bytes()
    with pytest.raises(ValueError, match="not archived"):
        store.remove(NEW)
    assert path.read_bytes() == before and store.get(NEW) is not None

    with pytest.raises(KeyError):
        store.remove("new-0000ffff")

    store.update(NEW, {"archived": True})
    assert store.remove(NEW) == NEW
    assert not path.exists()
    assert store.get(NEW) is None and ids(store.entries()) == ["new-0000a0a2"]
    (tmp_path / sessions.SESSIONS_REL / sessions.INDEX).unlink()
    assert ids(store.rebuild_index()) == ["new-0000a0a2"]


# --- V4 to V7 (FR-03): refusals of the chat service ---

def test_v4_project_session(server, root):
    _, svc, published = make_app(server, root)
    before = snapshot(root)
    message = "The Project session cannot be archived or deleted"
    assert refused(svc.archive("project", True)) == (409, message)
    assert refused(svc.remove("project")) == (409, message)
    assert snapshot(root) == before and published == []
    svc.store.create("project")                                      # a used Project session too
    before = snapshot(root)
    assert refused(svc.archive("project", True)) == (409, message)
    assert refused(svc.remove("project")) == (409, message)
    assert snapshot(root) == before and published == []
    assert refused(svc.archive("new-0000ffff", True))[0] == 404
    assert refused(svc.remove("../x"))[0] == 404


def test_v5_open_and_closed_work_item(server, root):
    _, svc, published = make_app(server, root)
    seed(svc.store, f"item-{fx.A}")
    seed(svc.store, f"item-{fx.C}")
    before = snapshot(root)
    assert refused(svc.archive(f"item-{fx.A}", True)) == (
        409, f"The session belongs to the open work item {fx.A}")
    assert snapshot(root) == before
    # a new session linked to the open work item
    seed(svc.store, NEW)
    svc.store.update(NEW, {"uuid": fx.A})
    assert refused(svc.archive(NEW, True))[1] == f"The session belongs to the open work item {fx.A}"

    entry = asyncio.run(svc.archive(f"item-{fx.C}", True))
    assert entry["archived"] is True
    assert published == [("state", {"areas": ["chat"]})]
    # edge case: opened again through Work items, it opens and is still archived (Restore shown)
    opened, created = svc.open_item(fx.C)
    assert opened["id"] == f"item-{fx.C}" and opened["archived"] is True and not created


def proposal_event(pid: str) -> dict:
    return {"type": "proposal", "proposal": {"id": pid, "kind": "document", "op": "create", "uuid": None,
                                             "doc": "issue", "fields": {}, "groups": {}, "summary": "s",
                                             "state": "pending"}}


def test_v6_pending_proposal_and_open_review(server, root):
    _, svc, _ = make_app(server, root)
    seed(svc.store, NEW)
    pid = "p-0000abcd"
    svc.store.append(NEW, proposal_event(pid))
    assert refused(svc.archive(NEW, True)) == (409, f"Decide or reject the pending proposal {pid} first")
    svc.store.update(NEW, {"archived": True})                       # archived before the proposal
    assert refused(svc.remove(NEW)) == (409, f"Decide or reject the pending proposal {pid} first")
    svc.store.update(NEW, {"archived": None})

    other = "new-0000a0a3"
    seed(svc.store, other)
    rid = "r-0000abcd"
    reviews.record_review(svc.store, other, {"id": rid, "uuid": fx.A, "stage": "change", "documents": [],
                                             "findings": [], "engine": None, "planner": False, "state": "open"})
    assert refused(svc.archive(other, True)) == (409, f"Approve or close the open review {rid} first")

    proposals.decide(svc.store, NEW, pid, "rejected", reason="no")
    assert asyncio.run(svc.archive(NEW, True))["archived"] is True


def test_v7_running_reply(server, root):
    _, svc, published = make_app(server, root)
    seed(svc.store, NEW)
    seed(svc.store, "new-0000a0a2")
    svc.store.update("new-0000a0a2", {"archived": True})
    before = snapshot(root)
    message = "A reply of this session is running"
    svc.running[NEW] = "r-1"
    svc.running["new-0000a0a2"] = "r-2"
    assert refused(svc.archive(NEW, True)) == (409, message)
    assert refused(svc.archive("new-0000a0a2", False)) == (409, message)
    assert refused(svc.remove("new-0000a0a2")) == (409, message)
    svc.running.clear()
    svc._acting.add(NEW)
    assert refused(svc.archive(NEW, True)) == (409, message)
    assert snapshot(root) == before and published == []


# --- V8 (FR-04): routes ---

def test_v8_routes(server, root):
    app, svc, published = make_app(server, root)
    seed(svc.store, NEW)
    path = folder(root) / f"{NEW}.jsonl"

    async def go(client):
        out = {}

        async def call(name, method, url, body=None):
            if method == "get":
                r = await client.get(url, headers=headers())
            else:
                r = await client.post(url, headers=post_headers(), json=body)
            out[name] = (r.status, await r.json())

        await call("bad", "post", f"/api/chat/sessions/{NEW}/archive", {"archived": "yes"})
        await call("missing", "post", f"/api/chat/sessions/{NEW}/archive", {})
        await call("archive", "post", f"/api/chat/sessions/{NEW}/archive", {"archived": True})
        await call("list", "get", "/api/chat/sessions")
        await call("archived", "get", "/api/chat/sessions?archived=1")
        await call("archived-q", "get", "/api/chat/sessions?archived=1&q=zzz")
        await call("restore", "post", f"/api/chat/sessions/{NEW}/archive", {"archived": False})
        await call("list2", "get", "/api/chat/sessions")
        await call("remove-active", "post", f"/api/chat/sessions/{NEW}/remove", {})
        await call("archive2", "post", f"/api/chat/sessions/{NEW}/archive", {"archived": True})
        await call("remove", "post", f"/api/chat/sessions/{NEW}/remove", {})
        await call("archived2", "get", "/api/chat/sessions?archived=1")
        await call("project", "post", "/api/chat/sessions/project/archive", {"archived": True})
        return out

    out = with_client(app, go)
    assert out["bad"] == (400, {"error": "archived: must be true or false", "field": "archived"})
    assert out["missing"][0] == 400 and out["missing"][1]["field"] == "archived"
    assert out["archive"][0] == 200 and out["archive"][1]["id"] == NEW and out["archive"][1]["archived"] is True
    assert NEW not in ids(out["list"][1]["sessions"]) and "project" in ids(out["list"][1]["sessions"])
    assert ids(out["archived"][1]["sessions"]) == [NEW]                  # no Project placeholder
    assert out["archived-q"][1]["sessions"] == []
    assert out["restore"][0] == 200 and "archived" not in out["restore"][1]
    assert NEW in ids(out["list2"][1]["sessions"])
    assert out["remove-active"] == (409, {"error": "Archive the session first"})
    assert out["archive2"][0] == 200
    assert out["remove"] == (200, {"removed": NEW})
    assert out["archived2"][1]["sessions"] == [] and not path.exists() and svc.store.get(NEW) is None
    assert out["project"] == (409, {"error": "The Project session cannot be archived or deleted"})
    assert published == [("state", {"areas": ["chat"]})] * 4             # archive, restore, archive, remove


# --- V9 (FR-04): security middleware and an invalid id ---

def test_v9_routes_refuse(server, root):
    app, svc, published = make_app(server, root)
    seed(svc.store, NEW)
    svc.store.update(NEW, {"archived": True})
    before = snapshot(root)

    async def go(client):
        out = {}
        for action, body in (("archive", {"archived": False}), ("remove", {})):
            url = f"/api/chat/sessions/{NEW}/{action}"
            r = await client.post(url, headers=headers(**{"Origin": ORIGIN}), json=body)
            out[f"{action}-no-token"] = r.status
            r = await client.post(url, headers=headers(cookie=None, **{"X-AIGO-Token": TOKEN, "Origin": ORIGIN}),
                                  json=body)
            out[f"{action}-no-cookie"] = r.status
            r = await client.post(url, headers=headers(**{"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"}),
                                  json=body)
            out[f"{action}-origin"] = r.status
            for name, bad in (("dots", "..%2Fx"), ("pattern", "x")):
                r = await client.post(f"/api/chat/sessions/{bad}/{action}", headers=post_headers(), json=body)
                out[f"{action}-{name}"] = r.status
        return out

    out = with_client(app, go)
    for action in ("archive", "remove"):
        assert out[f"{action}-no-token"] == 403
        assert out[f"{action}-no-cookie"] in (401, 403)
        assert out[f"{action}-origin"] == 403
        assert out[f"{action}-dots"] == 404 and out[f"{action}-pattern"] == 404
    assert snapshot(root) == before and published == []
    assert svc.store.get(NEW)["archived"] is True


# --- V10 (FR-05): front end static checks ---

def _function(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n  }\n", start)
    return source[start:end]


def test_v10_front_end_static_checks():
    chat = (STATIC / "chat.js").read_text()
    css = (STATIC / "app.css").read_text()
    for label in ("'Archive'", "'Restore'", "'Delete permanently'", "'Archived'"):
        assert label in chat, label
    assert 'Archive the session "${s.title}"? It is hidden from the list and can be restored.' in chat
    assert 'Delete the session "${s.title}" permanently? This cannot be undone.' in chat
    for name, route in (("archiveAction", "/archive`"), ("removeAction", "/remove`")):
        body = _function(chat, name)
        assert "window.confirm(" in body and route in body, name
        assert body.index("window.confirm(") < body.index(route), name
        assert "runBusy(" in body and "openSession('project')" in body, name
    restore = _function(chat, "restoreAction")
    assert "/archive`" in restore and "archived: false" in restore and "busyButton(" in restore
    heads = _function(chat, "renderHeadActions")
    assert heads.count("!v.reply") == 2 and "s.id !== 'project'" in heads and "s.archived" in heads
    assert "aria-pressed" in chat and "archived=1" in chat
    load = _function(chat, "loadList")
    assert "++state.listSeq" in load and load.count("seq !== state.listSeq") == 2   # stale responses dropped
    assert "change-d94195f2" in chat and "change-d94195f2" in css and ".cact" in css
    assert not re.search(r"\.style\b|setAttribute\('style'|<script|\son\w+\s*=", chat)
    assert "innerHTML" not in chat and not re.search(r"https?://", chat)
