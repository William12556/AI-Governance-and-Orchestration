"""
Tests of change-a0ffeb1d in the engine and ai/core/src/engine_control.py:
H4 and H5 of prompt-a0ffeb1d and FR-08 (the web GUI parts are in
tests/webui/test_webui_hardening_services.py).
"""

import json
import os
import time

import pytest

import engine_control
import scope
from test_engine_stop import (_MCP, _Provider, _args, _config, _fake_loop, _install, _log_text, _run, _write_stop,
                              engine_logger)  # noqa: F401 - engine_logger is a fixture


# --- FR-08: the protected set of _validate_write_scope ---

def test_validate_write_scope_takes_the_protected_set(orch, project):
    state = project / "ai" / "state"
    protected = scope.signal_files(str(state))
    call = ("write_file", {"path": "ai/state/STOP"}, str(project))
    assert orch._validate_write_scope(*call) is None
    assert orch._validate_write_scope(*call, protected=protected)
    assert orch._validate_write_scope(*call, protected=list(protected)) == \
        scope.check(*call, None, protected).message
    assert orch._validate_write_scope("write_file", {"path": "src/a.py"}, str(project), protected=protected) is None


# --- H4 (FR-02): a STOP given before the run's epoch ---

def _old_stop(state, age=5):
    _write_stop(state, "webui")
    then = time.time() - age
    os.utime(state / "STOP", (then, then))


def test_h4_stop_of_a_launched_run_is_honoured(orch, project, monkeypatch, engine_logger):  # noqa: F811
    state = project / "ai" / "state"
    _old_stop(state)
    (state / "mcp-run.json").write_text(json.dumps({"pid": os.getpid(), "mode": "loop"}))
    provider = _Provider([])
    _install(orch, monkeypatch, provider, _MCP())
    assert _run(orch, _args(_config(project)), engine_logger) == 4
    assert provider.calls == 0
    stopped = (state / "STOPPED.md").read_text()
    assert "Phase: start" in stopped and "Requested by: webui" in stopped
    assert "stale STOP removed" not in _log_text(state)
    assert not (state / "STOP").exists()


@pytest.mark.parametrize("launched", [None, {"pid": 1}, {"pid": str(os.getpid())}, "not json"])
def test_h4_without_a_record_of_this_process_it_is_stale(orch, project, monkeypatch, engine_logger, launched):  # noqa: F811
    state = project / "ai" / "state"
    _old_stop(state)
    if launched is not None:
        (state / "mcp-run.json").write_text(launched if isinstance(launched, str) else json.dumps(launched))
    _install(orch, monkeypatch, _Provider([]), _MCP())
    monkeypatch.setattr(orch, "run_loop", _fake_loop)
    assert _run(orch, _args(_config(project)), engine_logger) == 0
    assert "stale STOP removed" in _log_text(state)
    assert not (state / "STOPPED.md").exists()


# --- H5 (FR-02): one answer to 'is a launched run alive' ---

def _records(state, launched, run):
    for name, data in (("mcp-run.json", launched), ("run.json", run)):
        (state / name).unlink(missing_ok=True)
        if data is not None:
            (state / name).write_text(json.dumps(data))


@pytest.mark.parametrize("launched, run, alive, expected", [
    (None, None, {7}, None),
    ({"pid": 7}, None, {7}, 7),                                     # launched, run.json not written yet
    ({"pid": 7}, None, set(), None),
    ({"pid": 7}, {"pid": 7, "ended": None}, {7}, 7),
    ({"pid": 7}, {"pid": 7, "ended": "2026-12-22T10:00:00"}, {7}, None),   # ended, not reaped
    ({"pid": 7}, {"pid": 5, "ended": "2026-12-22T10:00:00"}, {7}, 7),      # run.json of an earlier run
    ({"pid": 7}, {"pid": 5, "ended": None}, {7}, 7),
    ({"pid": 7}, {"pid": 5, "ended": None}, {5, 7}, 5),
    ({"pid": 7}, {"pid": 5, "ended": None}, {5}, 5),                # a run started in a terminal
    ({"pid": True}, None, {1}, None),
    ({"pid": 7}, {"pid": "7", "ended": "x"}, {7}, 7),               # an invalid run record says nothing
])
def test_h5_live_run(tmp_path, launched, run, alive, expected):
    _records(tmp_path, launched, run)
    assert engine_control.live_run(tmp_path, pid_alive=lambda pid: pid in alive) == expected


def test_h5_start_after_an_ended_run(project, monkeypatch):
    """start() reaches the launch when run.json ended the launched pid, and is refused when it does not."""
    state = project / "ai" / "state"
    (project / "ai" / "config.yaml").write_text("loop:\n  state_dir: ai/state\n")
    launches = []

    class Popen:
        def __init__(self, cmd, **kw):
            launches.append(cmd)
            self.pid = 99

    monkeypatch.setattr(engine_control.subprocess, "Popen", Popen)
    start = dict(mode="reviewer", task="review", pid_alive=lambda pid: pid == 7)
    _records(state, {"pid": 7}, {"pid": 5, "ended": "2026-12-22T10:00:00"})
    with pytest.raises(engine_control.EngineError, match="running"):
        engine_control.start(project, **start)
    (state / "STOP").write_text("webui\n")
    with pytest.raises(engine_control.EngineError, match="a stop is pending"):
        engine_control.start(project, **start)
    _records(state, {"pid": 7}, {"pid": 7, "ended": "2026-12-22T10:00:00"})
    record, _ = engine_control.start(project, **start)
    assert record["pid"] == 99 and len(launches) == 1
