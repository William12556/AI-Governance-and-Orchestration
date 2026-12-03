"""Web GUI server start, serving and start command (change-12dc7ae4, design-7d400678 §3.0 to §6.0).

T6 bind address, port selection, --no-browser; T7 /api/shell; T8 start
checks; T14 static shell files; T15 ai/webui/start; FR-08 aiohttp message.
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, with_client

STATIC = REPO / "ai" / "webui" / "static"
START = REPO / "ai" / "webui" / "start"
SERVER_PY = REPO / "ai" / "webui" / "src" / "server.py"


@pytest.fixture
def run_main(server, monkeypatch):
    """Call server.main() against a project root with serving and the browser patched."""
    calls = {"serve": [], "open": []}
    monkeypatch.setattr(server, "_serve", lambda app, port: calls["serve"].append(port))
    monkeypatch.setattr(server.webbrowser, "open", lambda url: calls["open"].append(url))

    def run(root: Path, argv: list[str], probe=lambda p: True) -> int:
        monkeypatch.setattr(server, "PROJECT_ROOT", root)
        return server.main(argv, port_probe=probe)

    return run, calls


# --- T6 ---

def test_t6_host_constant(server):
    assert server.HOST == "127.0.0.1"


def test_t6_port_selection_skips_taken_ports(server):
    taken = {8731, 8732}
    assert server.choose_port(8731, probe=lambda p: p not in taken) == 8733


def test_t6_port_selection_gives_up_after_twenty(server):
    with pytest.raises(server.StartError):
        server.choose_port(8731, probe=lambda p: False)


def test_t6_no_browser(run_main, project, capsys):
    run, calls = run_main
    assert run(project, ["--no-browser"], probe=lambda p: p not in {8731, 8732}) == 0
    out = capsys.readouterr().out
    assert re.search(r"^AI-G&O web GUI: http://127\.0\.0\.1:8733/\?t=[A-Za-z0-9_-]{40,}$", out, re.M)
    assert "Stop with Ctrl-C" in out
    assert calls["open"] == [] and calls["serve"] == [8733]
    # control: without --no-browser the printed address is opened
    assert run(project, []) == 0
    assert len(calls["open"]) == 1 and calls["open"][0].startswith("http://127.0.0.1:8731/?t=")


# --- T7 ---

def test_t7_api_shell(app, project):
    async def go(client):
        r = await client.get("/api/shell", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    import yaml
    manifest = yaml.safe_load((REPO / "ai" / "governance" / "software-engineering" / "manifest.yaml").read_text())
    assert status == 200
    assert body["project"] == project.name
    assert body["model"] == {"name": manifest["model"]["name"], "version": str(manifest["model"]["version"])}
    assert body["address"] == f"http://127.0.0.1:{PORT}/"
    assert body["screens"] == [
        {"id": "alpha", "label": "Alpha", "order": 10, "screen": "/plugins/alpha/screen.js"},
        {"id": "echo", "label": "Echo", "order": 20, "screen": "/plugins/echo/screen.js"},
    ]


def test_t7_index_carries_token(app):
    async def go(client):
        r = await client.get("/", headers=headers())
        return await r.text()

    page = with_client(app, go)
    assert f'<meta name="aigo-token" content="{TOKEN}">' in page


# --- T8 ---

def _expect_refusal(run_main, root: Path, capsys, fragment: str) -> None:
    run, calls = run_main
    assert run(root, ["--no-browser"]) == 1
    err = capsys.readouterr().err.strip()
    assert len(err.splitlines()) == 1 and fragment in err, err
    assert calls["serve"] == [] and calls["open"] == []


def test_t8_not_a_downstream_project(run_main, tmp_path, capsys):
    (tmp_path / "ai").mkdir()
    _expect_refusal(run_main, tmp_path, capsys, "not a downstream project (CON-03)")


def test_t8_no_governance_model(run_main, tmp_path, capsys):
    (tmp_path / "ai" / "workspace").mkdir(parents=True)
    _expect_refusal(run_main, tmp_path, capsys, "no governance model with a manifest.yaml")


@pytest.mark.parametrize("value", ["80", "'x'", "70000"])
def test_t8_invalid_port(run_main, project, capsys, value):
    (project / "ai" / "config.yaml").write_text(f"webui:\n  port: {value}\n")
    _expect_refusal(run_main, project, capsys, "configuration error (ai/config.yaml): webui.port: ")


def test_t8_missing_config_means_defaults(server, project):
    assert server.read_port(project) == 8731
    (project / "ai" / "config.yaml").write_text("webui:\n  port: 9000\n")
    assert server.read_port(project) == 9000


# --- T14 ---

def test_t14_static_shell_files():
    page = (STATIC / "index.html").read_text()
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", page, re.S | re.I)
    assert scripts and all(body.strip() == "" and "src=" in attrs for attrs, body in scripts)
    assert not re.search(r"<script\b(?![^>]*\bsrc=)", page, re.I)
    assert not re.search(r"\sstyle\s*=", page, re.I) and "<style" not in page.lower()
    assert re.search(r'<script type="module" src="/static/app\.js"></script>', page)
    assert re.search(r'<link rel="stylesheet" href="/static/app\.css">', page)
    assert re.search(r'<meta name="aigo-token" content="[^"]*">', page)
    for name in ("app.js", "app.css"):
        text = (STATIC / name).read_text()
        assert "http://" not in text and "https://" not in text, name


# --- T15 ---

def _stub(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\nfor a in "$@"; do echo "$a"; done\n')
    path.chmod(0o755)
    return path


def test_t15_start_syntax_and_mode():
    assert subprocess.run(["bash", "-n", str(START)]).returncode == 0
    assert START.stat().st_mode & stat.S_IXUSR


def test_t15_start_uses_aigo_python(tmp_path):
    stub = _stub(tmp_path / "bin" / "py")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    env = dict(os.environ, AIGO_PYTHON=str(stub))
    r = subprocess.run([str(START), "--no-browser"], cwd=elsewhere, env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [str(REPO / "ai" / "webui" / "src" / "server.py"), "--no-browser"]


def test_t15_start_uses_webui_python(tmp_path):
    root = tmp_path / "proj"
    (root / "ai" / "webui").mkdir(parents=True)
    (root / "ai" / "webui" / "start").write_bytes(START.read_bytes())
    (root / "ai" / "webui" / "start").chmod(0o755)
    (root / "ai" / "config.yaml").write_text(
        'loop:\n  python: "/wrong"\nwebui:\n  port: 8731\n  python: "~/x/python"   # optional\n')
    home = tmp_path / "home"
    _stub(home / "x" / "python")
    env = {k: v for k, v in os.environ.items() if k != "AIGO_PYTHON"}
    env["HOME"] = str(home)
    r = subprocess.run([str(root / "ai" / "webui" / "start"), "--no-browser"], cwd=tmp_path, env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [str(root / "ai" / "webui" / "src" / "server.py"), "--no-browser"]


def test_fr08_aiohttp_missing_message():
    code = ("import runpy, sys; sys.modules['aiohttp'] = None; sys.argv = ['server.py', '--no-browser']; "
            f"runpy.run_path({str(SERVER_PY)!r}, run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 1
    assert r.stderr.strip() == (f"aiohttp is not installed for {sys.executable}; "
                                "install ai/webui/requirements.txt")
