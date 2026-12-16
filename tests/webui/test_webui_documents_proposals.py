"""Documents proposals, writer lock, direct edits and 2c fixes (change-b93e1a9b; prompt-b93e1a9b T1 to T14).

The fixture project links the repository's governance model and ai/engine/
in (proposal_support.project), so the writer runs the real linter unless a
test replaces writer.run_linter to time or refuse a write.
"""

from __future__ import annotations

import asyncio
import datetime
import itertools
import json
import re
import time
from pathlib import Path

import pytest

from chat_support import OTHER_MODEL, StubProvider, factory_for, text_reply
from proposal_support import MANIFEST, VALID, args, create, project, snapshot
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import docs
from chat import context, proposals, sessions
from fixture_project import A, C
from services import documents, writer

ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
DOCS_JS = PLUGINS / "docs" / "screen.js"
ITEMS_JS = PLUGINS / "items" / "screen.js"
CSS = STATIC / "app.css"
U, V = "e0e0e0e1", "e0e0e0e2"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    return project(tmp_path)


def make_app(server, root, provider=None):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider or StubProvider())
    svc.window_query = lambda m, u: None
    return app, svc


async def wait_idle(svc, timeout: float = 10.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


def seed(svc, sid: str, a: dict) -> str:
    """A pending proposal in session sid (created when needed); returns its id."""
    svc.store.create(sid)
    proposal, problems = proposals.validate(svc.project_root, MANIFEST, a)
    assert problems == [], problems
    return proposals.record(svc.store, sid, proposal)


def events_of(root: Path, sid: str) -> list[dict]:
    path = root / "ai" / "chat" / "sessions" / f"{sid}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def yaml_of(root: Path, rel: str) -> dict:
    return docs.first_yaml_block(root / rel)


def group(uuid: str, name: str, value, kind: str = "issue") -> dict:
    return {"op": "group", "doc": kind, "uuid": uuid, "summary": f"Revise {name}.", "groups": {name: value}}


def timed_apply(monkeypatch) -> list[tuple[str, float, float]]:
    """writer._apply_locked wrapped to record (pid, start, end) of every write."""
    log: list[tuple[str, float, float]] = []
    original = writer._apply_locked

    def logged(root, manifest, proposal, pid, *rest):
        start = time.monotonic()
        try:
            return original(root, manifest, proposal, pid, *rest)
        finally:
            log.append((pid, start, time.monotonic()))

    monkeypatch.setattr(writer, "_apply_locked", logged)
    return log


async def post(client, path: str, body: dict, h: dict | None = None) -> tuple[int, dict]:
    r = await client.post(path, headers=post_headers() if h is None else h, json=body)
    return r.status, await r.json()


# --- T1 (FR-01): writer lock ---

def test_t1_lock_keeps_the_waiting_accept(server, root, monkeypatch):
    """audit-22173e83 P2: accept A refused by the linter after 1 s; accept B of the same issue in
    another session meanwhile. B waits for A's undo, and B's revision is kept."""
    issue = create(root, "issue", U)["path"]
    app, svc = make_app(server, root)
    a = seed(svc, "project", group(U, "behavior", {"actual": "Nine rows"}))
    other = sessions.new_id()
    b = seed(svc, other, group(U, "source", {"description": "Seen in the nightly export."}))
    calls = itertools.count()

    def linter(project_root, python=None, timeout=writer.LINTER_TIMEOUT):
        if next(calls) == 0:  # A: slow, then an ERROR on the written issue
            time.sleep(1.0)
            return [f"ERROR [T1] {issue}: refused"]
        return []

    monkeypatch.setattr(writer, "run_linter", linter)
    log = timed_apply(monkeypatch)

    async def go(client):
        ta = asyncio.create_task(post(client, f"/api/proposals/{a}/accept", {"session": "project"}))
        await asyncio.sleep(0.3)
        tb = asyncio.create_task(post(client, f"/api/proposals/{b}/accept", {"session": other}))
        return await ta, await tb

    (sa, ba), (sb, bb) = with_client(app, go)
    assert sa == 422 and ba["error"] == f"Linter: ERROR [T1] {issue}: refused", ba
    assert sb == 200, bb
    data = yaml_of(root, issue)
    assert data["source"]["description"] == "Seen in the nightly export."  # B kept after A's undo
    assert data["behavior"]["actual"] == "Ten rows"  # A undone
    times = {pid: (start, end) for pid, start, end in log}
    assert times[b][0] >= times[a][1]  # B started after A ended: it waited, it was not refused
    assert proposals.state(events_of(root, "project"), a) == "pending"
    assert proposals.state(events_of(root, other), b) == "accepted"


def test_t1_accept_and_direct_edit_at_once(server, root, monkeypatch):
    """An accept and a direct edit of one document at the same time: both applied, one after the other."""
    issue = create(root, "issue", U)["path"]
    app, svc = make_app(server, root)
    a = seed(svc, "project", group(U, "behavior", {"actual": "Nine rows"}))

    def linter(project_root, python=None, timeout=writer.LINTER_TIMEOUT):
        time.sleep(0.4)
        return []

    monkeypatch.setattr(writer, "run_linter", linter)
    log = timed_apply(monkeypatch)

    async def go(client):
        ta = asyncio.create_task(post(client, f"/api/proposals/{a}/accept", {"session": "project"}))
        await asyncio.sleep(0.1)
        te = asyncio.create_task(post(client, f"/api/docs/{U}/issue", {
            "path": issue, "group": "source",
            "value": "origin: user_report\ntest_ref: ''\ndescription: Edited by hand.\n"}))
        return await ta, await te

    (sa, ba), (se, be) = with_client(app, go)
    assert sa == 200 and se == 200, (ba, be)
    data = yaml_of(root, issue)
    assert data["behavior"]["actual"] == "Nine rows" and data["source"]["description"] == "Edited by hand."
    (_, s1, e1), (_, s2, e2) = sorted(log, key=lambda x: x[1])
    assert s2 >= e1
    changes = [v["changes"][0] for v in data["version_history"][1:]]
    assert changes == [f"Revised behavior (proposal {a})", writer.DIRECT_NOTE]


# --- T2 (FR-02): proposal listing ---

def test_t2_pending_listing(server, root, monkeypatch):
    issue = create(root, "issue", U)["path"]
    clock = (f"2026-12-07T10:00:{n:02d}+00:00" for n in itertools.count())
    monkeypatch.setattr(sessions, "now_iso", lambda: next(clock))
    app, svc = make_app(server, root)
    item = sessions.item_id(A)
    new = sessions.new_id()
    p1 = seed(svc, "project", args("issue", None))
    old = seed(svc, item, group(U, "behavior", {"actual": "x"}))
    p2 = seed(svc, item, group(U, "behavior", {"actual": "y"}))  # supersedes old
    decided = seed(svc, new, args("audit", None))
    proposals.decide(svc.store, new, decided, "rejected", reason="No.")
    p3 = seed(svc, new, group(U, "fields", {"severity": "high"}))

    async def go(client):
        out = {}
        for name, query in (("all", ""), ("uuid", f"&uuid={U}"), ("path", f"&path={issue}"),
                            ("none", "&uuid=ffffffff"), ("bad uuid", "&uuid=XYZ"), ("state", "x")):
            q = f"/api/proposals?state=pending{query}" if name != "state" else "/api/proposals?state=all"
            r = await client.get(q, headers=headers())
            out[name] = (r.status, await r.json())
        return out

    out = with_client(app, go)
    assert out["all"][0] == 200
    listed = out["all"][1]["proposals"]
    assert [p["id"] for p in listed] == [p3, p2, p1]  # newest first; superseded and decided left out
    first = listed[0]
    assert first["session"] == new and first["group"] == "fields" and first["path"] == issue
    assert first["origin"] == "planner" and first["doc"] == "issue" and first["op"] == "group"
    assert first["groups"] == {"fields": {"severity": "high"}} and first["time"].startswith("2026-12-07T10:00:")
    assert set(first) == {"id", "session", "doc", "op", "uuid", "group", "path", "summary", "fields", "groups",
                          "origin", "time", "running"}  # change-94f50b11 (FR-03): running added
    assert listed[2]["group"] is None and listed[2]["path"] is None and listed[2]["uuid"] is None
    assert [p["id"] for p in out["uuid"][1]["proposals"]] == [p3, p2]
    assert [p["id"] for p in out["path"][1]["proposals"]] == [p3, p2]
    assert out["none"][1]["proposals"] == []
    assert out["bad uuid"][0] == 400 and out["bad uuid"][1]["field"] == "uuid"
    assert out["state"][0] == 400 and out["state"][1]["field"] == "state"
    assert old not in [p["id"] for p in listed] and decided not in [p["id"] for p in listed]


# --- T3 (FR-03): edit before accepting ---

def test_t3_edit_then_accept(server, root, monkeypatch):
    monkeypatch.setattr(writer, "_random_uuid", lambda: "f00df00d")
    app, svc = make_app(server, root)
    pid = seed(svc, "project", args("issue", None))
    fields = {**VALID["issue"]["fields"], "title": "Edited title"}

    async def go(client):
        out = {}
        out["objects"] = await post(client, f"/api/proposals/{pid}/edit", {"session": "project", "fields": fields})
        edited = out["objects"][1]["proposal"]["id"]
        out["again"] = await post(client, f"/api/proposals/{pid}/edit", {"session": "project", "fields": fields})
        out["invalid"] = await post(client, f"/api/proposals/{edited}/edit", {
            "session": "project", "fields": {"nope": 1}, "groups": {"behavior": {"bogus": 1}}})
        out["broken"] = await post(client, f"/api/proposals/{edited}/edit", {
            "session": "project", "format": "yaml", "groups": {"behavior": "a: [\n"}})
        out["yaml"] = await post(client, f"/api/proposals/{edited}/edit", {
            "session": "project", "format": "yaml",
            "groups": {**{k: json.dumps(v) for k, v in VALID["issue"]["groups"].items()},
                       "behavior": "expected: All rows\nactual: No rows\n"}})
        last = out["yaml"][1]["proposal"]["id"]
        out["accept"] = await post(client, f"/api/proposals/{last}/accept", {"session": "project"})
        out["ids"] = (edited, last)
        return out

    out = with_client(app, go)
    status, body = out["objects"]
    assert status == 200, body
    edited, last = out["ids"]
    p = body["proposal"]
    assert p["origin"] == "operator" and p["summary"] == "Edited by the operator: New issue."
    assert p["fields"]["title"] == "Edited title" and p["state"] == "pending"
    stored = events_of(root, "project")
    original = [e for e in stored if e["type"] == "decision" and e["proposal"] == pid]
    assert [d["state"] for d in original] == ["superseded"] and original[0]["reason"] == f"superseded by {edited}"
    assert out["again"][0] == 409
    status, body = out["invalid"]
    assert status == 400 and "fields.nope" in body["error"] and "groups.behavior.bogus" in body["error"]
    assert out["broken"][0] == 400 and out["broken"][1]["field"] == "groups.behavior"
    assert out["yaml"][0] == 200 and out["yaml"][1]["proposal"]["summary"] == "Edited by the operator: New issue."
    status, body = out["accept"]
    assert status == 200, body
    data = yaml_of(root, body["path"])
    assert data["issue_info"]["title"] == "Edited title" and data["behavior"]["actual"] == "No rows"
    assert proposals.state(events_of(root, "project"), edited) == "superseded"


# --- T4 (FR-04) and T14: the project session is not linked ---

def test_t4_only_a_new_session_is_linked(server, root, monkeypatch):
    chosen = iter(["f00df001", "f00df002", "f00df003"])
    monkeypatch.setattr(writer, "_random_uuid", lambda: next(chosen))
    app, svc = make_app(server, root)
    item, _ = svc.open_item(A)
    new, _ = svc.open_new()
    pids = [(sid, seed(svc, sid, args("issue", None))) for sid in ("project", item["id"], new["id"])]

    async def go(client):
        return [await post(client, f"/api/proposals/{pid}/accept", {"session": sid}) for sid, pid in pids]

    results = with_client(app, go)
    assert all(s == 200 for s, _ in results), results
    (_, project_body), (_, item_body), (_, new_body) = results
    assert project_body["linked"] is None and project_body["linked_session"] is None
    assert item_body["linked"] is None and item_body["linked_session"] is None
    assert new_body["linked"] == "f00df003" and new_body["linked_session"] == new["id"]  # T14
    assert svc.store.get("project").get("uuid") is None and svc.store.get(item["id"])["uuid"] == A
    svc.hub = None  # the items cache follows the hub's state events, which this test does not poll
    for uuid in ("f00df001", "f00df002"):
        opened, created = svc.open_item(uuid)
        assert opened["id"] == sessions.item_id(uuid) and created is True
    opened, created = svc.open_item("f00df003")
    assert opened["id"] == new["id"] and created is False


# --- T5 (FR-05): decision lines in the next operator message ---

def _at(second: int) -> str:
    return (datetime.datetime(2026, 12, 7, 10, 0, tzinfo=datetime.timezone.utc)
            + datetime.timedelta(seconds=second)).isoformat()


def _user(text, second):
    return {"type": "message", "role": "user", "content": text, "time": _at(second)}


def _decision(pid, state, second, **kw):
    return {"type": "decision", "proposal": pid, "state": state, "time": _at(second),
            "path": kw.get("path"), "reason": kw.get("reason")}


def test_t5_decision_lines():
    events = [
        _decision("p-00000000", "accepted", 0, path="a.md"),        # before the first operator message
        _user("one", 1),
        {"type": "message", "role": "assistant", "content": "ok", "time": _at(2)},
        _decision("p-00000001", "accepted", 3, path="b.md"),         # between
        _decision("p-00000002", "superseded", 4, reason="r"),        # never sent
        _decision("p-00000003", "rejected", 5, reason="No."),
        _user("two", 6),
        {"type": "message", "role": "assistant", "content": "ok", "time": _at(7)},
        _decision("p-00000004", "accepted", 8, path="c.md"),         # after the last, later: waits
        _decision("p-00000005", "accepted", 5, path="d.md"),         # after the last, earlier time
    ]
    messages = context.build(None, "block", events, 32768)["messages"]
    assert not any(m["role"] == "system" and "Proposal p-" in m["content"] for m in messages)
    users = [m["content"] for m in messages if m["role"] == "user"]
    assert users == ["Proposal p-00000000 accepted: a.md\n\none",
                     "Proposal p-00000001 accepted: b.md\nProposal p-00000003 rejected: No.\n"
                     "Proposal p-00000005 accepted: d.md\n\ntwo"]
    later = events + [_user("three", 9)]
    users = [m["content"] for m in context.build(None, "block", later, 32768)["messages"] if m["role"] == "user"]
    # both decisions after 'two' now lie between two operator messages: they go to 'three'
    assert users[-2:] == ["Proposal p-00000001 accepted: b.md\nProposal p-00000003 rejected: No.\n\ntwo",
                          "Proposal p-00000004 accepted: c.md\nProposal p-00000005 accepted: d.md\n\nthree"]
    # a rejection: reject's own message names the proposal, so its line is not repeated
    rejected = [_user("one", 1), _decision("p-00000006", "rejected", 2, reason="Bad."),
                _user("Proposal p-00000006 rejected: Bad.", 3)]
    users = [m["content"] for m in context.build(None, "block", rejected, 32768)["messages"] if m["role"] == "user"]
    # change-0ba10345 (FR-04; decision 2026-12-16): the two operator messages are merged in the request
    assert users == ["one\n\nProposal p-00000006 rejected: Bad."]
    assert sum(u.count("Proposal p-00000006 rejected: Bad.") for u in users) == 1


# --- T6 (FR-06): message actions supersede the proposals of removed replies ---

def _reply_with_proposals(svc, sid: str, text: str) -> tuple[str, str, str]:
    """A user message and a reply group holding a pending and an accepted proposal: (user, pending, decided)."""
    store = svc.store
    store.create(sid)
    user = store.append(sid, {"type": "message", "role": "user", "id": sessions.new_event_id(), "content": text})
    store.append(sid, {"type": "message", "role": "assistant", "id": sessions.new_event_id(), "content": "",
                       "tool_calls": [{"id": "call00001", "name": "propose_document", "arguments": {}}]})
    pending = proposals.record(store, sid, proposals.validate(svc.project_root, MANIFEST, args("issue", None))[0])
    decided = proposals.record(store, sid, proposals.validate(svc.project_root, MANIFEST, args("audit", None))[0])
    proposals.decide(store, sid, decided, "accepted", path="ai/workspace/audit/x.md")
    store.append(sid, {"type": "message", "role": "tool", "id": sessions.new_event_id(),
                       "tool_call_id": "call00001", "content": "recorded"})
    reply = store.append(sid, {"type": "message", "role": "assistant", "id": sessions.new_event_id(),
                               "content": "Proposed."})
    return user["id"], pending, decided, reply["id"]


def test_t6_message_actions_supersede(server, root):
    app, svc = make_app(server, root, StubProvider(default=text_reply("Again.")))
    _, d_pending, d_decided, d_reply = _reply_with_proposals(svc, "project", "Propose.")
    e_user, e_pending, e_decided, _ = _reply_with_proposals(svc, "new-00000001", "Propose.")
    _, r_pending, r_decided, _ = _reply_with_proposals(svc, "new-00000002", "Propose.")

    async def go(client):
        out = {}
        out["delete"] = await post(client, "/api/chat/sessions/project/delete", {"event": d_reply})
        out["edit"] = await post(client, "/api/chat/sessions/new-00000001/edit", {"event": e_user})
        out["regenerate"] = await post(client, "/api/chat/sessions/new-00000002/regenerate", {})
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    assert all(s in (200, 202) for s, _ in out.values()), out
    for sid, pending, decided in (("project", d_pending, d_decided), ("new-00000001", e_pending, e_decided),
                                  ("new-00000002", r_pending, r_decided)):
        stored = events_of(root, sid)
        last = proposals.decisions(stored)
        assert last[pending]["state"] == "superseded" and last[pending]["reason"] == proposals.REMOVED_REASON, sid
        assert last[decided]["state"] == "accepted", sid
        assert [d["state"] for d in stored if d["type"] == "decision" and d["proposal"] == decided] == ["accepted"]


# --- T7 (FR-07): regenerate records model and profile ---

def test_t7_regenerate_records_model_and_profile(server, root):
    app, svc = make_app(server, root, StubProvider(default=text_reply("Reply.")))

    async def go(client):
        await post(client, "/api/chat/sessions/project/messages", {"content": "Hello."})
        await wait_idle(svc)
        before = dict(svc.store.get("project"))
        assert before.get("model") != {"provider": "local", "model": OTHER_MODEL}
        assert before.get("profile") != "System Default"
        status, body = await post(client, "/api/chat/sessions/project/regenerate",
                                  {"model": f"local/{OTHER_MODEL}", "profile": "System Default"})
        await wait_idle(svc)
        return status, body

    status, body = with_client(app, go)
    assert status == 202, body
    want = {"model": {"provider": "local", "model": OTHER_MODEL}, "profile": "System Default"}
    entry = svc.store.get("project")
    assert {k: entry[k] for k in want} == want
    settings = [e for e in events_of(root, "project") if e["type"] == "settings"]
    assert settings and {k: settings[-1][k] for k in want} == want
    assert "model" in sessions.SETTING_KEYS
    (root / "ai" / "chat" / "sessions" / sessions.INDEX).unlink()
    rebuilt = next(e for e in svc.store.rebuild_index() if e["id"] == "project")
    assert {k: rebuilt[k] for k in want} == want


# --- T8 (FR-09): Edit directly ---

def test_t8_direct_edits(server, root):
    issue = create(root, "issue", U)["path"]
    change = create(root, "change", V, fields={**VALID["change"]["fields"], "status": "approved"})["path"]
    closed = next(d for d in documents.list_documents(root, MANIFEST) if d["uuid"] == C and d["closed"])
    app, svc = make_app(server, root)
    sessions_dir = root / "ai" / "chat" / "sessions"
    approvals = (root / "ai" / "approvals.yaml").read_bytes()

    async def go(client):
        out = {}
        url = f"/api/docs/{U}/issue"
        out["valid"] = await post(client, url, {"path": issue, "group": "behavior",
                                                "value": "expected: All rows\nactual: Five rows\n"})
        out["fields"] = await post(client, url, {"path": issue, "group": "fields", "value": (
            "title: Export fails\nreporter: operator\nstatus: open\nseverity: high\ntype: bug\n")})
        out["broken"] = await post(client, url, {"path": issue, "group": "behavior", "value": "a: [\n"})
        out["unknown group"] = await post(client, url, {"path": issue, "group": "nope", "value": "a: 1\n"})
        out["bad key"] = await post(client, url, {"path": issue, "group": "behavior", "value": "bogus: 1\n"})
        out["closed"] = await post(client, f"/api/docs/{C}/prompt", {"path": closed["path"], "group": "design",
                                                                     "value": "components: []\n"})
        out["approved"] = await post(client, f"/api/docs/{V}/change", {"path": change, "group": "scope",
                                                                       "value": "summary: Smaller scope.\n"})
        return out

    out = with_client(app, go)
    status, body = out["valid"]
    assert status == 200, body
    assert body["path"] == issue and body["status_reset"] is None and body["view"]["path"] == issue
    data = yaml_of(root, issue)
    assert data["behavior"] == {"expected": "All rows", "actual": "Five rows"}  # impact, workaround removed
    assert data["version_history"][-2]["changes"] == [writer.DIRECT_NOTE]
    info = data["issue_info"]  # fields: the generated fields kept, the others replaced
    assert info["severity"] == "high" and info["id"] == f"issue-{U}" and info["iteration"] == 1
    assert "coupled_docs" in info and info["title"] == "Export fails"
    assert data["version_history"][-1]["changes"] == [writer.DIRECT_NOTE]
    assert out["broken"][0] == 400 and out["broken"][1]["field"] == "value"
    assert out["unknown group"][0] == 400 and "groups.nope" in out["unknown group"][1]["error"]
    assert out["bad key"][0] == 400 and out["bad key"][1]["problems"]
    assert out["closed"][0] == 409
    status, body = out["approved"]
    assert status == 200, body
    assert body["status_reset"] == {"field": "change_info.status", "from": "approved", "to": "proposed"}
    assert yaml_of(root, change)["scope"] == {"summary": "Smaller scope."}
    assert (root / "ai" / "approvals.yaml").read_bytes() == approvals
    assert not sessions_dir.exists() or not list(sessions_dir.glob("*.jsonl"))  # no session event


def test_t8_linter_error_undone(server, root, monkeypatch):
    issue = create(root, "issue", U)["path"]
    monkeypatch.setattr(writer, "run_linter", lambda *a, **k: [f"ERROR [T8] {issue}: refused"])
    before = snapshot(root)
    app, _ = make_app(server, root)

    async def go(client):
        return await post(client, f"/api/docs/{U}/issue", {"path": issue, "group": "behavior",
                                                           "value": "expected: x\nactual: y\n"})

    status, body = with_client(app, go)
    assert status == 422 and body["error"] == f"Linter: ERROR [T8] {issue}: refused"
    assert body["findings"] == [f"ERROR [T8] {issue}: refused"]
    assert snapshot(root) == before


# --- T9 (FR-10): documents without a YAML block ---

def test_t9_parse_and_view_without_block(root):
    assert docs.parse("x\n```yaml\na: 1\n```\n") == ({"a": 1}, None)
    assert docs.parse("no block\n") == (None, docs.NO_BLOCK) and docs.NO_BLOCK == "no yaml block"
    data, problem = docs.parse("```yaml\na: [\n```\n")
    assert data is None and problem and problem != docs.NO_BLOCK
    assert docs.parse("```yaml\n- 1\n```\n") == (None, "the yaml block is not a mapping")
    plain = root / "ai" / "workspace" / "issues" / "issue-dddddddd-plain.md"
    plain.write_text("# Plain\n\nNo block here.\n")
    broken = root / "ai" / "workspace" / "issues" / "issue-ddddddde-broken.md"
    broken.write_text("```yaml\nissue_info: [\n```\n")
    for path in (plain, broken):
        assert documents._parse(path) == docs.parse(path.read_text())
    rel = "ai/workspace/issues/issue-dddddddd-plain.md"
    assert rel in [d["path"] for d in documents.list_documents(root, MANIFEST)]
    view = documents.view(root, MANIFEST, rel)
    assert view["error"] is None and view["notice"] == "No YAML block: shown as text."
    assert view["text"] == "# Plain\n\nNo block here.\n" and view["fields"] == [] and view["groups"] == []
    view = documents.view(root, MANIFEST, "ai/workspace/issues/issue-ddddddde-broken.md")
    assert view["error"] and view["notice"] is None and view["text"] is None


# --- T10: routes ---

def test_t10_routes_refuse(server, root):
    issue = create(root, "issue", U)["path"]
    app, svc = make_app(server, root)
    pid = seed(svc, "project", args("issue", None))
    no_token = headers(Origin=ORIGIN)

    async def go(client):
        out = {}
        out["edit no token"] = await post(client, f"/api/proposals/{pid}/edit", {"session": "project"}, no_token)
        out["docs no token"] = await post(client, f"/api/docs/{U}/issue", {"path": issue}, no_token)
        out["edit bad"] = await post(client, f"/api/proposals/{pid}/edit", {"session": "project", "fields": 5})
        out["edit format"] = await post(client, f"/api/proposals/{pid}/edit", {"session": "project", "format": "x"})
        out["docs no path"] = await post(client, f"/api/docs/{U}/issue", {"group": "behavior", "value": "a: 1"})
        out["docs no group"] = await post(client, f"/api/docs/{U}/issue", {"path": issue, "value": "a: 1"})
        out["docs value"] = await post(client, f"/api/docs/{U}/issue", {"path": issue, "group": "behavior",
                                                                        "value": 5})
        out["docs kind"] = await post(client, f"/api/docs/{U}/nope", {"path": issue, "group": "behavior",
                                                                      "value": "a: 1"})
        out["docs other"] = await post(client, f"/api/docs/{V}/issue", {"path": issue, "group": "behavior",
                                                                        "value": "a: 1"})
        r = await client.get("/api/proposals?state=pending", headers=headers(cookie=None))
        out["list no cookie"] = (r.status, None)
        return out

    out = with_client(app, go)
    assert out["edit no token"][0] == 403 and out["docs no token"][0] == 403
    assert out["edit bad"][0] == 400 and out["edit bad"][1]["field"] == "fields"
    assert out["edit format"][0] == 400 and out["edit format"][1]["field"] == "format"
    assert out["docs no path"][0] == 400 and out["docs no path"][1]["field"] == "path"
    assert out["docs no group"][0] == 400 and out["docs no group"][1]["field"] == "group"
    assert out["docs value"][0] == 400 and out["docs value"][1]["field"] == "value"
    assert out["docs kind"][0] == 404 and out["docs other"][0] == 404
    assert out["list no cookie"][0] == 401


# --- T11 (FR-08, FR-09): the Documents screen ---

def test_t11_docs_screen_static():
    text = DOCS_JS.read_text()
    assert "change-b93e1a9b" in text
    for label in ("'Proposed'", "'Accept'", "'Edit'", "'Reject'", "'Send rejection'", "'Ask planner to revise'",
                  "'Edit directly'", "'Save'", "'new work item'", "'revision proposed'", "Status reset: "):
        assert label in text, label
    assert "api.get('/api/proposals?state=pending')" in text
    assert "/api/proposals/${encodeURIComponent(p.id)}/accept`" in text
    assert "/api/proposals/${encodeURIComponent(p.id)}/edit`" in text
    assert "/api/proposals/${encodeURIComponent(p.id)}/reject`" in text
    assert "format: 'yaml'" in text
    assert "`Please revise the ${group} group of ${path}: ${note.value.trim()}`" in text
    assert "const session = await api.openPlannerSession(uuid);" in text
    assert "{ path, group, value: area.value }" in text
    assert "const editable = !doc.closed && !doc.error && !doc.notice;" in text  # P00.14, FR-10
    assert "const revisions = doc.closed ? [] : revisionsOf(doc.path);" in text
    posts = re.findall(r"api\.post\(`([^`]*)`", text)
    assert len(posts) == text.count("api.post(") == 5
    assert not re.search(r"\.style\b|setAttribute\('style'|<script|\son\w+\s*=|eval\(|new Function", text)
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text


# --- T12 (FR-11): late responses ---

def test_t12_late_responses_static():
    text = DOCS_JS.read_text()
    assert "const token = ++viewToken;" in text
    assert "if (token !== viewToken || view.selected !== path) return;" in text
    assert "const token = ++listToken;" in text and "if (token !== listToken) return;" in text
    items = ITEMS_JS.read_text()
    assert "change-b93e1a9b" in items
    assert "const token = ++listToken;" in items and "if (token !== listToken) return;" in items
    # the list response is applied only after the token check
    assert items.index("if (token !== listToken) return;") < items.index("data = got;")


# --- T13 (FR-12, FR-13): layout rules ---

def test_t13_layout_static():
    css = CSS.read_text()
    rule = re.search(r"\.dhead\{([^}]*)\}", css).group(1)
    assert "position:sticky" in rule and "top:0" in rule and "background:var(--bg)" in rule
    assert re.search(r"\.tscroll table\{border-collapse:separate;border-spacing:0\}", css)
    assert re.search(r"\.tscroll thead th\{z-index:2\}", css)
    for path in (DOCS_JS, ITEMS_JS):
        text = path.read_text()
        assert "dhead" in text and "function centre()" in text and "tr.dataset.key" in text
        assert "tableCard.scrollTop +=" in text and "requestAnimationFrame(" in text
    # FR-13 (change-ea3a0388 measurement): the list and details still shrink to any height, and a
    # very short fill screen reduces its fixed margins and paddings so every part fits the panel
    assert re.search(r"\.fill\{container-type:size\}", css)
    compact = re.search(r"@container \(max-height:90px\)\{(.*?)\n\}", css, re.S).group(1)
    for rule in (r"\.fill>\.tscroll\{padding-bottom:2px\}", r"\.fill>\.splitbar\{margin:2px 0\}",
                 r"\.fill h1\{margin-bottom:4px\}", r"\.fill\.split>\.details\{padding-bottom:0\}"):
        assert re.search(rule, compact), rule
    assert re.search(r"\.fill>\.tscroll\{[^}]*min-height:0", css)
    assert re.search(r"\.fill\.split>\.details\{[^}]*min-height:0;overflow:auto", css)


# --- T14 (FR-04, FR-05): the rejection reply's request ---

def test_t14_rejection_request(server, root):
    provider = StubProvider(script=[text_reply("Revised.")])
    app, svc = make_app(server, root, provider)
    pid = seed(svc, "project", args("issue", None))

    async def go(client):
        status, body = await post(client, f"/api/proposals/{pid}/reject", {"session": "project", "reason": "No."})
        await wait_idle(svc)
        return status, body

    status, _ = with_client(app, go)
    assert status == 202
    sent = provider.calls[0]["messages"]
    assert [m for m in sent if m["role"] == "system" and "Proposal" in (m["content"] or "")] == []
    text = "\n".join(m["content"] or "" for m in sent)
    assert text.count(f"Proposal {pid} rejected: No.") == 1
    assert sent[-1] == {"role": "user", "content": f"Proposal {pid} rejected: No."}
