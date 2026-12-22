"""Remediation of change-af917615 (change-6a18c2a1 FR-01 to FR-06;
prompt-6a18c2a1 A1, A4 to A10; A2, A3 and the archive part of A5 are in
tests/engine/test_audit_run_scope.py).

The screens run under node with the stub DOM of test_webui_c2_remediation.py;
the services and the chat use the fixtures of test_webui_audits.py. No
network, no model, no engine process.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from chat_support import StubProvider, text_reply, tool_reply
from fixture_project import C
from test_webui_audits import (A, ENGINE_REL, ENGINE_REPORT, T08_REL, T08_REPORT, FakeProc, aroot,  # noqa: F401
                               chat_app, post, root, stub_popen, view_of, wait_idle)
from test_webui_c2_remediation import BUSY_JS, DOM_JS
from webui_support import REPO, headers, with_client

from scope import DISPOSITIONS_MARKER
from services import audits
from services import help as help_service

PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
APP_JS = REPO / "ai" / "webui" / "static" / "app.js"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


# --- node harness: one screen under the stub DOM, tips as app.js derives them ---

SCREEN_JS = r"""
import { walk } from './dom.mjs';
import { render } from './screen.mjs';
const CFG = JSON.parse(process.argv[2]);
globalThis.CSS = { escape: x => x };
document.querySelector = () => null;
const tipText = id => (id && CFG.controls[id]) || '';
const { tipFor, tipIds } = new Function('tipText', CFG.tips + `
  return { tipFor, tipIds: (node, screen) => ({ id: node.id || '', slug: tipSlug(labelOf(node)), kind: kindOf(node) }) };
`)(tipText);
const element = new El('main');
const api = {
  element, active: () => true, on() {}, open() {}, openSession: async () => {},
  get: async path => { if (path in CFG.get) return CFG.get[path]; throw new Error(`unexpected GET ${path}`); },
  post: async path => { throw new Error(`unexpected POST ${path}`); },
};
const tick = () => new Promise(r => setTimeout(r, 5));
await render(api);
const seen = {};
function collect() {
  for (const n of walk(element)) {
    if (!(n instanceof El) || !['BUTTON', 'SELECT', 'INPUT', 'TEXTAREA'].includes(n.tagName)) continue;
    const ids = tipIds(n, CFG.screen);
    seen[`${n.tagName} ${ids.id || ids.slug || ids.kind}`] = tipFor(n, CFG.screen);
  }
}
collect();
const first = walk(element).filter(n => n instanceof El);
for (const label of CFG.click || []) {
  const b = walk(element).find(n => n instanceof El && n.tagName === 'BUTTON' && n.textContent === label);
  b.listeners.click[0]();
  await tick();
  collect();
  const cancel = walk(element).find(n => n instanceof El && n.tagName === 'BUTTON' && n.textContent === 'Cancel');
  cancel.listeners.click[0]();
  await tick();
}
console.log(JSON.stringify({ seen, nodes: first.map(n => ({ tag: n.tagName, cls: n.className, text: n.textContent,
  disabled: n.disabled })) }));
process.exit(0);
"""


def _function(name: str) -> str:
    """The source of one top-level function of app.js."""
    m = re.search(rf"^function {name}\(.*?^\}}\n", APP_JS.read_text(), re.S | re.M)
    assert m, f"{name} missing in app.js"
    return m.group(0)


def run_screen(tmp_path: Path, screen: str, get: dict, click: tuple = ()) -> dict:
    """Render a plugin's screen with the GET answers; {seen: control -> tip, nodes}."""
    d = tmp_path / f"screen-{screen}"
    d.mkdir(exist_ok=True)
    source = (PLUGINS / screen / "screen.js").read_text().replace("'/static/busy.js'", "'./busy.mjs'")
    (d / "screen.mjs").write_text(source)
    (d / "dom.mjs").write_text(DOM_JS)
    (d / "busy.mjs").write_text(BUSY_JS)
    (d / "run.mjs").write_text(SCREEN_JS)
    cfg = {"screen": screen, "get": get, "click": list(click),
           "controls": help_service.load_catalogue()["controls"],
           "tips": "".join(_function(n) for n in ("tipSlug", "labelOf", "kindOf", "tipFor"))}
    done = subprocess.run([NODE, str(d / "run.mjs"), json.dumps(cfg)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def finding(fid: str, **more) -> dict:
    return {"id": fid, "severity": "low", "origin": "unknown", "location": "src/a.py", "type": "", "text": "x",
            "disposition": None, **more}


def audits_get(**report) -> dict:
    """The GET answers of the Audits screen with one report."""
    view = {"id": "audit-1a2b3c4d", "path": "ai/workspace/audit/audit-1a2b3c4d-report.md", "class": "ad-hoc",
            "target": "project", "status": "open", "auditor": None, "autonomy": None, "index": None,
            "counts": {"low": 1}, "findings": [finding("F-1")], "open": ["F-1"], "warnings": [], **report}
    return {"/api/audits/": {"reports": [view], "auditor": {"provider": "local", "model": "rev-model"},
                             "engine_busy": False, "busy_reason": None, "targets": []},
            "/api/chat/models": {"providers": []}}


# --- A1 (FR-01): the help catalogue covers the Task register and Audits screens ---

TASK_ACTIONS = ("Plan", "Defer", "Park", "Drop", "Start work item", "Resume")
CONTROLS = {
    "tasks": {"tasks.newTask", "tasks.add", "tasks.ask-planner-to-word-it", "tasks.plan", "tasks.defer",
              "tasks.park", "tasks.drop", "tasks.start-work-item", "tasks.resume", "tasks.reason-to-defer",
              "tasks.reason-to-park", "tasks.reason-to-drop", "tasks.cancel"},
    "audits": {"audits.audTarget", "audits.audBy", "audits.start-ad-hoc-audit", "audits.create-issue-with-planner",
               "audits.add-to-task-register", "audits.no-action", "audits.text",
               "audits.ask-planner-about-this-audit", "audits.close-audit"},
}


def test_a1_screen_entries_in_navigation_order():
    screens = help_service.load_catalogue()["screens"]
    assert screens["tasks"]["title"] == "Task register" and screens["tasks"]["anchor"] == "70-task-register"
    assert screens["audits"]["title"] == "Audits" and screens["audits"]["anchor"] == "100-audits"
    order = {p.parent.name: int(re.search(r"(?m)^order: (\d+)", p.read_text()).group(1))
             for p in PLUGINS.glob("*/plugin.yaml")}
    assert list(screens) == sorted(order, key=order.get)


@pytest.mark.parametrize("screen", ["tasks", "audits"])
def test_a1_control_ids_have_a_text(screen):
    controls = help_service.load_catalogue()["controls"]
    assert {c for c in controls if c.startswith(f"{screen}.")} == CONTROLS[screen]


@needs_node
def test_a1_every_task_control_has_a_tip(tmp_path):
    rules = {"statuses": [], "initial": "Open", "linked": "Active", "paused": ["Deferred", "Parked"],
             "reason_required": ["defer", "park", "drop"], "actions": {}}
    row = {"key": "aaaaaaaaaaaa-0", "id": "—", "item": "Task", "status": "Planned", "status_text": "Planned",
           "note": "", "references": "", "uuid": None, "automatic": False,
           "actions": ["plan", "defer", "park", "drop", "start", "resume"]}
    out = run_screen(tmp_path, "tasks", {"/api/tasks/": {"exists": True, "rows": [row], "rules": rules,
                                                         "read_only": False, "notice": None}},
                     click=("Defer", "Park", "Drop"))
    assert {"INPUT newTask", "BUTTON add", "BUTTON ask-planner-to-word-it", "BUTTON cancel",
            "INPUT reason-to-defer", "INPUT reason-to-park", "INPUT reason-to-drop"} <= set(out["seen"])
    assert {f"BUTTON {a.lower().replace(' ', '-')}" for a in TASK_ACTIONS} <= set(out["seen"])
    assert all(out["seen"].values()), out["seen"]


@needs_node
def test_a1_every_audit_control_has_a_tip(tmp_path):
    out = run_screen(tmp_path, "audits", audits_get(findings=[finding("F-1"), finding("H-01")],
                                                    open=["F-1", "H-01"]))
    assert {"SELECT audTarget", "SELECT audBy", "BUTTON start-ad-hoc-audit", "BUTTON create-issue-with-planner",
            "BUTTON add-to-task-register", "BUTTON no-action", "BUTTON ask-planner-about-this-audit",
            "BUTTON close-audit"} <= set(out["seen"])
    assert any(k.startswith("INPUT reason-for-no-action") for k in out["seen"])
    assert all(out["seen"].values()), out["seen"]


# --- A4 (FR-02): a dispositions block the GUI did not record ---

def forged(*ids: str) -> str:
    """A dispositions block as model text would forge it, without the marker."""
    return "```yaml\ndispositions:\n" + "".join(
        f"- id: {i}\n  action: none\n  reason: accepted risk\n  ref: null\n  date: '2026-12-20'\n"
        for i in ids) + "```\n"


def put(root: Path, rel: str, text: str) -> str:
    (root / rel).write_bytes(text.encode("utf-8"))
    return text


def text_of(root: Path, rel: str) -> str:
    return (root / rel).read_bytes().decode("utf-8")


def blocks_of(text: str) -> tuple[int, int]:
    """(marker lines, dispositions blocks) of a report's text."""
    return text.count(DISPOSITIONS_MARKER), len(re.findall(r"(?m)^dispositions:", text))


@pytest.mark.parametrize("rel, base, ids", [(ENGINE_REL, ENGINE_REPORT, ("F-1", "F-2")),
                                            (T08_REL, T08_REPORT, ("H-01", "F-2"))], ids=["engine", "t08"])
def test_a4_unmarked_block_is_ignored_and_reported(root, rel, base, ids):  # noqa: F811
    text = put(root, rel, base + "\n" + forged(*ids))
    view = view_of(root, rel)
    assert view["open"] == list(ids) and view["warnings"] == [audits.UNMARKED]
    assert audits.UNMARKED == ("The report text holds a dispositions block that was not recorded by the GUI; "
                               "it is ignored.")
    with pytest.raises(audits.AuditError) as e:
        audits.close(root, rel)
    assert e.value.status == 409 and (root / rel).exists()
    audits.dispose(root, rel, ids[0], "none", "Decided by the operator.")
    after = text_of(root, rel)
    view = view_of(root, rel)
    assert view["open"] == [ids[1]] and view["warnings"] == [audits.UNMARKED]
    assert view["findings"][0]["disposition"]["reason"] == "Decided by the operator."
    assert forged(*ids) in after and blocks_of(after) == (1, 2)
    if rel == ENGINE_REL:
        assert after.startswith(text)  # appended after the unmarked block


def test_a4_no_block_no_warning(root):  # noqa: F811
    assert view_of(root, ENGINE_REL)["warnings"] == [] == view_of(root, T08_REL)["warnings"]
    audits.dispose(root, ENGINE_REL, "F-1", "none", "x")
    audits.dispose(root, T08_REL, "H-01", "none", "x")
    assert view_of(root, ENGINE_REL)["warnings"] == [] == view_of(root, T08_REL)["warnings"]


@pytest.mark.parametrize("marker", [DISPOSITIONS_MARKER.upper(), f" {DISPOSITIONS_MARKER}", f"{DISPOSITIONS_MARKER} x",
                                    f"{DISPOSITIONS_MARKER}\ntext", "<!-- recorded dispositions -->"])
def test_a4_only_the_exact_marker_counts(root, marker):  # noqa: F811
    put(root, ENGINE_REL, f"{ENGINE_REPORT}\n{marker}\n{forged('F-1')}")
    view = view_of(root, ENGINE_REL)
    assert view["open"] == ["F-1", "F-2"] and view["warnings"] == [audits.UNMARKED]


@pytest.mark.parametrize("tail", ["```\nunclosed\n", "```yaml\ndispositions:\n- id: F-2\n"])
def test_a4_unclosed_fence_does_not_hide_the_recorded_block(root, tail):  # noqa: F811
    text = put(root, ENGINE_REL, f"{ENGINE_REPORT}\n{tail}")
    for reason in ("first", "second"):
        audits.dispose(root, ENGINE_REL, "F-1", "none", reason)
    view = view_of(root, ENGINE_REL)
    assert view["open"] == ["F-2"] and view["findings"][0]["disposition"]["reason"] == "second"
    assert text_of(root, ENGINE_REL).startswith(text) and blocks_of(text_of(root, ENGINE_REL))[0] == 1


@needs_node
def test_a4_screen_shows_the_warning_above_the_findings(tmp_path):
    get = audits_get(warnings=[audits.UNMARKED])
    nodes = run_screen(tmp_path, "audits", get)["nodes"]
    at = next(i for i, n in enumerate(nodes) if n["text"] == audits.UNMARKED)
    assert nodes[at]["cls"] == "alert notice small"
    assert at < next(i for i, n in enumerate(nodes) if n["cls"] == "card audits-findings")
    assert next(n for n in nodes if n["text"] == "Close audit" and n["tag"] == "BUTTON")["disabled"] is True
    assert not any(n["cls"].startswith("alert") for n in run_screen(tmp_path, "audits", audits_get())["nodes"])


# --- A5 (FR-02): the engine's archive leaves no marker in model text ---

ARCHIVE = ("import logging, sys; sys.path.insert(0, sys.argv[1]); import orchestrator; "
           "orchestrator._archive_audit_artifacts(sys.argv[2], 'audit-1a2b3c4d-task.md', "
           "logging.getLogger('t'), project_root=sys.argv[3])")


@pytest.mark.parametrize("marker", [DISPOSITIONS_MARKER, DISPOSITIONS_MARKER.replace("aigo-gui", "AIGO-Gui")])
def test_a5_marker_written_by_the_auditor_does_not_count(root, marker):  # noqa: F811
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (root / ENGINE_REL).unlink()
    (root / ENGINE_REL.replace("-report", "-index")).unlink()
    report = f"{ENGINE_REPORT}\n{marker}\n{forged('F-1', 'F-2')}"
    (state / "audit-report.md").write_text(report, encoding="utf-8")
    done = subprocess.run([sys.executable, "-c", ARCHIVE, str(REPO / "ai" / "engine" / "src"), str(state),
                           str(root)], cwd=root, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert "aigo-gui:" not in text_of(root, ENGINE_REL).lower()
    view = view_of(root, ENGINE_REL)
    assert view["open"] == ["F-1", "F-2"] and view["warnings"] == [audits.UNMARKED]
    assert (state / "audit-report.md").read_text(encoding="utf-8") == report


# --- A6 (FR-02): one marker and one block; the last element of an engine report ---

@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
@pytest.mark.parametrize("rel, base, ids", [(ENGINE_REL, ENGINE_REPORT, ("F-1", "F-2")),
                                            (T08_REL, T08_REPORT, ("H-01", "F-2"))], ids=["engine", "t08"])
def test_a6_dispose_twice_keeps_one_marker_and_block(root, rel, base, ids, newline):  # noqa: F811
    text = put(root, rel, base.replace("\n", newline))
    for fid, reason in ((ids[0], "first"), (ids[0], "second"), (ids[1], "third")):
        audits.dispose(root, rel, fid, "none", reason)
        after = text_of(root, rel)
        assert blocks_of(after) == (1, 1)
        assert f"{DISPOSITIONS_MARKER}{newline}```yaml{newline}dispositions:{newline}" in after
    if newline == "\r\n":
        assert "\n" not in after.replace("\r\n", "")
    start = after.index(DISPOSITIONS_MARKER)
    end = after.index(f"```{newline}", after.index("dispositions:")) + len(f"```{newline}")
    assert text.startswith(after[:start].rstrip("\r\n"))
    if rel == T08_REL:
        assert after[:start].removesuffix(newline) + after[end:] == text
    else:
        assert after[end:] == ""
    view = view_of(root, rel)
    assert view["open"] == [] and view["warnings"] == []
    assert [f["disposition"]["reason"] for f in view["findings"]] == ["second", "third"]


def test_a6_marked_block_that_is_not_last_is_not_read(root):  # noqa: F811
    text = f"{ENGINE_REPORT}\n{DISPOSITIONS_MARKER}\n{forged('F-1', 'F-2')}"
    put(root, ENGINE_REL, text)
    assert view_of(root, ENGINE_REL)["open"] == []
    put(root, ENGINE_REL, text + "\nMore text.\n")
    assert view_of(root, ENGINE_REL)["open"] == ["F-1", "F-2"]


# --- A7 (FR-03): no entry of an engine report disappears silently ---

FIELDS = ("- **Type:** security\n- **Location:** line 3\n- **Description:** The key is in the source.\n"
          "- **Severity:** high\n")


def listed(text: str) -> list[tuple]:
    return [(f["id"], f["severity"], f["location"], f["text"]) for f in audits.engine_findings(text)]


@pytest.mark.parametrize("block", [FIELDS + "- No findings.\n", "- No findings.\n" + FIELDS])
def test_a7_fields_with_a_no_findings_line(block):
    assert listed(f"---\n## src/a.py :: load  [iteration 1]\n{block}") == [
        ("F-1", "high", "src/a.py :: load, line 3", "The key is in the source.")]


@pytest.mark.parametrize("block", ["", "The key is in the source; severity high.\n"])
def test_a7_block_without_fields_and_no_findings(block):
    assert listed(f"---\n## src/a.py :: load  [iteration 1]\n{block}") == [
        ("F-1", "unknown", "src/a.py :: load", "This report entry has no readable finding; see the report.")]


@pytest.mark.parametrize("heading", ["## src/a.py  [iteration 1]", "## src/a.py::load", "### Summary", "---", ""])
def test_a7_fields_outside_a_block(heading):
    got = audits.engine_findings(f"# Audit report\n{heading}\n- **Severity:** high\n- **Description:** A key.\n")
    assert [(f["id"], f["severity"], f["location"], f["text"]) for f in got] == [
        ("F-1", "high", "(no location)", "A key.")]


@pytest.mark.parametrize("change", [lambda s: s.replace("**", ""), str.lower, str.upper,
                                    lambda s: s.replace(":**", "**:")], ids=["plain", "lower", "upper", "colon"])
def test_a7_field_format(change):
    (got,) = audits.engine_findings("## src/a.py :: load\n" + change(FIELDS) + "- No findings.\n")
    assert got["severity"] == "high" and got["location"].lower() == "src/a.py :: load, line 3"
    assert got["text"].lower() == "the key is in the source." and got["type"].lower() == "security"


def test_a7_numbering_in_file_order_and_plain_no_findings_skipped():
    text = ("## a.py :: one  [iteration 1]\n- No findings.\n---\n## b.py :: two  [iteration 2]\n" + FIELDS
            + "---\n## c.py\n- Severity: low\n---\n## d.py :: four  [iteration 4]\nnothing readable\n")
    assert [(i, s, loc) for i, s, loc, _ in listed(text)] == [
        ("F-1", "high", "b.py :: two, line 3"), ("F-2", "low", "(no location)"), ("F-3", "unknown", "d.py :: four")]


def test_a7_hidden_finding_keeps_the_audit_open(root):  # noqa: F811
    put(root, ENGINE_REL, ENGINE_REPORT.replace("- **Severity:** medium\n", "- **Severity:** high\n- No findings.\n"))
    audits.dispose(root, ENGINE_REL, "F-2", "none", "x")
    assert view_of(root, ENGINE_REL)["counts"]["high"] == 1
    with pytest.raises(audits.AuditError) as e:
        audits.close(root, ENGINE_REL)
    assert e.value.status == 409 and "F-1" in e.value.message


def test_a7_recorded_block_is_no_finding(root):  # noqa: F811
    audits.dispose(root, ENGINE_REL, "F-1", "none", "- Severity: high")
    audits.dispose(root, ENGINE_REL, "F-2", "none", "Severity: high")
    assert [f["id"] for f in view_of(root, ENGINE_REL)["findings"]] == ["F-1", "F-2"]


# --- A8 (FR-05): the operator's auditor model ---

def index_call(target: str = "project", **more) -> list:
    """The stub planner's two replies: propose_audit_index, then a text."""
    return [tool_reply("propose_audit_index", {"target": target, "items": ["src/a.py"], **more}),
            text_reply("Proposed.")]


def last_proposal(svc, session: str) -> dict:
    return [e["proposal"] for e in svc.view(session, fresh=True)["events"] if e.get("type") == "proposal"][-1]


@pytest.mark.parametrize("rebuild", [False, True], ids=["index", "rebuilt"])
@pytest.mark.parametrize("target, session", [("project", "project"), (A, f"item-{A}")], ids=["project", "item"])
@pytest.mark.parametrize("passed", [{}, {"model": "planner-choice"}], ids=["omitted", "other"])
def test_a8_chosen_model_runs(server, aroot, monkeypatch, passed, target, session, rebuild):  # noqa: F811
    calls = []
    stub_popen(monkeypatch, lambda cmd, **kw: calls.append(cmd) or FakeProc())
    app, svc = chat_app(server, aroot, StubProvider(script=index_call(target, **passed)))
    request = {"target": target, "model": "big-model"}

    async def go(client):
        if rebuild:  # between the start and the proposal
            offered = svc._with_auditor

            def with_auditor(session_id, proposal):
                (svc.store.folder / "index.json").unlink()
                assert svc.store.get(session_id)["audit_request"] == request
                return offered(session_id, proposal)
            monkeypatch.setattr(svc, "_with_auditor", with_auditor)
        out = await svc.audit_start(target, "big-model")
        assert out["session"] == session
        assert svc.store.get(session)["audit_request"] == request
        await wait_idle(svc)
        proposal = last_proposal(svc, session)
        accept = await post(client, f"/api/proposals/{proposal['id']}/accept", {"session": session})
        return proposal, accept

    proposal, (status, body) = with_client(app, go)
    assert proposal["model"] == "big-model" == proposal["fields"]["model"]
    assert status == 200, body
    assert body["result"]["model"] == "big-model"
    assert calls[0][calls[0].index("--worker-model") + 1] == "big-model"
    assert calls[0][calls[0].index("--reviewer-model") + 1] == "big-model"
    assert "audit_request" not in svc.store.get(session)
    assert "audit_request" not in next(e for e in svc.store.rebuild_index() if e["id"] == session)


def test_a8_request_is_recorded_before_the_message(server, aroot):  # noqa: F811
    app, svc = chat_app(server, aroot)

    async def go(client):
        await svc.audit_start("project")
        await wait_idle(svc)

    with_client(app, go)
    events, _ = svc.store.read_events("project")
    kinds = [(e["type"], e.get("audit_request")) for e in events]
    assert kinds[0] == ("settings", {"target": "project", "model": None}) and kinds[1][0] == "message"


def test_a8_no_model_chosen_drops_the_planners(server, aroot):  # noqa: F811
    app, svc = chat_app(server, aroot, StubProvider(script=index_call(model="planner-choice")))

    async def go(client):
        await svc.audit_start("project")
        await wait_idle(svc)

    with_client(app, go)
    proposal = last_proposal(svc, "project")
    assert proposal["model"] is None and "model" not in proposal["fields"]


def test_a8_other_target_keeps_its_own_model(server, aroot, monkeypatch):  # noqa: F811
    stub_popen(monkeypatch, lambda cmd, **kw: FakeProc())
    app, svc = chat_app(server, aroot, StubProvider(script=index_call(A, model="planner-choice")))

    async def go(client):
        await svc.audit_start("project", "big-model")
        await wait_idle(svc)
        proposal = last_proposal(svc, "project")
        return proposal, await post(client, f"/api/proposals/{proposal['id']}/accept", {"session": "project"})

    proposal, (status, body) = with_client(app, go)
    assert proposal["target"] == A and proposal["model"] == "planner-choice" == proposal["fields"]["model"]
    assert status == 200 and body["result"]["model"] == "planner-choice"
    # the project's audit start is not answered by the other target's index
    assert svc.store.get("project")["audit_request"] == {"target": "project", "model": "big-model"}


def test_a8_failed_accept_keeps_the_request(server, aroot, monkeypatch):  # noqa: F811
    def broken(cmd, **kw):
        raise OSError("no python")

    stub_popen(monkeypatch, broken)
    app, svc = chat_app(server, aroot, StubProvider(script=index_call()))

    async def go(client):
        await svc.audit_start("project", "big-model")
        await wait_idle(svc)
        pid = last_proposal(svc, "project")["id"]
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    assert with_client(app, go)[0] == 409
    assert svc.store.get("project")["audit_request"]["model"] == "big-model"


def test_a8_refused_start_records_nothing(server, aroot):  # noqa: F811
    app, svc = chat_app(server, aroot)

    async def go(client):
        await svc.audit_start("project", "big-model")
        await wait_idle(svc)
        svc.running["project"] = "busy"
        with pytest.raises(Exception, match="a reply is running"):
            await svc.audit_start("project", "other-model")
        svc.running.clear()

    with_client(app, go)
    assert svc.store.get("project")["audit_request"]["model"] == "big-model"


# --- A9 (FR-06): a register without rules is not written ---

def without_rules(root: Path) -> None:  # noqa: F811
    """The project gets its own copy of the governance model without the task_register block."""
    folder = root / "ai" / "governance"
    source = folder.resolve()
    if folder.is_symlink():
        folder.unlink()
        shutil.copytree(source, folder)
    path = folder / "software-engineering" / "manifest.yaml"
    text, n = re.subn(r"(?m)^task_register:\n(?:[ #].*\n|\n)*", "", path.read_text())
    assert n == 1
    path.write_text(text)


@pytest.mark.parametrize("rules", [False, True], ids=["without rules", "with rules"])
def test_a9_get_tasks(server, root, rules):  # noqa: F811
    if not rules:
        without_rules(root)
    text = ("# Task Register\n\n| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
            f"| `{C}` | Gamma | Active | old |\n|`{A}`|  Alpha|Planned | old |\n")
    path = root / "ai" / "task.md"
    path.write_bytes(text.encode())
    before = path.stat()
    app, _ = chat_app(server, root)

    async def go(client):
        r = await client.get("/api/tasks/", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200 and body["read_only"] is not rules
    if rules:
        assert [r["item"] for r in body["rows"]] == ["Alpha"]
        assert "Gamma" not in path.read_text() and "old" not in path.read_text()
    else:
        assert [(r["item"], r["status_text"], r["references"]) for r in body["rows"]] == [
            ("Gamma", "Active", "old"), ("Alpha", "Planned", "old")]
        assert all(r["actions"] == [] for r in body["rows"])
        assert path.read_bytes() == text.encode()
        assert (path.stat().st_ino, path.stat().st_mtime_ns) == (before.st_ino, before.st_mtime_ns)


# --- A10 (audit-af917615 F-07): a symlinked report ---

@pytest.mark.parametrize("inside", [True, False], ids=["project", "outside"])
def test_a10_symlinked_report_is_not_found(server, root, tmp_path, inside):  # noqa: F811
    target = (root / "ai" / "elsewhere.md") if inside else (tmp_path / "outside.md")
    target.write_text(ENGINE_REPORT, encoding="utf-8")
    rel = "ai/workspace/audit/audit-9f9f9f9f-report.md"
    os.symlink(target, root / rel)
    for call in (lambda: audits.report_path(root, rel), lambda: audits.report_path(root, rel, open_only=False),
                 lambda: audits.dispose(root, rel, "F-1", "none", "x"), lambda: audits.close(root, rel)):
        with pytest.raises(audits.AuditError) as e:
            call()
        assert e.value.status == 404
    app, _ = chat_app(server, root)

    async def go(client):
        r = await client.get(f"/api/audits/report?path={rel}", headers=headers())
        return [r.status, (await post(client, "/api/audits/dispose", {
            "report": rel, "finding": "F-1", "action": "none", "reason": "x"}))[0],
            (await post(client, "/api/audits/close", {"report": rel}))[0]]

    assert with_client(app, go) == [404, 404, 404]
    assert target.read_text(encoding="utf-8") == ENGINE_REPORT and (root / rel).is_symlink()
    assert rel not in [r["path"] for r in audits.reports(root)]
