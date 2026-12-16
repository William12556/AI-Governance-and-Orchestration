"""Message actions and settings events (change-fba779c0; prompt-fba779c0 T1 to T9).

No network and no model: the provider is chat_support.StubProvider; no MCP
server is configured, so only the GUI tools are offered. Requests go
through aiohttp's TestServer with the session cookie, the X-AIGO-Token
header and the GUI's Origin.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest

from chat_support import CONFIG, PLANNER_MODEL, StubProvider, factory_for, text_reply
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import context, profiles, runner, sessions
from manifest import load_manifest, locate_manifest

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
EVENT_ID = re.compile(r"^e-[0-9a-f]{8}$")


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    return r


def make_app(server, root, provider=None):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider or StubProvider())
    svc.window_query = lambda m, u: None
    return app, svc


async def wait_idle(svc, timeout: float = 5.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


def session_file(root: Path, sid: str) -> Path:
    return root / "ai" / "chat" / "sessions" / f"{sid}.jsonl"


def user(content: str) -> dict:
    return {"type": "message", "role": "user", "content": content}


def assistant(content: str, calls: list[dict] | None = None) -> dict:
    event = {"type": "message", "role": "assistant", "content": content}
    if calls:
        event["tool_calls"] = calls
    return event


def tool(call_id: str, content: str) -> dict:
    return {"type": "message", "role": "tool", "tool_call_id": call_id, "name": "work_status", "content": content}


def seed(store: sessions.SessionStore, sid: str, events: list[dict]) -> list[str]:
    """Append events to a new session; returns their ids."""
    store.create(sid)
    return [store.append(sid, e)["id"] for e in events]


CONVERSATION = [
    user("q1"),
    assistant("", [{"id": "c1", "name": "work_status", "arguments": {}}]),
    tool("c1", "status"),
    assistant("a1"),
    user("q2"),
    assistant("a2"),
    {"type": "error", "text": "failed"},
    user("q3"),
    assistant("a3"),
]


def visible_text(svc, sid: str) -> list[str]:
    events, _ = svc.store.visible(sid)
    return [e.get("content") or e.get("text") or "" for e in events]


# --- T1 (FR-01): event ids ---

def test_t1_event_ids(tmp_path):
    store = sessions.SessionStore(tmp_path)
    ids = seed(store, "new-000000a1", [user("one"), assistant("two"), {"type": "error", "text": "x"}])
    assert all(EVENT_ID.match(i) for i in ids) and len(set(ids)) == 3
    events, _ = store.read_events("new-000000a1")
    assert [e["id"] for e in events if e["type"] in ("message", "error")] == ids
    stored = [json.loads(line) for line in session_file(tmp_path, "new-000000a1").read_text().splitlines()]
    assert [e["id"] for e in stored if e["type"] in ("message", "error")] == ids

    # a file written before this change, with a skipped line and a repeated id
    path = session_file(tmp_path, "new-000000b2")
    path.write_text('{"type": "message", "role": "user", "content": "old"}\n'
                    '{"type": "message", "role": "assis\n'
                    '{"type": "message", "role": "assistant", "content": "old answer"}\n'
                    '{"type": "error", "text": "e", "id": "e-00000001"}\n'
                    '{"type": "error", "text": "f", "id": "e-00000001"}\n')
    events, warnings = store.read_events("new-000000b2")
    assert [e["id"] for e in events] == ["l1", "l3", "e-00000001", "l5"] and len(warnings) == 1
    store.append("new-000000b2", user("new"))
    events, _ = store.read_events("new-000000b2")
    assert EVENT_ID.match([e for e in events if e["type"] == "message"][-1]["id"])
    assert events[-1]["type"] == "settings" and events[-1]["id"] == "l7"   # the title of the new session
    assert len({e["id"] for e in events}) == len(events)


# --- T2 (FR-02): delete events and visibility ---

def test_t2_delete_hides_events(root):
    svc = runner.ChatService(root, lambda t, d: None)
    sid = "new-000000c3"
    ids = seed(svc.store, sid, [user("q1"), assistant("a1"), user("q2"), assistant("a2")])
    assert svc.store.get(sid)["messages"] == 4
    path = session_file(root, sid)
    before = path.read_bytes()
    entry = svc.store.delete(sid, [ids[2], ids[3]])
    after = path.read_bytes()
    assert after.startswith(before) and after.count(b"\n") == before.count(b"\n") + 1
    assert json.loads(after.splitlines()[-1])["ids"] == [ids[2], ids[3]]

    events, _ = svc.store.visible(sid)
    assert [e["id"] for e in events] == ids[:2]
    assert entry["messages"] == 2 and svc.store.get(sid)["messages"] == 2
    view = svc.view(sid)
    assert [e["id"] for e in view["events"]] == ids[:2] and view["session"]["messages"] == 2
    built = svc._build(sid, svc.store.get(sid), profiles.system_default(), 32768, MANIFEST)
    assert [m.get("content") for m in built["messages"][1:]] == ["q1", "a1"]
    raw, _ = svc.store.read_events(sid)
    assert [e.get("content") for e in raw if e["type"] == "message"] == ["q1", "a1", "q2", "a2"]


# --- T3 (FR-03): delete route ---

def test_t3_delete_route(server, root):
    gate = asyncio.Event()
    provider = StubProvider(script=[text_reply("held")])
    app, svc = make_app(server, root, provider)
    ids = {sid: seed(svc.store, sid, CONVERSATION) for sid in ("new-000000d1", "new-000000d2", "new-000000d3")}

    async def go(client):
        out = {}

        async def delete(name, sid, event):
            r = await client.post(f"/api/chat/sessions/{sid}/delete", headers=post_headers(), json={"event": event})
            out[name] = (r.status, await r.json())

        await delete("operator", "new-000000d1", ids["new-000000d1"][0])       # q1
        await delete("tool-round", "new-000000d2", ids["new-000000d2"][1])     # the call message
        await delete("error", "new-000000d3", ids["new-000000d3"][6])          # error in q2's group
        await delete("unknown", "new-000000d3", "e-ffffffff")
        await delete("hidden", "new-000000d1", ids["new-000000d1"][3])         # a1, deleted with q1
        await delete("no-session", "new-0000dead", ids["new-000000d3"][0])
        provider.gate = gate
        r = await client.post("/api/chat/sessions/new-000000d3/messages", headers=post_headers(),
                              json={"content": "q4"})
        assert r.status == 202
        await delete("running", "new-000000d3", ids["new-000000d3"][0])
        gate.set()
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    status, view = out["operator"]
    assert status == 200 and [e.get("content") or e.get("text") for e in view["events"]] == [
        "q2", "a2", "failed", "q3", "a3"]
    assert view["session"]["messages"] == 4
    assert visible_text(svc, "new-000000d2") == ["q1", "q2", "a2", "failed", "q3", "a3"]
    assert out["tool-round"][0] == 200
    assert visible_text(svc, "new-000000d3")[:6] == ["q1", "", "status", "a1", "q2", "q3"]
    assert out["error"][1]["session"]["messages"] == 6   # q1, the call message, a1, q2, q3, a3
    for name in ("unknown", "hidden", "no-session"):
        assert out[name][0] == 404, (name, out[name])
    assert out["unknown"][1]["field"] == "event"
    assert out["running"][0] == 409


# --- T4 (FR-04): edit route ---

def test_t4_edit_route(server, root):
    app, svc = make_app(server, root)
    sid = "new-000000e1"
    ids = seed(svc.store, sid, [user("q1"), assistant("a1"), user("q2\nmore"), assistant("a2"),
                                user("q3"), assistant("a3")])

    async def go(client):
        out = {}
        for name, event in (("planner", ids[1]), ("edit", ids[2]), ("again", ids[2])):
            r = await client.post(f"/api/chat/sessions/{sid}/edit", headers=post_headers(), json={"event": event})
            out[name] = (r.status, await r.json())
        return out

    out = with_client(app, go)
    assert out["planner"][0] == 400 and out["planner"][1]["field"] == "event"
    status, body = out["edit"]
    assert status == 200 and body["content"] == "q2\nmore"
    assert [e["content"] for e in body["view"]["events"]] == ["q1", "a1"]
    assert body["view"]["session"]["messages"] == 2
    assert visible_text(svc, sid) == ["q1", "a1"]
    assert out["again"][0] == 404


# --- T5 (FR-05): regenerate route ---

def test_t5_regenerate_route(server, root):
    gate = asyncio.Event()
    provider = StubProvider(script=[text_reply("new answer"), text_reply("first answer"), text_reply("held")])
    app, svc = make_app(server, root, provider)
    replied = "new-000000f1"
    old = seed(svc.store, replied, [user("q1"), assistant("a1"), user("q2"), assistant("old answer"),
                                    {"type": "error", "text": "old failure"}])
    bare = "new-000000f2"
    seed(svc.store, bare, [user("only a question")])
    empty = "new-000000f3"
    seed(svc.store, empty, [assistant("no question")])

    def users_in_file(sid: str) -> int:
        lines = session_file(root, sid).read_text().splitlines()
        return sum(1 for line in lines if json.loads(line).get("role") == "user")

    async def go(client):
        out = {}

        async def regenerate(name, sid, body=None):
            r = await client.post(f"/api/chat/sessions/{sid}/regenerate", headers=post_headers(), json=body or {})
            out[name] = (r.status, await r.json())

        await regenerate("replied", replied, {"model": f"local/{PLANNER_MODEL}"})
        await wait_idle(svc)
        out["bare-deletes"] = session_file(root, bare).read_text().count('"type": "delete"')
        await regenerate("bare", bare)
        await wait_idle(svc)
        out["bare-deletes-after"] = session_file(root, bare).read_text().count('"type": "delete"')
        out["bare-visible"] = visible_text(svc, bare)
        await regenerate("empty", empty)
        provider.gate = gate
        await regenerate("hold", bare)
        await regenerate("running", bare)
        gate.set()
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    status, body = out["replied"]
    assert status == 202 and re.fullmatch(r"[0-9a-f]{8}", body["reply"])
    assert visible_text(svc, replied) == ["q1", "a1", "q2", "new answer"]
    assert users_in_file(replied) == 2
    assert provider.calls[0]["messages"][-1] == {"role": "user", "content": "q2"}
    assert old[3] not in {e["id"] for e in svc.store.visible(replied)[0]}
    assert svc.store.get(replied)["messages"] == 4

    assert out["bare"][0] == 202 and out["bare-deletes"] == 0 and out["bare-deletes-after"] == 0
    assert out["bare-visible"] == ["only a question", "first answer"] and users_in_file(bare) == 1
    assert out["empty"][0] == 400
    assert out["hold"][0] == 202 and out["running"][0] == 409


# --- T6 (FR-06): settings events and the rebuilt index ---

def test_t6_settings_events_survive_rebuild(root):
    svc = runner.ChatService(root, lambda t, d: None)
    store = svc.store
    sid = sessions.new_id()
    entry, _ = store.create(sid, profile="Old", model={"provider": "local", "model": PLANNER_MODEL})
    store.append(sid, {**user("Plan the release\nsecond line"), "profile": "Old",
                       "model": {"provider": "local", "model": PLANNER_MODEL}})
    ids = [store.append(sid, assistant("answer"))["id"], store.append(sid, user("more"))["id"]]
    store.update(sid, {"custom": {"prompt": "P", "sampling": {"temperature": 0.4}}, "max_rounds": 5})
    store.update(sid, {"max_rounds": 5})               # unchanged: no event
    store.delete(sid, ids[1:])
    other = sessions.new_id()
    store.create(other)
    store.update(other, {"max_rounds": 4})
    store.update(other, {"max_rounds": None})
    assert store.replace_profile("Old", "New") == 1

    lines = [json.loads(line) for line in session_file(root, sid).read_text().splitlines()]
    settings = [e for e in lines if e["type"] == "settings"]
    assert [sorted(k for k in e if k != "time") for e in settings] == [
        ["title", "type"], ["custom", "max_rounds", "type"], ["profile", "type"]]
    live = store.get(sid)
    assert live["title"] == "Plan the release" and live["profile"] == "New" and live["messages"] == 2

    (root / "ai" / "chat" / "sessions" / "index.json").unlink()
    rebuilt = {e["id"]: e for e in store.entries()}
    for key in ("custom", "max_rounds", "profile", "title", "messages", "model", "kind", "last_use"):
        assert rebuilt[sid].get(key) == live.get(key), key
    assert "max_rounds" not in rebuilt[other] and "max_rounds" not in store.get(other)
    assert re.fullmatch(r"New session \d{4}-\d{2}-\d{2} \d{2}:\d{2}", rebuilt[other]["title"])


# --- T7 (FR-02): no tool result without its call ---

def test_t7_build_after_delete_in_tool_round(root):
    svc = runner.ChatService(root, lambda t, d: None)
    sid = "new-000000a7"
    ids = seed(svc.store, sid, CONVERSATION)

    def check() -> list[dict]:
        events, _ = svc.store.visible(sid)
        messages = context.build(None, "B", events, 10 ** 9)["messages"]
        called = set()
        for m in messages:
            if m["role"] == "assistant":
                called |= {c["id"] for c in m.get("tool_calls") or []}
            if m["role"] == "tool":
                assert m["tool_call_id"] in called
        return messages

    events, _ = svc.store.visible(sid)
    svc.store.delete(sid, [ids[1]])          # the call message only, not by the route
    messages = check()
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user", "assistant", "user", "assistant"]
    events = svc._actionable(sid)
    svc.store.delete(sid, runner.ChatService.reply_group(events, 1))  # the rest of q1's group
    # change-0ba10345 (FR-04; decision 2026-12-16): q1 and q2 are adjacent and merged in the request
    assert [m.get("content") for m in check()] == ["B", "q1\n\nq2", "a2", "q3", "a3"]


# --- T8 (FR-07): front end static checks ---

def test_t8_front_end_static_checks():
    chat = (STATIC / "chat.js").read_text()
    css = (STATIC / "app.css").read_text()
    for label in ("'Edit'", "'Delete'", "'Copy'", "'Regenerate'", "'Copied'"):
        assert label in chat, label
    assert "navigator.clipboard.writeText(" in chat and "window.confirm(" in chat
    assert "this message and its reply" in chat and "this reply" in chat
    for route in ("/delete`", "/edit`", "/regenerate`"):
        assert route in chat
    assert "change-fba779c0" in chat and "change-fba779c0" in css and ".mact" in css
    assert not re.search(r"\.style\b|setAttribute\('style'|<script|\son\w+\s*=", chat)
    assert "innerHTML" not in chat and not re.search(r"https?://", chat)


# --- T9: routes refuse requests without a token or with a bad body ---

def test_t9_action_routes_refuse(server, root):
    app, svc = make_app(server, root)
    sid = "new-000000b9"
    seed(svc.store, sid, [user("q1")])

    async def go(client):
        out = {}
        for action in ("delete", "edit", "regenerate"):
            r = await client.post(f"/api/chat/sessions/{sid}/{action}", headers=headers(**{"Origin": ORIGIN}),
                                  json={"event": "l1"})
            out[f"{action}-no-token"] = r.status
            r = await client.post(f"/api/chat/sessions/{sid}/{action}", headers=post_headers(), data="[1]")
            out[f"{action}-not-object"] = r.status
        for name, action, body in (("delete-bad", "delete", {"event": 5}), ("edit-bad", "edit", {}),
                                   ("regen-model", "regenerate", {"model": 5}),
                                   ("regen-profile", "regenerate", {"profile": ["x"]})):
            r = await client.post(f"/api/chat/sessions/{sid}/{action}", headers=post_headers(), json=body)
            out[name] = (r.status, await r.json())
        return out

    out = with_client(app, go)
    for action in ("delete", "edit", "regenerate"):
        assert out[f"{action}-no-token"] == 403 and out[f"{action}-not-object"] == 400
    assert out["delete-bad"] == (400, {"error": "event: must be an event id", "field": "event"})
    assert out["edit-bad"][0] == 400 and out["edit-bad"][1]["field"] == "event"
    assert out["regen-model"][0] == 400 and out["regen-model"][1]["field"] == "model"
    assert out["regen-profile"][0] == 400 and out["regen-profile"][1]["field"] == "profile"
    assert visible_text(svc, sid) == ["q1"] and not svc.running
