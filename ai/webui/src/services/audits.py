"""
Audit reports, findings and dispositions; the ad-hoc audit start
(change-af917615 FR-06, FR-07; design-7d400678 §7.9 v1.26; requirements
FR-11).

FR-06: list() reads the reports of ai/workspace/audit/ and its closed/
folder: engine reports audit-<id>-report(-n).md, whose findings are the
'## <path> :: <name>  [iteration N]' blocks of the governance model's audit
worker recipe (Type, Location, Description and Severity lines), numbered
F-1, F-2 ... in file order (change-6a18c2a1 FR-03: only a block with a
'- No findings' line and no field line is skipped; see engine_findings); and
T08 audit documents, whose findings are the YAML record's findings block
(ids as written, else F-n in the order critical, high, medium, low, info).
Each report has an id, its project-relative path, class (engine reports
are ad-hoc), target (the work item whose UUID the file name carries, else
project), status (open or closed, by folder), counts by severity, the
dispositions and, for a T08 record that has one, the autonomy
recommendation (read-only; the GUI does not act on it, FR-11-07).

Dispositions are one fenced YAML block headed 'dispositions:' (entries id,
action, reason, ref, date), the last element of an engine report and right
after the YAML record of a T08 document; it is rewritten as a whole on each
write, under writer.LOCK, atomically.

change-6a18c2a1 (FR-02): the line scope.DISPOSITIONS_MARKER stands directly
before the block. A dispositions block counts only with that marker (and, in
an engine report, only as the last element); the engine removes the marker
from model-written text when it archives a report, so no model text can record
a disposition. A block without the marker is never read, replaced or removed;
the report view then has the text UNMARKED in warnings.

close() moves the report and its index
to closed/ (git mv when tracked) once every finding has a disposition.

change-9dac8a16 (FR-01; audit-a0ffeb1d F-01, F-04, audit-6a18c2a1 O-02,
O-03): no text of an engine report and no entry of a T08 findings block is
left out without notice: text in no known format is listed with severity
unknown, and so is a report without any readable entry. Two findings never
have one id (_with_ids), and every listed id can get a disposition.

change-ee853b77 (FR-03; audit-9dac8a16 F-03): so are a heading of an engine
report that has nothing below it and a key that a T08 record repeats.

FR-07: check_index() validates a proposed audit index; write_start_files()
writes <state_dir>/audit-index.md and the audit task file, which the caller
passes to engine_control.start(audit=True).

No model output becomes a command: paths are checked against the project,
the readable paths and the work item's deliverables; git runs with an
argument list.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from typing import Any, Callable

import yaml

import docs
from atomic import write_atomic
from scope import DISPOSITIONS_MARKER  # change-6a18c2a1 (FR-02)

AUDIT_REL = "ai/workspace/audit"
CLOSED = "closed"
ACTIONS = ("issue", "task", "none")
SEVERITIES = ("critical", "high", "medium", "low", "info")
MAX_REASON_CHARS = 500
MAX_INDEX_ITEMS = 200
ENGINE_REPORT = re.compile(r"^audit-(?P<id>[0-9a-f]{8})-report(?P<n>-\d+)?\.md$")
INDEX_NAME = re.compile(r"-index(-\d+)?\.md$")
HEADING = re.compile(r"^##\s+(?P<path>.+?)\s+::\s+(?P<name>.+?)(?:\s+\[iteration\s+(?P<it>\d+)\])?\s*$")
# change-6a18c2a1 (FR-03): with or without the bold markers, in any letter case
FIELD = re.compile(r"^-\s+(?:\*\*)?(?P<key>Type|Location|Description|Severity|Origin)(?:\s*\*\*)?\s*:"
                   r"\s*(?:\*\*)?\s*(?P<value>.*)$", re.IGNORECASE)
NO_FINDINGS = re.compile(r"^-\s+No findings\.?$", re.IGNORECASE)  # change-a0ffeb1d (FR-06)
AUDIT_REF = re.compile(r"^\s*(?P<report>\S.*?\.md)\s+(?P<finding>\S.*)$", re.DOTALL)  # change-9dac8a16 (FR-01)
UUID8 = re.compile(r"[0-9a-f]{8}")
ISSUE_TEXT = "Raise an issue for this audit finding:"
TASK_TEXT = "Word this audit finding as a task register entry with propose_task_entry, audit_ref {ref}:"
ASK_TEXT = "Suggest dispositions for these findings with propose_dispositions:"
UNMARKED = ("The report text holds a dispositions block that was not recorded by the GUI; "
            "it is ignored.")  # change-6a18c2a1 (FR-02)
NOT_UTF8 = "The report is not valid UTF-8; dispositions cannot be recorded."  # change-a0ffeb1d (FR-06)
NO_LOCATION = "(no location)"                                            # change-6a18c2a1 (FR-03)
UNREADABLE = "This report entry has no readable finding; see the report."  # change-6a18c2a1 (FR-03)
NO_ENTRY = "The report holds no readable entry; see the report."  # change-9dac8a16 (FR-01)
REPEATED = ("The record repeats the key '{key}' (line {line} of its yaml block); only the last value is read. "
            "See the document.")  # change-ee853b77 (FR-03)
MAX_KEY_CHARS = 80
INDEX_TEXT = ("Propose an audit index for {target} with propose_audit_index: one item per significant file, "
              "class or function, in audit order.")


class AuditError(Exception):
    """A refused audit request: status (HTTP), message and the field it concerns."""

    def __init__(self, status: int, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.field = field


# --- reading ---

def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def _fences(lines: list[str]) -> list[tuple[int, int, str]]:
    """(opening line, closing line, info string) of each closed fenced block."""
    out, i = [], 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("```"):
            info = stripped[3:].strip()
            j = i + 1
            while j < len(lines) and lines[j].strip() != "```":
                j += 1
            if j >= len(lines):
                break
            out.append((i, j, info))
            i = j
        i += 1
    return out


def _disposition_blocks(lines: list[str]) -> list[tuple[int, int, int | None]]:
    """
    change-6a18c2a1 (FR-02): (opening fence, closing fence, marker line or
    None) of each fenced yaml block whose first non-empty line starts
    'dispositions:'. The marker counts when the last non-empty line before
    the opening fence is exactly DISPOSITIONS_MARKER. Every yaml fence is
    tried, so an unclosed fence earlier in the text hides no block.
    """
    out = []
    for start, line in enumerate(lines):
        stripped = line.strip()
        if not stripped.startswith("```") or stripped[3:].strip() != "yaml":
            continue
        end = next((j for j in range(start + 1, len(lines)) if lines[j].strip() == "```"), None)
        if end is None:
            break
        body = next((ln for ln in lines[start + 1:end] if ln.strip()), "")
        if not body.startswith("dispositions:"):
            continue
        before = next((j for j in range(start - 1, -1, -1) if lines[j].strip()), None)
        marked = before is not None and lines[before].rstrip("\r\n") == DISPOSITIONS_MARKER
        out.append((start, end, before if marked else None))
    return out


def _dispositions_span(lines: list[str], t08: bool) -> tuple[int, int, int] | None:
    """
    change-6a18c2a1 (FR-02): (marker line, opening fence, closing fence) of
    the block the GUI recorded, the last marked one; in an engine report it
    must also be the last element of the file. None without one.
    """
    marked = [b for b in _disposition_blocks(lines) if b[2] is not None]
    if not marked:
        return None
    start, end, marker = marked[-1]
    if not t08 and any(line.strip() for line in lines[end + 1:]):
        return None
    return marker, start, end


def _warnings(text: str) -> list[str]:
    """change-6a18c2a1 (FR-02): [UNMARKED] when text holds a dispositions block without the marker, else []."""
    blocks = _disposition_blocks(text.splitlines(keepends=True))
    return [UNMARKED] if any(marker is None for _, _, marker in blocks) else []


def read_dispositions(text: str, t08: bool) -> dict[str, dict]:
    """{finding id: entry} of the block the GUI recorded; {} without one or when it does not parse."""
    lines = text.splitlines(keepends=True)
    span = _dispositions_span(lines, t08)
    if span is None:
        return {}
    try:
        data = yaml.safe_load("".join(lines[span[1] + 1:span[2]]))
    except yaml.YAMLError:
        return {}
    entries = data.get("dispositions") if isinstance(data, dict) else None
    out: dict[str, dict] = {}
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            out[entry["id"]] = {"id": entry["id"], "action": entry.get("action"),
                                "reason": entry.get("reason"), "ref": entry.get("ref"),
                                "date": str(entry["date"]) if entry.get("date") is not None else None}
    return out


def _sections(lines: list[str]) -> list[dict]:
    """
    change-9dac8a16 (FR-01): the sections of an engine report: the non-empty
    lines between two dividers (a line that starts with '#', or '---'), each
    {location, block, lines, title, level}. location: the '#' line before the section
    without its '#' characters (block: '<path> :: <name>'), else NO_LOCATION.
    change-ee853b77 (FR-03): title, that line's text, and level, the number of
    its '#' characters; '' and 0 without such a line.
    """
    def section(location: str = NO_LOCATION, block: bool = False, title: str = "", level: int = 0) -> dict:
        return {"location": location, "block": block, "lines": [], "title": title, "level": level}

    sections = [section()]
    for line in lines:
        if line.startswith("#"):
            heading = HEADING.match(line)
            title = line.lstrip("#").strip()
            location = f"{heading['path'].strip()} :: {heading['name'].strip()}" if heading else title or NO_LOCATION
            sections.append(section(location, heading is not None, title, len(line) - len(line.lstrip("#"))))
        elif line.strip() == "---":
            sections.append(section())
        elif line.strip():
            sections[-1]["lines"].append(line.strip())
    return sections


def _bare_heading(sections: list[dict], n: int) -> bool:
    """
    change-ee853b77 (FR-03; audit-9dac8a16 F-03): section n is a heading that
    can hold a finding itself: no block heading, not 'Findings', with neither
    text nor a subheading below it.
    """
    section = sections[n]
    if section["block"] or section["title"].lower() in ("", "findings"):
        return False
    following = next((i for i in range(n + 1, len(sections)) if sections[i]["level"]), len(sections))
    return (not any(s["lines"] for s in sections[n:following])
            and (following == len(sections) or sections[following]["level"] <= section["level"]))


def _section_findings(section: dict) -> list[dict]:
    """
    change-9dac8a16 (FR-01): the findings {location, fields, text} of a
    section with field lines. A field that the finding has already starts the
    next one. text: the section's other lines, each with the finding it
    follows (before the first field: with the first finding); plain
    '- No findings' lines are left out.
    """
    location = section["location"] if section["block"] else NO_LOCATION
    found: list[dict] = []
    before: list[str] = []
    for line in section["lines"]:
        field = FIELD.match(line)
        if field:
            key = field["key"].lower()
            if not found or key in found[-1]["fields"]:
                found.append({"location": location, "fields": {}, "text": [] if found else before})
            found[-1]["fields"][key] = field["value"].strip()
        elif not NO_FINDINGS.match(line):
            (found[-1]["text"] if found else before).append(line)
    return found


def engine_findings(text: str) -> list[dict]:
    """
    FR-06: the findings of an engine audit report, F-1, F-2 ... in file order.

    change-6a18c2a1 (FR-03): no entry of the report disappears silently.
    change-a0ffeb1d (FR-06): a block is skipped only when its one non-empty
    line is '- No findings', with or without a full stop, in any letter case;
    another block without a field line is listed with severity unknown and
    the text UNREADABLE. A field that the finding has already starts the next
    finding under the same heading. Field lines outside a block (after a heading of another
    format, for example) are a finding with location NO_LOCATION. The block
    the GUI recorded (FR-02) is not part of the report's entries.
    change-9dac8a16 (FR-01): text without a field line that is not below a
    block's heading is listed like an unreadable block, with its heading as
    location; other text beside field lines follows the description; a
    report without a finding and without a skipped block is one finding with
    the text NO_ENTRY.
    change-ee853b77 (FR-03): a heading without text and without a subheading
    (_bare_heading) is listed like an unreadable block; a report that has only
    such headings stays the one NO_ENTRY finding.
    """
    lines = text.splitlines()
    span = _dispositions_span(lines, False)
    out: list[dict] = []
    no_findings = other = False  # other: a finding that is no bare heading

    def add(location: str, description: str, fields: dict[str, str]) -> None:
        out.append({"id": f"F-{len(out) + 1}", "severity": (fields.get("severity") or "").lower() or "unknown",
                    "location": location, "type": fields.get("type") or "", "text": description,
                    "origin": fields.get("origin") or "unknown"})

    sections = _sections(lines[:span[0]] if span else lines)
    for n, section in enumerate(sections):
        if _bare_heading(sections, n):
            add(section["location"], UNREADABLE, {})
            continue
        found = _section_findings(section)
        for f in found:
            location, fields = f["location"], f["fields"]
            if fields.get("location"):
                location += f", {fields['location']}"
            add(location, "\n".join(filter(None, [fields.get("description"), *f["text"]])), fields)
        if found:
            other = True
            continue
        if section["block"] and len(section["lines"]) == 1 and NO_FINDINGS.match(section["lines"][0]):
            no_findings = True
        elif section["block"] or section["lines"]:
            other = True
            add(section["location"], UNREADABLE, {})
    if not other and not no_findings:
        out.clear()
        add(NO_LOCATION, NO_ENTRY, {})
    return out


def _is_empty(value: Any) -> bool:
    """change-9dac8a16 (FR-01): None, blank text, and a list or mapping of only such values."""
    try:
        if isinstance(value, (dict, list)):
            return all(_is_empty(v) for v in (value.values() if isinstance(value, dict) else value))
    except RecursionError:  # a YAML alias that names its own list
        return False
    return value is None or (isinstance(value, str) and not value.strip())


def _text_form(value: Any) -> str:
    """A YAML value as text: a list or mapping as JSON, anything else as str (change-9dac8a16, FR-01)."""
    if isinstance(value, (dict, list)):
        try:
            return json.dumps(value, ensure_ascii=False, default=str)
        except (TypeError, ValueError, RecursionError):  # a date as key, or a list that holds itself
            pass
    return str(value).strip()


def _t08_entries(findings: Any) -> list[tuple[str, Any]]:
    """
    change-9dac8a16 (FR-01): (severity, entry) of every entry of a findings
    value that is not empty: a mapping by severity, in the order of SEVERITIES
    and then as written, or a list, whose entries name their own severity. A
    severity, or the findings value itself, that is no list is one entry; a
    count of zero (0, false) is none.
    """
    if isinstance(findings, dict):
        groups = [(s, findings.get(s)) for s in SEVERITIES]
        groups += [(str(k), v) for k, v in findings.items() if k not in SEVERITIES]
    else:
        groups = [("", findings)]
    out: list[tuple[str, Any]] = []
    for severity, value in groups:
        for entry in value if isinstance(value, list) else [value] if value else []:
            if _is_empty(entry):
                continue  # an empty template entry
            own = entry.get("severity") if isinstance(entry, dict) and not severity else None
            out.append((severity or _text_form(own or "").lower() or "unknown", entry))
    return out


def _one_line(text: str) -> str:
    """text on one line, without control characters and unpaired surrogates (change-9dac8a16, FR-01)."""
    return " ".join("".join(" " if c.isspace() else c for c in text
                            if c.isspace() or unicodedata.category(c) not in ("Cc", "Cs")).split())


def _with_ids(findings: list[dict]) -> list[dict]:
    """
    change-9dac8a16 (FR-01): one id per finding. Written on one line:
    whitespace runs become one blank, control characters (and unpaired
    surrogates, which no file can hold) are removed; an empty id becomes F-n.
    An id that an earlier finding has gets '#2', '#3' ... added.
    """
    used: set[str] = set()
    for n, finding in enumerate(findings, 1):
        base = fid = _one_line(finding["id"]) or f"F-{n}"
        count = 1
        while fid in used:
            count += 1
            fid = f"{base}#{count}"
        used.add(fid)
        finding["id"] = fid
    return findings


def t08_findings(record: dict, repeated: list[tuple[str, int]] = ()) -> list[dict]:
    """
    FR-06: the findings of a T08 record's findings block (ids as written, else F-n).
    change-9dac8a16 (FR-01): every entry that is not empty is listed. An
    entry that is no mapping is a finding with its text; a mapping without
    location and description has its other values as 'key: value' lines.
    change-ee853b77 (FR-03): repeated, the record's repeated keys
    (docs.repeated_keys), follow as one finding of severity unknown each.
    """
    out: list[dict] = []
    for severity, entry in _t08_entries(record.get("findings")):
        if not isinstance(entry, dict):
            entry = {"description": _text_form(entry)}
        location = str(entry.get("location") or "").strip()
        text = str(entry.get("description") or "").strip()
        if not location and not text:
            text = "\n".join(f"{k}: {_text_form(v)}" for k, v in entry.items() if not _is_empty(v))
        fid = entry.get("id")
        out.append({"id": "" if fid is None else str(fid), "severity": severity, "location": location, "type": "",
                    "text": text, "origin": str(entry.get("origin") or "unknown"),
                    "issue_ref": str(entry.get("issue_ref") or "")})
    for key, line in repeated:
        out.append({"id": "", "severity": "unknown", "location": NO_LOCATION, "type": "",
                    "text": REPEATED.format(key=_one_line(key)[:MAX_KEY_CHARS], line=line),
                    "origin": "unknown", "issue_ref": ""})
    return _with_ids(out)


def _autonomy(record: dict) -> str | None:
    """The autonomy recommendation text of a T08 record, when it has one (FR-11-07, read-only)."""
    info = record.get("audit_info") if isinstance(record.get("audit_info"), dict) else {}
    for source in (info, record):
        for key in ("autonomy_recommendation", "autonomy"):
            value = source.get(key)
            if isinstance(value, (str, int, float)) and str(value).strip():
                return str(value).strip()
            if isinstance(value, dict) and value:
                return yaml.safe_dump(value, sort_keys=False, allow_unicode=True).strip()
    return None


def _target(name: str, known: set[str] | None) -> str:
    for match in UUID8.findall(name):
        if known is None or match in known:
            return match
    return "project"


def _report(project_root: Path, path: Path, known: set[str] | None) -> dict | None:
    """The report view of path, or None when the file is not an audit report."""
    name = path.name
    closed = path.parent.name == CLOSED
    rel = path.relative_to(project_root).as_posix()
    engine = ENGINE_REPORT.match(name)
    try:
        data = path.read_bytes()
    except OSError:
        return None
    try:
        text, warnings = data.decode("utf-8"), []
    except UnicodeDecodeError:  # change-a0ffeb1d (FR-06): listed, but nothing can be recorded in it
        text, warnings = data.decode("utf-8", "replace"), [NOT_UTF8]
    if engine:
        findings = engine_findings(text)
        rid = f"audit-{engine['id']}{engine['n'] or ''}"
        view = {"id": rid, "format": "engine", "class": "ad-hoc", "auditor": None, "autonomy": None,
                "title": None}
    else:
        if INDEX_NAME.search(name):
            return None
        try:
            record = docs.first_yaml_block(path)
        except Exception:  # noqa: BLE001 - an unreadable document is not listed
            return None
        if not isinstance(record, dict) or not isinstance(record.get("audit_info"), dict):
            return None
        info = record["audit_info"]
        findings = t08_findings(record, docs.repeated_keys(text))
        cls = str(info.get("class") or "").strip().replace("_", "-") or None
        view = {"id": str(info.get("id") or path.stem), "format": "t08", "class": cls,
                "auditor": str(info.get("auditor") or "") or None, "autonomy": _autonomy(record),
                "title": str(info.get("title") or "") or None}
    dispositions = read_dispositions(text, view["format"] == "t08")
    for finding in findings:
        finding["disposition"] = dispositions.get(finding["id"])
    counts = {s: 0 for s in SEVERITIES}
    for finding in findings:
        counts[finding["severity"]] = counts.get(finding["severity"], 0) + 1
    view.update({"path": rel, "name": name, "target": _target(name, known),
                 "status": "closed" if closed else "open", "findings": findings, "counts": counts,
                 "open": [f["id"] for f in findings if not f["disposition"]],
                 "warnings": warnings + _warnings(text),  # change-6a18c2a1 (FR-02)
                 "index": _index_rel(project_root, path)})
    return view


def _index_name(name: str) -> str | None:
    engine = ENGINE_REPORT.match(name)
    if engine:
        return f"audit-{engine['id']}-index{engine['n'] or ''}.md"
    stem = name[:-3] if name.endswith(".md") else name
    return f"{stem}-index.md" if stem.startswith("audit-") else None


def _index_rel(project_root: Path, path: Path) -> str | None:
    name = _index_name(path.name)
    if not name:
        return None
    index = path.parent / name
    return index.relative_to(project_root).as_posix() if index.is_file() else None


def reports(project_root: str | Path, known: set[str] | None = None,
            resolve: Callable[[str], str | None] | None = None) -> list[dict]:
    """
    FR-06: every audit report of ai/workspace/audit/ and closed/, open first,
    newest name first. known: the work item UUIDs (a target is one of them,
    else project). resolve: session id -> work item UUID, for 'session:<id>'
    refs (the view shows the UUID once the session is linked).
    """
    root = Path(project_root).resolve()
    out = []
    for folder in (root / AUDIT_REL, root / AUDIT_REL / CLOSED):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md"), reverse=True):
            if path.is_file() and not path.is_symlink():
                view = _report(root, path, known)
                if view is not None:
                    out.append(view)
    for view in out:
        for finding in view["findings"]:
            d = finding["disposition"]
            if d and resolve and isinstance(d.get("ref"), str) and d["ref"].startswith("session:"):
                d["uuid"] = resolve(d["ref"][len("session:"):])
    return out


def report_path(project_root: str | Path, report: Any, open_only: bool = True) -> Path:
    """FR-06: the file of a report path from the browser; AuditError 400 or 404 (409 when closed and open_only)."""
    if not isinstance(report, str) or not report or len(report) > 300 or "\x00" in report:
        raise AuditError(400, "report: must be a report path", "report")
    root = Path(project_root).resolve()
    rel = Path(report)
    if rel.is_absolute() or ".." in rel.parts or rel.suffix != ".md":
        raise AuditError(400, "report: must be a report path below ai/workspace/audit/", "report")
    path = root / rel
    parent = path.parent
    base = root / AUDIT_REL
    if parent != base and parent != base / CLOSED:
        raise AuditError(400, "report: must be a report path below ai/workspace/audit/", "report")
    if not path.is_file() or path.is_symlink() or _report(root, path, None) is None:
        raise AuditError(404, f"report {report}: not found", "report")
    if open_only and parent != base:
        raise AuditError(409, f"report {report}: the audit is closed", "report")
    return path


def report(project_root: str | Path, rel: Any, known: set[str] | None = None,
           resolve: Callable[[str], str | None] | None = None) -> dict:
    """One report view (GET /api/audits/report?path=)."""
    path = report_path(project_root, rel, open_only=False)
    return next(r for r in reports(project_root, known, resolve)
                if r["path"] == path.relative_to(Path(project_root).resolve()).as_posix())


def check_recordable(view: dict) -> None:
    """change-a0ffeb1d (FR-06): AuditError 409 for a report that is not valid UTF-8; it is never rewritten."""
    if NOT_UTF8 in view["warnings"]:
        raise AuditError(409, f"report {view['path']}: {NOT_UTF8}", "report")


def finding_of(view: dict, finding: Any) -> dict:
    """
    The finding with this id: any id the report lists, of any length
    (change-9dac8a16, FR-01). AuditError 400 for a value that is no text or
    empty, 404 for an id that is not listed (400 as before when it holds
    whitespace or a control character).
    """
    known = finding if isinstance(finding, str) else ""
    for f in view["findings"]:
        if f["id"] == known:
            return f
    if not known or any(c.isspace() or unicodedata.category(c) == "Cc" for c in known):
        raise AuditError(400, "finding: must be a finding id such as F-1", "finding")
    raise AuditError(404, f"finding {finding[:80]}: not in {view['path']}", "finding")


def finding_text(view: dict, f: dict) -> str:
    """The finding as the planner reads it: report, id, severity, location, description."""
    return (f"Report: {view['path']}\nFinding: {f['id']}\nSeverity: {f['severity']}\n"
            f"Location: {f['location']}\nDescription: {f['text']}")


def check_ref(project_root: str | Path, audit_ref: Any) -> tuple[str, str]:
    """
    FR-04, FR-06: audit_ref '<report path> <finding id>' of an open report
    and an existing finding; returns (report path, finding id). AuditError.
    change-9dac8a16 (FR-01): the report path ends with '.md'; everything after
    it is the finding id, which may hold blanks.
    """
    found = AUDIT_REF.match(audit_ref) if isinstance(audit_ref, str) else None
    if found is None:
        raise AuditError(400, "audit_ref: must be '<report path> <finding id>'", "audit_ref")
    rel, fid = found["report"], " ".join(found["finding"].split())
    path = report_path(project_root, rel)
    view = _report(Path(project_root).resolve(), path, None)
    check_recordable(view)
    finding_of(view, fid)
    return rel, fid


def _reason(reason: Any, required: bool) -> str | None:
    if reason in (None, "") and not required:
        return None
    if not isinstance(reason, str) or not reason.strip():
        raise AuditError(400, "reason: required for no action", "reason")
    text = " ".join(reason.split())
    if len(text) > MAX_REASON_CHARS:
        raise AuditError(400, f"reason: at most {MAX_REASON_CHARS} characters", "reason")
    return text


# --- dispositions ---

def _render_block(entries: list[dict], ending: str) -> str:
    """The marker line and the fenced block directly after it (change-6a18c2a1 FR-02)."""
    body = yaml.safe_dump({"dispositions": entries}, sort_keys=False, allow_unicode=True,
                          default_flow_style=False, width=float("inf"))  # change-9dac8a16 (FR-01): no folded id
    lines = [DISPOSITIONS_MARKER, "```yaml"] + body.rstrip("\n").split("\n") + ["```"]
    return ending.join(lines) + ending


def _with_block(text: str, entries: list[dict], t08: bool) -> str:
    """
    text with the GUI's marker and dispositions block replaced (T08: in place,
    else after the record; engine: last). Other text, a block without the
    marker included, stays as it is (change-6a18c2a1 FR-02).
    """
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    block = _render_block(entries, ending)
    span = _dispositions_span(lines, t08)
    if span is not None and t08:
        return "".join(lines[:span[0]]) + block + "".join(lines[span[2] + 1:])
    if span is not None:
        lines = lines[:span[0]]
    if t08:
        fences = [f for f in _fences(lines) if f[2] == "yaml"]
        if fences:
            end = fences[0][1]
            return "".join(lines[:end + 1]) + ending + block + "".join(lines[end + 1:])
    head = "".join(lines).rstrip("\r\n")
    return (head + ending + ending if head else "") + block


def _entry(finding: str, action: str, reason: str | None, ref: str | None, day: datetime.date) -> dict:
    return {"id": finding, "action": action, "reason": reason, "ref": ref, "date": day.isoformat()}


def _check_action(action: Any) -> str:
    if action not in ACTIONS:
        raise AuditError(400, f"action: must be one of {', '.join(ACTIONS)}", "action")
    return action


def dispose_many_locked(project_root: str | Path, rel: str, items: list[tuple[str, str, str | None, str | None]],
                        day: datetime.date | None = None) -> dict:
    """
    FR-06: record the dispositions (finding, action, reason, ref) of one open
    report in one write; writer.LOCK must be held. A finding disposed again
    gets the new entry. Returns the report view.
    """
    root = Path(project_root).resolve()
    path = report_path(root, rel)
    view = _report(root, path, None)
    check_recordable(view)
    day = day or datetime.date.today()
    current = {f["id"]: f["disposition"] for f in view["findings"] if f["disposition"]}
    for finding, action, reason, ref in items:
        finding_of(view, finding)
        _check_action(action)
        reason = _reason(reason, action == "none")
        current[finding] = _entry(finding, action, reason, ref, day)
    order = [f["id"] for f in view["findings"]]
    entries = [{k: v for k, v in current[i].items() if k in ("id", "action", "reason", "ref", "date")}
               for i in order if i in current]
    text = _read(path)
    new = _with_block(text, entries, view["format"] == "t08")
    if new != text:
        write_atomic(path, new.encode("utf-8"))
    return _report(root, path, None)


def dispose_locked(project_root: str | Path, rel: str, finding: str, action: str, reason: str | None,
                   ref: str | None) -> dict:
    """One disposition (FR-06); writer.LOCK must be held."""
    return dispose_many_locked(project_root, rel, [(finding, action, reason, ref)])


def dispose(project_root: str | Path, rel: Any, finding: Any, action: Any, reason: Any = None,
            ref: str | None = None) -> dict:
    """POST /api/audits/dispose (FR-06): one disposition under writer.LOCK."""
    from services import writer  # local: writer imports the chat package lazily
    _check_action(action)
    with writer.LOCK:
        report_path(project_root, rel)
        return dispose_many_locked(project_root, rel, [(finding, action, reason, ref)])


def check_dispositions(project_root: str | Path, rel: Any, items: Any) -> tuple[str, list[dict], list[str]]:
    """
    FR-06 propose_dispositions: (report, items, problems). Every finding id
    must be in the open report, once; action issue, task (with item text) or
    none (with a reason).
    """
    from services import tasks as tasks_service
    problems: list[str] = []
    try:
        path = report_path(project_root, rel)
    except AuditError as e:
        return str(rel), [], [e.message]
    view = _report(Path(project_root).resolve(), path, None)
    try:
        check_recordable(view)
    except AuditError as e:
        return str(rel), [], [e.message]
    out: list[dict] = []
    if not isinstance(items, list) or not items:
        return str(rel), [], ["items: must be a non-empty list"]
    seen: set[str] = set()
    for n, raw in enumerate(items, 1):
        where = f"items[{n}]"
        if not isinstance(raw, dict):
            problems.append(f"{where}: must be a mapping")
            continue
        finding = raw.get("finding")
        try:
            finding_of(view, finding)
        except AuditError as e:
            problems.append(f"{where}: {e.message}")
            continue
        if finding in seen:
            problems.append(f"{where}: finding {finding} listed twice")
            continue
        seen.add(finding)
        action = raw.get("action")
        if action not in ACTIONS:
            problems.append(f"{where}: action must be one of {', '.join(ACTIONS)}")
            continue
        entry = {"finding": finding, "action": action}
        try:
            if action == "none":
                entry["reason"] = _reason(raw.get("reason"), True)
            elif raw.get("reason") not in (None, ""):
                entry["reason"] = _reason(raw.get("reason"), False)
            if action == "task":
                entry["item"] = tasks_service._check_text(raw.get("item"), "item", tasks_service.MAX_ITEM_CHARS)
        except (AuditError, tasks_service.TaskError) as e:
            problems.append(f"{where}: {e.message}")
            continue
        out.append(entry)
    return path.relative_to(Path(project_root).resolve()).as_posix(), out, problems


# --- close ---

def _tracked(project_root: Path, rel: str) -> bool:
    try:
        done = subprocess.run(["git", "ls-files", "--error-unmatch", "--", rel], cwd=project_root,
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def _move(project_root: Path, src: Path, dst: Path) -> None:
    rel = src.relative_to(project_root).as_posix()
    if _tracked(project_root, rel):
        done = subprocess.run(["git", "mv", "--", rel, dst.relative_to(project_root).as_posix()],
                              cwd=project_root, capture_output=True, text=True, timeout=30)
        if done.returncode != 0:
            raise AuditError(500, f"git mv {rel}: {done.stderr.strip() or 'failed'}")
    else:
        shutil.move(str(src), str(dst))


def close(project_root: str | Path, rel: Any) -> dict:
    """
    POST /api/audits/close (FR-06): 409 with the open finding ids unless every
    finding has a disposition; else the report and its index move to closed/
    (git mv when tracked, else a plain move), under writer.LOCK. Returns
    {path, index}. change-a0ffeb1d (FR-06): when a move fails, what was moved
    is moved back and AuditError 500 names the failure; the audit stays open.
    """
    from services import writer
    root = Path(project_root).resolve()
    with writer.LOCK:
        path = report_path(root, rel)
        view = _report(root, path, None)
        check_recordable(view)
        if view["open"]:
            raise AuditError(409, "findings without a disposition: " + ", ".join(view["open"]), "report")
        closed = root / AUDIT_REL / CLOSED
        moves = [path] + ([root / view["index"]] if view["index"] else [])
        for src in moves:
            if (closed / src.name).exists():
                raise AuditError(409, f"{AUDIT_REL}/{CLOSED}/{src.name} exists already", "report")
        closed.mkdir(parents=True, exist_ok=True)
        moved: list[Path] = []
        try:
            for src in moves:
                _move(root, src, closed / src.name)
                moved.append(src)
        except (AuditError, OSError, subprocess.SubprocessError) as e:
            text = f"the audit was not closed: {getattr(e, 'message', None) or e}"
            for src in moved:
                try:
                    _move(root, closed / src.name, src)
                except (AuditError, OSError, subprocess.SubprocessError) as back:
                    text += (f"; {src.name} stays in {AUDIT_REL}/{CLOSED}/: "
                             f"{getattr(back, 'message', None) or back}")
            raise AuditError(500, text, "report") from e
    return {"path": f"{AUDIT_REL}/{CLOSED}/{path.name}",
            "index": f"{AUDIT_REL}/{CLOSED}/{Path(view['index']).name}" if view["index"] else None}


# --- FR-07: ad-hoc audit start ---

INDEX_FILE = "audit-index.md"
TARGET_UUID = re.compile(r"^[0-9a-f]{8}$")
ITEM_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]{0,199}$")


def check_target(target: Any) -> str:
    """'project' or a work item UUID; AuditError 400 otherwise."""
    if target == "project" or (isinstance(target, str) and TARGET_UUID.match(target)):
        return target
    raise AuditError(400, "target: must be 'project' or a work item UUID", "target")


def deliverables(project_root: str | Path, item: dict | None) -> list[str]:
    """The deliverable.files paths of the work item's prompt documents (project-relative)."""
    import scope  # ai/core/src
    out: list[str] = []
    root = Path(project_root).resolve()
    for doc in (item or {}).get("documents", []):
        path = Path(doc.get("path") or "")
        path = path if path.is_absolute() else root / path
        try:
            found = scope.extract_deliverable_paths(_read(path))
        except (OSError, UnicodeDecodeError):
            continue
        for p in found or []:
            if p not in out:
                out.append(p)
    return out


def readable(project_root: str | Path) -> list[str]:
    """webui.readable_paths of ai/config.yaml, as the Logs service validates them."""
    from chat import binding
    from services import logs
    config = binding.read_config(project_root)
    webui = config.get("webui") if isinstance(config.get("webui"), dict) else {}
    return logs.readable_roots(webui, project_root)[0]  # change-a0ffeb1d (FR-01): no linked path


def _below(rel: str, roots: list[str]) -> bool:
    return any(rel == r or rel.startswith(r.rstrip("/") + "/") for r in roots)


def _index_item(project_root: Path, raw: Any, readable_roots: list[str], files: list[str]) -> str:
    """One audit index item 'path' or 'path::name'; ValueError with the reason."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("must be 'path' or 'path::name'")
    text = raw.strip()
    if "\n" in text or "\r" in text or "\x00" in text or len(text) > 400:
        raise ValueError("must be a single line of at most 400 characters")
    rel, _, name = text.partition("::")
    rel, name = rel.strip(), name.strip()
    if _ and not ITEM_NAME.match(name):
        raise ValueError("the name after '::' must be a class or function name")
    if not rel or rel.startswith("-"):
        raise ValueError("the path must not be empty or start with '-'")
    parts = re.split(r"[\\/]", rel)
    if Path(rel).is_absolute() or ".." in parts or rel.startswith("~"):
        raise ValueError("the path must be project-relative without '..'")
    path = (project_root / rel).resolve()
    if project_root != path and project_root not in path.parents:
        raise ValueError("the path lies outside the project")
    if not path.exists():
        raise ValueError("the path does not exist")
    norm = path.relative_to(project_root).as_posix()
    if not (_below(norm, readable_roots) or norm in files or _below(norm, files)):
        raise ValueError("the path is neither below webui.readable_paths nor a deliverable of the target")
    return f"{norm}::{name}" if name else norm


def check_index(project_root: str | Path, manifest: Any, target: Any, items: Any,
                model: Any = None) -> tuple[str, list[str], str | None, list[str]]:
    """
    FR-07 propose_audit_index: (target, items, model, problems). target
    'project' or a known work item; 1 to 200 items, each 'path' or
    'path::name', project-relative, existing, inside the project, below
    webui.readable_paths or a deliverable of the target; no '..', no leading
    '-'. model: an optional model name.
    """
    from services import items as items_service
    root = Path(project_root).resolve()
    problems: list[str] = []
    try:
        target = check_target(target)
    except AuditError as e:
        return str(target), [], None, [e.message]
    item = None
    if target != "project":
        item = items_service.find(items_service.items(root, manifest), target)
        if item is None:
            problems.append(f"target: work item {target} not found")
    if model in (None, ""):
        model = None
    elif not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}", model):
        problems.append("model: not a model name")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_INDEX_ITEMS:
        problems.append(f"items: must be a list of 1 to {MAX_INDEX_ITEMS} entries")
        return target, [], model, problems
    roots = readable(root)
    files = deliverables(root, item)
    out: list[str] = []
    for n, raw in enumerate(items, 1):
        try:
            entry = _index_item(root, raw, roots, files)
        except ValueError as e:
            problems.append(f"items[{n}] {str(raw)[:80]!r}: {e}")
            continue
        if entry not in out:
            out.append(entry)
    return target, out, model, problems


def state_dir(project_root: str | Path) -> Path:
    import paths  # ai/core/src
    root = Path(project_root).resolve()
    return root / paths.state_dir_rel(root / "ai" / "config.yaml")


def start_refusal(project_root: str | Path, manifest: Any, target: str) -> str | None:
    """
    FR-07: why an audit of target cannot start now (engine running, a test run
    of the GUI in progress (change-a0ffeb1d, FR-02), paused item, an audit
    index left), or None.
    """
    import engine_control
    from services import tasks as tasks_service
    from services import tests as tests_service
    folder = state_dir(project_root)
    if engine_control.live_run(folder, engine_control.pid_alive) is not None:  # change-a0ffeb1d (FR-02)
        return "the engine is running; stop it or wait for the run to end"
    if tests_service.run_in_progress(project_root):  # change-a0ffeb1d (FR-02)
        return "a test run is in progress"
    if target != "project":
        paused = tasks_service.paused(project_root, target, manifest)
        if paused is not None:
            return f"paused: {paused}"
    if (folder / INDEX_FILE).exists():
        return f"{INDEX_FILE} exists in the state folder (an earlier audit was not reset)"
    return None


def write_start_files(project_root: str | Path, target: str, items: list[str]) -> tuple[Path, Path]:
    """
    FR-07: <state_dir>/audit-index.md and <state_dir>/audit-<id>-task.md (id:
    the target UUID, or a new 8-hex id for the project); writer.LOCK must be
    held. Returns (index, task).
    """
    from services import writer
    root = Path(project_root).resolve()
    folder = state_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    audit_id = target if target != "project" else writer.choose_uuid(root)
    index = folder / INDEX_FILE
    task = folder / f"audit-{audit_id}-task.md"
    write_atomic(index, ("# Audit index\n\n" + "".join(f"- [ ] {i}\n" for i in items)).encode("utf-8"))
    write_atomic(task, (f"# Audit task {audit_id}\n\n"
                        f"Audit target: {target}\n\n"
                        f"Items: {INDEX_FILE} in the state folder\n\n"
                        "Criteria: as the audit recipe states\n\n"
                        f"Project root: {root}\n").encode("utf-8"))
    return index, task


def default_model(project_root: str | Path) -> str | None:
    """FR-07: the auditor's default model, the reviewer role's model of ai/config.yaml (None without one)."""
    from chat import binding
    roles = binding.engine_roles(binding.read_config(project_root))
    return roles["reviewer"][1] if "reviewer" in roles else None


def index_request(project_root: str | Path, manifest: Any, target: str, model: str | None) -> str:
    """FR-07: the message that asks the planner for the audit index of target."""
    from services import items as items_service
    root = Path(project_root).resolve()
    text = INDEX_TEXT.format(target="the project" if target == "project" else f"work item {target}")
    if target != "project":
        item = items_service.find(items_service.items(root, manifest), target)
        listed, label = deliverables(root, item), f"Deliverables of {target}"
        if not listed:
            listed, label = readable(root), "Readable paths"
    else:
        listed, label = readable(root), "Readable paths"
    text += f"\n\nTarget: {target}\n{label}:\n" + ("".join(f"- {p}\n" for p in listed) or "- (none)\n")
    if model:
        text += f"Auditor model: {model} (pass it as model)\n"
    return text.rstrip("\n")
