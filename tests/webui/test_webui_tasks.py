"""Task register service, paused work items and the Task register screen
(change-af917615 FR-02 to FR-05; prompt-af917615 T2 to T8, T18).

The fixture project is the services fixture (fixture_project.build): A open
(next action: approve change), B ready to run, C closed (accepted). No
network; no model.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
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
    monkeypatch.setattr(items_service, "with_paused", lambda result, *_a: result)
    assert not any(w["kind"] == "ready" and w.get("uuid") == B
                   for w in status_service.dashboard(root, MANIFEST)["waiting"])


# --- T7 (FR-04): Start work item ---

def chat_app(server, root, provider=None):
    from chat_support import StubProvider, factory_for
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider or StubProvider())
    svc.window_query = lambda m, u: None
    return app, svc


async def wait_idle(svc, timeout: float = 10.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


async def post(client, path: str, body: dict) -> tuple[int, dict]:
    r = await client.post(path, headers=post_headers(), json=body)
    return r.status, await r.json()


@pytest.fixture
def linted(tmp_path: Path) -> Path:
    """The fixture project with ai/engine/ linked in, so the writer runs the real linter."""
    from proposal_support import project
    return project(tmp_path)


def test_t7_start_links_row_on_first_document(server, linted):
    from chat import proposals
    from proposal_support import args
    root = linted
    write_register(root, "# Task Register\n\n" + HEAD + "| — | Build the widget | Planned | |\n")
    key = key_of(root, "Build the widget")
    app, svc = chat_app(server, root)

    async def go(client):
        out = {}
        out["start"] = await post(client, "/api/tasks/start", {"row": key})
        await wait_idle(svc)
        sid = out["start"][1]["session"]
        proposal, problems = proposals.validate(root, MANIFEST, args("issue", None))
        assert problems == [], problems
        pid = proposals.record(svc.store, sid, proposal)
        out["accept"] = await post(client, f"/api/proposals/{pid}/accept", {"session": sid})
        uuid = out["accept"][1]["uuid"]
        out["rows_after_first"] = [r.cells[:] for r in tasks.read(root).rows]
        proposal, problems = proposals.validate(root, MANIFEST, args("change", uuid))
        assert problems == [], problems
        pid = proposals.record(svc.store, sid, proposal)
        out["second"] = await post(client, f"/api/proposals/{pid}/accept", {"session": sid})
        out["again"] = await post(client, "/api/tasks/start", {"row": key})
        # the listing reads the hub-cached work items: wait until the watcher has seen the write
        deadline = asyncio.get_running_loop().time() + 10
        while True:
            r = await client.get("/api/tasks/", headers=headers())
            out["listing"] = await r.json()
            if out["listing"]["rows"][0]["uuid"] or asyncio.get_running_loop().time() > deadline:
                break
            await asyncio.sleep(0.1)
        return out

    out = with_client(app, go)
    status, body = out["start"]
    assert status == 200 and body["kind"] == "new" and body["session"].startswith("new-")
    assert body["uuid"] is None
    status, body = out["accept"]
    assert status == 200, body
    uuid = body["uuid"]
    assert body["linked"] == uuid
    assert out["rows_after_first"][0][0] == f"`{uuid}`"
    assert out["rows_after_first"][0][2] == "Active"
    assert out["second"][0] == 200, out["second"]
    rows = tasks.read(root).rows
    assert len(rows) == 1 and rows[0].cells[0] == f"`{uuid}`" and rows[0].cells[2] == "Active"
    # a linked row no longer offers Start (409)
    assert out["again"][0] == 409
    row = out["listing"]["rows"][0]
    assert row["uuid"] == uuid and row["automatic"] and "start" not in row["actions"]


def test_t7_start_refused_for_unknown_row_and_no_model(server, root):
    write_register(root, "# Task Register\n\n" + HEAD + "| — | Idea | Open — not raised | |\n")
    key = key_of(root, "Idea")
    app, svc = chat_app(server, root)

    async def go(client):
        return [await post(client, "/api/tasks/start", {"row": "0" * 12 + "-0"}),
                await post(client, "/api/tasks/start", {"row": "../x"}),
                await post(client, "/api/tasks/start", {"row": key})]

    unknown, bad, no_model = with_client(app, go)
    assert unknown[0] == 404 and bad[0] == 400
    # fixture project without a planner configured: refused before a session is created
    assert no_model[0] >= 400 and "error" in no_model[1]
    assert not list((root / "ai" / "chat" / "sessions").glob("new-*.jsonl")) \
        if (root / "ai" / "chat" / "sessions").exists() else True


# --- T8 (FR-04): task proposals ---

def test_t8_validate_task(root):
    from chat import proposals
    good, problems = proposals.validate_task(root, MANIFEST, {"item": "Write the guide", "summary": "s"})
    assert problems == [] and good["status"] == RULES.initial and good["kind"] == "task"
    assert good["fields"]["item"] == "Write the guide"
    for bad in ({"item": ""}, {"item": "a | b"}, {"item": "x" * 2001}, {"item": "ok", "status": "Done"},
                {"item": "two\nlines"}, {"item": "ok <!-- c -->"}):
        _, problems = proposals.validate_task(root, MANIFEST, bad)
        assert problems, bad


def test_t8_propose_and_accept_task_entry(server, root):
    from chat_support import CONFIG, StubProvider, text_reply, tool_reply
    (root / "ai" / "config.yaml").write_text(CONFIG)
    provider = StubProvider(script=[tool_reply("propose_task_entry", {"item": "Tidy the logs", "status": "Planned",
                                                                      "summary": "A task."}),
                                    text_reply("Proposed.")])
    app, svc = chat_app(server, root, provider)

    async def go(client):
        out = {}
        out["ask"] = await post(client, "/api/tasks/ask", {"item": "tidy logs"})
        await wait_idle(svc)
        sid = out["ask"][1]["session"]
        view = svc.view(sid, fresh=True)
        pid = next(e["proposal"]["id"] for e in view["events"] if e.get("type") == "proposal")
        out["edit"] = await post(client, f"/api/proposals/{pid}/edit", {"session": sid, "fields": {}})
        out["accept"] = await post(client, f"/api/proposals/{pid}/accept", {"session": sid})
        out["twice"] = await post(client, f"/api/proposals/{pid}/accept", {"session": sid})
        out["message"] = provider.calls[0]["messages"]
        return out

    out = with_client(app, go)
    assert out["ask"][0] == 200 and out["ask"][1]["session"] == "project"
    assert any("propose_task_entry" in str(m.get("content")) and "tidy logs" in str(m.get("content"))
               for m in out["message"] if m.get("role") == "user")
    assert out["edit"][0] == 400
    status, body = out["accept"]
    assert status == 200, body
    assert body["path"] == "ai/task.md" and body["kind"] == "task"
    assert status_of(root, "Tidy the logs") == "Planned"
    assert out["twice"][0] == 409


# --- FR-05: opening the session (both branches, stubbed api) ---

NODE = shutil.which("node")

SHOW_SESSION_CHECK = r"""
const m = await import(process.argv[2]);
const calls = [];
const withOpen = { openSession: async (id) => calls.push(['openSession', id]),
                   openPlannerSession: async (u) => calls.push(['openPlannerSession', u]) };
const without = { openPlannerSession: async (u) => calls.push(['openPlannerSession', u]) };
const out = [];
out.push(await m.showSession(withOpen, { session: 'new-1a2b3c4d', title: 'New', kind: 'new', uuid: null }));
out.push(await m.showSession(without, { session: 'item-aaaaaaa1', title: 'aaaaaaa1 Alpha', kind: 'item',
                                        uuid: 'aaaaaaa1' }));
out.push(await m.showSession(without, { session: 'new-1a2b3c4d', title: 'Widget', kind: 'new', uuid: null }));
console.log(JSON.stringify({ calls, out }));
"""


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_t7_show_session_branches(tmp_path):
    (tmp_path / "busy.js").write_text("export const runBusy = (b, f) => f(); export const interacting = () => false;"
                                      " export const afterInteraction = () => {};\n")
    screen = tmp_path / "screen.mjs"
    screen.write_text(TASKS_JS.read_text().replace("'/static/busy.js'", "'./busy.js'"))
    check = tmp_path / "check.mjs"
    check.write_text(SHOW_SESSION_CHECK)
    done = subprocess.run([NODE, str(check), screen.as_uri()], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    got = json.loads(done.stdout)
    assert got["calls"] == [["openSession", "new-1a2b3c4d"], ["openPlannerSession", "aaaaaaa1"]]
    assert got["out"][2] == "Session Widget opened — select it in the chat list"
