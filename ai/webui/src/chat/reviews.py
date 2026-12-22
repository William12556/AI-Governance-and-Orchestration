"""
Review cards of the planner chat (design-7d400678 §7.4 v1.9, §8.3, §9.1;
requirements FR-07-01, FR-07-05, CON-08, CON-09; change-6e97d1c0).

Events appended to a work item's planner session (never rewritten, NFR-05):

    {type: review, id: e-<8 hex>, review: {id: r-<8 hex>, uuid, stage,
     documents: [{path, committed}], findings: [linter lines], engine:
     {status, rc} | null, planner, state: open}, time}
                 opened by the operator's Review and approve (FR-02);
                 engine is set for a stage without evidence (acceptance,
                 FR-05); planner is false when no planner model was
                 configured, so the card says so
    {type: assessment, id, review: <r-id>, recommendation: approve | revise,
     assessment, time}
                 recorded by the planner's assess_approval tool (FR-03); a
                 later assessment replaces the earlier one on the card. It
                 approves nothing (CON-08).
    {type: approval, id, review: <r-id>, state: approved | failed, message,
     status_set, status_undone, time}
                 the result of the card's Approve (FR-04); approved closes
                 the review; status_undone (change-81d5b289, FR-08) is true
                 when a failed approval restored a status write (an older
                 event without it counts as false)
    {type: supersede, id, review: <r-id>, reason, time}
                 change-81d5b289 (FR-04): the content the review was opened
                 on changed, or the stage no longer needs approval; the
                 review is closed without approval

change-81d5b289 (FR-03): review.binding records the content a review was
opened on: {documents: {<path relative to ai/workspace/>: <blob hash>}}
(stages.stage_blobs, the rule approve.py binds approvals with) for a stage
with evidence; {engine: {status, rc}, files: {work-summary.txt: <blob hash
or None>, awaiting-approval.md: <blob hash or None>}} of the state folder
for a stage without evidence. changed() compares it with binding_of().

A review is open until an approval event with state approved or a supersede
event names it; approved wins when both exist.
This module writes only session files; services/approvals.py runs the
approval and approve.py alone writes ai/approvals.yaml.
"""

from __future__ import annotations

import re
import secrets
from pathlib import Path
from typing import Any

import engine_control
import paths
import plainfiles
import stages
from services import items as items_service
from services import writer

from chat import sessions

REVIEW_ID = re.compile(r"^r-[0-9a-f]{8}$")
RECOMMENDATIONS = ("approve", "revise")
MAX_ASSESSMENT_CHARS = 4000
OPEN, APPROVED, FAILED = "open", "approved", "failed"
SUPERSEDED = "superseded"  # change-81d5b289 (FR-04)
EVIDENCE_FILES = ("work-summary.txt", "awaiting-approval.md")  # change-81d5b289 (FR-03): state folder
NOT_REGULAR = "not a regular file"  # change-ee853b77 (FR-01): in place of a blob hash
NO_BINDING = "opened before document binding"
NOT_NEEDED = "the stage no longer needs approval"


def new_review_id() -> str:
    return f"r-{secrets.token_hex(4)}"


def request_message(stage: str, uuid: str, review_id: str) -> str:
    """The operator message that asks the planner for its assessment (FR-02)."""
    return (f"Please assess the {stage} stage of {uuid} for approval (review {review_id}) "
            f"and record it with assess_approval.")


# --- reading ---

def _review_events(events: list[dict]) -> dict[str, dict]:
    """r-id -> its review event."""
    out: dict[str, dict] = {}
    for e in events:
        r = e.get("review") if e.get("type") == "review" else None
        if isinstance(r, dict) and isinstance(r.get("id"), str):
            out.setdefault(r["id"], e)
    return out


def _latest(events: list[dict], kind: str) -> dict[str, dict]:
    """r-id -> the latest event of kind (assessment or approval) naming it."""
    out: dict[str, dict] = {}
    for e in events:
        if e.get("type") == kind and isinstance(e.get("review"), str):
            out[e["review"]] = e
    return out


def find(events: list[dict], review_id: str) -> dict | None:
    """The review mapping of review_id, or None."""
    found = _review_events(events).get(review_id)
    return found["review"] if found else None


def state(events: list[dict], review_id: str) -> str:
    """
    'approved' once an approval event with state approved names the review;
    else 'superseded' once a supersede event names it (change-81d5b289,
    FR-04); else 'open'.
    """
    superseded = False
    for e in events:
        if e.get("review") != review_id:
            continue
        if e.get("type") == "approval" and e.get("state") == APPROVED:
            return APPROVED
        if e.get("type") == "supersede":
            superseded = True
    return SUPERSEDED if superseded else OPEN


def open_review(events: list[dict], uuid: str, stage: str) -> dict | None:
    """The latest open review of uuid and stage among events, or None."""
    found = None
    for rid, e in _review_events(events).items():
        r = e["review"]
        if r.get("uuid") == uuid and r.get("stage") == stage and state(events, rid) == OPEN:
            found = r
    return found


def annotate(events: list[dict]) -> list[dict]:
    """
    events with each review event's review.state set to its current state,
    assessment set to its latest assessment and approval to its latest
    approval event (or None), superseded to {reason, time} of its supersede
    event (or None; change-81d5b289, FR-04); other events unchanged.
    """
    assessed = _latest(events, "assessment")
    approved = _latest(events, "approval")
    superseded = _latest(events, "supersede")
    out = []
    for e in events:
        r = e.get("review") if e.get("type") == "review" else None
        if isinstance(r, dict):
            rid = r.get("id")
            a, p, s = assessed.get(rid), approved.get(rid), superseded.get(rid)
            current = state(events, rid)
            approval = None
            if p:
                approval = {k: p.get(k) for k in ("state", "message", "status_set", "time")}
                approval["status_undone"] = bool(p.get("status_undone"))  # change-81d5b289 (FR-08)
            e = {**e, "review": {**r, "state": current},
                 "assessment": ({k: a.get(k) for k in ("recommendation", "assessment", "time")} if a else None),
                 "approval": approval,
                 "superseded": ({"reason": s.get("reason"), "time": s.get("time")}
                                if s and current == SUPERSEDED else None)}
        out.append(e)
    return out


def context_line(event: dict, reviews_by_id: dict[str, dict]) -> str | None:
    """
    The line an approval event puts at the start of the next operator
    message (FR-09): 'Approval of <stage> of <uuid>: approved' or
    '... failed: <reason>'. None for other events.
    """
    if event.get("type") != "approval":
        return None
    r = reviews_by_id.get(event.get("review")) or {}
    head = f"Approval of {r.get('stage') or '?'} of {r.get('uuid') or '?'}"
    if event.get("state") == APPROVED:
        return f"{head}: approved"
    reason = first_line(event.get("message"))
    return f"{head}: failed: {reason}".rstrip()


def reviews_by_id(events: list[dict]) -> dict[str, dict]:
    """r-id -> review mapping (for context_line)."""
    return {rid: e["review"] for rid, e in _review_events(events).items()}


def first_line(text: Any) -> str:
    return next((ln.strip() for ln in str(text or "").splitlines() if ln.strip()), "")


def open_all(store: Any) -> list[dict]:
    """
    Every open review of every session (FR-08): {session, id, uuid, stage,
    time}, oldest first. Reads only; blocking: run in a thread.
    """
    out: list[dict] = []
    for entry in store.entries():
        events, _ = store.visible(entry["id"])
        for rid, e in _review_events(events).items():
            if state(events, rid) == OPEN:
                r = e["review"]
                out.append({"session": entry["id"], "id": rid, "uuid": r.get("uuid"),
                            "stage": r.get("stage"), "time": e.get("time")})
    out.sort(key=lambda x: str(x.get("time") or ""))
    return out


# --- binding (change-81d5b289, FR-03) ---

def _file_hash(root: Path, path: Path) -> str | None:
    """
    The blob hash of an evidence file; None without one; NOT_REGULAR for a
    link, a file in a linked folder and no regular file, so that a file
    replaced by a link counts as changed (change-ee853b77, FR-01).
    """
    try:
        return stages.blob_hash_bytes(engine_control.read_state_file(path, root))
    except plainfiles.NotPlainError:
        return NOT_REGULAR
    except OSError:
        return None


def binding_of(project_root: str | Path, manifest: Any, item: dict, stage: str,
               report: Any = None) -> dict:
    """
    The current content of the item's stage (change-81d5b289, FR-03): for a
    stage with evidence {documents: stages.stage_blobs of the item's stages
    WorkItem}; for a stage without evidence {engine: {status, rc} of the
    state folder, files: {name: blob hash or None} of EVIDENCE_FILES}.
    report: a stages.scan result to reuse (scanned when None). Blocking; no
    model call (NFR-06).
    """
    root = Path(project_root)
    if manifest.stage(stage).evidence:
        report = report if report is not None else stages.scan(str(root), manifest)
        work_item = report.work_items.get(item["uuid"])
        try:
            documents = stages.stage_blobs(str(root), work_item, stage) if work_item else {}
        except OSError:  # a document removed meanwhile: the content changed
            documents = {}
        return {"documents": documents}
    folder = paths.state_dir(root)
    found = engine_control.engine_state(folder, project_root=root)
    return {"engine": {"status": found.get("status"), "rc": found.get("rc")},
            "files": {name: _file_hash(root, folder / name) for name in EVIDENCE_FILES}}


def changed(review: dict, current: dict) -> str | None:
    """
    None when the review's binding equals current, else the reason in one
    line (change-81d5b289, FR-03): 'changed: <names>', 'added: <names>',
    'removed: <names>' joined by '; ', 'engine state changed' or 'engine
    evidence changed'; NO_BINDING for a review without binding.
    """
    bound = review.get("binding")
    if not isinstance(bound, dict):
        return NO_BINDING
    if bound == current:
        return None
    if "documents" in bound or "documents" in current:
        before = bound.get("documents") if isinstance(bound.get("documents"), dict) else {}
        now = current.get("documents") or {}
        parts = []
        for label, names in (("changed", [n for n in set(now) & set(before) if now[n] != before[n]]),
                             ("added", list(set(now) - set(before))),
                             ("removed", list(set(before) - set(now)))):
            if names:
                parts.append(f"{label}: {', '.join(sorted(names))}")
        return "; ".join(parts) or "changed: binding"
    if bound.get("engine") != current.get("engine"):
        return "engine state changed"
    return "engine evidence changed"


# --- writing ---

def _event_id() -> str:
    return sessions.new_event_id()


def build_review(project_root: str | Path, manifest: Any, item: dict, stage: str,
                 planner: bool) -> dict:
    """
    The review mapping of a new review (FR-02): the stage's documents with
    their commit state (items.dirty_paths), the linter findings on them
    (writer.run_linter, writer.findings_on) and, for a stage without
    evidence, the engine state (engine_control.engine_state). Blocking.
    change-81d5b289 (FR-03): binding, the content the review is opened on
    (binding_of).
    """
    root = Path(project_root)
    docs = [d["path"].replace("\\", "/") for d in item.get("documents") or [] if d.get("stage") == stage]
    prefix = items_service._git_prefix(root)
    dirty = items_service.dirty_paths(root, prefix) if prefix is not None else set()
    documents = [{"path": p, "committed": prefix is not None and p not in dirty} for p in docs]
    findings: list[str] = []
    if docs:
        try:
            findings = writer.findings_on(writer.run_linter(root), docs)
        except writer.WriteError as e:
            findings = [e.message]  # the linter could not run; the card shows why
    engine = None
    if not manifest.stage(stage).evidence:
        found = engine_control.engine_state(paths.state_dir(root), project_root=root)
        engine = {"status": found.get("status"), "rc": found.get("rc")}
    return {"id": new_review_id(), "uuid": item["uuid"], "stage": stage, "documents": documents,
            "findings": findings, "engine": engine, "planner": planner, "state": OPEN,
            "binding": binding_of(root, manifest, item, stage)}


def record_review(store: Any, session_id: str, review: dict) -> dict:
    """Append the review event; returns it."""
    return store.append(session_id, {"type": "review", "id": _event_id(), "review": review})


def record_assessment(store: Any, session_id: str, arguments: Any) -> str:
    """
    assess_approval (FR-03): validate and append an assessment event for an
    open review of this session. Returns the tool result text; never writes
    a project file and never approves (CON-08).
    """
    if not isinstance(arguments, dict):
        return "Error: assess_approval: the arguments must be an object"
    rid = arguments.get("review")
    recommendation = arguments.get("recommendation")
    text = arguments.get("assessment")
    problems = []
    if not isinstance(rid, str) or not REVIEW_ID.match(rid):
        problems.append("review: must be a review id r-<8 hex>")
    if recommendation not in RECOMMENDATIONS:
        problems.append(f"recommendation: must be one of {', '.join(RECOMMENDATIONS)}")
    if not isinstance(text, str) or not text.strip():
        problems.append("assessment: must be a non-empty text")
    elif len(text) > MAX_ASSESSMENT_CHARS:
        problems.append(f"assessment: at most {MAX_ASSESSMENT_CHARS} characters ({len(text)} given)")
    if problems:
        return "Error: " + "; ".join(problems)
    with store._lock:
        events, _ = store.visible(session_id)
        if find(events, rid) is None:
            return f"Error: review {rid} is not a review of this session"
        if state(events, rid) != OPEN:
            return f"Error: review {rid} is {state(events, rid)}, not open"
        store.append(session_id, {"type": "assessment", "id": _event_id(), "review": rid,
                                  "recommendation": recommendation, "assessment": text})
    return f"Assessment recorded for review {rid}; the operator decides."


def record_approval(store: Any, session_id: str, review_id: str, state_: str, message: str,
                    status_set: dict | None, status_undone: bool = False) -> dict:
    """
    Append an approval event (FR-04); approved closes the review. Returns it.
    change-81d5b289 (FR-08): status_undone as approvals.approve() returned it.
    """
    return store.append(session_id, {"type": "approval", "id": _event_id(), "review": review_id,
                                     "state": state_, "message": message, "status_set": status_set,
                                     "status_undone": bool(status_undone)})


def supersede(store: Any, session_id: str, review_id: str, reason: str) -> dict:
    """
    Append a supersede event for the review (change-81d5b289, FR-04;
    NFR-05: the review event is never edited). Returns it.
    """
    return store.append(session_id, {"type": "supersede", "id": _event_id(), "review": review_id,
                                     "reason": reason})
