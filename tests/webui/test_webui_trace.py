"""Planner sessions rendered to the trace (change-3da86f31 FR-05; prompt-3da86f31 T12 to T14, T15 first part).

No network and no model: chat_support.StubProvider. In the fixture project
ccccccc3 is closed, aaaaaaa1 is open (fixture_project.py).
"""

from __future__ import annotations

import asyncio
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from chat_support import CONFIG, StubProvider, factory_for
from test_webui_c2_remediation import BUSY_JS, CHAT_JS, DOM_JS, NODE, SETTINGS_JS
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import proposals, reviews
from manifest import load_manifest, locate_manifest
from services import audits, trace

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
POST_HEADERS = headers(**{"X-AIGO-Token": TOKEN, "Origin": f"http://{HOST_HEADER}"})
OPEN, CLOSED = "aaaaaaa1", "ccccccc3"
ITEM, LINKED = f"item-{CLOSED}", "new-0000a0a1"
TRACE = "ai/workspace/trace"
GOVERNANCE = f"""```yaml
issue_info:
  id: "issue-{CLOSED}"
  status: "nonsense"
```"""
NASTY = f"# Not a heading\n\n[link](nowhere.md)\n\n`````\ninner\n`````\n\n---\n## Version History\n\n{GOVERNANCE}\n\r\n</details>"


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    return r


@pytest.fixture
def served(server, root):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(StubProvider())
    svc.window_query = lambda m, u: None
    published = []
    original = svc.publish

    def publish(kind, data):
        published.append((kind, data))
        original(kind, data)
    svc.publish = publish
    return app, svc, root, published


def say(store, sid: str, role: str, content: str, **more) -> dict:
    return store.append(sid, {"type": "message", "role": role, "content": content, **more})


def seed(store, sid: str, uuid: str | None = None) -> None:
    store.create(sid)
    if uuid and not sid.startswith("item-"):
        store.update(sid, {"uuid": uuid})
    say(store, sid, "user", f"question in {sid}")
    say(store, sid, "assistant", f"answer in {sid}")


def document(**new) -> dict:
    return {"op": "create", "uuid": CLOSED, "doc": "issue", "fields": {"title": "Proposed `title`"},
            "groups": {"analysis": {"root_cause": "# cause"}}, "summary": "A summary", **new}


def seed_full(store, sid: str) -> None:
    store.create(sid, title="Item `x` [y](z) | # w")
    say(store, sid, "user", NASTY)
    say(store, sid, "assistant", "I read it.", reasoning="REASONING-TEXT", stats={"tokens_per_s": 77.25},
        tool_calls=[{"id": "call-1", "name": "read_document", "arguments": '{"path": "ai/task.md"}'}])
    store.append(sid, {"type": "message", "role": "tool", "tool_call_id": "call-1", "name": "read_document",
                       "content": "TOOL-RESULT"})
    gone = say(store, sid, "user", "DELETED-TEXT")
    store.delete(sid, [gone["id"]])
    store.append(sid, {"type": "error", "text": "The provider did not answer"})
    accepted = proposals.record(store, sid, document())
    proposals.decide(store, sid, accepted, "accepted", path=f"ai/workspace/issues/issue-{CLOSED}-x.md")
    rejected = proposals.record(store, sid, document(doc="change", summary="Another"))
    proposals.decide(store, sid, rejected, "rejected", reason="Too *broad*")
    proposals.record(store, sid, document(doc="prompt", summary="First"))
    last = proposals.record(store, sid, document(doc="prompt", summary="Second"))
    proposals.decide(store, sid, last, "rejected", reason="no")
    commit = proposals.record(store, sid, {"kind": "commit", "paths": ["a.md"], "message": "docs: a"})
    proposals.decide(store, sid, commit, "accepted", hash="0123456789abcdef")
    store.append(sid, {"type": "review", "id": "e-0", "review": {
        "id": "r-1", "uuid": CLOSED, "stage": "prompt", "documents": [], "findings": [], "state": "open"}})
    store.append(sid, {"type": "assessment", "id": "e-1", "review": "r-1", "recommendation": "approve",
                       "assessment": "Looks complete"})
    reviews.record_approval(store, sid, "r-1", "approved", f"approved and committed: {CLOSED} prompt", None)
    store.append(sid, {"type": "novel`\n# x", "payload": "UNKNOWN-PAYLOAD"})


def session_file(root: Path, sid: str) -> Path:
    return root / "ai" / "chat" / "sessions" / f"{sid}.jsonl"


def render(svc, **body) -> dict:
    return asyncio.run(svc.render_sessions(body))


def structure(text: str) -> list[str]:
    """The lines outside fenced blocks (CommonMark: a fence closes with at least as many backticks)."""
    out, fence = [], None
    for line in text.split("\n"):
        m = re.match(r"^ {0,3}(`{3,})([^`]*)$", line)
        if fence is None and m:
            fence = len(m[1])
        elif fence is not None and m and len(m[1]) >= fence and not m[2].strip():
            fence = None
        elif fence is None:
            out.append(line)
    assert fence is None, "an open fence at the end"
    return out


# --- T12: content ---

def test_t12_two_sessions_of_one_item(served):
    _, svc, root, published = served
    seed_full(svc.store, ITEM)
    seed(svc.store, LINKED, CLOSED)
    created = svc.store.get(ITEM)["created"]
    got = render(svc, all=True)
    assert got["refused"] == [] and {r["session"]: r["path"] for r in got["rendered"]} == {
        ITEM: f"{TRACE}/session-{CLOSED}.md", LINKED: f"{TRACE}/session-{CLOSED}.2.md"}
    assert published == [("state", {"areas": ["chat", "workspace"]})]
    assert svc.store.entries() == [] and not session_file(root, ITEM).exists() and not session_file(root, LINKED).exists()

    text = (root / TRACE / f"session-{CLOSED}.md").read_text(encoding="utf-8")
    for absent in ("REASONING-TEXT", "TOOL-RESULT", "DELETED-TEXT", "77.25", "UNKNOWN-PAYLOAD"):
        assert absent not in text, absent
    lines = structure(text)
    today = datetime.date.today()
    title = r"Item \`x\` \[y\](z) \| \# w"
    assert lines[:3] == [f"# Planner session {title}", "", f"Created: {today.year} {today:%B} {today.day}"]
    headings = [ln for ln in lines if ln.startswith("#")]
    stamp = r", \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d\Z"
    assert headings[1:4] == ["## Table of Contents", "## 1.0 Session", "## 2.0 Conversation"]
    assert headings[-1] == "## Version History"
    events = headings[4:-1]
    assert [re.sub(stamp, "", h) for h in events] == [
        f"### 2.{n} {who}" for n, who in enumerate(
            ["Operator", "Planner", "Planner", "Planner", "Planner", "Planner", "Planner", "Planner", "Operator"], 1)]
    assert "- [2.0 Conversation](#20-conversation)" in lines
    assert lines.count("[Return to Table of Contents](#table-of-contents)") == 2
    for row in (f"| Session | {ITEM} |", f"| Work item | {CLOSED} |", f"| Title | {title} |",
                f"| Created | {created} |", "| Messages | 2 |", f"| Rendered on | {today.isoformat()} |"):
        assert row in lines, row
    assert trace.LEFT_OUT in lines
    assert lines[-2].startswith("Copyright") and lines[-1] == ""
    # quoted and structured content
    assert NASTY.replace("\r\n", "\n") in text and '{"path": "ai/task.md"}' in text and "The provider did not answer" in text
    assert "Tool call: `read_document`" in lines
    assert f"Proposal: document, issue (create) of {CLOSED}" in lines
    assert f"Outcome: accepted, `ai/workspace/issues/issue-{CLOSED}-x.md`" in lines
    assert "title: Proposed `title`" in text and "root_cause: '# cause'" in text and "A summary" in text
    assert lines.count("Outcome: rejected") == 2 and "Too *broad*" in text
    assert lines.count("Outcome: superseded") == 1
    assert "Outcome: accepted, commit `0123456789abcdef`" in lines and "docs: a" in text
    assert f"Review: stage prompt of {CLOSED}" in lines and "Assessment: approve" in lines
    assert "Looks complete" in text and "Approval: approved" in lines and f"approved and committed: {CLOSED} prompt" in text
    assert [ln for ln in lines if ln.startswith("Event of type `novel' # x`, ")]


@pytest.mark.parametrize("content, fence", [("plain", 3), ("a ``` b", 4), ("``````", 7), ("`", 3), ("```\n```````` x", 9)])
def test_t12_the_fence_is_longer_than_every_run(content, fence):
    out = trace._fenced(content)
    assert out[0] == "`" * fence + "text" and out[-2] == "`" * fence
    assert structure("\n".join(["before", *out, "after"])) == ["before", "", "after"]


def checker(name: str, root: Path) -> str:
    done = subprocess.run([sys.executable, str(REPO / "ai/engine/src" / name), str(root / "ai/workspace")],
                          cwd=root, capture_output=True, text=True, timeout=120)
    return re.sub(r"\d\d:\d\d:\d\d", "", done.stdout + done.stderr)


def test_t12_the_checkers_do_not_read_the_file(served):
    _, svc, root, _ = served
    (root / TRACE).mkdir(parents=True)
    before = [checker(n, root) for n in ("linter.py", "protocol_checker.py")]
    seed_full(svc.store, ITEM)
    seed(svc.store, LINKED, CLOSED)
    assert len(render(svc, all=True)["rendered"]) == 2
    assert [checker(n, root) for n in ("linter.py", "protocol_checker.py")] == before
    # the comparison is not empty: the same text under a governance name is read
    text = (root / TRACE / f"session-{CLOSED}.md").read_text(encoding="utf-8")
    (root / "ai/workspace/issues" / f"issue-{CLOSED}-copy.md").write_text(text, encoding="utf-8")
    assert checker("linter.py", root) != before[0]


def test_t12_archived_session_unpaired_surrogate_and_broken_line(served):
    _, svc, root, _ = served
    seed(svc.store, LINKED, CLOSED)
    with open(session_file(root, LINKED), "ab") as f:
        f.write(b'{"type": "message", "role": "user", "content": "odd \\ud800 text"}\n{"type": "mess\n')
    svc.store.update(LINKED, {"archived": True})
    got = render(svc, session=LINKED)
    assert got["refused"] == [] and got["rendered"] == [{"session": LINKED, "path": f"{TRACE}/session-{CLOSED}.md"}]
    text = (root / TRACE / f"session-{CLOSED}.md").read_text(encoding="utf-8")
    assert "odd \ufffd text" in text and "(an interrupted write), not rendered: 1." in text


# --- T13: refusals ---

def refused(svc, sid: str) -> str:
    got = render(svc, session=sid)
    assert got["rendered"] == [] and [r["session"] for r in got["refused"]] == [sid]
    return got["refused"][0]["reason"]


def test_t13_refusals(served):
    _, svc, root, published = served
    store = svc.store
    seed(store, "project")
    seed(store, "new-00000001")
    seed(store, "new-00000002", OPEN)
    seed(store, "new-00000003", "0dd0dd00")
    seed(store, "new-00000004", CLOSED)
    pid = proposals.record(store, "new-00000004", document())
    seed(store, "new-00000005", CLOSED)
    store.append("new-00000005", {"type": "review", "id": "e-9", "review": {
        "id": "r-9", "uuid": CLOSED, "stage": "prompt", "documents": [], "findings": [], "state": "open"}})
    seed(store, "new-00000006", CLOSED)
    files = {p.name: p.read_bytes() for p in session_file(root, "x").parent.iterdir()}
    assert refused(svc, "project") == "The Project session cannot be archived or deleted"
    assert refused(svc, "new-00000001") == "The session is not linked to a work item"
    assert refused(svc, "new-00000002") == f"The session belongs to the open work item {OPEN}"
    assert refused(svc, "new-00000003") == "work item 0dd0dd00: not found"
    assert refused(svc, "new-00000004") == f"Decide or reject the pending proposal {pid} first"
    assert refused(svc, "new-00000005") == "Approve or close the open review r-9 first"
    assert refused(svc, "new-0000ffff") == "session new-0000ffff: not found"
    for busy in (svc.running, svc._acting):
        busy.update({"new-00000006": object()}) if isinstance(busy, dict) else busy.add("new-00000006")
        assert refused(svc, "new-00000006") == "A reply of this session is running"
        busy.pop("new-00000006") if isinstance(busy, dict) else busy.discard("new-00000006")
    assert {p.name: p.read_bytes() for p in session_file(root, "x").parent.iterdir()} == files
    assert published == [] and not (root / TRACE).exists()


def test_t13_all_with_one_refusal(served):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    seed(svc.store, "new-00000002", CLOSED)
    seed(svc.store, "new-00000003", CLOSED)
    seed(svc.store, "new-00000004", OPEN)       # not considered
    seed(svc.store, "new-00000005")             # not considered
    pid = proposals.record(svc.store, "new-00000002", document())
    got = render(svc, all=True)
    assert [r["session"] for r in got["rendered"]] == [ITEM, "new-00000003"]
    assert got["refused"] == [{"session": "new-00000002",
                               "reason": f"Decide or reject the pending proposal {pid} first"}]
    assert sorted(e["id"] for e in svc.store.entries()) == ["new-00000002", "new-00000004", "new-00000005"]


# --- T14: order and file names ---

def kept(svc, root: Path, sid: str, before: bytes) -> None:
    assert session_file(root, sid).read_bytes() == before and svc.store.get(sid) is not None


def test_t14_write_fails(served, monkeypatch):
    _, svc, root, published = served
    seed(svc.store, ITEM)
    before = session_file(root, ITEM).read_bytes()

    def fail(path, data, check=None):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(trace, "write_atomic", fail)
    assert refused(svc, ITEM) == (f"{TRACE}/session-{CLOSED}.md could not be written: No space left on device; "
                                  f"the session is kept")
    kept(svc, root, ITEM, before)
    assert published == [] and ITEM not in svc._acting


def test_t14_read_back_differs(served, monkeypatch):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    before = session_file(root, ITEM).read_bytes()
    monkeypatch.setattr(trace, "write_atomic", lambda path, data, check=None: Path(path).write_bytes(data[:-1]))
    assert "differs from the rendered text" in refused(svc, ITEM)
    kept(svc, root, ITEM, before)


def test_t14_an_event_of_a_wrong_shape_keeps_the_session(served, monkeypatch):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    before = session_file(root, ITEM).read_bytes()
    monkeypatch.setattr(trace, "_event", lambda e: 1 / 0)
    assert "could not be rendered (ZeroDivisionError" in refused(svc, ITEM)
    kept(svc, root, ITEM, before)


def test_t14_no_event_is_appended_in_between(served, monkeypatch):
    """The store's lock is held from the reading of the events to the removal of the session."""
    import threading
    _, svc, _, _ = served
    seed(svc.store, ITEM)
    original, free = trace.write_atomic, []

    def slow(path, data, check=None):
        def probe():
            got = svc.store._lock.acquire(timeout=0.2)
            free.append(got)
            if got:
                svc.store._lock.release()
        t = threading.Thread(target=probe)
        t.start()
        t.join()
        original(path, data)
    monkeypatch.setattr(trace, "write_atomic", slow)
    assert render(svc, session=ITEM)["refused"] == []
    assert free == [False]


def test_t14_interrupted_then_repeated(served):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    entry = svc.store.get(ITEM)
    # the interruption: the file is written, the session is not removed
    trace.write(root, MANIFEST, entry, svc.store.visible(ITEM)[0], day=datetime.date(2026, 1, 1))
    say(svc.store, ITEM, "user", "one more question")
    assert render(svc, session=ITEM)["rendered"][0]["path"] == f"{TRACE}/session-{CLOSED}.md"
    assert [p.name for p in (root / TRACE).iterdir()] == [f"session-{CLOSED}.md"]
    text = (root / TRACE / f"session-{CLOSED}.md").read_text(encoding="utf-8")
    assert "one more question" in text and "2026-01-01" not in text


def test_t14_a_later_session_of_the_same_id(served):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    svc.store.update(ITEM, {"created": "2026-01-01T10:00:00+00:00"})
    render(svc, session=ITEM)
    first = (root / TRACE / f"session-{CLOSED}.md").read_bytes()
    for number, day in ((2, 2), (3, 3)):
        seed(svc.store, ITEM)
        svc.store.update(ITEM, {"created": f"2026-01-0{day}T10:00:00+00:00"})
        assert render(svc, session=ITEM)["rendered"][0]["path"] == f"{TRACE}/session-{CLOSED}.{number}.md"
    assert (root / TRACE / f"session-{CLOSED}.md").read_bytes() == first


def test_t14_an_index_entry_without_its_file_does_not_replace_the_trace(served):
    """A crash between the removal of the file and of the index entry."""
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    trace.write(root, MANIFEST, svc.store.get(ITEM), svc.store.visible(ITEM)[0])
    before = (root / TRACE / f"session-{CLOSED}.md").read_bytes()
    session_file(root, ITEM).unlink()
    assert refused(svc, ITEM) == f"session {ITEM}: not found"
    assert (root / TRACE / f"session-{CLOSED}.md").read_bytes() == before


# --- T15: dispositions keep resolving ---

def test_t15_uuid_of(served):
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    seed(svc.store, LINKED, CLOSED)
    say(svc.store, LINKED, "user", "| Session | new-0000beef |")
    assert trace.uuid_of(root, LINKED) is None
    render(svc, all=True)
    assert trace.uuid_of(root, LINKED) == trace.uuid_of(root, ITEM) == CLOSED
    assert trace.uuid_of(root, "new-0000beef") is None and trace.uuid_of(root, "") is None
    (root / TRACE / "session-notes.md").write_text("| Session | new-0000beef |\n| Work item | notes |\n")
    (root / TRACE / "session-0000beef.md").write_text("| Session | new-0000beef |\n| Work item | ../x |\n")
    assert trace.uuid_of(root, "new-0000beef") is None


def test_t15_disposition_after_rendering(served):
    app, svc, root, _ = served
    from test_webui_audits import ENGINE_REL, ENGINE_REPORT
    (root / ENGINE_REL).parent.mkdir(parents=True, exist_ok=True)
    (root / ENGINE_REL).write_text(ENGINE_REPORT, encoding="utf-8")
    seed(svc.store, LINKED, CLOSED)
    audits.dispose(root, ENGINE_REL, "F-1", "issue", None, f"session:{LINKED}")

    async def go(client):
        async def shown():
            r = await client.get("/api/audits/report", params={"path": ENGINE_REL}, headers=headers())
            return (await r.json())["findings"][0]["disposition"]["uuid"]
        first = await shown()
        r = await client.post("/api/settings/trace", headers=POST_HEADERS, json={"session": LINKED})
        return first, r.status, await r.json(), await shown()
    before, status, body, after = with_client(app, go)
    assert (status, body) == (200, {"rendered": [{"session": LINKED, "path": f"{TRACE}/session-{CLOSED}.md"}],
                                    "refused": []})
    assert before == after == CLOSED


# --- routes ---

@pytest.mark.parametrize("body", [None, [], {}, {"session": LINKED, "all": True}, {"all": False}, {"all": 1},
                                  {"session": "../x"}, {"session": None}, {"session": LINKED, "x": 1}])
def test_trace_route_refuses_other_bodies(served, body):
    app, svc, _, _ = served
    seed(svc.store, LINKED, CLOSED)

    async def go(client):
        r = await client.post("/api/settings/trace", headers=POST_HEADERS, json=body)
        return r.status, await r.json()
    status, answer = with_client(app, go)
    assert status == 400 and set(answer) == {"error"} and svc.store.get(LINKED) is not None


def test_data_route(served):
    app, svc, root, _ = served
    seed(svc.store, ITEM)
    seed(svc.store, "new-00000002", OPEN)
    seed(svc.store, "new-00000003", CLOSED)
    svc.store.update("new-00000003", {"archived": True})
    folder = session_file(root, "x").parent
    (folder.parent / "profiles.yaml").write_text("profiles: {}\n")
    (folder / "stray.jsonl").write_text("{}\n")
    (folder / "sub.jsonl").mkdir()
    os.symlink(root / "ai" / "config.yaml", folder / "new-0000feed.jsonl")
    (folder / "new-00000002.jsonl.bak").write_text("x")

    async def go(client):
        r = await client.get("/api/settings/data", headers=headers())
        return r.status, await r.json()
    status, body = with_client(app, go)
    assert status == 200 and set(body) == {"files"}
    rows = {r["path"].rsplit("/", 1)[1]: r for r in body["files"]}
    assert list(rows) == ["profiles.yaml", f"{ITEM}.jsonl", "new-00000002.jsonl", "new-00000003.jsonl", "stray.jsonl"]
    assert rows["profiles.yaml"]["path"] == "ai/chat/profiles.yaml" and rows["profiles.yaml"]["session"] is None
    assert rows["profiles.yaml"]["reason"] is None and not rows["profiles.yaml"]["can_render"]
    item = rows[f"{ITEM}.jsonl"]
    entry = svc.store.get(ITEM)
    assert item == {"path": f"ai/chat/sessions/{ITEM}.jsonl", "size": session_file(root, ITEM).stat().st_size,
                    "last_use": entry["last_use"], "session": ITEM, "title": entry["title"], "archived": False,
                    "item": {"uuid": CLOSED, "state": "closed"}, "can_render": True, "reason": None}
    open_row = rows["new-00000002.jsonl"]
    assert open_row["item"] == {"uuid": OPEN, "state": "open"} and open_row["can_render"] is False
    assert open_row["reason"] == f"The session belongs to the open work item {OPEN}"
    assert rows["new-00000003.jsonl"]["archived"] and rows["new-00000003.jsonl"]["can_render"]
    assert rows["stray.jsonl"]["reason"] == "The session is not in the session list"


def test_data_without_a_chat_folder(served):
    _, svc, _, _ = served
    assert svc.stored_data() == []


@pytest.mark.parametrize("method, path", [("get", "/api/settings/data"), ("post", "/api/settings/trace")])
def test_t11_routes_are_protected(served, method, path):
    async def go(client):
        out = [(await getattr(client, method)(path, headers=headers(cookie=None))).status]
        if method == "post":
            for left_out in ("X-AIGO-Token", "Origin"):
                sent = {k: v for k, v in POST_HEADERS.items() if k != left_out}
                out.append((await client.post(path, headers=sent, json={"all": True})).status)
        return out
    assert set(with_client(served[0], go)) <= {401, 403}


# --- the chat region: a rendered session that is shown ---

HARNESS = r"""
import './dom.mjs';
import { initChat } from './chat.js';
const handlers = {}, loaded = [];
let gone = false, message = 'session item-ccccccc3: not found';
async function get(path) {
  if (path.startsWith('/api/chat/models')) return { providers: [], planner: null };
  if (path.startsWith('/api/chat/profiles')) return { profiles: [], default: null };
  if (path.startsWith('/api/chat/context')) return { estimate: 0, window: 1 };
  const one = path.match(/^\/api\/chat\/sessions\/([^/?]+)$/);
  if (one) {
    loaded.push(one[1]);
    if (gone && one[1] !== 'project') throw new Error(message);
    return { session: { id: one[1], title: one[1] }, events: [], reply: null, status: null };
  }
  return { sessions: [] };
}
const tick = ms => new Promise(r => setTimeout(r, ms));
const element = new El('div');
const chat = initChat({ element, region: new El('div'), get, post: async () => ({}),
                        on(t, f) { (handlers[t] ||= []).push(f); }, show() {} });
await tick(50);
const state = async () => { for (const f of handlers.state) f({ areas: ['chat', 'workspace'] }); await tick(400); };
const out = {};
await chat.openItem('item-ccccccc3'); await tick(50);
gone = true; loaded.length = 0;
await state();
out.rendered = [...loaded];
gone = false; await chat.openItem('item-ccccccc3'); await tick(50);
gone = true; message = '500 Internal Server Error'; loaded.length = 0;
await state();
out.other = [...loaded]; out.text = element.textContent.includes('could not be loaded: 500');
console.log(JSON.stringify(out));
process.exit(0);
"""


@pytest.mark.skipif(NODE is None, reason="node not available")
def test_chat_shows_the_project_session_after_rendering(tmp_path):
    chat = CHAT_JS.read_text().replace("from '/static/chat-settings.js'", "from './chat-settings.js'")
    chat = chat.replace("from '/static/busy.js'", "from './busy.js'")
    for name, text in {"chat.js": "import './dom.mjs';\n" + chat, "dom.mjs": DOM_JS, "busy.js": BUSY_JS,
                       "chat-settings.js": SETTINGS_JS, "package.json": '{"type": "module"}', "run.mjs": HARNESS}.items():
        (tmp_path / name).write_text(text)
    done = subprocess.run([NODE, str(tmp_path / "run.mjs")], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["rendered"] == [ITEM, "project"]
    assert out["other"] == [ITEM] and out["text"] is True
