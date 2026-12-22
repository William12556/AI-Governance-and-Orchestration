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

change-4ada53af (FR-06, design §7.4 step 2): commit_first=(paths, message,
trailer) commits those paths (services/git.py commit_locked) after the
check and the re-scan and before step 2, under the same hold of
writer.LOCK, so the approval follows the commit with no write between them.
A failed commit raises ApprovalError 422 with git's first error line and
nothing is approved or written. The commit changes no blob hash, so the
review stays bound. The result then carries hash, the new commit.

change-a0ffeb1d (FR-03; audit-4ada53af F-06): on_commit(hash) is called
directly after that commit, so the caller records it whatever happens
later. A later failure, raised or returned, says 'the commit <short hash>
was made' in the first line of its message.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from services import git as git_service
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


def _with_commit(text: str, committed: str) -> str:
    """text with 'the commit <short hash> was made' added to its first line (change-a0ffeb1d, FR-03)."""
    first, *rest = text.splitlines() or ["the approval failed"]
    return "\n".join([f"{first.rstrip()}; the commit {committed[:7]} was made", *rest])


def approve(project_root: str | Path, manifest: Any, uuid: str, stage: str, *,
            check: Callable[[], None] | None = None, python: str | None = None,
            timeout: float | None = None, linter_timeout: float = writer.LINTER_TIMEOUT,
            commit_first: tuple[list[str], str, str | None] | None = None,
            on_commit: Callable[[str], None] | None = None) -> dict[str, Any]:
    """
    Run one approval (module docstring). Returns {state, message, status_set,
    status_undone} (change-81d5b289, FR-08), and hash with commit_first
    (change-4ada53af, FR-06); on_commit: module docstring (change-a0ffeb1d).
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
        committed = None
        if commit_first is not None:  # change-4ada53af (FR-06): the commit, then the approval
            paths, message, trailer = commit_first
            try:
                committed = git_service.commit_locked(root, paths, message, trailer)
            except git_service.GitError as e:
                raise ApprovalError(422, f"commit failed: {e}") from e
        if committed is None:
            return _after_check(root, manifest, uuid, stage, python, timeout, linter_timeout)
        try:  # change-a0ffeb1d (FR-03): the commit is recorded before anything that can fail
            if on_commit is not None:
                on_commit(committed)
            result = _after_check(root, manifest, uuid, stage, python, timeout, linter_timeout)
        except (ApprovalError, writer.WriteError) as e:
            e.message = _with_commit(e.message, committed)
            e.args = (e.message,)
            raise
        except Exception as e:  # noqa: BLE001 - reported to the operator with the commit
            raise ApprovalError(500, _with_commit(f"{type(e).__name__}: {e}", committed)) from e
        if result["state"] != "approved":
            result["message"] = _with_commit(result["message"], committed)
        return {**result, "hash": committed}


def _after_check(root: Path, manifest: Any, uuid: str, stage: str, python: str | None,
                 timeout: float | None, linter_timeout: float) -> dict[str, Any]:
    """Steps 2 to 4 of approve() (module docstring), writer.LOCK held; its result without hash."""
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
