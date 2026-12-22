"""
Remediation of the audits of 2026-12-22, engine and core part (change-9dac8a16
FR-02, FR-03, FR-07; prompt-9dac8a16 R5, R14 and the core part of R6).

No network, no model; the process of a run is this process or a dummy pid.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import scope as S
from test_audit_run_scope import NEW, OLD, PROMPT, TARGETS, _archive, _task
from test_audit_run_scope import engine_logger, run  # noqa: F401 - fixtures

AUDIT = "ai/workspace/audit"


# --- R5 (FR-02; audit-6a18c2a1 F-01): the worker and the audit records ---

@pytest.fixture
def records(project):
    (project / AUDIT / "closed").mkdir(parents=True)
    (project / AUDIT / "audit-1a2b3c4d-report.md").write_text(OLD)
    (project / AUDIT / "closed" / "audit-0a0b0c0d-report.md").write_text(OLD)
    (project / "ai" / "audit-notes").mkdir()
    (project / "ai" / "link").symlink_to(project / AUDIT)
    return project


def check(root: Path, tool: str, arguments: dict, files=(), writable=None):
    """scope.check as run_phase calls it; writable None: a task without a write scope."""
    state = str(root / "ai" / "state")
    scope = None if writable is None else S.build_write_scope(str(root), list(files), list(writable), state)
    return S.check(tool, arguments, str(root), scope, S.signal_files(state), S.record_folders(str(root)))


REPORT = f"{AUDIT}/audit-1a2b3c4d-report.md"
REFUSED = [
    ("write_file", {"path": REPORT}, REPORT),
    ("write_file", {"path": f"{AUDIT}/new.md"}, f"{AUDIT}/new.md"),
    ("edit_file", {"path": REPORT, "edits": []}, REPORT),
    ("move_file", {"source": REPORT, "destination": "src/x.md"}, REPORT),
    ("move_file", {"source": "src/x.md", "destination": f"{AUDIT}/x.md"}, f"{AUDIT}/x.md"),
    ("delete_file", {"path": f"{AUDIT}/closed/audit-0a0b0c0d-report.md"},
     f"{AUDIT}/closed/audit-0a0b0c0d-report.md"),
    ("delete", {"paths": ["src/x.md", f"{AUDIT}/closed"]}, f"{AUDIT}/closed"),
    ("delete", {"path": AUDIT}, AUDIT),
    ("replace_text", {"path": AUDIT}, AUDIT),
    ("move_file", {"source": "ai/workspace", "destination": "src/w"}, "ai/workspace"),
    ("delete", {"path": "ai/workspace"}, "ai/workspace"),
    ("write_file", {"path": "AI/Workspace/AUDIT/audit-1a2b3c4d-report.md"},
     "AI/Workspace/AUDIT/audit-1a2b3c4d-report.md"),
    ("write_file", {"path": f"src/../{REPORT}"}, f"src/../{REPORT}"),
    ("write_file", {"path": "ai/link/audit-1a2b3c4d-report.md"}, "ai/link/audit-1a2b3c4d-report.md"),
    ("create_directory", {"path": f"{AUDIT}/closed/x"}, f"{AUDIT}/closed/x"),
]


@pytest.mark.parametrize("writable", [None, ["ai/workspace/", "src/"], ["./"]], ids=["no-scope", "workspace", "root"])
@pytest.mark.parametrize("tool, arguments, named", REFUSED, ids=lambda v: v if isinstance(v, str) else "")
def test_r5_worker_writes_no_audit_records(records, tool, arguments, named, writable):
    if writable and "src/" in writable and named.startswith("AI/"):
        writable = [*writable, "AI/Workspace/"]  # another folder on a case-sensitive volume
    violation = check(records, tool, arguments, writable=writable)
    assert violation is not None and violation.path == named
    assert violation.message == (f"write refused: {named} belongs to the audit records; "
                                 "only the engine and the GUI write there")


@pytest.mark.parametrize("tool, arguments", [
    ("create_directory", {"path": AUDIT}), ("mkdir", {"path": "ai/workspace"}), ("read_file", {"path": REPORT}),
    ("write_file", {"path": "ai/audit-notes/x.md"}), ("write_file", {"path": f"{AUDIT}-notes.md"}),
    ("write_file", {"path": "ai/workspace/trace/x.md"})])
def test_r5_other_calls_are_allowed(records, tool, arguments):
    assert check(records, tool, arguments) is None


def test_r5_a_deliverable_in_the_folder(records):
    for name in ("audit-1a2b3c4d-report.md", "new.md"):
        rel = f"{AUDIT}/{name}"
        for tool, arguments in [("write_file", {"path": rel}), ("edit_file", {"path": str(records / rel)}),
                                ("delete_file", {"path": rel})]:
            assert check(records, tool, arguments, [rel], ["ai/workspace/"]) is None
        other = check(records, "write_file", {"path": f"{AUDIT}/other.md"}, [rel], ["ai/workspace/"])
        assert other is not None and other.reason == "audit records"
    # a declared folder is not a declared file, and outside writable_paths the write scope refuses as before
    assert check(records, "write_file", {"path": REPORT}, [AUDIT], ["ai/workspace/"]).reason == "audit records"
    assert check(records, "write_file", {"path": REPORT}, ["src/a.py"], []).reason == "outside the declared scope"


def test_r5_a_linked_audit_folder(project):
    real = project / "ai" / "records"
    real.mkdir()
    (project / "ai" / "workspace").mkdir()
    (project / AUDIT).symlink_to(real)
    for tool, path in [("write_file", f"{AUDIT}/x.md"), ("write_file", "ai/records/x.md"), ("delete", AUDIT),
                       ("delete", "ai/workspace")]:
        assert check(project, tool, {"path": path}).reason == "audit records", path


def test_r5_default_arguments_as_before(records, orch):
    assert orch._validate_write_scope("write_file", {"path": REPORT}, str(records)) is None


def test_r5_worker_run_with_a_writable_workspace(project, run, orch, monkeypatch):  # noqa: F811
    """run_phase passes the folder: writable_paths that hold it do not open it."""
    real = S.build_write_scope
    monkeypatch.setattr(orch.S, "build_write_scope",
                        lambda root, files, writable, state: real(root, files, [*writable, "ai/workspace/"], state))
    refused, log, scope = run(_task(project, PROMPT, "prompt-1a2b3c4d-x.md"), audit=False, mode="worker")
    assert TARGETS[2] in refused and (project / TARGETS[2]).read_text() == OLD
    assert f"write rejected tool=write_file path={TARGETS[2]} reason=audit records" in log
    assert (project / "src" / "a.py").read_text() == NEW


def test_r5_worker_run_whose_deliverable_is_an_audit_record(project, run):  # noqa: F811
    refused, _, _ = run(_task(project, PROMPT.replace("src/a.py", TARGETS[2]), "prompt-1a2b3c4d-x.md"), audit=False)
    assert TARGETS[2] not in refused and (project / TARGETS[2]).read_text() == NEW


def test_r5_the_engine_archives_as_before(orch, project):
    assert _archive(orch, project, b"# Report\n") == (b"# Report\n", [])
