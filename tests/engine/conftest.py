"""Shared fixtures for engine orchestrator tests (change-c37198be)."""

import logging
import os
import sys

import pytest

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ai", "engine", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)
# change-3ea20c48: shared modules in ai/core/src/
CORE_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ai", "core", "src"))
if CORE_SRC not in sys.path:
    sys.path.insert(1, CORE_SRC)


@pytest.fixture(autouse=True)
def engine_logger_state():
    """
    change-a0ffeb1d (FR-07): the logger 'engine' (handlers, level, propagate,
    disabled) is as before after each test; a handler the test added is
    closed. orchestrator.setup_logging changes this logger for the whole
    process, and caplog of pytest before 9.1 needs it to propagate.
    """
    logger = logging.getLogger("engine")
    saved = (list(logger.handlers), logger.level, logger.propagate, logger.disabled)
    yield
    for handler in [h for h in logger.handlers if h not in saved[0]]:
        handler.close()
    logger.handlers[:] = saved[0]
    logger.setLevel(saved[1])
    logger.propagate, logger.disabled = saved[2:]


@pytest.fixture
def orch():
    import orchestrator
    return orchestrator


@pytest.fixture
def log():
    return logging.getLogger("engine-test")


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A throwaway project root with ai/state/; cwd set to it."""
    state = tmp_path / "ai" / "state"
    state.mkdir(parents=True)
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    monkeypatch.chdir(tmp_path)
    return tmp_path
