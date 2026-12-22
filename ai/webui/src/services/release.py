"""
Release check of the Settings screen (design-7d400678 §7.11; requirements
FR-13; change-3da86f31 FR-06).

check() compares the project's governance version with that of a framework
clone on this computer (webui.framework_path) and gives the command that
propagates it. The GUI does not update itself: no subprocess, no network, and
the clone's manifest.yaml is the only file outside the project that is read.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import os
import re
import shlex
from pathlib import Path
from typing import Any

import yaml

from chat import binding
from providers import ConfigError
from services import settings

NO_PATH = "No framework path is set (Web GUI tab)."
MAJOR = "The major version differs: the command needs --allow-major when it is run with --yes."


def _numbers(version: Any) -> tuple[int, ...]:
    """The numeric parts of a version without trailing zeros: '12.19' -> (12, 19); () when it has none."""
    parts = [int(n) for n in re.findall(r"[0-9]+", str(version))]
    if not parts:
        return ()
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _latest(folder: Path, model: str) -> tuple[str | None, str | None]:
    """(model.version, None) of the clone's manifest, or (None, why it cannot be read)."""
    path = folder / "ai" / "governance" / model / "manifest.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        version = data["model"]["version"]
    except (OSError, ValueError, RecursionError) as e:  # ValueError: UnicodeDecodeError included
        return None, f"{path}: cannot be read: {(str(e).splitlines() or [type(e).__name__])[0]}"
    except yaml.YAMLError as e:
        return None, f"{path}: invalid YAML: {(str(e).splitlines() or [type(e).__name__])[0]}"
    except (KeyError, TypeError):
        return None, f"{path}: model.version is missing"
    if version is None or isinstance(version, (dict, list)) or not str(version).strip():
        return None, f"{path}: model.version is missing"
    return str(version), None


def check(project_root: str | Path, manifest: Any) -> dict[str, Any]:
    """
    {installed, framework_path, latest, state, command, note}. state: current,
    newer (an update is available), older (the clone is behind the project)
    or unknown; note: '' or what the operator should know. Never raises for a
    wrong configuration or clone: the error is the note.
    """
    root = Path(project_root).resolve()
    out: dict[str, Any] = {"installed": str(manifest.version), "framework_path": "", "latest": None,
                           "state": "unknown", "note": "",
                           "command": f"<framework>/bin/propagate.sh {shlex.quote(str(root))}"}
    try:
        config = binding.read_config(root)
    except ConfigError as e:
        return {**out, "note": str(e)}
    webui = config.get("webui")
    value = webui.get("framework_path") if isinstance(webui, dict) else None
    if value in (None, ""):
        return {**out, "note": NO_PATH}
    out["framework_path"] = str(value)
    problem = settings.framework_problem(value, manifest.name)
    if problem:
        return {**out, "note": f"framework path: {problem}"}
    folder = Path(os.path.expanduser(value))
    # '~' is expanded here: it has no meaning inside the quotes
    out["command"] = f"{shlex.quote(str(folder / 'bin' / 'propagate.sh'))} {shlex.quote(str(root))}"
    latest, error = _latest(folder, manifest.name)
    if error:
        return {**out, "note": error}
    out["latest"] = latest
    here, there = _numbers(manifest.version), _numbers(latest)
    if not here or not there:
        return {**out, "note": f"the versions {manifest.version} and {latest} cannot be compared"}
    out["state"] = "current" if here == there else "newer" if there > here else "older"
    if here[0] != there[0]:
        out["note"] = MAJOR
    return out
