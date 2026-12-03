"""Tests of ai/core/src/engine_control.py (change-1577d969).

T1 (status values; the comparison with Overwatch is in
tests/webui/test_webui_services.py), T2 (context budget), T3 (engine-mcp
engine_status output unchanged) and T15 (no import of other components) of
prompt-1577d969. T3 imports engine-mcp's server.py: the prompt places this
work item's tests in tests/core/ and tests/webui/ only.
"""

from __future__ import annotations

import ast
import datetime
import json
import os
import sys
from pathlib import Path

import pytest

import engine_control

REPO = Path(__file__).resolve().parents[2]
_STARTED = "2026-12-01T10:00:00"


def _record(ended, pid=4242, rc=None, started=_STARTED):
    return json.dumps({"mode": "loop", "task_file": "ai/workspace/prompt/prompt-1a2b3c4d-x.md",
                       "pid": pid, "started": started, "ended": ended, "rc": rc})


def _alive(pid: int) -> bool:
    return pid == 4242


# --- T1 ---

@pytest.mark.parametrize("files, status", [
    ({"run.json": _record(None), "BLOCKED.md": "x"}, "running"),      # live record wins
    ({"BLOCKED.md": "x", ".complete": ""}, "blocked"),
    ({".complete": ""}, "ship"),
    ({"run.json": _record("2026-12-01T11:00:00", rc=0)}, "ended"),
    ({"run.json": _record(None, pid=7)}, "ended"),                    # not live
    ({"run.json": '{"pid": true}'}, "unknown"),                       # invalid record
    ({"run.json": "not json"}, "unknown"),
    ({"task.md": "t"}, "unknown"),
    ({}, "idle"),
])
def test_t1_engine_state_precedence(tmp_path, files, status):
    """FR-01: Overwatch's precedence running, blocked, ship, ended, unknown, idle."""
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    assert engine_control.engine_state(tmp_path, pid_alive=_alive)["status"] == status


def test_t1_missing_folder_is_idle(tmp_path):
    assert engine_control.engine_state(tmp_path / "none")["status"] == "idle"


@pytest.mark.parametrize("marker, offset, started, status", [
    ("BLOCKED.md", -10, _STARTED, "ended"),
    ("BLOCKED.md", 10, _STARTED, "blocked"),
    (".complete", -10, _STARTED, "ended"),
    (".complete", 10, _STARTED, "ship"),
    ("BLOCKED.md", -10, "not-a-date", "blocked"),
])
def test_t1_stale_marker_rule(tmp_path, marker, offset, started, status):
    """FR-01: a marker older than the record's start belongs to an earlier run."""
    (tmp_path / "run.json").write_text(_record("2026-12-01T11:00:00", rc=1, started=started))
    (tmp_path / marker).write_text("x")
    t = int(datetime.datetime.fromisoformat(_STARTED).timestamp()) + offset
    os.utime(tmp_path / marker, (t, t))
    assert engine_control.engine_state(tmp_path, pid_alive=_alive)["status"] == status


def test_t1_fields(tmp_path):
    (tmp_path / "run.json").write_text(_record("2026-12-01T11:00:00", rc=3))
    (tmp_path / "iteration.txt").write_text("4\n")
    (tmp_path / "BLOCKED.md").write_text("old\n")
    os.utime(tmp_path / "BLOCKED.md", (0, 0))
    got = engine_control.engine_state(tmp_path, pid_alive=_alive)
    assert got == {"status": "ended", "iteration": 4, "task_ref": "prompt-1a2b3c4d-x.md",
                   "task_file": "ai/workspace/prompt/prompt-1a2b3c4d-x.md", "rc": 3,
                   "blocked_detail": None, "has_run_record": True}


# --- T2 ---

def _budget(pct: float | None) -> str:
    text = "# Context budget\n\nWindow: 10000 tokens\nWarn at: 8000 (80%)\nAbort at: 9500 (95%)\n"
    if pct is not None:
        text += f"Estimated tokens at task start: {int(pct * 100)} ({pct}% of window)\n"
    return text


@pytest.mark.parametrize("text, status, pct", [
    (None, "unknown", None),
    (_budget(None), "ok", None),          # static report
    (_budget(50), "ok", 50.0),
    (_budget(80), "warn", 80.0),          # boundary: warn at 80 % or more
    (_budget(85), "warn", 85.0),
    (_budget(95), "abort", 95.0),
    (_budget(96), "abort", 96.0),
])
def test_t2_read_budget(tmp_path, text, status, pct):
    """FR-01: budget status and initial percentage as Overwatch's _read_budget gives them."""
    if text is not None:
        (tmp_path / "context-budget.md").write_text(text)
    got = engine_control.read_budget(tmp_path)
    assert got == {"present": text is not None, "status": status, "initial_pct": pct}


# --- T3 ---

def _engine_mcp():
    mcp_dir = str(REPO / "ai" / "engine" / "mcp")
    if mcp_dir not in sys.path:
        sys.path.insert(0, mcp_dir)
    import server  # noqa: PLC0415 - engine-mcp, as tests/engine/test_engine_mcp.py imports it
    return server


def _reference_engine_status(server, project_dir: str) -> str:
    """engine_status as at main 4559a4c (before change-1577d969), for comparison."""
    state_files = ["task.md", "iteration.txt", "work-summary.txt", "work-complete.txt",
                   "review-result.txt", "review-feedback.txt", ".complete", ".timeout", "BLOCKED.md",
                   "awaiting-approval.md", "context-budget.md", "mcp-run.json"]
    root, _, _, state_dir = server._validate_project(project_dir)
    record = server._read_run_record(state_dir)
    pid_alive = False
    if record.get("pid"):
        pid_alive = server._pid_alive(record["pid"], str(root))
    present = [f for f in state_files if (state_dir / f).exists()]
    _complete = state_dir / ".complete"
    shipped = _complete.is_file() and not _complete.is_symlink()
    blocked = (state_dir / "BLOCKED.md").exists()
    return json.dumps({**record, "pid_alive": pid_alive, "state_files": present,
                       "shipped": shipped, "blocked": blocked})


@pytest.fixture
def mcp_project(tmp_path):
    ai = tmp_path / "ai"
    ai.mkdir()
    for name in ("engine", "core", "governance"):
        os.symlink(REPO / "ai" / name, ai / name)
    (ai / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n')
    return tmp_path


def test_t3_engine_status_unchanged(mcp_project):
    """FR-01: engine-mcp output is identical with the shared helpers."""
    server = _engine_mcp()
    state = mcp_project / "ai" / "runtime"
    state.mkdir()
    (state / "BLOCKED.md").write_text("# BLOCKED\n")
    (state / "target").write_text("")
    os.symlink(state / "target", state / ".complete")
    for name in ("task.md", "iteration.txt", "context-budget.md"):
        (state / name).write_text("x\n")
    (state / "mcp-run.json").write_text(json.dumps({"run_id": "r", "pid": 2 ** 22 + 12345, "mode": "loop"}))

    got = server.engine_status(str(mcp_project))
    assert got == _reference_engine_status(server, str(mcp_project))
    data = json.loads(got)
    assert data["shipped"] is False and data["blocked"] is True
    assert data["state_files"] == ["task.md", "iteration.txt", ".complete", "BLOCKED.md",
                                   "context-budget.md", "mcp-run.json"]

    (state / ".complete").unlink()
    (state / ".complete").write_text("")
    (state / "BLOCKED.md").unlink()
    got = server.engine_status(str(mcp_project))
    assert got == _reference_engine_status(server, str(mcp_project))
    assert json.loads(got)["shipped"] is True and json.loads(got)["blocked"] is False
    assert not hasattr(server, "_STATE_REL")


def test_t3_helpers(tmp_path):
    assert engine_control.present_state_files(tmp_path) == []
    (tmp_path / "x").write_text("")
    os.symlink(tmp_path / "x", tmp_path / ".complete")
    assert engine_control.shipped(tmp_path) is False
    assert engine_control.blocked(tmp_path) is False
    assert engine_control.pid_alive(os.getpid()) is True
    assert engine_control.pid_alive(0) is False and engine_control.pid_alive(-1) is False
    assert engine_control.pid_alive(2 ** 70) is False


# --- T15 ---

def _component_modules() -> set[str]:
    names = {"services", "plugins", "server", "events", "security", "overwatch", "orchestrator"}
    for folder in ("ai/engine/src", "ai/engine/mcp", "ai/webui/src"):
        names |= {p.stem for p in (REPO / folder).glob("*.py")}
    return names


@pytest.mark.parametrize("module", ["engine_control.py", "docs.py"])
def test_t15_no_import_of_other_components(module):
    """ai/core rule: engine_control.py and docs.py import no ai/engine/ or ai/webui/ module."""
    tree = ast.parse((REPO / "ai" / "core" / "src" / module).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & _component_modules(), imported & _component_modules()
