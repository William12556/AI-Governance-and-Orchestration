"""Remediation of change-9d647a8e: symlink-safe guide discovery, the review card's
test line and api.openSession with session ids (change-250201d5 FR-01 to FR-03;
prompt-250201d5 R1 to R7).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, with_client
import fixture_project as fx
from manifest import load_manifest, locate_manifest
from services import help as help_service
from chat import tools

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
STATIC = REPO / "ai" / "webui" / "static"
APP_JS = STATIC / "app.js"
CHAT_JS = STATIC / "chat.js"
NODE = shutil.which("node")


# --- R1 (FR-02): guide discovery skips symlinks and entries outside the folder ---

LINKS = ("outside.md", "project.md", "alias.md", "folder.md")


@pytest.fixture
def linked(tmp_path: Path) -> Path:
    """
    ai/webui/doc/ holds a regular guide and four links: to a file outside the
    project, to a project file, to a guide of the same folder, to a folder.
    ai/engine/doc/ is itself a link to a real folder with one guide.
    """
    root = fx.build(tmp_path / "proj", MANIFEST)
    doc = root / "ai" / "webui" / "doc"
    fx.write(root, "ai/webui/doc/guide-real.md", "# Real\n")
    outside = tmp_path / "outside" / "secret.md"
    outside.parent.mkdir()
    outside.write_text("outside the project\n")
    fx.write(root, "ai/webui/secret.md", "a project file\n")
    (tmp_path / "somedir.md").mkdir()
    os.symlink(outside, doc / "outside.md")
    os.symlink(root / "ai" / "webui" / "secret.md", doc / "project.md")
    os.symlink(doc / "guide-real.md", doc / "alias.md")
    os.symlink(tmp_path / "somedir.md", doc / "folder.md")
    real = tmp_path / "engine-doc"
    real.mkdir()
    (real / "guide-linked-folder.md").write_text("# Linked folder\n")
    engine = root / "ai" / "engine"
    engine.mkdir(parents=True, exist_ok=True)
    os.symlink(real, engine / "doc")
    return root


def test_r1_guide_files_skip_links(linked):
    found = tools.guide_files(linked, MANIFEST)
    assert found["guide-real.md"] == linked / "ai" / "webui" / "doc" / "guide-real.md"
    assert found["guide-linked-folder.md"] == linked / "ai" / "engine" / "doc" / "guide-linked-folder.md"
    for name in LINKS:
        assert name not in found, name
    webui = [n for n, p in found.items() if p.parent == linked / "ai" / "webui" / "doc"]
    assert webui == ["guide-real.md"]


def test_r1_guide_route_and_read_guide_refuse_links(server, linked):
    app = server.create_app(linked, TOKEN, PORT)

    async def go(client):
        out = {}
        for name in (*LINKS, "guide-real.md", "guide-linked-folder.md"):
            r = await client.get("/api/help/guide", params={"name": name}, headers=headers())
            out[name] = (r.status, await r.json())
        r = await client.get("/api/help/", headers=headers())
        out["list"] = await r.json()
        return out

    got = with_client(app, go)
    for name in LINKS:
        status, body = got[name]
        assert status == 404 and "text" not in body, name
        assert name not in got["list"]["guides"]
    assert got["guide-real.md"] == (200, {"name": "guide-real.md", "text": "# Real\n"})
    assert got["guide-linked-folder.md"][0] == 200
    for name in LINKS:
        with pytest.raises(help_service.HelpError) as e:
            help_service.read_guide(linked, MANIFEST, name)
        assert e.value.status == 404

    ts = tools.ToolSet(linked, MANIFEST)
    for name in LINKS:
        text = asyncio.run(ts.dispatch("read_guide", {"name": name}))
        assert text.startswith("Error: unknown guide"), (name, text)
    assert asyncio.run(ts.dispatch("read_guide", {"name": "guide-real.md"})) == "# Real\n"
