"""
Chat sessions (design-7d400678 §9.1; requirements FR-03-03, FR-03-12, NFR-05;
change-e534ddb0).

Sessions live in <project>/ai/chat/sessions/, created on first write:

    <id>.jsonl   one JSON event per line, appended and flushed with os.fsync,
                 never rewritten
    index.json   {"sessions": [entry, ...]}, replaced with atomic.write_atomic

Ids: 'project' (always listed, created on first use), 'item-<uuid>' (one per
work item) and 'new-<8 hex>'. An entry holds id, kind (project, item, new),
uuid, title, profile, model ({provider, model}), created, last_use and
messages (the count of user and assistant messages).

Events:
    {type: message, role: user|assistant|tool, content, reasoning, tool_calls,
     tool_call_id, name, stats, model, profile, time}
    {type: error, text, time}

change-b6ea5352: an entry may hold custom {prompt, sampling} (Custom
Parameters, FR-03) and max_rounds (the session's tool round limit). A new
session is titled 'New session <YYYY-MM-DD HH:MM>' and, when its first user
message is stored, the first non-empty line of that message (FR-09).

Reading skips a line that is not valid JSON (a truncated last line after a
crash) and reports it once in the session's warnings. An index that is
missing or invalid is rebuilt from the session files.

change-fba779c0 (work item 2b2b, design §8.2 and §9.1 v1.7):

    ids          a new message or error event gets id 'e-<8 hex>' when
                 appended; an event read without an id (written before this
                 change) takes 'l<n>', n its line number in the file
                 (1-based, every line counted); a repeated id also takes
                 'l<n>', so ids are unique in a session
    {type: delete, ids: [<id>, ...], time}
                 hides the named events; visible() leaves out delete and
                 settings events and the hidden events; the entry's message
                 count is that of the visible events
    {type: settings, <key>: <value>, time}
                 custom, max_rounds (update()), profile (replace_profile())
                 and title (the first user message of a new session); null
                 means removed. rebuild_index applies them in file order.

Settings events do not change last use; delete events do. No session file
is rewritten, truncated or renamed (NFR-05).

change-22173e83 (work item 2c1, design §8.4, §9.1):

    {type: proposal, id, proposal: {id: p-<8 hex>, kind: document, op, uuid,
     doc, fields, groups, summary, state: pending}, time}
    {type: decision, id, proposal: <p-id>, state, reason, path, warnings, time}
                 appended by chat/proposals.py; not counted as messages
    {type: settings, uuid, time}
                 links a session to the work item its first accepted
                 document created (FR-08); the entry's uuid is set from it,
                 also when the index is rebuilt

change-b93e1a9b (FR-07): {type: settings, model?, profile?, time} records
the model and profile of a regenerate that differ from the entry's;
rebuild_index applies model as it applies profile. (FR-04) only a new
session is linked to a new work item.

change-d94195f2 (operator request R-07, design §9.1 v1.19):

    {type: settings, archived: true | null, time}
                 archives (true) or restores (null) a session (FR-01);
                 list() leaves out archived entries, list(archived=True)
                 gives only them; the file is kept
    remove(id)   deletes <id>.jsonl and the index entry of an archived
                 session (FR-02): the one exception to NFR-05

change-6a18c2a1 (FR-05; audit-af917615 F-06):

    {type: settings, audit_request: {target, model} | null, time}
                 the operator's ad-hoc audit start in this session (model
                 null: the reviewer role's model), until its audit index is
                 accepted; kept by an index rebuild

change-3a3db5d6 (FR-01):

    {type: summary, text, time}
                 a project summary computed by the GUI, in the Project
                 session; no message, so it counts as none

change-dc05ba17 (FR-02; audit-d94195f2 O-02): ID_PATTERN and UUID_PATTERN end
with \\Z instead of $, so an id with a trailing newline is not valid.

change-3da86f31 (FR-05): render_out() removes a session whose content was
rendered to the trace: under the lock, only after the given work returned.

change-41d4378e (FR-01): start_new_project() turns the Project session into
an archived session of kind new: project.jsonl is renamed to
new-<8 hex>.jsonl and gets one more line,

    {type: settings, title: 'Project <YYYY-MM-DD HH:MM>', archived: true, time}

No earlier line changes. This rename is the one exception to 'No session file
is rewritten, truncated or renamed' (NFR-05).

change-c174aa0a (FR-04): an assistant message event has the optional key

    native: [<content chunk>, ...]

the original content of a reply that came as a list of chunks, beside its
content and reasoning (text). It is sent back to the same provider and model
only (context.to_openai); events without it are sent as text.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import secrets
import threading
from pathlib import Path
from typing import Any, Callable

from atomic import write_atomic

SESSIONS_REL = Path("ai") / "chat" / "sessions"
INDEX = "index.json"
PROJECT = "project"
# change-dc05ba17 (FR-02): \Z, not $, so a trailing newline does not match
ID_PATTERN = re.compile(r"^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})\Z")
UUID_PATTERN = re.compile(r"^[0-9a-f]{8}\Z")
TITLES = {"project": "Project", "new": "New session"}
COUNTED_ROLES = ("user", "assistant")
TITLE_CHARS = 60  # change-b6ea5352 (FR-09)
EVENT_ID_TYPES = ("message", "error")      # change-fba779c0 (FR-01): events that get an id
HIDDEN_TYPES = ("delete", "settings")      # change-fba779c0 (FR-02): never shown or sent
# change-fba779c0 (FR-06): recorded by update(); uuid: change-22173e83; model and profile:
# change-b93e1a9b (FR-07, a regenerate with another model or profile); archived:
# change-d94195f2 (FR-01, archive and restore); audit_request: change-6a18c2a1
# (FR-05, the operator's ad-hoc audit start)
SETTING_KEYS = ("custom", "max_rounds", "uuid", "model", "profile", "archived", "audit_request")


def new_title() -> str:
    """'New session <YYYY-MM-DD HH:MM>' in local time (change-b6ea5352, FR-09)."""
    return f"{TITLES['new']} {datetime.datetime.now():%Y-%m-%d %H:%M}"


def title_from_message(content: str) -> str | None:
    """The first non-empty line, at most TITLE_CHARS characters with '…' when cut (change-b6ea5352, FR-09)."""
    line = next((ln.strip() for ln in (content or "").splitlines() if ln.strip()), None)
    if line is None:
        return None
    return line if len(line) <= TITLE_CHARS else line[:TITLE_CHARS - 1] + "…"


def now_iso() -> str:
    """Local time with offset, to the second."""
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def kind_of(session_id: str) -> str:
    return session_id.split("-", 1)[0]


def item_id(uuid: str) -> str:
    return f"item-{uuid}"


def new_id() -> str:
    return f"new-{secrets.token_hex(4)}"


def valid_id(session_id: str) -> bool:
    return isinstance(session_id, str) and bool(ID_PATTERN.match(session_id))


def _counts(event: dict) -> bool:
    return event.get("type") == "message" and event.get("role") in COUNTED_ROLES


def new_event_id() -> str:
    """'e-<8 hex>' for a new message or error event (change-fba779c0, FR-01)."""
    return f"e-{secrets.token_hex(4)}"


def visible_events(events: list[dict]) -> list[dict]:
    """
    events without delete and settings events and without the events a
    delete event names (change-fba779c0, FR-02). events carry their ids
    (read_events).
    """
    hidden: set[str] = set()
    for e in events:
        if e.get("type") == "delete" and isinstance(e.get("ids"), list):
            hidden.update(i for i in e["ids"] if isinstance(i, str))
    return [e for e in events if e.get("type") not in HIDDEN_TYPES and e.get("id") not in hidden]


def message_count(events: list[dict]) -> int:
    """The user and assistant messages among the visible events (change-fba779c0, FR-02)."""
    return sum(1 for e in visible_events(events) if _counts(e))


def _title_from_created(created: str | None) -> str:
    """'New session <YYYY-MM-DD HH:MM>' of a created time (change-fba779c0, FR-06)."""
    try:
        return f"{TITLES['new']} {datetime.datetime.fromisoformat(created or ''):%Y-%m-%d %H:%M}"
    except ValueError:
        return TITLES["new"]


class SessionStore:
    """The sessions of one project. Thread-safe: services run in threads."""

    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root)
        self.folder = self.project_root / SESSIONS_REL
        self._lock = threading.RLock()

    # --- files ---

    def path(self, session_id: str) -> Path:
        if not valid_id(session_id):
            raise ValueError(f"invalid session id: {session_id!r}")
        return self.folder / f"{session_id}.jsonl"

    def read_events(self, session_id: str) -> tuple[list[dict], list[str]]:
        """
        (events in file order, warnings). A line that does not parse is skipped
        once. Every event has an id: its own, or 'l<line number>' when it has
        none or repeats an earlier one (change-fba779c0, FR-01).
        """
        path = self.path(session_id)
        events: list[dict] = []
        warnings: list[str] = []
        seen: set[str] = set()
        try:
            raw = path.read_bytes()
        except FileNotFoundError:
            return events, warnings
        for number, line in enumerate(raw.split(b"\n"), start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                warnings.append(f"{path.name}: line {number} is not valid JSON and was skipped "
                                f"(an interrupted write)")
                continue
            if isinstance(event, dict):
                eid = event.get("id")
                if not isinstance(eid, str) or not eid or eid in seen:
                    event["id"] = eid = f"l{number}"
                seen.add(eid)
                events.append(event)
            else:
                warnings.append(f"{path.name}: line {number} is not an event and was skipped")
        return events, warnings

    def _append_line(self, session_id: str, event: dict) -> None:
        path = self.path(session_id)
        self.folder.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n"
        with open(path, "ab") as f:
            # a truncated last line (crash) gets its line end, so this event stays readable
            if f.tell() > 0:
                with open(path, "rb") as r:
                    r.seek(-1, os.SEEK_END)
                    if r.read(1) != b"\n":
                        line = b"\n" + line
            f.write(line)
            f.flush()
            os.fsync(f.fileno())

    # --- index ---

    def _read_index(self) -> list[dict] | None:
        try:
            data = json.loads((self.folder / INDEX).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        entries = data.get("sessions") if isinstance(data, dict) else None
        if not isinstance(entries, list):
            return None
        for e in entries:
            if not isinstance(e, dict) or not valid_id(e.get("id")):
                return None
        return entries

    def visible(self, session_id: str) -> tuple[list[dict], list[str]]:
        """(visible events with their ids, warnings) (change-fba779c0, FR-02)."""
        events, warnings = self.read_events(session_id)
        return visible_events(events), warnings

    def _write_index(self, entries: list[dict]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        write_atomic(self.folder / INDEX,
                     json.dumps({"sessions": entries}, ensure_ascii=False, indent=1) + "\n")

    def rebuild_index(self) -> list[dict]:
        """Entries recomputed from the session files; written to index.json."""
        entries = []
        if self.folder.is_dir():
            for path in sorted(self.folder.glob("*.jsonl")):
                session_id = path.stem
                if not valid_id(session_id):
                    continue
                events, _ = self.read_events(session_id)
                entries.append(self._entry_from_events(session_id, events, path))
        if entries:
            self._write_index(entries)
        return entries

    def _entry_from_events(self, session_id: str, events: list[dict], path: Path) -> dict:
        kind = kind_of(session_id)
        uuid = session_id[len("item-"):] if kind == "item" else None
        times = [e["time"] for e in events if isinstance(e.get("time"), str)]
        # change-fba779c0 (FR-06): settings events do not count as use
        used = [e["time"] for e in events
                if isinstance(e.get("time"), str) and e.get("type") != "settings"]
        if times:
            created = times[0]
            last_use = used[-1] if used else created
        else:
            stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime).astimezone()
            created = last_use = stamp.isoformat(timespec="seconds")
        # change-fba779c0 (FR-06): user messages and settings events, in file order
        state: dict = {"profile": None, "model": None}
        title = None
        for e in events:
            if e.get("type") == "message" and e.get("role") == "user":
                for key in ("model", "profile"):
                    if e.get(key) is not None:
                        state[key] = e[key]
            elif e.get("type") == "settings":
                for key, value in e.items():
                    if key in ("type", "time", "id"):
                        continue
                    if key == "title":
                        title = value if isinstance(value, str) and value else title
                    elif value is None:
                        state.pop(key, None)
                    else:
                        state[key] = value
        if kind == "item":
            title = uuid
        elif kind == "new":
            title = title or _title_from_created(created)
        else:
            title = TITLES.get(kind, session_id)
        entry = {"id": session_id, "kind": kind, "uuid": uuid, "title": title,
                 "profile": state.pop("profile", None), "model": state.pop("model", None),
                 "created": created, "last_use": last_use, "messages": message_count(events)}
        entry.update(state)
        return entry

    def entries(self) -> list[dict]:
        """The index entries; the index is rebuilt when missing or invalid."""
        with self._lock:
            entries = self._read_index()
            if entries is None:
                entries = self.rebuild_index()
            return entries

    def get(self, session_id: str) -> dict | None:
        return next((e for e in self.entries() if e["id"] == session_id), None)

    def _put(self, entry: dict) -> None:
        entries = [e for e in self.entries() if e["id"] != entry["id"]]
        entries.append(entry)
        self._write_index(entries)

    # --- public API ---

    def project_placeholder(self, profile: str | None, model: dict | None) -> dict:
        """The project session's entry before its first use (listed, not written)."""
        return {"id": PROJECT, "kind": "project", "uuid": None, "title": TITLES["project"],
                "profile": profile, "model": model, "created": None, "last_use": None,
                "messages": 0}

    def create(self, session_id: str, *, title: str | None = None, profile: str | None = None,
               model: dict | None = None) -> tuple[dict, bool]:
        """
        (entry, created): the existing entry, or a new one with an empty session file.

        An existing entry whose title differs from a non-empty title is stored
        with that title (change-6f872f37, audit-e534ddb0 O-02: a rebuilt index
        titles an item session with its uuid); otherwise it is returned
        unchanged and index.json is not written.
        """
        with self._lock:
            existing = self.get(session_id)
            if existing is not None:
                if title and existing.get("title") != title:
                    existing = {**existing, "title": title}
                    self._put(existing)
                return existing, False
            kind = kind_of(session_id)
            stamp = now_iso()
            entry = {"id": session_id, "kind": kind,
                     "uuid": session_id[len("item-"):] if kind == "item" else None,
                     "title": title or (new_title() if kind == "new" else TITLES.get(kind, session_id)),
                     "profile": profile, "model": model, "created": stamp, "last_use": stamp,
                     "messages": 0}
            self.folder.mkdir(parents=True, exist_ok=True)
            self.path(session_id).touch(exist_ok=True)
            self._put(entry)
            return entry, True

    def append(self, session_id: str, event: dict) -> dict:
        """
        Append one event (time added when absent); update the index entry.
        Returns the event. A message or error event gets an id; the title a
        new session takes from its first user message is recorded in a
        settings event (change-fba779c0, FR-01, FR-06).
        """
        with self._lock:
            event = dict(event)
            event.setdefault("time", now_iso())
            if event.get("type") in EVENT_ID_TYPES and not event.get("id"):
                event["id"] = new_event_id()
            entry = self.get(session_id)
            if entry is None:
                entry, _ = self.create(session_id)
            self._append_line(session_id, event)
            entry = dict(entry)
            entry["last_use"] = event["time"]
            # change-b6ea5352 (FR-09): the first user message titles a new session
            if (entry.get("kind") == "new" and event.get("type") == "message" and event.get("role") == "user"
                    and not int(entry.get("messages") or 0)):
                title = title_from_message(event.get("content") or "")
                if title:
                    entry["title"] = title
                    self._append_line(session_id, {"type": "settings", "title": title, "time": event["time"]})
            if _counts(event):
                entry["messages"] = int(entry.get("messages") or 0) + 1
            if event.get("type") == "message" and event.get("role") == "user":
                if event.get("model") is not None:
                    entry["model"] = event["model"]
                if event.get("profile") is not None:
                    entry["profile"] = event["profile"]
            self._put(entry)
            return event

    def delete(self, session_id: str, ids: list[str]) -> dict:
        """
        Append {type: delete, ids, time} and recompute the entry's message
        count from the visible events (change-fba779c0, FR-02). The deleted
        events stay in the file. Returns the entry. Raises KeyError for an
        unknown session.
        """
        with self._lock:
            entry = self.get(session_id)
            if entry is None:
                raise KeyError(session_id)
            event = {"type": "delete", "ids": list(ids), "time": now_iso()}
            self._append_line(session_id, event)
            events, _ = self.read_events(session_id)
            entry = {**entry, "last_use": event["time"], "messages": message_count(events)}
            self._put(entry)
            return entry

    def update(self, session_id: str, changes: dict) -> dict:
        """
        Store changes in an existing entry (index.json through write_atomic) and
        return it (change-b6ea5352, FR-03). A key whose value is None is removed.
        Raises KeyError for an unknown session. A change of custom or
        max_rounds is first recorded in a settings event (change-fba779c0, FR-06).
        """
        with self._lock:
            entry = self.get(session_id)
            if entry is None:
                raise KeyError(session_id)
            recorded = {key: value for key, value in changes.items()
                        if key in SETTING_KEYS and entry.get(key) != value}
            if recorded:
                self._append_line(session_id, {"type": "settings", **recorded, "time": now_iso()})
            entry = dict(entry)
            for key, value in changes.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
            self._put(entry)
            return entry

    def replace_profile(self, old: str, new: str) -> int:
        """
        Set profile new in every entry whose profile is old; returns the count
        (change-b6ea5352, FR-01: rename and delete of a project profile). Each
        change is recorded in a settings event (change-fba779c0, FR-06).
        """
        with self._lock:
            entries = self.entries()
            changed = 0
            out = []
            for e in entries:
                if e.get("profile") == old:
                    # change-fba779c0 (FR-06): recorded in the session file
                    self._append_line(e["id"], {"type": "settings", "profile": new, "time": now_iso()})
                    e = {**e, "profile": new}
                    changed += 1
                out.append(e)
            if changed:
                self._write_index(out)
            return changed

    def remove(self, session_id: str) -> str:
        """
        Delete the session file and the index entry of an archived session
        (change-d94195f2, FR-02; the one exception to NFR-05). Raises
        KeyError for an unknown session and ValueError('not archived') for a
        session that is not archived. Returns the removed id.
        """
        with self._lock:
            entry = self.get(session_id)
            if entry is None:
                raise KeyError(session_id)
            if entry.get("archived") is not True:
                raise ValueError("not archived")
            self.path(session_id).unlink(missing_ok=True)
            self._write_index([e for e in self.entries() if e["id"] != session_id])
            return session_id

    def render_out(self, session_id: str, work: Callable[[dict, list[dict], int], Any]) -> Any:
        """
        change-3da86f31 (FR-05): work(entry, visible events, number of
        unreadable lines), then delete the session file and the index entry;
        returns work's result. All under the lock, so no event is appended
        in between; whatever work raises leaves the session as it was. The
        one exception to remove()'s 'archived only'. Raises KeyError for an
        unknown session and for one whose file is gone.
        """
        with self._lock:
            entry = self.get(session_id)
            if entry is None or not self.path(session_id).is_file():
                raise KeyError(session_id)
            events, warnings = self.visible(session_id)
            out = work(entry, events, len(warnings))
            self.path(session_id).unlink(missing_ok=True)
            self._write_index([e for e in self.entries() if e["id"] != session_id])
            return out

    def start_new_project(self) -> dict:
        """
        Turn the Project session into an archived session of kind new
        (change-41d4378e, FR-01): rename its file to an unused id, append the
        settings event with title and archived, write the index without a
        Project entry. Returns the new entry. Raises KeyError when there is no
        Project session or its file is gone; nothing is written then. When a
        step after the rename fails, index.json is removed, so the next read
        rebuilds it from the files, and the error is raised.
        """
        with self._lock:
            entry = self.get(PROJECT)
            source = self.path(PROJECT)
            if entry is None or not source.is_file():
                raise KeyError(PROJECT)
            entries = self.entries()
            used = {e["id"] for e in entries}
            session_id = new_id()
            # os.rename replaces an existing file, so the id must be unused in the folder too
            while session_id in used or self.path(session_id).exists():
                session_id = new_id()
            others = [e for e in entries if e["id"] != PROJECT]
            title = f"{TITLES['project']} {datetime.datetime.now():%Y-%m-%d %H:%M}"
            os.rename(source, self.path(session_id))
            try:
                self._append_line(session_id, {"type": "settings", "title": title, "archived": True,
                                               "time": now_iso()})
                entry = {**entry, "id": session_id, "kind": "new", "title": title, "archived": True}
                self._write_index([*others, entry])
            except BaseException:
                (self.folder / INDEX).unlink(missing_ok=True)
                raise
            return entry

    def list(self, query: str | None = None, archived: bool = False) -> list[dict]:
        """
        Entries sorted by last use, newest first; query filters by title or uuid
        (case-insensitive). change-d94195f2 (FR-01): archived False leaves out
        the archived entries, archived True gives only them.
        """
        entries = [e for e in self.entries() if (e.get("archived") is True) == bool(archived)]
        q = (query or "").strip().lower()
        if q:
            entries = [e for e in entries
                       if q in str(e.get("title") or "").lower() or q in str(e.get("uuid") or "").lower()]
        return sorted(entries, key=lambda e: e.get("last_use") or "", reverse=True)
