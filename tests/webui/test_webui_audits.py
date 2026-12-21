"""Audit reports, dispositions, close, audit start and the Audits screen
(change-af917615 FR-06 to FR-08; prompt-af917615 T9 to T18).

The fixture project is the services fixture (fixture_project.build), a git
repository. Engine and T08 reports are written into ai/workspace/audit/.
The provider is a stub; no network, no model, no engine process.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

import fixture_project as fx
from chat_support import CONFIG, StubProvider, factory_for, text_reply, tool_reply
from fixture_project import A, B
from proposal_support import MANIFEST
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

from chat import proposals
from services import audits, tasks

ORIGIN = f"http://{HOST_HEADER}"
AUDITS_JS = REPO / "ai" / "webui" / "src" / "plugins" / "audits" / "screen.js"
ENGINE_ID = "1a2b3c4d"
ENGINE_REL = f"ai/workspace/audit/audit-{ENGINE_ID}-report.md"
INDEX_REL = f"ai/workspace/audit/audit-{ENGINE_ID}-index.md"
T08_REL = f"ai/workspace/audit/audit-{A}-verification.md"

ENGINE_REPORT = """# Audit report

---
## src/a.py :: load  [iteration 1]
- **Type:** error-handling
- **Location:** line 12
- **Description:** The read error is swallowed.
- **Severity:** medium

---
## src/a.py :: save  [iteration 1]
- No findings.

---
## src/b.py :: Writer  [iteration 2]
- **Type:** style
- **Location:** lines 3–9
- **Description:** The method is long.
- **Severity:** low
"""

T08_REPORT = f"""Created: 2026 December 20

# Verification audit

```yaml
audit_info:
  id: "audit-{A}"
  title: "Verification of change-{A}"
  date: "2026-12-20"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "planner"
  autonomy_recommendation: "hold"
scope:
  target: "src/"
findings:
  high:
    - id: "H-01"
      location: "src/a.py::load"
      description: "No test for the final failure."
      origin: "implementation"
  low:
    - location: "change-{A}"
      description: "The scope names the wrong module."
```

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial |
"""


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path: Path) -> Path:
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    folder = r / "ai" / "workspace" / "audit"
    folder.mkdir(parents=True, exist_ok=True)
    (r / ENGINE_REL).write_text(ENGINE_REPORT, encoding="utf-8")
    (r / INDEX_REL).write_text("# Audit index\n\n- [x] src/a.py\n", encoding="utf-8")
    (r / T08_REL).write_text(T08_REPORT, encoding="utf-8")
    return r


def view_of(root: Path, rel: str) -> dict:
    return audits.report(root, rel, {A, B})


def chat_app(server, root, provider=None):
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


async def post(client, path: str, body: dict) -> tuple[int, dict]:
    r = await client.post(path, headers=post_headers(), json=body)
    return r.status, await r.json()


def fences(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("```")]


# --- T9 (FR-06): parsing ---

def test_t9_engine_report(root):
    view = view_of(root, ENGINE_REL)
    assert view["format"] == "engine" and view["class"] == "ad-hoc" and view["status"] == "open"
    assert view["target"] == "project" and view["id"] == f"audit-{ENGINE_ID}" and view["index"] == INDEX_REL
    assert [(f["id"], f["severity"], f["location"]) for f in view["findings"]] == [
        ("F-1", "medium", "src/a.py :: load, line 12"), ("F-2", "low", "src/b.py :: Writer, lines 3–9")]
    assert view["findings"][0]["text"] == "The read error is swallowed."
    assert view["counts"]["medium"] == 1 and view["counts"]["low"] == 1 and view["open"] == ["F-1", "F-2"]


def test_t9_t08_document(root):
    view = view_of(root, T08_REL)
    assert view["format"] == "t08" and view["class"] == "verification" and view["target"] == A
    assert view["autonomy"] == "hold" and view["auditor"] == "planner"
    assert [(f["id"], f["severity"], f["origin"]) for f in view["findings"]] == [
        ("H-01", "high", "implementation"), ("F-2", "low", "unknown")]


def test_t9_listing_skips_index_and_other_files(root):
    (root / "ai" / "workspace" / "audit" / "notes.md").write_text("# Notes\n")
    paths = [r["path"] for r in audits.reports(root, {A, B})]
    assert sorted(paths) == sorted([ENGINE_REL, T08_REL])


# --- T10 (FR-06): dispose ---

def test_t10_dispose_none(root):
    with pytest.raises(audits.AuditError) as e:
        audits.dispose(root, ENGINE_REL, "F-1", "none")
    assert e.value.status == 400 and e.value.field == "reason"
    assert "dispositions" not in (root / ENGINE_REL).read_text()
    audits.dispose(root, ENGINE_REL, "F-1", "none", "Accepted risk.")
    audits.dispose(root, ENGINE_REL, "F-1", "none", "Fixed in passing.")
    text = (root / ENGINE_REL).read_text()
    assert text.count("dispositions:") == 1
    assert text.rstrip("\n").endswith("```") and text.startswith(ENGINE_REPORT.rstrip("\n"))
    d = view_of(root, ENGINE_REL)["findings"][0]["disposition"]
    assert d["action"] == "none" and d["reason"] == "Fixed in passing." and d["ref"] is None and d["date"]


def test_t10_t08_block_after_record(root):
    audits.dispose(root, T08_REL, "H-01", "none", "Covered by the next change.")
    audits.dispose(root, T08_REL, "F-2", "none", "Corrected.")
    text = (root / T08_REL).read_text()
    assert text.count("dispositions:") == 1 and text.rstrip().endswith("| 1.0 | 2026-12-20 | Initial |")
    assert len(fences(text)) == 4
    assert text.index("dispositions:") < text.index("## Version History")
    view = view_of(root, T08_REL)
    assert view["open"] == [] and view["findings"][1]["disposition"]["reason"] == "Corrected."


def test_t10_dispose_refusals(root):
    for args, status in [((ENGINE_REL, "F-9", "none", "x"), 404), ((ENGINE_REL, "F-1", "later", "x"), 400),
                         (("ai/workspace/audit/../x.md", "F-1", "none", "x"), 400),
                         (("ai/workspace/other.md", "F-1", "none", "x"), 400),
                         ((ENGINE_REL, "F-1; rm", "none", "x"), 400)]:
        with pytest.raises(audits.AuditError) as e:
            audits.dispose(root, *args)
        assert e.value.status == status, args


# --- T11 (FR-06): issue ---

def test_t11_issue_opens_session_and_resolves(server, root):
    provider = StubProvider()
    app, svc = chat_app(server, root, provider)

    async def go(client):
        out = await svc.audit_issue(ENGINE_REL, "F-1")
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    sid = out["session"]
    assert sid.startswith("new-")
    first = provider.calls[0]["messages"]
    sent = next(m["content"] for m in first if m.get("role") == "user")
    assert sent.startswith(audits.ISSUE_TEXT) and "F-1" in sent and "medium" in sent
    assert "src/a.py :: load, line 12" in sent and "The read error is swallowed." in sent
    d = view_of(root, ENGINE_REL)["findings"][0]["disposition"]
    assert d["action"] == "issue" and d["ref"] == f"session:{sid}"
    resolve = lambda s: (svc.store.get(s) or {}).get("uuid")  # noqa: E731
    view = next(r for r in audits.reports(root, {A, B}, resolve) if r["path"] == ENGINE_REL)
    assert view["findings"][0]["disposition"]["uuid"] is None
    svc.store.update(sid, {"uuid": "e0e0e0e1"})
    view = next(r for r in audits.reports(root, {A, B}, resolve) if r["path"] == ENGINE_REL)
    assert view["findings"][0]["disposition"]["uuid"] == "e0e0e0e1"


# --- T12 (FR-04, FR-06): task through propose_task_entry with audit_ref ---

def test_t12_task_disposition(server, root):
    ref = f"{ENGINE_REL} F-2"
    provider = StubProvider(script=[tool_reply("propose_task_entry", {"item": "Split Writer.write", "audit_ref": ref}),
                                    text_reply("Proposed.")])
    app, svc = chat_app(server, root, provider)

    async def go(client):
        out = {"task": await svc.audit_task(ENGINE_REL, "F-2")}
        await wait_idle(svc)
        view = svc.view("project", fresh=True)
        pid = next(e["proposal"]["id"] for e in view["events"] if e.get("type") == "proposal")
        out["accept"] = await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})
        return out

    out = with_client(app, go)
    sent = next(m["content"] for m in provider.calls[0]["messages"] if m.get("role") == "user")
    assert sent.startswith(audits.TASK_TEXT.format(ref=ref))
    assert out["accept"][0] == 200, out["accept"]
    row = next(r for r in tasks.read(root).rows if r.cells[1] == "Split Writer.write")
    d = view_of(root, ENGINE_REL)["findings"][1]["disposition"]
    assert d["action"] == "task" and d["ref"] == f"task:{row.key}"


def test_t12_audit_ref_refused(root):
    for ref in ("x", f"{ENGINE_REL} F-9", "ai/workspace/audit/none.md F-1"):
        _, problems = proposals.validate_task(root, MANIFEST, {"item": "x", "audit_ref": ref})
        assert problems and problems[0].startswith("audit_ref:"), ref


# --- T13 (FR-06): close ---

def test_t13_close_refused_with_open_findings(root):
    audits.dispose(root, ENGINE_REL, "F-1", "none", "x")
    with pytest.raises(audits.AuditError) as e:
        audits.close(root, ENGINE_REL)
    assert e.value.status == 409 and "F-2" in e.value.message and "F-1" not in e.value.message
    assert (root / ENGINE_REL).exists()


def test_t13_close_untracked(root):
    for f in ("F-1", "F-2"):
        audits.dispose(root, ENGINE_REL, f, "none", "x")
    out = audits.close(root, ENGINE_REL)
    closed = root / "ai" / "workspace" / "audit" / "closed"
    assert out == {"path": f"ai/workspace/audit/closed/audit-{ENGINE_ID}-report.md",
                   "index": f"ai/workspace/audit/closed/audit-{ENGINE_ID}-index.md"}
    assert not (root / ENGINE_REL).exists() and not (root / INDEX_REL).exists()
    assert (closed / f"audit-{ENGINE_ID}-report.md").exists() and (closed / f"audit-{ENGINE_ID}-index.md").exists()
    view = audits.report(root, out["path"])
    assert view["status"] == "closed"
    with pytest.raises(audits.AuditError) as e:
        audits.dispose(root, out["path"], "F-1", "none", "y")
    assert e.value.status == 409


def test_t13_close_tracked(root):
    for f in ("H-01", "F-2"):
        audits.dispose(root, T08_REL, f, "none", "x")
    fx.git(root, "add", "-A")
    fx.git(root, "commit", "-q", "-m", "audit")
    out = audits.close(root, T08_REL)
    assert out["path"] == f"ai/workspace/audit/closed/audit-{A}-verification.md"
    status = fx.git(root, "status", "--porcelain")
    assert f"R  {T08_REL} -> {out['path']}" in status


# --- T14 (FR-06): propose_dispositions ---

def test_t14_validation(root):
    _, problems = proposals.validate_dispositions(root, {"report": ENGINE_REL, "items": [
        {"finding": "F-9", "action": "none", "reason": "x"},
        {"finding": "F-1", "action": "later"},
        {"finding": "F-2", "action": "none"},
        {"finding": "F-2", "action": "task"}]})
    assert any("F-9" in p for p in problems) and any("action" in p for p in problems)
    assert any("reason" in p for p in problems) and any("item" in p for p in problems)
    _, problems = proposals.validate_dispositions(root, {"report": "ai/workspace/audit/x.md", "items": []})
    assert problems
    _, problems = proposals.validate_dispositions(root, {"report": ENGINE_REL, "items": [
        {"finding": "F-1", "action": "none", "reason": "x"}, {"finding": "F-1", "action": "issue"}]})
    assert any("twice" in p for p in problems)


def test_t14_accept_mixed_set(server, root):
    items = [{"finding": "H-01", "action": "issue"},
             {"finding": "F-2", "action": "task", "item": "Correct the scope's module name"}]
    provider = StubProvider(script=[tool_reply("propose_dispositions", {"report": T08_REL, "items": items}),
                                    text_reply("Proposed.")])
    app, svc = chat_app(server, root, provider)

    async def go(client):
        out = {"ask": await svc.audit_ask(T08_REL)}
        await wait_idle(svc)
        view = svc.view("project", fresh=True)
        pid = next(e["proposal"]["id"] for e in view["events"] if e.get("type") == "proposal")
        out["accept"] = await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})
        await wait_idle(svc)
        out["again"] = await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})
        return out

    out = with_client(app, go)
    sent = next(m["content"] for m in provider.calls[0]["messages"] if m.get("role") == "user")
    assert sent.startswith(audits.ASK_TEXT) and "H-01" in sent and "F-2" in sent
    status, body = out["accept"]
    assert status == 200, body
    assert body["kind"] == "dispositions" and body["path"] == T08_REL
    view = view_of(root, T08_REL)
    first, second = (f["disposition"] for f in view["findings"])
    assert first["action"] == "issue" and first["ref"] == f"session:{body['result']['opened']['H-01']}"
    row = next(r for r in tasks.read(root).rows if r.cells[1] == "Correct the scope's module name")
    assert second["action"] == "task" and second["ref"] == f"task:{row.key}"
    assert view["open"] == [] and out["again"][0] == 409
    text = (root / T08_REL).read_text()
    assert text.index("action: issue") < text.index("action: task")


# --- T15 to T17 (FR-07): ad-hoc audit start ---

import os  # noqa: E402
import subprocess  # noqa: E402

import engine_control  # noqa: E402

AUDIT_CONFIG = CONFIG.replace("webui:\n", "webui:\n  readable_paths: [src]\n") + (
    "roles:\n  worker: { provider: local, model: work-model }\n"
    "  reviewer: { provider: local, model: rev-model }\n")


@pytest.fixture
def aroot(root: Path) -> Path:
    (root / "ai" / "config.yaml").write_text(AUDIT_CONFIG)
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "a.py").write_text("def load():\n    pass\n")
    (root / "lib").mkdir(exist_ok=True)
    (root / "lib" / "b.py").write_text("x = 1\n")
    (root / "ai" / "state").mkdir(parents=True, exist_ok=True)
    return root


def state(root: Path) -> Path:
    return root / "ai" / "state"


def written(root: Path) -> list[str]:
    return sorted(p.name for p in state(root).glob("audit-*"))


def engine_running(root: Path) -> None:
    (state(root) / "mcp-run.json").write_text(json.dumps({"pid": os.getpid(), "task": "x"}))


async def refused(coro) -> tuple[int, dict]:
    try:
        await coro
    except audits.AuditError as e:
        return e.status, {"error": e.message, "field": e.field}
    return 200, {}


def test_t15_start_refusals(server, aroot):
    from services import tasks as tasks_service
    app, svc = chat_app(server, aroot)

    async def go(client):
        out = {}
        engine_running(aroot)
        out["running"] = await refused(svc.audit_start("project"))
        (state(aroot) / "mcp-run.json").unlink()
        tasks_service.add(aroot, MANIFEST, "Second", work={"items": [], "warnings": []})
        (aroot / "ai" / "task.md").write_text((aroot / "ai" / "task.md").read_text().replace(
            "| — | Second | Open — not raised | |", f"| `{B}` | Second | Deferred — vendor | |"))
        out["paused"] = await refused(svc.audit_start(B))
        (state(aroot) / "audit-index.md").write_text("# Audit index\n")
        out["index"] = await refused(svc.audit_start("project"))
        out["bad"] = await refused(svc.audit_start("../x"))
        return out

    out = with_client(app, go)
    assert out["running"][0] == 409 and "running" in out["running"][1]["error"]
    assert out["paused"] == (409, {"error": "paused: Deferred — vendor", "field": "target"})
    assert out["index"][0] == 409 and "audit-index.md" in out["index"][1]["error"]
    assert out["bad"][0] == 400
    assert written(aroot) == ["audit-index.md"] and not list((aroot / "ai" / "chat").rglob("new-*.jsonl"))


def test_t15_start_asks_for_index(server, aroot):
    provider = StubProvider()
    app, svc = chat_app(server, aroot, provider)

    async def go(client):
        out = await svc.audit_start("project", "big-model")
        await wait_idle(svc)
        return out

    body = with_client(app, go)
    assert body["session"] == "project"
    sent = next(m["content"] for m in provider.calls[0]["messages"] if m.get("role") == "user")
    assert sent.startswith(audits.INDEX_TEXT.format(target="the project"))
    assert "- src\n" in sent and "big-model" in sent


def test_t16_index_validation(aroot):
    bad = {"/etc/passwd": "project-relative", "src/../lib/b.py": "'..'", "lib/b.py": "readable",
           "-rf": "'-'", "src/missing.py": "does not exist", "src/a.py::not a name": "name"}
    for item, reason in bad.items():
        _, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": "project", "items": [item]})
        assert problems and repr(item)[:40].strip("'") in problems[0] and reason in problems[0], (item, problems)
    for items in ([], [f"src/a.py::f{i}" for i in range(201)], "src/a.py"):
        _, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": "project", "items": items})
        assert problems and problems[0].startswith("items:"), items
    os.symlink("/etc", aroot / "src" / "etc")
    _, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": "project", "items": ["src/etc/hosts"]})
    assert problems and "outside the project" in problems[0]
    good, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": "project",
                                                                      "items": ["src/a.py::load", "src"]})
    assert problems == [] and good["items"] == ["src/a.py::load", "src"]
    _, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": "ffffffff", "items": ["src"]})
    assert problems and "not found" in problems[0]


class FakeProc:
    pid = 4242

    def wait(self):
        return 0


def stub_popen(monkeypatch, popen) -> None:
    """subprocess.Popen replaced inside engine_control only (git and the server keep the real one)."""
    class Sub:
        def __getattr__(self, name):
            return getattr(subprocess, name)
    sub = Sub()
    sub.Popen = popen
    monkeypatch.setattr(engine_control, "subprocess", sub)


def test_t16_accept_writes_and_starts(server, aroot, monkeypatch):
    calls = []

    def fake_popen(cmd, **kw):
        calls.append(cmd)
        return FakeProc()

    stub_popen(monkeypatch, fake_popen)
    provider = StubProvider(script=[tool_reply("propose_audit_index", {"target": "project",
                                                                      "items": ["src/a.py::load", "src"]}),
                                    text_reply("Proposed.")])
    app, svc = chat_app(server, aroot, provider)

    async def go(client):
        await svc.audit_start("project")
        await wait_idle(svc)
        view = svc.view("project", fresh=True)
        pid = next(e["proposal"]["id"] for e in view["events"] if e.get("type") == "proposal")
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    status, body = with_client(app, go)
    assert status == 200, body
    assert body["path"] == "ai/state/audit-index.md"
    assert (state(aroot) / "audit-index.md").read_text() == "# Audit index\n\n- [ ] src/a.py::load\n- [ ] src\n"
    task = next(state(aroot).glob("audit-*-task.md"))
    text = task.read_text()
    assert "Audit target: project" in text and "Items: audit-index.md in the state folder" in text
    assert "Criteria: as the audit recipe states" in text and str(aroot.resolve()) in text
    cmd = calls[0]
    assert cmd[cmd.index("--task") + 1] == str(task.resolve())
    assert cmd[cmd.index("--worker-model") + 1] == "rev-model" == cmd[cmd.index("--reviewer-model") + 1]
    assert body["result"]["model"] == "rev-model"


def test_t16_accept_with_model_for_item(server, aroot, monkeypatch):
    calls = []
    stub_popen(monkeypatch, lambda cmd, **kw: calls.append(cmd) or FakeProc())
    app, svc = chat_app(server, aroot)
    svc.store.create("project")
    proposal, problems = proposals.validate_audit_index(aroot, MANIFEST, {"target": A, "items": ["src/a.py"],
                                                                          "model": "big-model"})
    assert problems == []
    pid = proposals.record(svc.store, "project", proposal)

    async def go(client):
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    status, body = with_client(app, go)
    assert status == 200, body
    assert (state(aroot) / f"audit-{A}-task.md").exists()
    assert calls[0][calls[0].index("--worker-model") + 1] == "big-model"


def test_t17_engine_control_audit(aroot, monkeypatch):
    calls = []
    stub_popen(monkeypatch, lambda cmd, **kw: calls.append(cmd) or FakeProc())
    outside = aroot / "src" / "audit-task.md"
    outside.write_text("task\n")
    inside = state(aroot) / "audit-1a2b3c4d-task.md"
    inside.write_text("task\n")
    with pytest.raises(engine_control.EngineError) as e:
        engine_control.start(aroot, mode="loop", task=str(inside), audit=True)
    assert str(e.value) == "audit start needs audit-index.md and a task file in the state folder"
    (state(aroot) / "audit-index.md").write_text("# Audit index\n\n- [ ] src\n")
    with pytest.raises(engine_control.EngineError) as e:
        engine_control.start(aroot, mode="loop", task=str(outside), audit=True)
    assert "audit start needs" in str(e.value)
    # without audit the task check refuses the untracked state-folder task
    with pytest.raises(engine_control.EngineError):
        engine_control.start(aroot, mode="loop", task=str(inside))
    record, proc = engine_control.start(aroot, mode="loop", task=str(inside), worker_model="m",
                                        reviewer_model="m", audit=True)
    assert record["task"] == str(inside) and calls
    engine_running(aroot)
    with pytest.raises(engine_control.EngineError) as e:
        engine_control.start(aroot, mode="loop", task=str(inside), audit=True)
    assert "running" in str(e.value)


def test_t17_failed_launch_removes_files(server, aroot, monkeypatch):
    def broken(cmd, **kw):
        raise OSError("no python")

    stub_popen(monkeypatch, broken)
    app, svc = chat_app(server, aroot)
    svc.store.create("project")
    proposal, _ = proposals.validate_audit_index(aroot, MANIFEST, {"target": "project", "items": ["src"]})
    pid = proposals.record(svc.store, "project", proposal)

    async def go(client):
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    status, body = with_client(app, go)
    assert status == 409 and "no python" in body["error"]
    assert written(aroot) == []


# --- FR-08: Audits routes ---

def test_fr08_routes(server, aroot):
    from services import tasks as tasks_service
    app, svc = chat_app(server, aroot)

    async def go(client):
        out = {}
        r = await client.get("/api/audits/", headers=headers())
        out["index"] = (r.status, await r.json())
        r = await client.get(f"/api/audits/report?path={ENGINE_REL}", headers=headers())
        out["report"] = (r.status, await r.json())
        r = await client.get("/api/audits/report?path=ai/config.yaml", headers=headers())
        out["bad_report"] = r.status
        out["no_reason"] = await post(client, "/api/audits/dispose", {"report": ENGINE_REL, "finding": "F-1",
                                                                     "action": "none"})
        out["issue_here"] = await post(client, "/api/audits/dispose", {"report": ENGINE_REL, "finding": "F-1",
                                                                      "action": "issue"})
        out["none"] = await post(client, "/api/audits/dispose", {"report": ENGINE_REL, "finding": "F-1",
                                                                "action": "none", "reason": "Accepted."})
        out["close_open"] = await post(client, "/api/audits/close", {"report": ENGINE_REL})
        out["issue"] = await post(client, "/api/audits/issue", {"report": ENGINE_REL, "finding": "F-2"})
        await wait_idle(svc)
        out["close"] = await post(client, "/api/audits/close", {"report": ENGINE_REL})
        tasks_service.add(aroot, MANIFEST, "Second", work={"items": [], "warnings": []})
        (aroot / "ai" / "task.md").write_text((aroot / "ai" / "task.md").read_text().replace(
            "| — | Second | Open — not raised | |", f"| `{B}` | Second | Parked — later | |"))
        out["paused"] = await post(client, "/api/audits/start", {"target": B})
        out["not_json"] = await client.post("/api/audits/close", headers=post_headers(), data="x")
        return out

    out = with_client(app, go)
    status, body = out["index"]
    assert status == 200 and {r["path"] for r in body["reports"]} == {ENGINE_REL, T08_REL}
    assert body["auditor"] == {"provider": "local", "model": "rev-model"} and body["engine_busy"] is False
    assert A in [t["uuid"] for t in body["targets"]]
    assert out["report"][0] == 200 and out["report"][1]["id"] == f"audit-{ENGINE_ID}"
    assert out["bad_report"] == 400
    assert out["no_reason"][0] == 400 and out["no_reason"][1]["field"] == "reason"
    assert out["issue_here"][0] == 400 and out["none"][0] == 200
    assert out["close_open"][0] == 409 and "F-2" in out["close_open"][1]["error"]
    assert out["issue"][0] == 200 and out["issue"][1]["session"].startswith("new-")
    assert out["close"] == (200, {"path": f"ai/workspace/audit/closed/audit-{ENGINE_ID}-report.md",
                                  "index": f"ai/workspace/audit/closed/audit-{ENGINE_ID}-index.md"})
    assert out["paused"] == (409, {"error": "paused: Parked — later", "field": "target"})  # T6 (audit start)
    assert out["not_json"].status == 400


# --- T18 (FR-05, FR-08): security and static checks ---

ROUTES = [("get", "/api/tasks/"), ("post", "/api/tasks/action"), ("post", "/api/tasks/add"),
          ("post", "/api/tasks/start"), ("post", "/api/tasks/ask"), ("get", "/api/audits/"),
          ("get", f"/api/audits/report?path={ENGINE_REL}"), ("post", "/api/audits/dispose"),
          ("post", "/api/audits/issue"), ("post", "/api/audits/task"), ("post", "/api/audits/ask"),
          ("post", "/api/audits/close"), ("post", "/api/audits/start")]


def test_t18_routes_refused_without_token_cookie_or_origin(server, aroot):
    app, svc = chat_app(server, aroot)
    body = {"report": ENGINE_REL, "finding": "F-1", "action": "none", "reason": "x", "row": "x", "item": "x",
            "target": "project"}

    async def go(client):
        out = []
        for method, path in ROUTES:
            call = getattr(client, method)
            variants = [headers(cookie=None)]
            if method == "post":
                variants += [headers(**{"Origin": ORIGIN}),  # no token
                             headers(cookie=None, **{"X-AIGO-Token": TOKEN, "Origin": ORIGIN}),
                             headers(**{"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"})]
            for h in variants:
                r = await call(path, headers=h, json=body) if method == "post" else await call(path, headers=h)
                out.append((path, r.status))
        return out

    out = with_client(app, go)
    assert all(status in (401, 403) for _, status in out), [o for o in out if o[1] not in (401, 403)]
    assert "dispositions" not in (aroot / ENGINE_REL).read_text()
    assert not (aroot / "ai" / "task.md").exists()


@pytest.mark.parametrize("name", ["tasks", "audits"])
def test_t18_static_checks(name):
    text = (REPO / "ai" / "webui" / "src" / "plugins" / name / "screen.js").read_text()
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(("*", "/*", "//")))
    assert "innerHTML" not in code and "outerHTML" not in code and "insertAdjacentHTML" not in code
    assert ".style" not in code and "style=" not in code and "setAttribute('style'" not in code
    assert "eval(" not in code and "new Function" not in code and "import(" not in code
    assert "http://" not in code and "https://" not in code
    if name == "tasks":
        drop = code.index("action === 'drop' && !window.confirm(")
        assert drop < code.index("act(row, action, reason)", drop)
    else:
        confirm = code.index("window.confirm(`Close")
        assert confirm < code.index("'/api/audits/close'")


def test_fr08_show_session_both_branches(tmp_path):
    import shutil
    import subprocess as sp
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    (tmp_path / "busy.js").write_text("export const runBusy = (b, f) => f(); export const interacting = () => false;"
                                      " export const afterInteraction = () => {};\n")
    screen = tmp_path / "screen.mjs"
    screen.write_text(AUDITS_JS.read_text().replace("'/static/busy.js'", "'./busy.js'"))
    check = tmp_path / "check.mjs"
    check.write_text(r"""
const m = await import(process.argv[2]);
const calls = [];
const a = { openSession: async (id) => calls.push(['openSession', id]) };
const b = { openPlannerSession: async (u) => calls.push(['openPlannerSession', u]) };
const out = [await m.showSession(a, { session: 'new-1a2b3c4d', title: 'N', kind: 'new' }),
             await m.showSession(b, { session: 'item-aaaaaaa1', title: 'T', kind: 'item', uuid: 'aaaaaaa1' }),
             await m.showSession(b, { session: 'project', title: 'Project', kind: 'project' }),
             m.counts({ counts: { high: 1, medium: 0, low: 2 } })];
console.log(JSON.stringify({ calls, out }));
""")
    done = sp.run([node, str(check), screen.as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    got = json.loads(done.stdout)
    assert got["calls"] == [["openSession", "new-1a2b3c4d"], ["openPlannerSession", "aaaaaaa1"]]
    assert got["out"][2] == "Session Project opened — select it in the chat list"
    assert got["out"][3] == "H 1 · L 2"
