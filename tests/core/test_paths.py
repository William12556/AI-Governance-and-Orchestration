"""ai/core/src/paths.py: the engine state folder rule (change-12dc7ae4, design-7d400678 §13.0).

T13 state_dir_rel and state_dir; T16 ai/core imports no other component.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import paths

PATHS_PY = Path(__file__).resolve().parents[2] / "ai" / "core" / "src" / "paths.py"


@pytest.mark.parametrize("content, expected", [
    (None, "ai/state"),                                   # no file
    ('loop:\n  state_dir: "ai/runtime"\n', "ai/runtime"),
    ('loop:\n  state_dir: ""\n', "ai/state"),             # empty string
    ("loop:\n  state_dir: [a, b]\n", "ai/state"),         # a list
    ("loop: [unclosed\n", "ai/state"),                    # unparsable YAML
], ids=["no-file", "set", "empty", "list", "unparsable"])
def test_t13_state_dir_rel(tmp_path, content, expected):
    config = tmp_path / "config.yaml"
    if content is not None:
        config.write_text(content)
    assert paths.state_dir_rel(config) == expected


def test_t13_state_dir(tmp_path):
    (tmp_path / "ai").mkdir()
    assert paths.state_dir(tmp_path) == tmp_path.absolute() / "ai" / "state"
    (tmp_path / "ai" / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n')
    assert paths.state_dir(tmp_path) == tmp_path.absolute() / "ai" / "runtime"
    assert paths.state_dir(tmp_path).is_absolute()


def test_t16_paths_imports_no_other_component():
    tree = ast.parse(PATHS_PY.read_text())
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names.append(node.module or "")
    forbidden = {"orchestrator", "approve", "gates", "linter", "protocol_checker", "server",
                 "overwatch", "security", "plugins", "events"}
    assert not [n for n in names if n.split(".")[0] in forbidden or n.startswith("ai.")], names
    assert set(n.split(".")[0] for n in names) <= {"__future__", "os", "pathlib", "yaml"}
