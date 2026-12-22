"""
Tests of change-a0ffeb1d in the web GUI, its services and the shared test
fixtures: H1 to H3 and H6 to H21 of prompt-a0ffeb1d (H4, H5 and the engine
parts are in tests/engine/test_hardening_engine.py).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

import engine_control
import fixture_project as fx
from chat import proposals, tools
from manifest import load_manifest, locate_manifest
from proposal_support import args as proposal_args
from proposal_support import create
from services import approvals as approvals_service
from services import audits as audits_service
from services import git as git_service
from services import help as help_service
from services import logs as logs_service
from services import tasks as tasks_service
from services import tests as tests_service
from services import writer
from test_webui_audits import ENGINE_REL, INDEX_REL, T08_REL
from test_webui_audits import root as audit_root  # noqa: F401 - fixture
from test_webui_commit_first import U, events_of, head, log, make_app, post, wait_idle
from test_webui_commit_first import root as chat_root  # noqa: F401 - fixture
from test_webui_c2_remediation import BUSY_JS, DOM_JS
from test_webui_engine_screen import FakePopen, app_and_routes, post_headers  # noqa: F401 - fixture
from test_webui_engine_screen import root as engine_root  # noqa: F401 - fixture
from test_webui_git import repos, sh  # noqa: F401 - fixture
from webui_support import PORT, REPO, TOKEN, headers, with_client

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
LINKED = "is or passes through a symbolic link"


def write(root: Path, rel: str, text: str = "x\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def config(root: Path, **data) -> None:
    write(root, "ai/config.yaml", yaml.safe_dump(data))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    (r / "ai" / "state").mkdir(parents=True)
    return r


# --- a plugin's screen under node, with a stubbed api ---

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
PAGE_JS = r"""
import { walk } from './dom.mjs';
import { render } from './screen.mjs';
const GETS = JSON.parse(process.argv[2]);
globalThis.Option = function (text, value) { const o = new El('option'); o.textContent = text; o.value = value; return o; };
const posts = [], gets = [], confirms = [], opened = [];
let confirmed = true, answer = () => ({});
window.confirm = text => { confirms.push(text); return confirmed; };
const handlers = {};
const api = {
  element: new El('main'), params: {}, active: () => true, on(t, f) { (handlers[t] ||= []).push(f); },
  async get(path) {
    gets.push(path);
    const key = Object.keys(GETS).filter(k => path.startsWith(k)).sort((a, b) => b.length - a.length)[0];
    if (key === undefined) throw new Error(`unexpected GET ${path}`);
    if (GETS[key] && GETS[key].error) throw new Error(GETS[key].error);
    return JSON.parse(JSON.stringify(GETS[key]));
  },
  async post(path, body) { posts.push([path, body]); return answer(path, body); },
  async openPlannerSession(uuid, focus) { opened.push([uuid, focus]); },
  open(...a) { opened.push(a); },
};
const tick = (ms = 5) => new Promise(r => setTimeout(r, ms));
const all = () => walk(api.element).filter(n => n instanceof El);
const button = label => all().find(n => n.tagName === 'BUTTON' && n.textContent === label);
const press = async label => { const b = button(label); if (b.disabled) throw new Error(`${label} is disabled`); b.listeners.click[0]({}); await tick(); };
const text = () => api.element.textContent;
const alerts = () => all().filter(n => n.className.startsWith('alert')).map(n => n.textContent);
const emit = async (type, data) => { for (const f of handlers[type] || []) f(data); await tick(); };
const out = {};
await render(api);
await tick();
"""


def page(tmp_path: Path, plugin: str, gets: dict, script: str) -> dict:
    """The value of `out` after script ran against the plugin's screen, which was rendered once."""
    folder = tmp_path / "node"
    folder.mkdir(exist_ok=True)
    source = (REPO / "ai" / "webui" / "src" / "plugins" / plugin / "screen.js").read_text(encoding="utf-8")
    for name, content in {"screen.mjs": source.replace("'/static/busy.js'", "'./busy.mjs'"), "dom.mjs": DOM_JS,
                          "busy.mjs": BUSY_JS,
                          "run.mjs": PAGE_JS + script + "\nconsole.log(JSON.stringify(out));\nprocess.exit(0);\n"}.items():
        (folder / name).write_text(content, encoding="utf-8")
    done = subprocess.run([shutil.which("node"), str(folder / "run.mjs"), json.dumps(gets)], capture_output=True,
                          text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- H1 (FR-01): a root that is or passes through a link admits nothing ---

def listed(root: Path) -> list[str]:
    return [f["path"] for f in logs_service.files(root)]


@pytest.mark.parametrize("link,target,entry,pattern", [
    ("logs", "private", "logs/", "logs/*.log"),                       # a link to another folder
    ("logs", ".", "logs", "logs/private/*.log"),                      # a link to the project itself
    ("var", "private", "var/deep", "var/deep/*.log"),                 # a real folder below a link
])
def test_h1_linked_readable_path(root, link, target, entry, pattern):
    write(root, "private/s.log", "secret\n")
    write(root, "private/deep/s.log", "secret\n")
    os.symlink(target, root / link)
    config(root, webui={"readable_paths": [entry], "log_patterns": [pattern]})
    got = logs_service.listing(root)
    assert got["files"] == []
    assert got["errors"][0] == f"webui.readable_paths: {entry}: {LINKED}"
    for path in ("logs/s.log", "logs/private/s.log", "var/deep/s.log", "private/s.log"):
        with pytest.raises(KeyError):
            logs_service.read(root, path)
    assert audits_service.readable(root) == []  # nor does an audit index item below it


def test_h1_linked_archive_and_state_folder(root):
    write(root, "private/engine_20261222-100000.LOG", "secret\n")
    os.symlink("../private", root / "ai" / "logs")
    config(root, loop={"log_archive_dir": "ai/logs"})
    assert logs_service.listing(root) == {"files": [], "errors": [f"loop.log_archive_dir: ai/logs: {LINKED}"]}
    os.symlink("../private", root / "ai" / "run")
    config(root, loop={"state_dir": "ai/run"})
    assert logs_service.listing(root) == {"files": [], "errors": [f"loop.state_dir: ai/run: {LINKED}"]}


def test_h1_linked_ai_folder(tmp_path):
    real = tmp_path / "elsewhere"
    write(real, "state/engine_20261222-100000.LOG", "e\n")
    write(real, "x.log")
    (tmp_path / "proj").mkdir()
    os.symlink(real, tmp_path / "proj" / "ai")
    config(tmp_path / "proj", webui={"log_patterns": ["ai/*.log"]})
    got = logs_service.listing(tmp_path / "proj")
    assert got == {"files": [], "errors": [f"loop.state_dir: ai/state: {LINKED}",
                                           f"webui.log_patterns: ai/*.log: ai/ {LINKED}"]}


def test_h1_the_project_root_may_be_a_link(root, tmp_path):
    write(root, "logs/a.log", "a\n")
    write(root, "ai/old/engine_20261221-100000.LOG", "old\n")
    write(root, "ai/state/engine_20261222-100000.LOG", "e\n")
    os.symlink("a.log", root / "logs" / "b.log")  # a link below a root to a file below the same root
    os.symlink(root, tmp_path / "way")
    for archive in ("ai/old", str(root / "ai" / "old"), str(tmp_path / "way" / "ai" / "old")):
        config(root, loop={"log_archive_dir": archive}, webui={"readable_paths": ["logs"], "log_patterns": ["logs/*.log"]})
        for project in (root, tmp_path / "way"):
            got = logs_service.listing(project)
            assert got["errors"] == [], (archive, project)
            assert sorted(f["path"] for f in got["files"]) == [
                "ai/old/engine_20261221-100000.LOG", "ai/state/engine_20261222-100000.LOG", "logs/a.log", "logs/b.log"]
            assert logs_service.read(project, "logs/b.log")["text"] == "a\n"


def test_h1_a_missing_folder_is_no_error(root):
    config(root, loop={"log_archive_dir": "ai/none"}, webui={"readable_paths": ["none"], "log_patterns": ["none/*.log"]})
    assert logs_service.listing(root) == {"files": [], "errors": []}


# --- H2 (FR-01): replaced between the check and the open ---

def before_open(monkeypatch, path: Path, change) -> None:
    """change() runs once, directly before the first os.open of path."""
    real, done = os.open, []

    def opening(name, *args, **kwargs):
        if not done and os.fspath(name) == str(path):
            done.append(1)
            change()
        return real(name, *args, **kwargs)

    monkeypatch.setattr(os, "open", opening)


@pytest.mark.parametrize("nofollow", [True, False])
@pytest.mark.parametrize("how", ["link", "file", "folder link", "fifo"])
def test_h2_replaced_before_the_open(root, monkeypatch, how, nofollow):
    log = write(root, "logs/day/a.log", "log\n")
    write(root, "private/a.log", "secret\n")
    config(root, webui={"readable_paths": ["logs"], "log_patterns": ["logs/day/*.log"]})

    def change() -> None:
        if how == "folder link":
            (root / "logs" / "day").rename(root / "logs" / "moved")
            os.symlink(root / "private", root / "logs" / "day")
            return
        new = root / "logs" / "new"
        if how == "link":
            os.symlink(root / "private" / "a.log", new)
        elif how == "fifo":
            os.mkfifo(new)
        else:
            new.write_text("other\n")
        os.replace(new, log)

    if not nofollow:
        monkeypatch.delattr(os, "O_NOFOLLOW")
    assert logs_service.read(root, "logs/day/a.log")["text"] == "log\n"
    before_open(monkeypatch, log, change)
    with pytest.raises(KeyError):
        logs_service.read(root, "logs/day/a.log")


def test_h2_folder_replaced_before_the_check_of_the_file(root, monkeypatch):
    """A folder on the way becomes a link before the entry is looked at: the check after the open finds it."""
    log = write(root, "logs/day/a.log", "log\n")
    write(root, "private/a.log", "secret\n")
    config(root, webui={"readable_paths": ["logs"], "log_patterns": ["logs/day/*.log"]})
    real = logs_service.open_plain

    def opening(path):
        (root / "logs" / "day").rename(root / "logs" / "moved")
        os.symlink(root / "private", root / "logs" / "day")
        return real(path)

    monkeypatch.setattr(logs_service, "open_plain", opening)
    with pytest.raises(KeyError):
        logs_service.read(root, "logs/day/a.log")
    assert log.read_text() == "secret\n"


def test_h2_route_answers_404(server, root, monkeypatch):
    log = write(root, "logs/a.log", "log\n")
    write(root, "private.txt", "secret\n")
    config(root, webui={"readable_paths": ["logs"], "log_patterns": ["logs/*.log"]})

    def change() -> None:
        log.unlink()
        os.symlink("../private.txt", log)

    before_open(monkeypatch, log, change)

    async def go(client):
        r = await client.get("/api/logs/read?path=logs/a.log", headers=headers())
        return r.status, await r.text()

    status, text = with_client(server.create_app(root, TOKEN, PORT), go)
    assert status == 404 and "secret" not in text


# --- H3 (FR-01): a guide replaced after the discovery ---

@pytest.fixture
def guides(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    (r / "ai" / "workspace").mkdir(parents=True)
    os.symlink(REPO / "ai" / "governance", r / "ai" / "governance")
    write(r, "ai/webui/doc/guide-a.md", "# A\n")
    write(r, "private.md", "secret\n")
    os.mkfifo(r / "ai" / "webui" / "doc" / "guide-fifo.md")
    return r


@pytest.mark.parametrize("how", ["link", "fifo", "file"])
def test_h3_guide_replaced(guides, monkeypatch, server, how):
    guide = guides / "ai" / "webui" / "doc" / "guide-a.md"
    assert "guide-fifo.md" not in tools.guide_files(guides, MANIFEST)
    assert help_service.read_guide(guides, MANIFEST, "guide-a.md") == "# A\n"
    toolset = tools.ToolSet(guides, MANIFEST)  # the names are found when the reply starts
    found = {"guide-a.md": guide}

    def change() -> None:
        new = guides / "new"
        if how == "link":
            os.symlink(guides / "private.md", new)
        elif how == "fifo":
            os.mkfifo(new)
        else:
            new.write_text("other\n")
        os.replace(new, guide)

    if how == "file":  # another regular file put there during the open is refused too
        before_open(monkeypatch, guide, change)
    else:
        change()
    assert asyncio.run(toolset.dispatch("read_guide", {"name": "guide-a.md"})).startswith("Error: unknown guide")
    if how == "file":
        return
    monkeypatch.setattr(help_service, "guide_files", lambda *a: dict(found))
    with pytest.raises(help_service.HelpError) as e:
        help_service.read_guide(guides, MANIFEST, "guide-a.md")
    assert e.value.status == 404

    async def go(client):
        r = await client.get("/api/help/guide?name=guide-a.md", headers=headers())
        return r.status, await r.text()

    status, text = with_client(server.create_app(guides, TOKEN, PORT), go)
    assert status == 404 and "secret" not in text


# --- H5 to H7 (FR-02): start, reset and the left-over audit index ---

def record(root: Path, name: str, **data) -> None:
    write(root, f"ai/state/{name}", json.dumps(data))


@pytest.fixture
def engine_app(engine_root, app_and_routes):  # noqa: F811 - pytest fixtures
    """(root, app) of the engine screen's fixture project; the orchestrator is a stub."""
    return engine_root, app_and_routes[0]


async def _post(client, path: str, body: dict | None = None) -> tuple[int, dict]:
    r = await client.post(path, json=body or {}, headers=post_headers())
    return r.status, await r.json()


def test_h5_an_ended_run_blocks_neither_start_nor_reset(engine_app, monkeypatch):
    root, app = engine_app
    alive = os.getpid()  # a process that exists: the launched one, not reaped yet
    record(root, "mcp-run.json", pid=alive, mode="loop", task="t")
    record(root, "run.json", pid=alive, started="2026-12-22T10:00:00", ended=None, rc=None)
    monkeypatch.setattr(engine_control, "reset", lambda *a, **k: {"returncode": 0, "output": "reset"})

    async def go(client):
        out = [await _post(client, "/api/engine/reset"), await _post(client, "/api/engine/start", {"uuid": fx.B})]
        record(root, "run.json", pid=alive, started="2026-12-22T10:00:00", ended="2026-12-22T10:05:00", rc=0)
        out.append(await _post(client, "/api/engine/stop"))
        out.append(await _post(client, "/api/engine/reset"))
        out.append(await _post(client, "/api/engine/start", {"uuid": fx.B}))
        return out

    got = with_client(app, go)
    assert [status for status, _ in got] == [409, 409, 409, 200, 200], got
    assert len(FakePopen.calls) == 1


def test_h5_run_record_of_another_pid(engine_app):
    """run.json of an earlier run says nothing about the process launched after it."""
    root, app = engine_app
    record(root, "mcp-run.json", pid=os.getpid(), mode="loop", task="t")
    record(root, "run.json", pid=1234567, started="2026-12-22T10:00:00", ended="2026-12-22T10:05:00", rc=0)

    async def go(client):
        return [await _post(client, "/api/engine/reset"), await _post(client, "/api/engine/start", {"uuid": fx.B})]

    assert [status for status, _ in with_client(app, go)] == [409, 409]
    assert audits_service.start_refusal(root, MANIFEST, "project").startswith("the engine is running")
    record(root, "run.json", pid=os.getpid(), started="2026-12-22T10:00:00", ended="2026-12-22T10:05:00", rc=0)
    assert audits_service.start_refusal(root, MANIFEST, "project") is None


SLOW_TARGET = {"name": "slow", "run": f"{sys.executable} -c 'import time; time.sleep(30)'", "levels": ["system"]}


def test_h6_no_engine_start_during_a_test_run(engine_app):
    root, app = engine_app
    data = yaml.safe_load((root / "ai" / "config.yaml").read_text())
    data["webui"] = {**(data.get("webui") or {}), "test_targets": [SLOW_TARGET]}
    config(root, **data)

    async def go(client):
        started = await _post(client, "/api/tests/run", {"uuid": None, "target": "slow", "level": "system", "targets": []})
        during = await _post(client, "/api/engine/start", {"uuid": fx.B})
        refusal = audits_service.start_refusal(root, MANIFEST, "project")
        await _post(client, "/api/tests/cancel")
        return started, during, refusal, await _post(client, "/api/engine/start", {"uuid": fx.B})

    started, during, refusal, after = with_client(app, go)
    assert started[0] == 200, started
    assert during == (409, {"error": "a test run is in progress"})
    assert refusal == "a test run is in progress"
    assert after[0] == 200, after


def test_h6_start_waits_for_the_writer_lock(engine_app):
    """While another writer (an audit start) holds the lock, Start waits; it then sees the run started meanwhile."""
    root, app = engine_app

    async def go(client):
        assert writer.LOCK.acquire(timeout=5)
        try:
            task = asyncio.create_task(_post(client, "/api/engine/start", {"uuid": fx.B}))
            await asyncio.sleep(0.4)
            waiting = not task.done() and FakePopen.calls == []
            record(root, "run.json", pid=os.getpid(), started="2026-12-22T10:00:00", ended=None, rc=None)
        finally:
            writer.LOCK.release()
        return waiting, await task

    waiting, (status, body) = with_client(app, go)
    assert waiting and status == 409 and "running" in body["error"]
    assert FakePopen.calls == []


def test_h7_left_over_audit_index_is_announced(engine_app):
    root, app = engine_app

    async def left(client) -> bool:
        return (await (await client.get("/api/engine/", headers=headers())).json())["audit_index_left"]

    async def go(client):
        out = [await left(client)]
        write(root, "ai/state/audit-index.md", "# Audit index\n")
        out.append(await left(client))
        record(root, "run.json", pid=os.getpid(), started="2026-12-22T10:00:00", ended=None, rc=None)
        out.append(await left(client))  # an audit run is in progress
        record(root, "run.json", pid=os.getpid(), started="2026-12-22T10:00:00", ended="2026-12-22T10:05:00", rc=0)
        out.append(await left(client))
        out.append((await _post(client, "/api/engine/start", {"uuid": fx.B}))[0])  # not refused
        return out

    assert with_client(app, go) == [False, True, False, True, 200]


ENGINE_STATUS = {
    "engine": {"status": "idle", "task_ref": None, "iteration": None}, "budget": {"present": False}, "overrides": {},
    "roles": {"worker": None, "reviewer": None}, "ready": [{"uuid": fx.B, "title": "Beta", "task": "t", "run_type": "audit"}],
    "run_type": {"name": "loop", "worker": "w", "reviewer": "r"}, "current_run": None, "stopping": False, "item": None,
    "loop_gates": [], "stages_before": [], "audit_index_left": True}
INDEX_NOTE = "audit-index.md is in the engine state: a run now uses the audit recipes. Reset the engine for a normal run."


@needs_node
def test_h7_engine_screen_announces_and_asks(tmp_path):
    got = page(tmp_path, "engine", {"/api/engine/": ENGINE_STATUS, "/api/engine/runs": {"runs": []},
                                    "/api/chat/models": {"providers": []}}, r"""
out.alerts = alerts();
confirmed = false; await press('Start run');
out.refused = [posts.length, confirms.length];
confirmed = true; await press('Start run');
out.posts = posts.map(p => p[0]); out.confirms = confirms;
GETS['/api/engine/'].audit_index_left = false;
await emit('state', { areas: ['engine'] });
out.after = alerts();
await press('Start run');
out.count = [posts.length, confirms.length];
""")
    assert got["alerts"] == [INDEX_NOTE] and got["refused"] == [0, 1]
    assert got["posts"] == ["/api/engine/start"] and all(INDEX_NOTE in c for c in got["confirms"])
    assert got["after"] == [] and got["count"] == [2, 2]


# --- H8 to H10 (FR-03): commit-first ---

def _review_with_two_documents(root: Path) -> list[str]:
    """The two uncommitted documents of the change stage of U."""
    first = create(root, "change", U)["path"]
    second = str(Path(first).with_name(f"change-{U}-second.md"))
    write(root, second, (root / first).read_text())
    return sorted([first, second])


def _commit_first(server, root: Path, docs, paths, *, before_accept=lambda: None, accepts: int = 1) -> dict:
    """Open the review of U, record a commit proposal of paths for it and accept it."""
    app, svc = make_app(server, root, planner=False)
    start = head(root)

    async def go(client):
        status, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        assert status == 201, body
        rid, sid = body["review"]["id"], body["session"]["id"]
        assert sorted(d["path"] for d in body["review"]["documents"]) == docs
        pid = proposals.record(svc.store, sid, {"kind": "commit", "paths": paths, "summary": "docs: x",
                                                "message": "docs: change documents", "review": rid})
        before_accept()
        answers = [await post(client, f"/api/proposals/{pid}/accept", {"session": sid}) for _ in range(accepts)]
        events = events_of(root, sid)
        return {"answers": answers, "state": proposals.state(events, pid), "start": start,
                "decisions": [e for e in events if e["type"] == "decision" and e["proposal"] == pid],
                "approvals": [e for e in events if e["type"] == "approval"]}

    return with_client(app, go)


@pytest.mark.parametrize("case", ["equal", "subset", "superset", "other"])
def test_h8_commit_first_names_exactly_the_reviews_documents(server, chat_root, case):  # noqa: F811
    root = chat_root
    docs = _review_with_two_documents(root)
    write(root, "notes.txt")
    paths = {"equal": list(reversed(docs)), "subset": docs[:1], "superset": docs + ["notes.txt"],
             "other": ["notes.txt"]}[case]
    got = _commit_first(server, root, docs, paths)
    status, body = got["answers"][0]
    if case == "equal":
        assert status == 200 and body["approved"] is True, body
        assert "Co-Authored-By: planner" in log(root, "HEAD~1")
        return
    assert status == 409
    assert body["error"].startswith("the proposal does not name exactly the review's uncommitted documents; "
                                    "use Commit first again (")
    assert ("missing: " in body["error"]) == (case != "superset")
    assert ("in excess: notes.txt" in body["error"]) == (case != "subset")
    assert (docs[1] in body["error"]) == (case != "superset")
    assert head(root) == got["start"] and got["state"] == "pending"
    assert got["decisions"] == [] and got["approvals"] == []


@pytest.mark.parametrize("failure", ["linter", "timeout", "unexpected"])
def test_h9_the_commit_is_recorded_before_a_later_failure(server, chat_root, monkeypatch, failure):  # noqa: F811
    root = chat_root
    docs = [create(root, "change", U)["path"]]

    def break_the_approval():
        if failure == "timeout":
            monkeypatch.setattr(approvals_service, "APPROVE_TIMEOUT", 0.001)
            return
        error = (writer.WriteError(422, "linter ERROR on the written files", ["x.md: ERROR"])
                 if failure == "linter" else RuntimeError("disk gone"))

        def fail(*_a, **_k):
            raise error
        monkeypatch.setattr(writer, "complete_status_locked", fail)

    got = _commit_first(server, root, docs, docs, before_accept=break_the_approval, accepts=2)
    commit = head(root)
    assert fx.git(root, "rev-parse", "HEAD~1").strip() == got["start"]
    status, body = got["answers"][0]
    text = f"the commit {commit[:7]} was made"
    if failure == "timeout":  # the approval failed; the commit's Accept succeeded, as before
        assert text in got["approvals"][0]["message"] and got["approvals"][0]["state"] == "failed"
    else:
        assert status == (422 if failure == "linter" else 500) and text in body["error"], body
        assert got["approvals"] == []
    if failure == "linter":
        assert body["findings"] == ["x.md: ERROR"]
    assert [(d["state"], d["hash"]) for d in got["decisions"]] == [("accepted", commit)]
    assert got["state"] == "accepted" and got["answers"][1][0] == 409  # a second Accept: decided already


def test_h9_direct_commit_and_approve_names_the_commit(server, chat_root, monkeypatch):  # noqa: F811
    root = chat_root
    create(root, "change", U)
    app, _ = make_app(server, root, planner=False)
    monkeypatch.setattr(approvals_service, "APPROVE_TIMEOUT", 0.001)

    async def go(client):
        _, body = await post(client, "/api/reviews", {"uuid": U, "stage": "change"})
        return await post(client, "/api/approvals", {"uuid": U, "stage": "change", "session": body["session"]["id"],
                                                     "review": body["review"]["id"], "commit_message": "docs: x"})

    status, body = with_client(app, go)
    assert status == 422 and f"the commit {head(root)[:7]} was made" in body["error"], body


H10 = [("Co-Authored-By: someone <a@b.c>", False), ("  signed-off-by: x", False), ("Stand-by: mode", False),
       ("Signed-off-by without a colon", True), ("A sentence that names Signed-off-by: in the middle", True)]


@pytest.mark.parametrize("line, accepted", H10)
def test_h10_trailer_lines(server, chat_root, line, accepted):  # noqa: F811
    root = chat_root
    write(root, "notes.txt")
    message = f"docs: notes\n\nBody.\n{line}"
    proposal, problems = proposals.validate_commit(root, {"paths": ["notes.txt"], "message": message})
    assert (proposal is not None) == accepted and (problems == []) == accepted
    if not accepted:
        assert "the GUI adds the Co-Authored-By trailer" in problems[0] and line.strip() in problems[0]
    app, _ = make_app(server, root, planner=False)

    async def go(client):  # typed on the Git screen
        return await post(client, "/api/git/commit", {"paths": ["notes.txt"], "message": message})

    status, body = with_client(app, go)
    assert status == 200, body
    assert line.strip() in log(root)


# --- H11 to H13 (FR-04): git ---

LITERAL_NAMES = [":!x", ":(glob)**", "*.md", ":(literal)a", "a name with spaces.txt"]


def _hook(work: Path, text: str) -> None:
    hook = work / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\n" + text)
    hook.chmod(0o755)


@pytest.mark.parametrize("name", LITERAL_NAMES)
def test_h11_a_path_names_only_that_file(repos, name):  # noqa: F811
    work, _ = repos
    for other in ("a", "x.md", "sub/y.md"):
        write(work, other, "v1\n")
    sh(work, "add", "-A")
    sh(work, "commit", "-q", "-m", "seed")
    for other in ("a", "x.md", "sub/y.md"):
        write(work, other, "v2\n")
    write(work, name, "first\n")

    _hook(work, "exit 1\n")
    with pytest.raises(git_service.GitError):  # add, then rm --cached
        git_service.commit(work, [name], "chore: refused")
    assert {f["path"]: f["status"] for f in git_service.changes(work)} == {
        "a": "M", "x.md": "M", "sub/y.md": "M", name: "??"}
    (work / ".git" / "hooks" / "pre-commit").unlink()

    commit = git_service.commit(work, [name], "chore: one file")
    assert sh(work, "-c", "core.quotePath=false", "show", "-z", "--name-only", "--format=", commit).strip("\0\n") == name
    write(work, name, "second\n")
    text = git_service.diff(work, name)
    assert "+second" in text and "v2" not in text and text.count("diff --git") == 1
    stat = git_service.diff_stat(work, [name])
    assert "1 file changed" in stat and stat.count("|") == 1
    assert {f["path"] for f in git_service.changes(work)} == {"a", "x.md", "sub/y.md", name}


@pytest.mark.parametrize("inherited", [False, True])
def test_h11_a_hook_sees_no_pathspec_variable(repos, monkeypatch, inherited):  # noqa: F811
    work, _ = repos
    for name in git_service.PATHSPEC_VARS:
        monkeypatch.delenv(name, raising=False)
    if inherited:  # the operator's shell has one: it must not reach the commands either
        monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    write(work, "x.md")
    write(work, "y.txt")
    _hook(work, 'env | grep PATHSPECS > hook-env.log\ngit diff --cached --name-only -- "*.md" > hook-files.log\nexit 0\n')
    git_service.commit(work, ["x.md", "y.txt"], "chore: two files")
    assert (work / "hook-env.log").read_text() == ""
    assert (work / "hook-files.log").read_text().split() == ["x.md"]


SSH_CASES = {"none": (None, None, git_service.SSH_COMMAND), "command": ("GIT_SSH_COMMAND", "ssh -v", "ssh -v"),
             "program": ("GIT_SSH", "/usr/bin/plink", None), "config": (None, "ssh -i key", None)}


@pytest.mark.parametrize("case", list(SSH_CASES))
def test_h12_batch_mode_for_network_commands(repos, monkeypatch, case):  # noqa: F811
    work, _ = repos
    variable, value, expected = SSH_CASES[case]
    for name in ("GIT_SSH_COMMAND", "GIT_SSH"):
        monkeypatch.delenv(name, raising=False)
    if variable:
        monkeypatch.setenv(variable, value)
    elif value:
        sh(work, "config", "core.sshCommand", value)
    real, seen = subprocess.run, []

    def spy(cmd, *a, **kw):
        if cmd[0] == "git":
            seen.append((cmd[3], kw["env"].get("GIT_SSH_COMMAND")))
        return real(cmd, *a, **kw)

    monkeypatch.setattr(subprocess, "run", spy)
    write(work, "n.txt")
    git_service.status(work)
    git_service.commit(work, ["n.txt"], "chore: n")
    git_service.fetch(work)
    git_service.push(work)
    git_service.pull_rebase(work)
    network = [(c, v) for c, v in seen if c in ("fetch", "push", "pull")]
    assert network == [("fetch", expected), ("push", expected), ("pull", expected)]
    own = value if variable == "GIT_SSH_COMMAND" else None
    assert {v for c, v in seen if c not in ("fetch", "push", "pull")} == {own}


def test_h13_show(server, repos, monkeypatch):  # noqa: F811
    work, _ = repos
    write(work, "a.txt", "one\n")
    sh(work, "add", "-A")
    sh(work, "commit", "-q", "-m", "feat: a\n\nThe body.\nLine two.\n\nCo-Authored-By: x")
    listed = sh(work, "rev-parse", "HEAD").strip()
    sh(work, "checkout", "-q", "-b", "side", "HEAD~1")
    write(work, "b.txt", "two\n")
    sh(work, "add", "-A")
    sh(work, "commit", "-q", "-m", "feat: b")
    sh(work, "checkout", "-q", "main")
    sh(work, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    merge = sh(work, "rev-parse", "HEAD").strip()
    write(work, "big.txt", "0123456789\n" * 30000)
    sh(work, "add", "-A")
    sh(work, "commit", "-q", "-m", "chore: big")
    big = sh(work, "rev-parse", "HEAD").strip()
    sh(work, "commit", "-q", "--allow-empty", "-m", "chore: unlisted")
    unlisted = sh(work, "rev-parse", "HEAD").strip()
    sh(work, "reset", "-q", "--hard", "HEAD~1")
    (work / "ai" / "state").mkdir(parents=True, exist_ok=True)
    app = server.create_app(work, TOKEN, PORT)
    real, calls = subprocess.run, []

    def spy(cmd, *a, **kw):
        calls.append(list(cmd))
        return real(cmd, *a, **kw)

    monkeypatch.setattr(subprocess, "run", spy)

    async def go(client):
        out = {}
        for name in (listed, merge, big, unlisted, listed[:7], "--help", "HEAD", ""):
            calls.clear()
            r = await client.get("/api/git/show", params={"hash": name}, headers=headers())
            used = bool(name) and any(name in part for cmd in calls for part in cmd if name != "HEAD")
            out[name] = (r.status, await r.json(), used, sum("HEAD" in cmd and "show" in cmd for cmd in calls))
        return out

    got = with_client(app, go)
    status, body, _, _ = got[listed]
    assert status == 200 and set(body) == {"hash", "subject", "body", "author", "date", "diff", "truncated"}
    assert body["subject"] == "feat: a" and body["body"] == "The body.\nLine two.\n\nCo-Authored-By: x"
    assert body["diff"].startswith("diff --git a/a.txt b/a.txt") and "+one" in body["diff"]
    assert body["truncated"] is False and body["hash"] == listed and body["author"] and body["date"]
    assert got[merge][0] == 200 and got[merge][1]["diff"] == "A merge commit without changes of its own."
    assert got[big][1]["truncated"] is True and len(got[big][1]["diff"]) <= git_service.MAX_DIFF
    assert got[big][1]["diff"].endswith("+0123456789")
    for name in (unlisted, listed[:7], "--help", "HEAD", ""):
        assert got[name][0] == 404 and got[name][2] is False and got[name][3] == 0, name


GIT_PAGE = {"/api/git/": {"repository": True, "branch": "main", "remote": {}, "rebase": {"active": False, "conflicts": []},
                          "groups": [{"uuid": None, "title": "Other", "files": [{"path": "n.txt", "status": "M"}]}]},
            "/api/git/log": {"commits": [{"hash": "a" * 40, "short": "aaaaaaa", "subject": "feat: a", "not_pushed": True},
                                         {"hash": "b" * 40, "short": "bbbbbbb", "subject": "feat: b"}]},
            "/api/git/diff": {"path": "n.txt", "diff": "+file line"},
            "/api/git/show?hash=a": {"hash": "a" * 40, "subject": "feat: a", "body": "The body.", "author": "W", "date": "d",
                                     "diff": "diff --git\n+commit line", "truncated": True},
            "/api/git/show?hash=b": {"error": "gone"}}


@needs_node
def test_h13_history_in_the_diff_panel(tmp_path):
    got = page(tmp_path, "git", GIT_PAGE, r"""
const row = part => all().find(n => n.tagName === 'TR' && n.textContent.includes(part));
const panel = () => all().find(n => n.className === 'diff').parentElement.textContent;
out.first = panel();
const r = row('feat: a');
out.row = [r.tabIndex, r.dataset.tip];
r.listeners.click[0](); await tick();
out.commit = panel(); out.selected = [row('feat: a').className, row('n.txt').className];
await emit('state', { areas: ['git'] });
out.kept = panel();
row('n.txt').listeners.click[0](); await tick();
out.file = panel(); out.reselected = [row('feat: a').className, row('n.txt').className];
row('feat: a').listeners.keydown[0]({ key: 'x' }); await tick();
out.other = panel();
row('feat: a').listeners.keydown[0]({ key: 'Enter' }); await tick();
out.keyboard = panel();
row('feat: b').listeners.click[0](); await tick();
out.failed = panel();
""")
    assert got["first"] == got["file"] == got["other"] == "Diff · n.txt+file line"
    assert got["row"] == [0, "git.history-commit"]
    assert got["commit"] == got["kept"] == got["keyboard"]
    for part in ("Commit · aaaaaaa", "feat: a", "The body.", "+commit line", "only its start is shown"):
        assert part in got["commit"], part
    assert "file line" not in got["commit"]
    assert got["selected"] == ["click sel", "click"] and got["reselected"] == ["click", "click sel"]
    assert "Commit: gone" in got["failed"]


# --- H14 to H17 (FR-05): log offsets, the test runner, targets, line numbers ---

def test_h14_offset(server, root):
    config(root, webui={"log_patterns": ["ai/state/*.LOG"]})
    write(root, "ai/state/x.LOG", "0123456789abcdef\n")
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        out = {}
        for offset in ("²", "٣", "-1", "12"):
            r = await client.get("/api/logs/read", params={"path": "ai/state/x.LOG", "offset": offset}, headers=headers())
            out[offset] = (r.status, await r.json())
        return out

    got = with_client(app, go)
    assert [got[o][0] for o in ("²", "٣", "-1", "12")] == [400, 400, 400, 200]
    assert got["²"][1]["field"] == "offset"


def _runner_project(root: Path, monkeypatch, code: str) -> tuple[tests_service.Runner, list]:
    """A runner whose target 't' runs code with this interpreter, and its published events with their time."""
    monkeypatch.setattr(tests_service, "engine_running", lambda _root: False)
    write(root, "job.py", code)
    config(root, webui={"python": sys.executable, "test_targets": [
        {"name": "t", "run": "{python} -u job.py", "levels": ["targeted"]}]})
    events: list = []
    return tests_service.Runner(root, lambda t, d: events.append((time.monotonic(), d))), events


def test_h14_the_last_line_before_a_quiet_time_is_published(root, monkeypatch):
    runner, events = _runner_project(root, monkeypatch,
                                     "import time\nprint('one')\nprint('two')\ntime.sleep(1.5)\nprint('end')\n")
    record = asyncio.run(runner.run(None, "t", "targeted", []))
    assert record["status"] == "pass"
    at = {line: when for when, d in events for line in d["lines"]}
    assert at["two"] - at["one"] <= 2 * tests_service.PUBLISH_INTERVAL + 0.2  # 0.2 s: scheduling on a busy machine
    assert at["end"] - at["two"] > 0.8
    lines = [line for _, d in events for line in d["lines"]]
    assert lines[1:] == ["one", "two", "end"] and not any(d["lines"] == [] and "ended" not in d for _, d in events)


def test_h15_first_record_cannot_be_written(server, root, monkeypatch):
    _runner_project(root, monkeypatch, "print('1 passed')\n")
    app = server.create_app(root, TOKEN, PORT)
    real = tests_service.write_atomic

    async def go(client):
        body = {"uuid": None, "target": "t", "level": "targeted", "targets": []}

        def full(*_a, **_k):
            raise OSError(28, "No space left on device")
        monkeypatch.setattr(tests_service, "write_atomic", full)
        failed = await _post(client, "/api/tests/run", body)
        active = tests_service.run_in_progress(root)
        monkeypatch.setattr(tests_service, "write_atomic", real)
        return failed, active, await _post(client, "/api/tests/run", body)

    failed, active, second = with_client(app, go)
    assert failed == (500, {"error": "the record of the test run cannot be written: No space left on device"})
    assert active is False and second[0] == 200


def test_h15_output_is_bounded_and_counts_are_right(root, monkeypatch):
    runner, events = _runner_project(root, monkeypatch, "print('2 failed, 3 passed in 1s')\n"
                                     "for i in range(5000):\n    print('line', i)\n")
    record = asyncio.run(runner.run(None, "t", "targeted", []))
    assert record["counts"] == {"passed": 3, "failed": 2, "errors": 0, "skipped": 0}
    assert len(runner.output) == len(record["output"]) == tests_service.OUTPUT_KEEP
    assert record["output"][-1] == "line 4999" and record["output"][0] == "line 3000"
    assert sum(len(d["lines"]) for _, d in events) == 5002  # the command, the summary, 5000 lines


@pytest.mark.parametrize("target, problem", [
    ("tests/a.py::T::t[x y]", None), ("tests/a.py::t; rm -rf x", None), ("tests/a.py", None),
    ("tests/a.py::", "followed by a test name"), ("tests/a.py::t\x07", "control characters"),
    ("tests/a.py::t\nu", "control characters"), ("-x::t", "must not start with '-'"), ("@x::t", "must not start with @"),
    ("../a.py::t", "must not contain '..'"), ("/a.py::t", "relative to the project"), ("tests::t", "needs a file"),
    ("tests/b.py::t", "not found"), ("::t", "needs a file"),
])
def test_h16_targets_inside_a_file(root, target, problem):
    write(root, "tests/a.py")
    if problem is not None:
        with pytest.raises(tests_service.TestRunError, match=re.escape(problem)) as e:
            tests_service.validate_targets(root, [target])
        assert e.value.status == 400 and e.value.field == "targets"
        return
    checked = tests_service.validate_targets(root, [target])
    assert checked == [target]
    argv = tests_service.commands(tests_service.BUILTIN, "py", checked)["run"]
    assert argv == ["py", "-m", "pytest", "-q", target]


ODD = ["plain", "bar 1\rbar 2", "form\x0cfeed", "sep\u2028arated\x85next", "windows\r", "last"]


def test_h17_one_line_number(engine_app, app_and_routes):  # noqa: F811
    root, app = engine_app
    routes = app_and_routes[1]
    log = write(root, "ai/state/engine_20261222-100000.LOG", "")
    log.write_bytes("".join(line + "\n" for line in ODD).encode("utf-8"))
    published: list = []
    follower = routes["LogFollower"](lambda: root / "ai" / "state", lambda t, d: published.append(d))
    follower.poll_once()
    with open(log, "ab") as fh:
        fh.write("".join(f"new {line}\n" for line in ODD).encode("utf-8"))
    follower.poll_once()
    with open(log, "ab") as fh:
        fh.write(b"end\n")
    follower.poll_once()

    async def go(client):
        return await (await client.get(f"/api/engine/runs/{log.stem}", headers=headers())).json()

    stored = with_client(app, go)
    numbered = dict(enumerate(stored["log"], stored["from"]))
    live = {d["from"] + n: line for d in published for n, line in enumerate(d["lines"])}
    assert sorted(live) == list(range(len(ODD), 2 * len(ODD) + 1))
    assert live == {n: line for n, line in numbered.items() if n >= len(ODD)}
    assert stored["log"][:len(ODD)] == [line.removesuffix("\r") for line in ODD]
    tail = engine_control.run_log(root, log.stem, tail=2)
    assert tail == "new last\nend\n"
    assert engine_control.run_log(root, log.stem, tail=len(ODD)).startswith("new bar 1\rbar 2\n")


# --- H18 (FR-06): a register row is linked only while it may start ---

def _start_and_create(server, root: Path, sessions_: int, between=lambda: None) -> tuple[list, list]:
    """Start the row 'Build it' in sessions_ sessions, then accept a new issue in each; (answers, register rows)."""
    write(root, "ai/task.md", "# Task Register\n\n" + REGISTER_HEAD + "| — | Build it | Planned | |\n")
    key = tasks_service.read(root).rows[0].key
    app, svc = make_app(server, root)

    async def go(client):
        started = []
        for _ in range(sessions_):
            status, body = await post(client, "/api/tasks/start", {"row": key})
            assert status == 200, body
            started.append(body["session"])
            await wait_idle(svc)
        between()
        out = []
        for sid in started:
            proposal, problems = proposals.validate(root, MANIFEST, proposal_args("issue", None))
            assert problems == []
            pid = proposals.record(svc.store, sid, proposal)
            status, body = await post(client, f"/api/proposals/{pid}/accept", {"session": sid})
            decision = [e for e in events_of(root, sid) if e["type"] == "decision"][-1]
            out.append((status, body, decision))
        return out

    answers = with_client(app, go)
    return answers, [r.cells for r in tasks_service.read(root).rows]


REGISTER_HEAD = "| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
NOT_LINKED = "The register row was not linked: "


def _warned(answer: tuple, part: str) -> None:
    """The work item was created, and the result and the decision (the card) carry the warning."""
    status, body, decision = answer
    assert status == 200 and body["linked"] == body["uuid"], body
    assert [w for w in body["warnings"] if w.startswith(NOT_LINKED)] and part in body["warnings"][-1]
    assert decision["state"] == "accepted" and decision["warnings"] == body["warnings"]


def test_h18_the_first_of_two_sessions_is_linked(server, chat_root):  # noqa: F811
    (first, second), rows = _start_and_create(server, chat_root, 2)
    assert first[0] == 200 and not any(w.startswith(NOT_LINKED) for w in first[1]["warnings"])
    assert [row[0] for row in rows] == [f"`{first[1]['uuid']}`"]
    _warned(second, f"the row already has the ID `{first[1]['uuid']}`")
    assert (chat_root / second[1]["path"]).is_file()


@pytest.mark.parametrize("change", ["deferred", "dropped"])
def test_h18_a_row_that_may_not_start_is_left_alone(server, chat_root, change):  # noqa: F811
    root = chat_root
    path = root / "ai" / "task.md"

    def between():
        if change == "deferred":
            path.write_text(path.read_text().replace("| Planned |", "| Deferred — waiting |"))
        else:
            path.write_text("# Task Register\n\n" + REGISTER_HEAD)

    (answer,), rows = _start_and_create(server, root, 1, between)
    _warned(answer, "the row's status is 'Deferred — waiting'" if change == "deferred"
            else "the row is not in the register any more")
    assert rows == ([["—", "Build it", "Deferred — waiting", ""]] if change == "deferred" else [])


# --- H19 (FR-06): dispositions, close and finding ids ---

def _record_dispositions(svc, root: Path, items: list[dict], report: str = ENGINE_REL) -> str:
    proposal, problems = proposals.validate_dispositions(root, {"report": report, "items": items})
    assert problems == [], problems
    svc.store.create("project")
    return proposals.record(svc.store, "project", proposal)


def _new_sessions(svc) -> list[str]:
    return sorted(e["id"] for e in svc.store.entries() if e["kind"] == "new")


TWO_ISSUES = [{"finding": "F-1", "action": "issue"}, {"finding": "F-2", "action": "issue"}]


@pytest.mark.parametrize("deleted", [False, True], ids=["reused", "deleted meanwhile"])
def test_h19_a_second_accept_reuses_the_opened_sessions(server, audit_root, monkeypatch, deleted):  # noqa: F811
    root = audit_root
    app, svc = make_app(server, root)
    real, calls = audits_service.dispose_many_locked, []

    def refuse_once(*a, **k):
        calls.append(a)
        if len(calls) == 1:
            raise audits_service.AuditError(409, "the report changed", "report")
        return real(*a, **k)

    monkeypatch.setattr(audits_service, "dispose_many_locked", refuse_once)

    async def go(client):
        pid = _record_dispositions(svc, root, TWO_ISSUES)
        first = await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})
        await wait_idle(svc)
        opened = _new_sessions(svc)
        found = proposals.opened(events_of(root, "project"), pid)
        if deleted:
            real_get = svc.store.get
            monkeypatch.setattr(svc.store, "get", lambda s: None if s == found["F-1"] else real_get(s))
        second = await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})
        await wait_idle(svc)
        return first, opened, found, second

    first, opened, found, second = with_client(app, go)
    assert first[0] == 409 and "the report changed" in first[1]["error"]
    assert len(opened) == 2 and sorted(found.values()) == opened
    assert second[0] == 200, second
    used = second[1]["result"]["opened"]
    assert (used == found) != deleted and used["F-2"] == found["F-2"]
    assert len(_new_sessions(svc)) == (3 if deleted else 2)
    view = audits_service.report(root, ENGINE_REL)
    assert {f["id"]: f["disposition"]["ref"] for f in view["findings"]} == {
        f: f"session:{sid}" for f, sid in used.items()}


def test_h19_two_accepts_at_once_open_one_session_per_finding(server, audit_root):  # noqa: F811
    app, svc = make_app(server, audit_root)

    async def go(client):
        pid = _record_dispositions(svc, audit_root, TWO_ISSUES)
        path, body = f"/api/proposals/{pid}/accept", {"session": "project"}
        out = await asyncio.gather(post(client, path, body), post(client, path, body))
        await wait_idle(svc)
        return out

    assert sorted(status for status, _ in with_client(app, go)) == [200, 409]
    assert len(_new_sessions(svc)) == 2


@pytest.mark.parametrize("cause", ["closed", "register", "not utf-8"])
def test_h19_nothing_is_opened_when_the_write_would_be_refused(server, audit_root, cause):  # noqa: F811
    root = audit_root
    app, svc = make_app(server, root)
    report = root / ENGINE_REL

    async def go(client):
        pid = _record_dispositions(svc, root, [TWO_ISSUES[0], {"finding": "F-2", "action": "task", "item": "Do it"}])
        if cause == "closed":
            (report.parent / "closed").mkdir()
            report.rename(report.parent / "closed" / report.name)
        elif cause == "register":
            (root / "ai" / "task.md").write_bytes(b"\xff\xfe")
        else:
            report.write_bytes(report.read_bytes() + b"\xff\n")
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    status, _ = with_client(app, go)
    assert status >= 400 and _new_sessions(svc) == []
    assert proposals.opened(events_of(root, "project"), "p-1") == {}


def _disposed(root: Path) -> None:
    for finding in ("F-1", "F-2"):
        audits_service.dispose(root, ENGINE_REL, finding, "none", "x")


def test_h19_close_moves_the_report_back(audit_root):  # noqa: F811
    """The index is tracked and git's index is locked, so 'git mv' fails after the report was moved."""
    root = audit_root
    _disposed(root)
    fx.git(root, "add", INDEX_REL)
    lock = root / ".git" / "index.lock"
    lock.write_text("")
    before = (root / ENGINE_REL).read_bytes()
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.close(root, ENGINE_REL)
    assert e.value.status == 500 and e.value.message.startswith("the audit was not closed: git mv")
    assert "index.lock" in e.value.message and "stays in" not in e.value.message
    assert (root / ENGINE_REL).read_bytes() == before and (root / INDEX_REL).is_file()
    assert not list((root / ENGINE_REL).parent.glob("closed/audit-1a2b3c4d*"))
    lock.unlink()
    assert audits_service.close(root, ENGINE_REL)["index"].endswith("closed/audit-1a2b3c4d-index.md")


def test_h19_close_names_what_could_not_be_moved_back(audit_root, monkeypatch):  # noqa: F811
    root = audit_root
    _disposed(root)
    real = audits_service._move

    def move(project_root, src, dst):
        if "closed" in str(src.parent) or src.name.endswith("index.md"):
            raise OSError(5, "Input/output error")
        return real(project_root, src, dst)

    monkeypatch.setattr(audits_service, "_move", move)
    with pytest.raises(audits_service.AuditError, match=r"audit-1a2b3c4d-report.md stays in .*closed/"):
        audits_service.close(root, ENGINE_REL)


IDS = {"F4-01": True, "SEC-001-a": True, "x" * 64: True, "1.0": True, "yes": True, "`#{}:&é'\"": True,
       "x" * 65: False, "SEC 1": False}


@pytest.mark.parametrize("fid", list(IDS))
def test_h19_finding_ids(audit_root, fid):  # noqa: F811
    root = audit_root
    text = (root / T08_REL).read_text().replace('id: "H-01"', "id: " + json.dumps(fid))
    write(root, T08_REL, text)
    listed = audits_service.report(root, T08_REL)["findings"]
    assert listed[0]["id"] == fid
    if not IDS[fid]:
        with pytest.raises(audits_service.AuditError) as e:
            audits_service.dispose(root, T08_REL, fid, "none", "x")
        assert e.value.status == 400
        return
    _, problems = proposals.validate_dispositions(root, {"report": T08_REL, "items": [
        {"finding": fid, "action": "none", "reason": "x"}]})
    assert problems == []
    assert audits_service.check_ref(root, f"{T08_REL} {fid}") == (T08_REL, fid)
    audits_service.dispose(root, T08_REL, fid, "none", "A reason.")
    view = audits_service.dispose(root, T08_REL, "F-2", "none", "Another.")
    assert [f["disposition"]["id"] for f in view["findings"]] == [fid, "F-2"] and view["open"] == []
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.dispose(root, T08_REL, fid + "x" if len(fid) < 64 else "y", "none", "x")
    assert e.value.status == 404


# --- H21 (FR-06): hidden findings of an engine report ---

def _finding(severity: str | None, text: str) -> str:
    lines = ["- **Type:** security", f"- **Location:** line {len(text)}", f"- **Description:** {text}"]
    return "\n".join(lines + ([f"- **Severity:** {severity}"] if severity else [])) + "\n"


def _listed(body: str) -> list[tuple[str, str, str]]:
    return [(f["id"], f["severity"], f["text"])
            for f in audits_service.engine_findings(f"## src/a.py :: load  [iteration 1]\n{body}")]


def test_h21_every_finding_below_one_heading_is_listed():
    text = "## src/a.py :: load  [iteration 1]\n" + _finding("high", "A key.") + _finding("low", "Long.")
    got = audits_service.engine_findings(text)
    assert [(f["id"], f["severity"], f["location"], f["text"]) for f in got] == [
        ("F-1", "high", "src/a.py :: load, line 6", "A key."), ("F-2", "low", "src/a.py :: load, line 5", "Long.")]
    three = _finding("high", "One.") + "\n" + _finding(None, "Two.") + _finding("low", "Three.")
    assert _listed(three) == [("F-1", "high", "One."), ("F-2", "unknown", "Two."), ("F-3", "low", "Three.")]


@pytest.mark.parametrize("body", ["- No findings.\n* Severity: high\n* Description: A key.\n",
                                  "The key is in the source.\n\n- No findings.\n",
                                  "- No findings except the key in line 3.\n", "- No findings.\n- No findings.\n"])
def test_h21_a_no_findings_line_hides_nothing(body):
    assert _listed(body) == [("F-1", "unknown", audits_service.UNREADABLE)]


@pytest.mark.parametrize("body", ["- No findings.\n", "\n- No findings\n\n", "- NO FINDINGS.\n", "-  no findings\n"])
def test_h21_plain_no_findings_is_skipped(body):
    assert _listed(body) == []


@needs_node
def test_h21_unknown_severities_are_counted_and_shown(audit_root, tmp_path):  # noqa: F811
    root = audit_root
    write(root, ENGINE_REL, "## src/a.py :: load\n" + _finding("blocker", "One.") + _finding(None, "Two."))
    report = audits_service.report(root, ENGINE_REL)
    assert [f["severity"] for f in report["findings"]] == ["blocker", "unknown"]
    got = page(tmp_path, "audits", {"/api/audits/": {"reports": [report], "targets": [], "start_refusal": None},
                                    "/api/chat/models": {"providers": []}}, r"""
const m = await import('./screen.mjs');
out.counts = [JSON.parse(process.argv[2])['/api/audits/'].reports[0], { counts: { high: 1, unknown: 1 } },
              { counts: { high: 0 } }, {}].map(m.counts);
out.text = text();
""")
    assert got["counts"] == ["2 unknown", "H 1 · 1 unknown", "none", "none"]
    assert "2 unknown" in got["text"]


@pytest.mark.parametrize("rel", [ENGINE_REL, T08_REL], ids=["engine", "t08"])
def test_h21_a_report_that_is_not_utf8(server, audit_root, rel):  # noqa: F811
    root = audit_root
    first = "F-1" if rel == ENGINE_REL else "H-01"
    audits_service.dispose(root, rel, first, "none", "x")
    audits_service.dispose(root, rel, "F-2", "none", "x")
    path = root / rel
    word = b"read error" if rel == ENGINE_REL else b"final failure"
    path.write_bytes(path.read_bytes().replace(word, b"\xff" + word, 1))
    before = path.read_bytes()
    (view,) = [r for r in audits_service.reports(root) if r["path"] == rel]
    assert view["warnings"] == ["The report is not valid UTF-8; dispositions cannot be recorded."]
    assert "\ufffd" in view["findings"][0]["text"] and view["open"] == []
    app, svc = make_app(server, root)

    async def go(client):
        body = {"report": rel, "finding": first}
        return [await post(client, "/api/audits/dispose", {**body, "action": "none", "reason": "y"}),
                await post(client, "/api/audits/close", {"report": rel}),
                await post(client, "/api/audits/issue", body)]

    for status, body in with_client(app, go):
        assert status == 409 and "not valid UTF-8" in body["error"], body
    assert path.read_bytes() == before and _new_sessions(svc) == []
    _, problems = proposals.validate_task(root, MANIFEST, {"item": "x", "audit_ref": f"{rel} {first}"})
    assert any("not valid UTF-8" in p for p in problems)


# --- H20 (FR-07): the engine logger between tests ---

POLLUTE = """
import logging
LOG = logging.getLogger("engine")
ADDED = []

def test_a_changes_the_logger(tmp_path):
    ADDED.append(logging.FileHandler(tmp_path / "x.LOG"))
    LOG.addHandler(ADDED[0])
    LOG.setLevel(logging.DEBUG)
    LOG.propagate = False
    LOG.disabled = True

def test_b_finds_it_restored(caplog):
    assert (LOG.propagate, LOG.disabled, LOG.level, LOG.handlers) == (True, False, logging.NOTSET, [])
    assert ADDED[0].stream is None  # closed
    LOG.warning("seen")
    assert "seen" in caplog.text
"""


@pytest.mark.parametrize("folder", ["webui", "engine", "core"])
def test_h20_the_engine_logger_is_restored(tmp_path, folder):
    """Two tests in one process, with the conftest.py of the folder."""
    (tmp_path / "test_pollute.py").write_text(POLLUTE, encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(REPO / "tests" / folder))
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "conftest", "-p", "no:cacheprovider",
                           "--basetemp", str(tmp_path / "base"), "test_pollute.py"],
                          cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "2 passed" in done.stdout, done.stdout + done.stderr


def test_h20_a_web_test_starts_with_a_clean_logger(tmp_path):
    """A logger changed before the first test (setup_logging at import, for example) is reset for the test."""
    (tmp_path / "test_start.py").write_text(
        "import logging\nLOG = logging.getLogger('engine')\nLOG.propagate = False\nLOG.setLevel(10)\n"
        "def test_start():\n    assert LOG.propagate and LOG.level == 0 and not LOG.handlers\n", encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(REPO / "tests" / "webui"))
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "conftest", "-p", "no:cacheprovider",
                           "test_start.py"], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stdout + done.stderr
