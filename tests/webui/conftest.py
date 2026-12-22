"""Shared fixtures for the web GUI server tests (change-12dc7ae4).

Helpers live in webui_support.py, which also puts ai/core/src and
ai/webui/src on sys.path.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest

from webui_support import ECHO_ROUTES, PORT, REPO, TOKEN, load_server, write_plugin


@pytest.fixture(autouse=True)
def engine_logger_state():
    """
    change-a0ffeb1d (FR-07): the logger 'engine' (handlers, level, propagate,
    disabled) is as before after each test; a handler the test added is
    closed. orchestrator.setup_logging changes this logger for the whole
    process, and caplog of pytest before 9.1 needs it to propagate.
    Each web GUI test starts with propagate on, no handler and level NOTSET.
    """
    logger = logging.getLogger("engine")
    saved = (list(logger.handlers), logger.level, logger.propagate, logger.disabled)
    logger.handlers[:] = []
    logger.setLevel(logging.NOTSET)
    logger.propagate, logger.disabled = True, False
    yield
    for handler in [h for h in logger.handlers if h not in saved[0]]:
        handler.close()
    logger.handlers[:] = saved[0]
    logger.setLevel(saved[1])
    logger.propagate, logger.disabled = saved[2:]


@pytest.fixture
def server():
    return load_server()


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A downstream project with the repository's governance model linked in."""
    root = tmp_path / "proj"
    (root / "ai" / "workspace").mkdir(parents=True)
    os.symlink(REPO / "ai" / "governance", root / "ai" / "governance")
    return root


@pytest.fixture
def plugins_dir(tmp_path: Path) -> Path:
    """Fixture plugins: 'echo' (order 20, with routes) and 'alpha' (order 10)."""
    d = tmp_path / "plugins"
    write_plugin(d, "echo", label="Echo", order=20, routes="routes.py", routes_body=ECHO_ROUTES,
                 files={"style.css": "p{}\n", "sub/x.js": "//\n"})
    write_plugin(d, "alpha", label="Alpha", order=10)
    return d


@pytest.fixture
def app(server, project, plugins_dir):
    return server.create_app(project, TOKEN, PORT, plugins_dir=plugins_dir)
