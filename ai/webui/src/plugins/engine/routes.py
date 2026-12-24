"""
Engine routes (design-7d400678 §5.2, §7.5, §12.0; requirements FR-09;
change-4ada53af FR-03).

Under /api/engine/, behind the security middleware:

    GET  /              status: engine_state, read_budget, the launch record
                        (mcp-run.json) and its overrides, the engine roles of
                        ai/config.yaml, the items ready to run with their run
                        type, the current run's id, the item the run names,
                        the stage after the loop stage and the stages before it,
                        and loop_gates: the loop stage's gates in manifest order
                        (change-9d647a8e FR-09); audit_index_left: audit-index.md
                        lies in the state folder and no run is live, so a run
                        started now uses the audit recipes (change-a0ffeb1d FR-02);
                        accept_open: the item the run names needs the approval
                        of accept_stage (change-78bead3c FR-05)
    GET  /runs          engine_control.runs(), newest first
    GET  /runs/{id}     {run, gates, log (last LOG_TAIL lines)}; 404 unknown id
    POST /start         {uuid, worker_model?, reviewer_model?}: a loop run of the
                        item's active prompt document; 409 with the reason when
                        the item is not ready or the engine refuses, or while a
                        test run of the GUI is in progress; the checks and the
                        launch hold writer.LOCK, as the audit start does
                        (change-a0ffeb1d FR-02)
    POST /stop          writes STOP with requester 'webui'; a background task
                        calls force_stop if the run is still live FORCE_DELAY
                        seconds later; 409 when no run is live
    POST /reset         orchestrator.py --mode reset; 409 while running

Readiness is the rule of the dashboard's 'ready' entries (services/status.py):
an open item whose next action is the engine running the loop.
change-af917615 (FR-03): a paused work item (services/tasks.py paused) is not
ready; POST /start refuses it with 409 'paused: <status>' before any other
check of the item. Commands are
fixed argument lists (engine_control); a model override is a model name of
at most 200 characters from MODEL_NAME, so it cannot be read as an option.

Live log (engine.log events): LogFollower polls the newest engine_*.LOG of
the state folder once per POLL_INTERVAL and publishes its new complete lines
as {run, lines, from} (from: the index of the first line), at most once per
interval, each line once. Lines present when the follower first sees a file
are not published (the screen reads them with GET /runs/{id}). The follower
also reaps the processes this plugin started, so a finished run is not seen
as live. It runs from the application's start to its cleanup.
change-9dac8a16 (FR-03): a log that is a link, and every log when the state
folder is or passes through a link, is not followed.

The process handles of runs started here are kept in _PROCS (pid → Popen).
Runs started elsewhere (engine-mcp, a terminal, an earlier GUI) are shown
and can be stopped: status, history and the live log come from the files.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from aiohttp import web

import engine_control
import plainfiles  # change-9dac8a16 (FR-03)
from chat import binding
from manifest import ManifestError
from services import items as items_service
from services import tasks as tasks_service  # change-af917615 (FR-03)
from services import tests as tests_service  # change-a0ffeb1d (FR-02)
from services import writer  # change-a0ffeb1d (FR-02)

LOG_TAIL = 2000
POLL_INTERVAL = 1.0
FORCE_DELAY = 60.0
MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$")
_UUID_IN = re.compile(r"-([0-9a-f]{8})-")
_LOG_NAME = re.compile(r"^engine_\d{8}-\d{6}\.LOG$")

_PROCS: dict[int, subprocess.Popen] = {}


def pid_alive(pid: int) -> bool:
    """A process started here is live while poll() is None (which reaps it); others by signal 0."""
    proc = _PROCS.get(pid)
    if proc is not None:
        if proc.poll() is None:
            return True
        _PROCS.pop(pid, None)
        return False
    return engine_control.pid_alive(pid)


def reap() -> None:
    """Poll every process started here; a finished one is reaped and forgotten."""
    for pid in list(_PROCS):
        pid_alive(pid)


def _error(message: str, status: int, field: str | None = None) -> web.Response:
    body = {"error": message}
    if field:
        body["field"] = field
    return web.json_response(body, status=status)


def current_log(state_dir: Path, project_root: Path | None = None) -> Path | None:
    """
    The newest engine_*.LOG of the state folder, or None. change-9dac8a16
    (FR-03): no link, and with project_root none when the state folder is or
    passes through one (the rule of engine_control.runs).
    """
    if project_root is not None and plainfiles.plain_folder(project_root, state_dir)[0] is None:
        return None
    try:
        names = sorted((p for p in state_dir.iterdir()
                        if _LOG_NAME.match(p.name) and p.is_file() and not p.is_symlink()), key=lambda p: p.name)
    except OSError:
        return None
    return names[-1] if names else None


def live_pid(state_dir: Path) -> int | None:
    """The pid of the live run (engine_control.live_run, change-a0ffeb1d FR-02) with this plugin's pid_alive."""
    return engine_control.live_run(state_dir, pid_alive=pid_alive)


def item_of(text: str | None) -> str | None:
    """The work-item UUID named in a task path or reference, else None."""
    if not isinstance(text, str) or not text:
        return None
    m = _UUID_IN.search(Path(text).name)
    return m.group(1) if m else None


def _ready_items(project_root: Path, manifest, work: dict[str, Any], state_dir: Path) -> list[dict]:
    """The open items whose next action is the engine's loop run, with task and run type."""
    loop = manifest.loop_stage()
    run_type = "audit" if (state_dir / "audit-index.md").exists() and "audit" in manifest.run_types else "loop"
    paused = tasks_service.paused_map(project_root, manifest)  # change-af917615 (FR-03)
    out = []
    for it in work["items"]:
        na = it["next_action"]
        if it["closed"] or na["who"] != "Engine" or na["what"] != "run the loop":
            continue
        if it["uuid"] in paused:  # change-af917615 (FR-03): a paused item is not ready
            continue
        ids = manifest.paths[it["path"]]["stages"] if it["path"] else []
        before = ids[ids.index(loop.id) - 1] if loop.id in ids and ids.index(loop.id) > 0 else None
        docs = sorted(d["path"] for d in it["documents"] if d["stage"] == before and not d["closed"])
        if not docs:
            continue
        out.append({"uuid": it["uuid"], "title": it["title"], "task": docs[0], "run_type": run_type})
    return out


def _launch_view(record: dict) -> dict[str, Any]:
    """
    change-ee853b77 (FR-01): the fields of the launch record that
    engine_control.start() writes, the overrides with their text values only.
    """
    out = {k: record[k] for k in engine_control.LAUNCH_FIELDS if k in record and k != "overrides"}
    given = record.get("overrides")
    overrides = {r: given[r] for r in ("worker", "reviewer")
                 if isinstance(given, dict) and isinstance(given.get(r), str)}
    return {**out, "overrides": overrides} if overrides else out


def status(project_root: Path, manifest, work: dict[str, Any], state_dir: Path) -> dict[str, Any]:
    """GET / (module docstring)."""
    # change-ee853b77 (FR-01): with the project root no text of a linked state folder
    engine = engine_control.engine_state(state_dir, pid_alive=pid_alive, project_root=project_root)
    launch = _launch_view(engine_control.read_launch_record(state_dir, project_root=project_root))
    roles = binding.engine_roles(binding.read_config(project_root))
    loop = manifest.loop_stage()
    named = item_of(engine.get("task_file") or engine.get("task_ref")) or item_of(launch.get("task"))
    item = items_service.find(work, named) if named else None
    before: list[str] = []
    if item and item["path"]:
        ids = manifest.paths[item["path"]]["stages"]
        if loop.id in ids:
            before = ids[:ids.index(loop.id)]
    accept = manifest.next_approval_stage(loop.id)
    log = current_log(state_dir, project_root)
    config = binding.read_config(project_root)
    loop_cfg = config.get("loop") if isinstance(config.get("loop"), dict) else {}
    rt = manifest.run_types.get("loop", {})
    return {
        "engine": engine,
        "budget": engine_control.read_budget(state_dir, project_root=project_root),
        "record": launch,
        "overrides": launch.get("overrides") or {},
        "roles": {r: ({"provider": roles[r][0], "model": roles[r][1]} if r in roles else None)
                  for r in ("worker", "reviewer")},
        "ready": _ready_items(project_root, manifest, work, state_dir),
        "run_type": {"name": "loop", "worker": rt.get("worker"), "reviewer": rt.get("reviewer")},
        "max_iterations": loop_cfg.get("max_iterations"),
        "current_run": log.stem if log else None,
        "stopping": (state_dir / engine_control.STOP_FILE).exists(),
        "item": {"uuid": item["uuid"], "title": item["title"]} if item else (
            {"uuid": named, "title": ""} if named else None),
        "loop_stage": loop.id,
        "loop_gates": list(loop.gates),  # change-9d647a8e (FR-09): gate table columns in manifest order
        "accept_stage": accept.id if accept else None,
        "accept_open": bool(accept and item and accept.id in item["approvals"]),  # change-78bead3c (FR-05)
        "audit_index_left": ((state_dir / engine_control.AUDIT_INDEX_FILE).exists()
                             and live_pid(state_dir) is None),  # change-a0ffeb1d (FR-02)
        "stages_before": before,
    }


class LogFollower:
    """Publishes new lines of the current engine log as engine.log events (module docstring)."""

    def __init__(self, state_dir: Callable[[], Path], publish: Callable[[str, Any], None],
                 project_root: Path | None = None) -> None:
        self.state_dir = state_dir
        self.project_root = project_root  # change-9dac8a16 (FR-03)
        self.publish = publish
        self.seen: dict[str, tuple[int, int]] = {}   # path → (byte offset, line count)
        self.primed = False

    def _read(self, log: Path, offset: int) -> bytes | None:
        """The bytes of log from offset, None when it cannot be read as a regular file (change-9dac8a16, FR-03)."""
        try:
            fd = (plainfiles.open_plain(log) if self.project_root is None
                  else plainfiles.open_below(self.project_root, log))
            with os.fdopen(fd, "rb") as fh:
                fh.seek(offset)
                return fh.read()
        except OSError:
            return None

    def poll_once(self) -> None:
        reap()
        log = current_log(self.state_dir(), self.project_root)
        if log is None:
            self.primed = True
            return
        key = str(log)
        if key not in self.seen:
            if not self.primed:
                # present before the follower started: published lines start at its end
                data = self._read(log, 0)
                if data is not None:
                    end = data.rfind(b"\n") + 1
                    self.seen[key] = (end, data[:end].count(b"\n"))
                self.primed = True
                return
            self.seen[key] = (0, 0)
        self.primed = True
        offset, count = self.seen[key]
        chunk = self._read(log, offset)
        if not chunk:
            return
        end = chunk.rfind(b"\n") + 1
        if end == 0:
            return
        # change-a0ffeb1d (FR-05): as many lines as line feeds, the unit of count
        lines = engine_control.log_lines(chunk[:end].decode("utf-8", errors="replace"))
        self.seen[key] = (offset + end, count + len(lines))
        self.publish("engine.log", {"run": log.stem, "lines": lines, "from": count})

    async def run(self) -> None:
        while True:
            with contextlib.suppress(Exception):
                await asyncio.to_thread(self.poll_once)
            await asyncio.sleep(POLL_INTERVAL)


async def force_later(state_dir: Path, pid: int, delay: float | None = None) -> bool:
    """After delay (FORCE_DELAY), force_stop when pid is still the live run's; True when forced."""
    await asyncio.sleep(FORCE_DELAY if delay is None else delay)
    if await asyncio.to_thread(live_pid, state_dir) != pid:
        return False
    await asyncio.to_thread(engine_control.force_stop, state_dir, pid)
    return True


def _override(body: dict, key: str) -> str | None:
    value = body.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not MODEL_NAME.match(value):
        raise ValueError(key)
    return value


def register(app: web.Application, ctx) -> None:
    """Add the engine routes under /api/engine/ (module docstring)."""
    root = Path(ctx.project_root)
    tasks: set[asyncio.Task] = set()
    follower = LogFollower(ctx.state_dir, ctx.publish, root)

    def keep(task: asyncio.Task) -> asyncio.Task:
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return task

    async def on_startup(_app: web.Application) -> None:
        keep(asyncio.create_task(follower.run()))

    async def on_cleanup(_app: web.Application) -> None:
        for task in list(tasks):
            task.cancel()
        for task in list(tasks):
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    def manifest_and_work() -> tuple[Any, dict]:
        manifest = ctx.manifest()
        return manifest, items_service.items(root, manifest)

    async def get_status(request: web.Request) -> web.Response:
        def work() -> dict:
            manifest, items = manifest_and_work()
            return status(root, manifest, items, ctx.state_dir())
        try:
            return web.json_response(await asyncio.to_thread(work))
        except ManifestError as e:
            return _error(str(e), 500)

    async def get_runs(request: web.Request) -> web.Response:
        runs = await asyncio.to_thread(engine_control.runs, root, pid_alive)
        return web.json_response({"runs": runs})

    async def get_run(request: web.Request) -> web.Response:
        run_id = request.match_info["id"]

        def work() -> dict | None:
            run = next((r for r in engine_control.runs(root, pid_alive) if r["id"] == run_id), None)
            if run is None:
                return None
            text = engine_control.run_log(root, run_id)
            lines = engine_control.log_lines(text)  # change-a0ffeb1d (FR-05)
            return {"run": run, "gates": engine_control.parse_gates(text), "log": lines[-LOG_TAIL:],
                    "from": max(0, len(lines) - LOG_TAIL)}
        try:
            out = await asyncio.to_thread(work)
        except KeyError:
            out = None
        if out is None:
            return _error(f"run {run_id}: not found", 404)
        return web.json_response(out)

    async def json_body(request: web.Request) -> dict | None:
        try:
            body = await request.json()
        except (ValueError, UnicodeDecodeError):
            return None
        return body if isinstance(body, dict) else None

    async def start(request: web.Request) -> web.Response:
        body = await json_body(request)
        if body is None:
            return _error("the request body must be a JSON object", 400)
        uuid = body.get("uuid")
        if not isinstance(uuid, str) or not re.fullmatch(r"[0-9a-f]{8}", uuid):
            return _error("uuid: must be a work-item UUID", 400, "uuid")
        try:
            worker = _override(body, "worker_model")
            reviewer = _override(body, "reviewer_model")
        except ValueError as e:
            return _error(f"{e}: not a model name", 400, str(e))

        def work() -> dict:
            with writer.LOCK:  # change-a0ffeb1d (FR-02): excludes an audit start (runner._accept_audit_index)
                return locked()

        def locked() -> dict:
            if tests_service.run_in_progress(root):  # change-a0ffeb1d (FR-02)
                raise engine_control.EngineError("a test run is in progress")
            manifest, items = manifest_and_work()
            status_ = tasks_service.paused(root, uuid, manifest)  # change-af917615 (FR-03)
            if status_ is not None:
                raise engine_control.EngineError(f"paused: {status_}")
            ready = next((r for r in _ready_items(root, manifest, items, ctx.state_dir())
                          if r["uuid"] == uuid), None)
            if ready is None:
                found = items_service.find(items, uuid)
                if found is None:
                    raise engine_control.EngineError(f"work item {uuid}: not found")
                na = found["next_action"]
                raise engine_control.EngineError(
                    f"work item {uuid} is not ready to run: next action "
                    f"{(na['who'] + ': ') if na['who'] else ''}{na['what']}")
            record, proc = engine_control.start(root, mode="loop", task=ready["task"],
                                                worker_model=worker, reviewer_model=reviewer,
                                                python=sys.executable, pid_alive=pid_alive)
            _PROCS[proc.pid] = proc
            return record

        async with ctx.write_lock:
            try:
                record = await asyncio.to_thread(work)
            except engine_control.EngineError as e:
                return _error(str(e), 409)
            except ManifestError as e:
                return _error(str(e), 500)
        ctx.publish("state", {"areas": ["engine"]})
        return web.json_response({"record": record})

    async def stop(request: web.Request) -> web.Response:
        if await json_body(request) is None:
            return _error("the request body must be a JSON object", 400)
        state_dir = ctx.state_dir()
        pid = await asyncio.to_thread(live_pid, state_dir)
        if pid is None:
            return _error("no engine run is live", 409)
        await asyncio.to_thread(engine_control.request_stop, state_dir, "webui")
        keep(asyncio.create_task(force_later(state_dir, pid)))
        return web.json_response({"requested": True, "pid": pid})

    async def reset(request: web.Request) -> web.Response:
        if await json_body(request) is None:
            return _error("the request body must be a JSON object", 400)
        async with ctx.write_lock:
            state_dir = ctx.state_dir()
            if await asyncio.to_thread(live_pid, state_dir) is not None:
                return _error("the engine is running; stop it before a reset", 409)
            try:
                result = await asyncio.to_thread(engine_control.reset, root, sys.executable, 120.0)
            except subprocess.TimeoutExpired:
                return _error("the reset did not finish within 120 s", 500)
        if result["returncode"] != 0:
            return web.json_response({"error": "the reset failed", "output": result["output"]}, status=500)
        return web.json_response(result)

    app.router.add_get("/", get_status)
    app.router.add_get("/runs", get_runs)
    app.router.add_get("/runs/{id}", get_run)
    app.router.add_post("/start", start)
    app.router.add_post("/stop", stop)
    app.router.add_post("/reset", reset)
