"""
Corrections after the combined RC1 live check (change-78bead3c FR-01 to
FR-03 and FR-05 to FR-07; prompt-78bead3c R1 to R3 and R5 to R7). The part of
R7 for force_stop and runs() is in tests/core/test_engine_control_forced_stop.py.

No network, no model, no engine process.
"""

from __future__ import annotations

import asyncio
import json
import re

import pytest

import engine_control
import fixture_project as fx
import stages
from chat import context, proposals, runner, tools
from chat_support import StubProvider, text_reply, tool_reply
from fixture_project import A, B, C
from proposal_support import MANIFEST, args, create, snapshot
from providers import StreamEvent
from services import items as items_service
from services import tasks as tasks_service
from services import writer
from test_webui_chat_alternation import mistral_alternation
from test_webui_documents_proposals import events_of, make_app, post, wait_idle, yaml_of
from test_webui_documents_proposals import root  # noqa: F401 - fixture
from test_webui_hardening_screens import (ENGINE, ENGINE_GETS, STATIC, TESTS_GETS, needs_node, overview_data, page,
                                          run_record)
from test_webui_settings import screen
from webui_support import headers, with_client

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


# --- R2 (FR-02): a reply without text ---

LIMIT_TEXT = ("No answer: the planner asked for another tool call after the limit of {} tool rounds. "
              "Send a message to continue.")
EMPTY_TEXT = "No answer: the model returned an empty reply."


def done(text="", reasoning=""):
    out = [StreamEvent(kind="reasoning", text=reasoning)] if reasoning else []
    out += [StreamEvent(kind="text", text=text)] if text else []
    return [*out, StreamEvent(kind="done", finish_reason="stop", usage=None, stats={"completion_tokens": 816})]


def talk(server, root, provider, *said, settings=None, before=()):  # noqa: F811
    """The visible events of a new session after the messages said, each after the reply before it ended."""
    app, svc = make_app(server, root, provider)
    sid = svc.open_new()[0]["id"]
    if settings:
        svc.store.update(sid, settings)
    for event in before:
        svc.store.append(sid, dict(event))

    async def go(client):
        for text in said:
            await svc.start(sid, text)
            await wait_idle(svc)
        return svc.view(sid)["events"]

    return with_client(app, go)


def check_request(messages):
    """No assistant message without content and tool calls; alternating roles."""
    for m in messages:
        assert m["role"] != "assistant" or m.get("tool_calls") or m["content"].strip(), messages
    assert mistral_alternation(messages), [m["role"] for m in messages]


@pytest.mark.parametrize("text", ["", " \n"])
@pytest.mark.parametrize("limit", [None, 2])
def test_r2_a_tool_call_after_the_round_limit(server, root, limit, text):  # noqa: F811
    rounds = limit or tools.MAX_ROUNDS

    def step(offered):
        if len(provider.calls) <= rounds + 1:  # the last one is asked without tools
            return [*done(text)[:-1], *tool_reply("work_status", {}, call_id=f"c{len(provider.calls):08d}")]
        return text_reply("The answer.")

    provider = StubProvider(default=step)
    events = talk(server, root, provider, "Go on.", "Continue.", settings={"max_rounds": limit} if limit else None)
    n = next(i for i, e in enumerate(events) if e["type"] == "error")
    assert events[n]["text"] == LIMIT_TEXT.format(rounds) and [e["type"] for e in events].count("error") == 1
    empty = events[n - 1]
    assert (empty["type"], empty["role"], empty["content"]) == ("message", "assistant", text)
    assert not empty.get("tool_calls") and empty["stats"] and events[n - 2]["role"] == "tool"
    assert events[n + 1]["content"] == "Continue." and events[-1]["content"] == "The answer."
    sent = provider.calls[-1]["messages"]
    check_request(sent)
    assert sent[-2:] == [{"role": "assistant", "content": context.NO_REPLY}, {"role": "user", "content": "Continue."}]
    assert not [m for m in sent if "No answer" in (m.get("content") or "")]  # the notice is not sent


@pytest.mark.parametrize("reply", [done(), done("\n"), done(reasoning="Thinking.")],
                         ids=["nothing", "blank", "reasoning"])
def test_r2_an_empty_reply(server, root, reply):  # noqa: F811
    provider = StubProvider([reply, text_reply("The answer.")])
    events = talk(server, root, provider, "Hello.", "Again.")
    assert [(e["type"], e.get("role")) for e in events] == [
        ("message", "user"), ("message", "assistant"), ("error", None), ("message", "user"), ("message", "assistant")]
    assert events[2]["text"] == EMPTY_TEXT and events[-1]["content"] == "The answer."
    assert events[1]["stats"] == {"completion_tokens": 816}
    check_request(provider.calls[1]["messages"])


def test_r2_text_gives_no_notice(server, root):  # noqa: F811
    late = [*text_reply("An answer.")[:-1], *tool_reply("work_status", {})]  # text beside a discarded call
    provider = StubProvider([tool_reply("work_status", {}), late])
    events = talk(server, root, provider, "Go on.", settings={"max_rounds": 1})
    assert events[-1]["content"] == "An answer." and "error" not in [e["type"] for e in events]


def test_r2_a_session_with_an_empty_reply_from_before(server, root):  # noqa: F811
    before = [{"type": "message", "role": "user", "content": "Hello."},
              {"type": "message", "role": "assistant", "content": "", "reasoning": None, "stats": None}]
    provider = StubProvider([text_reply("The answer.")])
    events = talk(server, root, provider, "Again.", before=before)
    assert events[1]["content"] == "" and events[-1]["content"] == "The answer."  # stored as it was
    check_request(provider.calls[0]["messages"])


def test_r2_to_openai():
    event = {"type": "message", "role": "assistant", "content": None}
    assert context.to_openai(event) == {"role": "assistant", "content": context.NO_REPLY} and event["content"] is None
    calls = [{"id": "c1", "name": "work_status", "arguments": {}}]
    assert context.to_openai({**event, "content": "", "tool_calls": calls})["content"] == ""
    assert context.to_openai({**event, "content": " x "})["content"] == " x "
    assert context.to_openai({**event, "role": "user", "content": ""})["content"] == ""


# --- R3 (FR-03): a finished work item ---

NO_PATH = "e0e0e0e3"  # its only document selects no path


def accepted(root, uuid=B):  # noqa: F811
    """The committed acceptance of the work item uuid; its documents stay open."""
    path = root / "ai" / "approvals.yaml"
    path.write_text(path.read_text() + f'  - {{ uuid: "{uuid}", stage: "accept", date: "2026-12-24", blobs: {{}} }}\n')
    fx.git(root, "add", "ai/approvals.yaml")
    fx.git(root, "commit", "-q", "-m", "accept")


@pytest.fixture
def four(root, monkeypatch):  # noqa: F811
    """
    B accepted with open documents, C with its documents closed, A in progress; NO_PATH has an open prompt only,
    and the manifest gives no path for that.
    """
    accepted(root)
    monkeypatch.delitem(MANIFEST.paths, "design_sourced")
    fx.write(root, f"ai/workspace/prompt/prompt-{NO_PATH}-none.md", fx.doc("prompt_info"))
    return root


def test_r3_finished(four):
    work = {i["uuid"]: i for i in items_service.items(four, MANIFEST)["items"]}
    assert {u: items_service.finished(i) for u, i in work.items()} == {A: False, B: True, C: True, NO_PATH: False}
    assert (work[B]["closed"], work[B]["path"], work[B]["current_stage"]) == (False, "change_sourced", None)
    assert work[NO_PATH]["path"] is None and work[NO_PATH]["current_stage"] is None
    assert (work[C]["closed"], work[A]["closed"]) == (True, False)  # the meaning of closed is as before
    assert items_service.finished({"closed": True, "path": None, "current_stage": None}) is True
    assert "finished" not in work[B]


def test_r3_register(four):
    head = "Intro.\n\n| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
    kept = (f"| `{A}` | Alpha | Active | issue-{A}-alpha.md, change-{A}-alpha.md |\n"
            "| — | Without  a uuid | Planned | keep |\n"
            f"| `{NO_PATH}` | No path | Deferred — later | prompt-{NO_PATH}-none.md |\n")
    gone = (f"| `{B}` | Beta | Active | x |\n| `{B}` | Beta again | Deferred — later | |\n"
            f"| `{C}` | Gamma | Active | |\n")
    path = four / "ai" / "task.md"
    path.write_text(head + gone + kept + "\nAfter.\r\n", newline="")
    listing = tasks_service.register(four, MANIFEST, items_service.items(four, MANIFEST))
    assert [r["id"] for r in listing["rows"]] == [f"`{A}`", "—", f"`{NO_PATH}`"]
    assert path.read_bytes().decode() == head + kept + "\nAfter.\r\n"
    # a revision that resets the status of the change: in progress again, no row is created
    change = four / f"ai/workspace/change/change-{B}-beta.md"
    change.write_text(change.read_text().replace('"approved"', '"proposed"'))
    work = items_service.items(four, MANIFEST)
    assert items_service.finished(items_service.find(work, B)) is False
    before = path.read_bytes()
    tasks_service.register(four, MANIFEST, work)
    assert path.read_bytes() == before


def test_r3_sessions(server, four):
    app, svc = make_app(server, four)
    svc.manifest = lambda: MANIFEST
    ids = {}
    for n, uuid in enumerate((A, B, C, NO_PATH, B)):
        sid = ids[uuid if uuid not in ids else "archive"] = f"new-0000000{n}"
        svc.store.create(sid)
        svc.store.update(sid, {"uuid": uuid})
        svc.store.append(sid, {"type": "message", "role": "user", "content": f"About {uuid}"})
    rows = {r["session"]: r for r in svc.stored_data() if r["session"]}
    assert {u: (rows[ids[u]]["item"]["state"], rows[ids[u]]["can_render"]) for u in (A, B, C, NO_PATH)} == {
        A: ("open", False), B: ("closed", True), C: ("closed", True), NO_PATH: ("open", False)}
    assert rows[ids[A]]["reason"] == f"The session belongs to the open work item {A}"

    async def refused(call, *a):
        with pytest.raises(runner.RequestError) as e:
            await call(*a)
        return e.value.status, e.value.message

    async def go():
        for uuid in (A, NO_PATH):
            assert await refused(svc.archive, ids[uuid], True) == (
                409, f"The session belongs to the open work item {uuid}")
        assert (await svc.archive(ids["archive"], True))["archived"] is True
        assert await svc.remove(ids["archive"]) == {"removed": ids["archive"]}
        one = await svc.render_sessions({"session": ids[A]})
        assert one == {"rendered": [], "refused": [
            {"session": ids[A], "reason": f"The session belongs to the open work item {A}"}]}
        one = await svc.render_sessions({"session": ids[B]})
        assert one["refused"] == [] and one["rendered"][0]["path"].startswith("ai/workspace/trace/session-")
        rest = await svc.render_sessions({"all": True})
        assert [r["session"] for r in rest["rendered"]] == [ids[C]] and rest["refused"] == []

    asyncio.run(go())
    assert sorted(e["id"] for e in svc.store.entries()) == sorted([ids[A], ids[NO_PATH]])


# --- R5 (FR-05): the SHIP of an audit run ---

PROMPT_B = f"ai/workspace/prompt/prompt-{B}-beta.md"
AUDIT_B = f"ai/state/audit-{B}-task.md"
ENDS = {"SHIPPED": ["SHIPPED iteration=1", "engine end rc=0"], "BLOCKED": ["BLOCKED: no progress", "engine end rc=2"],
        "stopped": ["engine stopped by request at iteration 1 phase worker", "engine end rc=4"]}


def engine_log(root, n, task, outcome):  # noqa: F811
    lines = ["engine start mode=loop worker=p:w reviewer=p:r state_dir=x", f"engine task={task}",
             "loop iteration 1/5", *ENDS[outcome]]
    path = root / "ai" / "state" / f"engine_20261224-1000{n:02d}.LOG"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(f"2026-12-24 10:00:{n:02d},000 INFO {line}\n" for line in lines))


def engine_ends(root, *finished, blocked=None):  # noqa: F811
    """The logs of the runs (task, outcome), oldest first, and the state folder of the last one."""
    for n, (task, outcome) in enumerate(finished):
        engine_log(root, n, task, outcome)
    state = root / "ai" / "state"
    (state / "run.json").write_text(json.dumps({
        "pid": 1, "started": "2026-12-24T10:00:00", "ended": "2026-12-24T10:01:00", "rc": 0,
        "task_file": str(root / finished[-1][0])}))
    (state / ("BLOCKED.md" if blocked else ".complete")).write_text(blocked or "SHIPPED\n")


@pytest.fixture
def reads(monkeypatch):
    """The calls of engine_control.runs."""
    calls, real = [], engine_control.runs
    monkeypatch.setattr(engine_control, "runs", lambda *a, **kw: calls.append(a) or real(*a, **kw))
    return calls


@pytest.mark.parametrize("before, expected", [
    ([(PROMPT_B, "SHIPPED")], ["accept"]),
    ([(PROMPT_B, "BLOCKED")], []),
    ([(PROMPT_B, "stopped")], []),
    ([], []),
    ([(PROMPT_B, "SHIPPED"), (PROMPT_B, "BLOCKED")], []),
    ([(PROMPT_B, "BLOCKED"), (PROMPT_B, "SHIPPED")], ["accept"]),
    ([(PROMPT_B, "SHIPPED"), (AUDIT_B, "BLOCKED")], ["accept"]),
    ([(PROMPT_B, "BLOCKED"), (AUDIT_B, "SHIPPED")], []),
    ([(f"ai/workspace/prompt/prompt-{A}-alpha.md", "SHIPPED")], []),
], ids=["shipped", "blocked", "stopped", "no-loop-run", "blocked-later", "shipped-later", "audit-between",
        "two-audits", "another-item"])
def test_r5_after_an_audit_of_the_item(root, reads, before, expected):  # noqa: F811
    engine_ends(root, *before, (AUDIT_B, "SHIPPED"))
    found = items_service.item(root, MANIFEST, B)
    assert found["approvals"] == expected and len(reads) == 1
    assert found["next_action"] == ({"who": "You", "what": "approve accept"} if expected
                                    else {"who": "Engine", "what": "run the loop"})
    assert found["engine"] == {"status": "ship", "rc": 0}  # the field stays


def test_r5_the_history_is_not_read_for_other_runs(root, reads):  # noqa: F811
    engine_ends(root, (AUDIT_B, "SHIPPED"), (PROMPT_B, "SHIPPED"))  # a loop run after the audit
    assert items_service.item(root, MANIFEST, B)["approvals"] == ["accept"]
    engine_ends(root, (PROMPT_B, "SHIPPED"), ("ai/state/audit-0a0a0a0a-task.md", "SHIPPED"))  # of the project
    assert items_service.item(root, MANIFEST, B)["approvals"] == []
    engine_ends(root, (PROMPT_B, "SHIPPED"), (AUDIT_B, "SHIPPED"))
    accepted(root)
    found = items_service.item(root, MANIFEST, B)
    assert (found["approvals"], found["current_stage"]) == ([], None) and reads == []


def test_r5_without_the_history(root):  # noqa: F811
    item = stages.scan(str(root), MANIFEST).work_items[B]
    for name, expected in ((AUDIT_B, []), (PROMPT_B, ["accept"])):
        engine = {"status": "ship", "task_file": f"/x/{name}", "task_ref": None}
        assert items_service.approval_stages(MANIFEST, item, False, engine) == expected


@pytest.mark.parametrize("name, expected", [
    (f"/p/ai/state/audit-{B}-task.md", True), ("audit-x-task.md", True), (f"audit-{B}-report.md", False),
    (f"/p/audit-{B}-task.md/prompt-{B}-x.md", False), (f"ai/workspace/audit/audit-{B}-task.md.md", False),
    ("text task", False), (None, False)])
def test_r5_audit_run(name, expected):
    assert items_service.audit_run({"task_file": name, "task_ref": None}) is expected
    assert items_service.audit_run({"task_file": None, "task_ref": name}) is expected
    assert items_service.audit_run({"task_file": f"prompt-{B}-x.md", "task_ref": name}) is False
    assert items_service.audit_run(None) is False


@pytest.mark.parametrize("outcome", ["SHIPPED", "BLOCKED"])
def test_r5_engine_route_and_review(server, root, outcome):  # noqa: F811
    engine_ends(root, (PROMPT_B, outcome), (AUDIT_B, "SHIPPED"))
    app, svc = make_app(server, root)

    async def go(client):
        status = await (await client.get("/api/engine/", headers=headers())).json()
        code, body = await post(client, "/api/reviews", {"uuid": B, "stage": "accept"})
        await wait_idle(svc)
        return status, code, body

    status, code, body = with_client(app, go)
    assert status["accept_stage"] == "accept" and status["item"]["uuid"] == B
    assert status["accept_open"] is (outcome == "SHIPPED")
    if outcome == "BLOCKED":
        assert code == 400 and "does not need approval" in body["error"]
        return
    assert code == 201, body
    events = svc.view(f"item-{B}")["events"]  # the view reads the history too: the review stays open
    assert [e["review"]["state"] for e in events if e["type"] == "review"] == ["open"]


def test_r5_accept_open_of_other_runs(server, root):  # noqa: F811
    def shown():
        app, _ = make_app(server, root)

        async def go(client):
            return (await (await client.get("/api/engine/", headers=headers())).json())["accept_open"]
        return with_client(app, go)

    assert shown() is False  # no run
    engine_ends(root, (PROMPT_B, "SHIPPED"))
    assert shown() is True
    accepted(root)
    assert shown() is False


OUTCOME_JS = r"""
const card = all().find(n => /engine-outcome/.test(n.className));
out.text = card ? card.textContent : null;
out.buttons = card ? walk(card).filter(n => n.tagName === 'BUTTON').map(n => n.textContent) : [];
"""


def outcome_card(tmp_path, engine, **more):
    status = {**ENGINE, "engine": {**ENGINE["engine"], **engine}, "item": {"uuid": B, "title": "Beta"},
              "accept_stage": "accept", "stages_before": ["change", "prompt"], **more}
    return page(tmp_path, "engine", {**ENGINE_GETS, "/api/engine/": status}, OUTCOME_JS)


@needs_node
@pytest.mark.parametrize("more, offered", [({"accept_open": True}, True), ({}, True), ({"accept_open": False}, False)],
                         ids=["true", "missing", "false"])
def test_r5_the_ship_card(tmp_path, more, offered):
    shown = outcome_card(tmp_path, {"status": "ship", "task_file": f"/p/{AUDIT_B}"}, **more)
    if offered:
        assert "Review and accept" in shown["buttons"] and "Stage accept awaits" in shown["text"]
    else:
        assert shown == {"text": None, "buttons": []}


@needs_node
@pytest.mark.parametrize("engine, back", [
    ({"task_file": f"/p/{PROMPT_B}"}, True), ({"task_file": f"/p/{AUDIT_B}"}, False),
    ({"task_file": None, "task_ref": f"audit-{B}-task.md"}, False)], ids=["loop", "audit", "audit-ref"])
def test_r5_the_blocked_card(tmp_path, engine, back):
    shown = outcome_card(tmp_path, {"status": "blocked", "blocked_detail": "# BLOCKED\n\nNo progress.", **engine})
    assert "No progress." in shown["text"] and ("Return to stage" in shown["buttons"]) is back


# --- R6 (FR-06): texts ---

SUMMARY_TEXT = ("summary: required, one line saying why; an argument of propose_document beside "
                "op, doc, uuid, fields and groups")


@pytest.mark.parametrize("summary", [None, "", " \n", 5])
def test_r6_a_missing_summary(root, summary):  # noqa: F811
    text, recorded = propose(root, None, args("issue", None, summary=summary))
    assert text == f"Error: {SUMMARY_TEXT}" and recorded == []


@needs_node
@pytest.mark.parametrize("ended", ["2026-12-24T09:09:31+01:00", None])
def test_r6_the_request_for_a_result_document(tmp_path, ended):
    run = run_record("t-1", started="2026-12-24T09:09:12+01:00", ended=ended, targets=["tests/test_a.py"],
                     commands={"run": ["pytest", "tests/test_a.py"]})
    out = page(tmp_path, "tests", {**TESTS_GETS, "/api/tests/runs/t-1": run}, r"""
api.openSession = async (uuid, what) => { opened.push([uuid, what]); return {}; };
await press('Propose result document (T05)'); out.opened = opened;
""", {"uuid": B, "run": "t-1"})
    [[uuid, what]] = out["opened"]
    assert uuid == B
    assert (f"\nrun: pytest tests/test_a.py\nStarted: 2026-12-24T09:09:12+01:00; ended: {ended or 'unknown'}"
            "\n\nOutput:\n") in what["send"]


@needs_node
def test_r6_the_preview_of_the_commands(tmp_path):
    display = {"prepare": ["rsync", "-a", "./", "pi:x"], "run": ["pytest", "-q", "{targets}"],
               "collect": ["ssh", "pi", "cd x && pytest {targets} > log; echo {targets}"]}
    data = overview_data(B, targets=[{"name": "pi", "levels": ["targeted"], "display": display}])
    out = page(tmp_path, "tests", {**TESTS_GETS, f"/api/tests/?uuid={B}": data}, r"""
const area = all().find(n => n.id === 'testTargets');
const lists = () => all().filter(n => n.tagName === 'CODE' && n.textContent.startsWith('['));
const shown = value => { area.value = value; area.listeners.input[0](); return lists().map(n => JSON.parse(n.textContent)); };
out.two = shown('tests/a.py\n tests/$&.py \n'); out.none = shown('');
""", {"uuid": B})
    assert out["two"] == [["rsync", "-a", "./", "pi:x"], ["pytest", "-q", "tests/a.py", "tests/$&.py"],
                          ["ssh", "pi", "cd x && pytest tests/a.py tests/$&.py > log; echo tests/a.py tests/$&.py"]]
    assert out["none"] == [["rsync", "-a", "./", "pi:x"], ["pytest", "-q"],
                           ["ssh", "pi", "cd x && pytest  > log; echo "]]


ACCESS_NOTE = ("These paths limit the Logs screen and ad-hoc audits. The planner reads files with the MCP servers of "
               "ai/config.yaml, as a rule in the whole project folder.")


@needs_node
def test_r6_the_access_tab(tmp_path):
    out = screen(tmp_path, r"""
await click('tab-access');
out.parts = all().find(n => n.className === 'card').textContent;
""")
    before, _, after = out["parts"].partition(ACCESS_NOTE)
    assert "src/" in before and after.startswith("Log patterns")


# --- R7 (FR-07): run history and session list ---

def many_runs(n):
    """n runs, newest first; the number in the id is the run's age."""
    return [{"id": f"engine_20261224-{100000 - i}", "started": "2026-12-24T10:00:00", "task": None, "outcome": "SHIPPED",
             "iterations": 1, "models": None, "log": "x.LOG"} for i in range(n)]


def history(tmp_path, n, script, deps=None):
    listed = many_runs(n)
    gets = {**ENGINE_GETS, "/api/engine/runs": {"runs": listed},
            "/api/engine/": {**ENGINE, "engine": {**ENGINE["engine"], "status": "ship"}, "current_run": None},
            **{f"/api/engine/runs/{r['id']}": {"run": r, "gates": [], "log": [], "from": 0} for r in listed}}
    return [r["id"] for r in listed], page(tmp_path, "engine", gets, HISTORY_JS + script, deps)


HISTORY_JS = r"""
const toggle = () => all().find(n => n.tagName === 'BUTTON' && /^Show (all runs|the newest)/.test(n.textContent));
const now = () => ({ runs: rows().map(n => n.dataset.run).filter(Boolean), button: toggle()?.textContent ?? null });
out.first = now();
"""


@needs_node
@pytest.mark.parametrize("n", [0, 9, 10, 11, 30])
def test_r7_the_run_history(tmp_path, n):
    ids, out = history(tmp_path, n, r"""
if (toggle()) {
  await click(toggle()); out.all = now();
  await emit('state', { areas: ['engine'] }); out.redrawn = now();
  await click(toggle()); out.newest = now();
}
""")
    if n <= 10:
        assert out == {"first": {"runs": ids, "button": None}}
        return
    short, whole = {"runs": ids[:10], "button": f"Show all runs ({n})"}, {"runs": ids, "button": "Show the newest 10"}
    assert out == {"first": short, "all": whole, "redrawn": whole, "newest": short}


@needs_node
def test_r7_a_selected_older_run_stays_visible(tmp_path):
    ids = [r["id"] for r in many_runs(30)]
    assert history(tmp_path, 30, "", {"run": ids[20]})[1]["first"]["runs"] == ids[:10] + [ids[20]]
    _, out = history(tmp_path, 30, r"""
await click(toggle());
await click(rows().find(n => n.dataset.run === '%s'));
await click(toggle()); out.closed = now();
await click(rows().find(n => n.dataset.run === '%s')); out.newer = now();
""" % (ids[25], ids[1]))
    assert out["closed"] == {"runs": ids[:10] + [ids[25]], "button": "Show all runs (30)"}
    assert out["newer"]["runs"] == ids[:10]


def test_r7_only_the_session_list_scrolls():
    """Static check; the layout with 60 sessions and a long title was measured in a browser (report-78bead3c §3)."""
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    pane, listed, button = (re.search(rf"^{re.escape(s)}\{{([^}}]*)\}}", css, re.M).group(1).split(";")
                            for s in (".cses", ".sess", ".sess button"))
    assert "overflow:hidden" in pane and "overflow:auto" not in pane
    assert {"flex:1 1 auto", "min-height:0", "overflow:auto"} <= set(listed)
    assert "flex:none" in button
    assert re.search(r"^\.cses>\*\{flex:none\}", css, re.M) and css.index(".cses>*{") < css.index("\n.sess{")
    assert "overflow" not in re.search(r"^body\.stack \.cses\{([^}]*)\}", css, re.M).group(1)
