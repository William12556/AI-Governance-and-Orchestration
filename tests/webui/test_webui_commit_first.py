"""Commit proposals and commit-first approvals (change-4ada53af FR-05, FR-06;
prompt-4ada53af V20 to V22).

The fixture project links the repository's governance model, ai/engine/ and
ai/core/ in, so an approval runs the real approve.py. The planner is a stub
provider whose script calls propose_commit_message.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path

import pytest

from chat_support import PLANNER_MODEL, StubProvider, factory_for, text_reply, tool_reply
from proposal_support import MANIFEST, create, project as proposal_project
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import proposals, tools
from services import items as items_service

ORIGIN = f"http://{HOST_HEADER}"
U = "f0f0f0f1"
TRAILER = f"Co-Authored-By: planner (local:{PLANNER_MODEL})"
CHAT_JS = REPO / "ai" / "webui" / "static" / "chat.js"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    root = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", root / "ai" / "core")
    fx.git(root, "config", "user.name", "Fixture")
    fx.git(root, "config", "user.email", "fixture@example.invalid")
    fx.git(root, "config", "commit.gpgsign", "false")
    return root


def make_app(server, root, provider=None, planner: bool = True):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider or StubProvider())
    svc.window_query = lambda m, u: None
    if not planner:
        (root / "ai" / "config.yaml").write_text("providers: {}\n")
    return app, svc


async def wait_idle(svc, timeout: float = 15.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


async def post(client, path: str, body: dict) -> tuple[int, dict]:
    r = await client.post(path, headers=post_headers(), json=body)
    return r.status, await r.json()


def events_of(root: Path, sid: str) -> list[dict]:
    path = root / "ai" / "chat" / "sessions" / f"{sid}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def log(root: Path, rev: str = "HEAD", fmt: str = "%B") -> str:
    return fx.git(root, "log", "-1", f"--format={fmt}", rev).strip()


def head(root: Path) -> str:
    return fx.git(root, "rev-parse", "HEAD").strip()


def _hook(root: Path) -> None:
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'hook refused' >&2\nexit 1\n")
    hook.chmod(0o755)


# --- V20 -------------------------------------------------------------------------------------

def test_v20_validation(root):
    (root / "notes.txt").write_text("notes\n")
    recorded = []
    ts = tools.ToolSet(root, MANIFEST, record=lambda p: recorded.append(p) or "p-00000001")
    assert "propose_commit_message" in ts.names

    def call(args):
        return asyncio.run(ts.dispatch("propose_commit_message", args))

    bad_line = call({"paths": ["notes.txt"], "message": "update the notes"})
    assert bad_line.startswith("Error: ") and "message: the first line must be" in bad_line
    long = call({"paths": ["notes.txt"], "message": "docs: " + "x" * 74})
    assert long.startswith("Error: ") and "message: the first line has 80 characters; at most 72" in long
    unchanged = call({"paths": ["README.md"], "message": "docs: notes"})
    assert unchanged.startswith("Error: ") and "paths: path README.md: not in the current git status" in unchanged
    empty = call({"paths": [], "message": "docs: notes"})
    assert empty.startswith("Error: ") and "paths: a non-empty list" in empty
    outside = call({"paths": ["../x"], "message": ""})
    assert "paths: path '../x': not a repository-relative path" in outside and "message: a non-empty" in outside
    assert recorded == []

    ok = call({"paths": ["notes.txt"], "message": "docs(notes)!: add notes\n\nBody text."})
    assert ok == "Proposal p-00000001 recorded for the operator's decision."
    assert recorded == [{"kind": "commit", "paths": ["notes.txt"], "message": "docs(notes)!: add notes\n\nBody text.",
                         "summary": "docs(notes)!: add notes"}]
    assert ts._propose_commit.__doc__ and "No git command runs" in ts._propose_commit.__doc__


# --- V21 -------------------------------------------------------------------------------------

def test_v21_accept_commit_proposal(server, root):
    (root / "notes.txt").write_text("notes\n")
    (root / "other.txt").write_text("other\n")
    provider = StubProvider()
    provider.script = [lambda _t: tool_reply("propose_commit_message",
                                             {"paths": ["notes.txt"], "message": "docs: add notes"}),
                       text_reply("Proposed.")]
    app, svc = make_app(server, root, provider)
    before = head(root)

    async def go(client):
        status, body = await post(client, "/api/chat/sessions/project/messages", {"content": "Commit the notes."})
        assert status == 202, body
        await wait_idle(svc)
        pid = next(e["proposal"]["id"] for e in events_of(root, "project")
                   if e["type"] == "proposal" and e["proposal"]["kind"] == "commit")
        # Edit changes the message only and is validated again
        status, body = await post(client, f"/api/proposals/{pid}/edit", {"session": "project", "message": "bad"})
        assert status == 400 and "message: the first line must be" in body["error"]
        status, body = await post(client, f"/api/proposals/{pid}/edit",
                                  {"session": "project", "message": "docs: add the notes", "paths": ["other.txt"]})
        assert status == 200, body
        edited = body["proposal"]
        assert edited["paths"] == ["notes.txt"] and edited["message"] == "docs: add the notes"
        assert edited["origin"] == "operator"
        status, body = await post(client, f"/api/proposals/{edited['id']}/accept", {"session": "project"})
        return pid, edited["id"], status, body

    pid, eid, status, body = with_client(app, go)
    assert status == 200, body
    h = body["hash"]
    assert h == head(root) and h != before and body["approved"] is False
    assert log(root).splitlines() == ["docs: add the notes", "", TRAILER]
    assert fx.git(root, "show", "--name-only", "--format=", h).split() == ["notes.txt"]
    assert (root / "other.txt").exists() and "other.txt" in fx.git(root, "status", "--porcelain")
    events = events_of(root, "project")
    decisions = {e["proposal"]: e for e in events if e["type"] == "decision"}
    assert decisions[pid]["state"] == "superseded"
    assert decisions[eid]["state"] == "accepted" and decisions[eid]["hash"] == h
    card = next(e for e in body["view"]["events"] if e["type"] == "proposal" and e["proposal"]["id"] == eid)
    assert card["decision"]["hash"] == h and card["proposal"]["state"] == "accepted"
    assert proposals.context_line(decisions[eid]) == f"Proposal {eid} accepted: commit {h[:12]}"


def test_v21_git_screen_commit_has_no_trailer(server, root):
    (root / "notes.txt").write_text("notes\n")
    app, _ = make_app(server, root)

    async def go(client):
        return await post(client, "/api/git/commit", {"paths": ["notes.txt"], "message": "docs: add notes"})

    status, body = with_client(app, go)
    assert status == 200 and body["hash"] == head(root)
    assert log(root) == "docs: add notes"


def test_v21_accept_refused_when_no_longer_valid(server, root):
    (root / "notes.txt").write_text("notes\n")
    provider = StubProvider()
    provider.script = [lambda _t: tool_reply("propose_commit_message",
                                             {"paths": ["notes.txt"], "message": "docs: add notes"}),
                       text_reply("Proposed.")]
    app, svc = make_app(server, root, provider)
    before = head(root)

    async def go(client):
        await post(client, "/api/chat/sessions/project/messages", {"content": "Commit the notes."})
        await wait_idle(svc)
        pid = next(e["proposal"]["id"] for e in events_of(root, "project") if e["type"] == "proposal")
        (root / "notes.txt").unlink()  # no longer in the status
        return pid, *(await post(client, f"/api/proposals/{pid}/accept", {"session": "project"}))

    pid, status, body = with_client(app, go)
    assert status == 422 and "not in the current git status" in body["error"]
    assert head(root) == before
    assert proposals.state(events_of(root, "project"), pid) == "pending"


# --- V22 -------------------------------------------------------------------------------------

def _commit_first(server, root, hook: bool = False):
    change = create(root, "change", U)["path"]  # not committed: the change stage needs approval
    assert items_service.item(root, MANIFEST, U)["approvals"] == ["change"]
    provider = StubProvider()

    def propose(_tools):
        last = [m for m in provider.calls[-1]["messages"] if m["role"] == "user"][-1]["content"]
        paths = re.findall(r"^- (\S+)$", last, re.M)
        return tool_reply("propose_commit_message", {"paths": paths, "message": f"docs({U}): change documents"})

    provider.script = [text_reply("Will assess later."), propose, text_reply("Proposed.")]
    app, svc = make_app(server, root, provider)
    before = head(root)
    approvals_before = (root / "ai" / "approvals.yaml").read_bytes()

    async def go(client):
        status, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        assert status == 201, body
        rid, sid = body["review"]["id"], body["session"]["id"]
        assert body["review"]["documents"] == [{"path": change, "committed": False}]
        await wait_idle(svc)
        status, body = await post(client, "/api/reviews/commit-first", {"session": sid, "review": rid})
        assert status == 202, body
        await wait_idle(svc)
        events = events_of(root, sid)
        request = [e for e in events if e["type"] == "message" and e["role"] == "user"][-1]
        assert request["origin"] == "commit-first" and request["review"] == rid
        assert request["content"].splitlines() == [
            "Propose a commit message with propose_commit_message for exactly these paths:", f"- {change}"]
        proposal = next(e["proposal"] for e in events if e["type"] == "proposal")
        assert proposal["kind"] == "commit" and proposal["review"] == rid and proposal["paths"] == [change]
        if hook:
            _hook(root)
        status, body = await post(client, f"/api/proposals/{proposal['id']}/accept", {"session": sid})
        return rid, sid, proposal["id"], status, body

    rid, sid, pid, status, body = with_client(app, go)
    return change, before, approvals_before, rid, sid, pid, status, body


def test_v22_commit_first(server, root):
    change, before, _, rid, sid, pid, status, body = _commit_first(server, root)
    assert status == 200, body
    assert body["approved"] is True
    # the documents committed, then approve.py ran and committed ai/approvals.yaml
    assert log(root, "HEAD", "%s") == f"approve: {U} change"
    assert log(root, "HEAD~1").splitlines() == [f"docs({U}): change documents", "", TRAILER]
    assert body["hash"] == fx.git(root, "rev-parse", "HEAD~1").strip()
    assert fx.git(root, "rev-parse", "HEAD~2").strip() == before
    assert fx.git(root, "show", "--name-only", "--format=", "HEAD~1").split() == [change]
    events = events_of(root, sid)
    approval = [e for e in events if e["type"] == "approval"]
    assert len(approval) == 1 and approval[0]["state"] == "approved" and approval[0]["review"] == rid
    decision = [e for e in events if e["type"] == "decision" and e["proposal"] == pid]
    assert decision[0]["state"] == "accepted" and decision[0]["hash"] == body["hash"]
    card = next(e for e in body["view"]["events"] if e["type"] == "review")
    assert card["review"]["state"] == "approved"
    assert "change" not in items_service.item(root, MANIFEST, U)["approvals"]


def test_v22_failing_commit_approves_nothing(server, root):
    change, before, approvals_before, rid, sid, pid, status, body = _commit_first(server, root, hook=True)
    assert status == 422, body
    assert body["error"] == "commit failed: hook refused"
    assert head(root) == before
    assert (root / "ai" / "approvals.yaml").read_bytes() == approvals_before
    events = events_of(root, sid)
    assert [e for e in events if e["type"] == "approval"] == []
    assert proposals.state(events, pid) == "pending"
    assert change in fx.git(root, "status", "--porcelain", "--untracked-files=all")
    assert "change" in items_service.item(root, MANIFEST, U)["approvals"]


def test_v22_commit_and_approve_without_planner(server, root):
    change = create(root, "change", U)["path"]
    app, svc = make_app(server, root, planner=False)
    before = head(root)

    async def go(client):
        status, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        rid, sid = body["review"]["id"], body["session"]["id"]
        assert body["review"]["planner"] is False
        status, out = await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                             "review": rid, "commit_message": "  "})
        assert status == 400
        return await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid, "review": rid,
                                                     "commit_message": f"docs({U}): change documents"})

    status, body = with_client(app, go)
    assert status == 200, body
    assert log(root, "HEAD~1") == f"docs({U}): change documents"  # no trailer
    assert log(root, "HEAD", "%s") == f"approve: {U} change"
    assert fx.git(root, "rev-parse", "HEAD~2").strip() == before
    assert body["hash"] == fx.git(root, "rev-parse", "HEAD~1").strip()


def test_v22_commit_first_refused_when_committed(server, root):
    create(root, "change", U)
    fx.git(root, "add", "-A", "ai/workspace")
    fx.git(root, "commit", "-q", "-m", "change")
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        rid, sid = body["review"]["id"], body["session"]["id"]
        return await post(client, "/api/reviews/commit-first", {"session": sid, "review": rid})

    status, body = with_client(app, go)
    assert status == 409 and "committed" in body["error"]


def test_v22_chat_js_static():
    text = CHAT_JS.read_text()
    assert "'Commit documents, then approve'" in text and "'Commit and approve'" in text
    assert "`docs(${r.uuid}): ${r.stage} documents`" in text
    assert "/api/reviews/commit-first" in text and "commit_message: msg.value" in text
    assert "'Edit message'" in text and "Committed: " in text


# --- V23 (FR-07) -----------------------------------------------------------------------------

import stages  # noqa: E402
from chat import reviews  # noqa: E402
from services import writer  # noqa: E402


def _setup(server, root):
    """The committed change of U (its stage needs approval) and an app without a planner."""
    change = create(root, "change", U)["path"]
    fx.git(root, "add", "-A", "ai/workspace")
    fx.git(root, "commit", "-q", "-m", "change")
    app, svc = make_app(server, root, planner=False)
    return app, svc, change


async def _open_review(client) -> tuple[str, str]:
    _, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
    return body["review"]["id"], body["session"]["id"]


def test_v23_no_supersede_while_the_lock_is_held(server, root):
    app, svc, change = _setup(server, root)

    async def go(client):
        rid, sid = await _open_review(client)
        (root / change).write_text((root / change).read_text() + "\nEdited.\n")  # as a status write would
        with writer.LOCK:
            view = svc.view(sid)
            card = next(e for e in view["events"] if e["type"] == "review")
            assert card["review"]["state"] == "open"
            status, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
            assert status == 200 and body["review"]["id"] == rid  # the open review, not superseded
            assert [e for e in events_of(root, sid) if e["type"] == "supersede"] == []
        return sid

    sid = with_client(app, go)
    view = svc.view(sid)  # the lock is free: the changed review is superseded now
    card = next(e for e in view["events"] if e["type"] == "review")
    assert card["review"]["state"] == "superseded"


@pytest.mark.parametrize("order", ["approved first", "superseded first"])
def test_v23_approved_wins_over_superseded(order):
    rid = "r-0000000a"
    approval = {"type": "approval", "review": rid, "state": "approved"}
    supersede = {"type": "supersede", "review": rid, "reason": "changed: x"}
    review = {"type": "review", "review": {"id": rid, "uuid": U, "stage": "change"}}
    events = [review, approval, supersede] if order == "approved first" else [review, supersede, approval]
    assert reviews.state(events, rid) == reviews.APPROVED
    card = reviews.annotate(events)[0]
    assert card["review"]["state"] == "approved" and card["superseded"] is None


def test_v23_closed_proposed_change_of_an_open_item(root):
    issue = create(root, "issue", U)["path"]
    change = create(root, "change", U)["path"]
    assert "change" in items_service.item(root, MANIFEST, U)["approvals"]  # rule (iii): proposed, open
    closed = root / Path(change).parent / "closed" / Path(change).name
    closed.parent.mkdir(exist_ok=True)
    (root / change).rename(closed)
    found = items_service.item(root, MANIFEST, U)
    assert found is not None and not found["closed"] and (root / issue).exists()
    assert "change" not in found["approvals"]  # a closed document is not approved again


def test_v23_not_needed_409_text(server, root, monkeypatch):
    app, svc, change = _setup(server, root)

    async def go(client):
        rid, sid = await _open_review(client)
        monkeypatch.setattr(svc, "_stale_reason", lambda *a, **k: reviews.NOT_NEEDED)
        return rid, *(await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                             "review": rid}))

    rid, status, body = with_client(app, go)
    assert status == 409
    assert body["error"] == f"review {rid} is superseded: the stage no longer needs approval"
    assert "Review and approve" not in body["error"]


def test_v23_view_scans_once(server, root, monkeypatch):
    app, svc, change = _setup(server, root)
    rid, sid = with_client(app, _open_review)
    real = stages.scan
    calls = []

    def counting(*a, **k):
        calls.append(a)
        return real(*a, **k)

    monkeypatch.setattr(stages, "scan", counting)
    for fresh in (False, True):
        calls.clear()
        view = svc.view(sid, fresh=fresh)
        assert len(calls) == 1, (fresh, len(calls))
        assert view["status"]["current_stage"] == items_service.item(root, MANIFEST, U)["current_stage"]
        assert view["status"]["next_action"] == items_service.item(root, MANIFEST, U)["next_action"]
    assert next(e for e in view["events"] if e["type"] == "review")["review"]["state"] == "open"
