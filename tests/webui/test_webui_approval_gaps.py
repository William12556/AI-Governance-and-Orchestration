"""Approval workflow gaps (change-81d5b289; prompt-81d5b289 T1 to T10, amendment 1).

Re-approval after a status reset (FR-01), the next action (FR-02), review
binding and superseded reviews (FR-03, FR-04), the engine result and evidence
in the context block (FR-05, FR-06), the approve.py pointer and the review
request origin (FR-07), status_undone (FR-08) and the chat.js rendering
(FR-07 (c), FR-08, FR-09). The fixture project of test_webui_approvals.py:
the real linter and the real ai/engine/src/approve.py.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest
import yaml

from chat_support import StubProvider, text_reply
from proposal_support import MANIFEST, VALID, args, create
from test_webui_approvals import (CHAT_JS, U, V, _hook, _open, _run_record, approvals_text, build,
                                  events_of, make_app, post, proposed_change, wait_idle)
from webui_support import with_client

import fixture_project as fx
import stages
from chat import context, profiles, proposals, reviews, tools
from fixture_project import A, B, C
from services import approvals as approvals_service
from services import items as items_service
from services import writer

POINTER = "(the operator approves with Review and approve in the GUI)"


@pytest.fixture
def root(tmp_path):
    return build(tmp_path)


def entries(root: Path, uuid: str, stage: str) -> int:
    """The number of approvals.yaml entries for uuid and stage."""
    text = approvals_text(root).decode()
    data = yaml.safe_load(text) if text else None
    found = data.get("approvals") if isinstance(data, dict) else data
    return sum(1 for e in found or [] if str(e.get("uuid")) == uuid and e.get("stage") == stage)


def doc_status(root: Path, path: str) -> str:
    from docs import first_yaml_block
    return first_yaml_block(root / path)["change_info"]["status"]


def revise_group(root: Path, uuid: str = U) -> dict:
    """Accept a group revision of the change of uuid (writer path: an approved status is reset)."""
    proposal, problems = proposals.validate(root, MANIFEST, {
        "op": "group", "doc": "change", "uuid": uuid, "summary": "Revise scope.",
        "groups": {"scope": {"summary": "Revised scope."}}})
    assert problems == [], problems
    return writer.apply(root, MANIFEST, proposal, "p-0000000a")


async def approve_via_gui(client, uuid: str, stage: str) -> tuple[str, str, tuple[int, dict]]:
    _, body = await _open(client, uuid, stage)
    rid, sid = body["review"]["id"], body["session"]["id"]
    return rid, sid, await post(client, "/api/approvals", {"uuid": uuid, "stage": stage, "session": sid,
                                                           "review": rid})


# --- T1 (FR-01) ---

def test_t1_reapproval_after_status_reset(server, root):
    path = proposed_change(root)
    app, svc = make_app(server, root, planner=False)
    out = {}

    async def go(client):
        out["first"] = await approve_via_gui(client, U, "change")
        out["reset"] = await asyncio.to_thread(revise_group, root)
        out["listed"] = items_service.item(root, MANIFEST, U)
        out["second"] = await approve_via_gui(client, U, "change")

    with_client(app, go)
    assert out["first"][2][0] == 200, out["first"]
    assert out["reset"]["status_reset"] == {"field": "change_info.status", "from": "approved", "to": "proposed"}
    assert out["listed"]["approvals"] == ["change"] and out["listed"]["current_stage"] == "change"
    status, body = out["second"][2]
    assert status == 200, body
    assert body["status_set"] == {"path": path, "field": "change_info.status", "value": "approved"}
    assert doc_status(root, path) == "approved"
    from docs import first_yaml_block
    history = first_yaml_block(root / path)["version_history"]
    assert history[-1]["changes"] == ["Status set to approved for approval (operator)"]
    assert entries(root, U, "change") == 2
    after = items_service.item(root, MANIFEST, U)
    assert after["approvals"] == [] and after["current_stage"] != "change"


# --- T2 (FR-01; amendment 1) ---

def test_t2_not_listed(root):
    # a closed item with a proposed change
    fx.write(root, f"ai/workspace/change/closed/change-{C}-gamma.md",
             fx.doc("change_info", title="Gamma change", status="proposed"))
    closed = items_service.item(root, MANIFEST, C)
    assert closed["closed"] and closed["approvals"] == []
    # a change with a status other than proposed and a recorded approval
    create(root, "change", U, fields={**VALID["change"]["fields"], "status": "approved"})
    ok, text = approvals_service.run_approve(root, U, "change")
    assert ok, text
    assert "change" not in items_service.item(root, MANIFEST, U)["approvals"]


def test_t2_terminal_approval_of_a_proposed_change(server, root):
    path = proposed_change(root)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, U, "change")
        rid, sid = body["review"]["id"], body["session"]["id"]
        ok = await asyncio.to_thread(approvals_service.run_approve, root, U, "change")
        listed = items_service.item(root, MANIFEST, U)["approvals"]
        return ok, listed, await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                                 "review": rid})

    (ok, _), listed, (status, body) = with_client(app, go)
    assert ok is True and listed == ["change"]  # still proposed: listed (amendment 1)
    assert status == 200, body
    assert body["status_set"]["value"] == "approved" and doc_status(root, path) == "approved"
    assert entries(root, U, "change") == 2


def test_t2_terminal_approval_of_a_prompt(server, root, monkeypatch):
    fields = {**VALID["prompt"]["fields"], "source_ref": "design-7d400678"}
    create(root, "prompt", V, fields=fields)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, V, "prompt")
        rid, sid = body["review"]["id"], body["session"]["id"]
        ok = await asyncio.to_thread(approvals_service.run_approve, root, V, "prompt")
        listed = items_service.item(root, MANIFEST, V)["approvals"]
        return ok, listed, await post(client, "/api/approvals", {"uuid": V, "stage": "prompt", "session": sid,
                                                                 "review": rid})

    (ok, _), listed, (status, body) = with_client(app, go)
    assert ok is True and listed == []
    assert status == 409 and "no longer needs approval" in body["error"]
    assert entries(root, V, "prompt") == 1


# --- T3 (FR-02) ---

def test_t3_next_action(root):
    proposed_change(root)                                   # U: proposed, no approval
    _run_record(root, B, complete=True)                     # B: SHIP naming it, loop stage current
    create(root, "issue", V)                                # V: no change document
    by = {i["uuid"]: i for i in items_service.items(root, MANIFEST)["items"]}
    assert by[U]["next_action"] == {"who": "You", "what": "approve change"}
    assert by[V]["next_action"] == {"who": "Planner", "what": "write the change document"}
    assert by[B]["next_action"] == {"who": "You", "what": "approve accept"}
    assert by[C]["next_action"] == {"who": "", "what": "Complete"}


def test_t3_next_action_after_a_reset(root):
    create(root, "change", U, fields={**VALID["change"]["fields"], "status": "approved"})
    ok, text = approvals_service.run_approve(root, U, "change")
    assert ok, text
    assert items_service.item(root, MANIFEST, U)["next_action"]["what"] != "approve change"
    revise_group(root)
    assert items_service.item(root, MANIFEST, U)["next_action"] == {"who": "You", "what": "approve change"}


def test_t3_complete_the_document(root):
    fx.write(root, f"ai/workspace/change/change-{A}-alpha.md", fx.doc("change_info", title="Alpha", status="draft"))
    ok, text = approvals_service.run_approve(root, A, "change")  # no approval entry: the document entry is first
    assert ok, text
    item = stages.scan(str(root), MANIFEST).work_items[A]
    assert item.missing[0].startswith("change: document")
    assert items_service.item(root, MANIFEST, A)["next_action"] == {
        "who": "Planner", "what": "complete the change document (status draft)"}


# --- T4 (FR-03, FR-04) ---

def change_rel(path: str) -> str:
    return path[len("ai/workspace/"):]


def test_t4_view_supersedes_a_changed_review(server, root):
    path = proposed_change(root)
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        _, body = await _open(client, U, "change")
        return body["review"], body["session"]["id"]

    review, sid = with_client(app, go)
    assert review["binding"] == {"documents": {change_rel(path): stages.blob_hash(str(root / path))}}
    assert svc.view(sid)["events"][0]["review"]["state"] == "open"  # unchanged: stays open
    (root / path).write_text((root / path).read_text() + "\nEdited.\n")
    view = svc.view(sid)
    card = next(e for e in view["events"] if e["type"] == "review")
    assert card["review"]["state"] == "superseded"
    assert card["superseded"]["reason"] == f"changed: {change_rel(path)}"
    sup = [e for e in events_of(root, sid) if e["type"] == "supersede"]
    assert len(sup) == 1 and sup[0]["review"] == review["id"] and sup[0]["reason"] == f"changed: {change_rel(path)}"
    assert re.fullmatch(r"e-[0-9a-f]{8}", sup[0]["id"]) and sup[0]["time"]
    svc.view(sid)
    assert len([e for e in events_of(root, sid) if e["type"] == "supersede"]) == 1  # once
    assert reviews.open_review(events_of(root, sid), U, "change") is None


def test_t4_open_review_and_approve_of_a_changed_review(server, root, monkeypatch):
    path = proposed_change(root)
    provider = StubProvider()
    provider.script = [text_reply("Noted."), text_reply("Noted again.")]
    app, svc = make_app(server, root, provider)
    ran = []
    monkeypatch.setattr(approvals_service, "run_approve", lambda *a, **k: ran.append(a) or (True, "spy"))
    out = {}

    async def go(client):
        _, first = await _open(client, U, "change")
        await wait_idle(svc)
        rid, sid = first["review"]["id"], first["session"]["id"]
        (root / path).write_text((root / path).read_text() + "\nEdited.\n")
        out["again"] = await _open(client, U, "change")   # FR-04 (b)
        await wait_idle(svc)
        out["first"] = await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                             "review": rid})
        rid2 = out["again"][1]["review"]["id"]
        (root / path).write_text((root / path).read_text() + "\nEdited twice.\n")
        out["doc"] = (root / path).read_bytes()
        out["approvals"] = approvals_text(root)
        out["second"] = await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid,
                                                              "review": rid2})  # FR-04 (c), no view before
        return rid, rid2, sid

    rid, rid2, sid = with_client(app, go)
    status, body = out["again"]
    assert status == 201 and body["review"]["id"] != rid and body["reply"]
    events = events_of(root, sid)
    requests = [e for e in events if e.get("role") == "user"]
    assert [e["content"] for e in requests][-1] == reviews.request_message("change", U, rid2)
    sup = [e for e in events if e["type"] == "supersede"]
    assert [(e["review"], e["reason"]) for e in sup] == [(rid, f"changed: {change_rel(path)}"),
                                                          (rid2, f"changed: {change_rel(path)}")]
    assert out["first"][0] == 409 and "superseded" in out["first"][1]["error"]
    assert out["second"][0] == 409
    assert out["second"][1]["error"] == (f"review {rid2} is superseded: changed: {change_rel(path)}; "
                                         f"open a new review with Review and approve")
    assert ran == []                                         # approve.py not run
    assert (root / path).read_bytes() == out["doc"] and approvals_text(root) == out["approvals"]
    assert not [e for e in events_of(root, sid) if e["type"] == "approval"]
    states = {e["review"]["id"]: e["review"]["state"] for e in svc.view(sid)["events"] if e["type"] == "review"}
    assert states == {rid: "superseded", rid2: "superseded"}


# --- T5 (FR-03, FR-04) ---

def _shipped(root: Path, summary: str = "Worker summary.\n") -> Path:
    _run_record(root, B, complete=True)
    state = root / "ai" / "state"
    (state / "work-summary.txt").write_text(summary)
    return state


@pytest.mark.parametrize("case", ["unchanged", "summary", "rc", "ended"])
def test_t5_accept_review_binding(server, root, case):
    state = _shipped(root)
    app, svc = make_app(server, root, planner=False)
    expected = {"unchanged": None, "summary": "engine evidence changed", "rc": "engine state changed",
                "ended": "the stage no longer needs approval"}[case]  # ended: rule (ii) lists accept no more
    out = {}

    def alter() -> None:
        record = json.loads((state / "run.json").read_text())
        if case == "summary":
            (state / "work-summary.txt").write_text("Rewritten summary.\n")
        elif case == "rc":
            (state / "run.json").write_text(json.dumps({**record, "rc": 1}))
        elif case == "ended":
            (state / "run.json").write_text(json.dumps({**record, "started": "2099-01-01T00:00:00+00:00"}))
            out["current"] = reviews.binding_of(root, MANIFEST, {"uuid": B}, "accept")

    async def go(client):
        _, body = await _open(client, B, "accept")
        review, sid = body["review"], body["session"]["id"]
        await asyncio.to_thread(alter)
        view = await asyncio.to_thread(svc.view, sid)
        out["card"] = next(e for e in view["events"] if e["type"] == "review")
        if expected is None:
            out["approve"] = await post(client, "/api/approvals", {"uuid": B, "stage": "accept", "session": sid,
                                                                   "review": review["id"]})
        return review

    review = with_client(app, go)
    assert review["binding"] == {"engine": {"status": "ship", "rc": 0},
                                 "files": {"work-summary.txt": stages.blob_hash_bytes(b"Worker summary.\n"),
                                           "awaiting-approval.md": None}}
    card = out["card"]
    if expected is None:
        assert card["review"]["state"] == "open" and card["superseded"] is None
        assert out["approve"][0] == 200, out["approve"]
    else:
        assert card["review"]["state"] == "superseded" and card["superseded"]["reason"] == expected
    if case == "ended":
        assert out["current"]["engine"]["status"] == "ended"
        assert reviews.changed(review, out["current"]) == "engine state changed"


def test_t5_changed_reasons():
    bound = {"binding": {"documents": {"a.md": "1", "b.md": "2", "c.md": "3"}}}
    assert reviews.changed(bound, {"documents": {"a.md": "1", "b.md": "2", "c.md": "3"}}) is None
    assert reviews.changed(bound, {"documents": {"b.md": "9", "a.md": "8", "d.md": "4"}}) == \
        "changed: a.md, b.md; added: d.md; removed: c.md"
    engine = {"binding": {"engine": {"status": "ship", "rc": 0}, "files": {"work-summary.txt": "1"}}}
    assert reviews.changed(engine, {"engine": {"status": "ship", "rc": 0}, "files": {"work-summary.txt": "2"}}) \
        == "engine evidence changed"
    assert reviews.changed(engine, {"engine": {"status": "ended", "rc": 0}, "files": {"work-summary.txt": "1"}}) \
        == "engine state changed"
    assert reviews.changed({}, {"documents": {}}) == "opened before document binding"


# --- T6 (FR-03) ---

def test_t6_review_without_binding(server, root, monkeypatch):
    proposed_change(root)
    app, svc = make_app(server, root, planner=False)
    sid = f"item-{U}"
    svc.store.create(sid)
    rid = reviews.new_review_id()
    reviews.record_review(svc.store, sid, {"id": rid, "uuid": U, "stage": "change", "documents": [],
                                           "findings": [], "engine": None, "planner": False, "state": "open"})
    ran = []
    monkeypatch.setattr(approvals_service, "run_approve", lambda *a, **k: ran.append(a) or (True, "spy"))
    card = next(e for e in svc.view(sid)["events"] if e["type"] == "review")
    assert card["review"]["state"] == "superseded"
    assert card["superseded"]["reason"] == "opened before document binding"

    async def go(client):
        return await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid, "review": rid})

    status, body = with_client(app, go)
    assert status == 409 and "superseded" in body["error"] and ran == []


def test_t6_approve_refuses_unbound_review_without_view(server, root, monkeypatch):
    proposed_change(root)
    app, svc = make_app(server, root, planner=False)
    sid = f"item-{U}"
    svc.store.create(sid)
    rid = reviews.new_review_id()
    reviews.record_review(svc.store, sid, {"id": rid, "uuid": U, "stage": "change", "documents": [],
                                           "findings": [], "engine": None, "planner": False, "state": "open"})
    ran = []
    monkeypatch.setattr(approvals_service, "run_approve", lambda *a, **k: ran.append(a) or (True, "spy"))

    async def go(client):
        return await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": sid, "review": rid})

    status, body = with_client(app, go)
    assert status == 409 and body["error"] == (f"review {rid} is superseded: opened before document binding; "
                                               f"open a new review with Review and approve")
    assert ran == []


# --- T7 (FR-05, FR-06) ---

def test_t7_engine_and_evidence_in_the_context_block(root):
    _shipped(root, "S" * 9000)
    b = context.item_status(root, MANIFEST, B)
    block = context.context_block(root, MANIFEST, b)
    lines = block.splitlines()
    i = lines.index(f"Next action: You: approve accept")
    assert lines[i + 1] == "Engine: ship (rc 0), run of this work item"
    assert lines[i + 2] == "Approvals pending: accept"
    assert "\nEngine run evidence (state folder):\nwork-summary.txt:\n" + "S" * 8000 + \
        "\n[work-summary.txt truncated after 8000 characters]\nawaiting-approval.md: absent" in block
    assert lines[lines.index("Engine run evidence (state folder):") - 1] == ""
    assert "S" * 8001 not in block
    a = context.item_status(root, MANIFEST, A)
    other = context.context_block(root, MANIFEST, a)
    assert "Engine:" not in other and "Engine run evidence" not in other
    assert "Approvals pending: change" in other
    ts = tools.ToolSet(root, MANIFEST)
    assert json.loads(ts._work_status(B))["engine"] == {"status": "ship", "rc": 0}
    assert json.loads(ts._work_status(A))["engine"] is None
    spec = next(t["function"] for t in ts.offered if t["function"]["name"] == "work_status")
    assert spec["description"] == (
        "Stage report of one work item (uuid) or of all open work items: current stage, next action, "
        "stages that need the operator's approval, the engine result of a run that names the item, "
        "stage chips, documents. Computed from the project files.")


def test_t7_evidence_both_files(root):
    state = _shipped(root, "Summary.\n")
    (state / "awaiting-approval.md").write_text("# Awaiting\n")
    block = context.context_block(root, MANIFEST, context.item_status(root, MANIFEST, B))
    assert "work-summary.txt:\nSummary.\n\nawaiting-approval.md:\n# Awaiting\n" in block


# --- T8 (FR-07) ---

def test_t8_approve_py_pointer(root):
    prompt = root / "ai" / "workspace" / "prompt" / f"prompt-{B}-beta.md"
    prompt.write_text(prompt.read_text() + "\nEdited after the approval.\n")  # stale prompt approval
    for uuid in (A, B):
        item = context.item_status(root, MANIFEST, uuid)
        assert any("python ai/engine/src/approve.py" in m for m in item["missing"])  # stages.py unchanged
        block = context.context_block(root, MANIFEST, item)
        assert "python ai/engine/src/approve.py" not in block and POINTER in block
    b = context.context_block(root, MANIFEST, context.item_status(root, MANIFEST, B))
    assert "review and re-approve" not in b
    assert f"- prompt: the approval does not match the current documents (changed: " in b
    assert b.count(POINTER) == 1
    a =context.context_block(root, MANIFEST, context.item_status(root, MANIFEST, A))
    assert f"- change: operator approval {POINTER}" in a


def test_t8_review_request_origin(server, root):
    proposed_change(root)
    provider = StubProvider()
    provider.script = [text_reply("Noted.")]
    app, svc = make_app(server, root, provider)

    async def go(client):
        _, body = await _open(client, U, "change")
        await wait_idle(svc)
        sid = body["session"]["id"]
        request = next(e for e in events_of(root, sid) if e.get("role") == "user")
        base = f"/api/chat/sessions/{sid}"
        edit = await post(client, f"{base}/edit", {"event": request["id"]})
        delete = await post(client, f"{base}/delete", {"event": request["id"]})
        return sid, request, edit, delete

    sid, request, edit, delete = with_client(app, go)
    assert request["origin"] == "review"
    assert edit[0] == 400 and edit[1]["error"] == "a review request cannot be edited or deleted"
    assert delete[0] == 400 and delete[1]["error"] == "a review request cannot be edited or deleted"
    assert context.to_openai(request) == {"role": "user", "content": request["content"]}
    assert [e for e in events_of(root, sid) if e.get("type") == "delete"] == []


def test_t8_planner_profile():
    text = (Path(MANIFEST.model_dir) / "planner-profile.yaml").read_text()
    assert ("  - You never approve. The operator approves with Review and approve in the\n"
            "    web GUI, which records the approval with approve.py; do not suggest running approve.py.\n") in text
    assert "Approvals are operator actions recorded by approve.py." not in text
    p = profiles.planner_profile(MANIFEST)
    assert p is not None and "do not suggest running approve.py" in p.prompt


# --- T9 (FR-08) ---

@pytest.mark.parametrize("kind", ["prompt", "change"])
def test_t9_status_undone(server, root, kind):
    if kind == "prompt":
        fields = {**VALID["prompt"]["fields"], "source_ref": "design-7d400678"}
        path = create(root, "prompt", V, fields=fields)["path"]
        uuid = V
    else:
        path = proposed_change(root)
        uuid = U
    before = (root / path).read_bytes()
    _hook(root)
    direct = approvals_service.approve(root, MANIFEST, uuid, kind)
    assert direct["state"] == "failed" and direct["status_undone"] is (kind == "change")
    assert (root / path).read_bytes() == before
    app, svc = make_app(server, root, planner=False)

    async def go(client):
        return await approve_via_gui(client, uuid, kind)

    rid, sid, (status, body) = with_client(app, go)
    assert status == 422
    assert (root / path).read_bytes() == before
    event = next(e for e in events_of(root, sid) if e["type"] == "approval")
    assert event["status_undone"] is (kind == "change")
    card = next(e for e in svc.view(sid)["events"] if e["type"] == "review")
    assert card["approval"]["status_undone"] is (kind == "change")


def test_t9_success_and_older_events(server, root):
    proposed_change(root)
    result = approvals_service.approve(root, MANIFEST, U, "change")
    assert result["state"] == "approved" and result["status_undone"] is False
    old = [{"type": "review", "id": "e-1", "review": {"id": "r-0000abcd", "uuid": U, "stage": "change"}},
           {"type": "approval", "id": "e-2", "review": "r-0000abcd", "state": "failed", "message": "x",
            "status_set": None}]
    card = reviews.annotate(old)[0]
    assert card["approval"]["status_undone"] is False


# --- T10 (FR-07 (c), FR-08, FR-09) ---

def test_t10_static_checks():
    chat = CHAT_JS.read_text()
    assert "change-81d5b289" in chat
    assert "function isReviewRequest(e) { return isUser(e) && e.origin === 'review'; }" in chat
    assert "if (isReviewRequest(e)) box.append(el('div', 'small', 'Review request'));" in chat
    assert ("const buttons = isReviewRequest(x.e) ? [copyAction(x.e.content || '')] : "
            "[editAction(x.e), deleteAction(x.e, true)];") in chat
    assert ("const failed = ap.status_undone ? 'The approval failed; the status change was undone.' : "
            "'The approval failed.';") in chat
    assert "if (st === 'superseded') {" in chat
    assert ("`Superseded: ${reason}. Use Review and approve on Work items to open a new review.`") in chat
    assert "if (st === 'open' && !running)" in chat  # Approve only on an open card
    assert "innerHTML" not in chat and "outerHTML" not in chat and "insertAdjacentHTML" not in chat
    assert ".style." not in chat and "setAttribute('style'" not in chat
    assert "<script" not in chat and "eval(" not in chat and "new Function" not in chat
    assert not re.search(r"https?://", chat)
