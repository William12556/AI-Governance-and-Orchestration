"""Tests for engine Stop (change-4ada53af FR-01, prompt-4ada53af V1 to V5)."""

import argparse
import asyncio
import json
import logging
import os
import time

import pytest
import yaml

import providers as P


# --- harness -------------------------------------------------------------------------------

def _config(project, state_rel="ai/state", **loop):
    cfg = {"omlx": {"base_url": "http://127.0.0.1:8000/v1", "api_key": "local",
                    "default_model": "devstral"},
           "loop": dict({"state_dir": state_rel, "max_iterations": 2,
                         "phase_max_iterations": 4}, **loop)}
    path = project / "config.yaml"
    path.write_text(yaml.safe_dump(cfg))
    return path


def _args(config, mode="loop", task="do the work", worker_model=None, reviewer_model=None):
    return argparse.Namespace(config=str(config), mode=mode, task=task, model=None,
                              worker_model=worker_model, reviewer_model=reviewer_model,
                              max_iterations=None, duration=None)


@pytest.fixture
def engine_logger(monkeypatch):
    logger = logging.getLogger("engine")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    monkeypatch.setattr(logger, "propagate", logger.propagate)
    yield logger
    for handler in list(logger.handlers):
        handler.flush()
        handler.close()


class _Provider:
    """Scripted provider: each step is a Completion or a callable returning one."""

    def __init__(self, steps, on_ready=None):
        self.steps = list(steps)
        self.calls = 0
        self.on_ready = on_ready

    async def await_ready(self, model, **kw):
        if self.on_ready:
            self.on_ready()

    def live_context_window(self, model):
        return None

    async def complete(self, model, messages, tools, max_tokens=None):
        self.calls += 1
        step = self.steps.pop(0)
        return step() if callable(step) else step


class _MCP:
    def __init__(self, servers=None, on_call=None, **kw):
        self.on_call = on_call
        self.calls = []

    async def connect(self):
        pass

    def get_openai_tools(self, readonly=False):
        return [{"type": "function", "function": {"name": "read_file", "description": "",
                                                  "parameters": {"type": "object"}}}]

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        if self.on_call:
            self.on_call()
        return "file content"

    async def close(self):
        pass


def _install(orch, monkeypatch, provider, mcp):
    binding_w = P.Binding("worker", "stub", provider, "wmodel")
    binding_r = P.Binding("reviewer", "stub", provider, "rmodel")
    monkeypatch.setattr(orch, "_resolve_bindings_capturing",
                        lambda config, args: ({"worker": binding_w, "reviewer": binding_r}, []))
    monkeypatch.setattr(orch, "MCPClient", lambda servers, **kw: mcp)


def _run(orch, args, logger):
    rc = asyncio.run(orch.main_async(args))
    for handler in list(logger.handlers):
        handler.flush()
    return rc


def _log_text(state):
    (log_file,) = state.glob("engine_*.LOG")
    return log_file.read_text()


def _call(name="read_file"):
    return P.Completion(text="", tool_calls=[P.ToolCall("call00001", name, {"path": "x"})])


def _write_stop(state, requester="tester"):
    (state / "STOP").write_text(f"{requester}\n2026-12-19T10:00:00+00:00\n")


# --- V1 --------------------------------------------------------------------------------------

def test_v1_loop_stop_before_second_model_call(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    (state / "context-budget.md").write_text("kept")

    def first():
        _write_stop(state, "webui")
        return _call()

    provider = _Provider([first, P.Completion(text="never")])
    mcp = _MCP()
    _install(orch, monkeypatch, provider, mcp)
    rc = _run(orch, _args(_config(project)), engine_logger)
    assert rc == 4
    assert provider.calls == 1
    stopped = (state / "STOPPED.md").read_text()
    assert "Iteration: 1" in stopped
    assert "Phase: work" in stopped
    assert "Requested by: webui" in stopped
    assert "Stopped: " in stopped
    record = json.loads((state / "run.json").read_text())
    assert record["stopped"] == "requested"
    assert record["rc"] == 4
    assert not (state / "STOP").exists()
    # other state files kept
    assert (state / "iteration.txt").read_text() == "1"
    assert (state / "task.md").exists()
    log_text = _log_text(state)
    assert "engine stopped by request at iteration 1 phase work" in log_text
    assert "engine end rc=4" in log_text


def test_v1_worker_mode_stop_before_first_model_call(orch, project, monkeypatch, engine_logger):
    """The check before a model call is the only one before the first call in worker mode."""
    state = project / "ai" / "state"
    provider = _Provider([P.Completion(text="never")], on_ready=lambda: _write_stop(state))
    _install(orch, monkeypatch, provider, _MCP())
    rc = _run(orch, _args(_config(project), mode="worker"), engine_logger)
    assert rc == 4
    assert provider.calls == 0
    stopped = (state / "STOPPED.md").read_text()
    assert "Phase: work" in stopped and "Iteration: 1" in stopped
    assert json.loads((state / "run.json").read_text())["stopped"] == "requested"
    assert not (state / "STOP").exists()


def test_v1_reviewer_mode_honours_stop(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    provider = _Provider([P.Completion(text="never")], on_ready=lambda: _write_stop(state))
    _install(orch, monkeypatch, provider, _MCP())
    rc = _run(orch, _args(_config(project), mode="reviewer"), engine_logger)
    assert rc == 4
    assert "Phase: review" in (state / "STOPPED.md").read_text()


# --- V2 --------------------------------------------------------------------------------------

def test_v2_stop_during_tool_call_lets_the_call_finish(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    provider = _Provider([_call(), P.Completion(text="never")])
    mcp = _MCP(on_call=lambda: _write_stop(state, "engine-mcp"))
    _install(orch, monkeypatch, provider, mcp)
    rc = _run(orch, _args(_config(project)), engine_logger)
    assert rc == 4
    assert mcp.calls == ["read_file"]
    log_text = _log_text(state)
    assert log_text.index("tool result: file content") < log_text.index("engine stopped by request")
    assert "Requested by: engine-mcp" in (state / "STOPPED.md").read_text()


# --- V3 --------------------------------------------------------------------------------------

def test_v3_stale_stop_removed_and_ignored(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    _write_stop(state)
    old = time.time() - 3600
    os.utime(state / "STOP", (old, old))
    provider = _Provider([P.Completion(text="done")] * 8)
    _install(orch, monkeypatch, provider, _MCP())
    monkeypatch.setattr(orch, "run_loop", _fake_loop)
    rc = _run(orch, _args(_config(project)), engine_logger)
    assert rc == 0
    assert not (state / "STOP").exists()
    assert not (state / "STOPPED.md").exists()
    assert "stale STOP removed" in _log_text(state)
    assert "stopped" not in json.loads((state / "run.json").read_text())


async def _fake_loop(*args, **kwargs):
    return 0


def test_v3_fresh_stop_is_kept(orch, project, monkeypatch, engine_logger):
    """A STOP written after the run started is not stale."""
    state = project / "ai" / "state"
    provider = _Provider([], on_ready=lambda: _write_stop(state))
    _install(orch, monkeypatch, provider, _MCP())
    rc = _run(orch, _args(_config(project)), engine_logger)
    assert rc == 4
    assert "Phase: start" in (state / "STOPPED.md").read_text()
    assert "stale STOP removed" not in _log_text(state)


# --- V4 --------------------------------------------------------------------------------------

def test_v4_reset_removes_stop_and_stopped(orch, project):
    state = project / "ai" / "state"
    _write_stop(state)
    (state / "STOPPED.md").write_text("# STOPPED\n")
    (state / "engine_20261219-100000.LOG").write_text("log")
    assert orch.reset_state(str(state)) == 0
    assert not (state / "STOP").exists()
    assert not (state / "STOPPED.md").exists()
    assert (state / "engine_20261219-100000.LOG").exists()


def test_v4_reset_mode_through_main(orch, project):
    state = project / "ai" / "state"
    _write_stop(state)
    (state / "STOPPED.md").write_text("# STOPPED\n")
    args = _args(_config(project), mode="reset", task=None)
    assert asyncio.run(orch.main_async(args)) == 0
    assert not (state / "STOP").exists()
    assert not (state / "STOPPED.md").exists()


# --- V5 --------------------------------------------------------------------------------------

def test_v5_model_override_lines(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    _install(orch, monkeypatch, _Provider([]), _MCP())
    monkeypatch.setattr(orch, "run_loop", _fake_loop)
    rc = _run(orch, _args(_config(project), worker_model="wm-1", reviewer_model="rm-2"),
              engine_logger)
    assert rc == 0
    text = _log_text(state)
    assert "model override: worker=wm-1" in text
    assert "model override: reviewer=rm-2" in text


def test_v5_no_override_no_line(orch, project, monkeypatch, engine_logger):
    state = project / "ai" / "state"
    _install(orch, monkeypatch, _Provider([]), _MCP())
    monkeypatch.setattr(orch, "run_loop", _fake_loop)
    assert _run(orch, _args(_config(project)), engine_logger) == 0
    assert "model override" not in _log_text(state)


def test_stop_requested_parses_content(orch, tmp_path):
    assert orch.stop_requested(str(tmp_path)) is None
    (tmp_path / "STOP").write_text("")
    assert orch.stop_requested(str(tmp_path))["requester"] == "unknown"
    (tmp_path / "STOP").write_text("webui\n2026-12-19T10:00:00\n")
    assert orch.stop_requested(str(tmp_path))["requester"] == "webui"


# --- change-f7120c1b FR-02: STOP and STOPPED.md are signal files (prompt-f7120c1b S3, S4) ----

@pytest.mark.parametrize("name", ["STOP", "STOPPED.md", "stop", "Stopped.MD"])
@pytest.mark.parametrize("tool, key", [("write_file", "path"), ("delete_file", "path"),
                                       ("move_file", "source"), ("move_file", "destination")])
def test_s3_worker_cannot_write_or_delete_stop_files(project, name, tool, key):
    """S3: a worker write, delete or move naming STOP or STOPPED.md is refused, as for review-result.txt."""
    import scope as S

    state = project / "ai" / "state"
    target = str(state / name)
    other = str(project / "src" / "x.md")
    arguments = ({"source": target, "destination": other} if key == "source"
                 else {"source": other, "destination": target} if key == "destination"
                 else {"path": target})
    protected = S.signal_files(str(state))
    v = S.check(tool, arguments, str(project), None, protected)
    assert v is not None and v.reason == "engine signal file"
    reference = S.check(tool, {"path": str(state / "review-result.txt")} if key == "path" else
                        {"source": str(state / "review-result.txt"), "destination": other},
                        str(project), None, protected)
    assert reference is not None and reference.reason == v.reason


class _DeletingMCP(_MCP):
    """Offers delete_file; a dispatched delete removes the file, so a missed refusal shows."""

    def get_openai_tools(self, readonly=False):
        return [{"type": "function", "function": {"name": "delete_file", "description": "",
                                                  "parameters": {"type": "object"}}}]

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        os.remove(arguments["path"])
        return "deleted"


def test_s4_worker_cannot_delete_operator_stop(orch, project, monkeypatch, engine_logger):
    """S4: the worker's delete of STOP is refused; the run stops at the next check point with rc 4."""
    state = project / "ai" / "state"

    def first():
        _write_stop(state, "operator")
        return P.Completion(text="", tool_calls=[
            P.ToolCall("call00001", "delete_file", {"path": str(state / "STOP")})])

    provider = _Provider([first, P.Completion(text="never")])
    mcp = _DeletingMCP()
    _install(orch, monkeypatch, provider, mcp)
    rc = _run(orch, _args(_config(project)), engine_logger)
    assert rc == 4
    assert mcp.calls == []
    assert provider.calls == 1
    assert "Requested by: operator" in (state / "STOPPED.md").read_text()
    log_text = _log_text(state)
    assert "write rejected tool=delete_file" in log_text and "reason=engine signal file" in log_text
    assert log_text.index("write rejected tool=delete_file") < log_text.index("engine stopped by request")
