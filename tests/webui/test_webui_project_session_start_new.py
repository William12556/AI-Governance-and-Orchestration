"""The Project session started new (change-41d4378e; prompt-41d4378e V1 to V9).

V1 to V3  FR-01  SessionStore.start_new_project
V4 to V7  FR-02  ChatService.start_new, its refusals and the sessions afterwards
V8        FR-03  POST /api/chat/start-new and its activity text
V9        FR-04  the header action: static checks, and chat.js under Node with the
                 DOM of test_webui_rc1_completion_shell

No network and no model: the provider is chat_support.StubProvider.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil

import pytest

from chat_support import OTHER_MODEL, PLANNER_MODEL, StubProvider, factory_for, text_reply
from test_webui_commit_first import wait_idle
from test_webui_rc1_completion_shell import PROJECT, shell, shell_gets
from test_webui_session_archive import (NEW, ORIGIN, STATIC, _function, folder, ids, lines, make_app, post_headers,
                                        proposal_event, refused, root, snapshot)  # noqa: F401  root: a fixture
from webui_support import TOKEN, headers, with_client

import fixture_project as fx
from chat import proposals, reviews, sessions
from services import help as help_service

ITEM = f"item-{fx.A}"
TITLE = re.compile(r"Project \d{4}-\d\d-\d\d \d\d:\d\d\Z")
OLD_TEXT = "an early question about the pipeline"
EMPTY = (409, "The Project session is empty")
RUNNING = (409, "A reply of this session is running")
CONFIRM = ("Start the Project session new? The present conversation moves to the archived sessions, "
           "where it can be opened, restored as an ordinary session or deleted.")
TIP = "Archives this conversation and opens an empty Project session."
STATE = ("state", {"areas": ["chat"]})


def message(role: str, content: str, second: int, **more) -> dict:
    return {"type": "message", "role": role, "content": content, "time": f"2026-12-01T10:00:{second:02d}+00:00", **more}


def fill(store: sessions.SessionStore) -> dict:
    """A Project session with two messages, a summary, another model and Custom Parameters; its entry."""
    store.create("project")
    store.append("project", message("user", OLD_TEXT, 1, model={"provider": "local", "model": OTHER_MODEL},
                                    profile="Early"))
    store.append("project", message("assistant", "an early answer", 2))
    store.append("project", {"type": "summary", "text": "an early summary", "time": "2026-12-01T10:00:03+00:00"})
    return store.update("project", {"max_rounds": 5})


def others(store: sessions.SessionStore) -> list[dict]:
    """A work item session with a title and a new session; their entries."""
    store.create(ITEM, title=f"{fx.A} Export stops")
    store.append(ITEM, message("user", "about the item", 4))
    store.create(NEW)
    store.append(NEW, message("user", "about something new", 5))
    return [store.get(ITEM), store.get(NEW)]


def drop_index(store: sessions.SessionStore) -> None:
    (store.folder / sessions.INDEX).unlink()


# --- V1 to V3 (FR-01): the store ---

def test_v1_the_conversation_becomes_an_archived_new_session(tmp_path):
    store = sessions.SessionStore(tmp_path)
    old = fill(store)
    rest = others(store)
    before = store.path("project").read_bytes()

    entry = store.start_new_project()

    assert not store.path("project").exists()
    assert re.match(r"new-[0-9a-f]{8}\Z", entry["id"]) and entry["id"] != NEW
    after = store.path(entry["id"]).read_bytes()
    assert after.startswith(before) and after.count(b"\n") == before.count(b"\n") + 1
    added = json.loads(after[len(before):])
    assert set(added) == {"type", "title", "archived", "time"}
    assert added["type"] == "settings" and added["archived"] is True and added["title"] == entry["title"]
    assert TITLE.match(entry["title"])
    assert entry == {**old, "id": entry["id"], "kind": "new", "title": entry["title"], "archived": True}
    assert entry["last_use"] == "2026-12-01T10:00:03+00:00" and entry["messages"] == 2 and entry["max_rounds"] == 5
    assert "project" not in ids(store.list()) and set(ids(store.list())) == {ITEM, NEW}
    assert store.list(archived=True) == [entry]
    assert [store.get(ITEM), store.get(NEW)] == rest and rest[0]["title"] == f"{fx.A} Export stops"


def test_v2_rebuild_and_restore(tmp_path):
    store = sessions.SessionStore(tmp_path)
    fill(store)
    entry = store.start_new_project()
    drop_index(store)
    rebuilt = {e["id"]: e for e in store.rebuild_index()}
    assert set(rebuilt) == {entry["id"]}
    keys = ("id", "kind", "uuid", "title", "archived", "messages", "last_use", "profile", "model", "max_rounds")
    assert {k: rebuilt[entry["id"]].get(k) for k in keys} == {k: entry[k] for k in keys}

    store.update(entry["id"], {"archived": None})
    assert [(e["id"], e["title"]) for e in store.list()] == [(entry["id"], entry["title"])]
    store.append(entry["id"], message("user", "a later question", 9))
    assert store.get(entry["id"])["title"] == entry["title"]
    drop_index(store)
    assert store.get(entry["id"])["title"] == entry["title"]


def test_v3_no_project_session_or_no_file(tmp_path):
    store = sessions.SessionStore(tmp_path)
    with pytest.raises(KeyError):
        store.start_new_project()
    assert snapshot(tmp_path) == {}
    others(store)
    before = snapshot(tmp_path)
    with pytest.raises(KeyError):
        store.start_new_project()
    assert snapshot(tmp_path) == before
    fill(store)
    store.path("project").unlink()  # an entry without a file
    before = snapshot(tmp_path)
    with pytest.raises(KeyError):
        store.start_new_project()
    assert snapshot(tmp_path) == before


def test_v3_an_id_in_use_is_not_taken(tmp_path, monkeypatch):
    store = sessions.SessionStore(tmp_path)
    fill(store)
    others(store)
    store.create("new-0000a0a2")
    store.path("new-0000a0a2").unlink()                               # in the index only
    store.path("new-0000a0a3").write_bytes(b'{"type": "error"}\n')    # in the folder only
    before = snapshot(tmp_path)
    given = iter([NEW, "new-0000a0a2", "new-0000a0a3", "new-0000a0a4"])
    monkeypatch.setattr(sessions, "new_id", lambda: next(given))
    assert store.start_new_project()["id"] == "new-0000a0a4"
    after = snapshot(tmp_path)
    assert set(after) - set(before) == {"new-0000a0a4.jsonl"} and set(before) - set(after) == {"project.jsonl"}
    for name in (f"{NEW}.jsonl", "new-0000a0a3.jsonl", f"{ITEM}.jsonl"):
        assert after[name] == before[name], name


@pytest.mark.parametrize("step", ["_append_line", "_write_index"])
def test_v3_a_failure_after_the_rename(tmp_path, monkeypatch, step):
    store = sessions.SessionStore(tmp_path)
    fill(store)
    others(store)
    before = store.path("project").read_bytes()

    def fail(*args):
        raise OSError(f"{step} failed")

    with monkeypatch.context() as m:
        m.setattr(store, step, fail)
        with pytest.raises(OSError, match=f"{step} failed"):
            store.start_new_project()
    assert not (store.folder / sessions.INDEX).exists()
    listed = {e["id"]: e for e in store.entries()}
    (found,) = set(listed) - {ITEM, NEW}
    assert found.startswith("new-") and listed[found]["messages"] == 2
    assert store.path(found).read_bytes().startswith(before) and not store.path("project").exists()


def test_v3_a_failed_rename_changes_nothing(tmp_path, monkeypatch):
    store = sessions.SessionStore(tmp_path)
    fill(store)
    before = snapshot(tmp_path)

    def fail(*args):
        raise OSError("rename failed")

    with monkeypatch.context() as m:
        m.setattr(sessions.os, "rename", fail)
        with pytest.raises(OSError, match="rename failed"):
            store.start_new_project()
    assert snapshot(tmp_path) == before


# --- V4 to V7 (FR-02): the chat service ---

def test_v4_an_empty_project_session(server, root):
    _, svc, published = make_app(server, root)
    assert refused(svc.start_new()) == EMPTY                           # the placeholder
    assert snapshot(root) == {} and published == []
    svc.store.create("project")
    assert refused(svc.start_new()) == EMPTY                           # created, no event
    events = [svc.store.append("project", message(role, "x", n)) for n, role in enumerate(("user", "assistant"), 1)]
    svc.store.delete("project", [e["id"] for e in events])
    before = snapshot(root)
    assert refused(svc.start_new()) == EMPTY                           # every message deleted
    assert snapshot(root) == before and published == []


def test_v4_a_pending_proposal_and_an_open_review(server, root):
    _, svc, published = make_app(server, root)
    fill(svc.store)
    pid = "p-0000abcd"
    svc.store.append("project", proposal_event(pid))
    before = snapshot(root)
    assert refused(svc.start_new()) == (409, f"Decide or reject the pending proposal {pid} first")
    assert snapshot(root) == before and published == []
    proposals.decide(svc.store, "project", pid, "rejected", reason="no")
    entry = asyncio.run(svc.start_new())["archived"]
    assert entry["archived"] is True and published == [STATE]

    fill(svc.store)
    rid = "r-0000abcd"
    reviews.record_review(svc.store, "project", {"id": rid, "uuid": fx.A, "stage": "change", "documents": [],
                                                 "findings": [], "engine": None, "planner": False, "state": "open"})
    before = snapshot(root)
    assert refused(svc.start_new()) == (409, f"Approve or close the open review {rid} first")
    assert snapshot(root) == before and published == [STATE]


def test_v4_a_running_reply_or_action(server, root):
    _, svc, published = make_app(server, root)
    fill(svc.store)
    before = snapshot(root)
    svc.running["project"] = "r-1"
    assert refused(svc.start_new()) == RUNNING
    svc.running.clear()
    svc._acting.add("project")
    assert refused(svc.start_new()) == RUNNING
    svc._acting.clear()
    assert snapshot(root) == before and published == []
    asyncio.run(svc.start_new())
    assert published == [STATE] and svc._acting == set()


def test_v5_the_new_project_session(server, root):
    _, svc, _ = make_app(server, root)
    provider = StubProvider([text_reply("a fresh answer")])
    svc.providers.factory = factory_for(provider)
    fill(svc.store)

    async def go():
        archived = (await svc.start_new())["archived"]
        (listed,) = svc.list_sessions()
        assert listed == svc.entry("project")
        assert listed["id"] == "project" and listed["title"] == "Project" and listed["messages"] == 0
        assert listed["model"] == {"provider": "local", "model": PLANNER_MODEL} and listed["created"] is None
        assert listed["profile"] == svc.defaults()[0] != "Early" and "max_rounds" not in listed
        assert svc.view("project")["events"] == [] and not (folder(root) / "project.jsonl").exists()
        await svc.summarise()
        await svc.start("project", "a fresh question")
        await wait_idle(svc)
        return archived

    archived = asyncio.run(go())
    kinds = [json.loads(line)["type"] for line in lines(root, "project")]
    assert kinds == ["summary", "message", "message"] and svc.entry("project")["messages"] == 2
    (call,) = provider.calls
    sent = json.dumps(call["messages"])
    assert "a fresh question" in sent and "an early" not in sent and call["model"] == PLANNER_MODEL
    assert OLD_TEXT in "\n".join(lines(root, archived["id"]))


def test_v6_the_archived_conversation(server, root):
    _, svc, _ = make_app(server, root)
    fill(svc.store)

    async def go():
        sid = (await svc.start_new())["archived"]["id"]
        await svc.start("project", "a fresh question")
        await wait_idle(svc)
        return sid

    sid = asyncio.run(go())
    path, project = folder(root) / f"{sid}.jsonl", folder(root) / "project.jsonl"
    before = project.read_bytes()
    assert refused(svc.start(sid, "more")) == (409, "The session is archived; restore it first")
    restored = asyncio.run(svc.archive(sid, False))
    assert "archived" not in restored and restored["kind"] == "new" and TITLE.match(restored["title"])
    assert {"project", sid} == set(ids(svc.list_sessions()))
    assert refused(svc.remove(sid)) == (409, "Archive the session first")
    assert asyncio.run(svc.archive(sid, True))["archived"] is True
    assert asyncio.run(svc.remove(sid)) == {"removed": sid}
    assert not path.exists() and svc.store.get(sid) is None
    assert project.read_bytes() == before and ids(svc.list_sessions()) == ["project"]


def test_v7_twice_and_the_present_refusals(server, root):
    _, svc, _ = make_app(server, root)
    fill(svc.store)
    first = asyncio.run(svc.start_new())["archived"]["id"]
    fill(svc.store)
    second = asyncio.run(svc.start_new())["archived"]["id"]
    assert first != second and set(ids(svc.list_sessions(archived=True))) == {first, second}
    fill(svc.store)
    before = snapshot(root)
    message_ = "The Project session cannot be archived or deleted"
    assert refused(svc.archive("project", True)) == (409, message_)
    assert refused(svc.remove("project")) == (409, message_)
    assert snapshot(root) == before


def test_v7_a_summary_card_only(server, root):
    """Edge case: a summary is a visible event; restored, the first operator message becomes the title."""
    _, svc, _ = make_app(server, root)

    async def go():
        await svc.summarise()
        sid = (await svc.start_new())["archived"]["id"]
        await svc.archive(sid, False)
        return sid

    sid = asyncio.run(go())
    assert svc.store.get(sid)["messages"] == 0 and TITLE.match(svc.store.get(sid)["title"])
    svc.store.append(sid, message("user", "the first question", 9))
    assert svc.store.get(sid)["title"] == "the first question"


# --- V8 (FR-03): the route ---

def test_v8_route(server, root):
    app, svc, published = make_app(server, root)
    fill(svc.store)
    before = snapshot(root)
    url = "/api/chat/start-new"

    async def go(client):
        out = {}

        async def call(name, hdrs, **kwargs):
            r = await client.post(url, headers=hdrs, **kwargs)
            out[name] = (r.status, await r.json() if r.content_type == "application/json" else None)

        await call("no-token", headers(Origin=ORIGIN), json={})
        await call("no-cookie", headers(cookie=None, **{"X-AIGO-Token": TOKEN, "Origin": ORIGIN}), json={})
        await call("origin", headers(**{"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"}), json={})
        await call("list", post_headers(), json=[])
        await call("text", {**post_headers(), "Content-Type": "application/json"}, data="no json")
        out["unchanged"] = snapshot(root) == before and published == []
        # the content of the body is not used
        await call("done", post_headers(), json={"id": NEW, "title": "x", "path": "../x"})
        await call("again", post_headers(), json={})
        r = await client.get("/api/dashboard/activity", headers=headers())
        out["activity"] = [e["text"] for e in (await r.json())["activity"]]
        return out

    out = with_client(app, go)
    assert out["no-token"][0] == 403 and out["no-cookie"][0] in (401, 403) and out["origin"][0] == 403
    assert out["list"] == out["text"] == (400, {"error": "the request body must be a JSON object"})
    assert out["unchanged"]
    status, body = out["done"]
    assert status == 200 and set(body) == {"archived"}
    entry = body["archived"]
    assert entry == svc.store.get(entry["id"]) and entry["id"] != NEW and TITLE.match(entry["title"])
    assert out["again"] == (409, {"error": "The Project session is empty"})
    assert out["activity"] == [f"Project session started new; the earlier one is archived as {entry['id']}"]
    assert published.count(STATE) == 1


# --- V9 (FR-04): the front end ---

def test_v9_static_checks():
    chat = (STATIC / "chat.js").read_text(encoding="utf-8")
    body = _function(chat, "startNewAction")
    assert "button('Start new', 'b sm'," in body and f"window.confirm('{CONFIRM}')" in body
    assert body.index("window.confirm(") < body.index("runBusy(b, () => act('Start new'") < body.index(
        "post('/api/chat/start-new', {})") < body.index("openSession('project')")
    assert "input" not in body                                         # text in the composer stays
    heads = _function(chat, "renderHeadActions")
    assert heads.count("!v.reply") == 2 and "(v.events || []).length" in heads and "startNewAction()" in heads
    assert "change-41d4378e" in chat[:chat.index("*/")]
    assert help_service.load_catalogue()["controls"]["chat.start-new"] == TIP


HEAD_JS = r"""
const heads = () => $('chatBody').querySelectorAll('.cact button').map(b => b.textContent);
const view = GETS['/api/chat/sessions/project'];
const reload = async () => { emit('state', { areas: ['chat'] }); await tick(420); return heads(); };
const pick = async text => { $('chatBody').querySelectorAll('.sess button').find(b => b.textContent.includes(text)).click(); await tick(60); return heads(); };
const error = () => $('chatBody').querySelectorAll('.composer .err').map(n => n.textContent).join('');
const starts = () => posts.filter(p => p[0] === '/api/chat/start-new');
const composer = $('chatBody').querySelector('textarea');
const events = view.events;

out.events = heads();
await tick(320); out.tip = buttonIn('chatBody', 'Start new').title;
view.reply = 'r-1'; out.reply = await reload();
view.reply = null; view.events = []; out.empty = await reload();
out.fresh = await pick('Another session'); out.archived = await pick('Old session');
view.events = events; out.back = await pick('Project');

const log = [];
answer.post = path => { log.push(path); if (refuse) throw new Error(refuse); view.events = []; return { archived: { id: 'new-0000beef' } }; };
let agree = false, refuse = 'Decide or reject the pending proposal p-1 first';
window.confirm = text => { log.push(text); return agree; };
composer.value = 'half a sentence';
buttonIn('chatBody', 'Start new').click(); await tick(60);
out.cancelled = [log.splice(0), heads(), starts().length];
agree = true;
buttonIn('chatBody', 'Start new').click(); await tick(60);
out.refused = [log.splice(0), heads(), error()];
refuse = null;
const b = buttonIn('chatBody', 'Start new');
b.click(); out.busy = [b.disabled, b.textContent]; await tick(60);
out.done = [log.splice(0), heads(), error(), starts().at(-1)];
out.composer = composer.value;
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_v9_the_header_of_each_session(tmp_path):
    fresh = {**PROJECT, "id": "new-00000001", "kind": "new", "title": "Another session"}
    old = {**PROJECT, "id": "new-00000002", "kind": "new", "title": "Old session", "archived": True}
    event = {"id": "e-1", "type": "message", "role": "user", "content": "q"}
    gets = shell_gets(**{"/api/chat/sessions": {"sessions": [PROJECT, fresh, old]},
                         "/api/help/": {"manifest": {}, "gui": help_service.load_catalogue(), "guides": []}})
    for entry in (PROJECT, fresh, old):
        gets[f"/api/chat/sessions/{entry['id']}"] = {"session": entry, "events": [event], "warnings": [], "reply": None}
    out = shell(tmp_path, gets, HEAD_JS)
    assert out["events"] == out["back"] == ["Start new"]
    assert out["tip"] == TIP
    assert out["reply"] == out["empty"] == []
    assert out["fresh"] == ["Archive"] and out["archived"] == ["Restore", "Delete permanently"]
    assert out["cancelled"] == [[CONFIRM], ["Start new"], 0]
    assert out["refused"] == [[CONFIRM, "/api/chat/start-new"], ["Start new"],
                              "Start new: Decide or reject the pending proposal p-1 first"]
    assert out["busy"] == [True, "Start new…"]
    assert out["done"] == [[CONFIRM, "/api/chat/start-new"], [], "", ["/api/chat/start-new", {}]]
    assert out["composer"] == "half a sentence"
