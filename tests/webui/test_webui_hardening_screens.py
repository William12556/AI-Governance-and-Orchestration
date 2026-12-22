"""RC1 hardening part 2 of the web GUI: screens, guides and documents
(change-a4efecdd; prompt-a4efecdd P1 to P9, P11 and P12; P10 is in
tests/engine/test_propagate_merge_blobs.py).

The screens and chat.js run under Node with the stub DOM of
test_webui_c2_remediation.py. The positions of P1 are measured in the
headless smoke; the test here checks the layout rules they follow from.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_webui_c2_remediation import BUSY_JS, DOM_JS
from test_webui_hardening_services import PAGE_JS
from webui_support import REPO

from manifest import load_manifest, locate_manifest
from services import help as help_service

WEBUI = REPO / "ai" / "webui"
STATIC = WEBUI / "static"
PLUGINS = WEBUI / "src" / "plugins"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

# the stub DOM with the removal of nodes; scrolled: the elements brought into view
DOM_MORE = r"""
El.prototype.remove = function () { const p = this.parentElement; if (p) p.children = p.children.filter(c => c !== this); this.parentElement = null; };
Object.defineProperty(El.prototype, 'firstElementChild', { get() { return this.children[0] || null; } });
globalThis.scrolled = [];
globalThis.Node = El;
Object.defineProperty(El.prototype, 'lastChild', { get() { return this.children[this.children.length - 1] || null; } });
El.prototype.scrollIntoView = function () { scrolled.push(this); };
"""
SPLIT_JS = "export function splitPane() {}\n"
HELPERS_JS = r"""
const rows = () => all().filter(n => n.tagName === 'TR');
const click = async n => { n.listeners.click[0]({ preventDefault() {}, stopPropagation() {} }); await tick(); };
const selected = () => rows().filter(n => /\bsel\b/.test(n.className)).map(n => n.textContent);
const chips = () => all().filter(n => /^chip\b/.test(n.className)).map(n => [n.textContent, n.dataset.tip || null]);
"""


def page(tmp_path: Path, plugin: str, gets: dict, script: str, params: dict | None = None) -> dict:
    """The value of `out` after script ran against the plugin's screen, opened with params."""
    folder = tmp_path / "node"
    folder.mkdir(exist_ok=True)
    source = (PLUGINS / plugin / "screen.js").read_text(encoding="utf-8")
    for name in ("busy", "split"):
        source = source.replace(f"'/static/{name}.js'", f"'./{name}.mjs'")
    head = PAGE_JS.replace("params: {}", f"params: {json.dumps(params or {})}")
    first, last = head.split("await render(api);")
    files = {"screen.mjs": source, "dom.mjs": DOM_JS + DOM_MORE, "busy.mjs": BUSY_JS, "split.mjs": SPLIT_JS,
             "run.mjs": first + HELPERS_JS + "await render(api);" + last + script
             + "\nconsole.log(JSON.stringify(out));\nprocess.exit(0);\n"}
    for name, content in files.items():
        (folder / name).write_text(content, encoding="utf-8")
    done = subprocess.run([shutil.which("node"), str(folder / "run.mjs"), json.dumps(gets)], capture_output=True,
                          text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- P1 (FR-01): the drawer lies in the message area, above the composer ---

def test_p1_the_drawer_is_placed_in_the_message_area():
    chat = (STATIC / "chat.js").read_text(encoding="utf-8")
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    assert "area.append(msgs);" in chat and "main.append(bar, notices, area, composer);" in chat
    assert re.search(r"createSettings\(\{\s*get, post, host: area,", chat)
    assert re.search(r"^\.carea\{position:relative;flex:1 1 auto;[^}]*min-height:0\}", css, re.M)
    assert re.search(r"^\.composer\{[^}]*flex:none\}", css, re.M)
    # an open drawer keeps a low stacked region as high as it and the composer need
    assert re.search(r"^body\.stack aside:not\(\.collapsed\):has\(\.cdrawer:not\(\[hidden\]\)\)\{min-height:min\(", css, re.M)


# --- P2 (FR-02): a link selects its run or report, once ---

RUNS = [{"id": f"engine_20261222-10000{n}", "started": f"2026-12-22T10:00:0{n}", "task": None, "outcome": outcome,
         "iterations": 1, "models": None, "log": "x.LOG"} for n, outcome in ((3, "running"), (2, "SHIPPED"), (1, "BLOCKED"))]
ENGINE = {"engine": {"status": "running", "iteration": 1, "task_ref": None}, "current_run": RUNS[0]["id"], "ready": [],
          "roles": {}, "run_type": {"name": "loop", "worker": "w", "reviewer": "r"}, "budget": {"present": False},
          "stages_before": [], "loop_gates": ["syntax"]}
ENGINE_GETS = {"/api/engine/": ENGINE, "/api/engine/runs": {"runs": RUNS}, "/api/chat/models": {"providers": []},
               **{f"/api/engine/runs/{r['id']}": {"run": r, "gates": [], "log": [f"log of {r['id']}"], "from": 0}
                  for r in RUNS}}
ENGINE_SCRIPT = r"""
const now = () => ({ head: all().find(n => n.tagName === 'H2' && /run/i.test(n.textContent)).textContent,
  log: all().find(n => n.id === 'engineLog').textContent, sel: selected().length, gone: alerts() });
out.first = now(); out.scrolled = scrolled.map(n => n.dataset.run);
await emit('state', { areas: ['engine'] }); out.again = now();
if (rows().find(n => n.dataset.run === 'engine_20261222-100001')) {
  await click(rows().find(n => n.dataset.run === 'engine_20261222-100001'));
  await emit('state', { areas: ['engine'] }); out.chosen = now(); }
out.reveals = scrolled.length;
"""


@needs_node
def test_p2_engine_run(tmp_path):
    listed = page(tmp_path, "engine", ENGINE_GETS, ENGINE_SCRIPT, {"run": RUNS[1]["id"]})
    for state in (listed["first"], listed["again"]):
        assert state["head"].startswith(f"Run {RUNS[1]['id']}") and state["log"] == f"log of {RUNS[1]['id']}"
        assert state["sel"] == 1 and state["gone"] == []
    assert listed["scrolled"] == [RUNS[1]["id"]] and listed["reveals"] == 1
    assert listed["chosen"]["log"] == f"log of {RUNS[2]['id']}"  # the operator's later choice stays

    current = page(tmp_path, "engine", ENGINE_GETS, ENGINE_SCRIPT, {"run": RUNS[0]["id"]})
    assert current["first"]["head"].startswith("Current run") and current["scrolled"] == [RUNS[0]["id"]]


@needs_node
@pytest.mark.parametrize("case", ["unlisted", "log deleted"])
def test_p2_engine_run_that_is_gone(tmp_path, case):
    run = "engine_20250101-000000" if case == "unlisted" else RUNS[1]["id"]
    gets = {**ENGINE_GETS, f"/api/engine/runs/{run}": {"error": "not found"}}
    out = page(tmp_path, "engine", gets, ENGINE_SCRIPT, {"run": run})
    for state in (out["first"], out["again"]):
        assert state["gone"] == [f"Run {run} is no longer available"]
        assert state["head"].startswith("Current run") and state["log"] == f"log of {RUNS[0]['id']}"
    assert out["chosen"]["gone"] == []


UUID, OTHER = "bbbbbbb2", "aaaaaaa1"


def overview_data(uuid: str | None, **more) -> dict:
    runs = [{"id": f"t-{n}", "uuid": uuid, "started": f"2026-12-22T10:00:0{n}", "target": "local", "level": "targeted",
             "status": "pass", "counts": None} for n in (2, 1)]
    return {"targets": [{"name": "local", "levels": ["targeted"], "display": {"run": ["pytest", "{targets}"]}}],
            "errors": [], "builtin": False, "items": [{"uuid": OTHER, "title": "Alpha"}, {"uuid": UUID, "title": "Beta"}],
            "steps": [], "runs": runs, "active": None, "prefill": {}, "python": "python3", "engine_running": False,
            "plan": None, **more}


def run_record(run: str, uuid: str = UUID, status: str = "pass", **more) -> dict:
    return {"id": run, "uuid": uuid, "target": "local", "level": "targeted", "targets": [], "commands": {},
            "status": status, "counts": None, "output": [f"output of {run}"], **more}


TESTS_GETS = {"/api/tests/": overview_data(OTHER), f"/api/tests/?uuid={OTHER}": overview_data(OTHER),
              f"/api/tests/?uuid={UUID}": overview_data(UUID), "/api/tests/runs/t-1": run_record("t-1"),
              "/api/tests/runs/t-2": run_record("t-2"), "/api/tests/runs/t-9": {"error": "not found"}}
TESTS_SCRIPT = r"""
const now = () => ({ item: all().find(n => n.id === 'testSel').children.find(o => o.selected).value,
  output: all().find(n => n.className === 'tests-log').textContent, gone: alerts() });
out.first = now();
await emit('state', { areas: ['engine'] }); out.again = now();
await click(rows().find(n => n.dataset.id === 't-2')); await emit('state', { areas: ['engine'] }); out.chosen = now();
"""


@needs_node
def test_p2_tests_uuid_and_run(tmp_path):
    out = page(tmp_path, "tests", TESTS_GETS, TESTS_SCRIPT, {"uuid": UUID, "run": "t-1"})
    assert out["first"] == out["again"] == {"item": UUID, "output": "output of t-1", "gone": []}
    assert out["chosen"]["output"] == "output of t-2"

    active = run_record("t-3", status="running", output=["busy"])
    gets = {**TESTS_GETS, f"/api/tests/?uuid={UUID}": overview_data(UUID, active=active)}
    out = page(tmp_path, "tests", gets, TESTS_SCRIPT, {"uuid": UUID, "run": "t-1"})
    assert out["first"]["output"] == out["again"]["output"] == "output of t-1"  # also while another run is active

    out = page(tmp_path, "tests", TESTS_GETS, TESTS_SCRIPT, {"uuid": UUID, "run": "t-9"})
    assert out["first"] == {"item": UUID, "output": "No run selected.", "gone": ["Run t-9 is no longer available"]}
    assert out["chosen"]["gone"] == []

    closed = {**TESTS_GETS, "/api/tests/?uuid=ccccccc3": overview_data("ccccccc3"),
              "/api/tests/runs/t-1": run_record("t-1", "ccccccc3")}
    out = page(tmp_path, "tests", closed, TESTS_SCRIPT, {"uuid": "ccccccc3", "run": "t-1"})
    assert out["first"] == {"item": OTHER, "output": "output of t-1",
                            "gone": ["Run t-1 belongs to work item ccccccc3, which is not open"]}


def report(name: str, status: str = "open") -> dict:
    sub = "closed/" if status == "closed" else ""
    return {"id": name, "path": f"ai/workspace/audit/{sub}{name}.md", "status": status, "class": "ad-hoc",
            "target": "project", "findings": [], "open": [], "counts": {}, "auditor": None, "index": None,
            "autonomy": None, "warnings": []}


AUDITS_GETS = {"/api/audits/": {"reports": [report("audit-a"), report("audit-b"), report("audit-c", "closed")],
                                "targets": [], "auditor": None, "engine_busy": False},
               "/api/chat/models": {"providers": []}}
AUDITS_SCRIPT = r"""
const now = () => ({ sel: selected().map(t => t.slice(0, 7)), gone: alerts() });
out.first = now();
await click(rows().find(n => n.textContent.startsWith('audit-b')));
await emit('state', { areas: ['audits'] }); out.chosen = now();
"""


@needs_node
def test_p2_audits_report(tmp_path):
    out = page(tmp_path, "audits", AUDITS_GETS, AUDITS_SCRIPT, {"report": "ai/workspace/audit/closed/audit-c.md"})
    assert out["first"] == {"sel": ["audit-c"], "gone": []} and out["chosen"] == {"sel": ["audit-b"], "gone": []}
    gone = "ai/workspace/audit/audit-x.md"
    out = page(tmp_path, "audits", AUDITS_GETS, AUDITS_SCRIPT, {"report": gone})
    assert out["first"] == {"sel": ["audit-a"], "gone": [f"Report {gone} is no longer available"]}
    assert out["chosen"] == {"sel": ["audit-b"], "gone": []}


# --- P3 (FR-02): the links of the work item details ---

ITEM = {"uuid": UUID, "title": "Beta", "path": "fix", "current_stage": "implement", "closed": False,
        "chips": [{"stage": "change", "state": "done"}, {"stage": "implement", "state": "current"},
                  {"stage": "accept", "state": "pending"}],
        "next_action": {"who": "Engine", "what": "run"}, "documents": [], "anomalies": [], "last_activity": None,
        "inactive": False, "approvals": []}
ACTIVITY = {"runs": [{"id": RUNS[1]["id"], "date": None, "result": "SHIPPED"}],
            "audits": [{"path": "ai/workspace/audit/audit-a.md", "status": "open"},
                       {"path": "ai/workspace/audit/notes-bbbbbbb2.md", "status": "open"}],
            "tests": [{"id": "t-1", "date": None, "passed": 1, "failed": 0}]}
ITEMS_GETS = {"/api/items/": {"items": [ITEM], "warnings": [], "stages": ["change", "implement", "accept"]},
              "/api/items/stages": {"stages": []}, "/api/chat/sessions": {"sessions": []},
              "/api/items/activity": ACTIVITY, "/api/audits/": AUDITS_GETS["/api/audits/"]}
ITEMS_SCRIPT = r"""
await tick();
for (const n of all().filter(n => n.tagName === 'BUTTON' && n.className === 'link')) await click(n);
out.opened = opened; out.tips = all().filter(n => n.className === 'link').map(n => n.dataset.tip);
"""


@needs_node
@pytest.mark.parametrize("audits", ["listed", "unreachable"])
def test_p3_links_of_the_work_item_details(tmp_path, audits):
    gets = dict(ITEMS_GETS)
    if audits == "unreachable":
        gets["/api/audits/"] = {"error": "no answer"}
    out = page(tmp_path, "items", gets, ITEMS_SCRIPT, {"uuid": UUID})
    first = ["audits", {"report": "ai/workspace/audit/audit-a.md"}]
    if audits == "unreachable":
        first = ["docs", {"path": "ai/workspace/audit/audit-a.md"}]
    assert out["opened"] == [["engine", {"run": RUNS[1]["id"]}], first,
                             ["docs", {"path": "ai/workspace/audit/notes-bbbbbbb2.md"}],
                             ["tests", {"uuid": UUID, "run": "t-1"}]]
    assert out["tips"] == ["items.run-link", "items.audit-report" if audits == "listed" else "items.audit-link",
                           "items.audit-link", "items.test-link"]


# --- P4 (FR-03): the chips of the seven screens ---

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
CONTROLS = help_service.load_catalogue()["controls"]


def title_of(tip: str | None) -> str:
    """The title app.js gives a chip with this data-tip (tipText): '' is none."""
    head, _, key = (tip or "").partition(".")
    if head in ("stage", "status"):
        return MANIFEST.help["stages" if head == "stage" else "statuses"].get(key, "")
    return CONTROLS.get(tip or "", "")


def chips(tmp_path: Path, plugin: str, gets: dict, params: dict | None = None) -> dict[str, str]:
    """chip text -> title of every chip the screen shows."""
    out = page(tmp_path, plugin, gets, "await tick(); out.chips = chips();", params)
    return {text: title_of(tip) for text, tip in out["chips"]}


STATES = {"idle": "idle", "running": "running", "ship": "SHIP", "blocked": "BLOCKED", "stopped": "stopped",
          "ended": "ended", "unknown": "unknown", "resting": "resting"}


@needs_node
@pytest.mark.parametrize("status", STATES)
def test_p4_engine_state_on_dashboard_and_engine(tmp_path, status):
    dashboard = {"engine": {"status": status}, "budget": {"present": False}, "git": {"repository": False},
                 "waiting": [], "pipeline": [], "notices": []}
    got = chips(tmp_path, "dashboard", {"/api/dashboard/": dashboard, "/api/chat/models": {}, "/api/git/": {}})
    runs = [{**RUNS[1], "id": f"r-{o}", "outcome": o} for o in ("running", "SHIPPED", "BLOCKED", "stopped", "rc=2", "odd")]
    engine = {**ENGINE, "engine": {"status": status}, "current_run": None}
    shown = chips(tmp_path, "engine", {**ENGINE_GETS, "/api/engine/": engine, "/api/engine/runs": {"runs": runs}})
    for found in (got, shown):
        assert (found[STATES[status]] == "") == (status == "resting"), found
        assert status == "resting" or found[STATES[status]] == CONTROLS[f"engine.state-{status}"]
    for outcome in ("SHIPPED", "BLOCKED", "stopped", "rc=2", "running"):
        assert shown[outcome], outcome
    assert shown["odd"] == ""


@needs_node
def test_p4_work_items(tmp_path):
    stages = [s.id for s in MANIFEST.stages]
    states = ["done", "done", "current", "pending", "odd"]
    item = {**ITEM, "chips": [{"stage": s, "state": state} for s, state in zip([*stages[:4], "other"], states)]}
    gets = {**ITEMS_GETS, "/api/items/": {"items": [item], "warnings": [], "stages": stages},
            "/api/items/activity": {**ACTIVITY, "audits": [{"path": "a.md", "status": s} for s in ("open", "closed", "odd")]}}
    got = chips(tmp_path, "items", gets, {"uuid": UUID})
    for stage, state in zip(stages[:4], states):
        assert got[stage + (" ✓" if state == "done" else "")] == MANIFEST.help["stages"][stage]
        assert got[state] == CONTROLS[f"items.state-{state}"]
    assert got["SHIPPED"] and got["open"] and got["closed"]
    assert got["other"] == got["odd"] == ""


@needs_node
def test_p4_documents(tmp_path):
    statuses = [*MANIFEST.help["statuses"], "odd"]
    docs = [{"uuid": UUID, "kind": "issue", "title": s, "status": s, "path": f"ai/{s}.md", "closed": False, "stage": "issue"}
            for s in statuses if s != "closed"]
    docs.append({**docs[0], "title": "done", "status": None, "path": "ai/closed/x.md", "closed": True})
    gets = {"/api/docs/": {"documents": docs, "kinds": ["issue"], "warnings": []}, "/api/docs/view": {"error": "none"},
            "/api/proposals": {"proposals": []}}
    folder_script = "all().find(n => n.type === 'checkbox').checked = true; all().find(n => n.type === 'checkbox').listeners.change[0]({});"
    out = page(tmp_path, "docs", gets, folder_script + "await tick(); out.chips = chips();")
    got = {text: title_of(tip) for text, tip in out["chips"]}
    for status in statuses:
        assert (got[status] == "") == (status == "odd"), status
    assert got["closed"] == CONTROLS["docs.state-closed"]


@needs_node
def test_p4_tests(tmp_path):
    states = ["running", "pass", "fail", "error", "cancelled", "interrupted", "odd"]
    data = overview_data(UUID)
    data["runs"] = [{**data["runs"][0], "id": f"t-{s}", "status": s} for s in states]
    got = chips(tmp_path, "tests", {"/api/tests/": data, f"/api/tests/?uuid={UUID}": data, "/api/tests/runs/t-1": run_record("t-1")},
                {"uuid": UUID, "run": "t-1"})
    assert {s: bool(got[s]) for s in states} == {s: s != "odd" for s in states}


@needs_node
def test_p4_audits(tmp_path):
    triage = {**report("audit-a"), "open": ["F-01"]}
    gets = {**AUDITS_GETS, "/api/audits/": {**AUDITS_GETS["/api/audits/"],
                                             "reports": [triage, report("audit-b"), report("audit-c", "closed")]}}
    got = chips(tmp_path, "audits", gets)
    assert set(got) == {"triage", "ready to close", "closed"} and all(got.values())


@needs_node
def test_p4_task_register(tmp_path):
    rules = MANIFEST.task_register
    rows = [{"key": s, "id": "—", "uuid": None, "item": s, "status": s, "status_text": s, "note": "", "references": "",
             "actions": [], "automatic": False} for s in (*rules.statuses, "odd")]
    data = {"rows": rows, "rules": {"linked": rules.linked, "paused": list(rules.paused), "statuses": list(rules.statuses),
                                    "initial": rules.initial, "reason_required": []}, "notice": None}
    got = chips(tmp_path, "tasks", {"/api/tasks/": data})
    assert {s: bool(got[s]) for s in (*rules.statuses, "odd")} == {**dict.fromkeys(rules.statuses, True), "odd": False}
