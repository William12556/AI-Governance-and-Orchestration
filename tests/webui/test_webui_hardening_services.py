"""
Tests of change-a0ffeb1d in the web GUI, its services and the shared test
fixtures: H1 to H3 and H6 to H21 of prompt-a0ffeb1d (H4, H5 and the engine
parts are in tests/engine/test_hardening_engine.py).
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from chat import tools
from manifest import load_manifest, locate_manifest
from services import audits as audits_service
from services import help as help_service
from services import logs as logs_service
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
