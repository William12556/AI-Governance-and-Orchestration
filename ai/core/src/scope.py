"""
Write-tool classification and worker write scope (design-14e05e35 §7.0; change-bdc6820f).

One source for which MCP tools write (audit-5bcd46ad L-09): the scope check,
the loop's deliverable tracking and mcp_client's read-only filter all use
is_write_tool / is_readonly_tool. Classification is fail-closed
(change-a5bd4fe1, audit-caab2052 L-01): a tool is read-only only when its name
matches a read-only pattern and contains no write verb; every other tool,
including one whose name is not recognised, is a write tool. Write verbs are
matched in any letter case (change-b8c75bac, audit-a5bd4fe1 F-02).

For a T03 prompt task the worker may write only (FR-05-01):
    - the prompt's deliverable.files paths (exact files),
    - the governance model manifest's writable_paths (prefixes),
    - the state directory.
Directory creation is allowed for ancestors of those paths. Free-text tasks
and task files that are not T03 prompts keep project-root containment, without
the audit records (change-9dac8a16 below).

change-82dbf16a (audit-14e05e35): engine signal files in the state directory
are never writable by the worker (H-01); a write call with no recognised path
argument is refused (M-01); paths are compared after symlink resolution (L-02).
change-a5bd4fe1 (audit-caab2052 L-02): a write path that cannot be resolved is
refused.
change-f7120c1b (FR-02): STOP and STOPPED.md are signal files, so the worker
can neither write nor delete them; the engine and engine_control still do.
change-9dac8a16 (FR-02; audit-6a18c2a1 F-01): the worker cannot write in the
folder of the audit records (AUDIT_FOLDER) that the orchestrator passes to
check() in every worker phase, also of a free-text task, except files that the
T03 deliverables name.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

import yaml

# Known write tools (filesystem-mcp 1.x names and 2.x names, change-c37198be)
WRITE_TOOLS = frozenset({
    "write", "write_file", "create_file",
    "edit", "edit_file",
    "delete", "remove", "delete_file", "remove_file",
    "move", "rename", "move_file", "rename_file",
    "mkdir", "create_directory", "makedirs",
    "create", "patch", "replace_text", "search_and_replace",
})
# change-b8c75bac (audit-a5bd4fe1 F-02): append to insert added; matched with
# re.IGNORECASE, so searchAndReplace or ReadAndWrite is a write tool.
WRITE_NAME_PATTERNS = (r"replace", r"write", r"edit", r"create", r"delete",
                       r"remove", r"move", r"rename", r"patch", r"mkdir",
                       r"append", r"copy", r"truncate", r"save", r"update",
                       r"upload", r"set", r"put", r"insert")
# change-a5bd4fe1 (audit-caab2052 L-01): ^diff and ^count added (filesystem-mcp
# diff, mcp-ripgrep count-matches), which the fail-closed rule would otherwise
# classify as write tools.
READONLY_TOOL_PATTERNS = (r"^read", r"^list", r"^grep", r"^search", r"^stat",
                          r"^get_file_info", r"^find", r"^head", r"^tail", r"^cat",
                          r"^diff", r"^count")

PATH_KEYS = ("path", "file_path", "destination", "new_path", "source",
             "from", "to", "src", "dst", "target", "newPath")
DEST_KEYS = ("destination", "new_path", "newPath", "to", "dst", "target")
MOVE_TOOLS = ("move", "rename", "move_file", "rename_file")
DELETE_TOOLS = ("delete", "remove", "delete_file", "remove_file")
DIRECTORY_TOOLS = ("mkdir", "create_directory", "makedirs")

# change-6a18c2a1 (FR-02): the line the web GUI writes directly before its
# dispositions block in an audit report. The engine removes it from
# model-written text when it archives a report, so a report that holds it
# got it after the run.
DISPOSITIONS_MARKER = "<!-- aigo-gui: recorded dispositions -->"


def is_write_tool(name: str) -> bool:
    """
    Fail-closed: every tool not recognised as read-only is a write tool
    (change-a5bd4fe1, audit-caab2052 L-01).
    """
    return not is_readonly_tool(name)


def is_readonly_tool(name: str) -> bool:
    """
    Fail-closed: read-only only when the name matches a read-only pattern and
    is neither a known write tool nor contains a write verb (change-a5bd4fe1,
    audit-caab2052 L-01). Write verbs match in any letter case
    (change-b8c75bac, audit-a5bd4fe1 F-02).
    """
    if name in WRITE_TOOLS or any(re.search(p, name, re.IGNORECASE) for p in WRITE_NAME_PATTERNS):
        return False
    return any(re.match(p, name) for p in READONLY_TOOL_PATTERNS)


def path_values(obj: dict, keys: tuple) -> list[str]:
    return [obj[k] for k in keys if isinstance(obj.get(k), str) and obj[k]]


def scope_targets(arguments: dict) -> list[str]:
    """Every path a write call names, including those nested in files/paths/moves/edits."""
    targets = path_values(arguments, PATH_KEYS)
    for item in arguments.get("paths") or []:
        if isinstance(item, str) and item:
            targets.append(item)
    for key in ("files", "moves", "edits"):
        for item in arguments.get(key) or []:
            if isinstance(item, dict):
                targets += path_values(item, PATH_KEYS)
    return targets


def written_targets(tool_name: str, arguments: dict) -> list[str]:
    """
    Paths a successful write call leaves as files: move/rename destinations,
    otherwise the paths written. Delete calls produce no deliverable.
    """
    if tool_name in DELETE_TOOLS:
        return []
    if tool_name in MOVE_TOOLS:
        dests = path_values(arguments, DEST_KEYS)
        for item in arguments.get("moves") or []:
            if isinstance(item, dict):
                dests += path_values(item, DEST_KEYS)
        if dests:
            return dests
        return path_values(arguments, ("path", "file_path"))[:1]
    written = path_values(arguments, ("path", "file_path", "destination"))[:1]
    for item in arguments.get("files") or []:
        if isinstance(item, dict):
            written += path_values(item, ("path", "file_path"))[:1]
    return written


# change-f68d51c2 (audit-9377f9b9-followup F-01, F-02): invalid YAML, a
# scalar the constructor cannot convert, and nesting too deep
_YAML_ERRORS = (yaml.YAMLError, ValueError, TypeError, OverflowError, RecursionError)


def extract_deliverable_paths(raw: str) -> list[str] | None:
    """
    deliverable.files[].path of a T03 prompt document.

    Returns None when no fenced YAML block carries prompt_info (the task is
    not a T03 prompt), otherwise the declared paths (possibly empty).
    """
    is_prompt = False
    paths: list[str] = []
    for block in re.findall(r"```yaml\n(.*?)```", raw, re.DOTALL):
        try:
            doc = yaml.safe_load(block)
        except _YAML_ERRORS:  # change-f68d51c2 (audit-9377f9b9-followup F-01, F-02)
            continue
        if not isinstance(doc, dict):
            continue
        if "prompt_info" in doc:
            is_prompt = True
        files = (doc.get("deliverable") or {}).get("files") if isinstance(doc.get("deliverable"), dict) else None
        for item in files or []:
            if isinstance(item, dict) and isinstance(item.get("path"), str) and item["path"].strip():
                paths.append(item["path"].strip())
    return paths if is_prompt else None


# Engine-owned state files the worker must not write (change-82dbf16a, H-01).
# work-summary.txt, work-complete.txt and BLOCKED.md stay writable: the work
# recipes instruct the worker to write them, and none can produce SHIP.
SIGNAL_FILES = ("review-result.txt", "review-feedback.txt", ".complete", ".timeout",
                "awaiting-approval.md", "mcp-run.json", "iteration.txt", "task.md",
                "context-budget.md",
                "run.json",  # change-b8a6c445 (audit-caab2052 M-04, M-05)
                "STOP", "STOPPED.md")  # change-f7120c1b (FR-02)


def signal_files(state_dir: str) -> frozenset[str]:
    """
    Resolved absolute paths of the engine signal files in state_dir,
    case-folded (F-05: macOS volumes are normally case-insensitive).
    """
    return frozenset(_real(os.path.join(state_dir, f)).casefold() for f in SIGNAL_FILES)


# change-9dac8a16 (FR-02): the audit records below the project root. The engine
# archives reports there and the GUI records dispositions; neither uses check().
AUDIT_FOLDER = "ai/workspace/audit"


def record_folders(project_root: str) -> frozenset[str]:
    """
    change-9dac8a16 (FR-02): the audit folder of the project as check() takes
    it, case-folded: its place below the project root and, when it or a folder
    above it is a link, the folder it leads to.
    """
    place = os.path.join(_real(project_root), *AUDIT_FOLDER.split("/"))
    return frozenset({place.casefold(), _real(place).casefold()})


def _real(path: str) -> str:
    """Absolute path with symlinks resolved (L-02)."""
    return os.path.realpath(os.path.abspath(path))


def _within(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


@dataclass
class WriteScope:
    project_root: str
    files: set[str] = field(default_factory=set)      # absolute deliverable files
    prefixes: list[str] = field(default_factory=list)  # absolute directories (writable_paths, state dir)

    def allows(self, path: str, directory: bool = False) -> bool:
        if path in self.files or any(_within(path, p) for p in self.prefixes):
            return True
        # Creating a directory on the way to an allowed path
        return directory and any(_within(target, path) for target in list(self.files) + self.prefixes)

    def describe(self) -> str:
        rel = sorted(os.path.relpath(p, self.project_root) for p in self.files)
        rel += [os.path.relpath(p, self.project_root).rstrip(os.sep) + "/" for p in self.prefixes]
        return ", ".join(rel) or "(nothing)"


def build_write_scope(project_root: str, deliverables: list[str], writable_paths: list[str],
                      state_dir: str) -> WriteScope:
    """Resolve declared paths against the project root."""
    root = _real(project_root)

    def absolute(p: str) -> str:
        return _real(p if os.path.isabs(p) else os.path.join(root, p))

    return WriteScope(project_root=root,
                      files={absolute(p) for p in deliverables},
                      prefixes=[absolute(p) for p in writable_paths] + [_real(state_dir)])


@dataclass
class Violation:
    path: str
    reason: str
    message: str


def check(tool_name: str, arguments: dict, project_root: str,
          write_scope: WriteScope | None = None,
          protected: frozenset[str] = frozenset(),
          records: frozenset[str] = frozenset()) -> Violation | None:
    """
    Pre-dispatch check of one tool call. None when allowed or not a write tool.
    Every path a call touches is checked (change-d1f4a83b N2), including the
    source and destination of a move. protected holds resolved paths no write
    may touch (engine signal files, change-82dbf16a H-01). A write call with no
    recognised path argument is refused (M-01).
    change-9dac8a16 (FR-02): records holds case-folded folders (record_folders)
    in which no write may land unless write_scope names the exact file; a
    folder that is or holds one can be created, and nothing else.
    """
    if not is_write_tool(tool_name):
        return None
    targets = scope_targets(arguments)
    if not targets:
        return Violation("(none)", "no recognised path argument",
                         f"write refused: tool '{tool_name}' was called without a recognised "
                         f"path argument ({', '.join(PATH_KEYS)}, paths, files, moves, edits)")
    root = _real(project_root)
    for target in targets:
        try:
            resolved = _real(target)
        except Exception:
            # change-a5bd4fe1 (audit-caab2052 L-02): an unresolvable path is refused.
            return Violation(target, "unresolvable path",
                             f"write refused: path '{target}' cannot be resolved")
        if not _within(resolved, root):
            return Violation(target, "outside the project root",
                             f"Scope violation: path '{target}' is outside the project root "
                             f"'{project_root}'. All writes must target paths within the project.")
        # F-04, F-05: a target equal to a signal file, or a directory holding
        # one (tools such as replace_text rewrite under a directory), is refused.
        folded = resolved.casefold()
        if any(p == folded or _within(p, folded) for p in protected):
            return Violation(target, "engine signal file",
                             f"write refused: {target} is or contains an engine signal file; "
                             f"only the engine writes it")
        if write_scope is not None and not write_scope.allows(resolved, tool_name in DIRECTORY_TOOLS):
            return Violation(target, "outside the declared scope",
                             f"write outside the declared scope: {target}; "
                             f"allowed: {write_scope.describe()}")
        in_records = any(_within(folded, r) and folded != r for r in records)
        holds_records = any(_within(r, folded) for r in records)
        if (in_records and not (write_scope is not None and resolved in write_scope.files)
                or holds_records and tool_name not in DIRECTORY_TOOLS):
            return Violation(target, "audit records",
                             f"write refused: {target} belongs to the audit records; "
                             f"only the engine and the GUI write there")
    return None
