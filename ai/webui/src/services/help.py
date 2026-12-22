"""
Help service (design-7d400678 §7.12, §10.3; requirements FR-17; change-9d647a8e FR-01).

Serves three things, all read-only:

- the governance model's help texts (manifest help: stages, statuses,
  documents), validated by ai/core/src/manifest.py;
- the GUI's own texts from ai/webui/src/help-catalogue.yaml: one entry per
  screen (title, purpose, guide anchor in guide-webui.md) and one text per
  control id used by the screens' data-tip attributes;
- the guides discovered by chat/tools.guide_files (ai/governance/<model>/doc/,
  ai/engine/doc/, ai/webui/doc/). A guide is read only by a name of the
  discovered list; no path is ever built from the request.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

from chat.tools import guide_files, guide_sources, guide_text

CATALOGUE = Path(__file__).resolve().parent.parent / "help-catalogue.yaml"
SCREEN_KEYS = ("title", "purpose", "anchor")
_CONTROL_ID = re.compile(r"^[a-z][a-z0-9]*(?:[.-][a-zA-Z0-9]+)+$")
_ANCHOR = re.compile(r"^[a-z0-9-]+$")


class HelpError(Exception):
    """A help request that cannot be served; status is the HTTP status code."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.status = status


def load_catalogue(path: Path = CATALOGUE) -> dict[str, Any]:
    """
    The GUI help catalogue {screens: {id: {title, purpose, anchor}}, controls: {id: text}}.
    change-9d647a8e (FR-01). Raises HelpError (500) naming the field for an invalid file.
    """
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise HelpError(f"{path.name}: cannot be read: {e}", 500) from e
    except yaml.YAMLError as e:
        raise HelpError(f"{path.name}: invalid YAML: {e}", 500) from e
    if not isinstance(data, dict) or set(data) != {"screens", "controls"}:
        raise HelpError(f"{path.name}: must be a mapping with screens and controls", 500)
    screens = data["screens"]
    if not isinstance(screens, dict) or not screens:
        raise HelpError(f"{path.name}: screens: must be a non-empty mapping", 500)
    for sid, entry in screens.items():
        if not isinstance(entry, dict) or set(entry) != set(SCREEN_KEYS):
            raise HelpError(f"{path.name}: screens.{sid}: needs exactly {', '.join(SCREEN_KEYS)}", 500)
        for key in SCREEN_KEYS:
            if not isinstance(entry[key], str) or not entry[key].strip():
                raise HelpError(f"{path.name}: screens.{sid}.{key}: must be a non-empty string", 500)
        if not _ANCHOR.match(entry["anchor"]):
            raise HelpError(f"{path.name}: screens.{sid}.anchor: must be a heading slug", 500)
    controls = data["controls"]
    if not isinstance(controls, dict):
        raise HelpError(f"{path.name}: controls: must be a mapping", 500)
    for cid, text in controls.items():
        if not isinstance(cid, str) or not _CONTROL_ID.match(cid):
            raise HelpError(f"{path.name}: controls.{cid}: invalid id", 500)
        if not isinstance(text, str) or not text.strip():
            raise HelpError(f"{path.name}: controls.{cid}: must be a non-empty string", 500)
    return {"screens": {str(k): dict(v) for k, v in screens.items()},
            "controls": {k: v.strip() for k, v in controls.items()}}


def guides(project_root: str | Path, manifest: Any) -> dict[str, Path]:
    """name -> path of the discovered guides (change-9d647a8e FR-03; chat/tools.guide_files)."""
    return guide_files(project_root, manifest)


def help_texts(project_root: str | Path, manifest: Any) -> dict[str, Any]:
    """
    GET /api/help (change-9d647a8e FR-01): {manifest: help texts, gui: catalogue,
    guides: [names], paths: {name: project-relative path}}.
    """
    found = guides(project_root, manifest)
    root = Path(os.path.abspath(project_root))
    paths: dict[str, str] = {}
    for name, path in found.items():
        # not resolved: ai/governance may be a link to the framework's folder
        rel = Path(os.path.relpath(os.path.abspath(path), root))
        paths[name] = rel.as_posix() if not rel.as_posix().startswith("..") else name
    return {"manifest": manifest.help, "gui": load_catalogue(), "guides": list(found), "paths": paths}


def read_guide(project_root: str | Path, manifest: Any, name: Any) -> str:
    """
    The Markdown text of one guide (change-9d647a8e FR-01). name must equal a
    discovered guide's file name; anything else (a path, '../x') is 404, and
    so is a guide replaced by a link after the discovery (change-a0ffeb1d,
    FR-01), or whose folder was (change-9dac8a16, FR-03).
    """
    found = guide_sources(project_root, manifest)
    path = found.get(name) if isinstance(name, str) else None
    if path is None:
        raise HelpError(f"unknown guide {name!r}", 404)
    try:
        text = guide_text(path)
    except OSError as e:
        raise HelpError(f"guide {name} cannot be read: {e}", 500) from e
    if text is None:
        raise HelpError(f"unknown guide {name!r}", 404)
    return text
