"""Tests of the monitor removal (change-9d647a8e, FR-05; prompt-9d647a8e H1, H2).

The removed module's name is spelt in this file only because the tests check
that it is gone. H1: no module, route or start-up; propagate.sh relocates a
downstream copy of the module as 'retired framework file' (framework history)
and keeps a downstream dashboard-alerts.md's content (relocated as project
content, never deleted). H2: governance.md 12.19 and no mention left in the
files of FR-05, outside their version histories (change-a4efecdd, FR-07).
"""

from __future__ import annotations

import importlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
MODEL = "software-engineering"
NAME = "overwatch"
MODULE_REL = f"webui/src/{NAME}.py"
_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store")

FR05_FILES = [
    "CLAUDE.md", "README.md", "docs/guide-orchestration.md", "docs/guide-getting-started.md",
    "docs/guide-install.md", "docs/claude/primer.md",
    f"ai/governance/{MODEL}/governance.md", f"ai/governance/{MODEL}/primer.md",
    "ai/engine/doc/guide-engine-operations.md", "bin/propagate.sh", "bin/release.sh",
    "bin/migrate-layout.sh", "ai/core/src/engine_control.py",
    "tests/webui/test_webui_services.py", "tests/engine/test_coverage_gaps.py",
    "tests/engine/test_runtime_hygiene.py", "tests/engine/test_tracking_state_hygiene.py",
    "tests/engine/test_bin_scripts.py", "tests/engine/test_engine_mcp.py",
    "tests/core/test_paths.py", "tests/core/test_engine_control.py",
]


# --- H1: module, start-up and route ---

def test_h1_module_and_test_file_absent():
    assert not (REPO / "ai" / MODULE_REL).exists()
    assert not (REPO / "tests" / "webui" / f"test_{NAME}.py").exists()


def test_h1_import_fails():
    src = str(REPO / "ai" / "webui" / "src")
    sys.path.insert(0, src)
    try:
        sys.modules.pop(NAME, None)
        with pytest.raises(ImportError):
            importlib.import_module(NAME)
    finally:
        sys.path.remove(src)


def test_h1_no_start_up_or_route_in_the_gui_source():
    for path in (REPO / "ai" / "webui").rglob("*"):
        if path.is_file() and path.suffix in {".py", ".js", ".html", ".yaml", ""}:
            assert NAME not in path.read_text(errors="replace").lower(), path


def test_h1_route_is_404(tmp_path):
    sys.path.insert(0, str(REPO / "tests" / "webui"))
    try:
        import webui_support as ws
        import fixture_project as fx
        from manifest import load_manifest, locate_manifest
    finally:
        sys.path.pop(0)
    server = ws.load_server()
    project = fx.build(tmp_path / "proj", load_manifest(locate_manifest(str(REPO / "ai" / "governance"))))
    app = server.create_app(project, token=ws.TOKEN, port=ws.PORT)

    async def go(client):
        statuses = []
        for path in (f"/{NAME}.html", f"/api/{NAME}", f"/api/{NAME}/state"):
            r = await client.get(path, headers=ws.headers())
            statuses.append(r.status)
        return statuses

    assert ws.with_client(app, go) == [404, 404, 404]


# --- H1: propagation ---

def _git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", *args], cwd=cwd, capture_output=True,
                          text=True, check=True)


@pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None, reason="bash or git missing")
def test_h1_propagate_relocates_retired_module_and_keeps_alerts_file(tmp_path):
    root = tmp_path / "framework"
    shutil.copytree(REPO / "bin", root / "bin", ignore=_IGNORE)
    shutil.copytree(REPO / "ai", root / "ai", ignore=_IGNORE)
    old = "# the removed monitor, as committed in framework history\n"
    (root / "ai" / MODULE_REL).write_text(old)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "with module")
    (root / "ai" / MODULE_REL).unlink()
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "module removed")

    env = dict(os.environ)
    if shutil.which("rsync") is None:
        fake = tmp_path / "fake-rsync"
        fake.mkdir()
        (fake / "rsync").write_text("#!/usr/bin/env bash\nexit 0\n")
        (fake / "rsync").chmod(0o755)
        env["PATH"] = f"{fake}{os.pathsep}{env['PATH']}"

    project = tmp_path / "target"
    shutil.copytree(root / "ai", project / "ai", ignore=_IGNORE)
    shutil.copyfile(root / "ai" / "engine" / "config.template.yaml", project / "ai" / "config.yaml")
    seed = root / "ai" / "governance" / MODEL / "seed"
    shutil.copyfile(seed / "context.md", project / "ai" / "context.md")
    if not (project / "ai" / "task.md").exists():
        shutil.copyfile(seed / "task.md", project / "ai" / "task.md")
    manifest = yaml.safe_load((root / "ai" / "governance" / MODEL / "manifest.yaml").read_text())
    for folder in manifest["workspace_folders"]:
        (project / "ai" / "workspace" / folder).mkdir(parents=True, exist_ok=True)
    (project / "ai" / MODULE_REL).write_text(old)
    alerts = "# alerts written by the project\n"
    (project / "ai" / "dashboard-alerts.md").write_text(alerts)

    proc = subprocess.run(["bash", str(root / "bin" / "propagate.sh"), "--yes", str(project)],
                          capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert not (project / "ai" / MODULE_REL).exists()
    log = (project / "ai" / "deprecated" / "RELOCATED.md").read_text()
    module_line = next(line for line in log.splitlines() if MODULE_REL in line)
    assert "retired framework file" in module_line
    alerts_line = next(line for line in log.splitlines() if "dashboard-alerts.md" in line)
    assert "project content" in alerts_line
    kept = [p for p in (project / "ai" / "deprecated").rglob("dashboard-alerts.md*") if p.is_file()]
    assert [p.read_text() for p in kept] == [alerts]


def test_h1_alerts_file_not_declared_in_scripts():
    for script in ("propagate.sh", "release.sh"):
        assert "dashboard-alerts" not in (REPO / "bin" / script).read_text().split("change-9d647a8e")[0]
    text = (REPO / "bin" / "propagate.sh").read_text()
    excludes = text[text.index("EXCLUDES=("):text.index(")", text.index("EXCLUDES=("))]
    assert "dashboard-alerts" not in excludes
    declared = text[text.index("is_declared() {"):text.index("}", text.index("is_declared() {"))]
    assert "dashboard-alerts" not in declared


# --- H2: governance version and documents ---

def test_h2_governance_version_12_19():
    gov = (REPO / "ai" / "governance" / MODEL / "governance.md").read_text()
    assert re.search(r"^\| 12\.19 \| \d{4}-\d{2}-\d{2} \| .*change-9d647a8e", gov, re.M)
    manifest = yaml.safe_load((REPO / "ai" / "governance" / MODEL / "manifest.yaml").read_text())
    assert str(manifest["model"]["version"]) == "12.19"
    assert "dashboard-alerts.md" not in gov.split("## Version History")[0]


@pytest.mark.parametrize("rel", FR05_FILES)
def test_h2_no_mention_in_fr05_files(rel):
    """change-a4efecdd (FR-07): a version history keeps the name; the text outside it does not have it."""
    text = (REPO / rel).read_text()
    if rel.endswith(".md"):
        text = re.sub(r"^## (?:\d+\.0 )?Version History$.*?(?=^---$|\Z)", "", text, flags=re.M | re.S)
    assert NAME not in text.lower(), rel
