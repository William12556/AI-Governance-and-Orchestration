"""
Test runner service of the web GUI (design-7d400678 §6.0, §7.8, §9.2;
requirements FR-15-04 to FR-15-08; change-c33c9452 FR-01, FR-02).

Test targets (FR-01) come from webui.test_targets in ai/config.yaml. A
target entry has name (non-empty, unique), location (optional text, shown
only), prepare, run and collect (strings; run required), levels (non-empty
list of strings) and timeout_seconds (optional positive integer, default
DEFAULT_TIMEOUT). An entry breaking these rules is listed in errors as
'<name or index>: <field>: <reason>' and not offered. With the key absent or
empty, the built-in target BUILTIN applies. A configured list replaces it.

A test run (FR-02) uses one target, one level and a targets list. Its
commands are taken from the target only, never from the browser:
{python} is webui.python (a leading ~/ expanded), else the GUI's interpreter
(the rule of approvals.run_approve); {targets} is the targets list, each
entry shlex.quote'd and joined by spaces; the whole command is then split
with shlex.split and run without a shell, in the project root, in its own
process group, stdout and stderr merged. Order prepare, run, collect; an
empty command is skipped. prepare failing ends the run with error; run
failing gives fail but collect still runs; collect failing after a pass
gives error. The timeout applies per command; a command that times out or
cannot start gives error with the reason in the record's message (after
run, collect still runs). Output lines are published
as tests.output {run, lines} at most every PUBLISH_INTERVAL s; the last
event also carries ended: true and the status.

Only one test run at a time per GUI process, and none while the engine
runs (engine_control.live_run). cancel() sends SIGTERM to the process
group, SIGKILL after KILL_GRACE s; the status is cancelled.

The record <state_dir>/tests/<run-id>.json (run-id 't-' plus 8 hex) is
written atomically at the start (ended null) and at the end. A record whose
ended is null and which is not the active run is listed with status
'interrupted' (the GUI stopped during the run). The engine's reset removes
listed state files only, so the tests/ folder stays.

No model call (NFR-06); nothing here is offered to the planner.

change-6a770fc6 (remediation of audit-c33c9452 F-01, F-03): command output
is read in chunks of READ_CHUNK bytes through an incremental UTF-8 decoder
and split into lines by the runner at '\\n', '\\r' or '\\r\\n' (FR-01). A
line longer than MAX_LINE characters is published and recorded cut to
MAX_LINE characters plus CUT_MARK; the rest of that line is dropped, so the
pending text never exceeds MAX_LINE plus one chunk. Any exception in a
command or the run other than cancellation ends the current process group
and gives status error with the message '<step>: <ExceptionType>: <first
line>'; the remaining steps are not run. A run starts with status running
and becomes pass only when every step completed with exit 0. A targets
entry starting with '@' is refused like one starting with '-' (FR-03).

change-a0ffeb1d (FR-05): pending lines are also published by a timer every
PUBLISH_INTERVAL s, so the last line before a quiet time does not wait. The
first record is written before the run is active; when that fails, the
runner stays free and the start answers 500 with the reason. The runner
keeps the last OUTPUT_KEEP lines only; counts follow every line. A targets
entry may name a test inside a file: '<path>::<name>'.

change-9dac8a16 (FR-07; audit-a0ffeb1d F-03): a launched engine run
counts from its launch record on (engine_running). The routes start a run
with start_locked(), which holds writer.LOCK from the check of the engine
until the run is active, as an engine start does, so never both start.
"""

from __future__ import annotations

import asyncio
import codecs
import collections
import contextlib
import datetime
import json
import os
import re
import secrets
import shlex
import signal
import sys
import threading
import time
import unicodedata
import weakref
from pathlib import Path
from typing import Any, Callable

import yaml

import engine_control
import paths
from atomic import write_atomic

CONFIG_REL = "ai/config.yaml"
RUNS_DIR = "tests"
STEPS = ("prepare", "run", "collect")
DEFAULT_TIMEOUT = 3600
PUBLISH_INTERVAL = 0.2
KILL_GRACE = 5.0
LOCK_POLL = 0.1  # change-9dac8a16 (FR-07): how often a waiting start looks whether its request is gone
OUTPUT_KEEP = 2000
READ_CHUNK = 65536  # change-6a770fc6 FR-01
MAX_LINE = 8192
CUT_MARK = " [line cut]"
TARGETED, INTEGRATION, FULL = "targeted", "integration", "full suite"
INTEGRATION_DIR = "tests/integration"
BUILTIN = {"name": "local", "location": "", "prepare": "", "run": "{python} -m pytest -q {targets}",
           "collect": "", "levels": [TARGETED, INTEGRATION, FULL], "timeout_seconds": DEFAULT_TIMEOUT}
_RUN_ID = re.compile(r"^t-[0-9a-f]{8}$")
_COUNT = re.compile(r"(\d+) (passed|failed|errors?|skipped)\b")
_EOL = re.compile(r"\r\n|\r|\n")


class TestRunError(Exception):
    """A refused test run (change-c33c9452 FR-02): HTTP status, message and the field at fault."""

    __test__ = False  # not a pytest class

    def __init__(self, message: str, status: int = 409, field: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.field = field


# --- configuration (FR-01) ---

def read_config(project_root: str | Path) -> dict[str, Any]:
    """ai/config.yaml as a mapping; {} when missing or not readable."""
    try:
        data = yaml.safe_load((Path(project_root) / CONFIG_REL).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - a missing or broken file means defaults
        return {}
    return data if isinstance(data, dict) else {}


def webui_config(project_root: str | Path) -> dict[str, Any]:
    """The webui: block of ai/config.yaml; {} when absent or not a mapping."""
    webui = read_config(project_root).get("webui")
    return webui if isinstance(webui, dict) else {}


def python(project_root: str | Path) -> str:
    """webui.python (a leading ~/ expanded), else the GUI's interpreter (change-c33c9452 FR-02)."""
    value = webui_config(project_root).get("python")
    if isinstance(value, str) and value.strip():
        value = value.strip()
        return os.path.expanduser(value) if value.startswith("~/") else value
    return sys.executable


def check_target(entry: Any) -> tuple[dict[str, Any] | None, list[tuple[str, str]]]:
    """
    (the normalised target or None, [(field, reason)]) for one configured
    entry (FR-01); public for services/settings.py (change-3da86f31 FR-02).
    """
    if not isinstance(entry, dict):
        return None, [("entry", "must be a mapping")]
    problems: list[tuple[str, str]] = []
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(("name", "must be a non-empty string"))
    location = entry.get("location")
    if location is not None and not isinstance(location, str):
        problems.append(("location", "must be a string"))
    for step in STEPS:
        value = entry.get(step)
        if step == "run":
            if not isinstance(value, str) or not value.strip():
                problems.append(("run", "required: a non-empty command"))
        elif value is not None and not isinstance(value, str):
            problems.append((step, "must be a string"))
    for step in STEPS:
        value = entry.get(step)
        if isinstance(value, str) and value.strip():
            try:
                shlex.split(value)
            except ValueError as e:
                problems.append((step, f"cannot be split: {e}"))
    levels = entry.get("levels")
    if (not isinstance(levels, list) or not levels
            or not all(isinstance(lv, str) and lv.strip() for lv in levels)):
        problems.append(("levels", "must be a non-empty list of strings"))
    timeout = entry.get("timeout_seconds")
    if timeout is not None and (not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0):
        problems.append(("timeout_seconds", "must be a positive integer"))
    if problems:
        return None, problems
    return {"name": name.strip(), "location": location or "",
            "prepare": entry.get("prepare") or "", "run": entry["run"],
            "collect": entry.get("collect") or "", "levels": [lv.strip() for lv in levels],
            "timeout_seconds": timeout or DEFAULT_TIMEOUT}, []


def targets(project_root: str | Path) -> dict[str, Any]:
    """
    {targets, errors, builtin} (change-c33c9452 FR-01). Absent or empty
    webui.test_targets: the built-in target and builtin True. A configured
    list replaces it; invalid entries are only listed in errors.
    """
    configured = webui_config(project_root).get("test_targets")
    if configured is None or configured == [] or configured == "":
        return {"targets": [dict(BUILTIN, levels=list(BUILTIN["levels"]))], "errors": [], "builtin": True}
    if not isinstance(configured, list):
        return {"targets": [], "errors": ["webui.test_targets: must be a list"], "builtin": False}
    found: list[dict[str, Any]] = []
    errors: list[str] = []
    for index, entry in enumerate(configured):
        target, problems = check_target(entry)
        label = (entry.get("name") if isinstance(entry, dict) and isinstance(entry.get("name"), str)
                 and entry.get("name").strip() else str(index))
        if target is not None and any(t["name"] == target["name"] for t in found):
            problems = [("name", "used by an earlier target")]
            target = None
        errors.extend(f"{label}: {field}: {reason}" for field, reason in problems)
        if target is not None:
            found.append(target)
    return {"targets": found, "errors": errors, "builtin": False}


def find_target(project_root: str | Path, name: str) -> dict[str, Any] | None:
    """The valid target with this name, or None."""
    return next((t for t in targets(project_root)["targets"] if t["name"] == name), None)


# --- commands (FR-02) ---

def substitute(template: str, python_path: str, target_list: list[str]) -> list[str]:
    """
    One command as an argument list (change-c33c9452 FR-02): {python} and
    {targets} (each target shlex.quote'd, joined by spaces) replaced in the
    text, then shlex.split. An empty template gives [].
    """
    if not template or not template.strip():
        return []
    text = template.replace("{python}", shlex.quote(python_path))
    text = text.replace("{targets}", " ".join(shlex.quote(t) for t in target_list))
    return shlex.split(text)


def commands(target: dict[str, Any], python_path: str, target_list: list[str]) -> dict[str, list[str]]:
    """{prepare, run, collect}: the argument lists of the target's commands."""
    return {step: substitute(target.get(step) or "", python_path, target_list) for step in STEPS}


def validate_targets(project_root: str | Path, value: Any) -> list[str]:
    """
    The targets list of a run (change-c33c9452 FR-02): relative paths inside
    the project that exist, with no '..' segment and no leading '-' or
    '@' (change-6a770fc6 FR-03: pytest reads arguments from an '@' file).
    '<path>::<name>' (change-a0ffeb1d FR-05): the part before the first '::'
    follows these rules and is a file; the rest is not empty and has no
    control character.
    Raises TestRunError(400, field targets) otherwise.
    """
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(t, str) for t in value):
        raise TestRunError("targets: must be a list of paths", 400, "targets")
    root = Path(project_root).resolve()
    out: list[str] = []
    for raw in value:
        t = raw.strip()
        if not t:
            continue
        if t.startswith("-"):
            raise TestRunError(f"targets: {t}: must not start with '-'", 400, "targets")
        if t.startswith("@"):  # change-6a770fc6 FR-03
            raise TestRunError(f"targets: {t}: must not start with @", 400, "targets")
        if os.path.isabs(t) or t.startswith("~"):
            raise TestRunError(f"targets: {t}: must be a path relative to the project", 400, "targets")
        if ".." in re.split(r"[\\/]", t):
            raise TestRunError(f"targets: {t}: must not contain '..'", 400, "targets")
        name, node, test = t.partition("::")  # change-a0ffeb1d (FR-05)
        if node and (not test or any(unicodedata.category(c) == "Cc" for c in test)):
            raise TestRunError(f"targets: {t!r}: '::' must be followed by a test name without control characters",
                               400, "targets")
        full = (root / name).resolve()
        if full != root and root not in full.parents:
            raise TestRunError(f"targets: {t}: outside the project", 400, "targets")
        if not full.exists():
            raise TestRunError(f"targets: {t}: not found", 400, "targets")
        if node and not full.is_file():
            raise TestRunError(f"targets: {t}: '::' needs a file before it", 400, "targets")
        out.append(t)
    return out


# --- output and records ---

def cut(line: str) -> str:
    """A line cut to MAX_LINE characters plus CUT_MARK when longer (change-6a770fc6 FR-01)."""
    return line if len(line) <= MAX_LINE else line[:MAX_LINE] + CUT_MARK


class LineSplitter:
    """
    Splits decoded output text into lines at '\\n', '\\r' or '\\r\\n'
    (change-6a770fc6 FR-01). The pending partial line is kept between
    feeds; when it grows beyond MAX_LINE it is given out cut and the rest
    of that line is dropped up to the next line end.
    """

    def __init__(self) -> None:
        self.pending = ""
        self._cr = False  # the last text ended with CR: a leading LF ends no new line
        self._dropping = False

    def feed(self, text: str) -> list[str]:
        """The complete lines in text, each cut to MAX_LINE."""
        if self._cr and text.startswith("\n"):
            text = text[1:]
            self._cr = False
        if not text:
            return []
        self._cr = text.endswith("\r")
        parts = _EOL.split(text)
        out: list[str] = []
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            if self._dropping:
                if not last:
                    self._dropping = False  # the cut line ends here
                continue
            self.pending += part
            if not last:
                out.append(cut(self.pending))
                self.pending = ""
            elif len(self.pending) > MAX_LINE:
                out.append(cut(self.pending))
                self.pending = ""
                self._dropping = True
        return out

    def end(self) -> list[str]:
        """The pending text as a final line, if any."""
        rest, self.pending = self.pending, ""
        return [cut(rest)] if rest and not self._dropping else []


def _problem(step: str, error: BaseException) -> str:
    """'<step>: <ExceptionType>: <first line of the message>' (change-6a770fc6 FR-01)."""
    first = (str(error).splitlines() or [""])[0]
    return f"{step}: {type(error).__name__}: {first}"


def parse_counts(lines: list[str]) -> dict[str, int] | None:
    """{passed, failed, errors, skipped} from the last pytest summary line, else None (FR-02)."""
    for line in reversed(lines):
        found = _COUNT.findall(line)
        if not found:
            continue
        counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
        for number, word in found:
            key = "errors" if word.startswith("error") else word
            counts[key] += int(number)
        return counts
    return None


def runs_dir(project_root: str | Path) -> Path:
    """<state_dir>/tests (change-c33c9452 FR-02)."""
    return paths.state_dir(project_root) / RUNS_DIR


def _now() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")  # orders runs of one second


def _write_record(project_root: str | Path, record: dict[str, Any]) -> None:
    folder = runs_dir(project_root)
    folder.mkdir(parents=True, exist_ok=True)
    write_atomic(folder / f"{record['id']}.json", json.dumps(record, indent=1))


def _shown(record: dict[str, Any], active_id: str | None) -> dict[str, Any]:
    """A record as listed: status 'interrupted' when ended is null and it is not the active run (FR-02)."""
    if record.get("ended") is None and record.get("id") != active_id:
        record = dict(record, status="interrupted")
    return record


def read_run(project_root: str | Path, run_id: str, active_id: str | None = None) -> dict[str, Any] | None:
    """
    One run record, or None for an unknown or malformed id. A record that is a
    link, or in a folder that is or passes through one, is none
    (change-ee853b77, FR-07).
    """
    if not isinstance(run_id, str) or not _RUN_ID.match(run_id):
        return None
    try:
        record = json.loads(engine_control.read_state_file(runs_dir(project_root) / f"{run_id}.json", project_root))
    except (OSError, ValueError):
        return None
    return _shown(record, active_id) if isinstance(record, dict) else None


def runs(project_root: str | Path, uuid: str | None = None, active_id: str | None = None,
         with_output: bool = False) -> list[dict[str, Any]]:
    """
    Run records, newest first; uuid given: only that work item's runs. The
    output lines are left out unless with_output (change-c33c9452 FR-02).
    """
    folder = runs_dir(project_root)
    out: list[dict[str, Any]] = []
    try:
        names = [n for n in os.listdir(folder) if n.endswith(".json") and _RUN_ID.match(n[:-5])]
    except OSError:
        return []
    for name in names:
        record = read_run(project_root, name[:-5], active_id)
        if record is None or (uuid is not None and record.get("uuid") != uuid):
            continue
        if not with_output:
            record = {k: v for k, v in record.items() if k != "output"}
        out.append(record)
    out.sort(key=lambda r: (str(r.get("started") or ""), str(r.get("id"))), reverse=True)
    return out


# --- prefilled targets (FR-02 per level) ---

def _deliverable_tests(view: dict[str, Any]) -> list[str]:
    """The paths under tests/ in a prompt view's deliverable files (comma-separated entries split)."""
    group = next((g for g in view.get("groups") or [] if g.get("name") == "deliverable"), None)
    files = (group or {}).get("value")
    files = files.get("files") if isinstance(files, dict) else None
    out: list[str] = []
    for entry in files if isinstance(files, list) else []:
        path = entry.get("path") if isinstance(entry, dict) else entry
        if not isinstance(path, str):
            continue
        for part in path.split(","):
            part = part.strip()
            if part.startswith("tests/") and part not in out:
                out.append(part)
    return out


def targeted_paths(project_root: str | Path, manifest: Any, uuid: str | None,
                   listed: list[dict[str, Any]] | None = None) -> list[str]:
    """The tests/ paths of the item's active prompt document (documents service), else []."""
    from services import documents  # local: documents imports nothing from here
    if not uuid:
        return []
    entries = documents.list_documents(project_root, manifest) if listed is None else listed
    for doc in entries:
        if doc["kind"] == "prompt" and doc["uuid"] == uuid and not doc["closed"]:
            view = documents.view(project_root, manifest, doc["path"], entries)
            if view is not None:
                return _deliverable_tests(view)
    return []


def prefill(project_root: str | Path, manifest: Any, uuid: str | None, level: str,
            listed: list[dict[str, Any]] | None = None) -> list[str]:
    """
    Targets prefilled for a level (change-c33c9452 FR-02): targeted -> the
    prompt's tests/ paths; integration -> tests/integration when it exists;
    any other level -> [].
    """
    if level == TARGETED:
        return targeted_paths(project_root, manifest, uuid, listed)
    if level == INTEGRATION:
        return [INTEGRATION_DIR] if (Path(project_root) / INTEGRATION_DIR).is_dir() else []
    return []


def _active_doc(listed: list[dict[str, Any]], kind: str, uuid: str) -> dict[str, Any] | None:
    return next((d for d in listed if d["kind"] == kind and d["uuid"] == uuid and not d["closed"]), None)


def steps(project_root: str | Path, manifest: Any, uuid: str | None,
          item_runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    The five testing steps of a work item (change-c33c9452 FR-03), each
    {id, label, done, detail}: plan (an active T04 document), code (the
    targeted paths exist), run (a run exists; detail: the latest status),
    result (an active T05 document), outcome (the latest run passed and the
    result exists). item_runs: the item's runs, newest first.
    """
    from services import documents
    if not uuid:
        return []
    listed = documents.list_documents(project_root, manifest)
    plan = _active_doc(listed, "test", uuid)
    result = _active_doc(listed, "result", uuid)
    code = targeted_paths(project_root, manifest, uuid, listed)
    code_ok = bool(code) and all((Path(project_root) / p).exists() for p in code)
    latest = item_runs[0] if item_runs else None
    return [
        {"id": "plan", "label": "Test plan (T04)", "done": plan is not None,
         "detail": plan["path"] if plan else None},
        {"id": "code", "label": "Test code", "done": code_ok, "detail": ", ".join(code) or None},
        {"id": "run", "label": "Run", "done": latest is not None,
         "detail": latest["status"] if latest else None},
        {"id": "result", "label": "Result (T05)", "done": result is not None,
         "detail": result["path"] if result else None},
        {"id": "outcome", "label": "Outcome",
         "done": bool(latest and latest.get("status") == "pass" and result is not None),
         "detail": latest["status"] if latest and result is not None else None},
    ]


# --- the runner (FR-02) ---

def engine_running(project_root: str | Path) -> bool:
    """
    True while an engine run is live, a launched one before its first
    run.json too (engine_control.live_run; change-9dac8a16, FR-07). The
    status 'running' is one of live_run's two cases; it is asked first, as
    engine_control.start does.
    """
    state_dir = paths.state_dir(project_root)
    return (engine_control.engine_state(state_dir).get("status") == "running"
            or engine_control.live_run(state_dir) is not None)


class Runner:
    """
    The one test run of a GUI process (change-c33c9452 FR-02). start()
    validates and starts a run as a task, start_locked() does so under
    writer.LOCK (change-9dac8a16, FR-07); cancel() ends it.
    """

    def __init__(self, project_root: str | Path, publish: Callable[[str, Any], None]) -> None:
        self.project_root = Path(project_root)
        self.publish = publish
        self.record: dict[str, Any] | None = None
        self.output: collections.deque[str] = collections.deque(maxlen=OUTPUT_KEEP)  # change-a0ffeb1d (FR-05)
        self.counts: dict[str, int] | None = None
        self.task: asyncio.Task | None = None
        self._starting: asyncio.Future | None = None  # change-9dac8a16 (FR-07): of start_locked
        self._proc: asyncio.subprocess.Process | None = None
        self._cancelled = False
        self._pending: list[str] = []
        self._last_publish = 0.0

    @property
    def busy(self) -> bool:
        """True while a run is active; safe in any thread (change-9dac8a16, FR-07)."""
        record = self.record
        return record is not None and record.get("ended") is None

    @property
    def active(self) -> dict[str, Any] | None:
        """The running record with its output so far, or None."""
        if self.record is None or self.record.get("ended") is not None:
            return None
        return dict(self.record, output=list(self.output))

    def active_id(self) -> str | None:
        active = self.active
        return active["id"] if active else None

    def check(self, target_name: Any, level: Any = None, *, step: str | None = None) -> dict[str, Any]:
        """The target, or TestRunError: a run is active, the engine runs, unknown target or level."""
        if self.busy:
            raise TestRunError("a test run is in progress")
        if engine_running(self.project_root):
            raise TestRunError("an engine run is in progress; test runs wait until it ends")
        target = find_target(self.project_root, target_name) if isinstance(target_name, str) else None
        if target is None:
            raise TestRunError(f"unknown test target: {target_name}", 409, "target")
        if step is None and level not in target["levels"]:
            raise TestRunError(f"unknown level for {target['name']}: {level}", 409, "level")
        if step is not None and not (target.get(step) or "").strip():
            raise TestRunError(f"test target {target['name']} has no {step} command", 409, "target")
        return target

    def start(self, uuid: str | None, target_name: Any, level: Any, target_list: Any,
              *, only: str | None = None) -> dict[str, Any]:
        """
        Validate and start a run; returns the record (status running).
        only='collect' runs the target's collect command alone (Logs, FR-05).
        """
        started = self._activate(uuid, target_name, level, target_list, only)
        self.task = asyncio.create_task(self._run(*started))
        return dict(started[0])

    async def start_locked(self, uuid: str | None, target_name: Any, level: Any, target_list: Any,
                           *, only: str | None = None) -> dict[str, Any]:
        """
        change-9dac8a16 (FR-07): start() with writer.LOCK held from the check
        of the engine until the run is active. The lock is taken in a worker
        thread, so the event loop goes on while it is held elsewhere. When the
        caller is cancelled while it waits, no run starts and the lock is not
        kept; a run that is active already goes on.
        """
        from services import writer  # imported on use: writer imports the chat package
        abandoned = threading.Event()

        def activate() -> tuple | None:
            while not writer.LOCK.acquire(timeout=LOCK_POLL):
                if abandoned.is_set():
                    return None
            try:
                return None if abandoned.is_set() else self._activate(uuid, target_name, level, target_list, only)
            finally:
                writer.LOCK.release()

        def begin(job: asyncio.Future) -> None:
            if not job.cancelled() and job.exception() is None and job.result() is not None:
                self.task = asyncio.create_task(self._run(*job.result()))

        job = self._starting = asyncio.ensure_future(asyncio.to_thread(activate))
        job.add_done_callback(begin)  # before the caller goes on, and also when it was cancelled
        try:
            started = await asyncio.shield(job)
        except asyncio.CancelledError:
            abandoned.set()
            raise
        return dict(started[0])

    def _activate(self, uuid: Any, target_name: Any, level: Any, target_list: Any,
                  only: str | None) -> tuple[dict[str, Any], list[str], float]:
        """The part of a start that needs no event loop: the arguments of _run; the run is active then."""
        target = self.check(target_name, level, step=only)
        checked = validate_targets(self.project_root, target_list)
        py = python(self.project_root)
        argv = commands(target, py, checked)
        steps = [only] if only else list(STEPS)
        record = {"id": "t-" + secrets.token_hex(4), "uuid": uuid if isinstance(uuid, str) and uuid else None,
                  "target": target["name"], "level": level if only is None else None,
                  "targets": checked, "commands": {s: argv[s] for s in steps if argv[s]},
                  "started": _now(), "ended": None, "status": "running", "exit_codes": {},
                  "counts": None, "message": None, "output": []}
        if only:
            record["kind"] = only
        try:  # change-a0ffeb1d (FR-05): before the run is active, so a failure leaves the runner free
            _write_record(self.project_root, record)
        except OSError as e:
            raise TestRunError(f"the record of the test run cannot be written: {e.strerror or e}", 500) from e
        self.task, self._pending, self._cancelled, self.counts = None, [], False, None
        self.output = collections.deque(maxlen=OUTPUT_KEEP)
        self.record = record
        return record, steps, target["timeout_seconds"]

    async def run(self, uuid: str | None, target_name: Any, level: Any, target_list: Any,
                  *, only: str | None = None) -> dict[str, Any]:
        """start() and wait for the end; returns the final record."""
        self.start(uuid, target_name, level, target_list, only=only)
        assert self.task is not None
        return await self.task

    async def cancel(self) -> dict[str, Any] | None:
        """End the active run's process group (SIGTERM, SIGKILL after KILL_GRACE s); None when idle."""
        if not self.busy:
            return None
        self._cancelled = True
        if self.task is None and self._starting is not None:  # change-9dac8a16 (FR-07): active, its task not made yet
            await asyncio.wait([self._starting])
        if self.task is None:
            return None
        await self._terminate()
        return await self.task

    async def _terminate(self) -> None:
        proc = self._proc
        if proc is None or proc.returncode is not None:
            return
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            await asyncio.wait_for(proc.wait(), KILL_GRACE)
        except asyncio.TimeoutError:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(proc.pid, signal.SIGKILL)
            await proc.wait()

    def _line(self, record: dict[str, Any], line: str) -> None:
        self.output.append(line)
        self.counts = parse_counts([line]) or self.counts  # change-a0ffeb1d (FR-05): the last summary line
        self._pending.append(line)
        now = time.monotonic()
        if now - self._last_publish >= PUBLISH_INTERVAL:
            self._flush(record)

    def _flush(self, record: dict[str, Any], **extra: Any) -> None:
        if self._pending or extra:
            self.publish("tests.output", {"run": record["id"], "lines": self._pending, **extra})
            self._pending = []
            self._last_publish = time.monotonic()

    async def _tick(self, record: dict[str, Any]) -> None:
        """change-a0ffeb1d (FR-05): publishes pending lines while a command is quiet; ended by _run."""
        while True:
            await asyncio.sleep(PUBLISH_INTERVAL)
            with contextlib.suppress(Exception):  # the next line, or the end, meets the failure again
                self._flush(record)

    async def _pump(self, record: dict[str, Any], proc: asyncio.subprocess.Process) -> None:
        """Publish proc's output in chunks, split into lines by the runner (change-6a770fc6 FR-01)."""
        assert proc.stdout is not None
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        lines = LineSplitter()
        while True:
            chunk = await proc.stdout.read(READ_CHUNK)
            for line in lines.feed(decoder.decode(chunk, final=not chunk)):
                self._line(record, line)
            if not chunk:
                break
        for line in lines.end():
            self._line(record, line)
        await proc.wait()

    async def _command(self, record: dict[str, Any], step: str, argv: list[str],
                       timeout: float) -> tuple[int | None, str | None]:
        """
        (exit code, problem) of one command; problem is 'timeout', a start
        failure or None. Any other exception (change-6a770fc6 FR-01) ends
        the process group, records the exit code and is raised to _run.
        """
        proc: asyncio.subprocess.Process | None = None
        try:
            self._line(record, f"$ {' '.join(shlex.quote(a) for a in argv)}")
            try:
                proc = await asyncio.create_subprocess_exec(
                    *argv, cwd=str(self.project_root), stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, start_new_session=True)
            except OSError as e:
                return None, f"{step}: could not start: {e.strerror or e}"
            self._proc = proc
            try:
                await asyncio.wait_for(self._pump(record, proc), timeout)
            except asyncio.TimeoutError:
                await self._terminate()
                return proc.returncode, f"{step}: timeout after {timeout:g} s"
            return proc.returncode, None
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - change-6a770fc6 FR-01: no orphaned process group
            await self._terminate()
            if proc is not None:
                record["exit_codes"][step] = proc.returncode
            raise
        finally:
            self._proc = None

    async def _run(self, record: dict[str, Any], steps: list[str], timeout: float) -> dict[str, Any]:
        """
        Run the steps; the record is written at the end whatever happens.
        change-6a770fc6 FR-01: the status starts as running and becomes pass
        only when every step completed; any exception other than the
        operator's cancel ends the current process group and gives error.
        """
        status = "running"
        current = steps[0] if steps else "run"
        ticker = asyncio.create_task(self._tick(record))  # change-a0ffeb1d (FR-05)
        try:
            for step in steps:
                argv = record["commands"].get(step)
                if not argv:
                    continue
                if self._cancelled:
                    break
                current = step
                rc, problem = await self._command(record, step, argv, timeout)
                record["exit_codes"][step] = rc
                if self._cancelled:
                    break
                if problem is not None:
                    record["message"] = problem
                    self._line(record, problem)
                    status = "error"
                    if step != "run":
                        break
                    continue
                if rc != 0:
                    if step == "prepare":
                        status = "error"
                        record["message"] = f"prepare: exit status {rc}"
                        break
                    if step == "run":
                        status = "fail"
                    elif status == "running":
                        status = "error"
                        record["message"] = f"{step}: exit status {rc}"
            if self._cancelled:
                status = "cancelled"
            elif status == "running":
                status = "pass"
        except asyncio.CancelledError:
            status = "cancelled"
            await self._terminate()
            raise
        except Exception as e:  # noqa: BLE001 - change-6a770fc6 FR-01
            await self._terminate()
            status = "cancelled" if self._cancelled else "error"
            record["message"] = _problem(current, e)
            with contextlib.suppress(Exception):
                self._line(record, record["message"])
        finally:
            ticker.cancel()
            if status == "running":  # change-6a770fc6 FR-01: never pass without completion
                status = "error"
                escaped = sys.exc_info()[1]  # an exception that is neither Exception nor a cancel
                record["message"] = (_problem(current, escaped) if escaped is not None
                                     else f"{current}: ended without a result")
            record["status"] = status
            record["ended"] = _now()
            record["counts"] = self.counts
            record["output"] = list(self.output)
            with contextlib.suppress(OSError):
                _write_record(self.project_root, record)
            self._flush(record, ended=True, status=status)
        return dict(record)


_runners: "weakref.WeakKeyDictionary[Any, Runner]" = weakref.WeakKeyDictionary()


def run_in_progress(project_root: str | Path) -> bool:
    """change-a0ffeb1d (FR-02): True while this GUI process has an active test run in the project."""
    root = Path(project_root).resolve()
    return any(r.busy and r.project_root.resolve() == root for r in list(_runners.values()))


def runner(ctx: Any) -> Runner:
    """The Runner of a plugin context (one per GUI process), shared by the tests and logs plugins."""
    found = _runners.get(ctx)
    if found is None:
        found = _runners[ctx] = Runner(ctx.project_root, ctx.publish)
    return found
