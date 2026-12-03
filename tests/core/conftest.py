"""Tests of ai/core/ alone (change-12dc7ae4): ai/core/src on sys.path."""

import os
import sys

CORE_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ai", "core", "src"))
if CORE_SRC not in sys.path:
    sys.path.insert(0, CORE_SRC)
