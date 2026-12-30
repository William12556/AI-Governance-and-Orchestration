"""
The recent actions made in the web GUI (design-7d400678 §7.1 v1.30;
requirement FR-08-05; change-3a3db5d6, FR-02).

TABLE maps the canonical path of every POST route of the application,
plugins included, to a function that gives the action's text, or to None
for a route that is not recorded (a message or question to the planner, a
session setting, git fetch). middleware() runs inside the security
middleware and records after an answer with a status below 400.

A text holds ids, stages, project-relative paths, counts, names of the
screens' objects (target, provider, model) and short commit hashes, never a
free text of the request (a message, a reason, an item, a profile or a
prompt). Recorder keeps the newest KEEP entries in memory: the list is empty
at each start of the GUI and is written to no file. No model call (NFR-06).

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import collections
import datetime
import json
import logging
import re
import threading
from typing import Any, Callable

from aiohttp import web

log = logging.getLogger("webui.activity")

KEEP = 50
SHOWN = 12
MAX_CHARS = 200
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")
_UUID = re.compile(r"[0-9a-f]{8}\Z")

Text = Callable[[dict, dict, dict], str | None]


def one_line(text: Any, limit: int = MAX_CHARS) -> str:
    """text on one line without control characters, at most limit characters ('…' when cut)."""
    line = " ".join(_CONTROL.sub(" ", str(text)).split())
    return line if len(line) <= limit else line[:limit - 1] + "…"


# --- the texts: fn(info, body, answer) -> str, or None when nothing was done ---
# info: the path's variable parts; body: the request; answer: the JSON answer

def _accepted(info: dict, body: dict, answer: dict) -> str:
    what = f"commit {answer['hash'][:7]}" if answer.get("hash") else answer["path"]
    return f"Proposal {info['id']} accepted: {what}"


def _edited(info: dict, body: dict, answer: dict) -> str:
    return f"Proposal {info['id']} edited: now {answer['proposal']['id']}"


def _approved(info: dict, body: dict, answer: dict) -> str:
    commit = f", commit {answer['hash'][:7]} first" if answer.get("hash") else ""
    return f"Approved: {body['stage']} of {body['uuid']}{commit}"


def _pushed(info: dict, body: dict, answer: dict) -> str:
    return "Git: push rejected by the remote" if answer.get("rejected") else "Git: pushed"


def _rebased(done: str, stopped: str) -> Text:
    return lambda info, body, answer: f"Git: {stopped if answer.get('ok') is False else done}"


def _test_run(verb: str) -> Text:
    def text(info: dict, body: dict, answer: dict) -> str:
        run = answer["run"]
        parts = [run["target"], run.get("level"), run.get("uuid")]
        return f"Test run {run['id']} {verb}: {', '.join(p for p in parts if p)}"
    return text


def _collected(info: dict, body: dict, answer: dict) -> str:
    return f"Logs collected from {answer['run']['target']}: {len(answer['files'])} new or changed file(s)"


def _row(info: dict, body: dict, answer: dict) -> str:
    uuid = (answer.get("row") or {}).get("id")
    return f"Task register: {body['action']}" + (f", work item {uuid}" if _UUID.match(str(uuid)) else "")


def _disposed(action: str) -> Text:
    return lambda info, body, answer: f"Audit disposition recorded: {body['finding']} of {body['report']}: {action}"


def _saved(info: dict, body: dict, answer: dict) -> str | None:
    return "Settings saved" if answer.get("saved") else None


def _rendered(info: dict, body: dict, answer: dict) -> str | None:
    done = answer["rendered"]
    if not done:
        return None
    return f"Rendered to the trace: {done[0]['path'] if len(done) == 1 else f'{len(done)} sessions'}"


def _archived(info: dict, body: dict, answer: dict) -> str:
    return f"Session {info['id']} {'archived' if body['archived'] else 'restored'}"


def _profile(info: dict, body: dict, answer: dict) -> str:
    return f"Planner profile: {body['action']}"


def _window(info: dict, body: dict, answer: dict) -> str:
    window = answer.get("window_entry")
    return f"Context window of {answer['model']}: {'entry removed' if window is None else window}"


TABLE: dict[str, Text | None] = {
    # planner chat (server.py)
    "/api/chat/sessions": None,
    "/api/chat/sessions/{id}/messages": None,
    "/api/chat/sessions/{id}/settings": None,
    "/api/chat/sessions/{id}/delete": None,
    "/api/chat/sessions/{id}/edit": None,
    "/api/chat/sessions/{id}/regenerate": None,
    "/api/chat/sessions/{id}/archive": _archived,
    "/api/chat/sessions/{id}/remove": lambda i, b, a: f"Session {i['id']} deleted permanently",
    "/api/chat/profiles": _profile,
    "/api/chat/model/load": lambda i, b, a: f"Model {a['state']}: {b['model']}",
    "/api/chat/model/unload": lambda i, b, a: f"Model {a['state']}: {b['model']}",
    "/api/chat/roles": lambda i, b, a: f"Engine {b['role']} model set: {b['model']}",
    "/api/chat/planner-default": lambda i, b, a: f"Default planner model set: {b['model']}",
    "/api/chat/context-window": _window,
    "/api/chat/summary": lambda i, b, a: "Project summary posted",
    # change-41d4378e (FR-03)
    "/api/chat/start-new": lambda i, b, a: ("Project session started new; the earlier one is archived as "
                                            f"{a['archived']['id']}"),
    # proposals, documents, reviews, approvals (server.py)
    "/api/proposals/{id}/accept": _accepted,
    "/api/proposals/{id}/reject": lambda i, b, a: f"Proposal {i['id']} rejected",
    "/api/proposals/{id}/edit": _edited,
    "/api/docs/{uuid}/{kind}": lambda i, b, a: f"Document edited: {a['path']}",
    "/api/reviews": lambda i, b, a: f"Review opened: {b['stage']} of {b['uuid']}",
    "/api/reviews/commit-first": None,
    "/api/approvals": _approved,
    # plugins
    "/api/engine/start": lambda i, b, a: f"Engine run started: {b['uuid']}",
    "/api/engine/stop": lambda i, b, a: "Engine stop requested",
    "/api/engine/reset": lambda i, b, a: "Engine state reset",
    "/api/git/commit": lambda i, b, a: f"Git: commit {a['hash'][:7]}, {len(b['paths'])} file(s)",
    "/api/git/fetch": None,
    "/api/git/push": _pushed,
    "/api/git/pull-rebase": _rebased("pulled (rebase)", "pull stopped in a rebase"),
    "/api/git/rebase-continue": _rebased("rebase finished", "rebase stopped again"),
    "/api/git/rebase-abort": lambda i, b, a: "Git: rebase aborted",
    "/api/tests/run": _test_run("started"),
    "/api/tests/cancel": _test_run("cancelled"),
    "/api/logs/collect": _collected,
    "/api/tasks/action": _row,
    "/api/tasks/add": lambda i, b, a: "Task register: row added",
    "/api/tasks/start": lambda i, b, a: f"Task register: work item started in session {a['session']}",
    "/api/tasks/ask": None,
    "/api/audits/dispose": _disposed("no action"),
    "/api/audits/issue": _disposed("issue"),
    "/api/audits/task": None,
    "/api/audits/ask": None,
    "/api/audits/close": lambda i, b, a: f"Audit closed: {a['path']}",
    "/api/audits/start": lambda i, b, a: f"Audit requested: {b['target']}",
    "/api/settings/": _saved,
    "/api/settings/trace": _rendered,
}


class Recorder:
    """The newest KEEP actions of one application. Thread-safe."""

    def __init__(self, keep: int = KEEP) -> None:
        self._entries: collections.deque[dict[str, str]] = collections.deque(maxlen=keep)
        self._lock = threading.Lock()

    def add(self, text: str) -> None:
        """Keep text as one line with the current local time."""
        stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        with self._lock:
            self._entries.appendleft({"time": stamp, "text": one_line(text)})

    def recent(self, n: int | None = SHOWN) -> list[dict[str, str]]:
        """The newest n entries, newest first; every one for None."""
        with self._lock:
            return [dict(e) for e in list(self._entries)[:n]]


async def _text(request: web.Request, response: web.StreamResponse) -> str | None:
    """The text of a successful POST request, or None when it is not recorded."""
    resource = request.match_info.route.resource
    fn = TABLE.get(resource.canonical) if resource is not None else None
    if fn is None:
        return None
    try:
        body = await request.json()
    except ValueError:  # a route that reads no body
        body = {}
    answer = json.loads(response.text)  # type: ignore[attr-defined]
    return fn(dict(request.match_info), body, answer)


def middleware(recorder: Recorder, publish: Callable[[str, Any], None]):
    """
    The application middleware (change-3a3db5d6, FR-02): after an answer
    with a status below 400 to a POST request, record its text and publish
    the event 'activity' without content. An error while the text is built
    records nothing; the answer is never changed.
    """
    @web.middleware
    async def activity_middleware(request: web.Request, handler) -> web.StreamResponse:
        response = await handler(request)
        if request.method == "POST" and response.status < 400:
            try:
                text = await _text(request, response)
                if text:
                    recorder.add(text)
                    publish("activity", {})
            except Exception as e:  # noqa: BLE001 - the action itself succeeded
                # the type only: an error text could quote the request
                log.warning("activity of %s not recorded: %s", request.match_info.route.resource, type(e).__name__)
        return response

    return activity_middleware
