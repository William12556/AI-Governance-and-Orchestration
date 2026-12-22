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

change-6a770fc6 (remediation of audit-c33c9452 F-02, F-04): each listed
file keeps the root that admitted it: the real path of ai/ or of the
readable path that admitted its pattern, or the real path of the state
folder or of loop.log_archive_dir for an engine log. A file is listed only
when its real path lies at or below that root (FR-02, CON-06), so a link to
another project file outside the allowed roots is skipped; a link to a file
below the same root stays allowed. read() repeats the check for the file it
opens and opens the resolved path. A log pattern or readable path that
contains a backslash is listed in errors and not used; paths are split on
'/' only (FR-04).

change-3da86f31 (FR-02): readable_problem() and admitting_root() are the
rules of one readable path and of one log pattern, shared with the draft of
the Settings screen (services/settings.py).

change-a0ffeb1d (FR-01; audit-6a770fc6 F-01, F-02): a root (a readable path,
ai/, the state folder, loop.log_archive_dir) admits files only when no
component below the project root is a symbolic link (plain_folder);
otherwise it is named in errors. The project root itself may be reached
through a link. read() opens the file with open_plain and checks the
containment again afterwards, so a file or folder replaced between the check
and the open is not read (KeyError, as for an unlisted path).
"""

from __future__ import annotations

import datetime
import errno
import glob
import os
import re
import stat
from pathlib import Path
from typing import Any

import paths
from services import tests as tests_service

ENGINE_GLOB = "engine_*.LOG"
MAX_BYTES = 262144
LINKED = "is or passes through a symbolic link"  # change-a0ffeb1d (FR-01)
_GLOB_CHARS = re.compile(r"[*?\[]")


class NotPlainError(OSError):
    """change-a0ffeb1d (FR-01): the path is a link, no regular file, or was replaced while it was opened."""


def open_plain(path: str | Path) -> int:
    """
    A read-only descriptor of the regular file path (change-a0ffeb1d, FR-01),
    for the logs and the guides. A link is not followed (O_NOFOLLOW where the
    platform has it) and a FIFO does not block. The entry is compared before
    and after the open with the descriptor (device and inode), which also
    covers a platform without O_NOFOLLOW. NotPlainError otherwise.
    """
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode):
        raise NotPlainError(errno.ELOOP, "not a regular file", str(path))
    flags = os.O_RDONLY
    for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC", "O_BINARY"):
        flags |= getattr(os, name, 0)
    try:
        fd = os.open(path, flags)
    except OSError as e:
        if e.errno == errno.ELOOP:
            raise NotPlainError(errno.ELOOP, "not a regular file", str(path)) from None
        raise
    try:
        opened, after = os.fstat(fd), os.lstat(path)
        if not stat.S_ISREG(opened.st_mode) or not (
                os.path.samestat(before, opened) and os.path.samestat(after, opened)):
            raise NotPlainError(errno.ELOOP, "replaced while it was opened", str(path))
    except BaseException:
        os.close(fd)
        raise
    return fd


def plain_folder(project_root: str | Path, path: str | Path) -> tuple[Path | None, str | None]:
    """
    (path as <project root>/<relative path>, None) when no component of path
    below the project root is a link, so its real path is the real project
    root joined with its lexical path; else (None, the reason)
    (change-a0ffeb1d, FR-01). path may not exist.
    """
    root = Path(os.path.abspath(project_root))
    try:
        real_root, real = root.resolve(), (root / path).resolve()
        lexical = Path(os.path.normpath(root / path))
        # the project root may be written in another way (/tmp and /private/tmp on macOS)
        base = next((b for b in reversed([lexical, *lexical.parents]) if b == root or b.resolve() == real_root), None)
    except (OSError, RuntimeError):
        return None, LINKED
    if base is None:
        return None, "outside the project"
    rel = lexical.relative_to(base)
    return (root / rel, None) if real == real_root / rel else (None, LINKED)


def _iso(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


def _segments(rel: str) -> list[str]:
    """The path segments of rel, split on '/' only (change-6a770fc6 FR-04)."""
    return [s for s in rel.split("/") if s not in ("", ".")]


def _relative_problem(value: Any) -> str | None:
    """Why a configured path is not a relative path inside the project, else None."""
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty string"
    if "\\" in value:  # change-6a770fc6 FR-04: the glob does not split on it
        return "backslash not allowed"
    if os.path.isabs(value) or value.startswith("~"):
        return "must be relative to the project"
    if ".." in re.split(r"[\\/]", value):
        return "must not contain '..'"
    return None


def readable_problem(value: Any) -> str | None:
    """Why value is not a valid webui.readable_paths entry, else None (change-3da86f31 FR-02)."""
    problem = _relative_problem(value)
    if problem is not None:
        return problem
    segs = _segments(value)
    if not segs:
        return "must name a folder or file inside the project"
    if segs[0] == "ai":
        return "lies in ai/, which is readable anyway"
    return None


def readable_root(value: str) -> str:
    """A valid readable path as 'a/b' without a trailing slash (change-3da86f31 FR-02)."""
    return "/".join(_segments(value))


def readable_roots(webui: dict[str, Any], project_root: str | Path | None = None) -> tuple[list[str], list[str]]:
    """
    (valid webui.readable_paths as 'a/b' without a trailing slash, errors)
    (change-c33c9452 FR-04). With project_root, an entry that is or passes
    through a link is an error too (change-a0ffeb1d, FR-01).
    """
    value = webui.get("readable_paths")
    if value is None:
        return [], []
    if not isinstance(value, list):
        return [], ["webui.readable_paths: must be a list"]
    roots: list[str] = []
    errors: list[str] = []
    for entry in value:
        problem = readable_problem(entry)
        if problem is None and project_root is not None:
            _, problem = plain_folder(project_root, readable_root(entry))
        if problem is not None:
            errors.append(f"webui.readable_paths: {entry}: {problem}")
            continue
        roots.append(readable_root(entry))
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


def admitting_root(pattern: Any, roots: list[str]) -> tuple[str | None, str | None]:
    """
    (the root that admits a log pattern: 'ai' or one of roots, None) or
    (None, why the pattern is not used) (change-3da86f31 FR-02).
    """
    problem = _relative_problem(pattern)
    if problem is not None:
        return None, problem
    fixed = fixed_part(pattern)
    admitter = next((r for r in ["ai", *roots] if _below(fixed, r)), None)
    if admitter is None:
        return None, "must lie below ai/ or below one of webui.readable_paths"
    return admitter, None


def _inside(real_root: Path, path: Path) -> bool:
    """True when the real path of path lies inside the real project root."""
    try:
        real = path.resolve()
    except (OSError, RuntimeError):
        return False
    return real == real_root or real_root in real.parents


def _admitted(admit: Path, path: Path) -> bool:
    """True when the real path of path lies at or below the real admitting root (change-6a770fc6 FR-02)."""
    try:
        return path.resolve().is_relative_to(admit)
    except (OSError, RuntimeError):
        return False


def _real(path: Path) -> Path | None:
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return None


def _entry(root: Path, path: Path, source: str) -> dict[str, Any] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return {"path": path.relative_to(root).as_posix(), "size": st.st_size, "mtime": _iso(st.st_mtime),
            "mtime_ns": st.st_mtime_ns, "source": source}


def listing(project_root: str | Path) -> dict[str, Any]:
    """{files, errors} (change-c33c9452 FR-04); files sorted by mtime, newest first."""
    found, errors, _admits = _scan(project_root)
    return {"files": found, "errors": errors}


def _scan(project_root: str | Path) -> tuple[list[dict[str, Any]], list[str], dict[str, Path]]:
    """
    (files, errors, {path: real admitting root}) (change-6a770fc6 FR-02):
    a file is listed only when its real path lies inside the project and at
    or below the real path of the root that admitted it.
    """
    root = Path(project_root).absolute()
    real_root = root.resolve()
    config = tests_service.read_config(root)
    webui = config.get("webui") if isinstance(config.get("webui"), dict) else {}
    loop = config.get("loop") if isinstance(config.get("loop"), dict) else {}
    errors: list[str] = []
    found: dict[str, dict[str, Any]] = {}
    admits: dict[str, Path] = {}

    def add(path: Path, source: str, admit: Path | None) -> None:
        if admit is None or not path.is_file() or not _inside(real_root, path) or not _admitted(admit, path):
            return
        entry = _entry(root, path, source)
        if entry is not None and entry["path"] not in found:
            found[entry["path"]] = entry
            admits[entry["path"]] = admit

    # change-a0ffeb1d (FR-01): a folder that is or passes through a link admits nothing
    folders: list[Path] = []
    state, problem = plain_folder(root, paths.state_dir(root))
    if state is not None:
        folders.append(state)
    elif problem == LINKED:
        errors.append(f"loop.state_dir: {paths.state_dir_rel(root / paths.CONFIG_REL)}: {problem}")
    archive = loop.get("log_archive_dir")
    if isinstance(archive, str) and archive.strip():
        # the engine resolves it against its working folder, the project root (orchestrator.py)
        folder, problem = plain_folder(root, os.path.expanduser(archive))
        if folder is not None:
            folders.append(folder)
        elif problem == LINKED or (root / os.path.expanduser(archive)).is_dir():
            errors.append(f"loop.log_archive_dir: {archive}: {problem}")
    for folder in folders:
        if not folder.is_dir():
            continue
        admit = _real(folder)
        for path in sorted(folder.glob(ENGINE_GLOB)):
            add(path, "engine", admit)

    roots, root_errors = readable_roots(webui, root)
    errors.extend(root_errors)
    patterns = webui.get("log_patterns")
    if patterns is not None and not isinstance(patterns, list):
        errors.append("webui.log_patterns: must be a list")
        patterns = []
    linked_ai = plain_folder(root, "ai")[1]
    for pattern in patterns or []:
        admitter, problem = admitting_root(pattern, roots)
        if problem is None and admitter == "ai" and linked_ai is not None:
            problem = f"ai/ {linked_ai}"
        if problem is not None:
            errors.append(f"webui.log_patterns: {pattern}: {problem}")
            continue
        admit = _real(root / admitter)
        for match in sorted(glob.glob(str(root / pattern), recursive=True)):
            add(Path(match), "pattern", admit)

    files = sorted(found.values(), key=lambda e: (e["mtime_ns"], e["path"]), reverse=True)
    for entry in files:
        del entry["mtime_ns"]
    return files, errors, admits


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
    change-6a770fc6 FR-02: the opened file is checked again against the
    root that admitted it, and its resolved path is opened.
    change-a0ffeb1d (FR-01): a file or folder replaced meanwhile, by a link
    or by another file, is a KeyError; its content is not returned.
    """
    if not isinstance(path, str):
        raise KeyError(path)
    admit = _scan(project_root)[2].get(path)
    if admit is None:
        raise KeyError(path)
    root = Path(project_root).absolute()
    full = _real(root / path)
    real_root = _real(root)
    if full is None or real_root is None or not _inside(real_root, full) or not _admitted(admit, full):
        raise KeyError(path)
    offset = max(0, int(offset))
    try:
        fd = open_plain(full)
    except NotPlainError:
        raise KeyError(path) from None
    with os.fdopen(fd, "rb") as f:
        if _real(full) != full or not _admitted(admit, full):  # a folder on the way is a link now
            raise KeyError(path)
        size = os.fstat(f.fileno()).st_size
        reset = offset > size
        if reset:
            offset = 0
        f.seek(offset)
        data = f.read(max_bytes)
    end = offset + len(data)
    return {"text": data.decode("utf-8", errors="replace"), "offset": end, "size": size,
            "truncated": end < size, "reset": reset}
