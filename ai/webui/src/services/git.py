"""
Git service of the Git screen (design-7d400678 §7.7; requirements FR-12;
change-4ada53af FR-04).

Uses the git command line; no git library. Every command is a fixed
argument list run from the repository's top-level folder, with stdin closed,
GIT_TERMINAL_PROMPT=0 and GIT_EDITOR=true in its environment and a timeout
(TIMEOUT; NETWORK_TIMEOUT for fetch, push and pull), so a credential prompt
or an editor fails the command instead of hanging it. LC_ALL=C keeps git's
messages in English for the checks below. Every path argument is passed as
':(literal)<path>' behind '--' (literal()), so a path such as ':!x' or
'*.md' names only that file (change-f7120c1b FR-01). No GIT_*_PATHSPECS
variable is in the environment, so a hook's own patterns work
(change-a0ffeb1d FR-04). For fetch, push and pull GIT_SSH_COMMAND='ssh -o
BatchMode=yes' makes an ssh question fail at once, unless the operator chose
an ssh command (change-a0ffeb1d FR-04). No branch, reset, checkout or clean
command is run (FR-12-06).

    branch()            the current branch name, or None (detached HEAD)
    status()            the changed files grouped by work item: [{uuid (or
                        None for the group 'Other'), title, files [{path,
                        status (M, A, D, R, ??; U for an unmerged path),
                        orig (the old path of a rename)}]}], parsed from
                        'git status --porcelain=v1 -z --untracked-files=all'
    diff(path)          'git diff HEAD -- <path>' for a tracked file; the
                        content of an untracked file as added lines; at most
                        MAX_DIFF bytes, else a size notice. An untracked
                        symbolic link gives its target as stored and nothing
                        of the file there (change-9dac8a16, FR-03)
    diff_stat(paths)    'git diff --stat HEAD -- <paths>' plus one line per
                        untracked path (the 'Draft message with planner' text)
    commit(paths, message, trailer=None)
                        under writer.LOCK: every path must be in the current
                        status; untracked ones are added ('git add --'), then
                        'git commit -m <message> [-m <trailer>] -- <paths>'
                        (a rename's old path is included); returns the hash.
                        A failed commit takes the paths it added out of the
                        index again ('git rm --cached'), so they stay untracked
    log(n=50)           the last n commits of HEAD and its upstream, with
                        approval (subject starts 'approve: '), not_pushed (in
                        @{u}..HEAD) and remote (in HEAD..@{u}, after a fetch)
    show(hash, n=50)    {hash, subject, body, author, date, diff, truncated}
                        of a commit that log(n) lists, else None (change-
                        a0ffeb1d FR-04); a merge has the diff against its
                        parents that git shows for it, or a note
    fetch(), ahead_behind(), push(), pull_rebase(), rebase_state(),
    rebase_continue(), rebase_abort()

pull_rebase, rebase_continue and rebase_abort change the working tree, so
they hold writer.LOCK as commit does; fetch and push do not.

Paths given by the browser are checked by check_paths: repository-relative,
no '..' segment, no leading '/', no NUL, and present in the current status.
Failures raise GitError with git's first error line.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

import plainfiles  # change-9dac8a16 (FR-03)
from services import writer

TIMEOUT = 60.0
NETWORK_TIMEOUT = 120.0
MAX_DIFF = 200 * 1024
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true", "LC_ALL": "C", "LANGUAGE": "C"}
# change-a0ffeb1d (FR-04): not passed on; they would change what literal() and a hook's patterns mean
PATHSPEC_VARS = ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS")
SSH_COMMAND = "ssh -o BatchMode=yes"
_UUID_IN = re.compile(r"-([0-9a-f]{8})-")


class GitError(Exception):
    """A git command failed or a request was refused; the message is shown as it is."""


def literal(*paths: str) -> list[str]:
    """'--' and every path as a literal pathspec (change-a0ffeb1d, FR-04)."""
    return ["--", *(f":(literal){p}" for p in paths)]


def run(cwd: str | Path, *args: str, timeout: float = TIMEOUT,
        extra: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """
    Run one git command (a fixed argument list) in cwd with GIT_ENV and extra;
    GitError when git cannot run or does not finish within timeout seconds.
    """
    inherited = {k: v for k, v in os.environ.items() if k not in PATHSPEC_VARS}
    try:
        return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=str(cwd),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              errors="replace", timeout=timeout, env={**inherited, **GIT_ENV, **(extra or {})})
    except subprocess.TimeoutExpired as e:
        raise GitError(f"git {args[0]} did not finish within {int(timeout)} s") from e
    except OSError as e:
        raise GitError("git could not be run") from e


def _network(cwd: str | Path, *args: str) -> subprocess.CompletedProcess:
    """
    run() for fetch, push and pull: NETWORK_TIMEOUT, and SSH_COMMAND when the
    operator set neither GIT_SSH_COMMAND nor GIT_SSH nor core.sshCommand
    (change-a0ffeb1d, FR-04).
    """
    chosen = os.environ.get("GIT_SSH_COMMAND") or os.environ.get("GIT_SSH")
    if not chosen:
        try:
            chosen = run(cwd, "config", "--get", "core.sshCommand").stdout.strip()
        except GitError:  # the command below meets the same failure and reports it
            chosen = ""
    return run(cwd, *args, timeout=NETWORK_TIMEOUT, extra=None if chosen else {"GIT_SSH_COMMAND": SSH_COMMAND})


def first_error(proc: subprocess.CompletedProcess) -> str:
    """git's first non-empty error line (stderr, else stdout), or the exit status."""
    for text in (proc.stderr, proc.stdout):
        for line in (text or "").splitlines():
            if line.strip():
                return line.strip()[:300]
    return f"git failed with exit status {proc.returncode}"


def _checked(cwd: str | Path, *args: str, timeout: float = TIMEOUT) -> str:
    proc = run(cwd, *args, timeout=timeout)
    if proc.returncode != 0:
        raise GitError(first_error(proc))
    return proc.stdout


def toplevel(project_root: str | Path) -> Path:
    """The repository's top-level folder; GitError outside a repository."""
    return Path(_checked(project_root, "rev-parse", "--show-toplevel").strip())


def branch(project_root: str | Path) -> str | None:
    """The current branch name, or None on a detached HEAD."""
    proc = run(project_root, "symbolic-ref", "--quiet", "--short", "HEAD")
    return proc.stdout.strip() or None if proc.returncode == 0 else None


def _code(xy: str) -> str:
    if xy == "??":
        return "??"
    if "U" in xy or xy in ("AA", "DD"):
        return "U"
    if "R" in xy:
        return "R"
    if "D" in xy:
        return "D"
    if xy[0] == "A":
        return "A"
    return "M"


def changes(project_root: str | Path) -> list[dict[str, Any]]:
    """The changed files of the repository: [{path, status, orig?}] in git's order."""
    out = _checked(toplevel(project_root), "status", "--porcelain=v1", "-z", "--untracked-files=all")
    parts = out.split("\0")
    files: list[dict[str, Any]] = []
    i = 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        xy, path = entry[:2], entry[3:]
        f: dict[str, Any] = {"path": path, "status": _code(xy)}
        if "R" in xy or "C" in xy:
            if i < len(parts):
                f["orig"] = parts[i]
            i += 1
        files.append(f)
    return files


def uuid_of(path: str) -> str | None:
    """The work-item UUID named in a path ('-<uuid>-'), or None."""
    m = _UUID_IN.search(path)
    return m.group(1) if m else None


def status(project_root: str | Path, titles: Callable[[str], str | None] | None = None) -> list[dict[str, Any]]:
    """
    The changes grouped by work item, UUID groups sorted, 'Other' (uuid None)
    last; titles(uuid) gives a work item's title when known.
    """
    groups: dict[str | None, list[dict[str, Any]]] = {}
    for f in changes(project_root):
        groups.setdefault(uuid_of(f["path"]), []).append(f)
    keys = sorted(k for k in groups if k is not None) + ([None] if None in groups else [])
    return [{"uuid": k, "title": (titles(k) if titles and k else None) or ("Other" if k is None else ""),
             "files": groups[k]} for k in keys]


def check_paths(project_root: str | Path, paths: Any) -> list[dict[str, Any]]:
    """
    The status entries of paths: a non-empty list of repository-relative path
    strings, each in the current status; GitError naming the first refused one.
    """
    if not isinstance(paths, list) or not paths:
        raise GitError("paths: a non-empty list of changed files is required")
    current = {f["path"]: f for f in changes(project_root)}
    out = []
    for p in paths:
        if not isinstance(p, str) or not p or "\0" in p or p.startswith("/") or "\\" in p \
                or any(seg in ("", ".", "..") for seg in p.split("/")):
            raise GitError(f"path {p!r}: not a repository-relative path")
        if p not in current:
            raise GitError(f"path {p}: not in the current git status")
        if current[p] not in out:
            out.append(current[p])
    return out


def _has_head(top: Path) -> bool:
    return run(top, "rev-parse", "--verify", "--quiet", "HEAD").returncode == 0


def _capped(text: str, what: str) -> str:
    if len(text.encode("utf-8", "replace")) > MAX_DIFF:
        return f"{what} is larger than {MAX_DIFF // 1024} KB; not shown."
    return text


def diff(project_root: str | Path, path: str) -> str:
    """The diff of one changed file (see the module docstring)."""
    (f,) = check_paths(project_root, [path])
    top = toplevel(project_root)
    if f["status"] == "??" or (f["status"] == "A" and not _has_head(top)):
        target = top / f["path"]
        try:
            if target.is_symlink():  # change-9dac8a16 (FR-03; audit-a0ffeb1d F-02)
                return f"new symbolic link {f['path']} -> {os.readlink(target)}"
            with os.fdopen(plainfiles.open_below(top, target), "rb") as fh:
                size = os.fstat(fh.fileno()).st_size
                if size > MAX_DIFF:
                    return f"{f['path']}: new file of {size} bytes, larger than {MAX_DIFF // 1024} KB; not shown."
                data = fh.read()
        except plainfiles.NotPlainError:
            return f"new file {f['path']}: not a regular file; not shown."
        except OSError as e:
            raise GitError(f"{f['path']}: {e.strerror or e}") from e
        if b"\0" in data:
            return f"{f['path']}: new binary file of {len(data)} bytes."
        lines = data.decode("utf-8", "replace").splitlines()
        return "\n".join([f"new file {f['path']}"] + ["+" + line for line in lines])
    args = ["diff", "-M", "HEAD", *literal(f["path"], *([f["orig"]] if f.get("orig") else []))]
    return _capped(_checked(top, *args), f"the diff of {f['path']}")


def diff_stat(project_root: str | Path, paths: Any) -> str:
    """'git diff --stat' of the tracked paths plus one line per untracked path."""
    entries = check_paths(project_root, paths)
    top = toplevel(project_root)
    tracked = [f["path"] for f in entries if f["status"] != "??"]
    tracked += [f["orig"] for f in entries if f.get("orig")]
    lines: list[str] = []
    if tracked and _has_head(top):
        lines.append(_checked(top, "diff", "--stat", "-M", "HEAD", *literal(*tracked)).rstrip("\n"))
    lines += [f" {f['path']} (new, untracked)" for f in entries if f["status"] == "??"]
    return "\n".join(line for line in lines if line)


def commit(project_root: str | Path, paths: Any, message: Any, trailer: str | None = None) -> str:
    """Commit exactly these changed paths under writer.LOCK; the new commit's hash."""
    with writer.LOCK:
        return commit_locked(project_root, paths, message, trailer)


def commit_locked(project_root: str | Path, paths: Any, message: Any, trailer: str | None = None) -> str:
    """commit() with writer.LOCK already held by the caller (change-4ada53af FR-06 commit-first)."""
    if not isinstance(message, str) or not message.strip():
        raise GitError("message: a commit message is required")
    entries = check_paths(project_root, paths)
    top = toplevel(project_root)
    added = [f["path"] for f in entries if f["status"] == "??"]
    spec = [f["path"] for f in entries] + [f["orig"] for f in entries if f.get("orig")]
    if added:
        _checked(top, "add", *literal(*added))
    args = ["commit", "--quiet", "-m", message.strip()]
    if trailer:
        args += ["-m", trailer]
    proc = run(top, *args, *literal(*spec))
    if proc.returncode != 0:
        if added:
            run(top, "rm", "--cached", "--quiet", *literal(*added))
        raise GitError(first_error(proc))
    return _checked(top, "rev-parse", "HEAD").strip()


def upstream(project_root: str | Path) -> str | None:
    """The current branch's upstream (for example origin/main), or None."""
    proc = run(project_root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    return proc.stdout.strip() or None if proc.returncode == 0 else None


def _rev_list(project_root: str | Path, spec: str) -> set[str]:
    proc = run(project_root, "rev-list", spec)
    return set(proc.stdout.split()) if proc.returncode == 0 else set()


def ahead_behind(project_root: str | Path) -> dict[str, Any]:
    """{upstream, ahead, behind}; upstream None (and push disabled) without one."""
    up = upstream(project_root)
    if up is None:
        return {"upstream": None, "ahead": 0, "behind": 0}
    out = _checked(project_root, "rev-list", "--left-right", "--count", "HEAD...@{u}").split()
    return {"upstream": up, "ahead": int(out[0]), "behind": int(out[1])}


def log(project_root: str | Path, n: int = 50) -> list[dict[str, Any]]:
    """The last n commits of HEAD and its upstream, newest first, with markers."""
    up = upstream(project_root)
    if not _has_head(toplevel(project_root)):
        return []
    revs = ["HEAD"] + (["@{u}"] if up else [])
    out = _checked(project_root, "log", f"-n{int(n)}", "--date-order", "--format=%H%x1f%h%x1f%s%x1f%an%x1f%cI%x1e",
                   *revs, "--")
    not_pushed = _rev_list(project_root, "@{u}..HEAD") if up else set()
    remote = _rev_list(project_root, "HEAD..@{u}") if up else set()
    rows = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        h, short, subject, author, date = (rec.split("\x1f") + [""] * 5)[:5]
        rows.append({"hash": h, "short": short, "subject": subject, "author": author, "date": date,
                     "approval": subject.startswith("approve: "),
                     "not_pushed": (h in not_pushed) if up else True,
                     "remote": h in remote})
    return rows


def show(project_root: str | Path, commit_hash: str, n: int = 50) -> dict[str, Any] | None:
    """
    change-a0ffeb1d (FR-04): message and diff of one commit of log(n), or None
    when log(n) does not list commit_hash; the value then reaches no git
    command. The diff has diff()'s options and size limit; truncated: it is
    larger and only its start is given.
    """
    if not any(row["hash"] == commit_hash for row in log(project_root, n)):
        return None
    top = toplevel(project_root)
    subject, author, date, parents, body = _checked(
        top, "show", "--no-patch", "--format=%s%x1f%an%x1f%cI%x1f%P%x1f%b", commit_hash, "--").split("\x1f", 4)
    text = _checked(top, "show", "--format=", "-M", commit_hash, "--").strip("\n")
    data = text.encode("utf-8", "replace")
    truncated = len(data) > MAX_DIFF
    if truncated:
        text = data[:MAX_DIFF].rpartition(b"\n")[0].decode("utf-8", "replace")
    elif not text:
        text = ("A merge commit without changes of its own." if len(parents.split()) > 1
                else "This commit changes no file.")
    return {"hash": commit_hash, "subject": subject, "body": body.strip("\n"), "author": author, "date": date,
            "diff": text, "truncated": truncated}


def fetch(project_root: str | Path) -> None:
    """git fetch (NETWORK_TIMEOUT)."""
    proc = _network(project_root, "fetch", "--quiet")
    if proc.returncode != 0:
        raise GitError(first_error(proc))


def push(project_root: str | Path) -> dict[str, Any]:
    """git push; {ok: true}, or {rejected: true, message} when the remote has moved."""
    if upstream(project_root) is None:
        raise GitError("the branch has no upstream; push it once from a terminal")
    proc = _network(project_root, "push", "--porcelain")
    if proc.returncode == 0:
        return {"ok": True}
    text = f"{proc.stdout}\n{proc.stderr}"
    if "[rejected]" in text:
        line = next((ln.strip() for ln in text.splitlines() if "rejected" in ln), "")
        return {"rejected": True,
                "message": f"Push rejected: the remote has commits this branch does not have ({line})" if line
                else "Push rejected: the remote has commits this branch does not have."}
    raise GitError(first_error(proc))


def rebase_state(project_root: str | Path) -> dict[str, Any]:
    """{active: a rebase is stopped, conflicts: the unmerged paths}."""
    top = toplevel(project_root)
    active = False
    for name in ("rebase-merge", "rebase-apply"):
        proc = run(top, "rev-parse", "--git-path", name)
        if proc.returncode == 0 and (top / proc.stdout.strip()).exists():
            active = True
    conflicts = [p for p in run(top, "diff", "--name-only", "--diff-filter=U").stdout.splitlines() if p]
    return {"active": active, "conflicts": conflicts}


def pull_rebase(project_root: str | Path) -> dict[str, Any]:
    """git pull --rebase; {ok: true}, or {ok: false, message, rebase} when it stopped."""
    with writer.LOCK:
        proc = _network(project_root, "pull", "--rebase", "--quiet")
    if proc.returncode == 0:
        return {"ok": True}
    state = rebase_state(project_root)
    if state["active"]:
        return {"ok": False, "message": first_error(proc), "rebase": state}
    raise GitError(first_error(proc))


def rebase_continue(project_root: str | Path) -> dict[str, Any]:
    """git rebase --continue (GIT_EDITOR=true keeps the messages); the state as for pull_rebase."""
    with writer.LOCK:
        proc = run(toplevel(project_root), "rebase", "--continue")
    if proc.returncode == 0:
        return {"ok": True}
    state = rebase_state(project_root)
    if state["active"]:
        return {"ok": False, "message": first_error(proc), "rebase": state}
    raise GitError(first_error(proc))


def rebase_abort(project_root: str | Path) -> None:
    """git rebase --abort."""
    with writer.LOCK:
        _checked(toplevel(project_root), "rebase", "--abort")
