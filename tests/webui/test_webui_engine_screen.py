"""Engine screen routes, the forced-stop fallback and the live log
(change-4ada53af FR-03; prompt-4ada53af V13 to V15, V24 for the engine screen).

The fixture project is the services fixture (fixture_project.build) with
ai/config.yaml and the repository's ai/engine/ and ai/core/ linked in, so
the task check runs the real stages.py. The orchestrator launch is stubbed.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from proposal_support import project as proposal_project
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, load_server, with_client

import engine_control
from fixture_project import A, B

ORIGIN = f"http://{HOST_HEADER}"
ENGINE_JS = REPO / "ai" / "webui" / "src" / "plugins" / "engine" / "screen.js"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


_REAL_POPEN = subprocess.Popen


class FakePopen:
    """The engine process (orchestrator.py): never ends; other commands run for real."""
    calls: list = []

    def __new__(cls, cmd, *a, **kw):
        if not any(str(c).endswith("orchestrator.py") for c in cmd):
            return _REAL_POPEN(cmd, *a, **kw)
        return super().__new__(cls)

    def __init__(self, cmd, *a, **kw):
        FakePopen.calls.append(cmd)
        self.pid = 424242

    def poll(self):
        return None


@pytest.fixture
def root(tmp_path):
    root = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", root / "ai" / "core")
    return root


def engine_module(app, server):
    plugin = next(p for p in app[server.PLUGINS_KEY] if p.id == "engine")
    return plugin.register.__globals__


@pytest.fixture
def app_and_routes(root, monkeypatch):
    server = load_server()
    FakePopen.calls = []
    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    app = server.create_app(root, TOKEN, PORT)
    routes = engine_module(app, server)
    yield app, routes
    routes["_PROCS"].clear()


# --- V13 -------------------------------------------------------------------------------------

def test_v13_routes(root, app_and_routes):
    app, routes = app_and_routes
    state = root / "ai" / "state"

    async def go(client):
        r = await client.get("/api/engine/", headers=headers())
        assert r.status == 200
        body = await r.json()
        assert body["engine"]["status"] == "idle"
        assert [i["uuid"] for i in body["ready"]] == [B]
        assert body["ready"][0]["task"] == f"ai/workspace/prompt/prompt-{B}-beta.md"
        assert body["ready"][0]["run_type"] == "loop"
        assert set(body["roles"]) == {"worker", "reviewer"}

        r = await client.post("/api/engine/start", json={"uuid": A}, headers=post_headers())
        assert r.status == 409
        assert "not ready to run" in (await r.json())["error"]
        assert FakePopen.calls == []

        r = await client.post("/api/engine/start", json={"uuid": B, "worker_model": "wm-1"},
                              headers=post_headers())
        assert r.status == 200, await r.text()
        record = (await r.json())["record"]
        assert record["overrides"] == {"worker": "wm-1"}
        cmd = FakePopen.calls[-1]
        assert cmd[cmd.index("--task") + 1] == f"ai/workspace/prompt/prompt-{B}-beta.md"
        assert cmd[cmd.index("--mode") + 1] == "loop"
        assert cmd[cmd.index("--worker-model") + 1] == "wm-1"

        r = await client.get("/api/engine/", headers=headers())
        assert (await r.json())["overrides"] == {"worker": "wm-1"}

        r = await client.post("/api/engine/start", json={"uuid": B}, headers=post_headers())
        assert r.status == 409  # a stop is not pending, but the launched run is live: refused below

        r = await client.post("/api/engine/reset", json={}, headers=post_headers())
        assert r.status == 409

        r = await client.post("/api/engine/stop", json={}, headers=post_headers())
        assert r.status == 200
        assert (state / "STOP").read_text().splitlines()[0] == "webui"
        return True

    assert with_client(app, go)


def test_v13_start_refuses_while_run_json_running(root, app_and_routes):
    app, _ = app_and_routes
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "run.json").write_text(json.dumps({"pid": os.getpid(), "started": "2026-12-19T10:00:00",
                                                "ended": None, "rc": None}))

    async def go(client):
        r = await client.post("/api/engine/start", json={"uuid": B}, headers=post_headers())
        return r.status, (await r.json())["error"]

    status, error = with_client(app, go)
    assert status == 409 and "running" in error
    assert FakePopen.calls == []


def test_v13_bad_bodies(root, app_and_routes):
    app, _ = app_and_routes

    async def go(client):
        out = []
        for body in ({"uuid": "x"}, {"uuid": B, "worker_model": "--model=evil"}, {"uuid": B, "reviewer_model": 5}):
            r = await client.post("/api/engine/start", json=body, headers=post_headers())
            out.append(r.status)
        r = await client.post("/api/engine/stop", json={}, headers=post_headers())
        out.append(r.status)
        return out

    assert with_client(app, go) == [400, 400, 400, 409]
    assert FakePopen.calls == []


def test_v13_runs_and_run_view(root, app_and_routes):
    app, _ = app_and_routes
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    p = "2026-12-19 10:00:00,000 INFO "
    (state / "engine_20261219-100000.LOG").write_text(
        p + "engine start mode=loop worker=omlx:wm reviewer=omlx:rm state_dir=x\n"
        + p + "loop iteration 1/2\n" + p + "gate=syntax type=built_in result=PASS\n"
        + p + "SHIPPED iteration=1\n" + p + "engine end rc=0\n")

    async def go(client):
        runs = await (await client.get("/api/engine/runs", headers=headers())).json()
        one = await (await client.get("/api/engine/runs/engine_20261219-100000", headers=headers())).json()
        missing = await client.get("/api/engine/runs/engine_20990101-000000", headers=headers())
        return runs, one, missing.status

    runs, one, missing = with_client(app, go)
    assert runs["runs"][0]["outcome"] == "SHIPPED"
    assert one["gates"] == [{"iteration": 1, "gate": "syntax", "type": "built_in", "result": "PASS"}]
    assert one["log"][-1].endswith("engine end rc=0") and one["from"] == 0
    assert missing == 404


# --- V14 -------------------------------------------------------------------------------------

def test_v14_forced_fallback(root, monkeypatch):
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    routes = engine_module(app, server)
    monkeypatch.setitem(routes, "FORCE_DELAY", 0.1)
    calls = []
    monkeypatch.setattr(engine_control, "force_stop", lambda state_dir, pid: calls.append(pid))
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "mcp-run.json").write_text(json.dumps({"pid": proc.pid}))
    try:
        async def go(client):
            r = await client.post("/api/engine/stop", json={}, headers=post_headers())
            assert r.status == 200
            await asyncio.sleep(0.6)
            return True

        assert with_client(app, go)
    finally:
        proc.kill()
        proc.wait()
    assert calls == [proc.pid]


def test_v14_no_force_when_the_run_ended(root, monkeypatch):
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    routes = engine_module(app, server)
    calls = []
    monkeypatch.setattr(engine_control, "force_stop", lambda state_dir, pid: calls.append(pid))
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    assert asyncio.run(routes["force_later"](state, 99999999, 0.01)) is False
    assert calls == []


# --- V15 -------------------------------------------------------------------------------------

def test_v15_log_lines_published_once(tmp_path):
    server = load_server()  # puts the plugin's imports on sys.path
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "engine_routes_v15", REPO / "ai" / "webui" / "src" / "plugins" / "engine" / "routes.py")
    routes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(routes)
    state = tmp_path / "state"
    state.mkdir()
    old = state / "engine_20261219-100000.LOG"
    old.write_text("a\nb\n")
    published = []
    follower = routes.LogFollower(lambda: state, lambda t, d: published.append((t, d)))
    follower.poll_once()
    assert published == []                       # lines present at start are not published
    with open(old, "a") as fh:
        fh.write("c\nd")
    follower.poll_once()
    with open(old, "a") as fh:
        fh.write("\n")
    follower.poll_once()
    follower.poll_once()                         # nothing new
    new = state / "engine_20261219-110000.LOG"
    new.write_text("x\ny\n")
    follower.poll_once()
    assert published == [
        ("engine.log", {"run": old.stem, "lines": ["c"], "from": 2}),
        ("engine.log", {"run": old.stem, "lines": ["d"], "from": 3}),
        ("engine.log", {"run": new.stem, "lines": ["x", "y"], "from": 0}),
    ]
    lines = [ln for _, d in published for ln in d["lines"]]
    assert len(lines) == len(set(lines))


def test_v15_follower_runs_with_the_app(root, monkeypatch):
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    routes = engine_module(app, server)
    monkeypatch.setitem(routes, "POLL_INTERVAL", 0.05)
    hub = app[server.HUB_KEY]
    sub = hub.subscribe()
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)

    async def go(client):
        await asyncio.sleep(0.2)
        (state / "engine_20261219-120000.LOG").write_text("one\n")
        await asyncio.sleep(0.3)
        out = []
        while not sub.queue.empty():
            out.append(sub.queue.get_nowait())
        return out

    messages = with_client(app, go)
    assert any(m and m.startswith("event: engine.log") and '"one"' in m for m in messages)


# --- V24 (engine screen) ---------------------------------------------------------------------

def test_v24_engine_screen_static():
    text = ENGINE_JS.read_text()
    assert "innerHTML" not in text and ".style." not in text and "style=" not in text
    assert "<script" not in text and "http://" not in text and "https://" not in text
    for action in ("'Stop'", "'Reset'"):
        at = text.index(f"button({action}")
        assert "window.confirm(" in text[at:at + 300]
    assert "Simulated outcome" not in text and "(simulated)" not in text
    assert "runBusy" in text
    assert "Explain this engine run. Do not propose changes while it is running." in text
    assert "The engine run ended BLOCKED. Propose the revision of the" in text
    plugin = (REPO / "ai" / "webui" / "src" / "plugins" / "engine" / "plugin.yaml").read_text()
    assert re.search(r"^id: engine$", plugin, re.M) and re.search(r"^order: 50$", plugin, re.M)
