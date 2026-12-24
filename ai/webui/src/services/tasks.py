"""
Task register service (design-7d400678 §7.6, §10.2; requirements FR-10;
change-af917615 FR-02 to FR-04).

Parses and writes ai/task.md (governance P00.20): the first Markdown table
whose header is 'ID | Item | Status | References'. Rows keep their order and
cell text; every line outside the rows that change is kept byte for byte. A
missing file reads as an empty register and is created on the first write
with HEADING and the table header; a file without the table gets the table
appended after its text on the first write.

Status cell: the status keyword is the longest manifest status (task_register
statuses) the cell starts with, followed by ' — ' (em dash), the end of the
cell or a character that is not a letter or digit; the rest is the note
(the reason). A trailing '<!-- prev: <status> -->' keeps the status before a
defer or park, so Resume can return to it; the file stays readable.

Linked row: its ID cell holds an 8-hex UUID (with or without backticks) of
an existing work item. Automatic facts, applied on each write and on GET and
written only when they change something (change-6a18c2a1 FR-06: without
task_register rules none is applied and GET writes nothing):

    a linked row whose work item is in progress (open, as items.py decides)
        and whose status is not paused gets the linked status;
    a linked row whose work item is finished (accepted, or all documents
        closed: items.finished, change-78bead3c FR-03) is removed;
    a linked row's References cell is the work item's document file names.

Actions (manifest task_register.actions per status; others 409): plan ->
Planned; defer -> 'Deferred — <reason>'; park -> 'Parked — <reason>'; drop
-> the row removed; resume -> the status before the defer or park, else the
initial status; start -> FR-04 (start_row and link_locked). A missing reason
for a reason_required action: 400 field reason. Start is not offered for a
linked row.

Row key (FR-04): '<12 hex of sha1(item text)>-<n>', n the row's occurrence
among the rows with the same item text, counted from 0. A reordered file
still finds the row; two rows with the same text are told apart by their
order.

paused(project_root, uuid) gives the status text of a linked row whose
status is one of the manifest's paused statuses, else None (FR-03).

All writes run under writer.LOCK with one atomic replacement of the file
(atomic.write_atomic), and each write re-reads the file first; a write
clears the Dashboard's cached result (_invalidate). No model call (NFR-06).
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from atomic import write_atomic
from manifest import TASK_ACTIONS, load_manifest, locate_manifest

TASK_REL = "ai/task.md"
HEADER = ("ID", "Item", "Status", "References")
HEADING = "# Task Register"
DASH = " — "
ACTION_TARGET = {"plan": "Planned", "defer": "Deferred", "park": "Parked"}
ACTION_LABELS = {"plan": "Plan", "defer": "Defer", "park": "Park", "drop": "Drop",
                 "start": "Start work item", "resume": "Resume"}
READ_ONLY_NOTICE = ("The governance model has no task_register rules; the register is shown "
                    "read-only.")
MAX_ITEM_CHARS = 2000
MAX_REASON_CHARS = 500

_UUID_CELL = re.compile(r"^`?([0-9a-f]{8})`?$")
_PREV = re.compile(r"\s*<!--\s*prev:\s*(.*?)\s*-->\s*$")
_SEPARATOR = re.compile(r"^:?-{1,}:?$")
EMPTY_ID = ("", "—", "–", "-")  # change-a0ffeb1d (FR-06): the ID cell of a row without a work item
_CELL_SPLIT = re.compile(r"(?<!\\)\|")
_KEY = re.compile(r"^[0-9a-f]{12}-\d{1,6}$")


class TaskError(Exception):
    """A refused register request: HTTP status, message and the field (change-af917615 FR-02)."""

    def __init__(self, status: int, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.field = field


# --- parsing ---

@dataclass
class Row:
    line: int            # index of the row's line in Register.lines
    cells: list[str]     # ID, Item, Status, References
    ending: str          # the line's end ('\n', '\r\n' or '')
    key: str = ""
    original: list[str] | None = None  # the cells as read; None for a new row


@dataclass
class Register:
    lines: list[str]                     # the file's lines with their ends
    header: int | None = None            # index of the header line; None without a table
    end: int = 0                         # index after the last body row
    rows: list[Row] = field(default_factory=list)


def split_cells(line: str) -> list[str] | None:
    """The cells of a Markdown table line (split on unescaped '|'), or None for another line."""
    text = line.strip()
    if not text.startswith("|"):
        return None
    parts = _CELL_SPLIT.split(text)
    parts = parts[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        parts = parts[:-1]
    return [p.strip() for p in parts]


def _ending(line: str) -> str:
    if line.endswith("\r\n"):
        return "\r\n"
    return "\n" if line.endswith("\n") else ""


def row_key(item: str, occurrence: int) -> str:
    """The row key of FR-04 (module docstring)."""
    return f"{hashlib.sha1(item.encode('utf-8')).hexdigest()[:12]}-{occurrence}"


def parse(text: str) -> Register:
    """The register of a file's text; rows of the first ID | Item | Status | References table."""
    lines = text.splitlines(keepends=True)
    reg = Register(lines=lines, end=len(lines))
    for i, line in enumerate(lines):
        cells = split_cells(line)
        if cells is None or tuple(cells) != HEADER:
            continue
        if i + 1 >= len(lines):
            continue
        sep = split_cells(lines[i + 1])
        if sep is None or len(sep) != len(HEADER) or not all(_SEPARATOR.match(c) for c in sep):
            continue
        reg.header = i
        j = i + 2
        seen: dict[str, int] = {}
        while j < len(lines):
            cells = split_cells(lines[j])
            if cells is None:
                break
            cells = (cells + [""] * len(HEADER))[:len(HEADER)]
            n = seen.get(cells[1], 0)
            seen[cells[1]] = n + 1
            reg.rows.append(Row(line=j, cells=cells, ending=_ending(lines[j]), key=row_key(cells[1], n),
                                original=list(cells)))
            j += 1
        reg.end = j
        break
    return reg


def _rekey(reg: Register) -> None:
    seen: dict[str, int] = {}
    for row in reg.rows:
        n = seen.get(row.cells[1], 0)
        seen[row.cells[1]] = n + 1
        row.key = row_key(row.cells[1], n)


def render(reg: Register) -> str:
    """The file text of a register: every line outside the changed rows as read, changed rows rebuilt."""
    body = [reg.lines[r.line] if r.line >= 0 and r.cells == r.original else _row_line(r.cells, r.ending or "\n")
            for r in reg.rows]
    for i in range(len(body) - 1):  # a row read without a line end gets one when a row follows it
        if not body[i].endswith("\n"):
            body[i] += "\n"
    if reg.header is None:
        if not body:
            return "".join(reg.lines)
        head = "".join(reg.lines)
        if head and not head.endswith("\n"):
            head += "\n"
        head = head + "\n" if head and not head.endswith("\n\n") else head or f"{HEADING}\n\n"
        return head + f"| {' | '.join(HEADER)} |\n| --- | --- | --- | --- |\n" + "".join(body)
    if body and reg.end < len(reg.lines) and not body[-1].endswith("\n"):
        body[-1] += "\n"
    return "".join(reg.lines[:reg.header + 2]) + "".join(body) + "".join(reg.lines[reg.end:])


def _row_line(cells: list[str], ending: str) -> str:
    """'| a | b | c | d |' with one space in an empty cell."""
    return "|" + "|".join(f" {c} " if c else " " for c in cells) + f"|{ending}"


# --- status cells ---

def split_status(cell: str, statuses: list[str]) -> tuple[str | None, str, str | None]:
    """(keyword or None, note, previous status or None) of a Status cell (module docstring)."""
    prev = None
    m = _PREV.search(cell)
    if m:
        prev = m.group(1).strip() or None
        cell = cell[:m.start()].rstrip()
    for status in sorted(statuses, key=len, reverse=True):
        if cell == status:
            return status, "", prev
        if cell.startswith(status + DASH):
            return status, cell[len(status) + len(DASH):].strip(), prev
        if cell.startswith(status) and not cell[len(status)].isalnum():
            return status, cell[len(status):].lstrip(" —-;,:").strip(), prev
    return None, cell, prev


def status_text(cell: str) -> str:
    """The Status cell without the trailing prev comment."""
    m = _PREV.search(cell)
    return cell[:m.start()].rstrip() if m else cell


def linked_uuid(cell: str) -> str | None:
    """The 8-hex UUID of an ID cell (with or without backticks), else None."""
    m = _UUID_CELL.match(cell.strip())
    return m.group(1) if m else None


# --- files and rules ---

def task_path(project_root: str | Path) -> Path:
    return Path(project_root) / TASK_REL


def read_text(project_root: str | Path) -> str | None:
    """ai/task.md as read, line ends included (no newline translation); None when missing."""
    try:
        return task_path(project_root).read_bytes().decode("utf-8")
    except FileNotFoundError:
        return None


def read(project_root: str | Path) -> Register:
    """The register of ai/task.md; an empty one when the file is missing."""
    return parse(read_text(project_root) or "")


def _write(project_root: str | Path, reg: Register, before: str) -> bool:
    """Write the register when its text differs from before; True when written. Caller holds writer.LOCK."""
    text = render(reg)
    if text == before:
        return False
    path = task_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(path, text)
    _invalidate()
    return True


def _invalidate() -> None:
    """
    The Dashboard's cached result holds the ready entries; the hub's
    generation does not count ai/task.md, so a register write clears that
    cache (Cache.clear). The items cache needs nothing: paused next actions
    are applied on each call (services/items.py).
    """
    from services import status  # local: status.py imports this module
    status._cache.clear()


def _lock():
    from services import writer  # local: writer imports chat.proposals, which validates task proposals
    return writer.LOCK


def rules_of(manifest: Any):
    """The manifest's task register rules, or None."""
    return getattr(manifest, "task_register", None)


def _manifest_of(project_root: str | Path) -> Any:
    return load_manifest(locate_manifest(str(Path(project_root) / "ai" / "governance")))


# --- automatic facts ---

def _work(project_root: str | Path, manifest: Any, work: dict | None) -> dict:
    if work is not None:
        return work
    from services import items as items_service  # local: items.py reads paused() from here
    return items_service.items(project_root, manifest)


def _apply_facts(reg: Register, rules: Any, work: dict) -> None:
    """The automatic facts of the module docstring, applied to reg in place."""
    from services import items as items_service  # local: items.py reads this module for paused rows
    by_uuid = {i["uuid"]: i for i in work.get("items", [])}
    kept: list[Row] = []
    for row in reg.rows:
        uuid = linked_uuid(row.cells[0])
        item = by_uuid.get(uuid) if uuid else None
        if item is None:
            kept.append(row)
            continue
        if items_service.finished(item):  # change-78bead3c (FR-03)
            continue  # accepted: the row is removed (FR-10-02)
        if rules is not None:
            keyword, _, _ = split_status(row.cells[2], rules.statuses)
            if keyword not in rules.paused and status_text(row.cells[2]) != rules.linked:
                row.cells[2] = rules.linked
        refs = ", ".join(os.path.basename(d["path"]) for d in item.get("documents") or [])
        if refs and row.cells[3] != refs:
            row.cells[3] = refs
        kept.append(row)
    reg.rows = kept
    _rekey(reg)


# --- listing ---

def allowed_actions(rules: Any, row: Row, linked: bool) -> list[str]:
    """The actions the manifest allows for the row's status; start not for a linked row."""
    if rules is None:
        return []
    keyword, _, _ = split_status(row.cells[2], rules.statuses)
    allowed = list(rules.actions.get(keyword, [])) if keyword else []
    if linked:
        allowed = [a for a in allowed if a != "start"]
    return allowed


def _row_view(rules: Any, row: Row, by_uuid: dict) -> dict[str, Any]:
    uuid = linked_uuid(row.cells[0])
    item = by_uuid.get(uuid) if uuid else None
    keyword, note, prev = split_status(row.cells[2], rules.statuses if rules else [])
    return {"key": row.key, "id": row.cells[0], "item": row.cells[1],
            "status": keyword, "status_text": status_text(row.cells[2]), "note": note, "prev": prev,
            "references": row.cells[3],
            "uuid": uuid if item is not None else None,
            "title": item.get("title") if item is not None else None,
            "paused": bool(rules and keyword in rules.paused and item is not None),
            "automatic": bool(rules and item is not None and keyword == rules.linked),
            "actions": allowed_actions(rules, row, item is not None)}


def _rules_view(rules: Any) -> dict[str, Any] | None:
    if rules is None:
        return None
    return {"statuses": rules.statuses, "initial": rules.initial, "linked": rules.linked,
            "paused": rules.paused, "reason_required": rules.reason_required, "actions": rules.actions,
            "labels": ACTION_LABELS}


def _listing(project_root: str | Path, rules: Any, reg: Register, work: dict) -> dict[str, Any]:
    by_uuid = {i["uuid"]: i for i in work.get("items", [])}
    return {"path": TASK_REL, "exists": task_path(project_root).exists(),
            "rows": [_row_view(rules, r, by_uuid) for r in reg.rows],
            "rules": _rules_view(rules), "read_only": rules is None,
            "notice": READ_ONLY_NOTICE if rules is None else None}


def register(project_root: str | Path, manifest: Any, work: dict | None = None) -> dict[str, Any]:
    """
    GET /api/tasks/ (FR-05): {path, exists, rows, rules, read_only, notice}.
    The automatic facts are applied and written when they change something
    (only when the file exists; a missing file is created on the first
    write of an action or an add). change-6a18c2a1 (FR-06): without
    task_register rules the register is read-only: the rows are shown as they
    are, no fact is applied and nothing is written.
    """
    rules = rules_of(manifest)
    work = _work(project_root, manifest, work)
    with _lock():
        before = read_text(project_root)
        reg = parse(before or "")
        if rules is not None:  # change-6a18c2a1 (FR-06)
            _apply_facts(reg, rules, work)
            if before is not None:
                _write(project_root, reg, before)
        return _listing(project_root, rules, reg, work)


def find(reg: Register, key: Any) -> Row:
    """The row with this key; TaskError 400 for a malformed key, 404 for an unknown one."""
    if not isinstance(key, str) or not _KEY.match(key):
        raise TaskError(400, "row: must be a row key", "row")
    row = next((r for r in reg.rows if r.key == key), None)
    if row is None:
        raise TaskError(404, f"row {key}: not found in {TASK_REL}", "row")
    return row


# --- actions ---

def _check_text(value: Any, name: str, limit: int, required: bool = True) -> str:
    """A single line of text without '|' (it would split a table cell); TaskError 400 otherwise."""
    if not required and (value is None or (isinstance(value, str) and not value.strip())):
        return ""
    if not isinstance(value, str) or not value.strip():
        raise TaskError(400, f"{name}: required", name)
    text = " ".join(value.split()) if "\n" not in value and "\r" not in value else None
    if text is None:
        raise TaskError(400, f"{name}: must be a single line", name)
    if "|" in text:
        raise TaskError(400, f"{name}: must not contain '|' (it would split a table cell)", name)
    if "<!--" in text or "-->" in text:
        raise TaskError(400, f"{name}: must not contain an HTML comment", name)
    if len(text) > limit:
        raise TaskError(400, f"{name}: at most {limit} characters", name)
    return text


def _require_rules(manifest: Any) -> Any:
    rules = rules_of(manifest)
    if rules is None:
        raise TaskError(409, READ_ONLY_NOTICE)
    return rules


def _target(rules: Any, action: str) -> str:
    target = ACTION_TARGET[action]
    if target not in rules.statuses:
        raise TaskError(409, f"action {action}: the status {target} is not among the manifest's statuses")
    return target


def act(project_root: str | Path, manifest: Any, key: Any, action: Any, reason: Any = None,
        work: dict | None = None) -> dict[str, Any]:
    """
    POST /api/tasks/action {row, action, reason?} (FR-02): one action on one
    row under writer.LOCK. Returns the listing of register(). TaskError: 400
    (unknown action, missing reason, malformed key), 404 (unknown row), 409
    (no rules, or the action not allowed for the row's status; start is
    started through start_row).
    """
    rules = _require_rules(manifest)
    if not isinstance(action, str) or action not in TASK_ACTIONS:
        raise TaskError(400, f"action: must be one of {', '.join(TASK_ACTIONS)}", "action")
    if action == "start":
        raise TaskError(400, "action start: use Start work item (POST /api/tasks/start)", "action")
    needs_reason = action in rules.reason_required
    text = _check_text(reason, "reason", MAX_REASON_CHARS, required=needs_reason) if (
        needs_reason or reason not in (None, "")) else ""
    work = _work(project_root, manifest, work)
    with _lock():
        before = read_text(project_root) or ""
        reg = parse(before)
        _apply_facts(reg, rules, work)
        row = find(reg, key)
        by_uuid = {i["uuid"]: i for i in work.get("items", [])}
        uuid = linked_uuid(row.cells[0])
        allowed = allowed_actions(rules, row, uuid in by_uuid if uuid else False)
        keyword, _, prev = split_status(row.cells[2], rules.statuses)
        if action not in allowed:
            raise TaskError(409, f"action {action} is not allowed for status "
                                 f"'{keyword or status_text(row.cells[2])}'", "action")
        current = status_text(row.cells[2])
        if action == "drop":
            reg.rows = [r for r in reg.rows if r is not row]
        elif action == "plan":
            row.cells[2] = _target(rules, "plan")
        elif action in ("defer", "park"):
            target = _target(rules, action)
            row.cells[2] = f"{target}{DASH}{text}" if text else target
            row.cells[2] += f" <!-- prev: {current.replace('--', '—')} -->"
        elif action == "resume":
            row.cells[2] = prev if prev else rules.initial
        _rekey(reg)
        _apply_facts(reg, rules, work)
        _write(project_root, reg, before)
        return _listing(project_root, rules, reg, work)


def add(project_root: str | Path, manifest: Any, item: Any, status: Any = None,
        references: Any = None, work: dict | None = None) -> dict[str, Any]:
    """
    POST /api/tasks/add {item} (FR-04) and the accept of a task proposal: a
    row with an empty ID cell, the item text and the status (default the
    manifest's initial status), appended under writer.LOCK. Returns {row,
    register}: row is the new row's view.
    """
    rules = _require_rules(manifest)
    text = check_item(item)
    if status is None or status == "":
        status = rules.initial
    if not isinstance(status, str) or status not in rules.statuses:
        raise TaskError(400, f"status: must be one of {', '.join(rules.statuses)}", "status")
    refs = _check_text(references, "references", MAX_ITEM_CHARS, required=False)
    work = _work(project_root, manifest, work)
    with _lock():
        return add_locked(project_root, rules, text, status, refs, work)


def check_item(item: Any) -> str:
    """The item text of a new row: a non-empty single line without '|' (TaskError 400 field item)."""
    return _check_text(item, "item", MAX_ITEM_CHARS)


def add_locked(project_root: str | Path, rules: Any, text: str, status: str, refs: str,
               work: dict) -> dict[str, Any]:
    """add() with writer.LOCK held (the dispositions accept of FR-06 records a disposition in the same hold)."""
    before = read_text(project_root)
    reg = parse(before or "")
    _apply_facts(reg, rules, work)
    reg.rows.append(Row(line=-1, cells=["—", text, status, refs], ending="\n"))
    _rekey(reg)
    new = reg.rows[-1]
    if before is None:
        reg.lines = [f"{HEADING}\n", "\n"]
        reg.header = None
    _write(project_root, reg, before or "")
    by_uuid = {i["uuid"]: i for i in work.get("items", [])}
    return {"row": _row_view(rules, new, by_uuid), "register": _listing(project_root, rules, reg, work)}


def start_row(project_root: str | Path, manifest: Any, key: Any, work: dict | None = None) -> dict[str, Any]:
    """
    The checks of Start work item (FR-04): the row exists, is not linked and
    its status allows start. Returns the row's view. Writes nothing.
    """
    rules = _require_rules(manifest)
    work = _work(project_root, manifest, work)
    with _lock():
        reg = read(project_root)
        _apply_facts(reg, rules, work)
        row = find(reg, key)
        by_uuid = {i["uuid"]: i for i in work.get("items", [])}
        uuid = linked_uuid(row.cells[0])
        allowed = allowed_actions(rules, row, uuid in by_uuid if uuid else False)
        if "start" not in allowed:
            keyword, _, _ = split_status(row.cells[2], rules.statuses)
            raise TaskError(409, f"action start is not allowed for status "
                                 f"'{keyword or status_text(row.cells[2])}'"
                                 + (" (the row has a work item)" if uuid in by_uuid else ""), "row")
        return _row_view(rules, row, by_uuid)


def link_locked(project_root: str | Path, manifest: Any, key: str, uuid: str) -> str | None:
    """
    FR-04: write uuid into the ID cell of the row with this key and set the
    linked status. Called with writer.LOCK held (the accept that created the
    work item). No second row is ever created. change-a0ffeb1d (FR-06): only
    a row whose ID cell is empty and whose status allows start is linked;
    returns None when linked, else the reason it was not.
    """
    rules = rules_of(manifest)
    if rules is None:
        return "the governance model defines no task register"
    before = read_text(project_root)
    reg = parse(before or "")
    row = next((r for r in reg.rows if r.key == key), None)
    if row is None:
        return "the row is not in the register any more"
    if row.cells[0] not in EMPTY_ID:
        return f"the row already has the ID {row.cells[0]}"
    if "start" not in allowed_actions(rules, row, False):
        return f"the row's status is '{status_text(row.cells[2])}'"
    row.cells[0] = f"`{uuid}`"
    row.cells[2] = rules.linked
    _write(project_root, reg, before or "")
    return None


# --- paused work items (FR-03) ---

def paused_map(project_root: str | Path, manifest: Any = None) -> dict[str, str]:
    """{uuid: status text} of the linked rows whose status is a paused status. Reads only."""
    if manifest is None:
        try:
            manifest = _manifest_of(project_root)
        except Exception:  # noqa: BLE001 - no manifest: nothing is paused
            return {}
    rules = rules_of(manifest)
    if rules is None or not rules.paused:
        return {}
    out: dict[str, str] = {}
    for row in read(project_root).rows:
        uuid = linked_uuid(row.cells[0])
        if uuid is None or uuid in out:
            continue
        keyword, _, _ = split_status(row.cells[2], rules.statuses)
        if keyword in rules.paused:
            out[uuid] = status_text(row.cells[2])
    return out


def paused(project_root: str | Path, uuid: str, manifest: Any = None) -> str | None:
    """FR-03: the row status when a linked row of uuid is paused (Deferred, Parked), else None."""
    return paused_map(project_root, manifest).get(uuid)
