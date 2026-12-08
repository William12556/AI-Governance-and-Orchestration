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
"""

from __future__ import annotations

import datetime
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import docs
import engine_control
import paths
import stages
from services import Cache

WORKSPACE_REL = "ai/workspace"
INACTIVE_DAYS = 7
OWNER_LABELS = {"planner": "Planner", "loop": "Engine", "human": "You"}

_cache = Cache()


# --- git (read commands only) ---

def run_git(project_root: str | Path, *args: str) -> subprocess.CompletedProcess | None:
    """Run a git read command in the project root; None when git cannot run."""
    try:
        return subprocess.run(["git", "--no-optional-locks", "-c", "core.quotePath=false",
                               "-C", str(project_root), *args],
                              capture_output=True, text=True, errors="replace")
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


def _next_action(manifest, item) -> dict[str, str]:
    """Who acts next and what, from the first missing entry of the stage report."""
    if item.current_stage is None:
        return {"who": "", "what": "Complete"}
    owner = OWNER_LABELS.get(manifest.stage(item.current_stage).owner, "")
    if not item.missing:
        return {"who": owner, "what": item.current_stage}
    entry = item.missing[0]
    stage_id, _, rest = entry.partition(": ")
    if rest.startswith("document "):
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


def names_item(engine: dict[str, Any] | None, uuid: str) -> bool:
    """True when the engine state's task_ref or task_file names the UUID (change-6e97d1c0 amendment 1)."""
    if not engine:
        return False
    return any(isinstance(engine.get(key), str) and uuid in engine[key] for key in ("task_ref", "task_file"))


def approval_stages(manifest, item, closed: bool = False,
                    engine: dict[str, Any] | None = None) -> list[str]:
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
        names the item, and the stage has no committed approval.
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
            and engine.get("status") == "ship" and names_item(engine, item.uuid)):
        path_ids = manifest.paths[item.path]["stages"]
        for sid in path_ids[path_ids.index(loop_id) + 1:]:
            st = manifest.stage(sid)
            if st.approval and not st.evidence and sid not in item.approvals:
                wanted.add(sid)
    return [st.id for st in manifest.stages if st.id in wanted]


def _build(project_root: str | Path, manifest, item, commits: dict[str, int], dirty: set[str],
           in_git: bool, now: float, engine: dict[str, Any] | None = None) -> dict[str, Any]:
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
    return {
        "uuid": item.uuid,
        "title": _title(project_root, manifest, item),
        "path": item.path,
        "current_stage": item.current_stage,
        "chips": _chips(manifest, item),
        "next_action": _next_action(manifest, item),
        "documents": [{"stage": d.stage, "path": d.path, "status": d.status, "closed": d.closed}
                      for d in item.documents],
        "anomalies": list(item.anomalies),
        "closed": closed,
        "last_activity": _iso(latest) if latest is not None else None,
        "inactive": inactive,
        "approvals": approval_stages(manifest, item, closed, engine),  # change-6e97d1c0 (FR-01)
    }


# --- public API ---

def items(project_root: str | Path, manifest) -> dict[str, Any]:
    """{items: one dict per work item of stages.scan, sorted by UUID; warnings: the report's warnings}."""
    report = stages.scan(str(project_root), manifest)
    prefix = _git_prefix(project_root)
    in_git = prefix is not None
    commits = commit_times(project_root, prefix) if in_git else {}
    dirty = dirty_paths(project_root, prefix) if in_git else set()
    now = time.time()
    engine = engine_control.engine_state(paths.state_dir(project_root))  # change-6e97d1c0 amendment 1
    return {"items": [_build(project_root, manifest, report.work_items[u], commits, dirty, in_git, now, engine)
                      for u in sorted(report.work_items)],
            "warnings": list(report.warnings)}


def item(project_root: str | Path, manifest, uuid: str) -> dict[str, Any] | None:
    """One work item with the fields of items(), or None."""
    return find(items(project_root, manifest), uuid)


def find(result: dict[str, Any], uuid: str) -> dict[str, Any] | None:
    """The work item with this UUID in a result of items(), or None."""
    return next((i for i in result["items"] if i["uuid"] == uuid), None)


def cached_items(project_root: str | Path, hub, manifest_fn) -> dict[str, Any]:
    """items() cached until the hub's next state event for workspace, engine or config (FR-05)."""
    return _cache.get(project_root, hub, lambda: items(project_root, manifest_fn()))
