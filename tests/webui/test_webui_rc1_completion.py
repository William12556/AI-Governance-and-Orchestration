"""Services and routes of the RC1 completion (change-3a3db5d6; prompt-3a3db5d6 G1 to G6 and G12).

G1, G2   FR-01  the project summary: text, storage, request to the planner
G3, G4   FR-02  the activity list: its table, texts and refusals
G5       FR-03  the bound models and their load state
G6       FR-04  the entries of Waiting for you
G12      FR-06  the related documents of a work item and their text
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import subprocess
import time
from pathlib import Path

import pytest

from chat_support import CONFIG, PLANNER_MODEL, StubAdmin, StubProvider, text_reply
from proposal_support import MANIFEST, args
from test_webui_audits import ENGINE_REL, ENGINE_REPORT, T08_REL, T08_REPORT
from test_webui_commit_first import make_app, post_headers, wait_idle
from webui_support import REPO, headers, with_client

import fixture_project as fx
import engine_control
from chat import context, omlx_admin, proposals, sessions
from services import activity
from services import audits as audits_service
from services import documents as documents_service
from services import git as git_service
from services import items as items_service
from services import status as status_service

A, B, C = fx.A, fx.B, fx.C


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """The fixture project with a planner binding on a provider nothing answers."""
    root = fx.build(tmp_path / "proj", MANIFEST)
    fx.write(root, "ai/config.yaml", CONFIG)
    fx.git(root, "config", "user.name", "Fixture")
    fx.git(root, "config", "user.email", "fixture@example.invalid")
    fx.git(root, "add", "-A")
    fx.git(root, "commit", "-q", "-m", "config")
    return root


async def post(client, path: str, body=None):
    r = await client.post(path, json=body or {}, headers=post_headers())
    return r.status, await r.json()


async def get(client, path: str):
    r = await client.get(path, headers=headers())
    return r.status, await r.json()


def summarised(server, root: Path, provider=None) -> dict:
    """The answer of one POST /api/chat/summary."""
    async def go(client):
        status, body = await post(client, "/api/chat/summary")
        assert status == 200, body
        return body
    return with_client(make_app(server, root, provider)[0], go)


# --- G1 (FR-01): the text, the storage and the refusal ---

class Refusing(StubProvider):
    """A provider any use of which is an error: the summary asks none."""

    def __getattribute__(self, name):
        if name in ("client", "stream", "live_context_window"):
            raise AssertionError(f"the provider was asked: {name}")
        return super().__getattribute__(name)


def test_g1_summary_of_the_fixture_project(server, root):
    provider = StubProvider()
    provider.__class__ = Refusing
    body = summarised(server, root, provider)
    assert body["event"]["type"] == "summary" and body["event"]["time"]
    assert body["event"]["text"].split("\n") == [
        "Project summary (computed by the GUI from the project files; no model call)", "",
        "Open work items: 2 (issue 0, change 1, prompt 0, implement 1, accept 0, complete 0)",
        f"{A} Alpha title: change, next: You: approve change",
        f"{B} Beta title: implement, next: Engine: run the loop", "",
        "Waiting for you: 2", f"Approve change of {A} Alpha title", f"Ready to run: {B} Beta title", "",
        "Engine: idle", "Git: branch main, 0 changed, no upstream"]
    # stored in the Project session, created with the defaults, and no message
    assert body["session"]["id"] == "project" and body["session"]["messages"] == 0
    assert body["session"]["profile"] and body["session"]["model"] == {"provider": "local", "model": PLANNER_MODEL}
    stored, _ = sessions.SessionStore(root).read_events("project")
    assert [(e["type"], e["text"]) for e in stored] == [("summary", body["event"]["text"])]


def test_g1_empty_project_without_git_and_without_a_planner(server, tmp_path):
    root = tmp_path / "empty"
    (root / "ai" / "workspace").mkdir(parents=True)
    (root / "ai" / "governance").symlink_to(fx.REPO / "ai" / "governance")
    body = summarised(server, root)
    lines = body["event"]["text"].split("\n")
    assert lines[2].startswith("Open work items: 0 (") and "Waiting for you: 0" in lines
    assert lines[-1] == "Git: not a git repository" and body["session"]["model"] is None


def test_g1_long_lists_and_long_or_odd_titles(server, root):
    for n in range(25):
        fx.write(root, f"ai/workspace/issues/issue-0000{n:04x}-x.md", fx.doc("issue_info", title="T" * 300, status="open"))
    fx.write(root, "ai/workspace/issues/issue-00000000-x.md", fx.doc("issue_info", title="one\\ntwo\\u2028three", status="open"))
    lines = summarised(server, root)["event"]["text"].split("\n")
    at = next(i for i, ln in enumerate(lines) if ln.startswith("Open work items: 27 "))
    assert lines[at + 21] == "… and 7 more" and lines[at + 22] == ""  # 20 lines, then the rest as a number
    assert max(map(len, lines)) == 200 and lines[at + 20].endswith("…")
    assert all(ln == status_service.one_line(ln) for ln in lines)


def test_g1_25_open_items_give_five_more(server, root):
    for n in range(23):  # and the two of the fixture
        fx.write(root, f"ai/workspace/issues/issue-0000{n:04x}-x.md", fx.doc("issue_info", title="T", status="open"))
    assert "… and 5 more" in summarised(server, root)["event"]["text"].split("\n")


def test_g1_item_without_a_title():
    dash = {"engine": {"status": "blocked", "task_ref": "prompt-x"}, "waiting": [], "pipeline": [],
            "git": {"repository": False, "changed": 0, "unpushed": None, "error": "fatal: detected dubious ownership"}}
    item = {"uuid": A, "title": "", "closed": False, "current_stage": None, "last_activity": None,
            "next_action": {"who": "", "what": "Complete"}}

    class Hub:
        generation = 0
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(status_service.items_service, "cached_items", lambda *a: {"items": [item]})
        mp.setattr(status_service, "cached_dashboard", lambda *a: dash)
        lines = status_service.project_summary("/nowhere", Hub(), lambda: MANIFEST).split("\n")
    assert f"{A}: complete, next: Complete" in lines
    assert "Engine: blocked (prompt-x)" in lines and lines[-1] == "Git: unavailable"


def test_g1_refused_while_the_project_session_is_busy(server, root):
    async def go(client):
        gate = provider.gate = asyncio.Event()
        status, _ = await post(client, "/api/chat/sessions/project/messages", {"content": "hello"})
        assert status == 202
        before = (root / "ai/chat/sessions/project.jsonl").read_bytes()
        refused = await post(client, "/api/chat/summary")
        assert (root / "ai/chat/sessions/project.jsonl").read_bytes() == before
        gate.set()
        await wait_idle(svc)
        svc._acting.add("project")  # a message action
        acting = await post(client, "/api/chat/summary")
        svc._acting.clear()
        return refused, acting, await post(client, "/api/chat/summary")

    provider = StubProvider([text_reply("hi")])
    app, svc = make_app(server, root, provider)
    refused, acting, done = with_client(app, go)
    assert refused == acting == (409, {"error": "session project: a reply is running"})
    assert done[0] == 200 and done[1]["session"]["messages"] == 2


# --- G2 (FR-01): the request to the planner ---

def user(text: str, n: int) -> dict:
    return {"type": "message", "role": "user", "content": text, "time": f"2026-12-22T10:00:{n:02d}+00:00"}


def summary(text: str, n: int) -> dict:
    return {"type": "summary", "text": text, "time": f"2026-12-22T10:00:{n:02d}+00:00"}


DECISION = {"type": "decision", "proposal": "p-1", "state": "accepted", "path": "x.md", "time": "2026-12-22T10:00:03+00:00"}
REPLY = {"type": "message", "role": "assistant", "content": "ok", "time": "2026-12-22T10:00:02+00:00"}
LINE = "Proposal p-1 accepted: x.md"


@pytest.mark.parametrize("events, sent", [
    ([summary("S1", 1), summary("S2", 2), user("go", 3)], ["S2\n\ngo"]),
    ([DECISION, summary("S1", 4), user("go", 5)], [f"{LINE}\nS1\n\ngo"]),
    ([summary("S1", 1), DECISION, user("go", 5)], [f"{LINE}\nS1\n\ngo"]),
    ([user("go", 1), REPLY, summary("S1", 4)], ["go", "ok"]),       # after a summary only: nothing is sent
    ([user("go", 5), summary("S1", 4)], ["go"]),                     # not put before a message it follows
    ([user("a", 1), REPLY, summary("S1", 4), user("b", 5), REPLY, user("c", 6)], ["a", "ok", "S1\n\nb", "ok", "c"]),
])
def test_g2_the_summary_travels_with_the_next_operator_message(events, sent):
    messages = context.build("system", "block", events, 32768)["messages"]
    assert [m["content"] for m in messages[:2]] == ["system", "block"]
    assert [m["content"] for m in messages[2:]] == sent
    assert [m["role"] for m in messages[2:]] == [e["role"] for e in events if e["type"] == "message"]


def test_g2_the_request_and_an_index_rebuild(server, root):
    async def go(client):
        for _ in range(2):
            assert (await post(client, "/api/chat/summary"))[0] == 200
        assert provider.calls == []
        await post(client, "/api/chat/sessions/project/messages", {"content": "what next?"})
        await wait_idle(svc)
        before = svc.store.get("project")
        (root / "ai/chat/sessions/index.json").unlink()
        return before, svc.store.get("project"), (await get(client, "/api/chat/sessions/project"))[1]

    provider = StubProvider([text_reply("start B")])
    app, svc = make_app(server, root, provider)
    before, rebuilt, view = with_client(app, go)
    roles = [m["role"] for m in provider.calls[0]["messages"]]
    assert roles == ["system", "system", "user"]  # no additional message
    text = provider.calls[0]["messages"][-1]["content"]
    assert text.startswith(status_service.SUMMARY_HEAD) and text.endswith("\n\nwhat next?")
    assert text.count(status_service.SUMMARY_HEAD) == 1
    assert before["messages"] == rebuilt["messages"] == 2
    assert [e["type"] for e in view["events"]] == ["summary", "summary", "message", "message"]
    stored = [json.loads(ln) for ln in (root / "ai/chat/sessions/project.jsonl").read_text().splitlines()]
    assert next(e for e in stored if e["type"] == "message")["content"] == "what next?"  # the file is as typed


# --- G3 (FR-02): the table of the POST routes ---

def test_g3_every_post_route_has_an_entry(server, root):
    app, _ = make_app(server, root)
    routes = {r.resource.canonical for r in app.router.routes() if r.method == "POST"}
    for resource in app.router.resources():  # the plugins' sub-applications
        if hasattr(resource, "_app"):
            routes |= {r.resource.canonical for r in resource._app.router.routes() if r.method == "POST"}
    assert "/api/git/commit" in routes and "/api/docs/{uuid}/{kind}" in routes
    assert routes == set(activity.TABLE)
    assert all(fn is None or callable(fn) for fn in activity.TABLE.values())
    unrecorded = {path for path, fn in activity.TABLE.items() if fn is None}
    assert unrecorded == {"/api/chat/sessions", "/api/chat/sessions/{id}/messages", "/api/chat/sessions/{id}/settings",
                          "/api/chat/sessions/{id}/delete", "/api/chat/sessions/{id}/edit",
                          "/api/chat/sessions/{id}/regenerate", "/api/reviews/commit-first", "/api/git/fetch",
                          "/api/tasks/ask", "/api/audits/task", "/api/audits/ask"}


# --- G4 (FR-02): the texts, the refusals and the limits ---

KEY = "sk-dummy-0123456789abcdef"
FREE = f"first line\nsecond {KEY} " + "x" * 500
FREE_LINE = f"one line {KEY} " + "x" * 200


@pytest.fixture
def busy_root(root: Path, tmp_path: Path) -> Path:
    """root with the engine and core folders, two audit reports, a test target and a bare remote."""
    for name in ("engine", "core"):
        os.symlink(REPO / "ai" / name, root / "ai" / name)
    fx.write(root, ENGINE_REL, ENGINE_REPORT)
    fx.write(root, T08_REL, T08_REPORT)
    fx.write(root, "slow.py", "import time\ntime.sleep(30)\n")
    fx.write(root, "ai/config.yaml", CONFIG.replace("webui:\n", """webui:
  test_targets:
    - {name: slow, run: "{python} slow.py", collect: "{python} -c 0", levels: [full suite]}
""") + "roles:\n  worker: {provider: local, model: m-0}\n  reviewer: {provider: local, model: m-0}\n")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(tmp_path / "remote.git")], check=True)
    fx.git(root, "remote", "add", "origin", str(tmp_path / "remote.git"))
    fx.git(root, "config", "commit.gpgsign", "false")
    fx.git(root, "add", "-A")
    fx.git(root, "commit", "-q", "-m", "more")
    fx.git(root, "push", "-q", "-u", "origin", "main")
    return root


def propose(svc, root: Path, sid: str, kind: str, uuid: str | None) -> str:
    proposal, problems = proposals.validate(root, MANIFEST, args(kind, uuid))
    assert problems == [], problems
    return proposals.record(svc.store, sid, proposal)


def test_g4_one_request_per_recorded_action(server, busy_root, monkeypatch):
    root = busy_root
    app, svc = make_app(server, root, StubProvider([text_reply("ok")] * 9))
    got: dict[str, str | None] = {}
    texts: list[str] = []

    async def go(client):
        async def act(path, body=None, expect=200):
            """The new activity texts of one request."""
            sub = app[server.HUB_KEY].subscribe()
            status, answer = await post(client, path, body)
            app[server.HUB_KEY].unsubscribe(sub)
            assert status == expect, (path, answer)
            await wait_idle(svc)
            entries = (await get(client, "/api/dashboard/activity"))[1]["activity"]
            seen = [sub.queue.get_nowait() for _ in range(sub.queue.qsize())]
            events = [e for e in seen if e.startswith("event: activity")]
            new = [e["text"] for e in entries[:len(events)]]
            assert events in ([], ["event: activity\ndata: {}\n\n"]), events  # without content
            texts.extend(new)
            got[path] = new[0] if new else None
            return answer

        assert (await get(client, "/api/dashboard/activity"))[1] == {"activity": []}
        # proposals, direct edit, review and approval
        svc.store.create("project")
        pid = propose(svc, root, "project", "issue", None)
        edited = await act(f"/api/proposals/{pid}/edit", {"session": "project",
                             "fields": {**args("issue", None)["fields"], "title": "Export stops"}})
        new = edited["proposal"]["id"]
        assert got.popitem()[1] == f"Proposal {pid} edited: now {new}"
        accepted = await act(f"/api/proposals/{new}/accept", {"session": "project"})
        assert got.popitem()[1] == f"Proposal {new} accepted: {accepted['path']}"
        pid = propose(svc, root, "project", "issue", None)
        await act(f"/api/proposals/{pid}/reject", {"session": "project", "reason": FREE_LINE}, 202)
        assert got.popitem()[1] == f"Proposal {pid} rejected"
        uuid, issue = accepted["uuid"], accepted["path"]
        await act(f"/api/docs/{uuid}/issue", {"path": issue, "group": "behavior",
                                              "value": f"expected: All rows\nactual: {FREE_LINE}\n"})
        assert got.popitem()[1] == f"Document edited: {issue}"
        # git
        commit = await act("/api/git/commit", {"paths": [issue], "message": FREE})
        assert got.popitem()[1] == f"Git: commit {commit['hash'][:7]}, 1 file(s)"
        await act("/api/git/push")
        assert got.popitem()[1] == "Git: pushed"
        await act("/api/git/fetch")
        assert got.popitem()[1] is None
        for fn, path, answer, text in [
                ("push", "push", {"rejected": True, "message": KEY}, "Git: push rejected by the remote"),
                ("pull_rebase", "pull-rebase", {"ok": True}, "Git: pulled (rebase)"),
                ("pull_rebase", "pull-rebase", {"ok": False, "message": KEY, "rebase": {}}, "Git: pull stopped in a rebase"),
                ("rebase_continue", "rebase-continue", {"ok": True}, "Git: rebase finished"),
                ("rebase_continue", "rebase-continue", {"ok": False, "message": KEY}, "Git: rebase stopped again"),
                ("rebase_abort", "rebase-abort", None, "Git: rebase aborted")]:
            monkeypatch.setattr(git_service, fn, lambda root, answer=answer: answer)
            await act(f"/api/git/{path}")
            assert got.popitem()[1] == text
        # chat: settings of the project, models, sessions, summary
        await act("/api/chat/profiles", {"action": "add", "name": "secret plan", "prompt": FREE})
        assert got.popitem()[1] == "Planner profile: add"

        async def listed(key):
            return tuple(key.split("/", 1))

        async def loaded(key, action):
            return {"state": {"load": "loaded", "unload": "unloading"}[action], "error": None}
        monkeypatch.setattr(svc, "_listed", listed)
        monkeypatch.setattr(svc, "load_model", loaded)
        for path, body, text in [
                ("roles", {"role": "worker", "model": "local/m-1"}, "Engine worker model set: local/m-1"),
                ("planner-default", {"model": "local/m-2"}, "Default planner model set: local/m-2"),
                ("context-window", {"model": "local/m-1", "window": 4096}, "Context window of local/m-1: 4096"),
                ("context-window", {"model": "local/m-1", "window": None}, "Context window of local/m-1: entry removed"),
                ("model/load", {"model": "local/m-1"}, "Model loaded: local/m-1"),
                ("model/unload", {"model": "local/m-1"}, "Model unloading: local/m-1"),
                ("sessions", {"kind": "new"}, None),
                ("sessions/project/messages", {"content": FREE}, None),
                ("summary", {}, "Project summary posted")]:
            await act(f"/api/chat/{path}", body, 202 if path.endswith("messages") else
                      201 if path == "sessions" else 200)
            assert got.popitem()[1] == text
        sid = next(e["id"] for e in svc.store.entries() if e["id"] != "project")
        for path, body, text in [("archive", {"archived": True}, f"Session {sid} archived"),
                                 ("archive", {"archived": False}, f"Session {sid} restored"),
                                 ("archive", {"archived": True}, f"Session {sid} archived"),
                                 ("remove", {}, f"Session {sid} deleted permanently")]:
            await act(f"/api/chat/sessions/{sid}/{path}", body)
            assert got.popitem()[1] == text
        # settings
        now = (await get(client, "/api/settings/"))[1]
        body = {"revision": now["revision"], "values": now["values"]}
        await act("/api/settings/", body)
        assert got.popitem()[1] is None  # nothing differed, nothing was saved
        monkeypatch.setattr(svc, "save_settings", lambda body: asyncio.sleep(0, {"saved": True, "values": {"x": KEY}}))
        await act("/api/settings/", body)
        assert got.popitem()[1] == "Settings saved"
        for rendered, text in [([], None), ([{"id": "s", "path": "ai/workspace/trace/session-s.md"}],
                                            "Rendered to the trace: ai/workspace/trace/session-s.md"),
                               ([{"id": "s", "path": "a"}, {"id": "t", "path": "b"}], "Rendered to the trace: 2 sessions")]:
            monkeypatch.setattr(svc, "render_sessions",
                                lambda body, r=rendered: asyncio.sleep(0, {"rendered": r, "refused": []}))
            await act("/api/settings/trace")
            assert got.popitem()[1] == text
        # task register
        row = (await act("/api/tasks/add", {"item": FREE_LINE}))["row"]["key"]
        assert got.popitem()[1] == "Task register: row added"
        await act("/api/tasks/action", {"row": row, "action": "park", "reason": FREE_LINE})
        assert got.popitem()[1] == "Task register: park"
        await act("/api/tasks/action", {"row": row, "action": "resume"})
        assert got.popitem()[1] == "Task register: resume"
        started = await act("/api/tasks/start", {"row": row})
        assert got.popitem()[1] == f"Task register: work item started in session {started['session']}"
        await act("/api/tasks/ask", {"item": FREE})
        assert got.popitem()[1] is None
        # audits
        await act("/api/audits/dispose", {"report": T08_REL, "finding": "H-01", "action": "none", "reason": FREE_LINE})
        assert got.popitem()[1] == f"Audit disposition recorded: H-01 of {T08_REL}: no action"
        await act("/api/audits/issue", {"report": T08_REL, "finding": "F-2"})
        assert got.popitem()[1] == f"Audit disposition recorded: F-2 of {T08_REL}: issue"
        await act("/api/audits/ask", {"report": ENGINE_REL})
        assert got.popitem()[1] is None
        closed = await act("/api/audits/close", {"report": T08_REL})
        assert got.popitem()[1] == f"Audit closed: {closed['path']}" and "/closed/" in closed["path"]
        await act("/api/audits/start", {"target": "project"})
        assert got.popitem()[1] == "Audit requested: project"
        # tests and logs
        run = (await act("/api/tests/run", {"uuid": B, "target": "slow", "level": "full suite", "targets": []}))["run"]
        assert got.popitem()[1] == f"Test run {run['id']} started: slow, full suite, {B}"
        await act("/api/tests/cancel")
        assert got.popitem()[1] == f"Test run {run['id']} cancelled: slow, full suite, {B}"
        await act("/api/logs/collect", {"target": "slow"})
        assert got.popitem()[1] == "Logs collected from slow: 0 new or changed file(s)"
        # engine
        routes = next(p for p in app[server.PLUGINS_KEY] if p.id == "engine").register.__globals__

        class Proc:
            pid = 4711
        monkeypatch.setattr(engine_control, "start", lambda *a, **k: ({"pid": 4711, "task": KEY}, Proc))
        monkeypatch.setattr(engine_control, "reset", lambda *a, **k: {"returncode": 0, "output": KEY})
        await act("/api/engine/start", {"uuid": B})
        routes["_PROCS"].clear()
        assert got.popitem()[1] == f"Engine run started: {B}"
        await act("/api/engine/reset")
        assert got.popitem()[1] == "Engine state reset"
        monkeypatch.setitem(routes, "live_pid", lambda *a: 4711)
        await act("/api/engine/stop")
        assert got.popitem()[1] == "Engine stop requested"
        entries = (await get(client, "/api/dashboard/activity"))[1]["activity"]
        assert len(entries) == 12 and entries[0]["text"] == "Engine stop requested"
        assert [e["time"] for e in entries] == sorted((e["time"] for e in entries), reverse=True)

    with_client(app, go)
    joined = "\n".join(texts)
    assert KEY not in joined and "xxx" not in joined and "first line" not in joined and "secret plan" not in joined
    assert all(t == activity.one_line(t) and len(t) <= 200 for t in texts)


def test_g4_review_and_approval_texts():
    text = activity.TABLE["/api/reviews"]
    assert text({}, {"uuid": A, "stage": "change"}, {}) == f"Review opened: change of {A}"
    text = activity.TABLE["/api/approvals"]
    body = {"uuid": A, "stage": "change", "commit_message": FREE}
    assert text({}, body, {"message": FREE, "status_set": None}) == f"Approved: change of {A}"
    assert text({}, body, {"hash": "0123456789abcdef"}) == f"Approved: change of {A}, commit 0123456 first"


def small_app(handler, recorder, seen):
    """An application with the activity middleware and handler at POST /api/tasks/add."""
    from aiohttp import web
    app = web.Application(middlewares=[activity.middleware(recorder, lambda *a: seen.append(a))])
    app.router.add_post("/api/tasks/add", handler)
    return app


def test_g4_refused_and_failing_requests_record_nothing(monkeypatch, caplog):
    from aiohttp import web
    recorder, seen = activity.Recorder(), []
    answers = {"refused": lambda: web.json_response({"error": "no"}, status=409),
               "raised": lambda: (_ for _ in ()).throw(web.HTTPNotFound(reason="gone")),
               "plain": lambda: web.Response(text="not json"), "bytes": lambda: web.Response(body=b"\xff"),
               "good": lambda: web.json_response({"row": {}})}

    async def handler(request):
        return answers[(await request.json())["case"]]()

    async def go(client):
        out = {}
        for case in answers:
            r = await client.post("/api/tasks/add", json={"case": case})
            out[case] = (r.status, await r.read())
        monkeypatch.setitem(activity.TABLE, "/api/tasks/add", lambda i, b, a: a[KEY])  # the text cannot be built
        r = await client.post("/api/tasks/add", json={"case": "good"})
        out["failing"] = (r.status, await r.read())
        return out

    with caplog.at_level(logging.WARNING):
        out = with_client(small_app(handler, recorder, seen), go)
    assert out["refused"] == (409, b'{"error": "no"}') and out["raised"][0] == 404
    assert out["plain"] == (200, b"not json") and out["bytes"] == (200, b"\xff")
    assert out["good"] == out["failing"] == (200, b'{"row": {}}')
    assert [e["text"] for e in recorder.recent()] == ["Task register: row added"] and seen == [("activity", {})]
    assert KEY not in caplog.text


def test_g4_one_line_200_characters_and_50_entries():
    recorder = activity.Recorder()
    for n in range(60):
        recorder.add(f"action {n}\nand\u2028more\x00 " + "y" * 500)
    entries = recorder.recent(None)
    assert len(entries) == 50 and entries[0]["text"].startswith("action 59 and more y")
    assert all(len(e["text"]) == 200 and re.search(r"[\x00-\x1f\u2028]", e["text"]) is None for e in entries)
    assert recorder.recent() == entries[:12]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", entries[0]["time"])


# --- G5 (FR-03): the bound models ---

def bound_config(root: Path, base_url: str, roles: str = "worker: {provider: local, model: w}, "
                 "reviewer: {provider: local, model: r}", planner: str = "{provider: local, model: p}") -> None:
    fx.write(root, "ai/config.yaml", f"""providers:
  local: {{kind: omlx, base_url: "{base_url}"}}
  other: {{kind: mistral, base_url: "http://127.0.0.1:9/v1"}}
webui:
  planner: {planner}
roles: {{{roles}}}
""")


def listed(admin: StubAdmin) -> int:
    return sum(1 for method, path, _ in admin.requests if method == "GET")


def entry(provider: str, model: str, kind: str, load: str | None) -> dict:
    return {"provider": provider, "model": model, "kind": kind, "load": load}


@pytest.mark.parametrize("states, loads, notices", [
    ({"p": {"loaded": True}, "w": {"is_loading": True}, "r": {"loaded": False}}, ("loaded", "loading", "unloaded"),
     ["Engine reviewer model r is not loaded (oMLX loads it on first use)"]),
    ({"p": {"loaded": False}, "w": {"loaded": False}}, ("unloaded", "unloaded", "unknown"),
     ["Planner model p is not loaded", "Engine worker model w is not loaded (oMLX loads it on first use)"]),
    ({}, ("unknown",) * 3, []),
])
def test_g5_the_states_of_three_roles_on_one_provider(server, root, states, loads, notices):
    with StubAdmin([{"id": k, **v} for k, v in states.items()]) as admin:
        bound_config(root, admin.base_url)
        app, _ = make_app(server, root)
        status, body = with_client(app, lambda c: get(c, "/api/chat/bound"))
        assert status == 200 and listed(admin) == 1
    assert body == {"planner": entry("local", "p", "omlx", loads[0]), "worker": entry("local", "w", "omlx", loads[1]),
                    "reviewer": entry("local", "r", "omlx", loads[2]), "notices": notices}


def test_g5_other_kind_no_binding_and_legacy(server, root):
    with StubAdmin([{"id": "w", "loaded": False}]) as admin:
        bound_config(root, admin.base_url, "worker: {provider: other, model: w}", "{provider: other, model: p}")
        app, _ = make_app(server, root)

        async def go(client):
            out = [(await get(client, "/api/chat/bound"))[1]]
            fx.write(root, "ai/config.yaml", "providers: {}\n")
            out.append((await get(client, "/api/chat/bound"))[1])
            fx.write(root, "ai/config.yaml", "providers: [\n")  # cannot be read
            out.append((await get(client, "/api/chat/bound"))[1])
            asked = listed(admin)
            fx.write(root, "ai/config.yaml", f'omlx: {{base_url: "{admin.base_url}", worker_model: w}}\n')
            out.append((await get(client, "/api/chat/bound"))[1])
            return out, asked
        (other, none, broken, legacy), asked = with_client(app, go)
        assert asked == 0 and listed(admin) == 1
    assert other == {"planner": entry("other", "p", "mistral", None), "worker": entry("other", "w", "mistral", None),
                     "reviewer": None, "notices": []}
    assert none == broken == {"planner": None, "worker": None, "reviewer": None, "notices": []}
    assert legacy["worker"] == entry("omlx", "w", "omlx", "unloaded") and legacy["planner"] is None


def test_g5_two_requests_share_a_listing_and_a_load_discards_it(server, root, monkeypatch):
    with StubAdmin([{"id": m, "loaded": False} for m in "pwr"]) as admin:
        bound_config(root, admin.base_url)
        app, svc = make_app(server, root)

        async def go(client):
            both = await asyncio.gather(get(client, "/api/chat/bound"), get(client, "/api/chat/bound"))
            assert both[0] == both[1] and listed(admin) == 1
            await get(client, "/api/chat/bound")
            assert listed(admin) == 1  # kept for 10 seconds
            for m in admin.models:
                m["loaded"] = True
            assert (await get(client, "/api/chat/bound"))[1]["planner"]["load"] == "unloaded"
            for n, action in enumerate(("load", "unload"), start=2):
                assert (await post(client, f"/api/chat/model/{action}", {"model": "local/p"}))[0] == 200
                assert (await get(client, "/api/chat/bound"))[1]["planner"]["load"] == "loaded"
                assert listed(admin) == n
            admin.answers[("load", "p")] = (507, {"detail": "no memory"})
            assert (await post(client, "/api/chat/model/load", {"model": "local/p"}))[0] >= 400
            await get(client, "/api/chat/bound")
            assert listed(admin) == 4  # a failed load discards it too
            now = time.monotonic
            monkeypatch.setattr(time, "monotonic", lambda: now() + 10.5)
            await get(client, "/api/chat/bound")
            assert listed(admin) == 5
        with_client(app, go)


def test_g5_a_late_or_silent_provider_blocks_nothing(server, root, monkeypatch, caplog):
    bound_config(root, "http://user:hunter2@127.0.0.1:9/v1")
    app, _ = make_app(server, root)

    def silent(base_url, key):
        time.sleep(1)
        raise omlx_admin.OMLXAdminError(None, f"timed out: {base_url}")
    monkeypatch.setattr(omlx_admin, "models", silent)

    async def go(client):
        asked = asyncio.create_task(get(client, "/api/chat/bound"))
        await asyncio.sleep(0.05)
        started = time.monotonic()
        assert (await get(client, "/api/dashboard/"))[0] == 200
        assert not asked.done() and time.monotonic() - started < 0.9
        return await asked
    status, body = with_client(app, go)
    assert status == 200 and [body[r]["load"] for r in ("planner", "worker", "reviewer")] == ["unknown"] * 3
    assert body["notices"] == [] and "hunter2" not in json.dumps(body) + caplog.text and "127.0.0.1" not in json.dumps(body)


def test_g5_a_closed_page_does_not_end_the_shared_request(server, root, monkeypatch):
    bound_config(root, "http://127.0.0.1:9/v1")
    app, svc = make_app(server, root)
    monkeypatch.setattr(omlx_admin, "models", lambda *a: time.sleep(0.2) or {"models": [{"id": "p", "loaded": True}]})

    async def go():
        first = asyncio.create_task(svc.bound_models())
        second = asyncio.create_task(svc.bound_models())
        await asyncio.sleep(0.1)
        first.cancel()
        return await second
    assert asyncio.run(go())["planner"]["load"] == "loaded"


# --- G6 (FR-04): the entries of Waiting for you ---

def card(kind: str, **fields) -> dict:
    return {"kind": kind, "summary": "s", **fields}


def test_g6_cards_and_audits(server, root):
    app, svc = make_app(server, root)
    store = svc.store
    store.create("project")
    doc = propose(svc, root, "project", "issue", None)
    first = proposals.record(store, "project", card("commit", paths=["a", "b"], message="docs: x"))
    task = proposals.record(store, "project", card("task", item="T" * 100, status="planned", references=""))
    decided = proposals.record(store, "project", card("commit", paths=["c"], message="docs: y"))
    proposals.decide(store, "project", decided, "rejected", reason="no")
    old = proposals.record(store, "project", card("commit", paths=["d"], message="docs: z"))
    new = proposals.record(store, "project", card("commit", paths=["d", "e", "f"], message="docs: z"), supersedes=[old])
    disp = proposals.record(store, "project", card("dispositions", report=ENGINE_REL, items=[]))
    index = proposals.record(store, "project", card("audit-index", target=B, files=[]))
    fx.write(root, ENGINE_REL, ENGINE_REPORT)                                         # open findings
    fx.write(root, T08_REL, T08_REPORT)
    audits_service.dispose(root, T08_REL, "H-01", "none", "Done.")
    audits_service.dispose(root, T08_REL, "F-2", "none", "Done.")                     # all disposed
    clean = "ai/workspace/audit/audit-00000001-report.md"
    fx.write(root, clean, "# Audit report\n\n---\n## src/a.py :: load  [iteration 1]\n- No findings.\n")
    broken = "ai/workspace/audit/audit-00000002-report.md"
    (root / broken).write_bytes(ENGINE_REPORT.encode() + b"\xff\n")
    fx.write(root, "ai/workspace/audit/closed/audit-00000003-report.md", ENGINE_REPORT)  # closed

    async def go(client):
        return (await get(client, "/api/dashboard/"))[1]["waiting"], (await get(client, "/api/proposals?state=pending"))[1]
    waiting, listed = with_client(app, go)
    kinds = [w["kind"] for w in waiting]
    assert kinds == ["approval", "ready", "proposal"] + ["card"] * 5 + ["audit"] * 4 + ["uncommitted"]
    assert waiting[0] == {"kind": "approval", "uuid": A, "stage": "change", "text": f"Approve change of {A} Alpha title"}
    cards = [w for w in waiting if w["kind"] == "card"]
    assert [(w["session"], w["proposal"], w["text"]) for w in cards] == [
        ("project", index, f"Audit index pending: {B}"),
        ("project", disp, "Audit dispositions pending: audit-1a2b3c4d-report.md"),
        ("project", new, "Commit message pending: 3 file(s)"),
        ("project", task, "Task register entry pending: " + "T" * 79 + "…"),
        ("project", first, "Commit message pending: 2 file(s)")]
    assert {w["report"]: w["text"] for w in waiting if w["kind"] == "audit"} == {
        ENGINE_REL: "Audit 1a2b3c4d: 2 finding(s) without a disposition", T08_REL: f"Audit {A}: ready to close",
        clean: "Audit 00000001: ready to close",
        broken: "Audit 00000002: dispositions cannot be recorded; see the report"}
    assert [p["id"] for p in listed["proposals"]] == [doc]  # the Documents list is unchanged


def test_g6_reports_are_read_once_per_generation(server, root, monkeypatch):
    fx.write(root, ENGINE_REL, ENGINE_REPORT)
    app, _ = make_app(server, root)
    calls, reports = [], audits_service.reports
    monkeypatch.setattr(audits_service, "reports", lambda *a: calls.append(1) or reports(*a))
    hub = app[server.HUB_KEY]

    async def go(client):
        for _ in range(3):
            body = (await get(client, "/api/dashboard/"))[1]
        assert len(calls) == 1 and [w["kind"] for w in body["waiting"]].count("audit") == 1  # without a sessions folder
        hub.publish("state", {"areas": ["chat"]})
        await get(client, "/api/dashboard/")
        assert len(calls) == 1
        hub.publish("state", {"areas": ["workspace"]})
        await get(client, "/api/dashboard/")
        assert len(calls) == 2
    with_client(app, go)


# --- G12 (FR-06): related documents ---

WS = "ai/workspace"


def test_g12_related_documents_of_an_item(server, root, tmp_path):
    issue = f"{WS}/issues/issue-{A}-alpha.md"
    text = (root / issue).read_text() + (
        "See proposal-11111111, trace/report-plain-name.md, change-22222222-old.md, x-proposal-33333333 and notes.txt.\n"
        "Also proposal-444444445, sub-proposal.md, my-note.md and audit-55555555-report.md.\n")
    (root / issue).write_text(text)
    wanted = [f"{WS}/proposals/closed/note-{A}.md", f"{WS}/proposals/proposal-11111111-idea.md", f"{WS}/proposals/proposal-11111111.md",
              f"{WS}/change/closed/change-22222222-new.md", f"{WS}/trace/report-plain-name.md", f"{WS}/test/test-{A}-alpha.md",
              f"{WS}/audit/remark-{A}.md"]
    others = [f"{WS}/audit/audit-{A}-report.md", f"{WS}/audit/audit-55555555-report.md", f"{WS}/audit/{A}-index.md",
              f"{WS}/README.md", f"{WS}/{A}/README.md", f"{WS}/proposals/proposal-33333333-x.md", f"{WS}/proposals/proposal-44444444-x.md",
              f"{WS}/proposals/proposal.md", f"{WS}/proposals/note.md", f"{WS}/proposals/f{A}-longer.md",
              f"{WS}/trace/unrelated.md", f"{WS}/trace/session-{A}.txt", f"docs/{A}.md"]
    for rel in wanted + others:
        fx.write(root, rel, "text\n")
    fx.write(root, f"{WS}/audit/closed/verified-{A}.md", T08_REPORT)  # an audit report under another name
    fx.write(tmp_path, f"outside/linked-{A}.md", "secret\n")
    os.symlink(tmp_path / "outside", root / WS / "linked")
    os.symlink(tmp_path / f"outside/linked-{A}.md", root / WS / f"trace/link-{A}.md")
    os.mkfifo(root / WS / f"trace/pipe-{A}.md")
    app, _ = make_app(server, root)

    async def go(client):
        found = await get(client, f"/api/items/related?uuid={A}")
        empty = await get(client, f"/api/items/related?uuid={B}")
        return found, empty, [(await get(client, f"/api/items/related?uuid={u}"))[0] for u in ("../x", "0" * 8, "")]
    found, empty, refused = with_client(app, go)
    assert found == (200, {"documents": sorted(wanted), "more": 0})
    assert empty == (200, {"documents": [], "more": 0}) and refused == [400, 404, 400]


def test_g12_at_most_30(root):
    for n in range(35):
        fx.write(root, f"{WS}/trace/note-{n:02d}-{A}.md", "x\n")
    item = items_service.item(root, MANIFEST, A)
    found = items_service.related(root, item)
    assert found["documents"] == [f"{WS}/trace/note-{n:02d}-{A}.md" for n in range(30)] and found["more"] == 5


def test_g12_the_text_route_refuses_everything_else(server, root, tmp_path):
    good = f"{WS}/trace/session-1.md"
    fx.write(root, good, "# Text\n")
    fx.write(root, f"{WS}/trace/big.md", "x" * (1024 * 1024 + 1))
    fx.write(root, f"{WS}/trace/full.md", "x" * (1024 * 1024))
    fx.write(root, f"{WS}/trace/other.txt", "no")
    fx.write(root, "ai/secret.md", "no")
    fx.write(tmp_path, "outside/a.md", "secret\n")
    os.symlink(tmp_path / "outside", root / WS / "linked")
    os.symlink(tmp_path / "outside/a.md", root / WS / "trace/link.md")
    os.mkfifo(root / WS / "trace/pipe.md")
    (root / WS / "trace/folder.md").mkdir()
    app, _ = make_app(server, root)
    refused = [f"{WS}/trace/big.md", f"{WS}/trace/other.txt", "ai/secret.md", f"{WS}/../secret.md", f"{WS}/linked/a.md",
               f"{WS}/trace/link.md", f"{WS}/trace/pipe.md", f"{WS}/trace/folder.md", f"{WS}/trace/missing.md", "", "/etc/hosts.md",
               f"/{good}", f"./{good}", f"{WS}//trace/session-1.md", f"{WS}/trace/a\0.md", str(root / good)]

    async def go(client):
        async def ask(path):
            r = await client.get("/api/docs/related", params={"path": path}, headers=headers())
            return r.status, await r.json()
        return await ask(good), [await ask(p) for p in refused], (await ask(f"{WS}/trace/full.md"))[0]
    text, others, full = with_client(app, go)
    assert text == (200, {"path": good, "text": "# Text\n"}) and full == 200
    assert others == [(404, {"error": "document not found"})] * len(refused)
    assert documents_service.related_text(root, good)["text"] == "# Text\n"


def test_g12_the_stage_routes_name_the_document_kind(server, root):
    app, _ = make_app(server, root)
    stages = with_client(app, lambda c: get(c, "/api/items/stages"))[1]["stages"]
    assert {s["id"]: s.get("document") for s in stages} == {"issue": "issue", "change": "change", "prompt": "prompt",
                                                              "implement": None, "accept": None}
