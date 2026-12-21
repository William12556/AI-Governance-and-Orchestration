"""Parity of the existing screens, work item activity, review line, openSession and
gate columns (change-9d647a8e FR-06 to FR-09; prompt-9d647a8e H9 to H12).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, load_server, with_client

PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
APP_JS = REPO / "ai" / "webui" / "static" / "app.js"
CHAT_JS = REPO / "ai" / "webui" / "static" / "chat.js"


def _code(path: Path) -> str:
    text = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    return re.sub(r"(?m)(^|[^:'\"`\\])//.*$", r"\1", text)


# --- H11: api.openSession (FR-08) ---

def test_h11_app_exposes_open_session():
    app = _code(APP_JS)
    m = re.search(r"openSession\(id, focus\) \{(.*?)\n    \},", app, re.S)
    assert m, "api.openSession missing"
    body = m.group(1)
    assert "chat.openItem(id === 'project' ? null : id, focus)" in body
    chat = _code(CHAT_JS)
    assert "if (uuid === 'new') return openNew(send);" in chat
    new = chat[chat.index("async function openNew(send)"):]
    new = new[:new.index("\n  }\n")]
    assert "post('/api/chat/sessions', { kind: 'new' })" in new and "sendText(body.session.id, send)" in new


@pytest.mark.parametrize("plugin", ["tests", "logs"])
def test_h11_tests_and_logs_use_open_session_only(plugin):
    code = _code(PLUGINS / plugin / "screen.js")
    assert "api.openSession(" in code
    for own in ("/api/chat/sessions", "openPlannerSession", "/messages"):
        assert own not in code, (plugin, own)


# --- H12: gate columns (FR-09) ---

def _gate_columns_js() -> str:
    text = (PLUGINS / "engine" / "screen.js").read_text()
    start = text.index("export function gateColumns(")
    end = text.index("\n}\n", start) + 2
    return text[start:end].replace("export function", "function")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_h12_gate_column_order():
    gates = [{"iteration": 1, "gate": "extra", "result": "PASS"}, {"iteration": 1, "gate": "test", "result": "FAIL"},
             {"iteration": 2, "gate": "lint", "result": "PASS"}, {"iteration": 2, "gate": "extra", "result": "PASS"}]
    script = (_gate_columns_js()
              + f"\nconsole.log(JSON.stringify(gateColumns({json.dumps(['lint', 'test', 'review'])}, "
              + f"{json.dumps(gates)})));"
              + "\nconsole.log(JSON.stringify(gateColumns(undefined, [{gate: 'b'}, {gate: 'a'}, {gate: 'b'}])));")
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout.splitlines()
    assert json.loads(out[0]) == ["lint", "test", "review", "extra"]
    assert json.loads(out[1]) == ["b", "a"]


def test_h12_gate_table_uses_gate_columns_and_status_has_loop_gates(tmp_path):
    code = _code(PLUGINS / "engine" / "screen.js")
    table = code[code.index("function gateTable(gates)"):]
    table = table[:table.index("\n  }\n")]
    assert "gateColumns(ui.status && ui.status.loop_gates, gates)" in table
    assert "new Set(gates.map(g => g.gate))" not in table

    import fixture_project as fx
    from manifest import load_manifest, locate_manifest
    manifest = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
    root = fx.build(tmp_path / "proj", manifest)
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        r = await client.get("/api/engine/", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200
    assert body["loop_gates"] == manifest.loop_stage().gates == ["syntax", "pytest", "reviewer"]


# --- H9: item_activity (FR-07) ---

A1, B2 = "aaaaaaa1", "bbbbbbb2"
_P = "2026-12-19 10:00:00,000 INFO "


def _engine_log(state: Path, stamp: str, task: str, outcome: str) -> None:
    state.mkdir(parents=True, exist_ok=True)
    (state / f"engine_{stamp}.LOG").write_text(
        _P + "engine start mode=loop worker=omlx:wm reviewer=omlx:rm state_dir=x\n"
        + _P + f"engine task={task}\n" + _P + "loop iteration 1/2\n"
        + _P + f"{outcome} iteration=1\n" + _P + f"engine end rc={0 if outcome == 'SHIPPED' else 1}\n")


def _test_record(root: Path, run_id: str, uuid: str, passed: int, failed: int, ended: str) -> None:
    folder = root / "ai" / "state" / "tests"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run_id}.json").write_text(json.dumps({
        "id": run_id, "uuid": uuid, "status": "pass" if not failed else "fail", "started": ended, "ended": ended,
        "counts": {"passed": passed, "failed": failed, "errors": 0, "skipped": 0}}))


def test_h9_item_activity(tmp_path):
    load_server()  # sets the import path of the web GUI sources
    from services import items as items_service
    root = tmp_path
    state = root / "ai" / "state"
    _engine_log(state, "20261219-100000", f"ai/workspace/prompt/prompt-{B2}-x.md", "SHIPPED")
    _engine_log(state, "20261219-110000", f"ai/workspace/prompt/prompt-{B2}-x.md", "BLOCKED")
    _engine_log(state, "20261219-120000", f"ai/workspace/prompt/prompt-{A1}-y.md", "SHIPPED")
    audit = root / "ai" / "workspace" / "audit"
    (audit / "closed").mkdir(parents=True)
    (audit / f"audit-{B2}-report.md").write_text("x")
    (audit / "closed" / f"audit-{B2}-old.md").write_text("x")
    (audit / f"audit-{A1}-report.md").write_text("x")
    _test_record(root, "t-00000001", B2, 5, 1, "2026-12-20T09:00:00+00:00")
    _test_record(root, "t-00000002", A1, 3, 0, "2026-12-20T10:00:00+00:00")

    got = items_service.item_activity(root, B2)
    assert [r["id"] for r in got["runs"]] == ["engine_20261219-110000", "engine_20261219-100000"]
    assert [r["result"] for r in got["runs"]] == ["BLOCKED", "SHIPPED"]
    assert all(r["date"] for r in got["runs"])
    assert got["audits"] == [{"path": f"ai/workspace/audit/audit-{B2}-report.md", "status": "open"},
                             {"path": f"ai/workspace/audit/closed/audit-{B2}-old.md", "status": "closed"}]
    assert got["tests"] == [{"id": "t-00000001", "date": "2026-12-20T09:00:00+00:00", "passed": 5, "failed": 1}]
    assert items_service.item_activity(root, "cccccccc") == {"runs": [], "audits": [], "tests": []}


def test_h9_activity_route(tmp_path):
    import fixture_project as fx
    from manifest import load_manifest, locate_manifest
    manifest = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
    root = fx.build(tmp_path / "proj", manifest)
    _test_record(Path(root), "t-00000001", B2, 2, 0, "2026-12-20T09:00:00+00:00")
    app = load_server().create_app(root, TOKEN, PORT)

    async def go(client):
        ok = await client.get(f"/api/items/activity?uuid={B2}", headers=headers())
        bad = await client.get("/api/items/activity?uuid=../x", headers=headers())
        stages = await client.get("/api/items/stages", headers=headers())
        return ok.status, await ok.json(), bad.status, stages.status, await stages.json()

    status, body, bad, s_status, s_body = with_client(app, go)
    assert status == 200 and [t["id"] for t in body["tests"]] == ["t-00000001"]
    assert bad == 400
    assert s_status == 200
    assert [s["id"] for s in s_body["stages"]] == [s.id for s in manifest.stages]
    impl = next(s for s in s_body["stages"] if s["id"] == "implement")
    assert impl == {"id": "implement", "owner": "loop", "gates": ["syntax", "pytest", "reviewer"],
                    "on_blocked": "prompt", "evidence": False}


# --- H10: the test line of an acceptance review (FR-07) ---

def test_h10_review_test_line(tmp_path, monkeypatch):
    load_server()
    from manifest import load_manifest, locate_manifest
    from services import status as status_service
    manifest = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
    root = tmp_path
    (root / "ai" / "state" / "chat").mkdir(parents=True)
    import chat.sessions as sessions_mod
    (root / sessions_mod.SESSIONS_REL).mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(status_service.reviews, "open_all", lambda store: [
        {"id": "r-1", "uuid": B2, "stage": "accept"}, {"id": "r-2", "uuid": B2, "stage": "change"}])
    result = {"waiting": [{"kind": "review", "uuid": B2, "review": "r-1", "text": "Review open: accept of x"},
                          {"kind": "review", "uuid": B2, "review": "r-2", "text": "Review open: change of x"},
                          {"kind": "ready", "uuid": A1, "text": "Ready"}]}

    assert status_service.acceptance_stages(manifest) == {"accept"}
    without = status_service.with_test_lines(result, root, manifest)
    assert without["waiting"][0]["tests"] == "Tests: none recorded"
    assert "tests" not in without["waiting"][1] and "tests" not in without["waiting"][2]

    _test_record(root, "t-00000001", B2, 5, 1, "2026-12-20T09:00:00+00:00")
    _test_record(root, "t-00000002", B2, 7, 0, "2026-12-21T09:00:00+00:00")
    with_run = status_service.with_test_lines(result, root, manifest)
    assert with_run["waiting"][0]["tests"] == "Tests: 7 passed, 0 failed (2026-12-21)"
    assert status_service.test_line(root, A1) == "Tests: none recorded"


def test_h10_dashboard_shows_test_line():
    code = _code(PLUGINS / "dashboard" / "screen.js")
    assert "if (entry.tests) text.append(el('div', 'muted small', entry.tests));" in code
    routes = _code(PLUGINS / "dashboard" / "routes.py")
    assert "status.with_test_lines" in routes
