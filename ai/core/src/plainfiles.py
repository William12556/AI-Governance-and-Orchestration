"""
Reads that follow no symbolic link, for the core and the web GUI
(change-9dac8a16, FR-03; design-7d400678 §9.1).

open_plain and plain_folder came from the GUI's log service
(change-a0ffeb1d, FR-01) without a change of behaviour; services/logs.py
imports them under the same names. open_below joins both for a file whose
folder is checked as well.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import errno
import os
import stat
from pathlib import Path

LINKED = "is or passes through a symbolic link"  # change-a0ffeb1d (FR-01)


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


def open_below(project_root: str | Path, path: str | Path) -> int:
    """
    change-9dac8a16 (FR-03): open_plain(path) when no folder of path below the
    project root is a link, checked after the open, so that a folder replaced
    meanwhile is found too. NotPlainError otherwise.
    """
    fd = open_plain(path)
    try:
        if plain_folder(project_root, Path(path).parent)[0] is None:
            raise NotPlainError(errno.ELOOP, LINKED, str(path))
    except BaseException:
        os.close(fd)
        raise
    return fd
