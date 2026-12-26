"""
A forced stop leaves the stop line in the engine log (change-78bead3c FR-07;
prompt-78bead3c R7): force_stop, and runs() afterwards.

The process of the record does not exist (pid 999999); no engine is started
except orchestrator.py --mode reset.
"""

from __future__ import annotations

import json
import os
import re

import pytest

import engine_control
from test_engine_control_rc1 import proj  # noqa: F401 - fixture

PID = 999999
P = "2026-12-24 10:00:00,123 INFO "
LOG = (P + "engine start mode=loop worker=p:w reviewer=p:r\n" + P + "engine task=ai/workspace/prompt/prompt-1a2b3c4d-x.md\n"
       + P + "loop iteration 1/20\n")
NAME = "engine_20261224-100000.LOG"
LINE = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} INFO engine stopped by request \(forced\)\n")


@pytest.fixture
def state(proj):  # noqa: F811
    folder = proj / "ai" / "runtime"
    folder.mkdir()
    (folder / "run.json").write_text(json.dumps({"pid": PID, "started": "2026-12-24T10:00:00"}))
    return folder


def stopped(state) -> bool:
    """force_stop did the rest of its work."""
    record = json.loads((state / "run.json").read_text())
    return record["stopped"] == "forced" and (state / "STOPPED.md").is_file()


def outcomes(root) -> dict:
    return {r["id"]: r["outcome"] for r in engine_control.runs(root, pid_alive=lambda pid: False)}


@pytest.mark.parametrize("text", [LOG, LOG + P + "tool call", ""], ids=["lines", "cut", "empty"])
def test_r7_the_line_in_the_newest_log(state, text):
    older = state / "engine_20261223-235959.LOG"
    older.write_text(LOG)
    (state / "engine_20261225-100000.txt").write_text("not a log")
    (state / NAME).write_text(text)
    engine_control.force_stop(state, PID)
    after = (state / NAME).read_text()
    assert stopped(state) and after.startswith(text) and older.read_text() == LOG
    added = after[len(text):]
    assert LINE.fullmatch(added.removeprefix("\n")) and added.startswith("\n") is text.endswith("tool call")


def test_r7_the_outcome_after_a_later_run_and_a_reset(proj, state):  # noqa: F811
    run = NAME.removesuffix(".LOG")
    (state / NAME).write_text(LOG)
    engine_control.force_stop(state, PID)
    assert outcomes(proj) == {run: "stopped"}
    # a later run has its own record
    later = state / "engine_20261224-110000.LOG"
    later.write_text(LOG + P + "engine end rc=0\n")
    (state / "run.json").write_text(json.dumps({"pid": 5, "started": "2026-12-24T11:00:00", "rc": 0,
                                                "ended": "2026-12-24T11:05:00"}))
    assert outcomes(proj)[run] == "stopped"
    result = engine_control.reset(proj)
    assert result["returncode"] == 0, result["output"]
    assert not (state / "run.json").exists() and outcomes(proj)[run] == "stopped"
    # the start of the next run moves the log to the archive
    (proj / "ai" / "logs").mkdir()
    (state / NAME).rename(proj / "ai" / "logs" / NAME)
    assert outcomes(proj)[run] == "stopped"


def test_r7_another_pid(state):
    (state / NAME).write_text(LOG)
    before = (state / "run.json").read_text()
    engine_control.force_stop(state, PID - 1)
    assert (state / NAME).read_text() == LOG and (state / "run.json").read_text() == before


def test_r7_no_log(state):
    engine_control.force_stop(state, PID)
    assert stopped(state)
    assert sorted(p.name for p in state.iterdir()) == ["STOPPED.md", "run.json"]


@pytest.mark.parametrize("target", ["log", "missing", "folder"])
def test_r7_a_linked_log(tmp_path, state, target):
    """Neither the target nor the next older log is written."""
    outside = tmp_path / "outside.LOG"
    if target == "log":
        outside.write_text(LOG)
    elif target == "folder":
        outside.mkdir()
    os.symlink(outside, state / NAME)
    older = state / "engine_20261223-235959.LOG"
    older.write_text(LOG)
    engine_control.force_stop(state, PID)
    assert stopped(state) and older.read_text() == LOG and (state / NAME).is_symlink()
    if target == "log":
        assert outside.read_text() == LOG
    else:
        assert outside.is_dir() is (target == "folder") and not outside.is_file()


def test_r7_a_linked_state_folder(tmp_path, state):
    (state / NAME).write_text(LOG)
    link = tmp_path / "linked"
    os.symlink(state, link)
    engine_control.force_stop(link, PID)
    assert (state / NAME).read_text() == LOG


def test_r7_a_failure_to_write(monkeypatch, state):
    (state / NAME).write_text(LOG)
    real = os.open

    def refuse(path, flags, *a, **kw):
        if str(path).endswith(".LOG"):
            raise PermissionError(13, "Permission denied")
        return real(path, flags, *a, **kw)

    monkeypatch.setattr(engine_control.os, "open", refuse)
    engine_control.force_stop(state, PID)
    assert stopped(state) and (state / NAME).read_text() == LOG
