"""Task register service, paused work items and the Task register screen
(change-af917615 FR-02 to FR-05; prompt-af917615 T2 to T8, T18).

The fixture project is the services fixture (fixture_project.build): A open
(next action: approve change), B ready to run, C closed (accepted). No
network; no model.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest

import fixture_project as fx
from fixture_project import A, B, C
from proposal_support import MANIFEST
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, load_server, with_client

from services import items as items_service
from services import status as status_service
from services import tasks
from services import writer

ORIGIN = f"http://{HOST_HEADER}"
TASKS_JS = REPO / "ai" / "webui" / "src" / "plugins" / "tasks" / "screen.js"
RULES = MANIFEST.task_register
HEAD = "| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return fx.build(tmp_path / "proj", MANIFEST)


def write_register(root: Path, text: str) -> Path:
    path = root / "ai" / "task.md"
    path.write_text(text, encoding="utf-8")
    return path


def key_of(root: Path, item: str) -> str:
    return next(r.key for r in tasks.read(root).rows if r.cells[1] == item)


def status_of(root: Path, item: str) -> str:
    return next(r.cells[2] for r in tasks.read(root).rows if r.cells[1] == item)


NO_WORK = {"items": [], "warnings": []}


# --- T2 ---

REGISTER = ("Created: 2026 December 20\n\n# Task Register\n\nIntro text with | a pipe.\n\n" + HEAD
            + "| — | First task | Open — not raised | |\n"
            + "| `abcdef12` | Second task | Deferred — waiting for the vendor | ref-a |\n"
            + "| — | Third task | Planned | |\n"
            + "\nAfter the table.\r\n\n| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
            + "| — | Not the register | Planned | |\n")


def test_t2_parse_rows_and_notes(root):
    write_register(root, REGISTER)
    listing = tasks.register(root, MANIFEST, NO_WORK)
    rows = listing["rows"]
    assert [r["item"] for r in rows] == ["First task", "Second task", "Third task"]
    assert [(r["status"], r["note"]) for r in rows] == [
        ("Open — not raised", ""), ("Deferred", "waiting for the vendor"), ("Planned", "")]
    assert rows[1]["id"] == "`abcdef12`" and rows[1]["uuid"] is None  # not a work item
    assert rows[1]["references"] == "ref-a"
    assert listing["read_only"] is False and listing["rules"]["initial"] == RULES.initial


def test_t2_write_keeps_text_outside_table(root):
    path = write_register(root, REGISTER)
    tasks.act(root, MANIFEST, key_of(root, "Third task"), "defer", "later", work=NO_WORK)
    after = path.read_bytes().decode("utf-8")
    before_lines = REGISTER.splitlines(keepends=True)
    after_lines = after.splitlines(keepends=True)
    assert len(before_lines) == len(after_lines)
    changed = [i for i, (x, y) in enumerate(zip(before_lines, after_lines)) if x != y]
    assert len(changed) == 1 and "Third task" in after_lines[changed[0]]
    assert after_lines[changed[0]] == "| — | Third task | Deferred — later <!-- prev: Planned --> | |\n"


def test_t2_missing_file_and_no_table(root):
    assert tasks.register(root, MANIFEST, NO_WORK)["rows"] == []
    assert not (root / "ai" / "task.md").exists()
    tasks.add(root, MANIFEST, "New idea", work=NO_WORK)
    assert (root / "ai" / "task.md").read_text() == "# Task Register\n\n" + HEAD + "| — | New idea | Open — not raised | |\n"
    write_register(root, "Notes only.\n")
    tasks.add(root, MANIFEST, "Another", work=NO_WORK)
    assert (root / "ai" / "task.md").read_text() == ("Notes only.\n\n" + HEAD
                                                    + "| — | Another | Open — not raised | |\n")


def test_t2_same_text_rows_distinct_keys(root):
    write_register(root, HEAD + "| — | Same | Planned | |\n| — | Same | Planned | |\n")
    keys = [r["key"] for r in tasks.register(root, MANIFEST, NO_WORK)["rows"]]
    assert len(set(keys)) == 2
    tasks.act(root, MANIFEST, keys[1], "park", "second only", work=NO_WORK)
    rows = tasks.read(root).rows
    assert rows[0].cells[2] == "Planned" and rows[1].cells[2].startswith("Parked — second only")


# --- T3 ---

EXPECTED = {"plan": "Planned", "defer": "Deferred — r", "park": "Parked — r", "drop": None}


@pytest.mark.parametrize("status", ["Open — not raised", "Planned", "Active", "Deferred", "Parked"])
@pytest.mark.parametrize("action", ["plan", "defer", "park", "drop", "resume"])
def test_t3_each_action_from_each_status(root, status, action):
    write_register(root, HEAD + f"| — | Row | {status} | |\n")
    key = key_of(root, "Row")
    allowed = action in RULES.actions[status]
    if not allowed:
        with pytest.raises(tasks.TaskError) as e:
            tasks.act(root, MANIFEST, key, action, "r", work=NO_WORK)
        assert e.value.status == 409
        assert status_of(root, "Row") == status
        return
    tasks.act(root, MANIFEST, key, action, "r", work=NO_WORK)
    rows = [r for r in tasks.read(root).rows if r.cells[1] == "Row"]
    if action == "drop":
        assert rows == []
    elif action == "resume":
        assert rows[0].cells[2] == RULES.initial
    else:
        assert tasks.status_text(rows[0].cells[2]) == EXPECTED[action]


@pytest.mark.parametrize("action", ["defer", "park", "drop"])
@pytest.mark.parametrize("reason", [None, "", "   "])
def test_t3_reason_required(root, action, reason):
    write_register(root, HEAD + "| — | Row | Planned | |\n")
    with pytest.raises(tasks.TaskError) as e:
        tasks.act(root, MANIFEST, key_of(root, "Row"), action, reason, work=NO_WORK)
    assert (e.value.status, e.value.field) == (400, "reason")
    assert status_of(root, "Row") == "Planned"


def test_t3_unknown_action_and_row(root):
    write_register(root, HEAD + "| — | Row | Planned | |\n")
    with pytest.raises(tasks.TaskError) as e:
        tasks.act(root, MANIFEST, key_of(root, "Row"), "explode", work=NO_WORK)
    assert (e.value.status, e.value.field) == (400, "action")
    with pytest.raises(tasks.TaskError) as e:
        tasks.act(root, MANIFEST, "0123456789ab-0", "plan", work=NO_WORK)
    assert e.value.status == 404


# --- T4 ---

@pytest.mark.parametrize("action, keyword", [("defer", "Deferred"), ("park", "Parked")])
def test_t4_resume_restores_previous(root, action, keyword):
    write_register(root, HEAD + "| — | Row | Planned | |\n")
    tasks.act(root, MANIFEST, key_of(root, "Row"), action, "why", work=NO_WORK)
    assert status_of(root, "Row") == f"{keyword} — why <!-- prev: Planned -->"
    tasks.act(root, MANIFEST, key_of(root, "Row"), "resume", work=NO_WORK)
    assert status_of(root, "Row") == "Planned"


def test_t4_resume_without_prev_gives_initial(root):
    write_register(root, HEAD + "| — | Row | Parked — old reason | |\n")
    tasks.act(root, MANIFEST, key_of(root, "Row"), "resume", work=NO_WORK)
    assert status_of(root, "Row") == RULES.initial


# --- T5 ---

def test_t5_automatic_facts(root):
    path = write_register(root, HEAD + f"| `{A}` | Alpha | Planned | old |\n"
                                       f"| `{C}` | Gamma | Active | |\n"
                                       "| — | Unlinked | Planned | keep |\n")
    work = items_service.items(root, MANIFEST)
    listing = tasks.register(root, MANIFEST, work)
    assert [r["item"] for r in listing["rows"]] == ["Alpha", "Unlinked"]
    alpha = listing["rows"][0]
    assert alpha["status"] == "Active" and alpha["uuid"] == A and alpha["automatic"] is True
    assert alpha["references"] == f"issue-{A}-alpha.md, change-{A}-alpha.md"
    assert listing["rows"][1]["status_text"] == "Planned" and listing["rows"][1]["references"] == "keep"
    assert path.read_text() == HEAD + (f"| `{A}` | Alpha | Active | issue-{A}-alpha.md, change-{A}-alpha.md |\n"
                                       "| — | Unlinked | Planned | keep |\n")
    mtime = path.stat().st_mtime_ns
    tasks.register(root, MANIFEST, work)  # nothing changes: nothing written
    assert path.stat().st_mtime_ns == mtime


def test_t5_paused_linked_row_keeps_status(root):
    write_register(root, HEAD + f"| `{A}` | Alpha | Deferred — later | |\n")
    rows = tasks.register(root, MANIFEST, items_service.items(root, MANIFEST))["rows"]
    assert rows[0]["status_text"] == "Deferred — later" and rows[0]["paused"] is True
    assert rows[0]["actions"] == ["resume"]


# --- T6 ---

def defer_b(root: Path) -> None:
    write_register(root, HEAD + f"| `{B}` | Beta | Planned | |\n")
    tasks.act(root, MANIFEST, key_of(root, "Beta"), "defer", "vendor", work=items_service.items(root, MANIFEST))


def engine_routes(app, server):
    plugin = next(p for p in app[server.PLUGINS_KEY] if p.id == "engine")
    return plugin.register.__globals__


def test_t6_paused_item(root):
    work = items_service.items(root, MANIFEST)
    assert items_service.find(work, B)["next_action"] == {"who": "Engine", "what": "run the loop"}
    assert any(w["kind"] == "ready" and w["uuid"] == B for w in status_service.dashboard(root, MANIFEST)["waiting"])
    defer_b(root)
    status = "Deferred — vendor"
    assert tasks.paused(root, B) == status and tasks.paused(root, A) is None

    work = items_service.items(root, MANIFEST)
    assert items_service.find(work, B)["next_action"] == {"who": "", "what": f"Paused ({status})"}
    assert items_service.find(work, A)["next_action"] == {"who": "You", "what": "approve change"}
    assert not any(w["kind"] == "ready" and w.get("uuid") == B
                   for w in status_service.dashboard(root, MANIFEST)["waiting"])

    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    routes = engine_routes(app, server)
    assert routes["_ready_items"](root, MANIFEST, items_service.items(root, MANIFEST), root / "ai" / "state") == []

    async def go(client):
        r = await client.post("/api/engine/start", json={"uuid": B}, headers=post_headers())
        return r.status, await r.json()

    assert with_client(app, go) == (409, {"error": f"paused: {status}"})


def test_t6_status_wrapper_unit():
    result = {"waiting": [{"kind": "approval", "uuid": A, "text": "x"}, {"kind": "ready", "uuid": B, "text": "y"}]}
    assert status_service.without_paused(result, {B: "Parked"})["waiting"] == [result["waiting"][0]]
    assert status_service.without_paused(result, {}) is result


def test_t6_ready_entry_left_out_by_wrapper_alone(root, monkeypatch):
    """The ready entry is left out by status.py even when items.py does not mark the item paused."""
    defer_b(root)
    monkeypatch.setattr(items_service, "with_paused", lambda built, *_a: built)
    assert not any(w["kind"] == "ready" and w.get("uuid") == B
                   for w in status_service.dashboard(root, MANIFEST)["waiting"])
