"""
engine-mcp server — MCP server for launching and managing the AI-G&O engine.

Ported from the separate ael-mcp repository under change-5bcd46ad and
versioned with the engine. Run it with the engine's Python environment:
the orchestrator is launched with the same interpreter (sys.executable), so
the dependencies pinned in ai/engine/requirements.txt apply to both.

Tools:
    start_engine   — launch orchestrator.py as a detached background process;
                     loop and worker mode accept only a T03 prompt inside
                     ai/workspace/ (change-793992ae)
    engine_status  — report current run state from the configured state directory
    reset_engine   — invoke orchestrator.py --mode reset synchronously
    stop_engine    — request a stop of the live run: writes STOP in the state
                     directory with requester 'engine-mcp'; refused when no
                     run is live (change-4ada53af, FR-02)
    work_status    — read-only stage report of every work item (FR-08-06)

change-4ada53af (FR-02): start_engine, reset_engine and engine_status call
ai/core/src/engine_control.py (start, reset, the task checks), shared with the
web GUI; their output keys are unchanged. start_engine now also refuses a
start while the engine is running.

Transport: stdio (Claude Desktop)
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# change-12dc7ae4: the state folder rule lives in ai/core/src/paths.py
sys.path.insert(1, os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "core", "src")))
import paths  # noqa: E402
import engine_control  # noqa: E402  # change-1577d969: shared read-only status helpers

mcp = FastMCP("engine-mcp")

# Paths relative to project_dir (framework convention)
_ORCHESTRATOR_REL = "ai/engine/src/orchestrator.py"
_CONFIG_REL       = "ai/config.yaml"
# change-3ea20c48: stages.py lives in ai/core/src/; the old path is a fallback
# for projects not propagated since the move.
_STAGES_RELS      = ("ai/core/src/stages.py", "ai/engine/src/stages.py")
_WORKSPACE_REL    = "ai/workspace"
_RUN_RECORD       = "mcp-run.json"
_PROMPT_NAME      = re.compile(r"prompt-[0-9a-f]{8}-.+\.md")  # fullmatch (change-82dbf16a F2-01)
_TRACKED_MODES    = ("loop", "worker")

# change-793992ae (L-02): Popen handles of children started by this server,
# keyed by project root, so a finished child is reaped before the liveness probe.
_PROCS: dict[str, subprocess.Popen] = {}

# change-1577d969: the state files reported by engine_status are
# engine_control.STATE_FILES (ai/core/src/engine_control.py); _STATE_REL removed.


def _validate_project(project_dir: str) -> tuple[Path, Path, Path, Path]:
    """
    Validate project_dir and return resolved paths.
    Raises ValueError with a descriptive message on any failure.
    """
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"project_dir not found: {root}")

    orchestrator = root / _ORCHESTRATOR_REL
    if not orchestrator.is_file():
        raise ValueError(f"orchestrator.py not found: {orchestrator}")

    config = root / _CONFIG_REL
    if not config.is_file():
        raise ValueError(f"config.yaml not found: {config}")

    state_dir = root / _state_dir_from_config(config)
    return root, orchestrator, config, state_dir


def _state_dir_from_config(config: Path) -> str:
    """loop.state_dir from ai/config.yaml, else ai/state (change-793992ae, L-01).

    change-12dc7ae4: delegates to the shared rule in ai/core/src/paths.py.
    """
    return paths.state_dir_rel(config)


def _tracked_task_error(root: Path, task: str) -> str | None:
    """
    None when task is a T03 prompt file inside <root>/ai/workspace/, else the
    reason it is refused. A free-text task would bypass the pre-run check.
    change-4ada53af (FR-02): moved to engine_control.tracked_task_error.
    """
    return engine_control.tracked_task_error(root, task)


def _stages_py(root: Path) -> Path | None:
    """
    change-3ea20c48: the project's stages.py, ai/core/src/ first, then
    ai/engine/src/; None when neither is a file.
    change-4ada53af (FR-02): moved to engine_control.stages_py.
    """
    return engine_control.stages_py(root)


def _task_document_error(root: Path, task: str) -> str | None:
    """
    change-82dbf16a iteration 2 (audit F-02): the task must be an active
    evidence document of the stage before the loop stage.
    change-4ada53af (FR-02): moved to engine_control.task_document_error.
    """
    return engine_control.task_document_error(root, task)


def _read_run_record(state_dir: Path) -> dict:
    path = state_dir / _RUN_RECORD
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            return {}
    return {}


def _pid_alive(pid: int, root: str | None = None) -> bool:
    """
    True while the engine process runs. A finished child is reaped first, so
    it is not reported as alive (change-793992ae, L-02).
    """
    proc = _PROCS.get(root) if root else None
    if proc is not None and proc.pid == pid:
        return proc.poll() is None
    try:
        waited, _ = os.waitpid(pid, os.WNOHANG)
        if waited == pid:
            return False          # our child, now reaped
        return True               # our child, still running
    except ChildProcessError:
        pass                      # not a child of this server (e.g. after a restart)
    except OSError:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


@mcp.tool()
def start_engine(project_dir: str, mode: str, task: str) -> str:
    """
    Launch orchestrator.py as a detached background process.

    change-4ada53af (FR-02): through engine_control.start (the task checks,
    the refusal while running, the detached launch and mcp-run.json).

    Args:
        project_dir: Absolute path to the downstream project root.
        mode:        Execution mode — 'worker', 'reviewer', or 'loop'.
        task:        Task string or absolute path to a prompt file.

    Returns:
        JSON object with run_id, pid, and log_path.
    """
    if mode not in ("worker", "reviewer", "loop"):
        return json.dumps({"error": f"invalid mode '{mode}'; must be worker, reviewer, or loop"})

    try:
        root, _, _, _ = _validate_project(project_dir)
    except ValueError as exc:
        return json.dumps({"error": str(exc)})

    try:
        record, proc = engine_control.start(
            root, mode=mode, task=task, python=sys.executable,
            pid_alive=lambda pid: _pid_alive(pid, str(root)))
    except engine_control.EngineError as exc:
        return json.dumps({"error": str(exc)})
    _PROCS[str(root)] = proc

    return json.dumps({"run_id": record["run_id"], "pid": record["pid"],
                       "log_path": record["log_path"]})


@mcp.tool()
def engine_status(project_dir: str) -> str:
    """
    Report current engine run state for a project.

    Args:
        project_dir: Absolute path to the downstream project root.

    Returns:
        JSON object with run record, pid_alive, state_files, shipped, blocked.
    """
    try:
        root, _, _, state_dir = _validate_project(project_dir)
    except ValueError as exc:
        return json.dumps({"error": str(exc)})

    record = _read_run_record(state_dir)

    pid_alive = False
    if record.get("pid"):
        pid_alive = _pid_alive(record["pid"], str(root))

    # change-1577d969: shared helpers in ai/core/src/engine_control.py; only a
    # regular .complete counts (change-82dbf16a iteration 5, audit F4-01).
    present = engine_control.present_state_files(state_dir)
    shipped = engine_control.shipped(state_dir)
    blocked = engine_control.blocked(state_dir)

    return json.dumps({
        **record,
        "pid_alive":   pid_alive,
        "state_files": present,
        "shipped":     shipped,
        "blocked":     blocked,
    })


@mcp.tool()
def reset_engine(project_dir: str) -> str:
    """
    Invoke orchestrator.py --mode reset synchronously to clear engine state.

    change-4ada53af (FR-02): through engine_control.reset, which also removes
    the run record mcp-run.json on success.

    Args:
        project_dir: Absolute path to the downstream project root.

    Returns:
        JSON object with returncode and output.
    """
    try:
        root, _, _, _ = _validate_project(project_dir)
    except ValueError as exc:
        return json.dumps({"error": str(exc)})

    result = engine_control.reset(root, python=sys.executable)
    return json.dumps({"returncode": result["returncode"], "output": result["output"]})


@mcp.tool()
def stop_engine(project_dir: str) -> str:
    """
    Request a stop of the live engine run (change-4ada53af, FR-02).

    Writes STOP in the state directory with requester 'engine-mcp'; the run
    ends at its next check point with exit code 4 and STOPPED.md.

    Args:
        project_dir: Absolute path to the downstream project root.

    Returns:
        JSON object {requested: true}, or {error} when no run is live.
    """
    try:
        root, _, _, state_dir = _validate_project(project_dir)
    except ValueError as exc:
        return json.dumps({"error": str(exc)})
    record = _read_run_record(state_dir)
    launched_live = isinstance(record.get("pid"), int) and _pid_alive(record["pid"], str(root))
    running = engine_control.engine_state(
        state_dir, pid_alive=lambda pid: _pid_alive(pid, str(root)))["status"] == "running"
    if not (launched_live or running):
        return json.dumps({"error": "no engine run is live"})
    engine_control.request_stop(state_dir, "engine-mcp")
    return json.dumps({"requested": True})


@mcp.tool()
def work_status(project_dir: str) -> str:
    """
    Report the stage of every work item in a project (read-only).

    Runs the project's own ai/core/src/stages.py, or ai/engine/src/stages.py
    in a project not propagated since the move (change-3ea20c48), so the
    project's engine and governance model manifest apply.

    Args:
        project_dir: Absolute path to the downstream project root.

    Returns:
        JSON object: work_items (uuid -> path, documents, approvals,
        current_stage, missing, anomalies) and warnings.
    """
    try:
        root, _, _, _ = _validate_project(project_dir)
    except ValueError as exc:
        return json.dumps({"error": str(exc)})
    stages_py = _stages_py(root)  # change-3ea20c48
    if stages_py is None:
        return json.dumps({"error": f"stages.py not found: {root / _STAGES_RELS[0]}"})
    result = subprocess.run([sys.executable, str(stages_py), "--json"], cwd=str(root),
                            capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        return result.stdout.strip() or json.dumps({"error": result.stderr.strip()})
    return result.stdout.strip()


if __name__ == "__main__":
    mcp.run(transport="stdio")
