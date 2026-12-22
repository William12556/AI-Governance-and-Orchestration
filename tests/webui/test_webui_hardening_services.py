"""
Tests of change-a0ffeb1d in the web GUI, its services and the shared test
fixtures: H1 to H3 and H6 to H21 of prompt-a0ffeb1d (H4, H5 and the engine
parts are in tests/engine/test_hardening_engine.py).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from webui_support import REPO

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
