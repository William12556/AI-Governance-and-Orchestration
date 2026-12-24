"""
Work items service (design-7d400678 §7.1 v1.3; requirements FR-06-02 to
FR-06-04; change-1577d969).

Wraps stages.scan of ai/core/ and adds per work item: title, stage chips,
next action, closed state and last activity. Everything comes from the
documents, the manifest and git read commands (git log, git status,
git rev-parse); no model call (NFR-06), no write.

change-6e97d1c0 (FR-01): each work item carries approvals, the ids of its
stages that need the operator's approval, in stage order; a closed item has
none. Amendment 1: a stage with evidence is listed only while the item has
an open document of it; the acceptance stage is listed from the engine state
(a SHIP whose run names the item) while the loop stage is current, without
a change to stages.py. The engine state is read once per items() call
(engine_control.engine_state, read-only).

change-81d5b289 (FR-01): approval_stages rule (iii) lists a stage whose open
document has the status its approval completes (approval_status.from), as
after a status reset by a group revision. (FR-02): the next action names the
first stage that needs approval before any other missing entry, and
'complete the <stage> document' when the stage's document exists. (FR-05):
each work item carries engine {status, rc} when the current run names it.

change-9d647a8e (FR-07): item_activity lists the engine runs, audit reports
and test runs of one work item, for the details panel; read-only, new
functions only.

change-c797fb0f (FR-04): run_git takes an optional environment addition
(env), merged over os.environ; without it the command runs as before.

change-af917615 (FR-03): an open work item whose task register row is
paused (services/tasks.py paused_map: a linked row with a manifest paused
status) has the next action {who: '', what: 'Paused (<status>)'}, unless
its next action is an approval by the operator (its documents can still be
written and approved, FR-10-05). Other next actions are unchanged. The
register is read on each call of items() and cached_items(), because the
hub's generation does not count changes of ai/task.md; the cached result is
never changed in place.

change-3a3db5d6 (FR-06): related() lists the other documents of the
workspace that belong to a work item, by their names and by what the item's
documents name; read-only.

change-78bead3c (FR-03): finished() tells whether a work item is closed or
has no stage left on its path (accepted); the task register, the stored data
and the session list use it. closed keeps its meaning. (FR-05): the SHIP of
an audit run (audit_run) is no evidence for a stage after the loop stage;
approval_stages then looks at the item's latest loop run in the run history.
"""

from __future__ import annotations

import contextlib
import datetime
import functools
import os
import re
import stat
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

import docs
import engine_control
import paths
import plainfiles
import stages
from services import Cache

WORKSPACE_REL = "ai/workspace"
INACTIVE_DAYS = 7
OWNER_LABELS = {"planner": "Planner", "loop": "Engine", "human": "You"}

_cache = Cache()


# --- git (read commands only) ---

def run_git(project_root: str | Path, *args: str,
            env: dict[str, str] | None = None) -> subprocess.CompletedProcess | None:
    """
    Run a git read command in the project root; None when git cannot run.
    change-c797fb0f (FR-04): env, when given, is added to os.environ for this
    command only (a fixed dict in code, never from the browser).
    """
    try:
        return subprocess.run(["git", "--no-optional-locks", "-c", "core.quotePath=false",
                               "-C", str(project_root), *args],
                              capture_output=True, text=True, errors="replace",
                              env={**os.environ, **env} if env is not None else None)
    except OSError:
        return None


def _git_prefix(project_root: str | Path) -> str | None:
    """The project root's path inside its repository ('' at the top), or None outside git."""
    proc = run_git(project_root, "rev-parse", "--show-prefix")
    if proc is None or proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _project_relative(path: str, prefix: str) -> str | None:
    if prefix and not path.startswith(prefix):
        return None
    return path[len(prefix):]


def commit_times(project_root: str | Path, prefix: str) -> dict[str, int]:
    """Latest commit time of each path under ai/workspace/, from one git log pass."""
    proc = run_git(project_root, "log", "--format=%x00%ct", "--name-only", "--", WORKSPACE_REL)
    times: dict[str, int] = {}
    if proc is None or proc.returncode != 0:
        return times
    for chunk in proc.stdout.split("\0"):
        lines = chunk.splitlines()
        if not lines or not lines[0].strip().isdigit():
            continue
        ct = int(lines[0].strip())
        for line in lines[1:]:
            rel = _project_relative(line.strip(), prefix) if line.strip() else None
            if rel and ct > times.get(rel, -1):
                times[rel] = ct
    return times


def dirty_paths(project_root: str | Path, prefix: str) -> set[str]:
    """Paths under ai/workspace/ with uncommitted changes or untracked (git status --porcelain)."""
    proc = run_git(project_root, "status", "--porcelain", "-z", "--untracked-files=all", "--", WORKSPACE_REL)
    out: set[str] = set()
    if proc is None or proc.returncode != 0:
        return out
    entries = proc.stdout.split("\0")
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        rel = _project_relative(entry[3:], prefix)
        if rel:
            out.add(rel)
        if entry[0] in "RC":  # -z: a rename or copy is followed by its source path
            i += 1
    return out


def _mtime(project_root: str | Path, rel: str) -> float | None:
    try:
        return os.stat(os.path.join(project_root, rel)).st_mtime
    except OSError:
        return None


def _iso(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


# --- per item ---

def _title(project_root: str | Path, manifest, item) -> str:
    """docs.title of the earliest-stage document, else the file name after 'prefix-uuid-', else ''."""
    if not item.documents:
        return ""
    order = [s.id for s in manifest.stages]
    first = min(item.documents, key=lambda d: order.index(d.stage) if d.stage in order else len(order))
    found = docs.title(os.path.join(project_root, first.path))
    if found:
        return found
    name = os.path.basename(first.path)
    ev = manifest.stage(first.stage).evidence or {}
    lead = f"{ev.get('prefix', '')}-{item.uuid}-"
    if name.startswith(lead) and name.endswith(".md"):
        return name[len(lead):-len(".md")]
    return ""


def _chips(manifest, item) -> list[dict[str, str]]:
    if item.path is None:
        return []
    ids = manifest.paths[item.path]["stages"]
    cur = ids.index(item.current_stage) if item.current_stage in ids else len(ids)
    return [{"stage": sid, "state": "done" if i < cur else "current" if i == cur else "pending"}
            for i, sid in enumerate(ids)]


def _next_action(manifest, item, approvals: list[str] | None = None) -> dict[str, str]:
    """
    Who acts next and what, from the first missing entry of the stage report.
    change-81d5b289 (FR-02): a stage that needs approval (approvals, from
    approval_stages) comes first; a missing document entry with an open
    document of that stage asks to complete it, naming its status.
    """
    if item.current_stage is None:
        return {"who": "", "what": "Complete"}
    if approvals:
        return {"who": "You", "what": f"approve {approvals[0]}"}
    owner = OWNER_LABELS.get(manifest.stage(item.current_stage).owner, "")
    if not item.missing:
        return {"who": owner, "what": item.current_stage}
    entry = item.missing[0]
    stage_id, _, rest = entry.partition(": ")
    if rest.startswith("document "):
        doc = next((d for d in item.documents if d.stage == stage_id and not d.closed), None)
        if doc is not None:
            return {"who": owner, "what": f"complete the {stage_id} document (status {doc.status})"}
        return {"who": owner, "what": f"write the {stage_id} document"}
    # change-1577d969: a stale approval (stages._flag_stale_approvals) needs the
    # operator's re-approval, as a missing approval does.
    if rest.startswith("operator approval") or rest.startswith("the approval does not match"):
        return {"who": "You", "what": f"approve {stage_id}"}
    if rest.startswith("engine loop run"):
        return {"who": "Engine", "what": "run the loop"}
    return {"who": owner, "what": item.current_stage}


# change-6e97d1c0 (FR-01): missing entries that need the operator's (re-)approval
APPROVAL_ENTRIES = ("operator approval", "the approval does not match")


def names_uuid(name: Any, uuid: str) -> bool:
    """
    change-a4efecdd (FR-06): True when name (a file name, a path or a run's
    task) carries the whole uuid: no hexadecimal digit stands on either side.
    """
    return bool(isinstance(name, str) and uuid
                and re.search(rf"(?<![0-9a-fA-F]){re.escape(uuid)}(?![0-9a-fA-F])", name))


def names_item(engine: dict[str, Any] | None, uuid: str) -> bool:
    """True when the engine state's task_ref or task_file names the UUID (change-6e97d1c0 amendment 1)."""
    if not engine:
        return False
    return any(names_uuid(engine.get(key), uuid) for key in ("task_ref", "task_file"))


# change-78bead3c (FR-05): the task file services/audits.py writes for an ad-hoc audit
_AUDIT_TASK = re.compile(r"audit-.+-task\.md")


def audit_run(engine: dict[str, Any] | None) -> bool:
    """
    change-78bead3c (FR-05): True when the engine state is that of an ad-hoc
    audit: the base name of task_file, else of task_ref, is audit-<text>-task.md.
    """
    name = (engine or {}).get("task_file") or (engine or {}).get("task_ref")
    return isinstance(name, str) and _AUDIT_TASK.fullmatch(os.path.basename(name)) is not None


def _loop_shipped(runs: list[dict[str, Any]], uuid: str) -> bool:
    """The newest of runs (engine_control.runs) that names uuid and is no audit run ended SHIPPED (FR-05)."""
    latest = next((r for r in runs if names_uuid(r.get("task"), uuid) and not audit_run({"task_file": r["task"]})),
                  None)
    return latest is not None and latest.get("outcome") == "SHIPPED"


def approval_stages(manifest, item, closed: bool = False, engine: dict[str, Any] | None = None,
                    runs: Callable[[], list[dict[str, Any]]] | None = None) -> list[str]:
    """
    The ids of the item's stages that need the operator's approval, in
    manifest stage order; none for a closed item (change-6e97d1c0, FR-01,
    amendment 1):

    (i) a stage with evidence whose missing entry is an operator approval or
        a stale approval, while the item has an open (not closed) document
        of that stage;
    (ii) a stage after the loop stage on the item's path with an approval
        and no evidence (SE: accept), while the loop stage is current, the
        engine state (engine_control.engine_state) is 'ship' with a run that
        names the item, and the stage has no committed approval;
        change-78bead3c (FR-05): when that is an audit run, only if the
        item's latest loop run in the run history ended SHIPPED. runs gives
        the history (engine_control.runs) and is called in this case only;
        without it an audit run gives no stage;
    (iii) change-81d5b289 (FR-01): a stage with evidence and an approval
        whose document kind (approvals.stage_kind) has approval_status, while
        an open document of the stage has the status approval_status.from
        (after a status reset, or an approval recorded by approve.py in a
        terminal without the status change: Approve sets the status and
        records a new approval).
    """
    if closed:
        return []
    wanted = set()
    for entry in item.missing:
        stage_id, _, rest = entry.partition(": ")
        if not rest.startswith(APPROVAL_ENTRIES):
            continue
        st = next((s for s in manifest.stages if s.id == stage_id), None)
        if st is not None and st.evidence and any(d.stage == stage_id and not d.closed
                                                  for d in item.documents):
            wanted.add(stage_id)
    loop_id = manifest.loop_stage().id
    if (item.path is not None and item.current_stage == loop_id and engine
            and engine.get("status") == "ship" and names_item(engine, item.uuid)
            and (not audit_run(engine) or (runs is not None and _loop_shipped(runs(), item.uuid)))):
        path_ids = manifest.paths[item.path]["stages"]
        for sid in path_ids[path_ids.index(loop_id) + 1:]:
            st = manifest.stage(sid)
            if st.approval and not st.evidence and sid not in item.approvals:
                wanted.add(sid)
    # change-81d5b289 (FR-01, rule (iii)); a local import: services/approvals.py imports this module
    from services.approvals import stage_kind
    for st in manifest.stages:
        if not st.evidence or not st.approval or st.id in wanted:
            continue
        kind = stage_kind(manifest, st.id)
        spec = manifest.documents.get(kind) if kind else None
        if spec is None or spec.approval_from is None:
            continue
        if any(d.stage == st.id and not d.closed and d.status == spec.approval_from for d in item.documents):
            wanted.add(st.id)
    return [st.id for st in manifest.stages if st.id in wanted]


def _build(project_root: str | Path, manifest, item, commits: dict[str, int], dirty: set[str],
           in_git: bool, now: float, engine: dict[str, Any] | None = None,
           runs: Callable[[], list[dict[str, Any]]] | None = None) -> dict[str, Any]:
    latest: float | None = None
    for d in item.documents:
        rel = d.path.replace(os.sep, "/")
        if in_git and rel in commits and rel not in dirty:
            t: float | None = commits[rel]
        else:
            t = _mtime(project_root, d.path)
        if t is not None and (latest is None or t > latest):
            latest = t
    closed = bool(item.documents) and all(d.closed for d in item.documents)
    # change-b572aa29: a closed item is never inactive.
    inactive = (not closed and latest is not None and item.current_stage is not None
                and now - latest > INACTIVE_DAYS * 86400)
    approvals = approval_stages(manifest, item, closed, engine, runs)  # change-6e97d1c0 (FR-01)
    return {
        "uuid": item.uuid,
        "title": _title(project_root, manifest, item),
        "path": item.path,
        "current_stage": item.current_stage,
        "chips": _chips(manifest, item),
        "next_action": _next_action(manifest, item, approvals),  # change-81d5b289 (FR-02)
        "documents": [{"stage": d.stage, "path": d.path, "status": d.status, "closed": d.closed}
                      for d in item.documents],
        "anomalies": list(item.anomalies),
        "closed": closed,
        "last_activity": _iso(latest) if latest is not None else None,
        "inactive": inactive,
        "approvals": approvals,
        # change-81d5b289 (FR-05): the engine result of a run that names the item
        "engine": ({"status": engine.get("status"), "rc": engine.get("rc")}
                   if engine and names_item(engine, item.uuid) else None),
    }


# --- public API ---

def items(project_root: str | Path, manifest) -> dict[str, Any]:
    """{items: one dict per work item of stages.scan, sorted by UUID; warnings: the report's warnings}."""
    return with_paused(_items(project_root, manifest), project_root, manifest)  # change-af917615 (FR-03)


def _items(project_root: str | Path, manifest) -> dict[str, Any]:
    """items() without the paused next actions (the cached part)."""
    report = stages.scan(str(project_root), manifest)
    prefix = _git_prefix(project_root)
    in_git = prefix is not None
    commits = commit_times(project_root, prefix) if in_git else {}
    dirty = dirty_paths(project_root, prefix) if in_git else set()
    now = time.time()
    engine = engine_control.engine_state(paths.state_dir(project_root),  # change-6e97d1c0 amendment 1
                                         project_root=project_root)  # change-ee853b77 (FR-01)
    runs = functools.cache(lambda: engine_control.runs(project_root))  # change-78bead3c (FR-05): read at most once
    built = [_build(project_root, manifest, report.work_items[u], commits, dirty, in_git, now, engine, runs)
             for u in sorted(report.work_items)]
    return {"items": built, "warnings": list(report.warnings)}


def with_paused(result: dict[str, Any], project_root: str | Path, manifest) -> dict[str, Any]:
    """
    change-af917615 (FR-03): result with the next action 'Paused (<status>)'
    for open items with a paused task register row, except an approval by
    the operator. result is not changed; a changed item is a new dict.
    """
    from services import tasks as tasks_service  # local: tasks.py reads items() for its automatic facts
    paused = tasks_service.paused_map(project_root, manifest)
    if not paused:
        return result
    out = []
    for it in result["items"]:
        status = paused.get(it["uuid"])
        if status is not None and not it["closed"] and it["next_action"]["who"] != "You":
            it = {**it, "next_action": {"who": "", "what": f"Paused ({status})"}}
        out.append(it)
    return {**result, "items": out}


def item(project_root: str | Path, manifest, uuid: str) -> dict[str, Any] | None:
    """One work item with the fields of items(), or None."""
    return find(items(project_root, manifest), uuid)


def find(result: dict[str, Any], uuid: str) -> dict[str, Any] | None:
    """The work item with this UUID in a result of items(), or None."""
    return next((i for i in result["items"] if i["uuid"] == uuid), None)


def finished(item: dict[str, Any]) -> bool:
    """
    change-78bead3c (FR-03): True for an entry of items() that is closed (all
    its documents are) or whose path has no stage left: it is accepted, also
    while documents of it are open. An item without a path is not finished.
    """
    return bool(item.get("closed") or (item.get("path") is not None and item.get("current_stage") is None))


def cached_items(project_root: str | Path, hub, manifest_fn) -> dict[str, Any]:
    """
    items() cached until the hub's next state event for workspace, engine or
    config (FR-05); change-af917615 (FR-03): the paused next actions are
    applied to the cached result on each call.
    """
    manifest = manifest_fn()
    return with_paused(_cache.get(project_root, hub, lambda: _items(project_root, manifest)),
                       project_root, manifest)


# --- change-9d647a8e (FR-07): engine runs, audit reports and test runs of a work item ---

AUDIT_REL = "ai/workspace/audit"


def _audits(project_root: str | Path, uuid: str) -> list[dict[str, Any]]:
    """Audit reports under ai/workspace/audit/ (status open) and its closed/ (status closed) naming uuid."""
    out: list[dict[str, Any]] = []
    for sub, status in (("", "open"), ("closed", "closed")):
        folder = Path(project_root) / AUDIT_REL / sub if sub else Path(project_root) / AUDIT_REL
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            if f.is_file() and f.suffix == ".md" and names_uuid(f.name, uuid):
                rel = f"{AUDIT_REL}/{sub}/{f.name}" if sub else f"{AUDIT_REL}/{f.name}"
                out.append({"path": rel, "status": status})
    return out


def item_activity(project_root: str | Path, uuid: str) -> dict[str, Any]:
    """
    {runs, audits, tests} of the work item uuid (change-9d647a8e, FR-07):
    runs: the engine runs whose task names uuid (engine_control.runs), as
    {id, date, result}; audits: the audit reports whose file name carries
    uuid, as {path, status}; tests: its test run records (services.tests.runs),
    as {id, date, passed, failed}. Newest first, as the sources list them.
    Read-only.
    """
    from services import tests as tests_service  # imported on use: the items module loads as before
    runs = [{"id": r.get("id"), "date": r.get("started"), "result": r.get("outcome")}
            for r in engine_control.runs(project_root) if names_uuid(r.get("task"), uuid)]
    tests = []
    for t in tests_service.runs(project_root, uuid):
        counts = t.get("counts") or {}
        tests.append({"id": t.get("id"), "date": t.get("ended") or t.get("started"),
                      "passed": counts.get("passed"), "failed": counts.get("failed")})
    return {"runs": runs, "audits": _audits(project_root, uuid), "tests": tests}


# --- related documents (change-3a3db5d6, FR-06) ---

RELATED_MAX = 30
RELATED_BYTES = 1024 * 1024


def _workspace_files(project_root: str | Path) -> list[str]:
    """Project-relative paths of the regular .md files below ai/workspace/, reached through no link, sorted."""
    root = Path(project_root)
    folder, _ = plainfiles.plain_folder(root, root / WORKSPACE_REL)
    if folder is None:
        return []
    out = []
    for dirpath, _dirs, files in os.walk(root / WORKSPACE_REL):  # follows no link to a folder
        for name in files:
            path = Path(dirpath) / name
            with contextlib.suppress(OSError):
                if name.endswith(".md") and stat.S_ISREG(os.lstat(path).st_mode):
                    out.append(path.relative_to(root).as_posix())
    return sorted(out)


def _named_in(name: str, text: str) -> bool:
    """text names the file name, or its '<prefix>-<8 hex>' part (FR-06 (b))."""
    keys = {name, *(name[:m.end()] for m in re.finditer(r"(?<=[^-])-[0-9a-f]{8}(?=-|\.md$)", name))}
    return any(re.search(rf"(?<![\w.-]){re.escape(key)}(?!\w)", text) for key in keys)


def related(project_root: str | Path, found: dict[str, Any]) -> dict[str, Any]:
    """
    {documents: [path], more} of the work item found (an entry of items()):
    the .md files below ai/workspace/ whose name holds the item's uuid or
    that a document of the item names, without the item's own documents,
    audit reports, audit indexes and README files. Sorted by path, at most
    RELATED_MAX; more is the number left out. Read-only.
    """
    from services import audits as audits_service  # imported on use, as tests in item_activity
    own = {d["path"].replace(os.sep, "/") for d in found["documents"]}
    texts = []
    for rel in sorted(own):
        with contextlib.suppress(OSError):
            with os.fdopen(plainfiles.open_below(project_root, Path(project_root) / rel), "rb") as fh:
                texts.append(fh.read(RELATED_BYTES).decode("utf-8", "replace"))
    text = "\n".join(texts)
    out = []
    for rel in _workspace_files(project_root):
        name = rel.rsplit("/", 1)[-1]
        if rel in own or name.lower() == "readme.md":
            continue
        if rel.startswith(f"{AUDIT_REL}/") and (name.startswith("audit-") or audits_service.INDEX_NAME.search(name)):
            continue
        if names_uuid(name, found["uuid"]) or _named_in(name, text):
            out.append(rel)
    if any(rel.startswith(f"{AUDIT_REL}/") for rel in out):  # a report under another name
        reports = {r["path"] for r in audits_service.reports(project_root)}
        out = [rel for rel in out if rel not in reports]
    return {"documents": out[:RELATED_MAX], "more": max(0, len(out) - RELATED_MAX)}
