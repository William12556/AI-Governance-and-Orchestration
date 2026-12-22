"""Services and routes of the RC1 completion (change-3a3db5d6; prompt-3a3db5d6 G1 to G6 and G12).

G1, G2   FR-01  the project summary: text, storage, request to the planner
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from chat_support import CONFIG, PLANNER_MODEL, StubProvider, text_reply
from proposal_support import MANIFEST
from test_webui_commit_first import make_app, post_headers, wait_idle
from webui_support import headers, with_client

import fixture_project as fx
from chat import context, sessions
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
