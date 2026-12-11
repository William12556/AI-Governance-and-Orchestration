"""Review cards, assessments and approvals (change-6e97d1c0; prompt-6e97d1c0 T1 to T12,
amendment 1: T1 stage without its document, T9 acceptance, T12 app.js).

The fixture project links the repository's governance model, ai/engine/ and
ai/core/ in, so the writer runs the real linter and an approval runs the
real ai/engine/src/approve.py as a subprocess. The repository has a local
git identity for approve.py's commit.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path

import pytest

from chat_support import StubProvider, factory_for, text_reply, tool_reply
from proposal_support import MANIFEST, VALID, create, project as proposal_project, snapshot
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
import stages
from chat import context, reviews, sessions, tools
from fixture_project import A, B, C
from services import approvals as approvals_service
from services import items as items_service
from services import status as status_service

ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
CHAT_JS = STATIC / "chat.js"
APP_JS = STATIC / "app.js"
ITEMS_JS = PLUGINS / "items" / "screen.js"
DASH_JS = PLUGINS / "dashboard" / "screen.js"
U, V = "f0f0f0f1", "f0f0f0f2"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


def build(tmp_path: Path) -> Path:
    root = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", root / "ai" / "core")  # approve.py imports ai/core/src
    fx.git(root, "config", "user.name", "Fixture")
    fx.git(root, "config", "user.email", "fixture@example.invalid")
    fx.git(root, "config", "commit.gpgsign", "false")
    return root


@pytest.fixture
def root(tmp_path):
    return build(tmp_path)


def proposed_change(root: Path, uuid: str = U, commit: bool = True) -> str:
    """A change document with status proposed for uuid (stage change needs approval)."""
    path = create(root, "change", uuid)["path"]
    if commit:
        fx.git(root, "add", "-A", "ai/workspace")
        fx.git(root, "commit", "-q", "-m", f"change {uuid}")
    return path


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


async def post(client, path: str, body: dict, h: dict | None = None) -> tuple[int, dict]:
    r = await client.post(path, headers=post_headers() if h is None else h, json=body)
    return r.status, await r.json()


def events_of(root: Path, sid: str) -> list[dict]:
    path = root / "ai" / "chat" / "sessions" / f"{sid}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def review_id_in(messages: list[dict]) -> str:
    last = [m for m in messages if m["role"] == "user"][-1]["content"]
    return re.search(r"\(review (r-[0-9a-f]{8})\)", last).group(1)


def assessing(provider: StubProvider, recommendation: str = "approve", text: str = "Looks complete."):
    """A script step: the planner calls assess_approval for the review its request names."""
    return lambda _tools: tool_reply("assess_approval", {
        "review": review_id_in(provider.calls[-1]["messages"]), "recommendation": recommendation,
        "assessment": text})


def approvals_text(root: Path) -> bytes:
    path = root / "ai" / "approvals.yaml"
    return path.read_bytes() if path.exists() else b""


def head_message(root: Path) -> str:
    return fx.git(root, "log", "-1", "--format=%s").strip()


# --- T1 (FR-01) ---

def test_t1_approvals_of_work_items(root):
    prompt = root / "ai" / "workspace" / "prompt" / f"prompt-{B}-beta.md"
    prompt.write_text(prompt.read_text() + "\nEdited after the approval.\n")  # stale prompt approval
    found = items_service.items(root, MANIFEST)
    by = {i["uuid"]: i for i in found["items"]}
    assert by[A]["approvals"] == ["change"]           # missing change approval
    assert by[B]["approvals"] == ["prompt"]           # stale prompt approval; change approved
    assert by[C]["closed"] and by[C]["approvals"] == []  # closed item
    fixture_stage = items_service.item(root, MANIFEST, B)
    assert "change" not in fixture_stage["approvals"]


def test_t1_closed_item_has_none(root):
    item = stages.scan(str(root), MANIFEST).work_items[A]
    assert items_service.approval_stages(MANIFEST, item) == ["change"]
    assert items_service.approval_stages(MANIFEST, item, closed=True) == []


def test_t1_stage_without_its_document(root):
    """Amendment 1 (FR-01 (i)): the prompt stage needs approval but has no prompt document."""
    ok, text = approvals_service.run_approve(root, A, "change")
    assert ok, text
    item = stages.scan(str(root), MANIFEST).work_items[A]
    assert item.current_stage == "prompt"
    assert any(m.startswith("prompt: operator approval") for m in item.missing)
    assert items_service.item(root, MANIFEST, A)["approvals"] == []
    assert items_service.approval_stages(MANIFEST, item) == []


# --- T2 (FR-02) ---

def test_t2_open_review(server, root):
    path = proposed_change(root)
    (root / path).write_text((root / path).read_text() + "\n")  # uncommitted now
    provider = StubProvider()
    provider.script = [assessing(provider), text_reply("Assessed.")]
    app, svc = make_app(server, root, provider)

    async def go(client):
        out = {}
        out["first"] = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        await wait_idle(svc)
        out["again"] = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        out["not needed"] = await post(client, "/api/reviews", {"uuid": U, "stage": "prompt"})
        out["issue"] = await post(client, "/api/reviews", {"uuid": B, "stage": "change"})
        out["unknown"] = await post(client, "/api/reviews", {"uuid": "abcdef12", "stage": "change"})
        out["malformed"] = await post(client, "/api/reviews", {"uuid": "x", "stage": "change"})
        out["no token"] = await post(client, "/api/reviews", {"uuid": U, "stage": "change"},
                                     headers(Origin=ORIGIN))
        return out

    out = with_client(app, go)
    status, body = out["first"]
    assert status == 201 and body["reply"] and body["session"]["id"] == f"item-{U}"
    review = body["review"]
    assert re.fullmatch(r"r-[0-9a-f]{8}", review["id"]) and review["uuid"] == U and review["stage"] == "change"
    assert review["documents"] == [{"path": path, "committed": False}]
    assert isinstance(review["findings"], list) and review["engine"] is None
    assert review["planner"] is True and review["state"] == "open"
    assert out["again"][0] == 200 and out["again"][1]["review"]["id"] == review["id"]
    assert "reply" not in out["again"][1]
    assert out["not needed"][0] == 400 and out["not needed"][1]["field"] == "stage"
    assert out["issue"][0] == 400  # change of B is approved
    assert out["unknown"][0] == 404 and out["malformed"][0] == 404
    assert out["no token"][0] == 403

    events = events_of(root, f"item-{U}")
    kinds = [e["type"] for e in events]
    assert kinds.count("review") == 1 and kinds.count("assessment") == 1
    user = [e for e in events if e.get("role") == "user"]
    assert user[0]["content"] == (f"Please assess the change stage of {U} for approval (review {review['id']}) "
                                  f"and record it with assess_approval.")
    view = svc.view(f"item-{U}")
    card = next(e for e in view["events"] if e["type"] == "review")
    assert card["assessment"]["recommendation"] == "approve" and card["assessment"]["assessment"] == "Looks complete."
    assert card["review"]["state"] == "open" and card["approval"] is None


def test_t2_review_findings_from_the_linter(server, root, monkeypatch):
    path = proposed_change(root)
    other = f"ai/workspace/change/change-{A}-alpha.md"
    from services import writer
    monkeypatch.setattr(writer, "run_linter", lambda *a, **k: [
        f"WARN   [L1] {path}: a finding", f"ERROR  [L2] {other}: elsewhere"])
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        return await post(client, "/api/reviews", {"uuid": U, "stage": "change"})

    status, body = with_client(app, go)
    assert status == 201 and body["review"]["findings"] == [f"WARN   [L1] {path}: a finding"]
    assert body["review"]["documents"] == [{"path": path, "committed": True}]


def test_t2_without_a_planner(server, root):
    proposed_change(root)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        return await post(client, "/api/reviews", {"uuid": U, "stage": "change"})

    status, body = with_client(app, go)
    assert status == 201 and "reply" not in body and body["review"]["planner"] is False
    assert not [e for e in events_of(root, f"item-{U}") if e.get("type") == "message"]
    js = CHAT_JS.read_text()
    assert "'No planner model configured'" in js and "r.planner === false" in js


# --- T3 (FR-03) ---

def _review(svc, sid: str, uuid: str = U, stage: str = "change") -> str:
    svc.store.create(sid)
    review = {"id": reviews.new_review_id(), "uuid": uuid, "stage": stage, "documents": [], "findings": [],
              "engine": None, "planner": True, "state": "open"}
    # prompt-81d5b289 amendment 1 (f): bound to the current content, so a view does not supersede it
    review["binding"] = reviews.binding_of(svc.project_root, MANIFEST, {"uuid": uuid}, stage)
    reviews.record_review(svc.store, sid, review)
    return review["id"]


def test_t3_assess_approval(server, root):
    proposed_change(root)
    app, svc = make_app(server, root)
    sid, other = f"item-{U}", "project"
    rid = _review(svc, sid)
    foreign = _review(svc, other)
    closed = _review(svc, sid, stage="prompt")
    reviews.record_approval(svc.store, sid, closed, "approved", "approved and committed", None)
    before = snapshot(root)
    ts = tools.ToolSet(root, MANIFEST, None, None, None, svc._assessor(sid))

    def call(arguments):
        return asyncio.run(ts.dispatch("assess_approval", arguments))

    ok = call({"review": rid, "recommendation": "revise", "assessment": "Scope is unclear."})
    assert ok == f"Assessment recorded for review {rid}; the operator decides."
    again = call({"review": rid, "recommendation": "approve", "assessment": "Now fine."})
    assert again.startswith("Assessment recorded")
    assert call({"review": "r-00000000", "recommendation": "approve", "assessment": "x"}).startswith("Error: ")
    assert call({"review": foreign, "recommendation": "approve", "assessment": "x"}).startswith("Error: ")
    assert call({"review": closed, "recommendation": "approve", "assessment": "x"}).startswith("Error: ")
    bad = call({"review": rid, "recommendation": "approved", "assessment": "x"})
    assert bad.startswith("Error: ") and "recommendation" in bad
    assert call({"review": rid, "recommendation": "approve", "assessment": "x" * 4001}).startswith("Error: ")
    assert call({"review": rid, "recommendation": "approve", "assessment": " "}).startswith("Error: ")
    assert snapshot(root) == before  # nothing written to the project
    assessed = [e for e in events_of(root, sid) if e["type"] == "assessment"]
    assert [(e["review"], e["recommendation"]) for e in assessed] == [(rid, "revise"), (rid, "approve")]
    card = next(e for e in svc.view(sid)["events"] if e["type"] == "review" and e["review"]["id"] == rid)
    assert card["assessment"]["recommendation"] == "approve" and card["assessment"]["assessment"] == "Now fine."
    assert not [e for e in events_of(root, other) if e["type"] == "assessment"]
    no_session = tools.ToolSet(root, MANIFEST)
    assert asyncio.run(no_session.dispatch("assess_approval", {"review": rid, "recommendation": "approve",
                                                               "assessment": "x"})).startswith("Error: ")


# --- T4 (FR-03) ---

def test_t4_tool_offer(root):
    assert tools.GUI_TOOL_NAMES[-1] == "propose_document"
    assert tools.GUI_TOOL_NAMES.index("assess_approval") == tools.GUI_TOOL_NAMES.index("propose_document") - 1
    ts = tools.ToolSet(root, MANIFEST)
    names = [t["function"]["name"] for t in ts.offered]
    assert names == list(tools.GUI_TOOL_NAMES)
    spec = next(t["function"] for t in ts.offered if t["function"]["name"] == "assess_approval")
    assert "never approves" in spec["description"]
    params = spec["parameters"]
    assert params["required"] == ["review", "recommendation", "assessment"]
    assert params["properties"]["recommendation"]["enum"] == ["approve", "revise"]
    assert params["properties"]["assessment"]["maxLength"] == 4000


# --- T5 (FR-04) ---

def _open(client, uuid: str, stage: str):
    return post(client, "/api/reviews", {"uuid": uuid, "stage": stage})


def test_t5_approve_a_proposed_change(server, root):
    path = proposed_change(root)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, U, "change")
        rid, sid = body["review"]["id"], body["session"]["id"]
        return rid, sid, await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                               "review": rid})

    rid, sid, (status, body) = with_client(app, go)
    assert status == 200, body
    assert body["message"].startswith(f"approved and committed: {U} change")
    assert body["status_set"] == {"path": path, "field": "change_info.status", "value": "approved"}
    from docs import first_yaml_block
    block = first_yaml_block(root / path)
    assert block["change_info"]["status"] == "approved"
    assert block["version_history"][-1]["changes"] == ["Status set to approved for approval (operator)"]
    assert head_message(root) == f"approve: {U} change"
    assert fx.git(root, "show", "--name-only", "--format=", "HEAD").split() == ["ai/approvals.yaml"]
    assert "change" not in items_service.item(root, MANIFEST, U)["approvals"]
    events = events_of(root, sid)
    approval = [e for e in events if e["type"] == "approval"]
    assert len(approval) == 1 and approval[0]["state"] == "approved" and approval[0]["review"] == rid
    assert approval[0]["status_set"] == body["status_set"]
    card = next(e for e in body["view"]["events"] if e["type"] == "review")
    assert card["review"]["state"] == "approved" and card["approval"]["state"] == "approved"


# --- T6 (FR-04) ---

def _hook(root: Path) -> None:
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'hook refused' >&2\nexit 1\n")
    hook.chmod(0o755)


@pytest.mark.parametrize("how", ["hook", "timeout"])
def test_t6_failing_approval_is_undone(server, root, monkeypatch, how):
    path = proposed_change(root)
    before_doc = (root / path).read_bytes()
    before_approvals = approvals_text(root)
    head = fx.git(root, "rev-parse", "HEAD")
    if how == "hook":
        _hook(root)
    else:
        monkeypatch.setattr(approvals_service, "APPROVE_TIMEOUT", 0.001)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, U, "change")
        rid, sid = body["review"]["id"], body["session"]["id"]
        return rid, sid, await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                               "review": rid})

    rid, sid, (status, body) = with_client(app, go)
    assert status == 422
    if how == "hook":
        assert body["error"].startswith("git failed") and "hook refused" in body["message"]
    else:
        assert body["error"] == "approve.py did not finish within 0.001 s"
    assert (root / path).read_bytes() == before_doc  # status restored byte for byte
    assert approvals_text(root) == before_approvals and fx.git(root, "rev-parse", "HEAD") == head
    approval = [e for e in events_of(root, sid) if e["type"] == "approval"]
    assert len(approval) == 1 and approval[0]["state"] == "failed" and approval[0]["status_set"] is None
    view = svc.view(sid)
    card = next(e for e in view["events"] if e["type"] == "review")
    assert card["review"]["state"] == "open" and card["approval"]["state"] == "failed"
    assert "change" in items_service.item(root, MANIFEST, U)["approvals"]


def test_t6_linter_error_on_the_status(server, root, monkeypatch):
    path = proposed_change(root)
    before = (root / path).read_bytes()
    from services import writer
    monkeypatch.setattr(writer, "run_linter", lambda *a, **k: [f"ERROR  [X] {path}: refused"])
    ran = []
    monkeypatch.setattr(approvals_service, "run_approve", lambda *a, **k: ran.append(a) or (True, "x"))
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, U, "change")
        rid, sid = body["review"]["id"], body["session"]["id"]
        return sid, await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                          "review": rid})

    sid, (status, body) = with_client(app, go)
    assert status == 422 and body["findings"] == [f"ERROR  [X] {path}: refused"]
    assert (root / path).read_bytes() == before and ran == []
    assert not [e for e in events_of(root, sid) if e["type"] == "approval"]


# --- T7 (FR-04) ---

def test_t7_prompt_with_an_uncommitted_file(server, root):
    fields = {**VALID["prompt"]["fields"], "source_ref": "design-7d400678"}  # design_sourced path
    path = create(root, "prompt", V, fields=fields)["path"]  # not committed
    assert items_service.item(root, MANIFEST, V)["approvals"] == ["prompt"]
    before = (root / path).read_bytes()
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, V, "prompt")
        rid, sid = body["review"]["id"], body["session"]["id"]
        return body["review"], await post(client, "/api/approvals", {"uuid": V, "stage": "prompt",
                                                                     "session": sid, "review": rid})

    review, (status, body) = with_client(app, go)
    assert review["documents"] == [{"path": path, "committed": False}]
    assert status == 200 and body["status_set"] is None
    assert (root / path).read_bytes() == before
    recorded = stages.committed_approvals(str(root))[(V, "prompt")]
    assert recorded == {os.path.relpath(path, "ai/workspace"): stages.blob_hash(str(root / path))}


# --- T8 (FR-04) ---

def test_t8_refusals(server, root):
    proposed_change(root)
    proposed_change(root, V)
    gate = asyncio.Event()
    provider = StubProvider(gate=gate)
    app, svc = make_app(server, root, provider)

    async def go(client):
        out = {}
        _, a = await _open(client, U, "change")        # starts a reply, held at the gate
        rid, sid = a["review"]["id"], a["session"]["id"]
        body = {"uuid": U, "stage": "change", "session": sid, "review": rid}
        out["running"] = await post(client, "/api/approvals", body)
        gate.set()
        await wait_idle(svc)
        out["no token"] = await post(client, "/api/approvals", body, headers(Origin=ORIGIN))
        out["wrong session"] = await post(client, "/api/approvals", {**body, "session": "project"})
        out["bad session"] = await post(client, "/api/approvals", {**body, "session": "x"})
        out["unknown review"] = await post(client, "/api/approvals", {**body, "review": "r-00000000"})
        out["wrong stage"] = await post(client, "/api/approvals", {**body, "stage": "prompt"})
        out["wrong uuid"] = await post(client, "/api/approvals", {**body, "uuid": V})
        # approved meanwhile in a terminal: the stage no longer needs approval
        proc = await asyncio.to_thread(
            approvals_service.run_approve, root, U, "change")
        out["terminal"] = proc
        out["no longer"] = await post(client, "/api/approvals", body)
        _, b = await _open(client, V, "change")
        await wait_idle(svc)
        body_v = {"uuid": V, "stage": "change", "session": b["session"]["id"], "review": b["review"]["id"]}
        out["approved"] = await post(client, "/api/approvals", body_v)
        out["closed"] = await post(client, "/api/approvals", body_v)
        return out

    out = with_client(app, go)
    assert out["running"][0] == 409
    assert out["no token"][0] == 403
    assert out["wrong session"][0] == 404 and out["bad session"][0] == 404
    assert out["unknown review"][0] == 404
    assert out["wrong stage"][0] == 409 and out["wrong uuid"][0] == 409
    assert out["terminal"][0] is True  # approve.py itself, as the operator would run it
    # prompt-81d5b289 amendment 1 (d), FR-01: the change is still proposed after approve.py in a
    # terminal, so Approve of the open review sets the status (the 409 path: T2 of change-81d5b289)
    assert out["no longer"][0] == 200, out["no longer"]
    assert out["no longer"][1]["status_set"]["value"] == "approved"
    assert out["approved"][0] == 200, out["approved"]
    assert out["closed"][0] == 409 and "approved, not open" in out["closed"][1]["error"]


# --- T9 (FR-01 (ii), FR-05; amendment 1) ---

def _run_record(root: Path, task_uuid: str, complete: bool) -> None:
    """An ended engine run of the prompt of task_uuid; .complete (SHIP) when complete."""
    state = root / "ai" / "state"
    state.mkdir(exist_ok=True)
    record = {"pid": 2 ** 22 + 1, "started": "2020-01-01T09:00:00+00:00", "ended": "2020-01-01T09:30:00+00:00",
              "task_file": f"ai/workspace/prompt/prompt-{task_uuid}-beta.md", "rc": 0}
    (state / "run.json").write_text(json.dumps(record))
    if complete:
        (state / ".complete").write_text("SHIP\n")


@pytest.mark.parametrize("case", ["other item", "ended"])
def test_t9_accept_not_listed(root, case):
    _run_record(root, A if case == "other item" else B, complete=case != "ended")
    expected = "ship" if case == "other item" else "ended"
    import engine_control, paths
    assert engine_control.engine_state(paths.state_dir(root))["status"] == expected
    found = items_service.item(root, MANIFEST, B)
    assert found["current_stage"] == "implement" and found["approvals"] == []


def test_t9_acceptance_after_ship(server, root):
    _run_record(root, B, complete=True)
    found = items_service.item(root, MANIFEST, B)
    assert found["current_stage"] == "implement" and found["approvals"] == ["accept"]
    assert items_service.item(root, MANIFEST, A)["approvals"] == ["change"]  # not named by the run
    app, svc = make_app(server, root, planner=False)
    hub = app[server.HUB_KEY]
    manifest_fn = lambda: MANIFEST  # noqa: E731
    cached = {}

    async def go(client):
        status, body = await _open(client, B, "accept")
        rid, sid = body["review"]["id"], body["session"]["id"]
        cached["before"] = items_service.find(items_service.cached_items(root, hub, manifest_fn), B)
        out = await post(client, "/api/approvals", {"uuid": B, "stage": "accept", "session": sid, "review": rid})
        cached["after"] = items_service.find(items_service.cached_items(root, hub, manifest_fn), B)
        return status, body["review"], out

    status, review, (astatus, abody) = with_client(app, go)
    # only ai/approvals.yaml changed: the route's state event renews the cached work items
    assert cached["before"]["current_stage"] == "implement" and cached["after"]["current_stage"] is None
    assert status == 201
    assert review["documents"] == [] and review["findings"] == []
    assert review["engine"] == {"status": "ship", "rc": 0}
    assert astatus == 200, abody
    assert abody["message"].startswith(f"approved and committed: {B} accept") and abody["status_set"] is None
    assert head_message(root) == f"approve: {B} accept"
    assert stages.committed_approvals(str(root))[(B, "accept")] == {}  # no hashes
    after = items_service.item(root, MANIFEST, B)
    assert after["current_stage"] is None and after["approvals"] == []
    assert after["next_action"]["what"] == "Complete"


# --- T10 (FR-08) ---

def test_t10_dashboard_entries(server, root):
    proposed_change(root)
    app, svc = make_app(server, root, planner=False)
    rid = _review(svc, f"item-{U}")
    from chat import proposals
    from proposal_support import args
    pids = []  # change-94f50b11 (FR-04): the proposal ids the entries carry
    for a in (args("issue", None), {"op": "group", "doc": "change", "uuid": U, "summary": "Revise notes.",
                                    "groups": {"notes": "More."}}):
        proposal, problems = proposals.validate(root, MANIFEST, a)
        assert problems == [], problems
        pids.append(proposals.record(svc.store, "project", proposal))
    (root / "ai" / "state").mkdir(exist_ok=True)
    (root / "ai" / "state" / "BLOCKED.md").write_text("# BLOCKED\n")
    d = status_service.dashboard(root, MANIFEST)
    waiting = d["waiting"]
    kinds = [w["kind"] for w in waiting]
    # after the approval (A, U) and ready (B) entries, before the blocked entry
    # (prompt-81d5b289 amendment 1 (e): the approval entry of U from the FR-02 next action)
    assert kinds == ["approval", "approval", "ready", "review", "proposal", "proposal", "blocked", "uncommitted"]
    assert waiting[3] == {"kind": "review", "uuid": U, "review": rid, "text": f"Review open: change of {U} Fix export paging"}
    change_path = items_service.item(root, MANIFEST, U)["documents"][0]["path"]
    assert waiting[4] == {"kind": "proposal", "uuid": U, "path": change_path, "proposal": pids[1],
                          "text": f"Proposal pending: change of {U}"}
    assert waiting[5] == {"kind": "proposal", "uuid": None, "path": None, "proposal": pids[0],
                          "text": "Proposal pending: issue of new work item"}
    reviews.record_approval(svc.store, f"item-{U}", rid, "approved", "ok", None)
    assert "review" not in [w["kind"] for w in status_service.dashboard(root, MANIFEST)["waiting"]]


def test_t10_cached_dashboard_reads_sessions(server, root):
    app, svc = make_app(server, root, planner=False)
    hub = app[server.HUB_KEY]
    manifest_fn = lambda: MANIFEST  # noqa: E731
    first = status_service.cached_dashboard(root, hub, manifest_fn)
    assert "review" not in [w["kind"] for w in first["waiting"]]
    rid_a = _review(svc, f"item-{A}", uuid=A)  # change-94f50b11 (FR-04): the entry's review id
    second = status_service.cached_dashboard(root, hub, manifest_fn)
    assert [w for w in second["waiting"] if w["kind"] == "review"] == [
        {"kind": "review", "uuid": A, "review": rid_a, "text": f"Review open: change of {A} Alpha title"}]


def test_t10_without_sessions_unchanged(tmp_path):
    root = fx.build(tmp_path / "proj", MANIFEST)
    d = status_service.dashboard(root, MANIFEST)
    assert [w["kind"] for w in d["waiting"]] == ["approval", "ready"]


# --- T11 (FR-09) ---

def _at(second: int) -> str:
    return f"2026-12-08T10:00:{second:02d}+00:00"


def test_t11_build_after_review_events():
    rid = "r-0000abcd"
    review = {"id": rid, "uuid": U, "stage": "change", "documents": [], "findings": [], "engine": None,
              "planner": True, "state": "open"}
    request = reviews.request_message("change", U, rid)
    events = [
        {"type": "review", "id": "e-1", "review": review, "time": _at(1)},
        {"type": "message", "role": "user", "content": request, "time": _at(2), "id": "e-2"},
        {"type": "assessment", "id": "e-3", "review": rid, "recommendation": "approve", "assessment": "Fine.",
         "time": _at(3)},
        {"type": "message", "role": "assistant", "content": "Recorded.", "time": _at(4), "id": "e-4"},
        {"type": "approval", "id": "e-5", "review": rid, "state": "failed",
         "message": "git failed (add --): hook\nmore", "status_set": None, "time": _at(5)},
        {"type": "approval", "id": "e-6", "review": rid, "state": "approved", "message": "approved and committed",
         "status_set": None, "time": _at(6)},
        {"type": "message", "role": "user", "content": "Thanks.", "time": _at(7), "id": "e-7"},
    ]
    built = context.build(None, "block", events, 32768)
    msgs = built["messages"]
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    assert all(m["content"] == "block" for m in msgs if m["role"] == "system")
    assert msgs[1]["content"] == request  # the review event adds no line
    assert msgs[3]["content"] == (f"Approval of change of {U}: failed: git failed (add --): hook\n"
                                  f"Approval of change of {U}: approved\n\nThanks.")


# --- T12 (FR-06, FR-07, FR-08) ---

def test_t12_static_checks():
    chat = CHAT_JS.read_text()
    assert "change-6e97d1c0" in chat
    for text in ("`Review: ${r.stage || ''} of ${r.uuid || ''}`", "'Approve'", "'committed'", "'uncommitted'",
                 "Uncommitted documents: the approval records them as they are now. Commit them afterwards; "
                 "the change document’s status change, if any, is also left to commit.",
                 "'No linter findings'", "'Waiting for the planner’s assessment'", "'No planner model configured'",
                 "post('/api/approvals', { uuid: r.uuid, stage: r.stage, session: state.current, review: r.id })",
                 "open('docs', { path })", "if (e.type === 'review')"):
        assert text in chat, text
    # change-94f50b11 (FR-01): Approve is disabled through runBusy (busyButton)
    assert "if (st === 'open' && !running)" in chat and "const approve = busyButton('Approve'," in chat
    items = ITEMS_JS.read_text()
    assert "change-6e97d1c0" in items and "'Review and approve'" in items
    assert "await api.post('/api/reviews', { uuid: item.uuid, stage });" in items
    assert "await api.openPlannerSession(item.uuid);" in items
    assert "!item.closed && (item.approvals || []).includes(c.stage)" in items
    dash = DASH_JS.read_text()
    assert "change-6e97d1c0" in dash and "entry.kind === 'review'" in dash and "entry.kind === 'proposal'" in dash
    # change-94f50b11 (FR-04): the review entry passes its review id; a proposal without a path its id
    assert "api.openPlannerSession(entry.uuid, { review: entry.review })" in dash
    assert "api.open('docs', entry.path ? { path: entry.path } : (entry.proposal ? { proposal: entry.proposal } : undefined))" in dash
    for text in (chat, items, dash):
        assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
        assert ".style." not in text and "setAttribute('style'" not in text
        assert "<script" not in text and "eval(" not in text and "new Function" not in text
        assert not re.search(r"https?://", text)
    app_js = APP_JS.read_text()  # amendment 1: the shell passes open to initChat
    assert "open: (id, params) => select(id, params) });" in app_js and "change-6e97d1c0" in app_js
    css = (STATIC / "app.css").read_text()
    assert ".msg.prop.review" in css and ".rassess" in css
