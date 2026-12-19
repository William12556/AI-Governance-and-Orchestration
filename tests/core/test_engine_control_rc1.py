"""Tests of engine_control start, stop, reset, history and gate parsing, and of
engine-mcp's use of them (change-4ada53af FR-02, prompt-4ada53af V6 to V12).

V12 imports engine-mcp's server.py, as tests/core/test_engine_control.py T3 does.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import engine_control

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ai" / "engine" / "mcp"))
import server as _server  # noqa: E402  (imported before any Popen stub)
U = "1a2b3c4d"


@pytest.fixture
def proj(tmp_path):
    """A project with the repository's engine, core and governance model linked in."""
    ai = tmp_path / "ai"
    ai.mkdir()
    os.symlink(REPO / "ai" / "engine", ai / "engine")
    os.symlink(REPO / "ai" / "core", ai / "core")
    os.symlink(REPO / "ai" / "governance", ai / "governance")
    (ai / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n  log_archive_dir: "ai/logs"\n')
    prompt_dir = ai / "workspace" / "prompt"
    prompt_dir.mkdir(parents=True)
    (prompt_dir / f"prompt-{U}-x.md").write_text('```yaml\nprompt_info:\n  id: "prompt-1a2b3c4d"\n```\n')
    return tmp_path


class FakePopen:
    """Stands in for the engine process; the stages.py task check runs for real."""
    calls: list = []
    _real = subprocess.Popen

    def __new__(cls, cmd, **kw):
        if "--task-check" in cmd:
            return cls._real(cmd, **kw)
        return super().__new__(cls)

    def __init__(self, cmd, **kw):
        FakePopen.calls.append((cmd, kw))
        self.pid = 424242

    def poll(self):
        return None


@pytest.fixture
def fake_popen(monkeypatch):
    FakePopen.calls = []
    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    return FakePopen


def _state(proj):
    state = proj / "ai" / "runtime"
    state.mkdir(exist_ok=True)
    return state


def _run_json(state, pid, ended=None, **extra):
    (state / "run.json").write_text(json.dumps(dict(
        {"mode": "loop", "task_file": None, "pid": pid, "started": "2026-12-19T10:00:00",
         "ended": ended, "rc": None}, **extra)))


# --- V6: refusals ---------------------------------------------------------------------------

def test_v6_refused_while_running(proj, fake_popen):
    _run_json(_state(proj), 4242)
    with pytest.raises(engine_control.EngineError, match="running"):
        engine_control.start(proj, mode="loop", task=f"ai/workspace/prompt/prompt-{U}-x.md",
                             pid_alive=lambda pid: pid == 4242)
    assert fake_popen.calls == []


@pytest.mark.parametrize("task, fragment", [
    ("do the thing", "task must be a T03 prompt file inside ai/workspace/; not found: do the thing"),
    ("../outside.md", "not found"),
])
def test_v6_untracked_task_refused_with_the_old_message(proj, fake_popen, task, fragment):
    with pytest.raises(engine_control.EngineError) as exc:
        engine_control.start(proj, mode="loop", task=task)
    assert fragment in str(exc.value)
    assert fake_popen.calls == []


def test_v6_task_document_error_refused(proj, fake_popen):
    """A closed prompt is refused by stages.py; start gives engine-mcp's message."""
    closed = proj / "ai" / "workspace" / "prompt" / "closed"
    closed.mkdir()
    (closed / f"prompt-{U}-x.md").write_text('```yaml\nprompt_info:\n  id: "prompt-1a2b3c4d"\n```\n')
    task = f"ai/workspace/prompt/closed/prompt-{U}-x.md"
    want = _server._task_document_error(proj.resolve(), task)
    assert want and "not an active prompt document" in want
    with pytest.raises(engine_control.EngineError) as exc:
        engine_control.start(proj, mode="worker", task=task)
    assert str(exc.value) == want
    assert fake_popen.calls == []


def test_v6_task_document_error_stub(proj, fake_popen, monkeypatch):
    monkeypatch.setattr(engine_control, "task_document_error", lambda root, task, python=None: "doc refused")
    with pytest.raises(engine_control.EngineError, match="doc refused"):
        engine_control.start(proj, mode="loop", task=f"ai/workspace/prompt/prompt-{U}-x.md")
    assert fake_popen.calls == []


def test_v6_pending_stop_for_live_run_refused(proj, fake_popen):
    state = _state(proj)
    (state / "mcp-run.json").write_text(json.dumps({"pid": 5151}))
    (state / "STOP").write_text("webui\n")
    with pytest.raises(engine_control.EngineError, match="stop is pending"):
        engine_control.start(proj, mode="reviewer", task="review", pid_alive=lambda pid: pid == 5151)
    assert fake_popen.calls == []


def test_v6_invalid_mode(proj, fake_popen):
    with pytest.raises(engine_control.EngineError, match="invalid mode"):
        engine_control.start(proj, mode="audit", task="x")


# --- V7: start with overrides --------------------------------------------------------------

def test_v7_start_with_overrides(proj, fake_popen, monkeypatch):
    monkeypatch.setattr(engine_control, "task_error", lambda root, task, python=None: None)
    state = _state(proj)
    (state / "STOP").write_text("old\n")
    (state / "STOPPED.md").write_text("old\n")
    task = f"ai/workspace/prompt/prompt-{U}-x.md"
    record, proc = engine_control.start(proj, mode="loop", task=task, worker_model="wm",
                                        reviewer_model="rm", python="/usr/bin/python3")
    cmd, kw = fake_popen.calls[-1]
    root = proj.resolve()
    assert cmd == ["/usr/bin/python3", str(root / "ai/engine/src/orchestrator.py"),
                   "--config", str(root / "ai/config.yaml"), "--mode", "loop", "--task", task,
                   "--worker-model", "wm", "--reviewer-model", "rm"]
    assert kw["cwd"] == str(root) and kw["start_new_session"] is True
    saved = json.loads((root / "ai/runtime/mcp-run.json").read_text())
    assert saved == record
    assert saved["overrides"] == {"worker": "wm", "reviewer": "rm"}
    assert saved["pid"] == 424242 and proc.pid == 424242
    assert saved["log_path"] == str(root / "ai/runtime" / f"mcp-{saved['run_id'][:8]}.log")
    assert set(saved) == {"run_id", "pid", "mode", "task", "started_at", "log_path", "overrides"}
    assert not (state / "STOP").exists() and not (state / "STOPPED.md").exists()


def test_v7_one_override_and_none(proj, fake_popen):
    record, _ = engine_control.start(proj, mode="reviewer", task="review", worker_model="wm")
    assert record["overrides"] == {"worker": "wm"}
    assert "--reviewer-model" not in fake_popen.calls[-1][0]
    record, _ = engine_control.start(proj, mode="reviewer", task="review")
    assert "overrides" not in record
    assert "--worker-model" not in fake_popen.calls[-1][0]


# --- V8: force_stop -------------------------------------------------------------------------

def test_v8_force_stop_ends_the_process_group(proj):
    state = _state(proj)
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                            start_new_session=True)
    try:
        _run_json(state, proc.pid)
        (state / "STOP").write_text("webui\n2026-12-19T10:00:00\n")
        (state / "iteration.txt").write_text("3")
        engine_control.force_stop(state, proc.pid)
        assert proc.wait(timeout=10) == -signal.SIGTERM
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    stopped = (state / "STOPPED.md").read_text()
    assert "Phase: unknown" in stopped and "Iteration: 3" in stopped
    assert "Requested by: webui" in stopped and "Forced" in stopped
    record = json.loads((state / "run.json").read_text())
    assert record["stopped"] == "forced" and record["rc"] is None and record["ended"]
    got = engine_control.engine_state(state, pid_alive=lambda pid: False)
    assert got["status"] == "stopped" and "Forced" in got["stopped_detail"]


def test_v8_force_stop_keeps_existing_stopped_md(proj):
    state = _state(proj)
    (state / "STOPPED.md").write_text("# STOPPED\n\nPhase: work\n")
    engine_control.force_stop(state, 999999)
    assert (state / "STOPPED.md").read_text() == "# STOPPED\n\nPhase: work\n"


def test_request_stop_writes_requester_and_time(tmp_path):
    engine_control.request_stop(tmp_path, "webui")
    lines = (tmp_path / "STOP").read_text().splitlines()
    assert lines[0] == "webui" and lines[1].startswith("20")


# --- V9: engine_state stopped ---------------------------------------------------------------

def test_v9_stopped_status(tmp_path):
    _run_json(tmp_path, 4242, ended="2026-12-19T10:05:00", rc=4, stopped="requested")
    (tmp_path / "STOPPED.md").write_text("# STOPPED\n\nPhase: work\n")
    (tmp_path / "BLOCKED.md").write_text("x")
    (tmp_path / ".complete").write_text("x")
    got = engine_control.engine_state(tmp_path, pid_alive=lambda pid: False)
    assert got["status"] == "stopped"
    assert got["stopped_detail"] == "# STOPPED\n\nPhase: work"
    assert got["rc"] == 4


def test_v9_live_pid_is_still_running(tmp_path):
    _run_json(tmp_path, 4242, stopped="requested")
    got = engine_control.engine_state(tmp_path, pid_alive=lambda pid: True)
    assert got["status"] == "running"
    assert "stopped_detail" not in got


def test_v9_no_stopped_keys_otherwise(tmp_path):
    _run_json(tmp_path, 4242, ended="2026-12-19T10:05:00", rc=0)
    got = engine_control.engine_state(tmp_path, pid_alive=lambda pid: False)
    assert got["status"] == "ended" and "stopped_detail" not in got


def test_state_files_list_stop_files():
    assert engine_control.STATE_FILES[-2:] == ["STOP", "STOPPED.md"]


# --- V10: parse_gates -----------------------------------------------------------------------

_P = "2026-12-19 10:00:00,123 INFO "
GATE_LOG = "\n".join([
    _P + "engine start mode=loop worker=omlx:wm reviewer=omlx:rm state_dir=/x",
    _P + "loop iteration 1/3",
    _P + "gate=syntax type=built_in result=PASS",
    _P + "gate=pytest type=command result=FAIL",
    _P + "gate=reviewer type=reviewer_verdict result=REVISE",
    "2026-12-19 10:00:00,123 DEBUG tool call: write_file args={\"x\": \"gate=fake\"}",
    _P + "loop iteration 2/3",
    _P + "gate=syntax type=built_in result=PASS",
    _P + "gate=pytest type=command",
    _P + "gate=reviewer type=reviewer_verdict result=MAYBE",
    _P + "gate=reviewer type=reviewer_verdict result=SHIP",
])


def test_v10_parse_gates():
    rows = engine_control.parse_gates(GATE_LOG)
    assert rows == [
        {"iteration": 1, "gate": "syntax", "type": "built_in", "result": "PASS"},
        {"iteration": 1, "gate": "pytest", "type": "command", "result": "FAIL"},
        {"iteration": 1, "gate": "reviewer", "type": "reviewer_verdict", "result": "REVISE"},
        {"iteration": 2, "gate": "syntax", "type": "built_in", "result": "PASS"},
        {"iteration": 2, "gate": "pytest", "type": None, "result": "unknown"},
        {"iteration": 2, "gate": "reviewer", "type": "reviewer_verdict", "result": "unknown"},
        {"iteration": 2, "gate": "reviewer", "type": "reviewer_verdict", "result": "SHIP"},
    ]


# --- V11: runs ------------------------------------------------------------------------------

def _log(lines):
    return "\n".join(_P + line for line in lines) + "\n"


def test_v11_runs(proj):
    state = _state(proj)
    archive = proj / "ai" / "logs"
    archive.mkdir()
    shipped = _log(["engine start mode=loop worker=omlx:wm reviewer=mistral:rm state_dir=/x",
                    "engine task=ai/workspace/prompt/prompt-1a2b3c4d-x.md",
                    "governance model: software-engineering 1.0; recipe set: loop (a, b)",
                    "loop iteration 1/3", "loop iteration 2/3", "SHIPPED iteration=2",
                    "engine end rc=0"])
    (archive / "engine_20261201-100000.LOG").write_text(shipped)
    (archive / "engine_20261202-100000.LOG").write_text(_log([
        "engine start mode=loop worker=omlx:wm reviewer=omlx:rm state_dir=/x",
        "loop iteration 1/3", "BLOCKED: stall detected", "engine end rc=1"]))
    # duplicated in both folders: the state folder's copy is used
    dup = _log(["engine start mode=worker worker=omlx:wm reviewer=omlx:rm state_dir=/x",
                "engine stopped by request at iteration 1 phase work", "engine end rc=4"])
    (archive / "engine_20261203-100000.LOG").write_text("old copy\n")
    (state / "engine_20261203-100000.LOG").write_text(dup)
    (state / "engine_20261204-100000.LOG").write_text(_log([
        "engine start mode=loop worker=omlx:wm reviewer=omlx:rm state_dir=/x",
        "governance model: software-engineering 1.0; recipe set: audit (a, b)",
        "loop iteration 1/3", "engine end rc=2"]))
    (state / "mcp-abcdef12.log").write_text("not an engine log")
    got = engine_control.runs(proj, pid_alive=lambda pid: False)
    assert [r["id"] for r in got] == ["engine_20261204-100000", "engine_20261203-100000",
                                      "engine_20261202-100000", "engine_20261201-100000"]
    assert [r["outcome"] for r in got] == ["rc=2", "stopped", "BLOCKED", "SHIPPED"]
    assert got[0]["run_type"] == "audit"
    assert got[1]["mode"] == "worker" and got[1]["log"].startswith(str(state.resolve()))
    assert got[3] == {"id": "engine_20261201-100000", "started": "2026-12-01T10:00:00",
                      "mode": "loop", "run_type": "loop",
                      "task": "ai/workspace/prompt/prompt-1a2b3c4d-x.md", "iterations": 2,
                      "outcome": "SHIPPED", "models": {"worker": "wm", "reviewer": "rm"},
                      "log": str((archive / "engine_20261201-100000.LOG").resolve())}
    assert engine_control.run_log(proj, "engine_20261203-100000") == dup
    assert engine_control.run_log(proj, "engine_20261201-100000", tail=1) == _P + "engine end rc=0\n"
    with pytest.raises(KeyError):
        engine_control.run_log(proj, "mcp-abcdef12")
    with pytest.raises(KeyError):
        engine_control.run_log(proj, "../../etc/passwd")


def test_v11_current_log_of_live_run_is_running(proj):
    state = _state(proj)
    _run_json(state, 4242)
    (state / "engine_20261205-100000.LOG").write_text(_log(["loop iteration 1/3"]))
    (state / "engine_20261204-100000.LOG").write_text(_log(["engine end rc=1"]))
    got = engine_control.runs(proj, pid_alive=lambda pid: pid == 4242)
    assert [r["outcome"] for r in got] == ["running", "rc=1"]
    assert got[0]["iterations"] == 1 and got[0]["models"] is None and got[0]["task"] is None


# --- V12: engine-mcp ------------------------------------------------------------------------

@pytest.fixture
def server():
    return _server


def test_v12_start_engine_keys_unchanged(proj, fake_popen, server, monkeypatch):
    monkeypatch.setattr(engine_control, "task_error", lambda root, task, python=None: None)
    out = json.loads(server.start_engine(str(proj), "loop", f"ai/workspace/prompt/prompt-{U}-x.md"))
    assert set(out) == {"run_id", "pid", "log_path"}
    cmd = fake_popen.calls[-1][0]
    assert "--worker-model" not in cmd and cmd[0] == sys.executable
    status = json.loads(server.engine_status(str(proj)))
    assert set(status) == {"run_id", "pid", "mode", "task", "started_at", "log_path",
                           "pid_alive", "state_files", "shipped", "blocked"}
    server._PROCS.pop(str(proj.resolve()), None)


def test_v12_start_engine_errors_keep_format(proj, fake_popen, server):
    assert json.loads(server.start_engine(str(proj), "nope", "x")) == {
        "error": "invalid mode 'nope'; must be worker, reviewer, or loop"}
    out = json.loads(server.start_engine(str(proj), "loop", "free text"))
    assert set(out) == {"error"} and "T03 prompt" in out["error"]


def test_v12_reset_engine_keys_unchanged(proj, server):
    state = _state(proj)
    (state / "mcp-run.json").write_text("{}")
    (state / "STOP").write_text("x")
    out = json.loads(server.reset_engine(str(proj)))
    assert set(out) == {"returncode", "output"} and out["returncode"] == 0
    assert not (state / "mcp-run.json").exists() and not (state / "STOP").exists()


def test_v12_stop_engine(proj, server):
    state = _state(proj)
    assert json.loads(server.stop_engine(str(proj))) == {"error": "no engine run is live"}
    assert not (state / "STOP").exists()
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        (state / "mcp-run.json").write_text(json.dumps({"pid": proc.pid}))
        assert json.loads(server.stop_engine(str(proj))) == {"requested": True}
        assert (state / "STOP").read_text().splitlines()[0] == "engine-mcp"
    finally:
        proc.kill()
        proc.wait()
