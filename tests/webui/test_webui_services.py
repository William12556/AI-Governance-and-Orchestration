"""Tests of the web GUI services and the engine status rules (change-1577d969).

T1 (comparison with Overwatch), T5 to T9 of prompt-1577d969. Fixture
projects are git repositories in tmp_path (fixture_project.py); no network.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import pytest

from webui_support import REPO, WEBUI_SRC

import engine_control
import events
import fixture_project as fx
from fixture_project import A, B, C
from manifest import load_manifest, locate_manifest
from services import items as items_service
from services import status as status_service

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))


def _overwatch():
    if "overwatch" in sys.modules:
        return sys.modules["overwatch"]
    spec = importlib.util.spec_from_file_location("overwatch", WEBUI_SRC / "overwatch.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["overwatch"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return fx.build(tmp_path / "proj", MANIFEST)


def _by_uuid(result: dict) -> dict:
    return {i["uuid"]: i for i in result["items"]}


# --- T1: engine_state equals Overwatch's _read_engine_state ---

_STARTED = "2026-12-01T10:00:00"


def _run_json(ended, pid=4242, rc=None, started=_STARTED, task_file="ai/workspace/prompt/prompt-1a2b3c4d-x.md"):
    return json.dumps({"mode": "loop", "task_file": task_file, "pid": pid, "started": started,
                       "ended": ended, "rc": rc})


def _setup_state(state: Path, case: str) -> None:
    state.mkdir(parents=True, exist_ok=True)
    t = int(datetime.datetime.fromisoformat(_STARTED).timestamp())
    if case == "live":
        (state / "run.json").write_text(_run_json(None))
        (state / "BLOCKED.md").write_text("# BLOCKED\n")
    elif case == "dead-pid":
        (state / "run.json").write_text(_run_json(None, pid=4343))
    elif case == "blocked":
        (state / "BLOCKED.md").write_text("# BLOCKED\nreason\n")
    elif case == "complete":
        (state / ".complete").write_text("")
    elif case == "ended":
        (state / "run.json").write_text(_run_json("2026-12-01T11:00:00", rc=2))
        (state / "iteration.txt").write_text("3\n")
    elif case == "invalid":
        (state / "run.json").write_text('{"pid": "x"}')
    elif case == "task-only":
        (state / "task.md").write_text("task\n")
    elif case in ("stale-blocked", "current-blocked", "stale-complete", "current-complete"):
        (state / "run.json").write_text(_run_json("2026-12-01T11:00:00", rc=1))
        name = "BLOCKED.md" if case.endswith("blocked") else ".complete"
        (state / name).write_text("x")
        offset = -10 if case.startswith("stale") else 10
        os.utime(state / name, (t + offset, t + offset))
    elif case == "empty":
        pass


T1_CASES = [("live", "running"), ("dead-pid", "ended"), ("blocked", "blocked"), ("complete", "ship"),
            ("ended", "ended"), ("invalid", "unknown"), ("task-only", "unknown"), ("empty", "idle"),
            ("stale-blocked", "ended"), ("current-blocked", "blocked"),
            ("stale-complete", "ended"), ("current-complete", "ship")]


@pytest.mark.parametrize("case, expected", T1_CASES)
def test_t1_engine_state_matches_overwatch(tmp_path, monkeypatch, case, expected):
    """FR-01: the same state folder gives the same status in engine_control and Overwatch."""
    overwatch = _overwatch()
    paths = overwatch.resolve_paths(tmp_path)
    _setup_state(paths.engine_state, case)
    alive = lambda pid: pid == 4242  # noqa: E731
    monkeypatch.setattr(overwatch, "_pid_alive", alive)
    mine = engine_control.engine_state(paths.engine_state, pid_alive=alive)
    theirs = overwatch.Scanner(paths)._read_engine_state()
    assert mine["status"] == expected
    assert mine["status"] == theirs.status
    for key in ("iteration", "task_ref", "task_file", "rc", "blocked_detail", "has_run_record"):
        assert mine[key] == getattr(theirs, key), key


# --- T5: work items ---

def test_t5_items_titles_chips_next_actions_closed(project):
    """FR-03: title, chips, next action and closed per item of the fixture."""
    result = items_service.items(project, MANIFEST)
    got = _by_uuid(result)
    assert set(got) == {A, B, C}
    assert got[A]["title"] == "Alpha title"
    assert got[B]["title"] == "Beta title"            # change_info.title after other keys
    assert got[C]["title"] == "gamma-task"            # no yaml: the file name after the UUID
    assert got[A]["current_stage"] == "change" and got[A]["path"] == "full"
    assert [c["state"] for c in got[A]["chips"]] == ["done", "current", "pending", "pending", "pending"]
    assert [c["stage"] for c in got[B]["chips"]] == ["change", "prompt", "implement", "accept"]
    assert [c["state"] for c in got[B]["chips"]] == ["done", "done", "current", "pending"]
    assert [c["state"] for c in got[C]["chips"]] == ["done", "done", "done"]
    assert got[A]["next_action"] == {"who": "You", "what": "approve change"}
    assert got[B]["next_action"] == {"who": "Engine", "what": "run the loop"}
    assert got[C]["next_action"] == {"who": "", "what": "Complete"}
    assert [got[u]["closed"] for u in (A, B, C)] == [False, False, True]
    assert got[C]["documents"] == [{"stage": "prompt", "path": f"ai/workspace/prompt/closed/prompt-{C}-gamma-task.md",
                                    "status": None, "closed": True}]
    assert result["warnings"] == []
    assert items_service.item(project, MANIFEST, B)["uuid"] == B
    assert items_service.item(project, MANIFEST, "ffffffff") is None


def test_t5_document_missing_gives_planner(project):
    """FR-03: an incomplete change document makes the planner act."""
    fx.write(project, f"ai/workspace/change/change-{A}-alpha.md",
             fx.doc("change_info", title="Alpha change", status="proposed"))
    got = _by_uuid(items_service.items(project, MANIFEST))
    # change-81d5b289 (FR-02): the proposed change needs approval (FR-01 rule (iii)), which comes first
    assert got[A]["next_action"] == {"who": "You", "what": "approve change"}


def test_t5_closed_needs_every_document_closed(project):
    """FR-03: an item with one active and one closed document is not closed."""
    src = project / "ai/workspace/issues" / f"issue-{A}-alpha.md"
    dest = project / "ai/workspace/issues/closed"
    dest.mkdir()
    src.rename(dest / src.name)
    got = _by_uuid(items_service.items(project, MANIFEST))
    assert any(d["closed"] for d in got[A]["documents"])
    assert got[A]["closed"] is False


# --- T6: last activity ---

def test_t6_last_activity_commit_time_then_file_time(tmp_path):
    """FR-03: a committed document counts by its commit time; once modified, by its file time."""
    root = tmp_path / "proj"
    (root / "ai").mkdir(parents=True)
    os.symlink(REPO / "ai" / "governance", root / "ai" / "governance")
    rel = f"ai/workspace/issues/issue-{A}-alpha.md"
    fx.write(root, rel, fx.doc("issue_info", title="Alpha", status="open"))
    fx.git(root, "init", "-q")
    fx.git(root, "add", "-A")
    then = int(time.time()) - 10 * 86400
    stamp = f"@{then} +0000"
    fx.git(root, "commit", "-q", "-m", "old", env={"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp})

    item = items_service.item(root, MANIFEST, A)
    assert datetime.datetime.fromisoformat(item["last_activity"]).timestamp() == then
    assert item["current_stage"] == "change" and item["inactive"] is True

    (root / rel).write_text((root / rel).read_text() + "\nedited\n")
    item = items_service.item(root, MANIFEST, A)
    t = datetime.datetime.fromisoformat(item["last_activity"]).timestamp()
    assert t == int(os.stat(root / rel).st_mtime)
    assert item["inactive"] is False


# --- T7: dashboard ---

def test_t7_dashboard_waiting_git_pipeline(project, tmp_path):
    """FR-04: waiting list, git counts and pipeline; then an upstream one commit behind."""
    state = project / "ai" / "state"
    state.mkdir()
    (state / "run.json").write_text(_run_json("2026-12-01T11:00:00", rc=1))
    (state / "BLOCKED.md").write_text("# BLOCKED\n")
    fx.write(project, "notes.txt", "uncommitted\n")

    d = status_service.dashboard(project, MANIFEST)
    assert d["engine"]["status"] == "blocked"
    assert d["git"] == {"repository": True, "changed": 1, "unpushed": None}
    kinds = [(w["kind"], w.get("uuid"), w["text"]) for w in d["waiting"]]
    assert kinds == [
        ("approval", A, f"Approve change of {A} Alpha title"),
        ("ready", B, f"Ready to run: {B} Beta title"),
        ("blocked", None, "Engine run BLOCKED: prompt-1a2b3c4d-x.md"),
        ("uncommitted", None, "1 uncommitted changes"),
    ]
    counts = {p["stage"]: p["count"] for p in d["pipeline"]}
    assert [p["stage"] for p in d["pipeline"]] == [s.id for s in MANIFEST.stages] + ["complete"]
    assert counts == {"issue": 0, "change": 1, "prompt": 0, "implement": 1, "accept": 0, "complete": 0}

    remote = tmp_path / "remote.git"
    fx.git(tmp_path, "init", "-q", "--bare", str(remote))
    fx.git(project, "remote", "add", "origin", str(remote))
    fx.git(project, "push", "-q", "-u", "origin", "HEAD:main")
    fx.git(project, "add", "notes.txt")
    fx.git(project, "commit", "-q", "-m", "notes")
    d = status_service.dashboard(project, MANIFEST)
    assert d["git"] == {"repository": True, "changed": 0, "unpushed": 1}
    assert d["waiting"][-1] == {"kind": "unpushed", "text": "1 commits not pushed"}
    assert not any(w["kind"] == "uncommitted" for w in d["waiting"])


def test_t7_not_a_git_repository(tmp_path):
    """FR-04: outside git the card reports no repository."""
    root = tmp_path / "plain"
    (root / "ai" / "workspace").mkdir(parents=True)
    os.symlink(REPO / "ai" / "governance", root / "ai" / "governance")
    d = status_service.dashboard(root, MANIFEST)
    assert d["git"] == {"repository": False, "changed": 0, "unpushed": None}


# --- T8: notices ---

def test_t8_notices(project):
    """FR-04: budget at 85 %, an inactive item, an anomaly and a report warning."""
    state = project / "ai" / "state"
    state.mkdir()
    (state / "context-budget.md").write_text(
        "Estimated tokens at task start: 8500 (85.0% of window)\nWarn at: 8000 (80%)\nAbort at: 9500 (95%)\n")
    fx.write(project, f"ai/workspace/issues/closed/issue-ddddddd4-delta.md",
             fx.doc("issue_info", title="Delta", status="draft"))
    # amendment 1 of prompt-b572aa29: one active document keeps ddddddd4 open,
    # so its anomaly is still a notice (closed items add none, change-b572aa29)
    fx.write(project, f"ai/workspace/change/change-ddddddd4-delta.md",
             fx.doc("change_info", title="Delta change", status="proposed"))
    (project / "ai" / "approvals.yaml").write_text((project / "ai" / "approvals.yaml").read_text() + "# edit\n")
    work = items_service.items(project, MANIFEST)
    for it in work["items"]:
        if it["uuid"] == A:  # inactive: last activity 9 days ago
            it["last_activity"] = datetime.datetime.fromtimestamp(time.time() - 9 * 86400 - 60).astimezone().isoformat()
            it["inactive"] = True
    d = status_service.dashboard(project, MANIFEST, work)
    notices = d["notices"]
    assert "Engine context budget at 85 %" in notices
    assert f"{A} Alpha title: no activity for 9 days" in notices
    assert (f"ai/workspace/issues/closed/issue-ddddddd4-delta.md: closed with status 'draft'") in notices
    assert any(n.startswith("uncommitted changes to ai/approvals.yaml are ignored") for n in notices)
    assert len(notices) == 4, notices


# --- change-b572aa29: closed items on the dashboard ---

E = "eeeeeee5"
_E_ISSUE = f"ai/workspace/issues/closed/issue-{E}-epsilon.md"
_E_CHANGE_CLOSED = f"ai/workspace/change/closed/change-{E}-epsilon.md"
_E_CHANGE_ACTIVE = f"ai/workspace/change/change-{E}-epsilon.md"
_E_DRAFT = f"ai/workspace/change/closed/change-{E}-epsilon-draft.md"


def _old_commit(root: Path, message: str) -> None:
    stamp = f"@{int(time.time()) - 10 * 86400} +0000"
    fx.git(root, "commit", "-q", "-m", message, env={"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp})


@pytest.fixture
def closed_item(project: Path) -> Path:
    """Item E: every document in closed/, at the change stage without approval,
    committed 10 days ago, with the anomaly of a change document closed as proposed."""
    fx.write(project, _E_ISSUE, fx.doc("issue_info", title="Epsilon", status="open"))
    fx.write(project, _E_CHANGE_CLOSED, fx.doc("change_info", title="Epsilon change", status="approved"))
    fx.write(project, _E_DRAFT, fx.doc("change_info", title="Epsilon draft", status="proposed"))
    fx.git(project, "add", "-A")
    _old_commit(project, "epsilon")
    return project


def _mentions(d: dict, uuid: str) -> list[str]:
    return [w["text"] for w in d["waiting"] if w.get("uuid") == uuid] + [n for n in d["notices"] if uuid in n]


def test_b572aa29_t1_closed_item_no_waiting_no_notice(closed_item):
    """FR-01, FR-02: a closed item is listed, never inactive, and adds no waiting entry or notice."""
    work = items_service.items(closed_item, MANIFEST)
    it = _by_uuid(work)[E]
    assert it["closed"] is True and it["inactive"] is False
    assert it["next_action"] == {"who": "You", "what": "approve change"}
    assert it["anomalies"] == [f"{_E_DRAFT}: closed with status 'proposed'"]
    d = status_service.dashboard(closed_item, MANIFEST, work)
    assert _mentions(d, E) == []


def test_b572aa29_t2_reopened_item_waiting_and_notices(closed_item):
    """FR-02: with one document back in the active folder the item is open and shown as before."""
    fx.git(closed_item, "mv", _E_CHANGE_CLOSED, _E_CHANGE_ACTIVE)
    _old_commit(closed_item, "reopen epsilon")
    work = items_service.items(closed_item, MANIFEST)
    it = _by_uuid(work)[E]
    assert it["closed"] is False and it["inactive"] is True
    d = status_service.dashboard(closed_item, MANIFEST, work)
    assert {"kind": "approval", "uuid": E, "text": f"Approve change of {E} Epsilon"} in d["waiting"]
    assert any(n.startswith(f"{E} Epsilon: no activity for 10 days") for n in d["notices"])
    assert all(a in d["notices"] for a in it["anomalies"]) and it["anomalies"]


# --- T9: caching by hub generation ---

def test_t9_cache_follows_state_events(project, monkeypatch):
    """FR-05: scan runs again only after a state event for workspace, engine or config."""
    calls = []
    real_scan = items_service.stages.scan

    def counting(*args, **kwargs):
        calls.append(1)
        return real_scan(*args, **kwargs)

    monkeypatch.setattr(items_service.stages, "scan", counting)
    hub = events.EventHub({"workspace": project / "ai" / "workspace"})
    manifest_fn = lambda: MANIFEST  # noqa: E731
    first = items_service.cached_items(project, hub, manifest_fn)
    items_service.cached_items(project, hub, manifest_fn)
    assert len(calls) == 1
    status_service.cached_dashboard(project, hub, manifest_fn)  # shares the cached items
    assert len(calls) == 1
    hub.publish("state", {"areas": ["workspace"]})
    assert items_service.cached_items(project, hub, manifest_fn) == first
    assert len(calls) == 2
    hub.publish("state", {"areas": ["chat"]})
    items_service.cached_items(project, hub, manifest_fn)
    status_service.cached_dashboard(project, hub, manifest_fn)
    assert len(calls) == 2
    for area in ("engine", "config"):
        hub.publish("state", {"areas": [area]})
        items_service.cached_items(project, hub, manifest_fn)
    assert len(calls) == 4
