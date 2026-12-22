"""
Status service of the Dashboard (design-7d400678 §7.1; requirements FR-08-01
to FR-08-04, read-only part; change-1577d969).

Engine and context budget from ai/core/src/engine_control.py, git counts
from git read commands (git status, git rev-list), and the Waiting for you
list, pipeline counts and notices from the work items service. No model
call (NFR-06), no write. Only what work item 1c can compute is returned:
no planner card, activity or proposals (operator decision 2026-12-03).

change-6e97d1c0 (FR-08, FR-08-02): after the approval and ready entries and
before the blocked entry, Waiting for you lists one review entry per open
review ({kind: review, uuid, text: 'Review open: <stage> of <uuid>
<title>'}) and one proposal entry per pending proposal ({kind: proposal,
uuid, path, text: 'Proposal pending: <doc> of <uuid or new work
item>'}), read from the chat session files. Those entries are not cached
(a session change is not a workspace, engine or config event); they are
added to the cached result on each call.

change-94f50b11 (FR-04): review entries also carry review (the r-id) and
proposal entries proposal (the p-id), so the Dashboard can open the card.

change-9796bd57 (FR-03): git_info adds error to its result when git cannot
run ('git could not be run') or fails for a reason other than a missing
repository (git's first error line); a missing repository has no error.

change-c797fb0f (FR-04): the rev-parse call runs with LC_ALL=C and
LANGUAGE=C, so 'not a git repository' is git's English text in any locale.

change-4ada53af (FR-08): rc1_entries() adds, before the uncommitted and
unpushed entries, {kind: stopped, text: 'Engine run stopped: <task>'} when
the engine state is stopped, and {kind: git, text: 'Rebase stopped: ...'}
for a stopped rebase, else {kind: git, text: 'Branch diverged: ...'} (change-a0ffeb1d FR-04) when the
branch and its upstream have diverged (both ahead and behind after the last
fetch), the state in which a push is rejected. They are computed on each
call (git state is read with services/git.py), like the session entries.

change-9d647a8e (FR-07): test_line() states the latest test run of a work
item ('Tests: <passed> passed, <failed> failed (<date>)' or 'Tests: none
recorded'); with_test_lines() adds it as tests to each review entry of an
acceptance stage (approval, no evidence, no gates), for the Dashboard's
review card. New functions only; dashboard() is unchanged.

change-af917615 (FR-03): without_paused() leaves the ready entries of
paused work items (services/tasks.py paused_map) out of Waiting for you; it
wraps the existing list in dashboard() and cached_dashboard(), whose
entries are otherwise unchanged. The register is read on each call.

change-3a3db5d6 (FR-09; FR-08-04): a notice names each open work item whose
current stage has a document with a status that neither completes the stage nor
waits for the approval. (FR-09; FR-14-01): compliance() gives the findings of
the governance linter on the open documents of the workspace.

change-3a3db5d6 (FR-01): project_summary() is the text of 'Summarise the
project': open work items, Waiting for you, engine and git, from the same
cached results, without a model call.

change-3a3db5d6 (FR-04): approval entries carry stage; after the document
proposals, session_entries() adds one card entry per pending commit, task,
dispositions and audit-index proposal ({kind: card, session, proposal,
text}) and then one audit entry per open audit report ({kind: audit,
report, text}); the reports are read once per generation of the hub.
"""

from __future__ import annotations

import datetime
import threading
import time
from pathlib import Path
from typing import Any

import engine_control
import paths
from chat import proposals, reviews, sessions
from services import Cache
from services import audits as audits_service  # change-3a3db5d6 (FR-04)
from services import git as git_service  # change-4ada53af (FR-08)
from services import items as items_service
from services import tasks as tasks_service  # change-af917615 (FR-03)
from services import writer  # change-3a3db5d6 (FR-09)
from services.activity import one_line  # change-3a3db5d6 (FR-01)

BUDGET_NOTICE_PCT = 80
GIT_C_LOCALE = {"LC_ALL": "C", "LANGUAGE": "C"}  # change-c797fb0f (FR-04)
# change-3a3db5d6 (FR-01): the project summary
SUMMARY_HEAD = "Project summary (computed by the GUI from the project files; no model call)"
SUMMARY_ITEMS = 20         # lines per list
SUMMARY_LINE_CHARS = 200
COMPLIANCE_MAX = 10  # change-3a3db5d6 (FR-09): findings shown

_audit_cache = Cache()  # change-3a3db5d6 (FR-04)
_cache = Cache()
_compliance_lock = threading.Lock()
_compliance: dict[str, tuple[tuple, dict[str, Any]]] = {}  # project -> (stamp, result)


def git_info(project_root: str | Path) -> dict[str, Any]:
    """
    {repository, changed (git status --porcelain entries), unpushed
    (@{upstream}..HEAD or None)}. change-9796bd57 (FR-03): without a
    repository, error is added when git cannot run or fails for a reason
    other than 'not a git repository'. change-c797fb0f (FR-04): the
    rev-parse call runs in the C locale, so that text is git's English one.
    """
    proc = items_service.run_git(project_root, "rev-parse", "--is-inside-work-tree", env=GIT_C_LOCALE)
    none = {"repository": False, "changed": 0, "unpushed": None}
    if proc is None:
        return {**none, "error": "git could not be run"}
    if proc.returncode != 0:
        stderr = proc.stderr or ""
        if "not a git repository" in stderr.lower():
            return none
        first = next((ln.strip() for ln in stderr.splitlines() if ln.strip()), "")
        return {**none, "error": first[:200] if first else f"git failed with exit status {proc.returncode}"}
    if proc.stdout.strip() != "true":
        return none
    status = items_service.run_git(project_root, "status", "--porcelain")
    changed = len([ln for ln in status.stdout.splitlines() if ln.strip()]) \
        if status is not None and status.returncode == 0 else 0
    ahead = items_service.run_git(project_root, "rev-list", "--count", "@{upstream}..HEAD")
    unpushed = None
    if ahead is not None and ahead.returncode == 0 and ahead.stdout.strip().isdigit():
        unpushed = int(ahead.stdout.strip())
    return {"repository": True, "changed": changed, "unpushed": unpushed}


def _label(item: dict[str, Any]) -> str:
    return f"{item['uuid']} {item['title']}".rstrip()


def _days_since(iso: str, now: float) -> int:
    return int((now - datetime.datetime.fromisoformat(iso).timestamp()) // 86400)


CARD_ITEM_CHARS = 80


def card_text(proposal: dict[str, Any]) -> str:
    """The Waiting for you text of a pending proposal that is decided on its chat card (change-3a3db5d6, FR-04)."""
    kind = proposal.get("kind")
    if kind == proposals.COMMIT_KIND:
        return f"Commit message pending: {len(proposal.get('paths') or [])} file(s)"
    if kind == proposals.TASK_KIND:
        return f"Task register entry pending: {one_line(proposal.get('item') or '', CARD_ITEM_CHARS)}"
    if kind == proposals.DISPOSITIONS_KIND:
        return f"Audit dispositions pending: {one_line(Path(str(proposal.get('report') or '')).name)}"
    return f"Audit index pending: {one_line(proposal.get('target') or '')}"


def audit_entries(project_root: str | Path, hub=None) -> list[dict[str, Any]]:
    """
    One entry per open audit report (change-3a3db5d6, FR-04): its findings
    without a disposition, that it can be closed, or that it is not valid
    UTF-8 and takes no disposition. With a hub the reports are read once per
    generation. Blocking.
    """
    def read() -> list[dict[str, Any]]:
        out = []
        for report in audits_service.reports(project_root):
            if report["status"] != "open":
                continue
            left = len(report["open"])
            if audits_service.NOT_UTF8 in report["warnings"]:
                state = "dispositions cannot be recorded; see the report"
            else:
                state = f"{left} finding(s) without a disposition" if left else "ready to close"
            name = one_line(report["id"].removeprefix("audit-"), CARD_ITEM_CHARS)
            out.append({"kind": "audit", "report": report["path"], "text": f"Audit {name}: {state}"})
        return out
    return read() if hub is None else _audit_cache.get(project_root, hub, read)


def session_entries(project_root: str | Path, manifest, work: dict[str, Any], hub=None) -> list[dict[str, Any]]:
    """
    The review and proposal entries of Waiting for you (change-6e97d1c0,
    FR-08): open reviews oldest first, then pending proposals newest first,
    then the card proposals and the open audits (change-3a3db5d6, FR-04).
    Without a sessions folder only the audits.
    """
    audits = audit_entries(project_root, hub)
    if not (Path(project_root) / sessions.SESSIONS_REL).is_dir():
        return audits
    store = sessions.SessionStore(project_root)
    out: list[dict[str, Any]] = []
    for r in reviews.open_all(store):
        it = items_service.find(work, r["uuid"]) if r.get("uuid") else None
        label = _label(it) if it else str(r.get("uuid") or "")
        # change-94f50b11 (FR-04): review id for the card focus
        out.append({"kind": "review", "uuid": r["uuid"], "review": r["id"],
                    "text": f"Review open: {r['stage']} of {label}"})
    for p in proposals.pending_all(store, project_root, manifest):
        # change-94f50b11 (FR-04): proposal id for the card focus
        out.append({"kind": "proposal", "uuid": p.get("uuid"), "path": p.get("path"), "proposal": p.get("id"),
                    "text": f"Proposal pending: {p.get('doc')} of {p.get('uuid') or 'new work item'}"})
    for card in proposals.pending_cards(store):  # change-3a3db5d6 (FR-04)
        out.append({"kind": "card", "session": card["session"], "proposal": card["proposal"].get("id"),
                    "text": card_text(card["proposal"])})
    return out + audits


def with_session_entries(result: dict[str, Any], entries: list[dict[str, Any]]) -> dict[str, Any]:
    """result with entries inserted in waiting after the approval and ready entries (change-6e97d1c0)."""
    if not entries:
        return result
    waiting = list(result["waiting"])
    at = next((i for i, w in enumerate(waiting) if w["kind"] not in ("approval", "ready")), len(waiting))
    return {**result, "waiting": waiting[:at] + entries + waiting[at:]}


def dashboard(project_root: str | Path, manifest, work: dict[str, Any] | None = None,
              now: float | None = None) -> dict[str, Any]:
    """
    Engine, budget, git, waiting, pipeline and notices. work is a result of
    items_service.items(); computed when not given. change-6e97d1c0: the
    review and proposal entries of the chat sessions are included.
    """
    work = items_service.items(project_root, manifest) if work is None else work
    return without_paused(with_rc1_entries(with_session_entries(_dashboard(project_root, manifest, work, now),
                                                                session_entries(project_root, manifest, work)),
                                           rc1_entries(project_root)),  # change-4ada53af (FR-08)
                          tasks_service.paused_map(project_root, manifest))  # change-af917615 (FR-03)


def _dashboard(project_root: str | Path, manifest, work: dict[str, Any],
               now: float | None = None) -> dict[str, Any]:
    """dashboard() without the session entries (the cached part)."""
    now = time.time() if now is None else now
    state_dir = paths.state_dir(project_root)
    engine = engine_control.engine_state(state_dir, project_root=project_root)  # change-ee853b77 (FR-01)
    budget = engine_control.read_budget(state_dir, project_root=project_root)
    git = git_info(project_root)
    all_items = work["items"]
    # change-b572aa29: closed items add no Waiting for you entry and no notice.
    open_items = [it for it in all_items if not it["closed"]]

    waiting: list[dict[str, Any]] = []
    for it in open_items:
        na = it["next_action"]
        if na["who"] == "You" and na["what"].startswith("approve "):
            stage = na["what"][len("approve "):]
            waiting.append({"kind": "approval", "uuid": it["uuid"], "stage": stage,  # change-3a3db5d6 (FR-04)
                            "text": f"Approve {stage} of {_label(it)}"})
    for it in open_items:
        na = it["next_action"]
        if na["who"] == "Engine" and na["what"] == "run the loop":
            waiting.append({"kind": "ready", "uuid": it["uuid"], "text": f"Ready to run: {_label(it)}"})
    if engine["status"] == "blocked":
        # without a run record no task is named (engine_control: task_ref None)
        ref = f": {engine['task_ref']}" if engine["task_ref"] else ""
        waiting.append({"kind": "blocked", "text": f"Engine run BLOCKED{ref}"})
    if git["changed"] > 0:
        waiting.append({"kind": "uncommitted", "text": f"{git['changed']} uncommitted changes"})
    if git["unpushed"]:
        waiting.append({"kind": "unpushed", "text": f"{git['unpushed']} commits not pushed"})

    pipeline = [{"stage": st.id, "count": sum(1 for it in open_items if it["current_stage"] == st.id)}
                for st in manifest.stages]
    pipeline.append({"stage": "complete",
                     "count": sum(1 for it in open_items if it["current_stage"] is None)})

    notices: list[str] = []
    pct = budget["initial_pct"]
    if pct is not None and pct >= BUDGET_NOTICE_PCT:
        notices.append(f"Engine context budget at {pct:g} %")
    for it in open_items:
        if it["inactive"] and it["last_activity"]:
            notices.append(f"{_label(it)}: no activity for {_days_since(it['last_activity'], now)} days")
    notices.extend(incomplete_statuses(manifest, open_items))  # change-3a3db5d6 (FR-09)
    for it in open_items:
        notices.extend(it["anomalies"])
    notices.extend(work["warnings"])

    return {"engine": engine, "budget": budget, "git": git, "waiting": waiting,
            "pipeline": pipeline, "notices": notices}


def incomplete_statuses(manifest, open_items: list[dict[str, Any]]) -> list[str]:
    """
    One line per open work item whose current stage has an open document with
    a status that does not complete the stage (change-3a3db5d6, FR-09;
    requirement FR-08-04). None while the stage waits for your approval, which
    Waiting for you lists.
    """
    out = []
    for it in open_items:
        stage = it["current_stage"]
        evidence = manifest.stage(stage).evidence if stage else None
        if not evidence or not evidence.get("status_field") or stage in it["approvals"]:
            continue
        found = [d["status"] for d in it["documents"] if d["stage"] == stage and not d["closed"]]
        if found and not any(s in evidence["complete_statuses"] for s in found):
            out.append(f"{_label(it)}: {stage} document status incomplete ({found[0]})")
    return out


def compliance(project_root: str | Path) -> dict[str, Any]:
    """
    {findings, more, error}: the lines of ai/engine/src/linter.py on the open
    documents of ai/workspace/, errors first, at most COMPLIANCE_MAX, and how
    many more there are (change-3a3db5d6, FR-09; requirement FR-14-01). error
    is set when the linter cannot run. It runs again only after a file of the
    workspace changed. Read-only, no model call. Blocking.
    """
    root = Path(project_root)
    workspace = root / writer.WORKSPACE_REL
    if not workspace.is_dir():
        return {"findings": [], "more": 0, "error": None}
    with _compliance_lock:  # one linter process at a time
        stamp = []
        for path in sorted(workspace.rglob("*")):
            try:
                found = path.lstat()
            except OSError:  # removed meanwhile
                continue
            stamp.append((str(path), found.st_mtime_ns, found.st_size))
        key = str(root.absolute())
        last = _compliance.get(key)
        if last is not None and last[0] == tuple(stamp):
            return last[1]
        try:
            lines = [" ".join(ln.split()) for ln in writer.run_linter(root) if "/closed/" not in ln]
            lines.sort(key=lambda ln: not ln.startswith("ERROR"))
            result = {"findings": lines[:COMPLIANCE_MAX], "more": max(0, len(lines) - COMPLIANCE_MAX), "error": None}
        except writer.WriteError as e:
            result = {"findings": [], "more": 0, "error": e.message}
        _compliance[key] = (tuple(stamp), result)
        return result


def cached_dashboard(project_root: str | Path, hub, manifest_fn) -> dict[str, Any]:
    """
    dashboard() cached until the hub's next state event for workspace, engine
    or config (FR-05); change-6e97d1c0: the session entries are read on each call.
    """
    manifest = manifest_fn()
    work = items_service.cached_items(project_root, hub, lambda: manifest)
    base = _cache.get(project_root, hub, lambda: _dashboard(project_root, manifest, work))
    entries = session_entries(project_root, manifest, work, hub)  # change-3a3db5d6 (FR-04): hub for the audits
    return without_paused(with_rc1_entries(with_session_entries(base, entries),
                                           rc1_entries(project_root)),  # change-4ada53af (FR-08)
                          tasks_service.paused_map(project_root, manifest))  # change-af917615 (FR-03)


# --- change-4ada53af (FR-08): stopped engine run, push rejected, rebase stopped ---

def rc1_entries(project_root: str | Path) -> list[dict[str, Any]]:
    """
    The stopped and git entries of Waiting for you (module docstring). No
    entry outside a git repository or when git cannot run. Blocking.
    """
    out: list[dict[str, Any]] = []
    engine = engine_control.engine_state(paths.state_dir(project_root), project_root=project_root)  # change-ee853b77
    if engine.get("status") == "stopped":
        task = engine.get("task_ref")  # without a run record no task is named, as for blocked
        out.append({"kind": "stopped", "text": f"Engine run stopped: {task}" if task else "Engine run stopped"})
    try:
        git_service.toplevel(project_root)
        rebase = git_service.rebase_state(project_root)
        if rebase["active"]:
            files = ", ".join(rebase["conflicts"])
            out.append({"kind": "git", "text": f"Rebase stopped: conflict in {files}" if files
                        else "Rebase stopped"})
        else:
            remote = git_service.ahead_behind(project_root)
            if remote["upstream"] and remote["ahead"] and remote["behind"]:
                out.append({"kind": "git", "text": f"Branch diverged: {remote['upstream']} has {remote['behind']} "
                                                   f"commits this branch does not have; pull (rebase), then push"})
    except git_service.GitError:
        pass
    return out


def with_rc1_entries(result: dict[str, Any], entries: list[dict[str, Any]]) -> dict[str, Any]:
    """result with entries inserted in waiting before the uncommitted and unpushed entries (FR-08)."""
    if not entries:
        return result
    waiting = list(result["waiting"])
    at = next((i for i, w in enumerate(waiting) if w["kind"] in ("uncommitted", "unpushed")), len(waiting))
    return {**result, "waiting": waiting[:at] + entries + waiting[at:]}


# --- change-9d647a8e (FR-07): the test line of an acceptance review ---

def test_line(project_root: str | Path, uuid: str) -> str:
    """The latest test run of uuid (services/tests.py records, newest first) as one line."""
    from services import tests as tests_service  # imported on use: the status module loads as before
    found = tests_service.runs(project_root, uuid)
    if not found:
        return "Tests: none recorded"
    run = found[0]
    counts = run.get("counts") or {}
    date = str(run.get("ended") or run.get("started") or "")[:10]
    return f"Tests: {counts.get('passed') or 0} passed, {counts.get('failed') or 0} failed ({date})"


def acceptance_stages(manifest) -> set[str]:
    """Stage ids approved by the operator without a document or gates: the acceptance stage(s)."""
    return {st.id for st in manifest.stages if st.approval and not st.evidence and not st.gates}


def with_test_lines(result: dict[str, Any], project_root: str | Path, manifest) -> dict[str, Any]:
    """
    result with tests (test_line) on each review entry whose open review is of
    an acceptance stage (change-9d647a8e, FR-07). Blocking.
    """
    accept = acceptance_stages(manifest)
    wanted = [w for w in result["waiting"] if w.get("kind") == "review" and w.get("uuid")]
    if not wanted or not accept or not (Path(project_root) / sessions.SESSIONS_REL).is_dir():
        return result
    stage_of = {r["id"]: r.get("stage") for r in reviews.open_all(sessions.SessionStore(project_root))}
    waiting = [{**w, "tests": test_line(project_root, w["uuid"])}
               if w in wanted and stage_of.get(w.get("review")) in accept else w
               for w in result["waiting"]]
    return {**result, "waiting": waiting}


# --- change-af917615 (FR-03): paused work items ---

def without_paused(result: dict[str, Any], paused: dict[str, str]) -> dict[str, Any]:
    """result without the ready entries of the paused work items (uuid -> status); others unchanged."""
    if not paused:
        return result
    waiting = [w for w in result["waiting"] if not (w["kind"] == "ready" and w.get("uuid") in paused)]
    if len(waiting) == len(result["waiting"]):
        return result
    return {**result, "waiting": waiting}


# --- change-3a3db5d6 (FR-01): the project summary ---

def _summary_list(lines: list[str]) -> list[str]:
    """At most SUMMARY_ITEMS lines, then '… and <n> more'."""
    more = len(lines) - SUMMARY_ITEMS
    return lines[:SUMMARY_ITEMS] + ([f"… and {more} more"] if more > 0 else [])


def _in_screen_order(open_items: list[dict[str, Any]], manifest) -> list[dict[str, Any]]:
    """The order of the Work items screen: current stage (manifest order), last activity, uuid."""
    rank = {st.id: i for i, st in enumerate(manifest.stages)}

    def key(it: dict[str, Any]) -> tuple:
        last = it.get("last_activity")
        return (rank.get(it["current_stage"], len(rank)),
                -(datetime.datetime.fromisoformat(last).timestamp() if last else 0), it["uuid"])
    return sorted(open_items, key=key)


def project_summary(project_root: str | Path, hub, manifest_fn) -> str:
    """
    The summary of the project (change-3a3db5d6, FR-01): the open work items
    with their stage and next action, Waiting for you, the engine and git.
    hub None: computed without the caches. Read-only, no model call. Blocking.
    """
    manifest = manifest_fn()
    if hub is None:
        work = items_service.items(project_root, manifest)
        dash = dashboard(project_root, manifest, work)
    else:
        work = items_service.cached_items(project_root, hub, lambda: manifest)
        dash = cached_dashboard(project_root, hub, lambda: manifest)
    open_items = _in_screen_order([it for it in work["items"] if not it["closed"]], manifest)
    counts = ", ".join(f"{p['stage']} {p['count']}" for p in dash["pipeline"])
    lines = [SUMMARY_HEAD, "", f"Open work items: {len(open_items)} ({counts})"]
    rows = []
    for it in open_items:
        na = it["next_action"]
        what = f"{na['who']}: {na['what']}" if na["who"] else na["what"]
        rows.append(f"{_label(it)}: {it['current_stage'] or 'complete'}, next: {what}")
    lines += _summary_list(rows)
    lines += ["", f"Waiting for you: {len(dash['waiting'])}"]
    lines += _summary_list([w["text"] for w in dash["waiting"]])
    engine, git = dash["engine"], dash["git"]
    lines += ["", f"Engine: {engine['status']}" + (f" ({engine['task_ref']})" if engine.get("task_ref") else "")]
    if git["repository"]:
        ahead = "no upstream" if git["unpushed"] is None else f"{git['unpushed']} commits not pushed"
        name = git_service.branch(project_root) or "detached HEAD"
        lines.append(f"Git: branch {name}, {git['changed']} changed, {ahead}")
    else:
        lines.append("Git: unavailable" if git.get("error") else "Git: not a git repository")
    return "\n".join(one_line(ln, SUMMARY_LINE_CHARS) if ln else "" for ln in lines)
