"""Log service, Logs plugin and the security rules of the new routes (change-c33c9452 FR-04 to FR-06).

V12 and V13 (log service), V14 (POST /api/logs/collect), V15 (the security
cases of FR-06 for the tests and logs routes) and the Logs part of V16
(static checks of the screen) of prompt-c33c9452.

R4 and R6 of prompt-6a770fc6 (change-6a770fc6 FR-02, FR-04): symbolic links
that leave their admitting root, and backslashes in patterns and readable
paths.
"""

from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path

import pytest
import yaml

from webui_support import PORT, REPO, TOKEN, headers, with_client

from services import logs as logs_service
from services import tests as tests_service

PLUGIN = REPO / "ai" / "webui" / "src" / "plugins" / "logs"
ORIGIN = f"http://127.0.0.1:{PORT}"
POST = {"X-AIGO-Token": TOKEN, "Origin": ORIGIN}


def write(root: Path, rel: str, text: str = "x\n", mtime: float | None = None) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def write_config(root: Path, data: dict) -> None:
    write(root, "ai/config.yaml", yaml.safe_dump(data))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    (r / "ai" / "state").mkdir(parents=True)
    return r


# --- V12 ---

def test_v12_files(root, tmp_path):
    outside = write(tmp_path / "outside", "secret.log", "secret\n")
    write(root, "ai/state/engine_20261219_100000.LOG", "e1\n", mtime=1_000_000)
    write(root, "ai/state/other.log", "not an engine log\n", mtime=1_000_001)
    write(root, "ai/logs/archive/engine_20261218_090000.LOG", "e0\n", mtime=999_000)
    write(root, "logs/app.log", "a\n", mtime=1_000_100)
    write(root, "logs/device/dev.log", "d\n", mtime=1_000_200)
    write(root, "logs/ignored.log", "i\n", mtime=1_000_050)
    write(root, ".gitignore", "logs/ignored.log\n")
    write(root, "src/x.log", "s\n")
    os.symlink(outside, root / "logs" / "link.log")
    os.symlink(outside.parent, root / "logs" / "linkdir")
    write_config(root, {"loop": {"log_archive_dir": "ai/logs/archive"},
                        "webui": {"readable_paths": ["logs/", "/etc", "ai/x"],
                                  "log_patterns": ["logs/*.log", "logs/**/*.log", "src/*.log", "*.log", "../x/*.log"]}})
    got = logs_service.listing(root)
    assert [(f["path"], f["source"]) for f in got["files"]] == [
        ("logs/device/dev.log", "pattern"), ("logs/app.log", "pattern"), ("logs/ignored.log", "pattern"),
        ("ai/state/engine_20261219_100000.LOG", "engine"), ("ai/logs/archive/engine_20261218_090000.LOG", "engine")]
    assert got["files"][1]["size"] == 2 and got["files"][1]["mtime"]
    assert got["errors"] == [
        "webui.readable_paths: /etc: must be relative to the project",
        "webui.readable_paths: ai/x: lies in ai/, which is readable anyway",
        "webui.log_patterns: src/*.log: must lie below ai/ or below one of webui.readable_paths",
        "webui.log_patterns: *.log: must lie below ai/ or below one of webui.readable_paths",
        "webui.log_patterns: ../x/*.log: must not contain '..'"]


def test_v12_pattern_below_ai_and_defaults(root):
    write(root, "ai/state/engine_1.LOG")
    write(root, "ai/notes/run.log")
    assert [f["path"] for f in logs_service.files(root)] == ["ai/state/engine_1.LOG"]  # no config: engine logs
    write_config(root, {"webui": {"log_patterns": ["ai/notes/*.log"]}})
    assert {f["path"] for f in logs_service.files(root)} == {"ai/state/engine_1.LOG", "ai/notes/run.log"}


def test_v12_fixed_part():
    assert logs_service.fixed_part("logs/device/*.log") == "logs/device"
    assert logs_service.fixed_part("logs/**/x.log") == "logs"
    assert logs_service.fixed_part("logs/app.log") == "logs/app.log"
    assert logs_service.fixed_part("*.log") == ""


# --- V13 ---

def test_v13_read_offsets(root):
    path = write(root, "ai/state/engine_1.LOG", "one\ntwo\n")
    got = logs_service.read(root, "ai/state/engine_1.LOG")
    assert got == {"text": "one\ntwo\n", "offset": 8, "size": 8, "truncated": False, "reset": False}
    with open(path, "a") as f:
        f.write("three\n")
    got = logs_service.read(root, "ai/state/engine_1.LOG", got["offset"])
    assert got["text"] == "three\n" and got["offset"] == 14 and got["reset"] is False
    path.write_text("new\n")
    got = logs_service.read(root, "ai/state/engine_1.LOG", got["offset"])
    assert got == {"text": "new\n", "offset": 4, "size": 4, "truncated": False, "reset": True}
    got = logs_service.read(root, "ai/state/engine_1.LOG", 0, max_bytes=2)
    assert got["text"] == "ne" and got["truncated"] is True and got["offset"] == 2
    path.write_bytes(b"bad \xff byte\n")
    assert "\ufffd" in logs_service.read(root, "ai/state/engine_1.LOG")["text"]
    with pytest.raises(KeyError):
        logs_service.read(root, "ai/config.yaml")


# --- V14 ---

def test_v14_collect(server, root):
    write(root, "collect.py", "open('logs/device/pulled.log', 'w').write('pulled\\n')\nprint('pulled', flush=True)\n")
    write(root, "logs/device/old.log", "old\n", mtime=1_000_000)
    write(root, "slow.py", "import time\ntime.sleep(30)\n")
    write_config(root, {"webui": {"readable_paths": ["logs"], "log_patterns": ["logs/device/*.log"],
                                  "test_targets": [{"name": "dev", "run": "{python} slow.py",
                                                    "collect": "{python} collect.py", "levels": ["system"]},
                                                   {"name": "nocollect", "run": "x", "levels": ["system"]}]}})
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        out = {}
        r = await client.get("/api/logs/", headers=headers())
        out["overview"] = await r.json()
        r = await client.post("/api/logs/collect", headers=headers(**POST), json={"target": "dev"})
        out["collect"] = (r.status, await r.json())
        r = await client.post("/api/logs/collect", headers=headers(**POST), json={"target": "nocollect"})
        out["nocollect"] = (r.status, await r.json())
        r = await client.post("/api/tests/run", headers=headers(**POST),
                              json={"target": "dev", "level": "system", "targets": []})
        out["run"] = r.status
        r = await client.post("/api/logs/collect", headers=headers(**POST), json={"target": "dev"})
        out["busy"] = (r.status, await r.json())
        await client.post("/api/tests/cancel", headers=headers(**POST), json={})
        return out

    got = with_client(app, go)
    assert got["overview"]["targets"] == ["dev"] and got["overview"]["items"] == []
    assert [f["path"] for f in got["overview"]["files"]] == ["logs/device/old.log"]
    status, body = got["collect"]
    assert status == 200 and body["run"]["status"] == "pass" and body["run"]["kind"] == "collect"
    assert [f["path"] for f in body["files"]] == ["logs/device/pulled.log"]
    assert got["nocollect"][0] == 409
    assert got["run"] == 200
    assert got["busy"] == (409, {"error": "a test run is in progress"})


def test_v14_collect_refused_while_engine_runs(server, root, monkeypatch):
    write_config(root, {"webui": {"test_targets": [{"name": "dev", "run": "x", "collect": "{python} -V",
                                                    "levels": ["system"]}]}})
    monkeypatch.setattr(tests_service.engine_control, "engine_state", lambda _d: {"status": "running"})
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        r = await client.post("/api/logs/collect", headers=headers(**POST), json={"target": "dev"})
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 409 and "engine run" in body["error"]


# --- V15 (FR-06) ---

def test_v15_post_routes_refused_without_token_cookie_or_origin(server, root):
    write(root, "marker.py", "open('ran.txt', 'w').write('x')\n")
    write_config(root, {"webui": {"test_targets": [{"name": "m", "run": "{python} marker.py",
                                                    "collect": "{python} marker.py", "levels": ["full suite"]}]}})
    app = server.create_app(root, TOKEN, PORT)
    bodies = {"/api/tests/run": {"target": "m", "level": "full suite", "targets": []},
              "/api/tests/cancel": {}, "/api/logs/collect": {"target": "m"}}
    cases = [headers(Origin=ORIGIN),                                         # no token
             headers(cookie=None, **POST),                                   # no cookie
             headers(**{"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"}),  # foreign Origin
             headers(**{"X-AIGO-Token": TOKEN})]                             # no Origin

    async def go(client):
        out = []
        for path, body in bodies.items():
            for h in cases:
                r = await client.post(path, headers=h, json=body)
                out.append((path, r.status))
        await asyncio.sleep(0.3)
        return out

    got = with_client(app, go)
    assert all(status in (401, 403) for _path, status in got), got
    assert not (root / "ran.txt").exists()  # no command run


def test_v15_read_paths_and_targets(server, root, tmp_path):
    outside = write(tmp_path / "outside", "secret.log", "secret\n")
    write(root, "logs/app.log", "a\n")
    os.symlink(outside, root / "logs" / "link.log")
    write(root, "tests/test_a.py", "")
    write(root, "-k", "")  # exists: refused for its leading '-'
    write(root, "marker.py", "open('ran.txt', 'w').write('x')\n")
    write_config(root, {"webui": {"readable_paths": ["logs"], "log_patterns": ["logs/*.log"],
                                  "test_targets": [{"name": "m", "run": "{python} marker.py {targets}",
                                                    "levels": ["targeted"]}]}})
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        out = {}
        for p in ("logs/app.log", "ai/config.yaml", "../x", "logs/../ai/config.yaml", str(outside),
                  "logs/link.log", "marker.py", ""):
            r = await client.get("/api/logs/read", headers=headers(), params={"path": p, "offset": "0"})
            out[p] = (r.status, await r.json())
        r = await client.get("/api/logs/read", headers=headers(), params={"path": "logs/app.log", "offset": "-1"})
        out["offset"] = r.status
        for t in ("../x", "/etc", "-k", "tests/missing.py"):
            r = await client.post("/api/tests/run", headers=headers(**POST),
                                  json={"target": "m", "level": "targeted", "targets": [t]})
            out["t:" + t] = (r.status, await r.json())
        await asyncio.sleep(0.3)
        return out

    got = with_client(app, go)
    assert got["logs/app.log"][0] == 200 and got["logs/app.log"][1]["text"] == "a\n"
    for p in ("ai/config.yaml", "../x", "logs/../ai/config.yaml", str(outside), "logs/link.log", "marker.py", ""):
        status, body = got[p]
        assert status == 404 and "text" not in body, p
    assert got["offset"] == 400
    for t in ("../x", "/etc", "-k", "tests/missing.py"):
        status, body = got["t:" + t]
        assert status == 400 and body["field"] == "targets", t
    assert not (root / "ran.txt").exists()



# --- R4, R6 (change-6a770fc6 FR-02, FR-04) ---

def test_r4_links_stay_below_their_admitting_root(root):
    write(root, ".env", "SECRET=1\n")
    write(root, ".gitignore", ".env\n")
    write(root, "logs/real.log", "real\n")
    write(root, "ai/notes/n.log", "n\n")
    os.symlink("../.env", root / "logs" / "x.log")
    os.symlink("real.log", root / "logs" / "y.log")
    os.symlink("../../.env", root / "ai" / "state" / "engine_1.LOG")
    os.symlink("../../logs/real.log", root / "ai" / "state" / "engine_2.LOG")  # another allowed root
    write_config(root, {"webui": {"readable_paths": ["logs/"], "log_patterns": ["logs/*.log", "ai/notes/*.log"]}})
    listed = {f["path"] for f in logs_service.files(root)}
    assert listed == {"logs/real.log", "logs/y.log", "ai/notes/n.log"}
    for path in ("logs/x.log", "ai/state/engine_1.LOG", "ai/state/engine_2.LOG"):
        with pytest.raises(KeyError):
            logs_service.read(root, path)
    assert logs_service.read(root, "logs/y.log")["text"] == "real\n"


def test_r4_read_checks_the_opened_file(root, monkeypatch):
    write(root, ".env", "SECRET=1\n")
    link = root / "logs" / "x.log"
    write(root, "logs/x.log", "fine\n")
    write_config(root, {"webui": {"readable_paths": ["logs"], "log_patterns": ["logs/*.log"]}})
    listed = logs_service._scan(root)
    assert logs_service.read(root, "logs/x.log")["text"] == "fine\n"
    link.unlink()
    os.symlink("../.env", link)  # swapped after the listing
    monkeypatch.setattr(logs_service, "_scan", lambda _root: listed)
    with pytest.raises(KeyError):
        logs_service.read(root, "logs/x.log")


def test_r4_engine_log_in_archive_folder(root):
    write(root, ".env", "SECRET=1\n")
    write(root, "ai/logs/archive/engine_0.LOG", "e0\n")
    os.symlink("../../../.env", root / "ai" / "logs" / "archive" / "engine_9.LOG")
    write_config(root, {"loop": {"log_archive_dir": "ai/logs/archive"}})
    assert {f["path"] for f in logs_service.files(root)} == {"ai/logs/archive/engine_0.LOG"}


def test_r6_backslash_refused(root):
    write(root, "logs\\y.txt", "root file\n")
    write(root, "logs/y.txt", "y\n")
    write_config(root, {"webui": {"readable_paths": ["logs\\", "logs/"], "log_patterns": ["logs\\y.txt"]}})
    got = logs_service.listing(root)
    assert got["files"] == []
    assert got["errors"] == ["webui.readable_paths: logs\\: backslash not allowed",
                             "webui.log_patterns: logs\\y.txt: backslash not allowed"]
    with pytest.raises(KeyError):
        logs_service.read(root, "logs\\y.txt")
    write_config(root, {"webui": {"readable_paths": ["logs\\"], "log_patterns": ["logs/*.txt"]}})
    got = logs_service.listing(root)
    assert got["files"] == [] and "webui.readable_paths: logs\\: backslash not allowed" in got["errors"]
    assert logs_service.fixed_part("logs\\y.txt") == "logs\\y.txt"


# --- V16 (Logs screen) ---

def _code(path: Path) -> str:
    text = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    return "\n".join(re.sub(r"(^|\s)//.*$", "", line) for line in text.splitlines())


def test_v16_logs_screen_static():
    code = _code(PLUGIN / "screen.js")
    assert "innerHTML" not in code and "outerHTML" not in code and "insertAdjacentHTML" not in code
    assert ".style" not in code and "setAttribute('style'" not in code
    assert "http://" not in code and "https://" not in code
    assert "export async function render(api)" in code
    # Follow polls /read with the last offset
    assert "/api/logs/read?path=${encodeURIComponent(path)}&offset=${offset}" in code
    assert "readUrl(path, st.offset)" in code and "FOLLOW_MS = 1000" in code
    assert "'Explain these log lines.'" in code and "MAX_LINES_SENT = 200" in code
    assert "Ask planner about these lines" in code and "Collect from " in code and "' Follow'" in code
    assert yaml.safe_load((PLUGIN / "plugin.yaml").read_text()) == {
        "id": "logs", "label": "Logs", "order": 80, "screen": "screen.js", "routes": "routes.py"}
