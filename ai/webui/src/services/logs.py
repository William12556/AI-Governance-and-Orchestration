"""
Log service of the web GUI (design-7d400678 §7.10; requirements FR-16-01,
FR-16-02, CON-06; change-c33c9452 FR-04).

files() lists the readable log files, each {path (project-relative), size,
mtime, source}, newest first:

- engine: engine_*.LOG in the engine state folder and in
  loop.log_archive_dir (relative to the project root, or absolute) when
  set and inside the project;
- pattern: the files matched by webui.log_patterns, globs relative to the
  project root ('**' allowed). A pattern is used only when its fixed part
  (the path segments before the first one with a glob character) lies
  below ai/ or below one of webui.readable_paths (relative paths inside the
  project, outside ai/); otherwise it is listed in errors. A pattern lists
  its files explicitly, so a git-ignored file it matches is readable
  (CON-06, "unless listed").

A file whose real path lies outside the project (a symbolic link, or a
link in a folder on the way) is skipped. read() reads only a path of the
current list (KeyError otherwise), from a byte offset; a file that shrank
below the offset is read from 0 with reset True. Read-only; no model call
(NFR-06).
"""

from __future__ import annotations

import datetime
import glob
import os
import re
from pathlib import Path
from typing import Any

import paths
from services import tests as tests_service

ENGINE_GLOB = "engine_*.LOG"
MAX_BYTES = 262144
_GLOB_CHARS = re.compile(r"[*?\[]")


def _iso(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


def _segments(rel: str) -> list[str]:
    return [s for s in re.split(r"[\\/]", rel) if s not in ("", ".")]


def _relative_problem(value: Any) -> str | None:
    """Why a configured path is not a relative path inside the project, else None."""
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty string"
    if os.path.isabs(value) or value.startswith("~"):
        return "must be relative to the project"
    if ".." in re.split(r"[\\/]", value):
        return "must not contain '..'"
    return None


def readable_roots(webui: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(valid webui.readable_paths as 'a/b' without a trailing slash, errors) (change-c33c9452 FR-04)."""
    value = webui.get("readable_paths")
    if value is None:
        return [], []
    if not isinstance(value, list):
        return [], ["webui.readable_paths: must be a list"]
    roots: list[str] = []
    errors: list[str] = []
    for entry in value:
        problem = _relative_problem(entry)
        segs = _segments(entry) if problem is None else []
        if problem is None and not segs:
            problem = "must name a folder or file inside the project"
        if problem is None and segs[0] == "ai":
            problem = "lies in ai/, which is readable anyway"
        if problem is not None:
            errors.append(f"webui.readable_paths: {entry}: {problem}")
            continue
        roots.append("/".join(segs))
    return roots, errors


def fixed_part(pattern: str) -> str:
    """The segments of a glob before the first one with a glob character, as 'a/b'."""
    out: list[str] = []
    for seg in _segments(pattern):
        if _GLOB_CHARS.search(seg):
            break
        out.append(seg)
    return "/".join(out)


def _below(rel: str, root: str) -> bool:
    return bool(rel) and (rel == root or rel.startswith(root + "/"))


def _inside(real_root: Path, path: Path) -> bool:
    """True when the real path of path lies inside the real project root."""
    try:
        real = path.resolve()
    except (OSError, RuntimeError):
        return False
    return real == real_root or real_root in real.parents


def _entry(root: Path, path: Path, source: str) -> dict[str, Any] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return {"path": path.relative_to(root).as_posix(), "size": st.st_size, "mtime": _iso(st.st_mtime),
            "mtime_ns": st.st_mtime_ns, "source": source}


def listing(project_root: str | Path) -> dict[str, Any]:
    """{files, errors} (change-c33c9452 FR-04); files sorted by mtime, newest first."""
    root = Path(project_root).absolute()
    real_root = root.resolve()
    config = tests_service.read_config(root)
    webui = config.get("webui") if isinstance(config.get("webui"), dict) else {}
    loop = config.get("loop") if isinstance(config.get("loop"), dict) else {}
    errors: list[str] = []
    found: dict[str, dict[str, Any]] = {}

    def add(path: Path, source: str) -> None:
        if not path.is_file() or not _inside(real_root, path):
            return
        entry = _entry(root, path, source)
        if entry is not None and entry["path"] not in found:
            found[entry["path"]] = entry

    folders = [paths.state_dir(root)]
    archive = loop.get("log_archive_dir")
    if isinstance(archive, str) and archive.strip():
        # the engine resolves it against its working folder, the project root (orchestrator.py)
        folder = root / os.path.expanduser(archive)
        if folder.is_dir() and not _inside(real_root, folder):
            errors.append(f"loop.log_archive_dir: {archive}: outside the project")
        else:
            folders.append(folder)
    for folder in folders:
        if not folder.is_dir() or not _inside(real_root, folder):
            continue
        for path in sorted(folder.glob(ENGINE_GLOB)):
            add(path, "engine")

    roots, root_errors = readable_roots(webui)
    errors.extend(root_errors)
    patterns = webui.get("log_patterns")
    if patterns is not None and not isinstance(patterns, list):
        errors.append("webui.log_patterns: must be a list")
        patterns = []
    for pattern in patterns or []:
        problem = _relative_problem(pattern)
        if problem is None:
            fixed = fixed_part(pattern)
            if not any(_below(fixed, r) for r in ["ai", *roots]):
                problem = "must lie below ai/ or below one of webui.readable_paths"
        if problem is not None:
            errors.append(f"webui.log_patterns: {pattern}: {problem}")
            continue
        for match in sorted(glob.glob(str(root / pattern), recursive=True)):
            add(Path(match), "pattern")

    files = sorted(found.values(), key=lambda e: (e["mtime_ns"], e["path"]), reverse=True)
    for entry in files:
        del entry["mtime_ns"]
    return {"files": files, "errors": errors}


def files(project_root: str | Path) -> list[dict[str, Any]]:
    """The readable log files (change-c33c9452 FR-04)."""
    return listing(project_root)["files"]


def stamps(project_root: str | Path, listed: list[dict[str, Any]] | None = None) -> dict[str, tuple[int, int]]:
    """{path: (mtime_ns, size)} of the listed files, to find those a collect changed (FR-05)."""
    root = Path(project_root).absolute()
    out: dict[str, tuple[int, int]] = {}
    for entry in files(root) if listed is None else listed:
        try:
            st = (root / entry["path"]).stat()
        except OSError:
            continue
        out[entry["path"]] = (st.st_mtime_ns, st.st_size)
    return out


def read(project_root: str | Path, path: str, offset: int = 0, max_bytes: int = MAX_BYTES) -> dict[str, Any]:
    """
    {text, offset (the new end), size, truncated, reset} of a listed file
    from offset (change-c33c9452 FR-04). Raises KeyError when path is not in
    files(). A file smaller than offset is read from 0 with reset True.
    """
    if not isinstance(path, str) or not any(f["path"] == path for f in files(project_root)):
        raise KeyError(path)
    full = Path(project_root).absolute() / path
    offset = max(0, int(offset))
    with open(full, "rb") as f:
        size = os.fstat(f.fileno()).st_size
        reset = offset > size
        if reset:
            offset = 0
        f.seek(offset)
        data = f.read(max_bytes)
    end = offset + len(data)
    return {"text": data.decode("utf-8", errors="replace"), "offset": end, "size": size,
            "truncated": end < size, "reset": reset}
