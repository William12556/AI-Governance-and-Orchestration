"""
Planner sessions of completed work items as committed Markdown
(design-7d400678 §7.11, §9.1; requirements FR-13; change-3da86f31 FR-05).

write() renders one session to ai/workspace/trace/session-<uuid>.md; a further
session of the same work item gets session-<uuid>.2.md, .3.md and so on. A
file whose header names the same session id and the same created time is
replaced: it is an earlier rendering that was interrupted. The names match
neither pattern of linter.py, so no checker reads the quoted text. Neither
write() nor uuid_of() follows a symbolic link: not of the trace folder, a
folder above it or a file in it (change-9dac8a16, FR-03).

What is written: the visible events (sessions.visible_events) with time and
speaker. Messages with their content and tool calls, proposals and reviews
with their outcome (proposals.annotate, reviews.annotate), errors with their
text. Left out: reasoning, tool results, statistics, deleted messages and
settings events. An event of an unknown type is one line with type and time.

Every quoted text stands in a fenced block whose fence is longer than the
longest run of backticks in it; every other text from the session is one
escaped line (_plain, _code). The document's structure is therefore the
renderer's alone, and the header can be read back (header).

change-9dac8a16 (FR-05; audit-3da86f31 F-03): the file is committed, so the
keys of the configured providers are replaced in every text of the session
before it is rendered (redact). Other secrets typed into the chat are kept.

The caller (SessionStore.render) holds the store's lock and removes the
session only after write() returned: write() reads the file back and raises
TraceError when it is not what was rendered.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import datetime
import json
import os
import re
from pathlib import Path
from typing import Any, Iterable

import yaml

from atomic import write_atomic
from chat import proposals, reviews
from plainfiles import LINKED, open_below, plain_folder  # change-9dac8a16 (FR-03)
from providers import REDACTED  # change-9dac8a16 (FR-05)
from services import writer

TRACE_REL = "ai/workspace/trace"
CONVERSATION = "## 2.0 Conversation"
RETURN = ["[Return to Table of Contents](#table-of-contents)", "", "---", ""]
LEFT_OUT = ("Left out: the planner's reasoning, the results of tool calls, statistics, deleted messages "
            "and changes of the session's settings.")
OPERATOR, PLANNER = "Operator", "Planner"
FILE_NAME = re.compile(r"^session-([0-9a-f]{8})(?:\.([0-9]+))?\.md\Z")
_SPECIAL = re.compile(r"([\\`*_\[\]<>|#~&!])")
_ROW = re.compile(r"^\| (Session|Work item|Created) \| (.*) \|\Z")
MIN_KEY_CHARS = 8  # change-9dac8a16 (FR-05): a shorter key, such as 'local', is no secret and stays
# ids, times and the words that decide how an event is rendered: not touched by redact()
_KEPT = frozenset({"id", "uuid", "time", "created", "last_use", "type", "role", "kind", "state"})
FOLDED = ("decision", "assessment", "approval", "supersede")  # shown with their proposal or review


class TraceError(Exception):
    """The session could not be rendered; it is kept."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


# --- keys (change-9dac8a16, FR-05) ---

def redact(events: list[dict], keys: Iterable[str]) -> list[dict]:
    """
    The events (or index entries) with every key of at least MIN_KEY_CHARS
    characters replaced by REDACTED in every text value, longer keys first,
    also as JSON writes it. A JSON text (the arguments of a tool call) is read
    as well, so a key written with other escapes is found too.
    """
    forms: list[str] = []
    for key in sorted((k for k in set(keys) if len(k) >= MIN_KEY_CHARS), key=lambda k: (-len(k), k)):
        forms += dict.fromkeys([json.dumps(key)[1:-1], json.dumps(key, ensure_ascii=False)[1:-1], key])

    def text(value: str) -> str:
        for form in forms:
            value = value.replace(form, REDACTED)
        return value

    def walk(value: Any, names: bool = False) -> Any:
        if isinstance(value, str):
            return text(value)
        if isinstance(value, dict):
            return {text(k) if names and isinstance(k, str) else k:
                    arguments(v) if k == "arguments" and isinstance(v, str) else walk(v, names)
                    for k, v in value.items()}
        return [walk(v, names) for v in value] if isinstance(value, list) else value

    def arguments(value: str) -> str:
        value = text(value)
        try:
            data = json.loads(value)
            clean = walk(data, names=True)
        except (ValueError, RecursionError):
            return value
        return value if clean == data else json.dumps(clean, ensure_ascii=False)

    def record(value: dict) -> dict:
        return {k: v if k in _KEPT else record(v) if k in ("proposal", "review") and isinstance(v, dict) else walk(v)
                for k, v in value.items()}

    return [record(e) for e in events] if forms else events


# --- text ---

def _clean(value: Any) -> str:
    """value as text with \\n line ends and no unpaired surrogate (U+FFFD instead)."""
    text = value if isinstance(value, str) else "" if value is None else str(value)
    text = text.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _plain(value: Any) -> str:
    """One line in which no character has a Markdown meaning; '—' for nothing."""
    return _SPECIAL.sub(r"\\\1", " ".join(_clean(value).split())) or "—"


def _code(value: Any) -> str:
    """One line as inline code; backticks become apostrophes."""
    return f"`{' '.join(_clean(value).split()).replace('`', chr(39)) or '—'}`"


def _fenced(value: Any, info: str = "text") -> list[str]:
    """value in a fenced block whose fence no line of it can close."""
    text = _clean(value)
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return [f"{fence}{info}", *text.rstrip("\n").split("\n"), fence, ""]


def _yaml(value: Any) -> str:
    try:
        return yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100)
    except yaml.YAMLError:
        return json.dumps(value, ensure_ascii=False, indent=2, default=str)


# --- events ---

def _message(e: dict) -> list[str]:
    out: list[str] = []
    if e.get("content"):
        out += _fenced(e["content"])
    for call in e.get("tool_calls") or []:
        call = call if isinstance(call, dict) else {}
        out += [f"Tool call: {_code(call.get('name'))}", ""]
        arguments = call.get("arguments")
        text = arguments if isinstance(arguments, str) else json.dumps(arguments, ensure_ascii=False, default=str)
        out += _fenced(text)
    return out or ["(no text)", ""]


def _target(p: dict) -> str:
    kind = p.get("kind") or "document"
    if kind == "document":
        return f"{p.get('doc')} ({p.get('op')}) of {p.get('uuid') or 'a new work item'}"
    if kind == proposals.TASK_KIND:
        return "ai/task.md"
    if kind == proposals.DISPOSITIONS_KIND:
        return str(p.get("report"))
    if kind == proposals.AUDIT_INDEX_KIND:
        return str(p.get("target"))
    return "git"


def _proposal(e: dict) -> list[str]:
    p, d = e["proposal"], e.get("decision") or {}
    out = [f"Proposal: {_plain(p.get('kind') or 'document')}, {_plain(_target(p))}", ""]
    if p.get("summary"):
        out += ["Summary:", "", *_fenced(p["summary"])]
    shown = {k: p[k] for k in ("fields", "groups", "paths", "message") if p.get(k)}
    if shown:
        out += ["Proposed:", "", *_fenced(_yaml(shown), "yaml")]
    line = f"Outcome: {_plain(p.get('state'))}"
    if d.get("hash"):
        line += f", commit {_code(d['hash'])}"
    if d.get("path"):
        line += f", {_code(d['path'])}"
    out += [line, ""]
    if d.get("reason"):
        out += ["Reason:", "", *_fenced(d["reason"])]
    return out


def _review(e: dict) -> list[str]:
    r = e["review"]
    out = [f"Review: stage {_plain(r.get('stage'))} of {_plain(r.get('uuid'))}", ""]
    a, p, s = e.get("assessment"), e.get("approval"), e.get("superseded")
    if a:
        out += [f"Assessment: {_plain(a.get('recommendation'))}", "", *_fenced(a.get("assessment"))]
    if p:
        out += [f"Approval: {_plain(p.get('state'))}", "", *_fenced(p.get("message"))]
    if s:
        out += ["Superseded:", "", *_fenced(s.get("reason"))]
    return out


def _event(e: dict) -> tuple[str | None, list[str]] | None:
    """(speaker, lines) of a visible event; speaker None: one line of an unknown type; None: left out."""
    kind = e.get("type")
    if kind in FOLDED:
        return None
    if kind == "message" and e.get("role") == "tool":
        return None
    if kind == "message" and e.get("role") in ("user", "assistant"):
        return (OPERATOR if e["role"] == "user" else PLANNER), _message(e)
    if kind == "error":
        return PLANNER, ["Error:", "", *_fenced(e.get("text"))]
    if kind == "proposal" and isinstance(e.get("proposal"), dict):
        by_operator = proposals.origin_of(e["proposal"]) == "operator"
        return (OPERATOR if by_operator else PLANNER), _proposal(e)
    if kind == "review" and isinstance(e.get("review"), dict):
        return OPERATOR, _review(e)
    return None, [f"Event of type {_code(kind)}, {_plain(e.get('time'))}", ""]


# --- document ---

def render(entry: dict, events: list[dict], day: datetime.date, footer: str, skipped: int = 0) -> str:
    """
    The document of one session: entry (index entry), its visible events, the
    rendering day and the footer line. skipped: unreadable lines of the
    session file, named in the document.
    """
    model = entry.get("model") if isinstance(entry.get("model"), dict) else None
    rows = [("Session", entry["id"]), ("Work item", entry["uuid"]), ("Title", entry.get("title")),
            ("Created", entry.get("created")), ("Last use", entry.get("last_use")),
            ("Profile", entry.get("profile")),
            ("Model", f"{model.get('provider')}/{model.get('model')}" if model else None),
            ("Messages", entry.get("messages")), ("Rendered on", day.isoformat())]
    out = [f"# Planner session {_plain(entry.get('title'))}", "", writer.created_line(day), "", "---", "",
           "## Table of Contents", "", "- [1.0 Session](#10-session)", "- [2.0 Conversation](#20-conversation)",
           "- [Version History](#version-history)", "", "---", "",
           "## 1.0 Session", "", "| Property | Value |", "|---|---|",
           *(f"| {name} | {_plain(value)} |" for name, value in rows), "", LEFT_OUT, ""]
    if skipped:
        out += [f"Unreadable lines of the session file (an interrupted write), not rendered: {skipped}.", ""]
    out += [*RETURN, CONVERSATION, ""]
    number = 0
    for e in reviews.annotate(proposals.annotate(events)):
        found = _event(e)
        if found is None:
            continue
        speaker, lines = found
        if speaker is not None:
            number += 1
            out += [f"### 2.{number} {speaker}, {_plain(e.get('time'))}", ""]
        out += lines
    out += [*RETURN, "## Version History", "", "| Version | Date | Description |", "|---|---|---|",
            f"| 1.0 | {day.isoformat()} | Rendered by the web GUI from {_plain(entry['id'])} |", "", "---", "",
            footer]
    return "\n".join(out) + "\n"


def footer_of(manifest: Any) -> str:
    """The footer of the governance model's templates (writer.footer)."""
    spec = next((s for s in manifest.documents.values() if getattr(s, "template", None)), None)
    if spec is None:
        raise TraceError("the governance model has no document template with a footer")
    try:
        return writer.footer(spec.template)
    except (OSError, UnicodeDecodeError) as e:
        raise TraceError(f"{spec.template}: {e}") from e
    except writer.WriteError as e:
        raise TraceError(e.message) from e


# --- files ---

def header(project_root: str | Path, path: Path) -> dict[str, str]:
    """The Session, Work item and Created cells of a rendered file, as written; {} when it is not one."""
    out: dict[str, str] = {}
    try:
        with os.fdopen(open_below(project_root, path), encoding="utf-8") as f:  # change-9dac8a16 (FR-03)
            for line in f:
                line = line.rstrip("\n")
                if line == CONVERSATION:
                    break
                m = _ROW.match(line)
                if m:
                    out.setdefault(m[1], m[2])
    except (OSError, UnicodeDecodeError):
        return {}
    return out


def _files(project_root: str | Path) -> list[Path]:
    """
    The rendered files of the trace folder, in the order of their names' uuid
    and number; none through a link (change-9dac8a16, FR-03).
    """
    folder = plain_folder(project_root, TRACE_REL)[0]
    if folder is None or not folder.is_dir():
        return []
    found = [(m[1], int(m[2] or 1), f) for f in folder.iterdir()
             if (m := FILE_NAME.match(f.name)) and f.is_file() and not f.is_symlink()]
    return [f for _, _, f in sorted(found, key=lambda x: x[:2])]


def uuid_of(project_root: str | Path, session_id: str) -> str | None:
    """The work item of a rendered session, from the headers of trace/session-*.md; None when there is none."""
    for path in _files(project_root):
        found = header(project_root, path)
        if session_id and found.get("Session") == session_id and FILE_NAME.match(path.name)[1] == found.get("Work item"):
            return found["Work item"]
    return None


def _path_for(project_root: str | Path, entry: dict) -> Path:
    """The file of an interrupted rendering of the same session, else the first free name."""
    uuid = entry["uuid"]
    same = {"Session": entry["id"], "Work item": uuid, "Created": _plain(entry.get("created"))}
    for path in _files(project_root):
        if FILE_NAME.match(path.name)[1] == uuid and header(project_root, path) == same:
            return path
    folder, number = Path(project_root) / TRACE_REL, 1
    while True:
        path = folder / (f"session-{uuid}.md" if number == 1 else f"session-{uuid}.{number}.md")
        if not path.exists() and not path.is_symlink():
            return path
        number += 1


def write(project_root: str | Path, manifest: Any, entry: dict, events: list[dict], skipped: int = 0,
          day: datetime.date | None = None, keys: Iterable[str] = ()) -> str:
    """
    Render the session, write it with write_atomic, read it back and compare.
    Returns the project-relative path; TraceError when any step fails.
    keys: replaced in every text (redact; change-9dac8a16, FR-05).
    """
    if plain_folder(project_root, TRACE_REL)[0] is None:  # change-9dac8a16 (FR-03; audit-3da86f31 O-02)
        raise TraceError(f"{TRACE_REL} {LINKED}; the session is kept")
    project_root = Path(os.path.abspath(project_root))
    footer = footer_of(manifest)
    try:
        entry, *events = redact([entry, *events], keys)
        text = render(entry, events, day or datetime.date.today(), footer, skipped)
    except Exception as e:  # noqa: BLE001 - an event of an unexpected shape keeps the session
        raise TraceError(f"the session could not be rendered ({type(e).__name__}: {e}); it is kept") from e
    path = _path_for(project_root, entry)
    rel = path.relative_to(project_root).as_posix()
    data = text.encode("utf-8")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, data)
        with os.fdopen(open_below(project_root, path), "rb") as f:
            written = f.read()
    except OSError as e:
        raise TraceError(f"{rel} could not be written: {e.strerror or e}; the session is kept") from e
    if written != data:
        raise TraceError(f"{rel} differs from the rendered text after writing; the session is kept")
    return rel
