"""
Governance documents: the first YAML block and the title (design-7d400678
§7.1 v1.3, §13.0; change-1577d969).

A governance document is a Markdown file whose metadata is a fenced code
block with the info string yaml (the templates' layout). This module reads
it for the web GUI. It never raises for a document it cannot read or parse.

change-b93e1a9b (FR-10): parse(text) is the public form of the web GUI's
document parse rules: (mapping, None) or (None, problem), the problem
NO_BLOCK for a document without a yaml block.

change-ee853b77 (FR-03): repeated_keys(text) names the mapping keys that a
yaml block repeats; yaml.safe_load keeps the last value only.

This module imports no other framework component (ai/core/README.md §2.0).
"""

from __future__ import annotations

import os
from typing import Any

import yaml

_FENCE = "```"
NO_BLOCK = "no yaml block"  # change-b93e1a9b (FR-10): the problem parse() gives for a missing block


def _first_yaml_text(text: str) -> str | None:
    """The body of the first fenced block whose info string is yaml, or None."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith(_FENCE):
            info = stripped[len(_FENCE):].strip()
            body: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip() != _FENCE:
                body.append(lines[i])
                i += 1
            if info == "yaml":
                return "\n".join(body) + "\n"
        i += 1
    return None


def parse(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """
    (top-level mapping, None) of the first yaml block of text, or (None,
    problem): NO_BLOCK without a block, the first line of the parse error,
    or 'the yaml block is not a mapping' (change-b93e1a9b, FR-10). Never
    raises for a parse failure (RecursionError included).
    """
    block = _first_yaml_text(text)
    if block is None:
        return None, NO_BLOCK
    try:
        data = yaml.safe_load(block)
    except Exception as e:  # noqa: BLE001 - any parse failure, RecursionError included
        first = (str(e).strip().splitlines() or [type(e).__name__])[0]
        return None, first
    if not isinstance(data, dict):
        return None, "the yaml block is not a mapping"
    return data, None


def repeated_keys(text: str) -> list[tuple[str, int]]:
    """
    change-ee853b77 (FR-03; audit-9dac8a16 F-03): (key, line in the block, from
    1) of every mapping key of the first yaml block that its mapping has
    already, at any depth, in document order. Scalar keys are compared by tag
    and value, so a quoted and a plain spelling are one key. [] without a
    readable block; never raises.
    """
    block = _first_yaml_text(text)
    if block is None:
        return []
    try:
        root = yaml.compose(block, Loader=yaml.SafeLoader)
    except Exception:  # noqa: BLE001 - any parse failure, RecursionError included
        return []
    found: list[tuple[int, int, str]] = []
    pending, visited = [root] if root is not None else [], set()
    while pending:
        node = pending.pop()
        if id(node) in visited:  # an alias can name its own collection
            continue
        visited.add(id(node))
        if isinstance(node, yaml.SequenceNode):
            pending += node.value
        elif isinstance(node, yaml.MappingNode):
            keys = set()
            for key, value in node.value:
                pending += [key, value]
                if isinstance(key, yaml.ScalarNode):
                    if (key.tag, key.value) in keys:
                        found.append((key.start_mark.line + 1, key.start_mark.column, key.value))
                    keys.add((key.tag, key.value))
    return [(key, line) for line, _, key in sorted(found)]


def first_yaml_block(path: str | os.PathLike) -> dict[str, Any] | None:
    """
    The first fenced yaml block of a Markdown file, parsed with
    yaml.safe_load. None for no block, an unreadable file, a parse error of
    any kind (RecursionError included) or a top level that is not a mapping.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except (OSError, ValueError):
        return None
    block = _first_yaml_text(text)
    if block is None:
        return None
    try:
        data = yaml.safe_load(block)
    except Exception:  # noqa: BLE001 - any parse failure, RecursionError included
        return None
    return data if isinstance(data, dict) else None


def title(path: str | os.PathLike) -> str | None:
    """
    The document title: the first string 'title' of a top-level mapping
    whose key ends in '_info' (issue_info.title, change_info.title, ...), in
    file order; else a top-level string 'title'; else None.
    """
    data = first_yaml_block(path)
    if data is None:
        return None
    for key, value in data.items():
        if isinstance(key, str) and key.endswith("_info") and isinstance(value, dict):
            found = value.get("title")
            if isinstance(found, str):
                return found
    found = data.get("title")
    return found if isinstance(found, str) else None
