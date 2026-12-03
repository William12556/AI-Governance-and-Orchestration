"""Tests of ai/core/src/docs.py (change-1577d969): T4 of prompt-1577d969."""

from __future__ import annotations

import pytest

import docs


def _write(tmp_path, text: str):
    path = tmp_path / "doc.md"
    path.write_text(text)
    return path


@pytest.mark.parametrize("text, block, title", [
    ('# T\n\n```yaml\nissue_info:\n  id: "issue-1"\n  title: "Issue title"\n```\n',
     {"issue_info": {"id": "issue-1", "title": "Issue title"}}, "Issue title"),
    ('```yaml\nchange_info:\n  id: "c"\n  date: "2026"\n  status: "x"\n  title: "Change title"\n```\n',
     {"change_info": {"id": "c", "date": "2026", "status": "x", "title": "Change title"}}, "Change title"),
    ('```yaml\ntitle: "Top"\nother: 1\n```\n', {"title": "Top", "other": 1}, "Top"),
    ('```yaml\nmeta:\n  title: "not info"\nx_info:\n  title: "Info wins"\ntitle: "Top"\n```\n',
     {"meta": {"title": "not info"}, "x_info": {"title": "Info wins"}, "title": "Top"}, "Info wins"),
    ('```python\nx = 1\n```\n\n```yaml\nprompt_info:\n  title: "After code"\n```\n',
     {"prompt_info": {"title": "After code"}}, "After code"),
    ('```text\n```yaml\n```\n', None, None),
    ("# No YAML\n\nText only.\n", None, None),
    ('```yaml\nkey: [unclosed\n```\n', None, None),
    ('```yaml\n- a\n- b\n```\n', None, None),
    ('```yaml\ndate: 2026-13-45\n```\n', None, None),          # constructor ValueError
    ('```yaml\n' + "[" * 2000 + "]" * 2000 + '\n```\n', None, None),  # deep nesting
    ('```yaml\nissue_info:\n  title: 5\n```\n', {"issue_info": {"title": 5}}, None),
])
def test_t4_first_yaml_block_and_title(tmp_path, text, block, title):
    """FR-02: first yaml block and title; None where specified, never an exception."""
    path = _write(tmp_path, text)
    assert docs.first_yaml_block(path) == block
    assert docs.title(path) == title


def test_t4_unreadable(tmp_path):
    assert docs.first_yaml_block(tmp_path / "missing.md") is None
    assert docs.title(tmp_path) is None
