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
