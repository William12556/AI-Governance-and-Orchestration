"""
Remediation of the audits of 2026-12-22, engine and core part (change-9dac8a16
FR-02, FR-03, FR-07; prompt-9dac8a16 R5, R14 and the core part of R6).

No network, no model; the process of a run is this process or a dummy pid.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

import engine_control
import plainfiles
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


@pytest.mark.parametrize("mode", ["worker", "loop"])
@pytest.mark.parametrize("inline", [True, False], ids=["text", "file"])
def test_r5_free_text_run(project, run, mode, inline):  # noqa: F811
    """A run without a write scope writes in the project, not in the audit records (audit-6a18c2a1 F-01)."""
    task = "write the report" if inline else _task(project, "# A task\n", "notes.md")
    refused, log, scope = run(task, audit=False, mode=mode)
    assert scope is None and refused == [TARGETS[2]]
    assert [(project / rel).read_text() for rel in TARGETS] == [NEW, NEW, OLD, NEW]
    assert log.count(f"write rejected tool=write_file path={TARGETS[2]} reason=audit records") == 1


def test_r5_worker_run_whose_deliverable_is_an_audit_record(project, run):  # noqa: F811
    refused, _, _ = run(_task(project, PROMPT.replace("src/a.py", TARGETS[2]), "prompt-1a2b3c4d-x.md"), audit=False)
    assert TARGETS[2] not in refused and (project / TARGETS[2]).read_text() == NEW


def test_r5_the_engine_archives_as_before(orch, project):
    assert _archive(orch, project, b"# Report\n") == (b"# Report\n", [])


# --- R6 (FR-03; audit-a0ffeb1d F-02): run logs and state files behind links ---

STAMP = "2026-12-22 10:00:00,000 INFO "
OUTSIDE = STAMP + "engine task=text of a file outside the project"
LOG = "engine_20261222-1{:05d}.LOG"


def log_text(task: str) -> str:
    return f"{STAMP}engine task={task}\n{STAMP}engine end rc=0\n"


@pytest.fixture
def history(project, tmp_path_factory):
    """(project, a folder outside it): one regular log in the state folder and one in the archive."""
    outside = tmp_path_factory.mktemp("outside")
    (outside / "x.LOG").write_text(OUTSIDE)
    (project / "ai" / "archive").mkdir()
    (project / "ai" / "config.yaml").write_text("loop:\n  log_archive_dir: ai/archive\n")
    (project / "ai" / "state" / LOG.format(1)).write_text(log_text("one"))
    (project / "ai" / "archive" / LOG.format(2)).write_text(log_text("two"))
    return project, outside


def tasks(root: Path) -> list[str | None]:
    got = engine_control.runs(root, pid_alive=lambda pid: False)
    assert "outside" not in repr([r["task"] for r in got])
    return [r["task"] for r in got]


@pytest.mark.parametrize("folder", ["state", "archive"])
def test_r6_a_linked_log_is_no_run(history, folder):
    root, outside = history
    (root / "ai" / folder / LOG.format(9)).symlink_to(outside / "x.LOG")
    (root / "ai" / folder / LOG.format(8)).symlink_to(root / "ai" / "state" / LOG.format(1))
    assert tasks(root) == ["two", "one"]
    for n in (8, 9):
        with pytest.raises(KeyError):
            engine_control.run_log(root, LOG.format(n)[:-4])


@pytest.mark.parametrize("folder, left", [("state", ["two"]), ("archive", ["one"])])
@pytest.mark.parametrize("above", [False, True])
def test_r6_a_linked_folder_gives_no_run(history, folder, left, above):
    root, outside = history
    (outside / LOG.format(9)).write_text(OUTSIDE)
    config = root / "ai" / "config.yaml"
    if above:  # the folder is a plain one below a link
        (outside / "sub").mkdir()
        (outside / "sub" / LOG.format(9)).write_text(OUTSIDE)
        (root / "ai" / "far").symlink_to(outside)
        dirs = {"state": "ai/state", "archive": "ai/archive", folder: "ai/far/sub"}
        config.write_text(f"loop:\n  state_dir: {dirs['state']}\n  log_archive_dir: {dirs['archive']}\n")
    else:
        (root / "ai" / folder).rename(root / "ai" / "moved")
        (root / "ai" / folder).symlink_to(outside)
    assert tasks(root) == left
    with pytest.raises(KeyError):
        engine_control.run_log(root, LOG.format(9)[:-4])


@pytest.mark.parametrize("relative", [False, True])
def test_r6_an_archive_outside_the_project(history, relative):
    root, outside = history
    (outside / LOG.format(9)).write_text(OUTSIDE)
    path = os.path.relpath(outside, root) if relative else str(outside)
    (root / "ai" / "config.yaml").write_text(f"loop:\n  log_archive_dir: {path}\n")
    assert tasks(root) == ["one"]


@pytest.mark.parametrize("how", ["log", "folder", "gone"])
def test_r6_a_log_replaced_between_listing_and_reading(history, monkeypatch, how):
    root, outside = history
    log, real = root / "ai" / "state" / LOG.format(1), engine_control._log_files

    def listing(project_root):
        found = real(project_root)
        if how == "folder" and not log.parent.is_symlink():
            (outside / log.name).write_text(OUTSIDE)
            log.parent.rename(root / "ai" / "moved")
            log.parent.symlink_to(outside)
        elif how != "folder":
            log.unlink(missing_ok=True)
            if how == "log":
                log.symlink_to(outside / "x.LOG")
        return found

    monkeypatch.setattr(engine_control, "_log_files", listing)
    assert tasks(root) == ["two", None]  # listed, and empty
    monkeypatch.setattr(engine_control, "_log_files", lambda r: {log.name: log})
    with pytest.raises(KeyError):
        engine_control.run_log(root, log.stem)


@pytest.mark.parametrize("name, key, status", [("BLOCKED.md", "blocked_detail", "blocked"),
                                               ("STOPPED.md", "stopped_detail", "stopped")])
def test_r6_linked_state_files_show_the_state_only(history, name, key, status):
    root, outside = history
    state = root / "ai" / "state"
    (outside / "secret.md").write_text("7")
    if status == "stopped":
        (state / "run.json").write_text('{"pid": 1, "started": null, "ended": "x", "rc": 4, "stopped": "request"}')
    for linked in (name, "iteration.txt"):
        (state / linked).symlink_to(outside / "secret.md")
    got = engine_control.engine_state(state, pid_alive=lambda pid: False)
    assert (got["status"], got[key], got["iteration"]) == (status, "(not a regular file; not read)", None)
    for linked in (name, "iteration.txt"):
        (state / linked).unlink()
        (state / linked).write_text(" 7 \n")
    got = engine_control.engine_state(state, pid_alive=lambda pid: False)
    assert (got["status"], got[key], got["iteration"]) == (status, "7", 7)


def test_r6_linked_complete_and_budget(history):
    root, outside = history
    state = root / "ai" / "state"
    (outside / "budget.md").write_text("Estimated tokens at task start: 9 (90.0%)\nAbort at: 8 (80%)\n")
    (state / ".complete").symlink_to(outside / "budget.md")
    (state / "context-budget.md").symlink_to(outside / "budget.md")
    assert engine_control.engine_state(state)["status"] == "ship"  # as before; engine-mcp's shipped() refuses it
    assert engine_control.read_budget(state) == {"present": True, "status": "unknown", "initial_pct": None}
    (state / "context-budget.md").unlink()
    (state / "context-budget.md").write_text((outside / "budget.md").read_text())
    assert engine_control.read_budget(state) == {"present": True, "status": "abort", "initial_pct": 90.0}
    assert engine_control._read_text(state / "none.md") is None
    (state / "dangling.md").symlink_to(outside / "none")
    assert engine_control._read_text(state / "dangling.md") is None


def test_r6_a_state_file_the_engine_replaces_is_read(project, monkeypatch):
    """The engine replaces its files; that is no reason for the notice."""
    path, real, changes = project / "ai" / "state" / "BLOCKED.md", os.open, []
    path.write_text("old")

    def opening(name, *args, **kwargs):
        if os.fspath(name) == str(path) and len(changes) < 2:
            changes.append(1)
            (path.parent / "new").write_text(f"new {len(changes)}")
            os.replace(path.parent / "new", path)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(os, "open", opening)
    assert engine_control._read_text(path) == "new 2"


def test_r6_a_project_reached_through_a_link(history, tmp_path_factory):
    root, _ = history
    alias = tmp_path_factory.mktemp("alias") / "proj"
    alias.symlink_to(root)
    assert tasks(alias) == ["two", "one"]
    assert plainfiles.plain_folder(alias, "ai/state") == (alias / "ai" / "state", None)


# --- R14 (FR-07; audit-a0ffeb1d F-06): stop_engine asks live_run ---

@pytest.fixture
def server_module():
    folder = str(Path(__file__).resolve().parents[2] / "ai" / "engine" / "mcp")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return pytest.importorskip("server")


@pytest.mark.parametrize("ended, launched_pid, live", [
    ("2026-12-22T10:05:00", "own", False),   # the run has ended; its process still exists
    (None, "own", True),
    ("2026-12-22T10:05:00", "other", True),  # a new run was launched and has not written its record
    (None, None, True),                      # started in a terminal
    ("2026-12-22T10:05:00", None, False)])
def test_r14_stop_engine(project, server_module, monkeypatch, ended, launched_pid, live):
    state = project / "ai" / "state"
    alive = {"own": os.getpid(), "other": os.getppid()}
    (project / "ai" / "config.yaml").write_text("loop: {}\n")
    (project / "ai" / "engine" / "src").mkdir(parents=True)
    (project / "ai" / "engine" / "src" / "orchestrator.py").write_text("")
    monkeypatch.setattr(server_module, "_pid_alive", lambda pid, root=None: pid in alive.values())
    (state / "run.json").write_text(json.dumps({"pid": alive["own"], "started": "2026-12-22T10:00:00",
                                                "ended": ended, "rc": None}))
    if launched_pid:
        (state / "mcp-run.json").write_text(json.dumps({"pid": alive[launched_pid]}))
    answer = json.loads(server_module.stop_engine(str(project)))
    assert answer == ({"requested": True} if live else {"error": "no engine run is live"})
    assert (state / "STOP").exists() is live
