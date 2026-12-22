"""Tests of ai/core/ alone (change-12dc7ae4): ai/core/src on sys.path."""

import logging
import os
import sys

import pytest

CORE_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ai", "core", "src"))
if CORE_SRC not in sys.path:
    sys.path.insert(0, CORE_SRC)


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
