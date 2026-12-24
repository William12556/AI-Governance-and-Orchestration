"""
Corrections after the combined RC1 live check (change-78bead3c FR-01 to
FR-03 and FR-05 to FR-07; prompt-78bead3c R1 to R3 and R5 to R7). The part of
R7 for force_stop and runs() is in tests/core/test_engine_control_forced_stop.py.

No network, no model, no engine process.
"""

from __future__ import annotations

import asyncio

import pytest

from chat import proposals, tools
from fixture_project import A, B, C
from proposal_support import MANIFEST, args, create, snapshot
from test_webui_documents_proposals import events_of, make_app, post, yaml_of
from test_webui_documents_proposals import root  # noqa: F401 - fixture
from webui_support import with_client

U = "e0e0e0e1"  # a work item without a document
NEW = "f00df001"
RECORDED = "Proposal p-0000abcd recorded for the operator's decision."
FILLED = "Proposal p-0000abcd for work item {} recorded for the operator's decision."
REFUSED = ("Error: uuid: this session belongs to work item {0}, which has a {1} document ({2}); "
           "propose op group with uuid {0} to revise it")


# --- R1 (FR-01): a create proposal of a linked session ---

def propose(root, uuid, a):  # noqa: F811
    """(result text, recorded proposals) of propose_document in a session of the work item uuid."""
    recorded = []
    ts = tools.ToolSet(root, MANIFEST, record=lambda p: recorded.append(p) or "p-0000abcd", session_uuid=lambda: uuid)
    return asyncio.run(ts.dispatch("propose_document", a)), recorded


def close(root, rel):  # noqa: F811
    path = root / rel
    (path.parent / "closed").mkdir(exist_ok=True)
    path.rename(path.parent / "closed" / path.name)
    return f"{rel.rsplit('/', 1)[0]}/closed/{path.name}"


@pytest.mark.parametrize("empty", [None, "", "missing"])
@pytest.mark.parametrize("kind", ["change", "test", "result"])
def test_r1_the_kind_is_missing(root, kind, empty):  # noqa: F811
    create(root, "issue", U)
    a = args(kind, empty)
    if empty == "missing":
        del a["uuid"]
    before = dict(a)
    text, recorded = propose(root, U, a)
    assert text == FILLED.format(U) and [p["uuid"] for p in recorded] == [U]
    assert a == before  # not changed in place


def test_r1_an_earlier_document_and_an_unknown_work_item(root):  # noqa: F811
    create(root, "change", U)
    for uuid, kind in ((U, "issue"), ("e0e0e0e9", "change"), ("e0e0e0e9", "issue")):
        text, recorded = propose(root, uuid, args(kind, None))
        assert text == FILLED.format(uuid) and recorded[0]["uuid"] == uuid


@pytest.mark.parametrize("closed", [False, True])
def test_r1_a_second_change_is_refused(root, closed):  # noqa: F811
    create(root, "issue", U)
    rel = create(root, "change", U)["path"]
    if closed:
        rel = close(root, rel)
    text, recorded = propose(root, U, args("change", None))
    assert text == REFUSED.format(U, "change", rel) and recorded == []


@pytest.mark.parametrize("kind", ["test", "result"])
def test_r1_a_second_document_without_a_stage_is_refused(root, kind):  # noqa: F811
    rel = create(root, kind, U)["path"]
    text, recorded = propose(root, U, args(kind, None))
    assert text == REFUSED.format(U, kind, rel) and recorded == []


@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("kind", ["issue", "change"])
def test_r1_the_kind_that_started_the_item_gives_a_new_one(root, kind, closed):  # noqa: F811
    rel = create(root, kind, U)["path"]
    if closed:
        close(root, rel)
    text, recorded = propose(root, U, args(kind, None))
    assert text == RECORDED and recorded[0]["uuid"] is None


def test_r1_a_prompt_that_started_the_item(root):  # noqa: F811
    prompt = args("prompt", None)
    prompt["fields"]["source_ref"] = "design-00000000"
    text, recorded = propose(root, C, prompt)  # its only document is a closed prompt
    assert text == RECORDED and recorded[0]["uuid"] is None
    text, recorded = propose(root, B, prompt)  # a change comes before its prompt
    assert text.startswith(f"Error: uuid: this session belongs to work item {B}, which has a prompt document")
    assert recorded == []


def test_r1_not_a_case_of_the_rule(root):  # noqa: F811
    create(root, "issue", U)
    assert propose(root, U, args("audit", None))[1][0]["uuid"] is None  # no coupled_docs
    text, recorded = propose(root, U, args("change", A.replace("1", "9")))  # another uuid given
    assert text == RECORDED and recorded[0]["uuid"] == A.replace("1", "9")
    text, recorded = propose(root, U, args("change", U))  # the same uuid given
    assert text == RECORDED and recorded[0]["uuid"] == U
    text, recorded = propose(root, None, args("change", None))
    assert text == RECORDED and recorded[0]["uuid"] is None
    for bad in (args("change", None, op="group"), args("change", None, doc="memo"), args("change", None, doc=["x"])):
        assert propose(root, U, bad)[0].startswith("Error: ")
    assert proposals.for_session(root, MANIFEST, "x", U) == ("x", None)


def record(svc, sid, a):
    """A pending proposal as it was recorded before the rule: validated, its uuid as given."""
    svc.store.create(sid)
    proposal, problems = proposals.validate(svc.project_root, MANIFEST, a)
    assert problems == [], problems
    return proposals.record(svc.store, sid, proposal)


def accept(app, sid, *pids):
    async def go(client):
        return [await post(client, f"/api/proposals/{pid}/accept", {"session": sid}) for pid in pids]
    return with_client(app, go)


def test_r1_through_a_reply_and_accept(server, root):  # noqa: F811
    """The tool call of a reply in the item's session: the card names the item, the change joins its issue."""
    from chat_support import StubProvider, text_reply, tool_reply
    from test_webui_documents_proposals import wait_idle
    issue = create(root, "issue", U)["path"]
    a = args("change", None)
    app, svc = make_app(server, root, StubProvider([tool_reply("propose_document", a), text_reply("Proposed.")]))
    item, _ = svc.open_item(U)

    async def go(client):
        await svc.start(item["id"], "Write the change.")
        await wait_idle(svc)
        events = svc.view(item["id"])["events"]
        found = next(e["proposal"] for e in events if e["type"] == "proposal")
        said = next(e["content"] for e in events if e.get("role") == "tool")
        return found, said, await post(client, f"/api/proposals/{found['id']}/accept", {"session": item["id"]})

    found, said, (status, body) = with_client(app, go)
    assert found["uuid"] == U
    assert said == f"Proposal {found['id']} for work item {U} recorded for the operator's decision."
    assert status == 200 and body["uuid"] == U and body["linked"] is None, body
    assert body["path"].startswith(f"ai/workspace/change/change-{U}-")
    assert yaml_of(root, issue)["issue_info"]["coupled_docs"]["change_ref"] == f"change-{U}"
    assert yaml_of(root, body["path"])["change_info"]["coupled_docs"]["issue_ref"] == f"issue-{U}"


def test_r1_recorded_before_the_session_was_linked(server, root, monkeypatch):  # noqa: F811
    from services import writer
    chosen = iter([NEW])  # a second work item would need a second uuid
    monkeypatch.setattr(writer, "_random_uuid", lambda: next(chosen))
    app, svc = make_app(server, root)
    new, _ = svc.open_new()
    sid = new["id"]
    pids = [record(svc, sid, args(kind, None)) for kind in ("issue", "change")]
    (s1, first), (s2, second) = accept(app, sid, *pids)
    assert (s1, s2) == (200, 200), (first, second)
    assert first["linked"] == NEW and second["linked"] is None and second["linked_session"] is None
    assert second["uuid"] == NEW and second["path"].startswith(f"ai/workspace/change/change-{NEW}-")
    assert yaml_of(root, first["path"])["issue_info"]["coupled_docs"]["change_ref"] == f"change-{NEW}"


def test_r1_accept_refuses_a_second_change(server, root):  # noqa: F811
    create(root, "issue", U)
    app, svc = make_app(server, root)
    item, _ = svc.open_item(U)
    pid = record(svc, item["id"], args("change", None))
    rel = create(root, "change", U)["path"]
    before = snapshot(root)
    [(status, body)] = accept(app, item["id"], pid)
    assert status == 422
    assert body["error"] == "Proposal no longer valid: " + REFUSED.format(U, "change", rel).removeprefix("Error: ")
    assert snapshot(root) == before and proposals.state(events_of(root, item["id"]), pid) == "pending"


def test_r1_edit(server, root, monkeypatch):  # noqa: F811
    from services import writer
    monkeypatch.setattr(writer, "_random_uuid", lambda: NEW)
    create(root, "issue", U)
    app, svc = make_app(server, root)
    item, _ = svc.open_item(U)
    sid = item["id"]
    change, issue = (record(svc, sid, args(kind, None)) for kind in ("change", "issue"))
    project = record(svc, "project", args("change", None))

    async def go(client):
        out = []
        for session, pid in ((sid, change), (sid, issue), ("project", project)):
            out.append(await post(client, f"/api/proposals/{pid}/edit", {"session": session}))
        edited = out[0][1]["proposal"]["id"]
        out.append(await post(client, f"/api/proposals/{edited}/accept", {"session": sid}))
        out.append(await post(client, f"/api/proposals/{out[1][1]['proposal']['id']}/accept", {"session": sid}))
        second = record(svc, sid, args("change", None))
        out.append(await post(client, f"/api/proposals/{second}/edit", {"session": sid}))
        return out

    (s1, e1), (s2, e2), (s3, e3), (s4, a1), (s5, a2), (status, body) = with_client(app, go)
    assert [s1, s2, s3, s4, s5] == [200] * 5, (e1, e2, e3, a1, a2)
    assert [e["proposal"]["uuid"] for e in (e1, e2, e3)] == [U, None, None]
    assert e1["proposal"]["origin"] == "operator" and a1["uuid"] == U
    assert a2["uuid"] == NEW and a2["linked"] is None  # a further issue is a new work item
    assert status == 400 and body["error"].startswith(f"Edit not valid: uuid: this session belongs to work item {U}")
