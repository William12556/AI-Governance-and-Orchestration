"""
Approvals of the web GUI (design-7d400678 §7.4 v1.9; requirements FR-07-01,
FR-07-02, FR-07-04, FR-07-05, CON-08, NFR-05; change-6e97d1c0).

approve() runs one approval of an open review, holding writer.LOCK from the
validation to the end of approve.py or the undo:

1. check(), when given (the review is still open in its session), and a
   re-scan of the work item: the stage must still need approval (409);
2. when the stage's document kind has approval_status from/to and the open
   document's status is from, set it to to through the writer's revision
   path (writer.complete_status_locked: version_history entry, linter; a
   linter ERROR raises WriteError 422 and nothing else is done);
3. run '<python> ai/engine/src/approve.py <uuid> <stage>' from the project
   root (timeout APPROVE_TIMEOUT s). The GUI imports no engine code;
   approve.py alone writes and commits ai/approvals.yaml and restores it
   itself when git fails;
4. exit 0: {state: approved, message: stdout, status_set, status_undone:
   False}. Exit not 0, a timeout or a failure to start: the status write is
   undone (previous bytes through write_atomic) and {state: failed, message:
   stderr or the reason, status_set: None, status_undone} is returned;
   status_undone is True only when a status write was restored
   (change-81d5b289, FR-08; audit-6e97d1c0 F-01).

Nothing here is offered to the planner (CON-08): only the operator's
POST /api/approvals reaches it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from services import items as items_service
from services import writer

APPROVE_REL = "ai/engine/src/approve.py"
APPROVE_TIMEOUT = 120.0


class ApprovalError(Exception):
    """A refused or failed approval: HTTP status, message and the approve.py output (if any)."""

    def __init__(self, status: int, message: str, output: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.output = output


def stage_kind(manifest: Any, stage: str) -> str | None:
    """The document kind of the stage's evidence (its prefix), or None for a stage without evidence."""
    ev = manifest.stage(stage).evidence or {}
    return next((kind for kind, spec in manifest.documents.items()
                 if ev.get("prefix") and spec.prefix == ev["prefix"]), None)


def run_approve(project_root: str | Path, uuid: str, stage: str, python: str | None = None,
                timeout: float | None = None) -> tuple[bool, str]:
    """
    (ok, text) of approve.py: stdout on exit 0, else stderr (or the reason it
    did not run). timeout None: APPROVE_TIMEOUT, read at call time.
    """
    timeout = APPROVE_TIMEOUT if timeout is None else timeout
    try:
        proc = subprocess.run([python or sys.executable, APPROVE_REL, uuid, stage], cwd=str(project_root),
                              capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"approve.py did not finish within {timeout:g} s"
    except OSError as e:
        return False, f"approve.py could not run: {e.strerror or e}"
    if proc.returncode == 0:
        return True, proc.stdout.strip()
    return False, (proc.stderr.strip() or proc.stdout.strip() or f"approve.py exit status {proc.returncode}")


def approve(project_root: str | Path, manifest: Any, uuid: str, stage: str, *,
            check: Callable[[], None] | None = None, python: str | None = None,
            timeout: float | None = None, linter_timeout: float = writer.LINTER_TIMEOUT) -> dict[str, Any]:
    """
    Run one approval (module docstring). Returns {state, message, status_set,
    status_undone} (change-81d5b289, FR-08).
    Raises ApprovalError (409: the stage no longer needs approval; 404:
    unknown work item) or WriteError (422: linter ERROR on the status
    change), with nothing written.
    """
    root = Path(project_root)
    with writer.LOCK:
        if check is not None:
            check()
        found = items_service.item(root, manifest, uuid)
        if found is None:
            raise ApprovalError(404, f"work item {uuid}: not found")
        if stage not in found["approvals"]:
            raise ApprovalError(409, f"{uuid} {stage}: the stage no longer needs approval")
        kind = stage_kind(manifest, stage)
        completed = (writer.complete_status_locked(root, manifest, kind, uuid, timeout=linter_timeout)
                     if kind else None)
        status_set, before = completed if completed else (None, None)
        try:
            ok, text = run_approve(root, uuid, stage, python, timeout)
        except BaseException:
            if status_set is not None:
                writer.restore(root, status_set["path"], before)
            raise
        if ok:
            return {"state": "approved", "message": text, "status_set": status_set, "status_undone": False}
        if status_set is not None:
            writer.restore(root, status_set["path"], before)
        return {"state": "failed", "message": text, "status_set": None,
                "status_undone": status_set is not None}  # change-81d5b289 (FR-08)
