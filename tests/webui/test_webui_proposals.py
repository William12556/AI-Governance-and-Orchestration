"""Document proposals, the document writer and the proposal card (change-22173e83; prompt-22173e83 T1 to T12).

The fixture project links the repository's governance model and ai/engine/
in, so the writer runs the real linter. Its fixture documents (ids such as
'issue_info') give linter ERRORs on files no test writes; those findings are
ignored by the writer (FR-06).
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

from chat_support import PLANNER_MODEL, StubProvider, factory_for, text_reply, tool_reply
from proposal_support import MANIFEST, VALID, args, create, project, snapshot
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import docs
from chat import context, proposals, runner, sessions, tools
from services import writer

ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
TEMPLATES = REPO / "ai" / "governance" / "software-engineering" / "templates"
PID = re.compile(r"^p-[0-9a-f]{8}$")
U, V, W = "e0e0e0e1", "e0e0e0e2", "e0e0e0e3"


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


def lint(root: Path) -> list[str]:
    return writer.run_linter(root)


# --- T1 (FR-01, FR-02): validation through the tool ---

def test_t1_valid_and_invalid_proposals(root):
    recorded: list[dict] = []
    ts = tools.ToolSet(root, MANIFEST, None, record=lambda p: recorded.append(p) or "p-0000abcd")
    create(root, "change", W)  # an existing change of W for the group and create-of-existing cases
    before = snapshot(root)

    def call(a: dict) -> str:
        return asyncio.run(ts.dispatch("propose_document", a))

    assert call(args("issue", None)) == "Proposal p-0000abcd recorded for the operator's decision."
    assert call({"op": "group", "doc": "change", "uuid": W, "summary": "Sharper summary.",
                 "groups": {"scope": {"summary": "All pages, in order."}}}).startswith("Proposal p-0000abcd")
    assert call({"op": "group", "doc": "change", "uuid": W, "summary": "Owner.",
                 "groups": {"fields": {"author": "operator"}}}).startswith("Proposal p-0000abcd")
    assert [r["op"] for r in recorded] == ["create", "group", "group"] and recorded[0]["uuid"] is None

    bad_status = args("issue", None)
    bad_status["fields"]["status"] = "done"
    empty_enum = args("change", None)
    del empty_enum["fields"]["priority"]          # left at the template's empty default
    empty_required = args("issue", None)
    empty_required["groups"]["behavior"] = {"expected": "All rows"}   # actual left at ''
    no_components = args("change", None)
    no_components["groups"]["scope"] = {"summary": "s"}               # placeholder list left
    closed = root / "ai" / "workspace" / "change" / "closed"
    closed.mkdir(parents=True, exist_ok=True)
    (root / "ai" / "workspace" / "change" / "change-e0e0e0e9-old.md").write_text("x\n")
    (closed / "change-e0e0e0e9-old.md").write_bytes(b"x\n")
    (root / "ai" / "workspace" / "change" / "change-e0e0e0e9-old.md").unlink()
    cases = {
        "unknown kind": ({"op": "create", "doc": "memo", "summary": "s"}, ["doc: unknown kind 'memo'"]),
        "unknown field": (args("issue", None, fields={**VALID["issue"]["fields"], "colour": "red"}),
                          ["fields.colour: unknown field of issue_info"]),
        "unknown group key": (args("issue", None, groups={**VALID["issue"]["groups"], "behavior": {
            "expected": "a", "actual": "b", "mood": "c"}}), ["groups.behavior.mood: unknown key"]),
        "unknown group": (args("issue", None, groups={**VALID["issue"]["groups"], "extras": {}}),
                          ["groups.extras: unknown group of issue"]),
        "generated key": (args("issue", None, fields={**VALID["issue"]["fields"], "id": "issue-12345678"},
                               groups={**VALID["issue"]["groups"], "metadata": {"schema_type": "issue"}}),
                          ["fields.id: generated by the writer", "groups.metadata: generated by the writer"]),
        "missing required": (args("issue", None, fields={"reporter": "x", "status": "open", "severity": "low",
                                                         "type": "bug"}), ["fields.title: required"]),
        "required key left at an empty default": (empty_required, ["groups.behavior.actual: required"]),
        "required placeholder list": (no_components, ["groups.scope.affected_components: required"]),
        "enum violation": (bad_status, ["fields.status: 'done' is not one of open"]),
        "enum field left empty": (empty_enum, ["fields.priority: empty is not one of critical"]),
        "group on a missing document": ({"op": "group", "doc": "change", "uuid": V, "summary": "s",
                                         "groups": {"scope": {"summary": "x"}}}, ["no change document exists"]),
        "group on a closed document": ({"op": "group", "doc": "change", "uuid": "e0e0e0e9", "summary": "s",
                                        "groups": {"scope": {"summary": "x"}}}, ["is closed", "P00.14"]),
        "create of an existing kind": (args("change", W), [f"a change document exists for {W}"]),
        "group with two groups": ({"op": "group", "doc": "change", "uuid": W, "summary": "s",
                                   "groups": {"scope": {"summary": "x"}, "notes": "n"}}, ["exactly one group"]),
        "no summary": (args("issue", None, summary=""), ["summary: required"]),
    }
    for name, (a, expected) in cases.items():
        result = call(a)
        assert result.startswith("Error: "), (name, result)
        for text in expected:
            assert text in result, (name, result)
    # every problem is listed
    many = call(args("issue", None, fields={"colour": "x", "status": "done"}))
    assert "fields.colour" in many and "'done'" in many and "fields.title: required" in many
    assert len(recorded) == 3
    snap = snapshot(root)
    snap.pop("ai/workspace/change/closed/change-e0e0e0e9-old.md")
    assert snap == before  # nothing written by the tool
    # without a session to record into, nothing is recorded
    assert asyncio.run(tools.ToolSet(root, MANIFEST).dispatch("propose_document", args("issue", None))
                       ).startswith("Error: propose_document")


def test_t1_linter_enums_within_template_schemas():
    """The linter's _ENUMS for each kind are enum rules of the template Schemas (FR-02)."""
    sys.path.insert(0, str(REPO / "ai" / "engine" / "src"))
    try:
        import linter
    finally:
        sys.path.pop(0)
    for kind, rules in linter._ENUMS.items():
        spec = MANIFEST.documents[kind]
        _, schema = proposals.template(spec)
        root_props = proposals._props(schema, spec.root).get("properties") or {}
        for dotted, allowed in rules.items():
            key = dotted.split(".", 1)[1]
            if key not in root_props:
                assert key not in (proposals.template(spec)[0][spec.root]), dotted  # not a template field
                continue
            assert set(root_props[key]["enum"]) == set(allowed), dotted


# --- T2 (FR-01): the offer ---

def test_t2_tool_offer():
    from mcp_client import MCPClient
    client = MCPClient({})
    for name in ("read_file", "write_file"):
        client._tools[name] = {"server": "fs", "description": name, "input_schema": {"type": "object"}}
    client._sessions["fs"] = object()
    ts = tools.ToolSet(REPO, MANIFEST, client)
    assert "propose_document" in ts.names and "propose_document" in tools.GUI_TOOL_NAMES
    assert tools.GUI_TOOL_NAMES[-1] == "propose_document" and "write_file" not in ts.names
    offered = next(t["function"] for t in ts.offered if t["function"]["name"] == "propose_document")
    assert "writes nothing" in offered["description"]
    params = offered["parameters"]["properties"]
    assert params["op"]["enum"] == ["create", "group"] and params["doc"]["enum"] == sorted(MANIFEST.documents)
    assert set(params) == {"op", "doc", "uuid", "fields", "groups", "summary"}


# --- T3 (FR-03): supersede, states, counts ---

def test_t3_supersede_and_states(root):
    svc = runner.ChatService(root, lambda t, d: None)
    create(root, "change", W)
    group = {"op": "group", "doc": "change", "uuid": W, "summary": "s", "groups": {"scope": {"summary": "a"}}}
    first = seed(svc, "project", group)
    other = seed(svc, "project", {**group, "groups": {"rational": {"problem_statement": "p"}}})
    second = seed(svc, "project", {**group, "groups": {"scope": {"summary": "b"}}})
    assert PID.match(first) and len({first, other, second}) == 3
    view = svc.view("project")
    states = {e["proposal"]["id"]: e["proposal"]["state"] for e in view["events"] if e["type"] == "proposal"}
    assert states == {first: "superseded", other: "pending", second: "pending"}
    card = next(e for e in view["events"] if e["type"] == "proposal" and e["proposal"]["id"] == first)
    assert card["decision"]["reason"] == f"superseded by {second}"
    stored = events_of(root, "project")
    assert [e["type"] for e in stored] == ["proposal", "proposal", "proposal", "decision"]
    assert stored[0]["proposal"]["state"] == "pending" and stored[0]["proposal"]["kind"] == "document"
    assert re.match(r"^e-[0-9a-f]{8}$", stored[0]["id"]) and stored[3]["state"] == "superseded"
    assert svc.store.get("project")["messages"] == 0 and sessions.message_count(stored) == 0


# --- T4 (FR-04): every kind ---

def _template_keys(kind: str) -> list[str]:
    return list(proposals.template(MANIFEST.documents[kind])[0])


def test_t4_create_each_kind(root):
    written = {}
    for kind in ("issue", "change", "prompt", "test", "result"):
        written[kind] = create(root, kind, U)
    written["audit"] = create(root, "audit", V)
    written["design prompt"] = create(root, "prompt", W, fields={**VALID["prompt"]["fields"],
                                                               "source_ref": "design-12345678"})
    findings = lint(root)
    paths = [r["path"] for r in written.values()]
    assert not [f for f in findings if f.startswith("ERROR") and any(p in f for p in paths)], findings
    for name, result in written.items():
        kind = name.split()[-1]
        spec = MANIFEST.documents[kind]
        uuid = result["uuid"]
        slug = {"prompt": "prompt"}.get(kind) or re.sub(r"[^a-z0-9]+", "-", VALID[kind]["fields"]["title"].lower())
        assert result["path"] == f"ai/workspace/{spec.folder}/{spec.prefix}-{uuid}-{slug}.md"
        text = (root / result["path"]).read_text()
        lines = text.splitlines()
        assert re.match(r"^Created: \d{4} [A-Z][a-z]+ \d{1,2}$", lines[0]) and lines[1] == "" and lines[2] == "```yaml"
        tpl = (TEMPLATES / Path(spec.template).name).read_text().splitlines()
        assert lines[-1] == [ln for ln in tpl if ln.startswith("Copyright")][-1] and lines[-2] == ""
        data = yaml_of(root, result["path"])
        expected = [k for k in _template_keys(kind)]
        assert list(data) == expected, name
        info = data[spec.root]
        assert info["id"] == f"{spec.prefix}-{uuid}" and re.match(r"^\d{4}-\d{2}-\d{2}$", info["date"])
        if kind != "audit":
            assert info["iteration"] == 1
        if "metadata" in data:
            assert data["metadata"]["schema_type"] == kind
            assert data["version_history"] == [{"version": "1.0", "date": info["date"],
                                                "changes": [f"Initial {kind} (proposal p-00000001)"]}]
    prompt = yaml_of(root, written["prompt"]["path"])
    assert "version_history" not in prompt and "metadata" not in prompt
    assert prompt["prompt_info"]["coupled_docs"] == {"change_ref": f"change-{U}", "change_iteration": 1}
    assert "coupled_docs" not in yaml_of(root, written["design prompt"]["path"])["prompt_info"]
    change = yaml_of(root, written["change"]["path"])["change_info"]
    assert change["coupled_docs"] == {"issue_ref": f"issue-{U}", "issue_iteration": 1}
    test = yaml_of(root, written["test"]["path"])["test_info"]
    assert test["coupled_docs"]["prompt_ref"] == f"prompt-{U}" and test["coupled_docs"]["prompt_iteration"] == 1
    # fields and groups merged into the template defaults, template order kept inside groups
    issue = yaml_of(root, written["issue"]["path"])
    assert list(issue["behavior"]) == ["expected", "actual", "impact", "workaround"]
    assert issue["behavior"]["actual"] == "Ten rows" and issue["behavior"]["impact"] == ""


# --- T5 (FR-04): group revision ---

def _split(text: str) -> tuple[str, str, str]:
    start = text.index("```yaml\n") + len("```yaml\n")
    end = text.index("\n```", start) + 1
    return text[:start], text[start:end], text[end:]


def test_t5_group_revision(root):
    path = root / create(root, "issue", U)["path"]
    # bytes around the yaml block that a revision must keep
    text = path.read_text().replace("```yaml\n", "# Issue\n\nIntro text.\n\n```yaml\n", 1) + "\nTrailing note.\n"
    path.write_text(text)
    before = yaml_of(root, str(path.relative_to(root)))
    proposal, problems = proposals.validate(root, MANIFEST, {
        "op": "group", "doc": "issue", "uuid": U, "summary": "s",
        "groups": {"behavior": {"actual": "Nine rows", "impact": "Data loss"}}})
    assert problems == []
    result = writer.apply(root, MANIFEST, proposal, "p-00000002")
    assert result["written"] == [str(path.relative_to(root))] and result["status_reset"] is None
    after_text = path.read_text()
    old_head, _, old_tail = _split(text)
    new_head, _, new_tail = _split(after_text)
    assert (old_head, old_tail) == (new_head, new_tail)
    after = yaml_of(root, str(path.relative_to(root)))
    assert after["behavior"] == {**before["behavior"], "actual": "Nine rows", "impact": "Data loss"}
    assert after["version_history"][:-1] == before["version_history"]
    assert after["version_history"][-1]["version"] == "1.1"
    assert after["version_history"][-1]["changes"] == ["Revised behavior (proposal p-00000002)"]
    assert {k: v for k, v in after.items() if k not in ("behavior", "version_history")} == \
           {k: v for k, v in before.items() if k not in ("behavior", "version_history")}
    # the root fields as the group 'fields': generated values kept
    proposal, _ = proposals.validate(root, MANIFEST, {"op": "group", "doc": "issue", "uuid": U, "summary": "s",
                                                      "groups": {"fields": {"severity": "high"}}})
    writer.apply(root, MANIFEST, proposal, "p-00000003")
    info = yaml_of(root, str(path.relative_to(root)))["issue_info"]
    assert info["severity"] == "high" and info["id"] == f"issue-{U}" and info["title"] == "Export fails"


# --- T6 (FR-05): reciprocal references ---

def test_t6_reciprocal_references(root):
    issue = create(root, "issue", U)["path"]
    change = create(root, "change", U)
    assert change["written"] == [change["path"], issue]
    assert yaml_of(root, issue)["issue_info"]["coupled_docs"] == {"change_ref": f"change-{U}", "change_iteration": 1}
    create(root, "prompt", U)
    test = create(root, "test", U)["path"]
    result = create(root, "result", U)
    assert result["written"] == [result["path"], test]
    assert yaml_of(root, test)["test_info"]["coupled_docs"]["result_ref"] == f"result-{U}"
    # a closed issue is never changed
    closed_issue = root / create(root, "issue", V)["path"]
    target = closed_issue.parent / "closed" / closed_issue.name
    target.parent.mkdir(exist_ok=True)
    closed_issue.rename(target)
    before = target.read_bytes()
    other = create(root, "change", V)
    assert other["written"] == [other["path"]] and target.read_bytes() == before
    assert yaml_of(root, other["path"])["change_info"]["coupled_docs"]["issue_ref"] == f"issue-{V}"


# --- T7 (FR-06): linter and undo ---

def test_t7_linter_error_undoes_every_write(server, root):
    issue = root / create(root, "issue", U)["path"]
    issue.write_text(issue.read_text().replace("  iteration: 1\n", "  iteration: 2\n", 1))
    before = snapshot(root)
    app, svc = make_app(server, root)
    pid = seed(svc, "project", args("change", U))

    async def go(client):
        r = await client.post(f"/api/proposals/{pid}/accept", headers=post_headers(), json={"session": "project"})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 422, body
    assert body["error"].startswith("Linter: ERROR") and "iteration mismatch" in body["error"]
    assert body["findings"] and all("change-e0e0e0e1" in f for f in body["findings"])
    assert snapshot(root) == before  # the change removed, the issue's reciprocal write restored
    assert proposals.state(events_of(root, "project"), pid) == "pending"


def test_t7_other_errors_ignored_and_warnings_recorded(server, root):
    assert any(f.startswith("ERROR") for f in lint(root))  # the fixture's own documents
    app, svc = make_app(server, root)
    pid = seed(svc, "project", args("change", U))  # no issue for U: coupling WARN on the change

    async def go(client):
        r = await client.post(f"/api/proposals/{pid}/accept", headers=post_headers(), json={"session": "project"})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200, body
    assert body["path"].startswith(f"ai/workspace/change/change-{U}-") and (root / body["path"]).is_file()
    assert body["warnings"] and all(w.startswith("WARN") and "coupling" in w for w in body["warnings"])
    decision = [e for e in events_of(root, "project") if e["type"] == "decision"][-1]
    assert decision["state"] == "accepted" and decision["path"] == body["path"]
    assert decision["warnings"] == body["warnings"] and re.match(r"^e-[0-9a-f]{8}$", decision["id"])


def test_t7_linter_that_cannot_run(root):
    (root / "ai" / "engine").unlink()
    proposal, _ = proposals.validate(root, MANIFEST, args("issue", U))
    before = snapshot(root)
    with pytest.raises(writer.WriteError) as e:
        writer.apply(root, MANIFEST, proposal, "p-00000004")
    assert e.value.status == 500 and e.value.message.startswith("Linter: cannot run")
    assert snapshot(root) == before


# --- T8 (FR-07): status reset ---

def test_t8_status_reset(server, root):
    path = create(root, "change", U, fields={**VALID["change"]["fields"], "status": "approved"})["path"]
    approvals = (root / "ai" / "approvals.yaml").read_bytes()
    app, svc = make_app(server, root)
    pid = seed(svc, "project", {"op": "group", "doc": "change", "uuid": U, "summary": "s",
                                "groups": {"scope": {"summary": "Revised scope."}}})

    async def go(client):
        r = await client.post(f"/api/proposals/{pid}/accept", headers=post_headers(), json={"session": "project"})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200, body
    assert body["status_reset"] == {"field": "change_info.status", "from": "approved", "to": "proposed"}
    data = yaml_of(root, path)
    assert data["change_info"]["status"] == "proposed" and data["scope"]["summary"] == "Revised scope."
    assert (root / "ai" / "approvals.yaml").read_bytes() == approvals


# --- T9 (FR-08): new work item ---

def test_t9_accept_new_work_item_links_session(server, root, monkeypatch):
    chosen = iter(["aaaaaaa1", "f00df00d"])  # the first is used by the fixture's documents
    monkeypatch.setattr(writer, "_random_uuid", lambda: next(chosen))
    app, svc = make_app(server, root)
    entry, _ = svc.open_new()
    sid = entry["id"]
    pid = seed(svc, sid, args("issue", None))

    async def go(client):
        r = await client.post(f"/api/proposals/{pid}/accept", headers=post_headers(), json={"session": sid})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200, body
    assert body["uuid"] == "f00df00d" and body["linked"] == "f00df00d"
    assert body["path"] == "ai/workspace/issues/issue-f00df00d-export-fails.md"
    settings = [e for e in events_of(root, sid) if e["type"] == "settings"]
    assert settings and settings[-1]["uuid"] == "f00df00d"
    assert svc.store.get(sid)["uuid"] == "f00df00d" and svc.store.get(sid)["kind"] == "new"
    assert {e["uuid"] for e in svc.store.rebuild_index() if e["id"] == sid} == {"f00df00d"}
    opened, created = svc.open_item("f00df00d")
    assert opened["id"] == sid and created is False
    assert not (root / "ai" / "chat" / "sessions" / "item-f00df00d.jsonl").exists()
    entry = svc.store.get(sid)
    built = svc._build(sid, entry, svc._profile(None, entry), 32768, None)
    assert "Work item f00df00d Export fails" in built["messages"][1]["content"]
    assert body["view"]["status"]["current_stage"] == "change"


# --- T10 (FR-08): reject and refusals ---

def test_t10_reject_and_refusals(server, root):
    provider = StubProvider(script=[text_reply("Revised.")])
    app, svc = make_app(server, root, provider)
    pid = seed(svc, "project", args("issue", None))
    other = seed(svc, "project", args("audit", None))

    async def go(client):
        out = {}

        async def send(name, action, p, body, **kw):
            r = await client.post(f"/api/proposals/{p}/{action}", headers=kw.get("h", post_headers()), json=body)
            out[name] = (r.status, await r.json())

        await send("no reason", "reject", pid, {"session": "project"})
        await send("blank reason", "reject", pid, {"session": "project", "reason": "  "})
        await send("unknown", "accept", "p-99999999", {"session": "project"})
        await send("bad id", "accept", "x", {"session": "project"})
        await send("other session", "accept", pid, {"session": "new-12345678"})
        await send("no token", "accept", pid, {"session": "project"}, h=headers(Origin=ORIGIN))
        await send("reject", "reject", pid, {"session": "project", "reason": "Use severity high."})
        await wait_idle(svc)
        await send("reject again", "reject", pid, {"session": "project", "reason": "x"})
        await send("accept rejected", "accept", pid, {"session": "project"})
        svc.running["project"] = "abcd1234"
        await send("while running", "accept", other, {"session": "project"})
        await send("reject while running", "reject", other, {"session": "project", "reason": "r"})
        svc.running.pop("project")
        await send("accept", "accept", other, {"session": "project"})
        await send("accept twice", "accept", other, {"session": "project"})
        return out

    out = with_client(app, go)
    assert out["no reason"][0] == 400 and out["blank reason"][0] == 400
    assert out["unknown"][0] == 404 and out["bad id"][0] == 404 and out["other session"][0] == 404
    assert out["no token"][0] == 403
    assert out["reject"][0] == 202 and re.match(r"^[0-9a-f]{8}$", out["reject"][1]["reply"])
    assert out["reject again"][0] == 409 and out["accept rejected"][0] == 409
    assert out["while running"][0] == 409 and out["reject while running"][0] == 409
    assert out["accept"][0] == 200, out["accept"]
    assert out["accept twice"][0] == 409
    stored = events_of(root, "project")
    decision = next(e for e in stored if e["type"] == "decision" and e["proposal"] == pid)
    assert decision["state"] == "rejected" and decision["reason"] == "Use severity high."
    user = [e for e in stored if e["type"] == "message" and e["role"] == "user"]
    assert [e["content"] for e in user] == [f"Proposal {pid} rejected: Use severity high."]
    assert stored.index(decision) < stored.index(user[0])
    assert [e["content"] for e in stored if e.get("role") == "assistant"] == ["Revised."]
    sent = provider.calls[0]["messages"]
    # change-b93e1a9b (FR-05): no system decision line; the rejection message is not repeated
    assert not any(m["role"] == "system" and f"Proposal {pid}" in (m["content"] or "") for m in sent)
    assert sent[-1] == {"role": "user", "content": f"Proposal {pid} rejected: Use severity high."}


# --- T11 (FR-03): the request after a proposal and a decision; a full tool round ---

def test_t11_build_after_proposal_and_decision(server, root):
    a = args("issue", None)
    provider = StubProvider(script=[tool_reply("propose_document", a), text_reply("Proposed.")])
    app, svc = make_app(server, root, provider)
    before = snapshot(root)

    async def go(client):
        await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                          json={"content": "Propose an issue.", "model": f"local/{PLANNER_MODEL}"})
        await wait_idle(svc)
        view = await (await client.get("/api/chat/sessions/project", headers=headers())).json()
        return view

    view = with_client(app, go)
    types = [(e["type"], e.get("role")) for e in view["events"]]
    assert types == [("message", "user"), ("message", "assistant"), ("proposal", None), ("message", "tool"),
                     ("message", "assistant")]
    pid = view["events"][2]["proposal"]["id"]
    assert view["events"][3]["content"] == f"Proposal {pid} recorded for the operator's decision."
    assert view["events"][2]["proposal"]["state"] == "pending" and view["session"]["messages"] == 3
    assert "propose_document" in [t["function"]["name"] for t in provider.calls[0]["tools"]]
    assert snapshot(root) == before  # CON-09: the tool wrote no project file

    proposals.decide(svc.store, "project", pid, "accepted", path="ai/workspace/issues/issue-12345678-x.md")
    entry = svc.store.get("project")
    messages = svc._build("project", entry, svc._profile(None, entry), 32768, None)["messages"]
    roles = [m["role"] for m in messages]
    # change-b93e1a9b (FR-05): the decision waits for the next operator message
    assert roles[-4:] == ["user", "assistant", "tool", "assistant"]
    assert messages[-3]["tool_calls"][0]["function"]["name"] == "propose_document"
    assert messages[-2]["tool_call_id"] == messages[-3]["tool_calls"][0]["id"]
    assert not any(f"Proposal {pid} accepted" in (m["content"] or "") for m in messages)
    svc.store.append("project", {"type": "message", "role": "user", "content": "Next."})
    messages = svc._build("project", entry, svc._profile(None, entry), 32768, None)["messages"]
    assert messages[-1] == {"role": "user", "content": f"Proposal {pid} accepted: "
                                                       f"ai/workspace/issues/issue-12345678-x.md\n\nNext."}
    superseded = {"type": "decision", "proposal": "p-00000001", "state": "superseded", "reason": "r"}
    assert context.to_openai(superseded) is None
    rejected = {"type": "decision", "proposal": "p-00000001", "state": "rejected", "reason": "No."}
    assert context.to_openai(rejected) is None
    assert context.to_openai(view["events"][2]) is None


# --- T12 (FR-09): front end ---

def test_t12_front_end_static_checks():
    chat = (STATIC / "chat.js").read_text()
    css = (STATIC / "app.css").read_text()
    assert "change-22173e83" in chat and "change-22173e83" in css
    assert "e.type === 'proposal'" in chat and "proposalCard(" in chat
    for label in ("'Accept'", "'Reject'", "'Send rejection'", "'Rejection reason'", "'new work item'",
                  "'Proposed fields and groups'", "Status reset: "):
        assert label in chat, label
    assert "/api/proposals/${encodeURIComponent(p.id)}/accept`" in chat
    assert "/api/proposals/${encodeURIComponent(p.id)}/reject`" in chat
    assert "if (st === 'pending' && !running)" in chat  # no card action while a reply runs
    for rule in (".msg.prop", ".pstate", ".preason", ".mact[hidden]"):
        assert rule in css, rule
    assert not re.search(r"\.style\b|setAttribute\('style'|<script|\son\w+\s*=", chat)
    assert "innerHTML" not in chat and "outerHTML" not in chat and not re.search(r"https?://", chat)
    assert "style=" not in css
