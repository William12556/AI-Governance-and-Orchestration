"""Remediation of change-af917615 (change-6a18c2a1 FR-01 to FR-06;
prompt-6a18c2a1 A1, A4 to A10; A2, A3 and the archive part of A5 are in
tests/engine/test_audit_run_scope.py).

The screens run under node with the stub DOM of test_webui_c2_remediation.py;
the services and the chat use the fixtures of test_webui_audits.py. No
network, no model, no engine process.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_webui_c2_remediation import BUSY_JS, DOM_JS
from webui_support import REPO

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
