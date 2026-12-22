"""Gaps closed by the comparison with the requirements (change-3a3db5d6 FR-09; prompt-3a3db5d6 FR-09).

FR-08-04  a notice for a document status that leaves the current stage incomplete
FR-14-01  the governance linter's findings on the Dashboard
FR-17-01  every status chip of the screens and the chat has a help text
FR-01-08  the growing lists take the space of the panel and scroll within it
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from chat_support import CONFIG
from proposal_support import MANIFEST
from test_webui_commit_first import make_app
from test_webui_hardening_screens import chat, needs_node, page
from test_webui_rc1_completion import get
from test_webui_rc1_completion_screens import DASH_GETS
from webui_support import REPO, with_client

import fixture_project as fx
from services import help as help_service
from services import status as status_service
from services import tasks as tasks_service
from services import writer

A = fx.A
D = "ddddddd4"
WEBUI = REPO / "ai" / "webui"
PLUGINS = WEBUI / "src" / "plugins"
ISSUE = f"ai/workspace/issues/issue-{D}-delta.md"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    root = fx.build(tmp_path / "proj", MANIFEST)
    fx.write(root, "ai/config.yaml", CONFIG)
    return root


# --- FR-08-04: incomplete document status ---

def incomplete(root: Path) -> list[str]:
    return [n for n in status_service.dashboard(root, MANIFEST)["notices"] if "document status incomplete" in n]


def test_an_incomplete_document_status_is_a_notice(root):
    assert incomplete(root) == []
    fx.write(root, ISSUE, fx.doc("issue_info", title="Delta", status="draft"))
    assert incomplete(root) == [f"{D} Delta: issue document status incomplete (draft)"]
    fx.write(root, ISSUE, fx.doc("issue_info", title="Delta", status="open"))
    assert incomplete(root) == []  # the current stage is change, which has no document yet
    fx.write(root, f"ai/workspace/change/change-{D}-delta.md", fx.doc("change_info", title="Delta", status="proposed"))
    assert incomplete(root) == []  # waits for the approval: Waiting for you lists it
    assert any(w["kind"] == "approval" and w["uuid"] == D for w in status_service.dashboard(root, MANIFEST)["waiting"])


def test_an_incomplete_status_of_a_paused_item_is_named_and_of_a_closed_one_is_not(root):
    fx.write(root, ISSUE, fx.doc("issue_info", title="Delta", status="draft"))
    fx.write(root, tasks_service.TASK_REL, "# Task Register\n\n| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
             f"| `{D}` | Delta | Deferred — later | |\n")
    assert D in tasks_service.paused_map(root)
    assert len(incomplete(root)) == 1
    (root / ISSUE).unlink()
    fx.write(root, f"ai/workspace/issues/closed/issue-{D}-delta.md", fx.doc("issue_info", title="Delta", status="draft"))
    assert incomplete(root) == []


# --- FR-14-01: compliance findings ---

@pytest.fixture
def linted(root, monkeypatch):
    """(root, calls, lines): writer.run_linter answers lines and is counted."""
    calls, lines = [], []

    def run(project_root, *a, **k):
        calls.append(str(project_root))
        return list(lines)
    monkeypatch.setattr(writer, "run_linter", run)
    return root, calls, lines


def test_compliance_lists_errors_first_and_no_closed_document(linted):
    root, calls, lines = linted
    lines += ["WARN  [links] ai/workspace/issues/issue-x.md: anchor", "ERROR [yaml] ai/workspace/change/change-x.md: bad",
              "ERROR [yaml] ai/workspace/change/closed/change-y.md: old"]
    want = {"findings": ["ERROR [yaml] ai/workspace/change/change-x.md: bad",
                         "WARN [links] ai/workspace/issues/issue-x.md: anchor"], "more": 0, "error": None}
    assert status_service.compliance(root) == want
    lines += [f"WARN  [naming] ai/workspace/issues/{n}.md: name" for n in range(12)]
    assert status_service.compliance(root) == want and len(calls) == 1  # no file changed: no second run
    fx.write(root, "ai/workspace/issues/new.md", "x\n")
    found = status_service.compliance(root)
    assert len(calls) == 2 and len(found["findings"]) == status_service.COMPLIANCE_MAX and found["more"] == 4


def test_compliance_names_a_linter_that_cannot_run(root, monkeypatch):
    def run(*a, **k):
        raise writer.WriteError(500, "Linter: cannot run: exit status 2")
    monkeypatch.setattr(writer, "run_linter", run)
    assert status_service.compliance(root) == {"findings": [], "more": 0, "error": "Linter: cannot run: exit status 2"}
    assert status_service.compliance(root / "elsewhere") == {"findings": [], "more": 0, "error": None}


def test_the_compliance_route_runs_the_governance_linter(server, root):
    (root / "ai" / "engine").symlink_to(REPO / "ai" / "engine")
    (root / "ai" / "core").symlink_to(REPO / "ai" / "core")

    async def go(client):
        code, body = await get(client, "/api/dashboard/compliance")
        assert code == 200 and body["error"] is None, body
        return body["findings"]
    before = sorted(p for p in (root / "ai" / "workspace").rglob("*"))
    found = with_client(make_app(server, root)[0], go)
    assert any(f"ai/workspace/change/change-{A}-alpha.md: missing" in line for line in found), found
    assert sorted(p for p in (root / "ai" / "workspace").rglob("*")) == before  # read-only


@needs_node
def test_the_dashboard_shows_the_findings(tmp_path):
    out = page(tmp_path, "dashboard", {**DASH_GETS, "/api/dashboard/compliance": {
        "findings": ["ERROR [yaml] a.md: bad"], "more": 3, "error": None}}, r"""
const notices = () => { const a = all(); return a[a.findIndex(n => n.tagName === 'H2' && n.textContent === 'Notices') + 1].children.map(c => c.textContent); };
out.shown = notices();
const asked = async (areas) => { gets.length = 0; await emit('state', { areas }); return gets.filter(p => p === '/api/dashboard/compliance').length; };
out.asked = [await asked(['workspace']), await asked(['engine'])];
GETS['/api/dashboard/compliance'] = { findings: [], more: 0, error: 'Linter: cannot run' };
await emit('state', { areas: ['workspace'] });
out.error = notices();
GETS['/api/dashboard/compliance'] = { findings: [], more: 0, error: null };
await emit('state', { areas: ['workspace'] });
out.none = notices();
const get = api.get;
api.get = path => (path === '/api/dashboard/compliance' ? Promise.reject(new Error('refused')) : get(path));
await emit('state', { areas: ['workspace'] });
out.failed = [notices(), text().includes('Activity')];
""")
    assert out["shown"] == ["Compliance: ERROR [yaml] a.md: bad", "… and 3 more compliance findings"]
    assert out["asked"] == [1, 0]
    assert out["error"] == ["Compliance check: Linter: cannot run"] and out["none"] == ["No notices."]
    assert out["failed"] == [["Compliance check: refused"], True]


# --- FR-17-01: help texts of the chips ---

SCRIPTS = [*sorted(PLUGINS.glob("*/screen.js")), WEBUI / "static" / "chat.js"]
IDS = re.compile(r"'((?:audit|docs|engine|git|data|chat|provider)\.(?:mark|state|disposition|session|override|gate-result)[a-z-]*)'")


def test_every_chip_id_is_in_the_catalogue():
    controls = help_service.load_catalogue()["controls"]
    used = {i for path in SCRIPTS for i in IDS.findall(path.read_text())}
    assert len(used) > 30 and not sorted(used - set(controls)), sorted(used - set(controls))


def test_no_chip_is_made_without_a_help_text():
    """A chip is made by a function that sets data-tip; a bare el('span', 'chip …') gets it on the next line."""
    bare = []
    for path in SCRIPTS:
        lines = path.read_text().splitlines()
        for n, line in enumerate(lines):
            if re.search(r"el\('span', [`']chip[ `'$]", line) and "dataset.tip" not in "".join(lines[n + 1:n + 3]):
                bare.append(f"{path.parent.name}/{path.name}:{n + 1}: {line.strip()}")
        for m in re.finditer(r"(?<![\w.])chip\((?!text)([^;]{0,220})", path.read_text()):
            if not re.search(r"'(engine|git)\.[a-z-]+'|_TIP\[|outcomeTip\(|`stage\.", m.group(1)):
                bare.append(f"{path.parent.name}: chip({m.group(1)}")
    assert not bare, bare


@needs_node
def test_chat_card_chips_have_their_help_texts(tmp_path, monkeypatch):
    events = [{"id": "e-1", "type": "proposal", "proposal": {"id": "p-1", "kind": "commit", "paths": ["a"], "message": "feat: a",
                                                              "state": "rejected"}, "decision": {"reason": "no"}},
              {"id": "e-2", "type": "review", "review": {"id": "r-1", "uuid": A, "stage": "change", "state": "open", "findings": [],
                                                          "documents": [{"path": "a.md", "committed": True},
                                                                        {"path": "b.md", "committed": False}]}}]
    out = chat(tmp_path, monkeypatch, r"""
out.chips = walk(element).filter(n => n instanceof El && /^chip /.test(n.className)).map(n => [n.textContent, n.dataset.tip]);
""", events={"project": events})
    assert out["chips"] == [["rejected", "chat.state-rejected"], ["open", "chat.state-open"],
                            ["committed", "chat.mark-committed"], ["uncommitted", "chat.mark-uncommitted"]]


# --- FR-01-08: growing lists ---

def test_the_growing_lists_scroll_within_the_panel():
    css = (WEBUI / "static" / "app.css").read_text()
    for rule in (".fill{display:flex;flex-direction:column;height:100%;min-height:0}", ".fill>*{flex:none}",
                 ".fill>.tscroll{flex:1 1 auto;min-height:0;overflow:auto}", ".tasks-screen .grow{flex:1 1 auto;min-height:0}"):
        assert rule in css, rule
    tasks = (PLUGINS / "tasks" / "screen.js").read_text()
    assert "'card tscroll grow'" in tasks and "'fill tasks-screen'" in tasks
    assert "screen.append(head, notice, tableCard, addCard, noteLine);" in tasks  # the add field stands below the list
