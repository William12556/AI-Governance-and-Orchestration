"""
Read-only engine status (design-7d400678 §7.1 v1.3, §13.0, §14.0; change-1577d969).

Shared by engine-mcp and the web GUI. The engine status follows the engine's
run record run.json with the rules of change-b8a6c445 and change-86c958dd;
the Dashboard and Engine screens show the state the former monitor reported
(change-9d647a8e, FR-05). engine-mcp uses
present_state_files, shipped and blocked; its liveness probe with process
handles stays in engine-mcp. Start, stop and reset follow in increment 3.

change-4ada53af (FR-02): start, stop, reset, run history and gate parsing,
shared by engine-mcp and the web GUI (design-7d400678 §7.5, §12.0):

- task_error(project_root, task): the tracked-task and task-document checks
  moved from engine-mcp, with identical messages.
- start(project_root, *, mode, task, worker_model, reviewer_model, python):
  the checks, then the detached launch of orchestrator.py as engine-mcp did
  (same command, cwd, start_new_session, log file mcp-<run8>.log), with
  --worker-model and --reviewer-model when given; writes mcp-run.json and
  returns (record, Popen). Refusals raise EngineError.
- request_stop(state_dir, requester): writes STOP atomically.
- force_stop(state_dir, pid): SIGTERM to the process group, then STOPPED.md
  (if missing) and run.json stopped "forced", rc null, and the stop line at
  the end of the run's log (change-78bead3c FR-07).
- reset(project_root, python): orchestrator.py --mode reset; removes
  mcp-run.json on success.
- engine_state: a valid record that is not live with stopped set gives
  status "stopped" and the key stopped_detail (STOPPED.md text); the key is
  present only then, so the other results keep their keys.
- parse_gates(log_text), runs(project_root), run_log(project_root, run_id).

change-a0ffeb1d (FR-02): live_run(state_dir, pid_alive) is the one answer to
'is a launched run alive': run.json overrides the process of mcp-run.json
once it names the same pid with an end time, so a process that is not
reaped yet never blocks a start or a reset.

Engine log formats read here (orchestrator.py; format
'%(asctime)s %(levelname)s %(message)s', file engine_YYYYmmdd-HHMMSS.LOG):

- start:     'engine start mode=<mode> worker=<provider>:<model>
              reviewer=<provider>:<model> state_dir=<dir>' (the binding line)
- task:      'engine task=<task path or first line of the task text>'
              (change-4ada53af; absent in older logs)
- run type:  'governance model: <name> <version>; recipe set: <set> (...)'
- iteration: 'loop iteration <i>/<n>'
- gate:      'gate=<name> type=<type> result=<RESULT>'
- ship:      'SHIPPED iteration=<i>'
- stop:      'engine stopped by request at iteration <i> phase <phase>', or
              'engine stopped by request (forced)', written by force_stop
- end:       'engine end rc=<n>'

change-9dac8a16 (FR-03; audit-a0ffeb1d F-02): run logs, the state texts and
the context budget are read through plainfiles, so no symbolic link in the
state folder or the archive shows a file outside them.

change-ee853b77 (FR-01; audit-9dac8a16 F-01): so are run.json and
mcp-run.json. With project_root given, engine_state, read_launch_record and
read_budget return no text, task name or percentage of a state folder that is
or passes through a link; the status, the iteration and the exit code are
determined as always, since the refusals during a run depend on them.
read_state_file is the same read for the web GUI.

This module imports no other framework component (ai/core/README.md §2.0),
only the core modules atomic, paths and plainfiles.
"""

from __future__ import annotations

import contextlib
import datetime
import errno
import json
import os
import re
import signal
import stat
import subprocess
import sys
import uuid as _uuid
from pathlib import Path
from typing import Any, Callable

import yaml

import atomic
import paths
import plainfiles  # change-9dac8a16 (FR-03)

# change-1577d969: engine-mcp's list of state files reported by engine_status
STATE_FILES = [
    "task.md",
    "iteration.txt",
    "work-summary.txt",
    "work-complete.txt",
    "review-result.txt",
    "review-feedback.txt",
    ".complete",
    ".timeout",
    "BLOCKED.md",
    "awaiting-approval.md",
    "context-budget.md",
    "mcp-run.json",
    "STOP",        # change-4ada53af (FR-02)
    "STOPPED.md",  # change-4ada53af (FR-02)
]

# change-4ada53af (FR-02): engine Stop files and the engine-mcp/GUI launch record
STOP_FILE = "STOP"
STOPPED_FILE = "STOPPED.md"
LAUNCH_RECORD = "mcp-run.json"
# change-ee853b77 (FR-01): the fields start() writes; the Engine screen gets no other
LAUNCH_FIELDS = ("run_id", "pid", "mode", "task", "started_at", "log_path", "overrides")
STOP_KINDS = ("requested", "forced")  # change-ee853b77 (FR-01): run.json's stopped
ORCHESTRATOR_REL = "ai/engine/src/orchestrator.py"
CONFIG_REL = "ai/config.yaml"
WORKSPACE_REL = "ai/workspace"
# change-3ea20c48: stages.py lives in ai/core/src/; the old path is a fallback
STAGES_RELS = ("ai/core/src/stages.py", "ai/engine/src/stages.py")
PROMPT_NAME = re.compile(r"prompt-[0-9a-f]{8}-.+\.md")  # fullmatch (change-82dbf16a F2-01)
TRACKED_MODES = ("loop", "worker")
MODES = ("worker", "reviewer", "loop")


class EngineError(Exception):
    """change-4ada53af (FR-02): a refused engine action; the message is the reason."""

RUN_RECORD = "run.json"
BUDGET_FILE = "context-budget.md"
NOT_READ = "(not a regular file; not read)"  # change-9dac8a16 (FR-03): shown for a linked state file


def present_state_files(state_dir: str | os.PathLike) -> list[str]:
    """The names of STATE_FILES that exist in state_dir, in list order."""
    folder = Path(state_dir)
    return [f for f in STATE_FILES if (folder / f).exists()]


def shipped(state_dir: str | os.PathLike) -> bool:
    """True when .complete is a regular file, not a symlink (change-82dbf16a F4-01)."""
    marker = Path(state_dir) / ".complete"
    return marker.is_file() and not marker.is_symlink()


def blocked(state_dir: str | os.PathLike) -> bool:
    """True when BLOCKED.md exists."""
    return (Path(state_dir) / "BLOCKED.md").exists()


def pid_alive(pid: int) -> bool:
    """
    True if a process with pid exists (os.kill probe).

    os.kill(pid, 0) sends no signal; it only checks the process exists.
    PermissionError means the process exists under another user. A pid of
    0 or below names a process group, not a process, and a pid outside the
    platform's range raises OverflowError; both are treated as not alive.
    """
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OSError, OverflowError):
        return False
    return True


def linked_folder(project_root: str | os.PathLike | None, folder: str | os.PathLike) -> bool:
    """
    change-ee853b77 (FR-01): folder is or passes through a link below the
    project root. False without project_root and for a folder outside the
    project, which the operator configures.
    """
    return project_root is not None and plainfiles.plain_folder(project_root, folder)[1] == plainfiles.LINKED


def read_state_file(path: str | os.PathLike, project_root: str | os.PathLike | None = None) -> bytes:
    """
    change-9dac8a16 (FR-03): the content of a state file through open_plain.
    The engine replaces these files while it runs; a file replaced by another
    regular file during the open is opened again. NotPlainError for a link and
    for no regular file, and, with project_root, for a file in a linked_folder
    (change-ee853b77, FR-01; checked after the open).
    """
    path = Path(path)
    for attempt in range(5):
        try:
            fd = plainfiles.open_plain(path)
        except plainfiles.NotPlainError:
            if attempt == 4 or path.is_symlink() or not path.is_file():
                raise
            continue
        with os.fdopen(fd, "rb") as fh:
            if linked_folder(project_root, path.parent):
                raise plainfiles.NotPlainError(errno.ELOOP, plainfiles.LINKED, str(path))
            return fh.read()
    raise AssertionError("not reached")


def _read_plain(path: Path) -> str:
    """The text of a state file (read_state_file, change-9dac8a16 FR-03)."""
    return read_state_file(path).decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def _read_text(path: Path) -> str | None:
    """The stripped text of a state file; None without one; NOT_READ for a link (change-9dac8a16, FR-03)."""
    try:
        return _read_plain(path).strip() if path.exists() else None
    except plainfiles.NotPlainError:
        return NOT_READ if path.is_symlink() else None
    except Exception:  # noqa: BLE001
        return None


def _valid_record(state_dir: Path) -> tuple[bool, dict | None]:
    """
    (run.json exists, the record if valid): pid an int (not bool), ended null
    or a string. A link is not valid (change-ee853b77, FR-01).
    """
    path = state_dir / RUN_RECORD
    if not path.exists():
        return False, None
    try:
        data = json.loads(_read_plain(path))
    except Exception:  # noqa: BLE001
        return True, None
    if (isinstance(data, dict)
            and isinstance(data.get("pid"), int) and not isinstance(data.get("pid"), bool)
            and (data.get("ended") is None or isinstance(data.get("ended"), str))):
        return True, data
    return True, None


def engine_state(state_dir: str | os.PathLike,
                 pid_alive: Callable[[int], bool] = pid_alive, *,
                 project_root: str | os.PathLike | None = None) -> dict[str, Any]:
    """
    The engine status of a state folder (rules of change-86c958dd).

    Precedence, first match wins: valid record with ended null and a live pid
    → running; BLOCKED.md → blocked; .complete → ship; valid record otherwise
    → ended; invalid record, or task.md without run.json → unknown; otherwise
    → idle. With a valid record that is not live, BLOCKED.md and .complete
    count only when the marker's mtime is not earlier than the record's
    started time (whole seconds); an older marker gives ended. When started
    is absent or cannot be parsed, the precedence is unchanged.

    Returns status, iteration, task_ref, task_file, rc, blocked_detail and
    has_run_record. pid_alive is injectable for tests.

    change-ee853b77 (FR-01): with project_root, a state folder that is or
    passes through a link gives status, iteration and rc only: its texts are
    NOT_READ, task_file and task_ref None.
    """
    folder = Path(state_dir)
    out: dict[str, Any] = {"status": "idle", "iteration": None, "task_ref": None, "task_file": None,
                           "rc": None, "blocked_detail": None, "has_run_record": False}
    if not folder.is_dir():
        return out
    linked = linked_folder(project_root, folder)

    blocked_content = _read_text(folder / "BLOCKED.md")
    complete_content = _read_text(folder / ".complete")
    task_present = (folder / "task.md").exists()
    record_present, record = _valid_record(folder)
    live = record is not None and record.get("ended") is None and pid_alive(record["pid"])

    # change-1577d969 (change-86c958dd): a marker older than the
    # record's start belongs to an earlier run. started_ts None: no check.
    started_ts: int | None = None
    if record is not None and not live:
        try:
            started_ts = int(datetime.datetime.fromisoformat(record["started"]).timestamp())
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            started_ts = None

    def current(name: str) -> bool:
        if started_ts is None:
            return True
        try:
            return int((folder / name).stat().st_mtime) >= started_ts
        except OSError:
            return True

    # change-4ada53af (FR-02): a stopped run that is not live is "stopped",
    # before blocked and ship
    stopped_set = record is not None and not live and bool(record.get("stopped"))
    if live:
        status = "running"
    elif stopped_set:
        status = "stopped"
    elif blocked_content is not None and current("BLOCKED.md"):
        status = "blocked"
    elif complete_content is not None and current(".complete"):
        status = "ship"
    elif record is not None:
        status = "ended"
    elif record_present or task_present:
        status = "unknown"
    else:
        status = "idle"

    iteration: int | None = None
    iter_txt = _read_text(folder / "iteration.txt")
    if iter_txt:
        try:
            iteration = int(iter_txt)
        except ValueError:
            pass

    task_file = task_ref = rc = None
    if record is not None:
        if isinstance(record.get("task_file"), str):
            task_file = record["task_file"]
        if isinstance(record.get("rc"), int) and not isinstance(record.get("rc"), bool):
            rc = record["rc"]
        task_ref = os.path.basename(task_file) if task_file else "text task"
    if linked:
        task_file = task_ref = None

    def shown(text: str | None) -> str | None:
        return NOT_READ if linked and text else text

    out.update(status=status, iteration=iteration, task_ref=task_ref, task_file=task_file, rc=rc,
               # an earlier run's BLOCKED.md is not shown while ended or running (change-d4f527e7)
               blocked_detail=shown(blocked_content) if status == "blocked" else None,
               has_run_record=record is not None)
    if status == "stopped":  # change-4ada53af (FR-02): key only for a stopped run
        out["stopped_detail"] = shown(_read_text(folder / STOPPED_FILE))
        out["stopped"] = record.get("stopped") if not linked or record.get("stopped") in STOP_KINDS else NOT_READ
    return out


def _percent(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def read_budget(state_dir: str | os.PathLike, *,
                project_root: str | os.PathLike | None = None) -> dict[str, Any]:
    """
    The context budget of context-budget.md.

    No file → present false, status unknown. An unreadable file, or a link
    (change-9dac8a16, FR-03) → unknown; so, with project_root, a file in a
    linked_folder (change-ee853b77, FR-01).
    No initial-load percentage (a static report) → ok without a percentage.
    Otherwise abort when initial ≥ abort, warn when initial ≥ warn, else ok.
    """
    path = Path(state_dir) / BUDGET_FILE
    if not path.exists():
        return {"present": False, "status": "unknown", "initial_pct": None}
    try:
        text = read_state_file(path, project_root).decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return {"present": True, "status": "unknown", "initial_pct": None}

    initial = _percent(r"Estimated tokens at task start:.*?\((\d+(?:\.\d+)?)%", text)
    if initial is None:
        return {"present": True, "status": "ok", "initial_pct": None}
    warn = _percent(r"Warn at:.*?\((\d+(?:\.\d+)?)%\)", text)
    abort = _percent(r"Abort at:.*?\((\d+(?:\.\d+)?)%\)", text)
    if abort is not None and initial >= abort:
        status = "abort"
    elif warn is not None and initial >= warn:
        status = "warn"
    else:
        status = "ok"
    return {"present": True, "status": status, "initial_pct": initial}


# --- change-4ada53af (FR-02): task checks moved from engine-mcp -----------------------------

def stages_py(root: str | os.PathLike) -> Path | None:
    """
    change-3ea20c48: the project's stages.py, ai/core/src/ first, then
    ai/engine/src/ (fallback for projects not propagated since the move);
    None when neither is a file. Moved from engine-mcp (change-4ada53af).
    """
    for rel in STAGES_RELS:
        candidate = Path(root) / rel
        if candidate.is_file():
            return candidate
    return None


def tracked_task_error(root: str | os.PathLike, task: str) -> str | None:
    """
    None when task is a T03 prompt file inside <root>/ai/workspace/, else the
    reason it is refused. A free-text task would bypass the pre-run check.
    Moved from engine-mcp (change-4ada53af), messages unchanged.
    """
    root = Path(root)
    path = Path(task).expanduser()
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    workspace = (root / WORKSPACE_REL).resolve()
    if not path.is_file():
        return f"task must be a T03 prompt file inside {WORKSPACE_REL}/; not found: {task}"
    if workspace not in path.parents:
        return f"task must be a T03 prompt file inside {WORKSPACE_REL}/: {task}"
    if not PROMPT_NAME.fullmatch(path.name):
        return f"task must be named prompt-<uuid>-<name>.md: {path.name}"
    return None


def task_document_error(root: str | os.PathLike, task: str, python: str | None = None) -> str | None:
    """
    change-82dbf16a iteration 2 (audit F-02): the task must be an active
    evidence document of the stage before the loop stage, as the project's own
    stages.py decides (the same rule as the engine's pre-run check). Moved
    from engine-mcp (change-4ada53af), messages unchanged.
    """
    root = Path(root)
    found = stages_py(root)
    if found is None:
        return f"stages.py not found: {root / STAGES_RELS[0]}"
    path = Path(task).expanduser()
    if not path.is_absolute():
        path = root / path
    result = subprocess.run([python or sys.executable, str(found), "--task-check", str(path)],
                            cwd=str(root), capture_output=True, text=True, timeout=60)
    try:
        return json.loads(result.stdout).get("error")
    except (ValueError, AttributeError):
        return f"task check failed: {(result.stderr or result.stdout).strip()[:300]}"


AUDIT_INDEX_FILE = "audit-index.md"  # change-af917615 (FR-07): the orchestrator's audit recipe trigger


def task_error(project_root: str | os.PathLike, task: str, python: str | None = None) -> str | None:
    """change-4ada53af (FR-02): the tracked-task check, then the task-document check."""
    root = Path(project_root).expanduser().resolve()
    return tracked_task_error(root, task) or task_document_error(root, task, python)


# --- change-4ada53af (FR-02): start, stop, reset --------------------------------------------

def _now() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def read_launch_record(state_dir: str | os.PathLike, *,
                       project_root: str | os.PathLike | None = None) -> dict:
    """
    mcp-run.json as a dict; {} when absent or unreadable, for a link and, with
    project_root, in a linked_folder (change-ee853b77, FR-01).
    """
    path = Path(state_dir) / LAUNCH_RECORD
    try:
        data = json.loads(read_state_file(path, project_root))
    except Exception:  # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def live_run(state_dir: str | os.PathLike,
             pid_alive: Callable[[int], bool] = pid_alive) -> int | None:
    """
    change-a0ffeb1d (FR-02): the pid of the live run, else None: run.json's
    while its status is running; else the launch record's (mcp-run.json)
    while that process is alive and run.json does not name the same pid with
    an end time.
    """
    folder = Path(state_dir)
    _, record = _valid_record(folder)
    if record is not None and record.get("ended") is None and pid_alive(record["pid"]):
        return record["pid"]
    launched = read_launch_record(folder).get("pid")
    if not isinstance(launched, int) or isinstance(launched, bool):
        return None
    if record is not None and record["pid"] == launched and record.get("ended") is not None:
        return None
    return launched if pid_alive(launched) else None


def start(project_root: str | os.PathLike, *, mode: str, task: str,
          worker_model: str | None = None, reviewer_model: str | None = None,
          python: str | None = None,
          pid_alive: Callable[[int], bool] = pid_alive,
          audit: bool = False) -> tuple[dict, subprocess.Popen]:
    """
    change-4ada53af (FR-02): start a detached engine run.

    Refused with EngineError when mode is not worker, reviewer or loop; when
    the engine is running (run.json) or the process of mcp-run.json is alive;
    when STOP exists while that process is alive;
    or, in loop and worker mode, when task_error gives a reason. Removes a
    STOP and STOPPED.md left from an earlier run, launches orchestrator.py
    exactly as engine-mcp's start_engine did, writes mcp-run.json and returns
    (record, Popen). record.overrides holds only the overrides given and is
    absent when none is given (engine_status output keys unchanged).

    change-af917615 (FR-07): audit True starts an ad-hoc audit run. The
    task_error check is skipped only when the task file lies in the state
    folder and audit-index.md exists there; otherwise EngineError. All
    other refusals stay.
    """
    if mode not in MODES:
        raise EngineError(f"invalid mode '{mode}'; must be worker, reviewer, or loop")
    root = Path(project_root).expanduser().resolve()
    orchestrator = root / ORCHESTRATOR_REL
    config = root / CONFIG_REL
    state_dir = root / paths.state_dir_rel(config)
    if engine_state(state_dir, pid_alive=pid_alive)["status"] == "running":
        raise EngineError("the engine is running; stop it or wait for the run to end")
    launched_live = live_run(state_dir, pid_alive=pid_alive) is not None  # change-a0ffeb1d (FR-02)
    if launched_live and (state_dir / STOP_FILE).exists():
        raise EngineError("a stop is pending for the current run; wait for it to end")
    if launched_live:
        # the launched process has not written run.json yet, or does not name itself there
        raise EngineError("the engine is running; stop it or wait for the run to end")
    if audit:  # change-af917615 (FR-07)
        task_path = Path(task).expanduser()
        task_path = (task_path if task_path.is_absolute() else root / task_path).resolve()
        if not (task_path.parent == state_dir.resolve() and task_path.is_file()
                and (state_dir / AUDIT_INDEX_FILE).is_file()):
            raise EngineError("audit start needs audit-index.md and a task file in the state folder")
    elif mode in TRACKED_MODES:
        reason = task_error(root, task, python)
        if reason:
            raise EngineError(reason)

    state_dir.mkdir(parents=True, exist_ok=True)
    for name in (STOP_FILE, STOPPED_FILE):
        try:
            (state_dir / name).unlink()
        except FileNotFoundError:
            pass

    run_id = str(_uuid.uuid4())
    log_path = str(state_dir / f"mcp-{run_id[:8]}.log")
    cmd = [python or sys.executable, str(orchestrator), "--config", str(config),
           "--mode", mode, "--task", task]
    overrides: dict[str, str] = {}
    if worker_model:
        cmd += ["--worker-model", worker_model]
        overrides["worker"] = worker_model
    if reviewer_model:
        cmd += ["--reviewer-model", reviewer_model]
        overrides["reviewer"] = reviewer_model
    with open(log_path, "w") as log_fh:
        proc = subprocess.Popen(cmd, cwd=str(root), stdout=log_fh, stderr=log_fh,
                                start_new_session=True)  # detach from the caller's process group
    started_at = datetime.datetime.now().isoformat(timespec="seconds")
    record = dict(zip(LAUNCH_FIELDS, (run_id, proc.pid, mode, task, started_at, log_path, overrides), strict=True))
    if not overrides:
        del record["overrides"]
    # change-ee853b77 (FR-01): a link is replaced, not followed; the pid would be written to its target
    atomic.write_atomic(state_dir / LAUNCH_RECORD, json.dumps(record, indent=2))
    return record, proc


def request_stop(state_dir: str | os.PathLike, requester: str) -> None:
    """change-4ada53af (FR-02): write STOP atomically ('<requester>\\n<iso time>')."""
    folder = Path(state_dir)
    folder.mkdir(parents=True, exist_ok=True)
    atomic.write_atomic(folder / STOP_FILE, f"{requester}\n{_now()}\n")


def _log_forced_stop(folder: Path) -> None:
    """
    change-78bead3c (FR-07): append the line of a forced stop, in the engine's
    log format, to the newest engine log of the state folder, so that runs()
    gives 'stopped' after a reset or a later run too. Nothing is written when
    there is no log, or when the folder or the newest log is a symbolic link;
    no file is created. OSError when the log cannot be written.
    """
    names = [n for n in os.listdir(folder) if _LOG_NAME.match(n)]
    if folder.is_symlink() or not names:
        return
    path = folder / max(names)
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode):
        return
    flags = os.O_RDWR | os.O_APPEND
    for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC"):
        flags |= getattr(os, name, 0)
    with os.fdopen(os.open(path, flags), "r+b", buffering=0) as fh:
        if not os.path.samestat(before, os.fstat(fh.fileno())):
            return  # replaced while it was opened
        cut = b""  # the process may have ended within a line
        if fh.seek(0, os.SEEK_END):
            fh.seek(-1, os.SEEK_END)
            cut = b"" if fh.read(1) == b"\n" else b"\n"
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
        fh.write(cut + f"{stamp} INFO engine stopped by request (forced)\n".encode())


def force_stop(state_dir: str | os.PathLike, pid: int) -> None:
    """
    change-4ada53af (FR-02; design §12.0 fallback): SIGTERM to the process
    group of pid (os.killpg, falling back to os.kill), then STOPPED.md if
    missing (Phase: unknown, forced) and run.json with ended, rc null and
    stopped "forced", replaced atomically, when its pid is this pid.
    change-78bead3c (FR-07): then also the stop line in the run's log; a
    failure to write it changes nothing else.
    """
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            os.kill(pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            pass
    folder = Path(state_dir)
    folder.mkdir(parents=True, exist_ok=True)
    stopped = folder / STOPPED_FILE
    if not stopped.exists():
        request = _read_text(folder / STOP_FILE) or ""
        requester = request.splitlines()[0].strip() if request else ""
        iteration = _read_text(folder / "iteration.txt") or "unknown"
        atomic.write_atomic(stopped, "# STOPPED\n\n"
                                     f"Stopped: {_now()}\n"
                                     f"Iteration: {iteration}\n"
                                     "Phase: unknown\n"
                                     f"Requested by: {requester or 'unknown'}\n"
                                     "Forced: the run did not end after STOP; SIGTERM sent\n")
    _, record = _valid_record(folder)
    if record is not None and record.get("pid") == pid:
        record.update(ended=_now(), rc=None, stopped="forced")
        atomic.write_atomic(folder / RUN_RECORD, json.dumps(record, indent=2) + "\n")
        with contextlib.suppress(OSError):
            _log_forced_stop(folder)


def reset(project_root: str | os.PathLike, python: str | None = None,
          timeout: float | None = None) -> dict:
    """
    change-4ada53af (FR-02): run orchestrator.py --mode reset synchronously,
    as engine-mcp's reset_engine did; mcp-run.json is removed on success.
    Returns {returncode, output}.
    """
    root = Path(project_root).expanduser().resolve()
    config = root / CONFIG_REL
    state_dir = root / paths.state_dir_rel(config)
    cmd = [python or sys.executable, str(root / ORCHESTRATOR_REL), "--config", str(config),
           "--mode", "reset"]
    result = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=timeout)
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0:
        launch = state_dir / LAUNCH_RECORD
        if launch.exists():
            launch.unlink()
    return {"returncode": result.returncode, "output": output}


# --- change-4ada53af (FR-02): run history and gate parsing ----------------------------------

_LOG_LINE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+ [A-Z]+ (.*)$")
_ITERATION = re.compile(r"^loop iteration (\d+)/(\d+)\s*$")
_GATE = re.compile(r"^gate=(\S+) type=(\S+) result=(\S+)\s*$")
_GATE_NAME = re.compile(r"^gate=(\S*)")
GATE_RESULTS = ("PASS", "FAIL", "UNCHECKED", "SKIPPED", "SHIP", "REVISE")
_LOG_NAME = re.compile(r"^engine_(\d{8})-(\d{6})\.LOG$")
_START = re.compile(r"^engine start mode=(\S+) worker=(\S+) reviewer=(\S+)")
_TASK = re.compile(r"^engine task=(.*)$")
_RECIPE = re.compile(r"recipe set: (\S+)")
_END = re.compile(r"^engine end rc=(-?\d+)")


def log_lines(text: str) -> list[str]:
    """
    change-a0ffeb1d (FR-05): the lines of an engine log, split at line feeds
    only (a trailing carriage return removed), so that a line has one number
    in the live log and in the stored run whatever characters it contains.
    """
    lines = text.split("\n")
    if not lines[-1]:
        lines.pop()
    return [line.removesuffix("\r") for line in lines]


def _messages(log_text: str):
    """The message part of each log line that has the engine's line prefix."""
    for line in log_text.splitlines():
        m = _LOG_LINE.match(line)
        if m:
            yield m.group(1)


def parse_gates(log_text: str) -> list[dict]:
    """
    change-4ada53af (FR-02; DP-03): the gate results of an engine log.

    One entry {iteration, gate, type, result} per 'gate=' line, with the
    iteration of the latest 'loop iteration <i>/<n>' line before it (None
    before the first). A gate line that cannot be parsed, or whose result is
    not one of GATE_RESULTS, gives result 'unknown'; it is not dropped.
    """
    rows: list[dict] = []
    iteration: int | None = None
    for msg in _messages(log_text):
        m = _ITERATION.match(msg)
        if m:
            iteration = int(m.group(1))
            continue
        if not msg.startswith("gate="):
            continue
        g = _GATE.match(msg)
        if g and g.group(3) in GATE_RESULTS:
            rows.append({"iteration": iteration, "gate": g.group(1), "type": g.group(2),
                         "result": g.group(3)})
        else:
            name = _GATE_NAME.match(msg).group(1) or "?"
            rows.append({"iteration": iteration, "gate": name,
                         "type": g.group(2) if g else None, "result": "unknown"})
    return rows


def _archive_dir(root: Path) -> Path | None:
    try:
        data = yaml.safe_load((root / CONFIG_REL).read_text()) or {}
        rel = (data.get("loop") or {}).get("log_archive_dir")
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(rel, str) or not rel.strip():
        return None
    path = Path(rel)
    return path if path.is_absolute() else root / path


def _log_files(root: Path) -> dict[str, Path]:
    """
    Engine logs by file name: the state folder's copy wins over the archive's.
    change-9dac8a16 (FR-03): a folder that is or passes through a link, or
    lies outside the project, and an entry that is a link give nothing.
    """
    found: dict[str, Path] = {}
    for configured in (_archive_dir(root), paths.state_dir(root)):
        folder = plainfiles.plain_folder(root, configured)[0] if configured is not None else None
        if folder is None or not folder.is_dir():
            continue
        for path in folder.iterdir():
            if _LOG_NAME.match(path.name) and path.is_file() and not path.is_symlink():
                found[path.name] = path
    return found


def _read_log(root: Path, path: Path) -> bytes:
    """The bytes of a listed log (change-9dac8a16, FR-03). NotPlainError when a link stands there now."""
    with os.fdopen(plainfiles.open_below(root, path), "rb") as fh:
        return fh.read()


def _model(binding: str) -> str:
    """'<provider>:<model>' → '<model>'."""
    return binding.split(":", 1)[1] if ":" in binding else binding


def _summarise(root: Path, path: Path, live: bool, stopped: str | None) -> dict:
    m = _LOG_NAME.match(path.name)
    started = datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").isoformat()
    try:
        text = _read_log(root, path).decode("utf-8", errors="replace")
    except OSError:  # replaced meanwhile too (change-9dac8a16, FR-03)
        text = ""
    mode = task = run_type = None
    models = None
    iterations = 0
    shipped_line = stopped_line = blocked_line = False
    end_rc: int | None = None
    for msg in _messages(text):
        if mode is None and (s := _START.match(msg)):
            mode = s.group(1)
            models = {"worker": _model(s.group(2)), "reviewer": _model(s.group(3))}
        elif task is None and (t := _TASK.match(msg)):
            task = t.group(1).strip() or None
            if task == "-":
                task = None
        elif run_type is None and msg.startswith("governance model:") and (r := _RECIPE.search(msg)):
            run_type = r.group(1)
        elif i := _ITERATION.match(msg):
            iterations = max(iterations, int(i.group(1)))
        elif msg.startswith("SHIPPED iteration="):
            shipped_line = True
        elif msg.startswith("engine stopped by request"):
            stopped_line = True
        elif msg.startswith("BLOCKED"):
            blocked_line = True
        elif e := _END.match(msg):
            end_rc = int(e.group(1))
    if live:
        outcome = "running"
    elif stopped_line or stopped or end_rc == 4:
        outcome = "stopped"
    elif end_rc == 0 and shipped_line:
        outcome = "SHIPPED"
    elif end_rc is not None and end_rc != 0 and blocked_line:
        outcome = "BLOCKED"
    else:
        outcome = f"rc={end_rc if end_rc is not None else 'null'}"
    return {"id": path.stem, "started": started, "mode": mode, "run_type": run_type, "task": task,
            "iterations": iterations, "outcome": outcome, "models": models, "log": str(path)}


def runs(project_root: str | os.PathLike,
         pid_alive: Callable[[int], bool] = pid_alive) -> list[dict]:
    """
    change-4ada53af (FR-02): the engine runs, newest first.

    One entry per engine log (engine_*.LOG in the state folder and in
    loop.log_archive_dir, deduplicated by file name), with id (file stem),
    started (from the name's timestamp), mode, run_type and task (from the
    log's start lines, else None), iterations (highest loop iteration),
    outcome (SHIPPED, BLOCKED, stopped, rc=<n> — rc=null without an end
    line — or running for the newest log of the state folder while a run is
    live), models ({worker, reviewer} from the start line, else None) and
    log (path).
    """
    root = Path(project_root).expanduser().resolve()
    state_dir = paths.state_dir(root)
    state = engine_state(state_dir, pid_alive=pid_alive)
    state_dir = plainfiles.plain_folder(root, state_dir)[0]  # as _log_files names it (change-9dac8a16, FR-03)
    files = _log_files(root)
    names = sorted(files, reverse=True)
    current = next((n for n in names if files[n].parent == state_dir), None)
    out = []
    for name in names:
        is_current = name == current
        live = is_current and state["status"] == "running"
        stopped = state.get("stopped") if is_current and state["status"] == "stopped" else None
        out.append(_summarise(root, files[name], live, stopped))
    return out


def run_log(project_root: str | os.PathLike, run_id: str, tail: int | None = None) -> str:
    """
    change-4ada53af (FR-02): the text of one engine log listed by runs()
    (its last tail lines when tail is given). An id not listed, or a log
    replaced or removed meanwhile (change-9dac8a16, FR-03): KeyError.
    """
    root = Path(project_root).expanduser().resolve()
    files = _log_files(root)
    path = files.get(f"{run_id}.LOG")
    if path is None or not _LOG_NAME.match(path.name):
        raise KeyError(run_id)
    # change-a0ffeb1d (FR-05): read_text would turn a lone carriage return into a line end
    try:
        data = _read_log(root, path)
    except (plainfiles.NotPlainError, FileNotFoundError):  # change-9dac8a16 (FR-03)
        raise KeyError(run_id) from None
    text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if tail is not None:
        lines = log_lines(text)
        text = "\n".join(lines[-tail:]) + ("\n" if lines else "") if tail > 0 else ""
    return text
