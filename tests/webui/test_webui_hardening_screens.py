"""RC1 hardening part 2 of the web GUI: screens, guides and documents
(change-a4efecdd; prompt-a4efecdd P1 to P9 and P11 to P13; P10 is in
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

import test_webui_c2_remediation as c2
import test_webui_settings as ws
from test_webui_c2_remediation import BUSY_JS, DOM_JS
from test_webui_hardening_services import PAGE_JS
import fixture_project as fx
from webui_support import PORT, REPO, TOKEN, headers, with_client

from manifest import load_manifest, locate_manifest
from services import help as help_service
from services import items as items_service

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


# --- P5 (FR-04): the test-plan card and the output from the start of a run ---

PLAN = {"path": f"ai/workspace/test/test-{UUID}-x.md", "type": "unit", "status": "planned"}
STEPS = [{"id": "plan", "label": "Test plan (T04)", "done": True, "detail": PLAN["path"]}]
CARD_SCRIPT = r"""
const sent = []; api.openSession = async (id, f) => { sent.push([id, f.send]); return { title: id }; };
const card = all().find(n => /tests-plan/.test(n.className));
out.card = card.textContent;
const b = walk(card).find(n => n.tagName === 'BUTTON'); await click(b);
out.opened = opened; out.sent = sent;
"""


@needs_node
def test_p5_test_plan_card(tmp_path):
    with_plan = {**TESTS_GETS, f"/api/tests/?uuid={UUID}": overview_data(UUID, steps=STEPS, plan=PLAN)}
    out = page(tmp_path, "tests", with_plan, CARD_SCRIPT, {"uuid": UUID})
    assert out["card"] == f"Test plan{PLAN['path']}unit · plannedOpen"
    assert out["opened"] == [["docs", {"path": PLAN["path"]}]] and out["sent"] == []

    steps = [{**STEPS[0], "done": False, "detail": None}]
    without = {**TESTS_GETS, f"/api/tests/?uuid={UUID}": overview_data(UUID, steps=steps)}
    out = page(tmp_path, "tests", without, CARD_SCRIPT, {"uuid": UUID})
    assert out["card"] == "Test planNo test plan yet.Write test plan with planner"
    assert out["opened"] == [] and out["sent"][0][0] == UUID


def test_p5_overview_names_the_plan(server, tmp_path):
    root = Path(fx.build(tmp_path / "proj", MANIFEST))
    app = server.create_app(root, TOKEN, PORT)
    folder = root / "ai" / "workspace" / "test"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"test-{UUID}-x.md"
    path.write_text(f'# T\n\n```yaml\ntest_info:\n  id: "test-{UUID}"\n  title: "T"\n  status: "planned"\n  type: "unit"\n```\n',
                    encoding="utf-8")

    async def go(client):
        found = []
        for uuid in (UUID, OTHER):
            r = await client.get(f"/api/tests/?uuid={uuid}", headers=headers())
            found.append((await r.json())["plan"])
        return found

    assert with_client(app, go) == [PLAN, None]


OUTPUT_JS = "const log = () => all().find(n => n.className === 'tests-log').children.map(n => n.textContent);\n"


@needs_node
def test_p5_output_before_the_answer_is_kept(tmp_path):
    started = run_record("t-5", status="running", output=[])
    script = OUTPUT_JS + f"const RUN = {json.dumps(started)};\n" + r"""
api.post = async () => {
  await emit('tests.output', { run: 't-0', lines: ['other run'] });
  await emit('tests.output', { run: 't-5', lines: ['a', 'b'] });
  GETS['/api/tests/?uuid=bbbbbbb2'].active = { ...RUN, output: ['a', 'b'] };
  return { run: RUN };
};
await press('Run tests');
await emit('tests.output', { run: 't-5', lines: ['c'] });
out.log = log();
// a refused start: the kept events go to the run that is shown
api.post = async () => { await emit('tests.output', { run: 't-5', lines: ['d'] }); throw new Error('refused'); };
const b = button('Run tests'); await b.listeners.click[0]({}); await tick();
out.refused = log();
// the run ends: the record's text does not repeat the lines, a late event adds nothing
delete GETS['/api/tests/?uuid=bbbbbbb2'].active; GETS['/api/tests/?uuid=bbbbbbb2'].active = null;
GETS['/api/tests/runs/t-5'] = { ...RUN, status: 'pass', output: ['a', 'b', 'c', 'd', 'e'] };
await emit('state', { areas: ['engine'] });
await emit('tests.output', { run: 't-5', lines: ['e'], ended: true });
out.ended = log();
"""
    out = page(tmp_path, "tests", TESTS_GETS, script, {"uuid": UUID})
    assert out["log"] == ["a", "b", "c"]
    assert out["refused"] == ["a", "b", "c", "d"]
    assert out["ended"] == ["a", "b", "c", "d", "e"]


@needs_node
def test_p5_run_that_ends_before_the_answer(tmp_path):
    script = OUTPUT_JS + f"const RUN = {json.dumps(run_record('t-5', status='running', output=[]))};\n" + r"""
api.post = async () => {
  await emit('tests.output', { run: 't-5', lines: ['a', 'b'], ended: true });
  GETS['/api/tests/runs/t-5'] = { ...RUN, status: 'pass', output: ['a', 'b'] };
  return { run: RUN };
};
await press('Run tests');
out.log = log(); out.chips = chips().map(c => c[0]);
"""
    out = page(tmp_path, "tests", TESTS_GETS, script, {"uuid": UUID})
    assert out["log"] == ["a", "b"] and out["chips"][0] == "pass"


# --- P6 (FR-04): the line limits ---

@needs_node
def test_p6_tests_keeps_5000_lines(tmp_path):
    script = OUTPUT_JS + f"const RUN = {json.dumps(run_record('t-5', status='running', output=[]))};\n" + r"""
const lines = (a, b) => Array.from({ length: b - a }, (_, i) => `line ${a + i}`);
const look = () => { const l = log(); return [l.length, l[0], l[1], l[l.length - 1]]; };
api.post = async () => { GETS['/api/tests/?uuid=bbbbbbb2'].active = RUN; return { run: RUN }; };
await press('Run tests');
await emit('tests.output', { run: 't-5', lines: lines(0, 5000) }); out.full = look();
await emit('tests.output', { run: 't-5', lines: lines(5000, 5400) }); out.over = look();
await emit('tests.output', { run: 't-5', lines: lines(5400, 6000) }); out.last = look();
await emit('state', { areas: ['engine'] }); out.redrawn = look();
GETS['/api/tests/?uuid=bbbbbbb2'].active = null;  // the record keeps fewer lines than the view
GETS['/api/tests/runs/t-5'] = { ...RUN, status: 'fail', output: lines(4000, 6000) };
await emit('tests.output', { run: 't-5', lines: [], ended: true }); out.ended = look();
const sent = []; api.openSession = async (id, f) => { sent.push(f.send); return { title: id }; };
await press('Ask planner about the failures'); out.sent = sent[0].match(/Output \(.*\)/)[0];
"""
    out = page(tmp_path, "tests", TESTS_GETS, script, {"uuid": UUID})
    assert out["full"] == [5000, "line 0", "line 1", "line 4999"]
    assert out["over"] == [5001, "400 earlier lines not shown", "line 400", "line 5399"]
    assert out["last"] == out["redrawn"] == out["ended"] == [5001, "1000 earlier lines not shown", "line 1000", "line 5999"]
    assert out["sent"].endswith(" of 6000)")


LOG = "ai/state/engine_20261222-100000.LOG"
LOGS_GETS = {"/api/logs/": {"files": [{"path": LOG, "size": 1, "source": "engine"}], "errors": [], "targets": [], "items": []}}
LOGS_SCRIPT = r"""
const ticks = []; window.setInterval = f => { ticks.push(f); return 1; }; window.clearInterval = () => {};
const lines = (a, b) => Array.from({ length: b - a }, (_, i) => `line ${a + i}\n`).join('');
const view = () => all().find(n => n.className === 'logs-view');
const nodes = () => view().children.filter(n => n.textContent);
const look = () => { const l = nodes().map(n => n.textContent); return [l.length, l[0], l[1], l[l.length - 1]]; };
const info = () => all().filter(n => n.className === 'small muted').map(n => n.textContent).find(t => /line/.test(t));
const feed = async text => { GETS['/api/logs/read'] = { text, offset: 1, size: 1, truncated: false, reset: false }; await ticks.at(-1)(); await tick(); };
const box = all().find(n => n.id === 'logFollow'); box.checked = true;
GETS['/api/logs/read'].text = ''; box.listeners.change[0]({}); await tick();
await feed('ne 1\nli'); out.partial = look();
const kept = nodes()[0], first = nodes()[1];
await feed('ne 2\n'); out.added = look(); out.same = nodes()[0] === kept && nodes()[1] !== first;
await feed(lines(3, 9000)); out.sameBefore = nodes()[0] === kept; const later = nodes()[5000];
await feed(lines(9000, 12000)); out.full = look(); out.sameLater = nodes().includes(later); out.info = info();
const f = all().find(n => n.id === 'logFilter'); f.value = 'LINE 11'; f.listeners.input[0]({}); await tick();
out.filtered = look(); out.filterInfo = info(); out.kept = nodes().every(n => /earlier|line 11/.test(n.textContent));
await feed('line 11 again\nother\n'); out.filterAdded = look();
await feed('x'); out.noMatchTail = look();
GETS['/api/logs/read'] = { text: 'new file\n', offset: 1, size: 1, truncated: false, reset: true };
f.value = ''; f.listeners.input[0]({}); await ticks.at(-1)(); await tick(); out.reset = look(); out.resetInfo = info();
"""


@needs_node
def test_p6_logs_keeps_10000_lines_and_adds_to_the_list(tmp_path):
    gets = {**LOGS_GETS, "/api/logs/read": {"text": "line 0\nli", "offset": 1, "size": 1, "truncated": False, "reset": False}}
    out = page(tmp_path, "logs", gets, LOGS_SCRIPT)
    assert out["partial"] == [3, "line 0", "line 1", "li"]
    assert out["added"] == [3, "line 0", "line 1", "line 2"]
    assert out["sameBefore"] and out["sameLater"], "the shown lines were built again"
    assert out["full"] == [10001, "2000 earlier lines not shown", "line 2000", "line 11999"]
    assert out["info"] == "10000 kept lines"
    # 'line 11' in the kept lines: 11000 to 11999; line 11, 110 to 119 and 1100 to 1199 are not kept
    assert out["filtered"] == [1001, "2000 earlier lines not shown", "line 11000", "line 11999"] and out["kept"]
    assert out["filterInfo"] == "1000 of 10000 kept lines match"
    assert out["filterAdded"] == [1002, "2002 earlier lines not shown", "line 11000", "line 11 again"]
    assert out["noMatchTail"] == out["filterAdded"][:1] + ["2003 earlier lines not shown"] + out["filterAdded"][2:]
    assert out["reset"][0] == 1 and out["reset"][1] == "new file" and out["resetInfo"] == "1 lines"


# --- P7, P8 (FR-05): chat.js ---

CHAT_JS = c2.HARNESS_JS.split("if (CFG.mode === 'cards') {")[0]


def chat(tmp_path: Path, monkeypatch, script: str, **cfg) -> dict:
    """`out` after script ran with chat.js: hook(path) answers a GET when it returns something."""
    head = CHAT_JS.replace("  requests.push(path);", "  requests.push(path);\n  const own = hook(path); if (own !== undefined) return own;")
    head = head.replace("const requests = [];", "const requests = []; let hook = () => undefined; const handlers = {};")
    head = head.replace("on() {}", "on(t, f) { (handlers[t] ||= []).push(f); }")
    monkeypatch.setattr(c2, "HARNESS_JS", head + script + "\nconsole.log(JSON.stringify(out));\nprocess.exit(0);\n")
    return c2.run_chat(tmp_path, {"lines": {}, **cfg})


@needs_node
def test_p7_an_older_activity_answer_does_not_replace_a_newer_line(tmp_path, monkeypatch):
    out = chat(tmp_path, monkeypatch, r"""
const waiting = [];
hook = path => (path.startsWith('/api/items/activity') ? new Promise(r => waiting.push(r)) : undefined);
const line = () => (cards()['r-1'].find(t => t.startsWith('Tests:')) || null);
for (let i = 0; i < 2; i += 1) { for (const f of handlers.state) f({ areas: ['chat'] }); await tick(400); }
out.requests = waiting.length;
waiting[1]({ test_line: 'Tests: NEW' }); await tick(); out.newer = line();
waiting[0]({ test_line: 'Tests: OLD' }); await tick(); out.older = line();
""", events={"project": [c2._review("r-1", UUID, engine=True)]}, lines={UUID: "Tests: FIRST"})
    assert out["requests"] == 2 and out["newer"] == out["older"] == "Tests: NEW"


OPEN_JS = r"""
const TEXT = 'session item-deadbeef: not found';
hook = path => (path === '/api/chat/sessions/item-deadbeef' ? Promise.reject(new Error(TEXT)) : undefined);
out.calls = [];
for (const focus of [undefined, { send: 'hello' }]) {
  posts.length = 0;
  let error = null, result = null;
  try { result = await chat.openItem('item-deadbeef', focus); } catch (e) { error = e.message; }
  await tick();
  out.calls.push({ error, result, posts: posts.length, shown: element.textContent.includes(`could not be loaded: ${TEXT}`) });
}
"""


@needs_node
def test_p7_open_session_with_an_unknown_id(tmp_path, monkeypatch):
    out = chat(tmp_path, monkeypatch, OPEN_JS)
    for call in out["calls"]:
        assert call == {"error": "session item-deadbeef: not found", "result": None, "posts": 0, "shown": True}

    # a listed session that cannot be loaded now: opened as before, the message is sent
    entry = {"id": "item-deadbeef", "title": "Listed"}
    out = chat(tmp_path, monkeypatch, OPEN_JS, sessions=[entry])
    assert [(c["error"], c["result"], c["posts"], c["shown"]) for c in out["calls"]] == [
        (None, entry, 0, True), (None, entry, 1, True)]


def proposal(pid: str, kind: str, fields: dict, uuid: str | None = None, doc: str | None = None) -> dict:
    return {"type": "proposal", "id": f"e-{pid}", "proposal": {
        "id": pid, "kind": kind, "op": "create", "doc": doc or kind, "uuid": uuid, "fields": fields, "groups": {},
        "summary": "Summary", "state": "pending"}}


@needs_node
def test_p8_cards_name_kind_and_target(tmp_path, monkeypatch):
    path = "ai/workspace/audit/audit-a.md"
    events = [proposal("p-1", "task", {"item": "Check the logs", "status": "Planned"}),
              proposal("p-2", "dispositions", {"report": path}),
              proposal("p-3", "audit-index", {"target": UUID}, UUID),
              proposal("p-4", "audit-index", {"target": "project", "model": "omlx/big"}),
              proposal("p-5", "document", {"title": "T"}, doc="issue"),
              proposal("p-6", "document", {"title": "T"}, UUID, doc="change")]
    out = chat(tmp_path, monkeypatch, r"""
out.cards = {};
for (const n of walk(element)) if (n.dataset && n.dataset.proposal) {
  out.cards[n.dataset.proposal] = [n.children[0].children[0].textContent, n.children[1].textContent];
}
""", events={"project": events})
    assert out["cards"] == {
        "p-1": ["Task register entry: Check the logs", "p-1"],
        "p-2": [f"Audit dispositions: {path}", "p-2"],
        "p-3": [f"Audit index: {UUID} · auditor: default (reviewer model)", "p-3"],
        "p-4": ["Audit index: project · auditor: omlx/big", "p-4"],
        "p-5": ["Proposal: create issue", "new work item · p-5"],
        "p-6": ["Proposal: create change", f"Work item {UUID} · p-6"]}


# --- P9 (FR-06): a name carries the whole UUID ---

WHOLE = [f"{UUID}.md", f"audit-{UUID}", f"audit-{UUID}-report.md", f"x{UUID}y", f"ai/workspace/prompt/prompt-{UUID}-t.md"]
PARTS = [f"audit-0{UUID}-report.md", f"audit-{UUID}0-report.md", f"a{UUID}", f"{UUID}F-x.md", "audit-bbbbbbb-2.md", ""]


def test_p9_names_uuid():
    assert [n for n in WHOLE if not items_service.names_uuid(n, UUID)] == []
    assert [n for n in PARTS if items_service.names_uuid(n, UUID)] == []
    assert not items_service.names_uuid(None, UUID) and not items_service.names_uuid("x", "")
    for name in WHOLE:
        assert items_service.names_item({"task_ref": None, "task_file": name}, UUID), name
    for name in PARTS:
        assert not items_service.names_item({"task_ref": name, "task_file": name}, UUID), name


def test_p9_activity_lists_only_the_items_own_runs_and_reports(tmp_path, monkeypatch):
    root = Path(fx.build(tmp_path / "proj", MANIFEST))
    folder = root / "ai" / "workspace" / "audit"
    (folder / "closed").mkdir(parents=True, exist_ok=True)
    for name in (f"audit-{UUID}-report.md", f"audit-{UUID}00000000-report.md", f"closed/audit-{UUID}-report-2.md",
                 f"closed/audit-0{UUID}-report.md"):
        (folder / name).write_text("# Audit\n", encoding="utf-8")
    runs = [{"id": str(n), "task": task, "started": None, "outcome": "SHIPPED"}
            for n, task in enumerate([f"prompt-{UUID}-x.md", f"prompt-{UUID}aa-x.md", f"prompt-cc{UUID}-x.md", None])]
    monkeypatch.setattr(items_service.engine_control, "runs", lambda _root: runs)
    found = items_service.item_activity(root, UUID)
    assert [r["id"] for r in found["runs"]] == ["0"]
    assert {Path(a["path"]).name for a in found["audits"] if "report" in a["path"]} == {
        f"audit-{UUID}-report.md", f"audit-{UUID}-report-2.md"}


# --- P13 (FR-09): unchanged roles, planner and framework path do not stop a save ---

KEYLESS = "  keyless:\n    kind: openai_compatible\n    base_url: \"http://127.0.0.1:9/v1\"\n    api_key_env: P13_UNSET_KEY\n"
PLANNER_LINE = '  planner: { provider: local, model: "org/m-3" }\n'
# case: (the config of the unchanged value, its field, a changed value with the same problem, words of the note)
OUTSIDE = {
    "worker on an anthropic provider": (("local, model: \"m-1\"", "far, model: \"claude\""), "roles.worker", "far/other", "worker: provider far"),
    "reviewer whose key cannot be read": (("local, model: \"m-2\"", "keyless, model: \"m-2\""), "roles.reviewer", "keyless/m-1",
                                          "reviewer: provider keyless"),
    "planner whose provider does not answer": (("local, model: \"org/m-3\"", "down, model: \"m\""), "planner", "down/other",
                                               "planner: provider down did not answer"),
    "no planner": ((PLANNER_LINE, ""), "planner", "far/x", None),
    "missing framework clone": ((PLANNER_LINE, PLANNER_LINE + "  framework_path: /nowhere/fw\n"), "framework_path", "/nowhere/other",
                                "framework path: no framework clone"),
}


@pytest.fixture
def settings_app(server, tmp_path, monkeypatch):
    """A function: (application, project root) for a configuration text; provider 'down' does not answer."""
    monkeypatch.delenv("P13_UNSET_KEY", raising=False)

    def make(text: str):
        root = ws.project_at(Path(fx.build(tmp_path / "proj", MANIFEST)), text)
        app = server.create_app(root, TOKEN, PORT)
        svc = app[server.CHAT_KEY]
        real = svc.models

        async def models(*args, **kwargs):
            listing = await real(*args, **kwargs)
            for p in listing["providers"]:
                if p["name"] == "local":
                    p.update(error=None, models=["m-1", "m-2", "org/m-3", "m-4"])
            return listing
        monkeypatch.setattr(svc, "models", models)
        return app, root
    return make


@pytest.mark.parametrize("case", OUTSIDE)
def test_p13_unchanged_values_give_a_note_and_changed_ones_an_error(settings_app, case):
    (old, new), field, changed, words = OUTSIDE[case]
    down = "  down:\n    kind: openai_compatible\n    base_url: \"http://127.0.0.1:9/v1\"\n    api_key: \"x\"\n"
    text = ws.CONFIG.replace(old, new).replace("roles:\n", KEYLESS + down + "roles:\n", 1)
    app, root = settings_app(text)
    config = root / "ai" / "config.yaml"
    before = ws.settings.view(root, MANIFEST)["values"]
    _, saved, again, content, values, refused = ws.calls(
        app, "/api/settings/", ws.save(port=9000), ws.save(), lambda: config.read_text(encoding="utf-8"),
        lambda: ws.settings.view(root, MANIFEST)["values"], ws.save(port=9001, **{field.replace(".", "__"): changed}))
    assert saved[0] == 200 and saved[1]["saved"] is True, saved
    assert values == {**before, "port": 9000}
    for answer in (saved[1], again[1]):
        assert [n["field"] for n in answer["notes"]] == ([field] if words else [])
        assert all(n["message"].startswith(words) for n in answer["notes"]), answer["notes"]
    assert content.replace("  port: 9000\n", "") == text
    assert refused[0] == 400 and [e["field"] for e in refused[1]["errors"]] == [field], refused
    assert "notes" not in refused[1] and config.read_text(encoding="utf-8") == content


def test_p13_every_other_rule_holds_for_unchanged_values(settings_app):
    app, root = settings_app(ws.CONFIG.replace("pytest {targets}", "pytest"))
    without_role = re.sub(r"(?m)^  reviewer: .*\n", "", ws.CONFIG)
    _, gate, _, _, role = ws.calls(
        app, "/api/settings/", ws.save(port=9000),
        lambda: (root / "ai" / "config.yaml").write_text(without_role, encoding="utf-8"), "/api/settings/", ws.save(port=9000))
    assert gate[0] == 400 and [e["field"] for e in gate[1]["errors"]] == ["gates.pytest"]
    # a role that is not set at all stays an error
    assert role[0] == 400 and role[1]["errors"] == [{"field": "roles.reviewer", "message": "reviewer: no model is selected"}]


@needs_node
def test_p13_the_screen_shows_the_notes(tmp_path):
    got = ws.screen(tmp_path, r"""
const NOTES = [{ field: 'roles.worker', message: 'worker: provider far: x' }, { field: 'framework_path', message: 'framework path: y' }];
const ok = revision => body => ({ status: 200, body: { ...clone(served), revision, values: body.values, saved: true, notes: NOTES } });
const change = async (port, revision) => { await click('tab-webui'); type('port', port); answer = ok(revision); await save(); };
await change('9000', 'r2'); out.saved = alerts();
served = { ...clone(served), revision: 'r2' }; served.values.port = 9000;
await state(['config']); out.sameFile = alerts();
await click('tab-loop'); out.otherTab = alerts().length;
type('loop-max-iterations', '7'); out.edited = alerts();
await click('discard'); await change('9001', 'r3'); out.savedAgain = alerts().length;
served = { ...clone(served), revision: 'r4' }; await state(['config']); out.loaded = alerts();
await change('9002', 'r5'); api = makeApi(); await render(api); await tick(); out.opened = alerts();
""")
    shown = ["Saved. Please check:Roles: worker: provider far: xWeb GUI: framework path: y"]
    assert got["saved"] == got["sameFile"] == shown and got["otherTab"] == got["savedAgain"] == 1
    assert got["edited"] == [] and not any("Please check" in a for a in got["loaded"] + got["opened"])


# --- P11 (FR-07): version histories and the former monitor ---

# the rows as they stood before change-9d647a8e (56a3fe5^), as text: a clone may lack the history
RESTORED = [
    ("ai/governance/software-engineering/governance.md",
     "| 11.0 | 2026-09-25 | Layout and terminology migration (change-5bcd46ad): governance model at ai/gov"
     "ernance/software-engineering/; ai/ael/ → ai/engine/; project configuration ai/ael/config.yaml → ai/c"
     "onfig.yaml; state ai/state/ralph/ → ai/state/; terms AEL → engine, Ralph Loop → loop, RALPH-BLOCKED."
     "md → BLOCKED.md, .ralph-complete/.ralph-timeout → .complete/.timeout, target_profile ael → engine (l"
     "egacy value accepted); ael-mcp → engine-mcp in ai/engine/mcp/; govwatch retired (overwatch remains)."
     " P10.6 layout and ownership updated. Breaking: downstream projects run bin/migrate-layout.sh, then b"
     "in/propagate.sh --allow-major. |"),
    ("ai/governance/software-engineering/governance.md",
     "| 12.5 | 2026-10-23 | P10.6: framework source organised by component; ai/src/ replaced by ai/webui/ "
     "(Overwatch) and ai/core/ (reserved) (change-14cf601f). Non-breaking. |"),
    ("CLAUDE.md",
     "| 0.9 | 2026-10-23 | Component layout: ai/src/ → ai/webui/, ai/core/ added to layout; overwatch inst"
     "all, test and docstring paths updated (change-14cf601f) |"),
    ("README.md",
     "| 4.1 | 2026-09-29 | Review corrections: leading blank line removed; scope sentence (D-01, D-02); pl"
     "anner client wording matches §2.2; Node.js requirement; web interface wording; engine-mcp and overwa"
     "tch documentation rows |"),
    ("docs/guide-orchestration.md",
     "| 1.1 | 2026-09-25 | change-5bcd46ad: engine and governance paths; terms AEL → engine, Ralph Loop → "
     "loop, ael-mcp → engine-mcp; §5.0 govwatch replaced by overwatch |"),
    ("docs/guide-orchestration.md",
     "| 1.4 | 2026-10-01 | Overwatch phase label: Loop execution (audit-14e05e35 M-03, change-82dbf16a) |"),
    ("docs/guide-orchestration.md",
     "| 1.6 | 2026-10-23 | Overwatch command path: ai/src/overwatch.py → ai/webui/src/overwatch.py (change"
     "-14cf601f) |"),
    ("docs/claude/primer.md",
     "| 0.15 | 2026-09-25 | Synced with governance v11.0 (change-5bcd46ad): paths under ai/governance/soft"
     "ware-engineering/ and ai/engine/; terms AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp; §2.2 "
     "govwatch replaced by overwatch |"),
    ("docs/claude/primer.md",
     "| 0.20 | 2026-10-23 | Overwatch command path: ai/src/overwatch.py → ai/webui/src/overwatch.py (chang"
     "e-14cf601f) |"),
    ("ai/governance/software-engineering/primer.md",
     "| 0.15 | 2026-09-25 | Synced with governance v11.0 (change-5bcd46ad): paths under ai/governance/soft"
     "ware-engineering/ and ai/engine/; terms AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp; §2.2 "
     "govwatch replaced by overwatch |"),
    ("ai/governance/software-engineering/primer.md",
     "| 0.20 | 2026-10-23 | Overwatch command path: ai/src/overwatch.py → ai/webui/src/overwatch.py (chang"
     "e-14cf601f) |"),
]


@pytest.mark.parametrize("rel,row", RESTORED, ids=[f"{r[0]}-{r[1].split(' ')[1]}" for r in RESTORED])
def test_p11_the_history_rows_stand_as_before_the_removal(rel, row):
    text = (REPO / rel).read_text(encoding="utf-8")
    history = text[text.index("\n## Version History"):].splitlines()
    version = row.split(" | ")[0] + " | "
    assert [line for line in history if line.startswith(version)] == [row]


@pytest.mark.parametrize("rel", sorted({r[0] for r in RESTORED}))
def test_p11_the_name_stands_in_the_version_history_only(rel):
    body, _, history = (REPO / rel).read_text(encoding="utf-8").partition("\n## Version History\n")
    assert "overwatch" not in body.lower()
    assert "overwatch" in history.lower()


def test_p11_gitignore_has_no_entry_of_the_former_monitor():
    text = (REPO / ".gitignore").read_text(encoding="utf-8").lower()
    assert "overwatch" not in text and "dashboard-alerts" not in text and "monitoring" not in text


# --- P12 (FR-07): guides and component documents ---

GUIDE = WEBUI / "doc" / "guide-webui.md"
OPERATIONS = REPO / "ai" / "engine" / "doc" / "guide-engine-operations.md"


def _part(path: Path, start: str) -> str:
    """The text of the section or subsection whose heading line is start."""
    text = path.read_text(encoding="utf-8")
    rest = text[text.index(f"\n{start}\n") + len(start) + 2:]
    level = start.split(" ")[0]
    end = re.search(rf"^#{{2,{len(level)}}} ", rest, re.M)
    return rest[:end.start()] if end else rest


@pytest.mark.parametrize("path", [GUIDE, OPERATIONS, REPO / "ai" / "core" / "README.md", PLUGINS / "README.md",
                                  REPO / "docs" / "guide-install.md"], ids=lambda p: f"{p.parent.name}-{p.name}")
def test_p12_layout_and_anchors(path):
    text = path.read_text(encoding="utf-8")
    slugs = [re.sub(r"[^\w\s-]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{2,3} (.+)$", text, re.M)]
    links = re.findall(r"\]\(#([^)]+)\)", text)
    assert links and not [a for a in links if a not in slugs]
    toc = _part(path, "## Table of Contents")
    sections = [re.sub(r"[^\w\s-]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^## (.+)$", text, re.M)]
    listed = [a for a in re.findall(r"\]\(#([^)]+)\)", toc) if a in sections]
    assert listed == [a for a in sections if a != "table-of-contents"]
    versions = [tuple(map(int, v.split("."))) for v in re.findall(r"^\| (\d+\.\d+) \| \d{4}-", text, re.M)]
    assert versions == sorted(set(versions))
    assert "change-a4efecdd" in text.splitlines()[max(i for i, line in enumerate(text.splitlines())
                                                      if re.match(r"\| \d+\.\d+ \| \d{4}-", line))]


def test_p12_the_web_gui_guide_describes_delivered_screens():
    text = GUIDE.read_text(encoding="utf-8")
    assert "until then" not in text and "as designed" not in text
    audits = _part(GUIDE, "## 10.0 Audits")
    for words in ("moves the report and its index", "Only dispositions recorded by the GUI count",
                  "writes in the engine state only"):
        assert words in audits, words
    assert "audit-index.md" in _part(GUIDE, "## 8.0 Engine")
    assert "`<path>::<name>`" in _part(GUIDE, "## 9.0 Tests")
    assert "Select a commit to see its message and diff" in _part(GUIDE, "## 12.0 Git")
    assert "Saved. Please check:" in _part(GUIDE, "## 13.0 Settings")
    assert "is or passes through a symbolic link" in _part(GUIDE, "## 17.0 Troubleshooting")


def test_p12_the_reset_list_equals_the_engines():
    source = (REPO / "ai" / "engine" / "src" / "orchestrator.py").read_text(encoding="utf-8")
    listed = source[source.index("_RESET_FILES = ["):]
    listed = listed[:listed.index("\n]")]
    record = re.search(r'^_RUN_RECORD = "([^"]+)"', source, re.M).group(1)
    files = [record if name == "_RUN_RECORD" else name.strip('"')
             for name in re.findall(r'^    ("[^"]+"|_RUN_RECORD),', listed, re.M)]
    sentence = next(line for line in _part(OPERATIONS, "### 2.3 Reset behaviour").splitlines()
                    if line.startswith("`--mode reset` removes"))
    assert re.findall(r"`([^`]+)`", sentence)[1:] == files


def test_p12_the_core_readme_names_every_module():
    purpose = _part(REPO / "ai" / "core" / "README.md", "## 1.0 Purpose")
    modules = sorted(p.name for p in (REPO / "ai" / "core" / "src").glob("*.py"))
    assert re.findall(r"^- `([a-z_]+\.py)`: ", purpose, re.M) == modules
    control = next(line for line in purpose.splitlines() if line.startswith("- `engine_control.py`"))
    assert all(word in control for word in ("starts", "stops", "runs", "alive"))


def test_p12_the_plugin_table_has_every_route():
    rows = {m.group(1): m.group(0) for m in
            re.finditer(r"^\| `([a-z]+)` \| .*$", _part(PLUGINS / "README.md", "## 4.0 Core Plugins"), re.M)}
    assert sorted(rows) == sorted(p.parent.name for p in PLUGINS.glob("*/plugin.yaml"))
    for plugin, row in rows.items():
        source = (PLUGINS / plugin / "routes.py").read_text(encoding="utf-8")
        cell = row.split(" | ")[3]
        named = [re.sub(rf"^/api/{plugin}|\?.*$", "", path)
                 for path in re.findall(r"`(?:GET |POST )?(/[^`]*)`", cell)]
        assert sorted(named) == sorted(re.findall(r'add_(?:get|post)\("([^"]+)"', source)), plugin
