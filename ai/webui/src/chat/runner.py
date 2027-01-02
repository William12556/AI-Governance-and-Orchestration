"""
Planner replies (design-7d400678 §8.0, §5.3; requirements FR-03; change-e534ddb0).

ChatService holds the chat state of one GUI process: the session store, the
providers and model list, the MCP client and the replies running. One reply:

1. the user message is appended to the session;
2. the request is built (context.py) and streamed (providers.stream); each
   event is published as chat.delta {session, reply, kind, text | tool_call};
3. tool calls are executed (tools.py) and the assistant message with its
   calls and the tool messages are appended; then the next round. After
   tools.MAX_ROUNDS rounds the model is asked for a final answer without tools;
4. the final assistant message is appended with its reasoning and statistics;
   chat.message {session, reply} is published.

A provider error or any exception appends an error event with redacted text
(NFR-02) and publishes chat.message. One reply per session at a time.

change-b6ea5352 (work item 2b2a): project profiles and their changes
(FR-01), accepted sampling fields (FR-02), Custom Parameters and the tool
round limit per session (FR-03), model information (FR-04), oMLX load and
unload (FR-05), the tool list (FR-06) and the tool schemas in the estimate
(FR-11). Every blocking call runs in a worker thread.

change-fba779c0 (work item 2b2b): the view and the request use the visible
events only (FR-02); delete_event, edit and regenerate (FR-03 to FR-05)
append delete events; regenerate starts a reply without a new user message.
No action runs while a reply of the session runs (409).

change-22173e83 (work item 2c1): the ToolSet of a reply records valid
propose_document proposals in the session (FR-01, FR-03); the view gives each
proposal its current state; accept() writes an accepted proposal through
services/writer.py and appends the decision; reject() appends the decision
and starts a reply with the rejection as the operator message (FR-08). The
first accepted document of a new work item links the session to its uuid;
a linked session is treated as the work item's session.

change-b93e1a9b (work item 2c2): accept validates again inside the writer
lock (FR-01); list_proposals() and edit_proposal() serve the proposal
listing and the operator's edit (FR-02, FR-03); only a session of kind new
is linked to a new work item (FR-04); delete, edit and regenerate supersede
the pending proposals of the reply groups they remove (FR-06); regenerate
records a model or profile that differs from the entry's (FR-07).

change-6e97d1c0 (work item 2d): open_review() opens a review card in the
work item's planner session and asks the planner for its assessment
(FR-02); the ToolSet of a reply records assess_approval assessments in its
own session (FR-03); approve() runs the card's Approve through
services/approvals.py and appends the approval event (FR-04, FR-05). The
view annotates review events with their state, assessment and approval.

change-81d5b289 (FR-04): a review is bound to the content it was opened on
(reviews.binding_of). An open review whose content changed, or whose stage no
longer needs approval, is superseded (a supersede event) when its session's
view is built, when open_review is asked for its stage again (a new review
is then opened) and inside approve's check (409, approve.py not run).
(FR-07 (c)): the review request message carries origin 'review' and cannot
be edited or deleted. (FR-08): the approval event records status_undone.

change-94f50b11: list_proposals() marks each entry running while a reply of
its session runs (FR-03); settings() accepts model '<provider>/<model>',
validated against the current model list and recorded as a settings event
(FR-07 (a)); models(refresh=True) builds the providers again (FR-08).

change-c797fb0f (FR-06): reject() resolves and validates the model and
profile of the reply it will start (_choice, shared with start) before it
appends the rejected decision; a model or profile that is not usable gives
start()'s 400 and appends nothing.

change-0ba10345 (FR-03): window_query is (model, provider_name) -> int | None;
its default asks the provider instance (Providers.provider) for its
live_context_window, of any kind. window() and model_info() call it in a
worker thread; an exception gives no live value.

change-b5ecda1f: roles() gives the engine roles, their source, the default
planner and whether an engine run is in progress (FR-03); set_role() writes
one engine role, refused while an engine run is in progress (FR-03);
set_planner_default() writes webui.planner (FR-04); set_context_window()
writes or removes a context.model_context_windows entry (FR-05). The writes
go through services/config_writer.py. model_info() adds window_entry, the
configured fallback of the model (FR-06).

change-d94195f2 (operator request R-07, FR-03): archive() archives or
restores a session and remove() deletes an archived one. Both are refused
(409) for the Project session, a session linked to an open work item, a
session with a pending proposal or an open review, and while a reply or an
action of the session runs; restore only for an unknown session (404) or a
running reply. The checks and the store write run in a worker thread; the
state event of area chat is published on the event loop. list_sessions()
lists the archived sessions with archived=True, without the Project
placeholder; open_item() still finds an archived linked session.

change-dc05ba17 (FR-03; audit-d94195f2 O-03): an archived session is read-only.
_check_writable refuses with 409 'The session is archived; restore it first';
it is called after _check_idle in _begin (start, regenerate, and the replies
of reject and open_review), in _act (delete_event, edit, accept,
edit_proposal, reject, approve) and in settings. archive() and remove() do
not call it.

change-ed2e387d (FR-01; audit-dc05ba17 F-01): open_review() calls
_check_writable on the session open_item() returns, before any read or write
of reviews, so no review or supersede enters an archived session.

change-4ada53af (FR-05, FR-06): commit proposals and commit-first.
accept() of a commit proposal validates it again and commits its paths
(services/git.py) with the trailer 'Co-Authored-By: planner
(<provider>:<model>)', the model of the reply that recorded it (else the
session's model); the accepted decision records the hash. A commit
proposal recorded in reply to a commit-first request (origin
'commit-first', its review id on the message) carries that review; while
the review is open, its accept commits and approves in one request through
approvals.approve(commit_first=...), which holds writer.LOCK across both,
and appends the approval event. A failed commit leaves the proposal
pending, approves nothing and answers 422 with git's first error line.
edit_proposal() of a commit proposal replaces the message only.
commit_first_request() (POST /api/reviews/commit-first {session, review})
sends 'Propose a commit message with propose_commit_message for exactly
these paths:' with the review's uncommitted stage documents. approve()
with commit_message (NFR-06: no usable planner model) commits those
documents with that message and no trailer, then approves.

change-4ada53af (FR-07; audit-81d5b289 F-01, report-81d5b289 O-06, O-07):
the supersede checks of a session view and of open_review are skipped while
writer.LOCK is held (a non-blocking acquire; the check then runs holding the
lock), so a view during an approval's status write does not supersede its
review. A session view with an open review scans the stages once: the
report is passed to the binding, the approvals are derived from it
(items.approval_stages, as items() does) and the view's status comes from
it. The 409 for a stage that no longer needs approval does not suggest
Review and approve.

change-af917615 (FR-04 to FR-08): the Task register and Audits screens
open sessions server-side. send(target, text, settings) opens a new
session ('new', with settings such as task_row recorded in a settings
event and the index entry), the Project session ('project') or a work
item's session (its UUID) and sends text as the operator's message; it
returns {session, title, uuid, kind, reply}. service_of(request) finds this
process's ChatService from a plugin route (the application's keys, through
request.config_dict). accept() of a task proposal appends the register row
(services/tasks.py) under writer.LOCK and, with audit_ref, records the
audit disposition task in the same hold; a document accept in a new
session with task_row that creates a work item writes the new UUID into
that row and sets the linked status under the same writer lock hold as the
document write (no second row). Proposals of the kinds task, dispositions
and audit-index cannot be edited (400); they are accepted or rejected.

change-6a18c2a1 (FR-05; audit-af917615 F-06): the operator's audit start is
recorded in its session as audit_request {target, model} before the request
is sent. An audit-index proposal of that session for the same target gets
that model, whatever the planner passed; a successful accept clears it.

change-3da86f31 (FR-03): save_settings() writes the draft of the Settings
screen: services/settings.py validates it and names the changes, and
config_writer.apply_many writes them once, under the draft's revision and,
with a role change, while no engine run is in progress.

change-3da86f31 (FR-05): render_sessions() renders sessions of closed work
items to ai/workspace/trace/ (services/trace.py) and removes them from the
store (SessionStore.render_out); stored_data() lists the files below ai/chat/.

change-3a3db5d6 (FR-01): summarise() posts the project summary
(services/status.py project_summary, no model call) to the Project session
as an event {type: summary, text, time}. The event is no message: the
planner gets the latest one with the operator's next message
(context.decision_prefixes).

change-78bead3c (FR-01): a document proposal without a uuid follows the rule
of proposals.for_session with the session's work item when it is recorded,
edited and accepted (_for_session). (FR-02): a reply that ends without text
is followed by an error event that names the reason. (FR-03): the sessions of
a finished work item (items.finished) can be archived, deleted and rendered.
(FR-05): _approvals_of passes the run history on, as items() does.

change-41d4378e (FR-02): start_new() starts the Project session new; the
earlier conversation becomes an archived session of kind new
(SessionStore.start_new_project). Refused (409) while a reply or an action of
the session runs, for a session without a visible event, with a pending
proposal and with an open review. archive() and remove() still refuse the
Project session.

change-c174aa0a (FR-04): when the provider's reply came as a list of content
chunks, the message event stores it as native beside content and reasoning.
The provider and model of a request go to context.build, which sends native
back to the same provider and model only.
"""

from __future__ import annotations

import asyncio
import datetime
import http.client
import json
import logging
import re
import secrets
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

import engine_control
import paths
import stages
from manifest import load_manifest, locate_manifest
from providers import ROLES, ConfigError
from services import approvals as approvals_service
from services import git as git_service  # change-4ada53af (FR-05, FR-06)
from services import config_writer  # change-b5ecda1f (FR-03 to FR-05)
from services import items as items_service
from services import settings as settings_service  # change-3da86f31 (FR-03)
from services import status as status_service  # change-3a3db5d6 (FR-01)
from services import tasks as tasks_service  # change-af917615 (FR-04)
from services import trace as trace_service  # change-3da86f31 (FR-05)
from services import writer

from chat import binding, context, omlx_admin, profiles, proposals, reviews, sessions, tools

log = logging.getLogger("webui.chat")
WINDOW_TTL = 60.0
OMLX_ERROR_CHARS = 2000  # change-9981cccd (FR-02): the longest oMLX error text shown
BOUND_TTL = 10.0  # change-3a3db5d6 (FR-03): seconds an answer of bound_models is kept
MAX_ROUNDS_LIMIT = 32  # change-b6ea5352 (FR-03): the largest tool round limit of a session
ROUND_LIMIT_NOTE = ("\n\n[The tool round limit of {n} is reached. Give your final answer now; "
                    "no tools are available.]")
# change-78bead3c (FR-02): the error event after a reply without text
NO_ANSWER_LIMIT = ("No answer: the planner asked for another tool call after the limit of {n} tool rounds. "
                   "Send a message to continue.")
NO_ANSWER_EMPTY = "No answer: the model returned an empty reply."


# change-4ada53af (FR-06): the commit-first request of a review card
COMMIT_FIRST = "commit-first"
COMMIT_FIRST_TEXT = "Propose a commit message with propose_commit_message for exactly these paths:"


_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$")


def proposals_model_name(value: str) -> bool:
    """change-af917615 (FR-07): a model name as the engine routes accept it."""
    return bool(_MODEL_NAME.match(value))


class RequestError(Exception):
    """A refused chat request: HTTP status, message and optional field (design §5.1)."""

    def __init__(self, status: int, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.field = field


def _now() -> str:
    return sessions.now_iso()


def _is_user(event: dict) -> bool:
    """An operator message (change-fba779c0)."""
    return event.get("type") == "message" and event.get("role") == "user"


def service_of(request: Any) -> "ChatService":
    """
    change-af917615 (FR-04 to FR-08): the ChatService of the application a
    plugin route belongs to. The server stores it under an application key
    (server.CHAT_KEY); a plugin's sub-application reaches the parent's keys
    through request.config_dict. RequestError 500 when there is none.
    """
    config = request.config_dict
    for key in config:
        value = config[key]
        if isinstance(value, ChatService):
            return value
    raise RequestError(500, "the planner chat is not available")


class ChatService:
    """The planner chat of one project."""

    def __init__(self, project_root: str | Path, publish: Callable[[str, Any], None],
                 hub: Any = None) -> None:
        self.project_root = Path(project_root)
        self.publish = publish
        self.hub = hub
        self.store = sessions.SessionStore(self.project_root)
        self.providers = binding.Providers(self.project_root)
        self.mcp = tools.MCPTools(self.project_root)
        # change-0ba10345 (FR-03): (model, provider_name) -> live window or None
        self.window_query: Callable[[str, str], int | None] = self._live_window
        self.running: dict[str, str] = {}      # session id -> reply id
        self._tasks: set[asyncio.Task] = set()
        self._windows: dict[tuple[str, str], tuple[float, int]] = {}
        self._offered: list[dict] | None = None  # change-b6ea5352: schemas of the last ToolSet built
        self._acting: set[str] = set()  # change-fba779c0: sessions with a delete or edit in progress
        self._bound: dict[str, Any] | None = None  # change-3a3db5d6 (FR-03): bound_models' shared answer

    # --- project data ---

    def manifest(self) -> Any:
        return load_manifest(locate_manifest(str(self.project_root / "ai" / "governance")))

    def profiles(self) -> tuple[list[profiles.Profile], str | None]:
        """
        (available profiles, error text or None). An invalid planner profile
        leaves System Default; an invalid ai/chat/profiles.yaml leaves the
        others (change-b6ea5352, FR-01). Project profiles follow the planner's.
        """
        errors = []
        try:
            available = profiles.profiles(self.manifest())
        except profiles.ProfileError as e:
            available = [profiles.system_default()]
            errors.append(f"Planner profile: {e}")
        planner = next((p for p in available if p.kind == "planner"), None)
        try:
            available += profiles.load_project_profiles(self.project_root, profiles.reserved_names(planner))
        except profiles.ProfileError as e:
            errors.append(f"Project profiles: {e}")
        return available, "; ".join(errors) or None

    def profile_listing(self) -> dict[str, Any]:
        """
        GET /api/chat/profiles: {profiles, default, error, custom, accepted}
        (change-b6ea5352, FR-01 to FR-03). custom describes the Custom
        Parameters entry of the picker; accepted maps each configured provider
        to the sampling fields the drawer shows.
        """
        available, error = self.profiles()
        accepted: dict[str, list[str]] = {}
        try:
            for name, pcfg in binding.providers_config(self.providers.config()).items():
                accepted[name] = binding.accepted_sampling(pcfg.get("kind") if isinstance(pcfg, dict) else None)
        except ConfigError:
            pass  # the models list shows the configuration error
        return {"profiles": [p.as_dict() for p in available],
                "default": profiles.default_profile(available).name, "error": error,
                "custom": {"name": profiles.CUSTOM, "kind": "custom", "read_only": False},
                "accepted": accepted}

    def change_profile(self, body: dict) -> dict[str, Any]:
        """
        POST /api/chat/profiles {action, name, new_name, prompt, sampling}
        (change-b6ea5352, FR-01). Blocking: run in a thread. Rename moves the
        index entries to the new name; delete sets them to the default
        profile. Returns profile_listing().
        """
        available, _ = self.profiles()
        planner = next((p for p in available if p.kind == "planner"), None)
        try:
            _, moved = profiles.change_project_profiles(
                self.project_root, profiles.reserved_names(planner), body.get("action"), body)
        except profiles.FieldError as e:
            raise RequestError(400, str(e), e.field) from None
        except PermissionError as e:
            raise RequestError(400, str(e), "name") from None
        except LookupError as e:
            raise RequestError(404, str(e.args[0]), "name") from None
        except profiles.ProfileError as e:
            raise RequestError(409, f"Project profiles: {e}; correct the file first", "file") from None
        if moved is not None:
            old, new = moved
            if new is None:
                new = profiles.default_profile(self.profiles()[0]).name
            self.store.replace_profile(old, new)
        return self.profile_listing()

    def defaults(self) -> tuple[str, dict | None]:
        """(default profile name, planner binding or None) for a new session."""
        available, _ = self.profiles()
        binding_, _ = self.providers.planner()
        return profiles.default_profile(available).name, binding_

    # --- sessions ---

    def list_sessions(self, query: str | None = None, archived: bool = False) -> list[dict]:
        """
        Index entries, newest first; the project session is always listed.
        change-d94195f2 (FR-03): archived True lists only the archived
        sessions, without the Project placeholder.
        """
        entries = self.store.list(query, archived)
        if not archived and not any(e["id"] == sessions.PROJECT for e in self.store.entries()):
            profile, binding_ = self.defaults()
            placeholder = self.store.project_placeholder(profile, binding_)
            q = (query or "").strip().lower()
            if not q or q in placeholder["title"].lower():
                entries.append(placeholder)
        return entries

    def entry(self, session_id: str) -> dict | None:
        if not sessions.valid_id(session_id):
            return None
        found = self.store.get(session_id)
        if found is None and session_id == sessions.PROJECT:
            profile, binding_ = self.defaults()
            return self.store.project_placeholder(profile, binding_)
        return found

    def item_status(self, uuid: str) -> dict | None:
        return context.item_status(self.project_root, self.manifest(), uuid, self.hub)

    def open_item(self, uuid: str) -> tuple[dict, bool]:
        """
        The session of a known work item: a session linked to it
        (change-22173e83, FR-08; the most recently used), else its item
        session, created on first use. RequestError 404 otherwise.
        """
        if not isinstance(uuid, str) or not sessions.UUID_PATTERN.match(uuid):
            raise RequestError(404, f"work item {uuid}: not found", "uuid")
        # change-d94195f2 (FR-03): archived linked sessions too (store.list() leaves them out)
        everything = sorted(self.store.entries(), key=lambda e: e.get("last_use") or "", reverse=True)
        linked = [e for e in everything if e.get("kind") != "item" and e.get("uuid") == uuid]
        if linked:
            return linked[0], False
        manifest = self.manifest()
        if self.hub is not None:
            found = items_service.find(
                items_service.cached_items(self.project_root, self.hub, lambda: manifest), uuid)
        else:
            found = items_service.item(self.project_root, manifest, uuid)
        if found is None:
            raise RequestError(404, f"work item {uuid}: not found", "uuid")
        profile, binding_ = self.defaults()
        title = f"{uuid} {found['title']}".strip()
        return self.store.create(sessions.item_id(uuid), title=title, profile=profile, model=binding_)

    def open_new(self) -> tuple[dict, bool]:
        profile, binding_ = self.defaults()
        return self.store.create(sessions.new_id(), profile=profile, model=binding_)

    def view(self, session_id: str, fresh: bool = False) -> dict | None:
        """
        {session, events, warnings, status, reply} of one session, or None.
        fresh: the status is computed without the item cache (change-22173e83:
        right after an accept wrote a document, before the hub's next state event).
        """
        entry = self.entry(session_id)
        if entry is None:
            return None
        scanned = self._supersede_changed(session_id)  # change-81d5b289 (FR-04 (a))
        events, warnings = self.store.visible(session_id)  # change-fba779c0 (FR-02)
        events = proposals.annotate(events)  # change-22173e83 (FR-03)
        events = reviews.annotate(events)  # change-6e97d1c0 (FR-06)
        status = None
        if entry.get("uuid") and scanned is not None:  # change-4ada53af (FR-07, O-07): the same scan
            manifest, report = scanned
            work_item, approvals = self._approvals_of(manifest, report, entry["uuid"])
            status = ({"current_stage": work_item.current_stage,
                       "next_action": items_service._next_action(manifest, work_item, approvals)}
                      if work_item else None)
        elif entry.get("uuid"):  # an item session or a linked session (change-22173e83, FR-08)
            found = (context.item_status(self.project_root, self.manifest(), entry["uuid"]) if fresh
                     else self.item_status(entry["uuid"]))
            status = ({"current_stage": found["current_stage"], "next_action": found["next_action"]}
                      if found else None)
        return {"session": entry, "events": events, "warnings": warnings, "status": status,
                "reply": self.running.get(session_id)}

    # --- project summary (change-3a3db5d6, FR-01) ---

    async def summarise(self) -> dict[str, Any]:
        """
        POST /api/chat/summary (change-3a3db5d6, FR-01): append the project
        summary to the Project session, created with the default profile and
        model when it does not exist yet; no model call and no message. 409
        while a reply or an action of that session runs, with nothing
        written. Returns {session, event}.
        """
        self._check_idle(sessions.PROJECT)
        self._acting.add(sessions.PROJECT)  # before any await: no reply starts meanwhile

        def work() -> dict[str, Any]:
            text = status_service.project_summary(self.project_root, self.hub, self.manifest)
            if self.store.get(sessions.PROJECT) is None:
                profile, binding_ = self.defaults()
                self.store.create(sessions.PROJECT, profile=profile, model=binding_)
            event = self.store.append(sessions.PROJECT, {"type": "summary", "text": text, "time": _now()})
            return {"session": self.store.get(sessions.PROJECT), "event": event}

        try:
            out = await asyncio.to_thread(work)
        finally:
            self._acting.discard(sessions.PROJECT)
        self.publish("state", {"areas": ["chat"]})
        return out

    # --- archive, restore and permanent delete (change-d94195f2, FR-03) ---

    async def _archive_action(self, session_id: str, work: Callable[[dict], Any]) -> Any:
        """
        404 for an unknown session, 409 while a reply or an action of the
        session runs (change-d94195f2, FR-03); then work(entry) in a worker
        thread, with no reply starting meanwhile, and on success a state
        event of area chat, published on the event loop.
        """
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        if session_id in self.running or session_id in self._acting:
            raise RequestError(409, "A reply of this session is running")
        self._acting.add(session_id)
        try:
            out = await asyncio.to_thread(work, entry)
        finally:
            self._acting.discard(session_id)
        self.publish("state", {"areas": ["chat"]})
        return out

    def _check_removable(self, session_id: str, entry: dict, remove: bool) -> None:
        """
        The refusals of archive and remove (change-d94195f2, FR-03), in this
        order: the Project session; for remove, a session that is not
        archived; a session linked to a work item that is not finished
        (items.finished, change-78bead3c FR-03); a pending proposal; an open
        review. Blocking.
        """
        if session_id == sessions.PROJECT:
            raise RequestError(409, "The Project session cannot be archived or deleted")
        if remove and entry.get("archived") is not True:
            raise RequestError(409, "Archive the session first")
        uuid = entry.get("uuid")
        if uuid:
            found = self.item_status(uuid)
            if found is not None and not items_service.finished(found):
                raise RequestError(409, f"The session belongs to the open work item {uuid}")
        self._check_decided(self.store.visible(session_id)[0])

    @staticmethod
    def _check_decided(events: list[dict]) -> None:
        """The refusals for a pending proposal and an open review among a session's visible events."""
        for e in proposals.annotate(events):
            p = e.get("proposal") if e.get("type") == "proposal" else None
            if isinstance(p, dict) and p.get("state") == "pending":
                raise RequestError(409, f"Decide or reject the pending proposal {p.get('id')} first")
        for e in reviews.annotate(events):
            r = e.get("review") if e.get("type") == "review" else None
            if isinstance(r, dict) and r.get("state") == reviews.OPEN:
                raise RequestError(409, f"Approve or close the open review {r.get('id')} first")

    async def archive(self, session_id: str, archived: bool) -> dict:
        """
        POST /api/chat/sessions/{id}/archive {archived} (change-d94195f2,
        FR-03): archived True records {archived: true} after the refusals of
        _check_removable; False restores the session ({archived: null}),
        refused only while a reply runs. Returns the entry.
        """
        def work(entry: dict) -> dict:
            if archived:
                self._check_removable(session_id, entry, remove=False)
                return self.store.update(session_id, {"archived": True})
            if entry.get("archived") is not True:
                return entry  # nothing to restore; nothing written
            return self.store.update(session_id, {"archived": None})

        return await self._archive_action(session_id, work)

    async def remove(self, session_id: str) -> dict:
        """
        POST /api/chat/sessions/{id}/remove (change-d94195f2, FR-03): delete
        an archived session's file and index entry after the refusals of
        _check_removable. Returns {removed: id}.
        """
        def work(entry: dict) -> dict:
            self._check_removable(session_id, entry, remove=True)
            try:
                return {"removed": self.store.remove(session_id)}
            except KeyError:
                raise RequestError(404, f"session {session_id}: not found") from None
            except ValueError:
                raise RequestError(409, "Archive the session first") from None

        return await self._archive_action(session_id, work)

    async def start_new(self) -> dict:
        """
        POST /api/chat/start-new (change-41d4378e, FR-02): archive the
        conversation of the Project session under a new id, so the Project
        session is empty. 409 while a reply or an action of it runs, without
        a visible event, and with the refusals of _check_decided. Returns
        {archived: entry}.
        """
        def work(entry: dict) -> dict:
            empty = RequestError(409, "The Project session is empty")
            events = self.store.visible(sessions.PROJECT)[0]
            if not events:
                raise empty
            self._check_decided(events)
            try:
                return {"archived": self.store.start_new_project()}
            except KeyError:
                raise empty from None

        return await self._archive_action(sessions.PROJECT, work)

    # --- stored data and trace (change-3da86f31, FR-05) ---

    def _item_states(self) -> Callable[[str], str]:
        """
        A function uuid -> 'closed', 'open' or 'not found' for one request
        (each item read once); 'closed' for a finished item, as
        _check_removable reads it. Blocking.
        """
        known: dict[str, str] = {}

        def state(uuid: str) -> str:
            if uuid not in known:
                found = self.item_status(uuid) if sessions.UUID_PATTERN.match(uuid) else None
                known[uuid] = ("not found" if found is None
                               else "closed" if items_service.finished(found) else "open")
            return known[uuid]
        return state

    def _check_renderable(self, entry: dict, events: list[dict], state: Callable[[str], str]) -> None:
        """
        The refusals of rendering to the trace: the Project session; a session
        without a work item, or whose item is not found or open; a pending
        proposal; an open review. Archived or not does not matter. Blocking.
        """
        if entry["id"] == sessions.PROJECT:
            raise RequestError(409, "The Project session cannot be archived or deleted")
        uuid = entry.get("uuid")
        if not isinstance(uuid, str) or not uuid:
            raise RequestError(409, "The session is not linked to a work item")
        found = state(uuid)
        if found == "not found":
            raise RequestError(409, f"work item {uuid}: not found")
        if found != "closed":
            raise RequestError(409, f"The session belongs to the open work item {uuid}")
        self._check_decided(events)

    async def render_sessions(self, body: Any) -> dict[str, list[dict]]:
        """
        POST /api/settings/trace {session: id} or {all: true}: render the
        session, or every session of a closed work item, to
        ai/workspace/trace/ and remove it from the store. One refusal does not
        stop the others. Returns {rendered: [{session, path}], refused:
        [{session, reason}]}; 400 for another body. A state event of the
        areas chat and workspace follows when a session was rendered.
        change-9dac8a16 (FR-05): the keys of the configured providers are read
        once per request and replaced in what is written; 409 when
        ai/config.yaml cannot be read, so that they are not known.
        """
        one = isinstance(body, dict) and set(body) == {"session"} and sessions.valid_id(body["session"])
        if not one and not (isinstance(body, dict) and set(body) == {"all"} and body["all"] is True):
            raise RequestError(400, "the request must be {session: <id>} or {all: true}")
        manifest = await asyncio.to_thread(self.manifest)
        state = self._item_states()
        try:
            keys = await asyncio.to_thread(lambda: binding.configured_keys(self.providers.config()))
        except ConfigError as e:
            raise RequestError(409, f"no session was rendered, as its keys cannot be replaced: {e}") from None

        def completed() -> list[str]:
            return [e["id"] for e in self.store.entries()
                    if isinstance(e.get("uuid"), str) and state(e["uuid"]) == "closed"]

        def work(entry: dict, events: list[dict], skipped: int) -> str:
            self._check_renderable(entry, events, state)
            return trace_service.write(self.project_root, manifest, entry, events, skipped, keys=keys)

        rendered, refused = [], []
        for session_id in [body["session"]] if one else await asyncio.to_thread(completed):
            reason = None
            if session_id in self.running or session_id in self._acting:
                reason = "A reply of this session is running"
            else:
                self._acting.add(session_id)
                try:
                    path = await asyncio.to_thread(self.store.render_out, session_id, work)
                    rendered.append({"session": session_id, "path": path})
                except KeyError:
                    reason = f"session {session_id}: not found"
                except (RequestError, trace_service.TraceError) as e:
                    reason = e.message
                except OSError as e:
                    reason = f"session {session_id} could not be removed: {e.strerror or e}"
                finally:
                    self._acting.discard(session_id)
            if reason is not None:
                refused.append({"session": session_id, "reason": reason})
        if rendered:
            self.publish("state", {"areas": ["chat", "workspace"]})
        return {"rendered": rendered, "refused": refused}

    def stored_data(self) -> list[dict[str, Any]]:
        """
        GET /api/settings/data: the files below ai/chat/ (profiles.yaml and
        sessions/*.jsonl; index.json is left out): {path, size, last_use,
        session, title, archived, item: {uuid, state} or None, can_render,
        reason}. Links and subfolders are not followed. Blocking.
        """
        sessions_folder = self.project_root / sessions.SESSIONS_REL
        chat_folder = sessions_folder.parent
        found = [chat_folder / "profiles.yaml"]
        if sessions_folder.is_dir() and not sessions_folder.is_symlink():
            found += sorted(sessions_folder.glob("*.jsonl"))
        entries = {e["id"]: e for e in self.store.entries()}
        state = self._item_states()

        out = []
        for path in found if not chat_folder.is_symlink() else []:
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
            used = datetime.datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds")
            row: dict[str, Any] = {"path": path.relative_to(self.project_root).as_posix(), "size": stat.st_size,
                                   "last_use": used, "session": None, "title": None, "archived": False,
                                   "item": None, "can_render": False, "reason": None}
            if path.suffix == ".jsonl":
                entry = entries.get(path.stem)
                if entry is None:
                    row["reason"] = "The session is not in the session list"
                else:
                    uuid = entry.get("uuid")
                    row.update(session=entry["id"], title=entry.get("title"),
                               last_use=entry.get("last_use") or used, archived=entry.get("archived") is True,
                               item={"uuid": uuid, "state": state(uuid)} if isinstance(uuid, str) and uuid else None)
                    try:
                        if entry["id"] in self.running or entry["id"] in self._acting:
                            raise RequestError(409, "A reply of this session is running")
                        self._check_renderable(entry, self.store.visible(entry["id"])[0], state)
                        row["can_render"] = True
                    except RequestError as e:
                        row["reason"] = e.message
            out.append(row)
        return out

    # --- model, profile, window ---

    async def models(self, refresh: bool = False) -> dict[str, Any]:
        """The model list; refresh (change-94f50b11, FR-08) first calls Providers.invalidate()."""
        if refresh:
            self.providers.invalidate()
        return await self.providers.models()

    def _live_window(self, model: str, provider_name: str) -> int | None:
        """
        Default window_query (change-0ba10345, FR-03): the live_context_window
        of the provider instance built by Providers.provider; None for a
        ConfigError or any other exception. Blocking: called in a worker thread.
        """
        try:
            provider = self.providers.provider(provider_name, self.providers.config())
            return provider.live_context_window(model)
        except Exception:  # ConfigError included: no live value
            return None

    def _live(self, model: str, provider_name: str) -> Callable[[], int | None]:
        """Zero-argument live query for context.context_window_source; None on any exception."""
        def live() -> int | None:
            try:
                return self.window_query(model, provider_name)
            except Exception:
                return None
        return live

    async def window(self, provider_name: str, model: str) -> int:
        """The context window of a model (context.context_window), cached for WINDOW_TTL seconds."""
        key = (provider_name, model)
        cached = self._windows.get(key)
        if cached is not None and time.monotonic() - cached[0] < WINDOW_TTL:
            return cached[1]
        config = self.providers.config()
        pcfg = binding.providers_config(config).get(provider_name) or {}
        # change-0ba10345 (FR-03): the live value of any provider kind, off the loop
        value = await asyncio.to_thread(context.context_window, config, model, pcfg.get("kind"),
                                        self._live(model, provider_name))
        self._windows[key] = (time.monotonic(), value)
        return value

    def _profile(self, name: str | None, entry: dict) -> profiles.Profile:
        available, _ = self.profiles()
        by_name = {p.name: p for p in available}
        by_name[profiles.CUSTOM] = profiles.custom_profile(entry)  # change-b6ea5352 (FR-03)
        if name is not None:
            if name not in by_name:
                raise RequestError(400, f"profile '{name}' is not available", "profile")
            return by_name[name]
        return by_name.get(entry.get("profile")) or profiles.default_profile(available)

    async def _model(self, key: str | None, entry: dict) -> tuple[str, str]:
        if key is None:
            saved = entry.get("model") or self.providers.planner()[0]
            if not saved:
                raise RequestError(400, binding.NO_PLANNER, "model")
            key = binding.model_key(saved["provider"], saved["model"])
        if binding.find_model(await self.models(), key) is None:
            raise RequestError(400, f"model '{key}' is not available", "model")
        return binding.split_model_key(key)  # type: ignore[return-value]

    async def context_use(self, session_id: str, key: str | None) -> dict[str, int]:
        """{estimate, window} of the session's next request without a new message."""
        entry = self.entry(session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        if key is None:
            saved = entry.get("model") or self.providers.planner()[0]
            if not saved:
                raise RequestError(400, binding.NO_PLANNER, "model")
            provider_name, model = saved["provider"], saved["model"]
        else:
            parts = binding.split_model_key(key)
            if parts is None:
                raise RequestError(400, f"model '{key}': expected <provider>/<model>", "model")
            provider_name, model = parts
        profile = self._profile(None, entry)
        window = await self.window(provider_name, model)
        built = await asyncio.to_thread(self._build, session_id, entry, profile, window, None,
                                        self._offered, True, {"provider": provider_name, "model": model})
        return {"estimate": built["estimate"], "window": built["window"]}

    def _build(self, session_id: str, entry: dict, profile: profiles.Profile, window: int,
               manifest: Any, tool_schemas: list[dict] | None = None, gui_default: bool = False,
               target: dict | None = None) -> dict:
        """
        The request of the session. tool_schemas are counted in the estimate
        (change-b6ea5352, FR-11); with gui_default and no schemas, those of the
        GUI tools are counted. target: the {provider, model} of the request
        (change-c174aa0a, FR-04).
        """
        manifest = manifest or self.manifest()
        item = None
        if entry.get("uuid"):  # an item session or a linked session (change-22173e83, FR-08)
            item = context.item_status(self.project_root, manifest, entry["uuid"], self.hub)
        events, _ = self.store.visible(session_id)  # change-fba779c0 (FR-02)
        block = context.context_block(self.project_root, manifest, item)
        if tool_schemas is None and gui_default:
            tool_schemas = tools.ToolSet(self.project_root, manifest, None, self.hub).offered
        # change-c174aa0a (FR-04): only native content depends on the target, so
        # the call is as before for a session without it
        native = {"target": target} if any("native" in e for e in events) else {}
        return context.build(profile.prompt, block, events, window, tool_schemas, **native)

    # --- session settings (change-b6ea5352, FR-03) ---

    @staticmethod
    def max_rounds(entry: dict | None) -> int:
        """The session's tool round limit: entry max_rounds when valid, else tools.MAX_ROUNDS."""
        value = (entry or {}).get("max_rounds")
        if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= MAX_ROUNDS_LIMIT:
            return value
        return tools.MAX_ROUNDS

    @staticmethod
    def _validate_settings(body: dict) -> dict:
        changes: dict[str, Any] = {}
        # change-94f50b11 (FR-07 (a)): model is a session setting; settings() validates it
        unknown = sorted(set(body) - {"custom", "max_rounds", "model"})
        if unknown:
            raise RequestError(400, f"{unknown[0]}: not a session setting; use custom, max_rounds, model",
                               unknown[0])
        if not body:
            raise RequestError(400, "give custom, max_rounds or model")
        try:
            if "custom" in body:
                custom = body["custom"]
                if custom is None:
                    changes["custom"] = None
                elif not isinstance(custom, dict):
                    raise profiles.FieldError("custom", "must be a mapping {prompt, sampling}")
                else:
                    extra = sorted(set(custom) - {"prompt", "sampling"})
                    if extra:
                        raise profiles.FieldError(f"custom.{extra[0]}", "not a field; use prompt, sampling")
                    changes["custom"] = {
                        "prompt": profiles.validate_prompt(custom.get("prompt"), "custom.prompt"),
                        "sampling": profiles.validate_sampling(custom.get("sampling"), "custom.sampling")}
        except profiles.FieldError as e:
            raise RequestError(400, str(e), e.field) from None
        if "model" in body:  # change-94f50b11 (FR-07 (a)): checked against the model list in settings()
            changes["model"] = body["model"]
        if "max_rounds" in body:
            value = body["max_rounds"]
            if value is not None and (isinstance(value, bool) or not isinstance(value, int)
                                      or not 1 <= value <= MAX_ROUNDS_LIMIT):
                raise RequestError(400, f"max_rounds: must be an integer from 1 to {MAX_ROUNDS_LIMIT}",
                                   "max_rounds")
            changes["max_rounds"] = value
        return changes

    async def settings(self, session_id: str, body: dict) -> dict:
        """
        POST /api/chat/sessions/{id}/settings {custom?, max_rounds?, model?}:
        stored in the index entry; None removes custom or max_rounds. 404
        unknown session, 409 while a reply runs. Returns {session}.

        change-94f50b11 (FR-07 (a)): model '<provider>/<model>' must be a
        usable model of the current model list (binding.find_model), else 400
        'model: not a usable listed model'; it is stored as {provider, model}
        and recorded as a settings event (SessionStore.update).
        """
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        self._check_idle(session_id)
        self._check_writable(entry)  # change-dc05ba17 (FR-03)
        changes = self._validate_settings(body)
        if "model" in changes:
            key = changes["model"]
            if not isinstance(key, str) or binding.find_model(await self.models(), key) is None:
                raise RequestError(400, "model: not a usable listed model", "model")
            provider_name, model_name = binding.split_model_key(key)  # type: ignore[misc]
            changes["model"] = {"provider": provider_name, "model": model_name}

        def store() -> dict:
            if entry.get("created") is None:  # the project session before its first use
                self.store.create(session_id, profile=entry.get("profile"), model=entry.get("model"))
            return self.store.update(session_id, changes)

        return {"session": await asyncio.to_thread(store)}

    # --- model information, load and unload (change-b6ea5352, FR-04, FR-05) ---

    async def _resolve_model(self, session_id: str | None, key: str | None) -> tuple[dict | None, str, str]:
        entry = None
        if session_id:
            entry = await asyncio.to_thread(self.entry, session_id)
            if entry is None:
                raise RequestError(404, f"session {session_id}: not found")
        if key:
            parts = binding.split_model_key(key)
            if parts is None:
                raise RequestError(400, f"model '{key}': expected <provider>/<model>", "model")
            return entry, parts[0], parts[1]
        saved = (entry or {}).get("model") or self.providers.planner()[0]
        if not saved:
            raise RequestError(400, binding.NO_PLANNER, "model")
        return entry, saved["provider"], saved["model"]

    def _provider_config(self, config: dict, provider_name: str) -> dict:
        pcfg = binding.providers_config(config).get(provider_name)
        if not isinstance(pcfg, dict):
            raise RequestError(400, f"provider '{provider_name}' is not defined under providers:", "model")
        return pcfg

    async def _omlx_key(self, provider_name: str, config: dict) -> tuple[Any, str]:
        """
        (provider, key) of a built provider; built off the loop (change-6f872f37).
        change-9981cccd (FR-03): a configuration that YAML can express but that
        cannot be compared or built (keys of different types, an alias to its
        own collection) is a ConfigError too.
        """
        try:
            provider = await asyncio.to_thread(self.providers.provider, provider_name, config)
        except ConfigError:
            raise
        except (TypeError, ValueError, RecursionError) as e:
            raise ConfigError(f"provider '{provider_name}': its configuration cannot be used "
                              f"({type(e).__name__})") from None
        key = getattr(getattr(provider, "client", None), "api_key", "") or ""
        return provider, str(key)

    @staticmethod
    async def _omlx(call: Callable, base_url: Any, *args: Any) -> Any:
        """
        call(base_url, *args) of omlx_admin off the loop. change-9dac8a16
        (FR-04): urllib's error for an address it cannot use quotes parts of
        it, a password too; only the type of that error is kept.
        """
        try:
            return await asyncio.to_thread(call, base_url or "", *args)
        except (ValueError, http.client.HTTPException) as e:
            raise omlx_admin.OMLXAdminError(None, f"not reachable: {type(e).__name__}") from None

    @staticmethod
    def _omlx_error(provider: Any, e: omlx_admin.OMLXAdminError) -> str:
        """The text of e: redacted first, then at most OMLX_ERROR_CHARS characters (change-9981cccd, FR-02)."""
        return provider.redact(str(e))[:OMLX_ERROR_CHARS]

    async def load_state(self, provider_name: str, model: str, config: dict) -> dict[str, Any]:
        """{state, error} of an oMLX model; unknown with a redacted error when oMLX does not answer."""
        pcfg = self._provider_config(config, provider_name)
        try:
            provider, key = await self._omlx_key(provider_name, config)
        except ConfigError as e:
            return {"state": "unknown", "error": str(e)}
        try:
            listing = await self._omlx(omlx_admin.models, pcfg.get("base_url"), key)
        except omlx_admin.OMLXAdminError as e:
            return {"state": "unknown", "error": self._omlx_error(provider, e)}
        return omlx_admin.load_state(listing, model)

    # --- the bound models (change-3a3db5d6, FR-03) ---

    async def bound_models(self) -> dict[str, Any]:
        """
        GET /api/chat/bound: {planner, worker, reviewer, notices}. Each role
        is None or {provider, model, kind, load}; load is None for a kind
        other than omlx, else loaded, loading, unloaded or unknown. The answer
        is shared by concurrent requests and kept for BOUND_TTL seconds;
        load_model() and a changed ai/config.yaml discard it. No error text
        and no address is returned. change-9981cccd (FR-03): an error is kept
        no longer than an answer, and every configuration gives an answer.
        """
        def read() -> tuple[dict, dict[str, tuple[str, str]], str]:
            try:
                config = self.providers.config()
                binding.providers_config(config)
                found = dict(binding.engine_roles(config))
                planner = self.providers.planner()[0]
                if planner:
                    found["planner"] = (planner["provider"], planner["model"])
                # change-9981cccd (FR-03): repr takes keys of any type and an alias to its own collection
                return config, found, repr((config, found))
            except (ConfigError, ValueError, TypeError, OverflowError, RecursionError):
                return {}, {}, ""  # the others: a scalar that PyYAML cannot convert, too deep a nesting

        config, found, key = await asyncio.to_thread(read)
        held = self._bound
        if held is None or held["key"] != key or time.monotonic() >= held["until"]:
            held = self._bound = {"key": key, "until": float("inf")}
            held["task"] = asyncio.create_task(self._ask_bound(config, found, held))
        return await asyncio.shield(held["task"])  # a closed page does not end it for the others

    async def _ask_bound(self, config: dict, found: dict[str, tuple[str, str]], held: dict) -> dict[str, Any]:
        """The answer of bound_models; held ends BOUND_TTL seconds later, after an error too (change-9981cccd, FR-03)."""
        try:
            return await self._bound_answer(config, found)
        finally:
            held["until"] = time.monotonic() + BOUND_TTL

    async def _bound_answer(self, config: dict, found: dict[str, tuple[str, str]]) -> dict[str, Any]:
        """The answer of bound_models: one model listing for each oMLX provider of found."""
        known = binding.providers_config(config)
        kinds = {name: (known.get(name) or {}).get("kind") if isinstance(known.get(name), dict) else None
                 for name, _ in found.values()}
        kinds = {name: kind if isinstance(kind, str) else None for name, kind in kinds.items()}

        async def listing(name: str) -> dict | None:
            try:
                _, api_key = await self._omlx_key(name, config)
                return await self._omlx(omlx_admin.models, known[name].get("base_url"), api_key)
            except Exception:  # noqa: BLE001 - every failure is the state unknown, without its text
                return None

        asked = [name for name, kind in kinds.items() if kind == "omlx"]
        listings = dict(zip(asked, await asyncio.gather(*map(listing, asked))))
        out: dict[str, Any] = {"planner": None, "worker": None, "reviewer": None, "notices": []}
        for role in ("planner", *ROLES):
            if role not in found:
                continue
            name, model = found[role]
            load = None
            if name in listings:
                load = omlx_admin.load_state(listings[name], model)["state"]
            out[role] = {"provider": name, "model": model, "kind": kinds[name], "load": load}
            if load == "unloaded":
                out["notices"].append(
                    f"Planner model {model} is not loaded" if role == "planner"
                    else f"Engine {role} model {model} is not loaded (oMLX loads it on first use)")
        return out

    async def model_info(self, session_id: str | None, key: str | None) -> dict[str, Any]:
        """
        GET /api/chat/model: {provider, kind, endpoint, key_source, model,
        window, window_source, context, roles, load}. No key value (NFR-02).
        """
        entry, provider_name, model = await self._resolve_model(session_id, key)
        config = await asyncio.to_thread(self.providers.config)
        pcfg = self._provider_config(config, provider_name)
        kind = pcfg.get("kind")
        window, source = await asyncio.to_thread(context.context_window_source, config, model, kind,
                                                 self._live(model, provider_name))
        use = None
        if entry is not None:
            use = await self.context_use(session_id, binding.model_key(provider_name, model))
        load = await self.load_state(provider_name, model, config) if kind == "omlx" else None
        return {"provider": provider_name, "kind": kind, "endpoint": binding.endpoint(pcfg.get("base_url")),
                "key_source": binding.key_source(config, provider_name), "model": model,
                "window": window, "window_source": source, "context": use,
                "window_entry": self._window_entry(config, model),  # change-b5ecda1f (FR-06)
                "roles": binding.roles_of(config, provider_name, model), "load": load}

    # --- model settings in ai/config.yaml (change-b5ecda1f, FR-03 to FR-05) ---

    @staticmethod
    def _window_entry(config: dict, model: str) -> int | None:
        """context.model_context_windows[model] when it is set, else None (change-b5ecda1f, FR-06)."""
        ctx = config.get("context") if isinstance(config.get("context"), dict) else {}
        windows = ctx.get("model_context_windows")
        value = windows.get(model) if isinstance(windows, dict) else None
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    def engine_running(self) -> bool:
        """True while an engine run is in progress (change-b5ecda1f, FR-03). Blocking."""
        return engine_control.engine_state(paths.state_dir(self.project_root)).get("status") == "running"

    def roles(self) -> dict[str, Any]:
        """
        GET /api/chat/roles (change-b5ecda1f, FR-03): {roles: {worker, reviewer:
        {provider, model} | None}, source: 'roles' | 'legacy' | 'none',
        planner_default: '<provider>/<model>' | None, engine_running}. Blocking.
        """
        config = self.providers.config()
        bound = binding.engine_roles(config)
        if config.get("roles") is not None:
            source = "roles"
        elif isinstance(config.get("omlx"), dict):
            source = "legacy"
        else:
            source = "none"
        planner, _ = self.providers.planner()
        return {"roles": {r: ({"provider": bound[r][0], "model": bound[r][1]} if r in bound else None)
                          for r in ROLES},
                "source": source,
                "planner_default": binding.model_key(planner["provider"], planner["model"]) if planner else None,
                "engine_running": self.engine_running()}

    async def _listed(self, key: Any) -> tuple[str, str]:
        """(provider, model) of key when it is a usable listed model; 400 otherwise (FR-03, FR-04)."""
        if not isinstance(key, str) or binding.split_model_key(key) is None:
            raise RequestError(400, "model: must be '<provider>/<model>'", "model")
        if binding.find_model(await self.models(), key) is None:
            raise RequestError(400, f"model '{key}' is not a usable listed model", "model")
        return binding.split_model_key(key)  # type: ignore[return-value]

    async def _write(self, change: dict, check: Callable[[], None] | None = None,
                     field: str = "model") -> None:
        """config_writer.apply in a worker thread; a ConfigWriteError becomes a RequestError."""
        try:
            await asyncio.to_thread(config_writer.apply, self.project_root, change, check)
        except config_writer.ConfigWriteError as e:
            raise RequestError(e.status, e.message, e.field or field) from None

    def _refuse_running(self) -> None:
        if self.engine_running():
            raise RequestError(409, "Role change refused: an engine run is in progress", "role")

    async def set_role(self, role: Any, key: Any) -> dict[str, Any]:
        """
        POST /api/chat/roles {role, model} (change-b5ecda1f, FR-03): role in
        providers.ROLES (400), model a usable listed model (400); 409 while an
        engine run is in progress (checked again under the writer lock).
        Returns roles().
        """
        if role not in ROLES:
            raise RequestError(400, f"role: must be one of {', '.join(ROLES)}", "role")
        provider_name, model = await self._listed(key)
        await asyncio.to_thread(self._refuse_running)
        await self._write({"kind": "role", "role": role, "provider": provider_name, "model": model},
                          self._refuse_running)
        self.providers.invalidate()
        self._windows.clear()
        return await asyncio.to_thread(self.roles)

    async def set_planner_default(self, key: Any) -> dict[str, Any]:
        """
        POST /api/chat/planner-default {model} (change-b5ecda1f, FR-04): a
        usable listed model written as webui.planner; no session changes.
        Returns roles().
        """
        provider_name, model = await self._listed(key)
        await self._write({"kind": "planner", "provider": provider_name, "model": model})
        self.providers.invalidate()
        return await asyncio.to_thread(self.roles)

    async def set_context_window(self, key: Any, window: Any) -> dict[str, Any]:
        """
        POST /api/chat/context-window {model, window} (change-b5ecda1f, FR-05):
        model '<provider>/<model>' of a defined provider (it need not be
        listed); window a positive integer, or null to remove the entry.
        Allowed during an engine run. Returns {model, window_entry}.
        """
        parts = binding.split_model_key(key) if isinstance(key, str) else None
        if parts is None:
            raise RequestError(400, "model: must be '<provider>/<model>'", "model")
        if window is not None and (isinstance(window, bool) or not isinstance(window, int) or window < 1):
            raise RequestError(400, "window: must be a positive integer or null", "window")
        config = await asyncio.to_thread(self.providers.config)
        self._provider_config(config, parts[0])
        await self._write({"kind": "window", "model": parts[1], "window": window}, field="window")
        self._windows.clear()
        config = await asyncio.to_thread(self.providers.config)
        return {"model": key, "window_entry": self._window_entry(config, parts[1])}

    async def save_settings(self, body: Any) -> dict[str, Any]:
        """
        POST /api/settings/ {revision, values} (change-3da86f31, FR-03): the
        whole draft, validated together and written once, or nothing.
        Returns the new view with saved (False when nothing differed) and
        notes (change-a4efecdd, FR-09): the problems of unchanged roles, of
        the planner and of the framework path.
        Raises SettingsError: 400 for another shape or invalid values, 409
        for a file that changed since revision (changed), a refused layout
        or a role change while an engine run is in progress.
        """
        def refuse(status: int, field: str, message: str, changed: bool = False) -> None:
            raise settings_service.SettingsError(status, [{"field": field, "message": message}], changed)

        if not isinstance(body, dict) or set(body) != {"revision", "values"}:
            refuse(400, "values", "the request must hold exactly revision and values")
        revision, draft = body["revision"], body["values"]
        if not isinstance(revision, str):
            refuse(400, "revision", "revision: must be a text")
        manifest = await asyncio.to_thread(self.manifest)
        now = await asyncio.to_thread(settings_service.view, self.project_root, manifest)
        if now["revision"] != revision:
            refuse(409, "revision", config_writer.REVISED, changed=True)
        if now["error"]:
            refuse(409, "values", now["error"])
        values, locked = now["values"], now["locked"]
        errors = settings_service.shape_errors(values, draft)
        if errors:
            raise settings_service.SettingsError(400, errors)
        listing = await self.models()
        errors = await asyncio.to_thread(settings_service.validate, manifest, values, locked, draft, listing)
        if errors:
            raise settings_service.SettingsError(400, errors)
        notes = await asyncio.to_thread(settings_service.notes, manifest, values, locked, draft, listing)
        changes = settings_service.changes(values, draft, now["defaults"], locked)
        if not changes:
            return {**now, "saved": False, "notes": notes}
        # the engine's roles are fixed during a run; other settings apply to the next one
        check = self._refuse_running if any(c["kind"] == "role" for c in changes) else None
        try:
            if check is not None:
                await asyncio.to_thread(check)
            await asyncio.to_thread(config_writer.apply_many, self.project_root, changes, check, revision)
        except RequestError as e:
            refuse(e.status, "roles", e.message)
        except config_writer.ConfigWriteError as e:
            raise settings_service.SettingsError(
                e.status, [{"field": settings_service.field_of(x["key"]), "message": x["message"]}
                           for x in e.errors], e.changed) from None
        self.providers.invalidate()
        self._windows.clear()
        view = await asyncio.to_thread(settings_service.view, self.project_root, manifest)
        return {**view, "saved": True, "notes": notes}

    async def load_model(self, key: Any, action: str) -> dict[str, Any]:
        """
        POST /api/chat/model/load and /unload {model}. 400 for a provider not of
        kind omlx; unload 409 while a running engine uses the model by its role
        binding. oMLX errors keep a 4xx status, else 502, with redacted text.
        Returns the new load object.
        """
        if not isinstance(key, str) or binding.split_model_key(key) is None:
            raise RequestError(400, "model: must be '<provider>/<model>'", "model")
        provider_name, model = binding.split_model_key(key)  # type: ignore[misc]
        config = await asyncio.to_thread(self.providers.config)
        pcfg = self._provider_config(config, provider_name)
        if pcfg.get("kind") != "omlx":
            raise RequestError(400, f"provider '{provider_name}' is not of kind omlx: no load or unload",
                               "model")
        if action == "unload":
            roles = binding.roles_of(config, provider_name, model)
            if roles:
                state = await asyncio.to_thread(engine_control.engine_state, paths.state_dir(self.project_root))
                if state.get("status") == "running":
                    raise RequestError(409, f"Unload refused: a running engine uses {model} as "
                                            f"{' and '.join(roles)}")
        try:
            provider, api_key = await self._omlx_key(provider_name, config)
        except ConfigError as e:
            raise RequestError(400, str(e), "model") from None
        call = omlx_admin.load if action == "load" else omlx_admin.unload
        try:
            status, _ = await self._omlx(call, pcfg.get("base_url"), api_key, model)
        except omlx_admin.OMLXAdminError as e:
            http = e.status if e.status is not None and 400 <= e.status < 500 else 502
            raise RequestError(http, self._omlx_error(provider, e)) from None
        finally:
            self._bound = None  # change-3a3db5d6 (FR-03): the next request lists the models again
        if action == "load":
            return {"state": "loaded", "error": None}
        return {"state": "unloading" if status == 202 else "unloaded", "error": None}

    # --- tool list (change-b6ea5352, FR-06) ---

    async def tool_list(self, session_id: str) -> dict[str, Any]:
        """GET /api/chat/tools: {tools: [{name, description, source}], notice, max_rounds}."""
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        config = await asyncio.to_thread(self.providers.config)
        manifest = await asyncio.to_thread(self.manifest)
        client = await self.mcp.ensure(config)
        toolset = await asyncio.to_thread(tools.ToolSet, self.project_root, manifest, client, self.hub)
        self._offered = toolset.offered
        listed = [{"name": t["function"]["name"], "description": t["function"].get("description") or "",
                   "source": "gui" if t["function"]["name"] in tools.GUI_TOOL_NAMES else "mcp"}
                  for t in toolset.offered]
        notice = f"Only the GUI tools are offered: {self.mcp.failure}" if self.mcp.failure else None
        return {"tools": listed, "notice": notice, "max_rounds": self.max_rounds(entry)}

    # --- replies ---

    def _check_idle(self, session_id: str) -> None:
        """RequestError 409 while a reply or a message action of the session runs (change-fba779c0)."""
        if session_id in self.running or session_id in self._acting:
            raise RequestError(409, f"session {session_id}: a reply is running")

    @staticmethod
    def _check_writable(entry: dict) -> None:
        """
        RequestError 409 for a write to an archived session (change-dc05ba17,
        FR-03): entry is the session's index entry.
        """
        if entry.get("archived") is True:
            raise RequestError(409, "The session is archived; restore it first")

    @staticmethod
    def _check_choice(model: Any, profile: Any) -> None:
        if model is not None and not isinstance(model, str):
            raise RequestError(400, "model: must be '<provider>/<model>'", "model")
        if profile is not None and not isinstance(profile, str):
            raise RequestError(400, "profile: must be a profile name", "profile")

    async def start(self, session_id: str, content: Any, model: str | None = None,
                    profile: str | None = None, origin: str | None = None,
                    review: str | None = None, settings: dict | None = None) -> str:
        """
        Validate, append the user message and start the reply. Returns the
        reply id. origin (change-81d5b289, FR-07 (c)): recorded on the
        message event when given ('review' for the review request).
        change-4ada53af (FR-06): review, the r-id of a commit-first request,
        recorded on the message event when given.
        change-6a18c2a1 (FR-05): settings, recorded in a settings event and
        the index entry directly before the message, once the session is
        claimed for this reply; a refused request records nothing.
        """
        if not isinstance(content, str) or not content.strip():
            raise RequestError(400, "content: must be a non-empty string", "content")
        self._check_choice(model, profile)

        def prepare(provider_name: str, model_name: str, chosen: profiles.Profile) -> None:
            event = {"type": "message", "role": "user", "content": content,
                     "model": {"provider": provider_name, "model": model_name},
                     "profile": chosen.name, "time": _now()}
            if origin:
                event["origin"] = origin
            if review:
                event["review"] = review  # change-4ada53af (FR-06)
            if settings:  # change-6a18c2a1 (FR-05)
                self.store.create(session_id, profile=chosen.name, model=event["model"])
                self.store.update(session_id, settings)
            self.store.append(session_id, event)

        return await self._begin(session_id, model, profile, prepare)

    async def regenerate(self, session_id: str, model: Any = None, profile: Any = None) -> str:
        """
        POST /api/chat/sessions/{id}/regenerate {model?, profile?}
        (change-fba779c0, FR-05): delete the reply group after the last
        visible user message and start a new reply on the visible history,
        without a new user message. 400 without a user message, 404 unknown
        session, 409 while a reply runs. Returns the reply id.
        """
        self._check_choice(model, profile)

        def prepare(provider_name: str, model_name: str, chosen: profiles.Profile) -> None:
            events = self._actionable(session_id)
            users = [i for i, e in enumerate(events) if _is_user(e)]
            if not users:
                raise RequestError(400, "regenerate: the session has no operator message")
            group = [e["id"] for e in events[users[-1] + 1:]]
            if group:
                self.store.delete(session_id, group)
                proposals.supersede_removed(self.store, session_id, group)  # change-b93e1a9b (FR-06)
            # change-b93e1a9b (FR-07): the entry names what writes the new reply
            entry = self.store.get(session_id) or {}
            changes: dict[str, Any] = {}
            ref = {"provider": provider_name, "model": model_name}
            if entry.get("model") != ref:
                changes["model"] = ref
            if entry.get("profile") != chosen.name:
                changes["profile"] = chosen.name
            if changes:
                self.store.update(session_id, changes)

        return await self._begin(session_id, model, profile, prepare)

    async def _choice(self, model: str | None, profile: str | None,
                      entry: dict) -> tuple[profiles.Profile, str, str]:
        """
        (profile, provider name, model name) of a reply of the session entry:
        the profile and model chosen, else the session's (change-c797fb0f,
        FR-06: one resolution and validation for start and reject).
        RequestError 400 for a profile or model that is not available.
        """
        chosen = self._profile(profile, entry)
        provider_name, model_name = await self._model(model, entry)
        return chosen, provider_name, model_name

    async def _begin(self, session_id: str, model: str | None, profile: str | None,
                     prepare: Callable[[str, str, profiles.Profile], None]) -> str:
        """
        The reply part of start and regenerate (change-fba779c0, FR-05):
        404 unknown session, 409 while a reply runs; choose profile and model,
        run prepare in a thread, then start the reply task. Returns the reply id.
        """
        entry = self.entry(session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        self._check_idle(session_id)
        self._check_writable(entry)  # change-dc05ba17 (FR-03)
        reply = secrets.token_hex(4)
        self.running[session_id] = reply  # before any await: one reply per session
        try:
            chosen, provider_name, model_name = await self._choice(model, profile, entry)  # change-c797fb0f
            await asyncio.to_thread(prepare, provider_name, model_name, chosen)
        except BaseException:
            self.running.pop(session_id, None)
            raise
        task = asyncio.create_task(self._run(session_id, reply, provider_name, model_name, chosen))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return reply

    # --- message actions (change-fba779c0, FR-03, FR-04) ---

    def _actionable(self, session_id: str) -> list[dict]:
        """The visible message and error events of a session, in file order."""
        events, _ = self.store.visible(session_id)
        return [e for e in events if e.get("type") in sessions.EVENT_ID_TYPES]

    @staticmethod
    def _event_id(body: dict) -> str:
        value = body.get("event")
        if not isinstance(value, str) or not value:
            raise RequestError(400, "event: must be an event id", "event")
        return value

    def _find(self, session_id: str, event_id: str) -> tuple[list[dict], int]:
        """(actionable events, index of event_id); RequestError 404 for an unknown or hidden id."""
        events = self._actionable(session_id)
        for i, e in enumerate(events):
            if e.get("id") == event_id:
                return events, i
        raise RequestError(404, f"event {event_id}: not found", "event")

    @staticmethod
    def _check_not_review_request(event: dict) -> None:
        """RequestError 400 for the review request message (change-81d5b289, FR-07 (c))."""
        if event.get("origin") == "review":
            raise RequestError(400, "a review request cannot be edited or deleted", "event")

    @staticmethod
    def reply_group(events: list[dict], index: int) -> list[str]:
        """
        The ids deleted with events[index] (change-fba779c0, FR-03): a user
        message and the events after it up to the next user message; for any
        other event, the events from after the preceding user message (or the
        session start) up to the next user message.
        """
        if _is_user(events[index]):
            start = index
        else:
            start = next((i + 1 for i in range(index - 1, -1, -1) if _is_user(events[i])), 0)
        end = next((i for i in range(index + 1, len(events)) if _is_user(events[i])), len(events))
        return [e["id"] for e in events[start:end]]

    async def _act(self, session_id: str, work: Callable[[], Any]) -> Any:
        """Run work in a thread for a known, idle session; no reply starts meanwhile."""
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None or entry.get("created") is None:
            raise RequestError(404, f"session {session_id}: not found")
        self._check_idle(session_id)
        self._check_writable(entry)  # change-dc05ba17 (FR-03)
        self._acting.add(session_id)
        try:
            return await asyncio.to_thread(work)
        finally:
            self._acting.discard(session_id)

    async def delete_event(self, session_id: str, body: dict) -> dict:
        """
        POST /api/chat/sessions/{id}/delete {event} (change-fba779c0, FR-03):
        delete the event's reply group, with the user message when the event
        is one. 404 unknown or hidden id, 409 while a reply runs. Returns the view.
        """
        event_id = self._event_id(body)

        def work() -> dict | None:
            events, index = self._find(session_id, event_id)
            self._check_not_review_request(events[index])  # change-81d5b289 (FR-07 (c))
            group = self.reply_group(events, index)
            self.store.delete(session_id, group)
            proposals.supersede_removed(self.store, session_id, group)  # change-b93e1a9b (FR-06)
            return self.view(session_id)

        return await self._act(session_id, work)

    async def edit(self, session_id: str, body: dict) -> dict:
        """
        POST /api/chat/sessions/{id}/edit {event} (change-fba779c0, FR-04): the
        event must be a visible user message (400 otherwise); it and every
        later visible message and error event are deleted. Returns
        {content, view}.
        """
        event_id = self._event_id(body)

        def work() -> dict:
            events, index = self._find(session_id, event_id)
            if not _is_user(events[index]):
                raise RequestError(400, f"event {event_id}: only an operator message can be edited", "event")
            self._check_not_review_request(events[index])  # change-81d5b289 (FR-07 (c))
            removed = [e["id"] for e in events[index:]]
            self.store.delete(session_id, removed)
            proposals.supersede_removed(self.store, session_id, removed)  # change-b93e1a9b (FR-06)
            return {"content": events[index].get("content") or "", "view": self.view(session_id)}

        return await self._act(session_id, work)

    # --- proposals (change-22173e83, FR-03, FR-08) ---

    def _recorder(self, session_id: str) -> Callable[[dict], str]:
        """
        The record callable of a reply's ToolSet: stores a valid proposal in the session.
        change-4ada53af (FR-06): a commit proposal made in reply to a
        commit-first request carries the request's review id.
        change-6a18c2a1 (FR-05): an audit-index proposal for the target of the
        session's audit_request carries the operator's auditor model.
        """
        def record(proposal: dict) -> str:
            if proposal.get("kind") == proposals.AUDIT_INDEX_KIND:
                proposal = self._with_auditor(session_id, proposal)
            if proposal.get("kind") == proposals.COMMIT_KIND:
                events, _ = self.store.visible(session_id)
                request = next((e for e in reversed(events) if _is_user(e)), None)
                if request is not None and request.get("origin") == COMMIT_FIRST and request.get("review"):
                    proposal = {**proposal, "review": request["review"]}
            return proposals.record(self.store, session_id, proposal)
        return record

    def _session_uuid(self, session_id: str) -> str | None:
        """change-78bead3c (FR-01): the uuid of the session's entry now, or None."""
        return (self.store.get(session_id) or {}).get("uuid") or None

    def _for_session(self, session_id: str, manifest: Any, args: dict) -> tuple[dict | None, list[str]]:
        """
        change-78bead3c (FR-01): (proposal, problems) of proposals.validate
        after the rule of proposals.for_session for this session. Blocking.
        """
        args, problem = proposals.for_session(self.project_root, manifest, args, self._session_uuid(session_id))
        return (None, [problem]) if problem else proposals.validate(self.project_root, manifest, args)

    def _audit_request(self, session_id: str, target: Any) -> dict | None:
        """change-6a18c2a1 (FR-05): the session's audit_request when it is for target, else None."""
        request = (self.store.get(session_id) or {}).get("audit_request")
        return request if isinstance(request, dict) and request.get("target") == target else None

    def _with_auditor(self, session_id: str, proposal: dict) -> dict:
        """
        change-6a18c2a1 (FR-05): an audit-index proposal with the model of the
        operator's audit start for its target (None: the reviewer role's
        model), also in the fields the card shows; without such a start the
        proposal keeps its own validated model.
        """
        request = self._audit_request(session_id, proposal.get("target"))
        if request is None:
            return proposal
        model = request.get("model")
        fields = {k: v for k, v in proposal["fields"].items() if k != "model"}
        return {**proposal, "model": model, "fields": {**fields, "model": model} if model else fields}

    @staticmethod
    def _proposal_id(proposal_id: Any) -> str:
        if not isinstance(proposal_id, str) or not proposals.PROPOSAL_ID.match(proposal_id):
            raise RequestError(404, f"proposal {proposal_id}: not found")
        return proposal_id

    @staticmethod
    def _session_of(body: dict) -> str:
        value = body.get("session")
        if not isinstance(value, str) or not value:
            raise RequestError(400, "session: must be a session id", "session")
        if not sessions.valid_id(value):
            raise RequestError(404, f"session {value}: not found", "session")
        return value

    def _pending(self, session_id: str, proposal_id: str) -> dict:
        """The pending proposal event; 404 unknown in the session, 409 not pending."""
        events, _ = self.store.visible(session_id)
        found = proposals.find(events, proposal_id)
        if found is None:
            raise RequestError(404, f"proposal {proposal_id}: not found in session {session_id}")
        current = proposals.state(events, proposal_id)
        if current != "pending":
            raise RequestError(409, f"proposal {proposal_id} is {current}, not pending")
        return found

    async def accept(self, proposal_id: str, body: dict) -> dict:
        """
        POST /api/proposals/{id}/accept {session} (FR-08): validate again (the
        workspace may have changed), write (services/writer.py) and append the
        accepted decision. 404 unknown proposal or session, 409 not pending or
        while a reply of the session runs, 422 invalid now (error lists the
        problems) or a linter ERROR (writer.WriteError with findings; nothing
        stays written, the proposal stays pending). Returns {path, uuid,
        warnings, status_reset, linked, linked_session, view}.

        change-b93e1a9b: the second validation runs inside the writer lock
        (FR-01), so a concurrent accept or direct edit in another session
        waits. A proposal for a new work item links the session to the chosen
        uuid only when the session's kind is new (FR-04); linked is that uuid
        and linked_session the session, else both None.
        change-78bead3c (FR-01): the validation inside the lock applies the
        rule of proposals.for_session, so a proposal recorded without a uuid
        before the session was linked is written to the session's work item.
        """
        proposal_id = self._proposal_id(proposal_id)
        session_id = self._session_of(body)
        kind0 = await asyncio.to_thread(lambda: self._pending(session_id, proposal_id)["proposal"].get("kind"))
        if kind0 == proposals.DISPOSITIONS_KIND:  # change-af917615 (FR-06): sessions open before the write
            from services import audits as audits_service
            try:
                return await self._accept_dispositions(session_id, proposal_id)
            except (audits_service.AuditError, tasks_service.TaskError) as e:
                raise RequestError(422 if e.status in (400, 404) else e.status,
                                   "Proposal no longer valid: " + e.message) from None

        def work() -> dict:
            if self._pending(session_id, proposal_id)["proposal"].get("kind") == proposals.COMMIT_KIND:
                return self._accept_commit(session_id, proposal_id)  # change-4ada53af (FR-05, FR-06)
            kind = self._pending(session_id, proposal_id)["proposal"].get("kind")
            if kind in proposals.NEW_KINDS:  # change-af917615 (FR-04, FR-06, FR-07)
                return self._accept_new_kind(session_id, proposal_id, kind)
            manifest = self.manifest()
            raw: dict = {}

            def validate() -> dict:  # change-b93e1a9b (FR-01): inside writer.LOCK
                raw.update(self._pending(session_id, proposal_id)["proposal"])
                # change-78bead3c (FR-01): the session's work item as it is now
                proposal, problems = self._for_session(session_id, manifest, {
                    key: raw.get(key) for key in ("op", "uuid", "doc", "fields", "groups", "summary")})
                if problems:
                    raise RequestError(422, "Proposal no longer valid: " + "; ".join(problems))
                return proposal

            entry0 = self.store.get(session_id) or {}
            row_key = (entry0.get("task_row") if entry0.get("kind") == "new" and not entry0.get("uuid")
                       else None)
            if isinstance(row_key, str) and row_key:  # change-af917615 (FR-04)
                result = self._apply_linking_row(manifest, proposal_id, validate, row_key)
            else:
                result = writer.apply(self.project_root, manifest, None, proposal_id, validate=validate)
            proposals.decide(self.store, session_id, proposal_id, "accepted", path=result["path"],
                             warnings=result["warnings"])
            linked = None
            entry = self.store.get(session_id) or {}
            if raw.get("uuid") is None and entry.get("kind") == "new" and not entry.get("uuid"):
                self.store.update(session_id, {"uuid": result["uuid"]})
                linked = result["uuid"]
            return {"path": result["path"], "uuid": result["uuid"], "warnings": result["warnings"],
                    "status_reset": result["status_reset"], "linked": linked,
                    "linked_session": session_id if linked else None,
                    "view": self.view(session_id, fresh=True)}

        return await self._act(session_id, work)

    # --- task register and audits (change-af917615) ---

    def _apply_linking_row(self, manifest: Any, proposal_id: str, validate: Callable[[], dict],
                           row_key: str) -> dict:
        """
        FR-04: writer.apply's steps under one hold of writer.LOCK, and, when
        the proposal creates a new work item, the new UUID written into the
        task register row of row_key with the linked status. A row that is
        not linked is reported in the result's warnings (change-a0ffeb1d,
        FR-06); the document stays written. Blocking.
        """
        with writer.LOCK:
            proposal = validate()
            result = writer.apply_locked(self.project_root, manifest, proposal, proposal_id,
                                         datetime.date.today(), None, writer.LINTER_TIMEOUT, None)
            if proposal.get("uuid") is None:
                try:
                    reason = tasks_service.link_locked(self.project_root, manifest, row_key, result["uuid"])
                except Exception as e:  # noqa: BLE001 - the document stays written; the row is reported
                    reason = f"{type(e).__name__}: {e}"
                if reason:
                    log.warning("task register row %s not linked to %s: %s", row_key, result["uuid"], reason)
                    result["warnings"] = [*result["warnings"], f"The register row was not linked: {reason}"]
        self.publish("state", {"areas": ["tasks"]})
        return result

    def _accept_new_kind(self, session_id: str, proposal_id: str, kind: str) -> dict:
        """
        Accept a task, dispositions or audit-index proposal (FR-04, FR-06,
        FR-07): validated again and applied by services/tasks.py or
        services/audits.py; the accepted decision names the written file.
        RequestError 422 when the proposal is no longer valid. Blocking.
        Returns {path, kind, result, view}.
        """
        raw = self._pending(session_id, proposal_id)["proposal"]
        manifest = self.manifest()
        if kind == proposals.TASK_KIND:
            result = self._accept_task(raw, manifest)
            path = tasks_service.TASK_REL
        elif kind == proposals.AUDIT_INDEX_KIND:
            result = self._accept_audit_index(raw, manifest)
            path = result["index"]
        else:
            raise RequestError(422, f"proposal {proposal_id}: kind {kind} cannot be accepted here")
        proposals.decide(self.store, session_id, proposal_id, "accepted", path=path)
        # change-6a18c2a1 (FR-05): the audit runs, so the start is answered
        if kind == proposals.AUDIT_INDEX_KIND and self._audit_request(session_id, raw.get("target")) is not None:
            self.store.update(session_id, {"audit_request": None})
        return {"path": path, "kind": kind, "result": result, "view": self.view(session_id, fresh=True)}

    def _accept_task(self, raw: dict, manifest: Any) -> dict:
        """FR-04: append the proposed row (and record the audit disposition of audit_ref) under writer.LOCK."""
        work = items_service.items(self.project_root, manifest)
        with writer.LOCK:
            proposal, problems = proposals.validate_task(self.project_root, manifest, {
                key: raw.get(key) for key in ("item", "status", "references", "audit_ref", "summary")})
            if problems:
                raise RequestError(422, "Proposal no longer valid: " + "; ".join(problems))
            try:
                out = tasks_service.add_locked(self.project_root, manifest.task_register, proposal["item"],
                                               proposal["status"], proposal["references"], work)
            except tasks_service.TaskError as e:
                raise RequestError(e.status, e.message, e.field) from None
            if proposal.get("audit_ref"):
                self._record_task_disposition(proposal["audit_ref"], out["row"]["key"])
        self.publish("state", {"areas": ["tasks"]})
        return {"row": out["row"]}

    def _record_task_disposition(self, audit_ref: str, row_key: str) -> None:
        """FR-06: the audit disposition task of audit_ref with ref the new row's key; writer.LOCK held."""
        from services import audits as audits_service  # local: change-af917615 (FR-06)
        report, finding = audits_service.check_ref(self.project_root, audit_ref)
        audits_service.dispose_locked(self.project_root, report, finding, "task", None, f"task:{row_key}")

    def _check_dispositions(self, raw: dict, manifest: Any) -> dict:
        proposal, problems = proposals.validate_dispositions(self.project_root, {
            "report": raw.get("report"), "items": raw.get("items")})
        if not problems and manifest.task_register is None and any(
                i["action"] == "task" for i in proposal["items"]):
            problems = ["task: the governance model defines no task register"]
        if problems:
            raise RequestError(422, "Proposal no longer valid: " + "; ".join(problems))
        return proposal

    async def _accept_dispositions(self, session_id: str, proposal_id: str) -> dict:
        """
        FR-06: accept a dispositions proposal. The issue items' sessions are
        opened first (each seeded with the finding, as POST
        /api/audits/issue does); then, under one writer.LOCK hold, the task
        rows are appended and every disposition is recorded in one write of
        the report, in the proposal's order. 422 when the proposal is no
        longer valid (nothing recorded). Returns {path, kind, result, view}.

        change-a0ffeb1d (FR-06): the checks of the write run once under
        writer.LOCK before any session is opened. Each opened session is
        recorded with the proposal at once, and a second Accept after a
        refused write reuses it while it exists. The session is busy for the
        whole accept, so two Accepts at once open nothing twice.
        """
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None or entry.get("created") is None:
            raise RequestError(404, f"session {session_id}: not found")
        self._check_idle(session_id)
        self._check_writable(entry)
        self._acting.add(session_id)
        try:
            return await self._dispositions(session_id, proposal_id)
        finally:
            self._acting.discard(session_id)

    async def _dispositions(self, session_id: str, proposal_id: str) -> dict:
        """The steps of _accept_dispositions."""
        from services import audits as audits_service
        manifest = await asyncio.to_thread(self.manifest)

        def check() -> tuple[dict, dict, dict, dict[str, str]]:
            raw = dict(self._pending(session_id, proposal_id)["proposal"])
            with writer.LOCK:
                proposal = self._check_dispositions(raw, manifest)
                if any(i["action"] == "task" for i in proposal["items"]):
                    tasks_service.read(self.project_root)  # an unreadable register refuses the write too
                view = audits_service.report(self.project_root, proposal["report"])
            earlier = proposals.opened(self.store.visible(session_id)[0], proposal_id)
            return raw, proposal, view, {f: s for f, s in earlier.items() if self.store.get(s) is not None}

        raw, proposal, view, opened = await asyncio.to_thread(check)
        for item in proposal["items"]:
            if item["action"] == "issue" and item["finding"] not in opened:
                finding = audits_service.finding_of(view, item["finding"])
                out = await self.send("new", f"{audits_service.ISSUE_TEXT}\n\n"
                                      f"{audits_service.finding_text(view, finding)}")
                opened[item["finding"]] = out["session"]
                await asyncio.to_thread(proposals.record_opened, self.store, session_id, proposal_id,
                                        item["finding"], out["session"])

        def work() -> dict:
            work_items = items_service.items(self.project_root, manifest)
            with writer.LOCK:
                current = self._check_dispositions(raw, manifest)
                entries = []
                for item in current["items"]:
                    ref = None
                    if item["action"] == "issue":
                        ref = f"session:{opened[item['finding']]}" if item["finding"] in opened else None
                    elif item["action"] == "task":
                        rules = manifest.task_register
                        shown = item["finding"].replace("|", "\\|")  # change-9dac8a16 (FR-01): one table cell
                        out = tasks_service.add_locked(
                            self.project_root, rules, item["item"], rules.initial,
                            f"{Path(current['report']).name} {shown}", work_items)
                        ref = f"task:{out['row']['key']}"
                    entries.append((item["finding"], item["action"], item.get("reason"), ref))
                audits_service.dispose_many_locked(self.project_root, current["report"], entries)
            proposals.decide(self.store, session_id, proposal_id, "accepted", path=current["report"])
            self.publish("state", {"areas": ["tasks", "audits"]})
            return {"path": current["report"], "kind": proposals.DISPOSITIONS_KIND,
                    "result": {"opened": opened}, "view": self.view(session_id, fresh=True)}

        return await asyncio.to_thread(work)

    async def audit_issue(self, report: Any, finding: Any) -> dict:
        """
        POST /api/audits/issue (FR-06): a new session seeded with the
        finding; the disposition issue is recorded with ref session:<id>.
        Returns send()'s result with the report view.
        """
        from services import audits as audits_service
        view = await asyncio.to_thread(audits_service.report, self.project_root, report)
        if view["status"] != "open":
            raise audits_service.AuditError(409, f"report {report}: the audit is closed", "report")
        audits_service.check_recordable(view)  # change-a0ffeb1d (FR-06): before a session is opened
        f = audits_service.finding_of(view, finding)
        out = await self.send("new", f"{audits_service.ISSUE_TEXT}\n\n{audits_service.finding_text(view, f)}")
        out["report"] = await asyncio.to_thread(audits_service.dispose, self.project_root, view["path"], f["id"],
                                                "issue", None, f"session:{out['session']}")
        self.publish("state", {"areas": ["audits"]})
        return out

    async def audit_task(self, report: Any, finding: Any) -> dict:
        """POST /api/audits/task (FR-06): the Project session asked to word the finding as a register entry."""
        from services import audits as audits_service
        view = await asyncio.to_thread(audits_service.report, self.project_root, report)
        if view["status"] != "open":
            raise audits_service.AuditError(409, f"report {report}: the audit is closed", "report")
        f = audits_service.finding_of(view, finding)
        text = audits_service.TASK_TEXT.format(ref=f"{view['path']} {f['id']}")
        return await self.send(sessions.PROJECT, f"{text}\n\n{audits_service.finding_text(view, f)}")

    async def audit_ask(self, report: Any) -> dict:
        """POST /api/audits/ask (FR-06): the Project session asked for dispositions of the open findings."""
        from services import audits as audits_service
        view = await asyncio.to_thread(audits_service.report, self.project_root, report)
        if view["status"] != "open":
            raise audits_service.AuditError(409, f"report {report}: the audit is closed", "report")
        open_findings = [f for f in view["findings"] if not f["disposition"]]
        if not open_findings:
            raise audits_service.AuditError(409, f"report {report}: every finding has a disposition", "report")
        body = "\n\n".join(audits_service.finding_text(view, f) for f in open_findings)
        return await self.send(sessions.PROJECT, f"{audits_service.ASK_TEXT}\n\n{body}")

    async def audit_start(self, target: Any, model: Any = None) -> dict:
        """
        POST /api/audits/start {target, model?} (FR-07): 409 while the engine
        runs, when the target item is paused or when audit-index.md is left
        in the state folder; else the target's session (the Project session
        for 'project') is asked for the audit index with propose_audit_index.
        Returns send()'s result. change-6a18c2a1 (FR-05): the start is
        recorded as the session's audit_request, so the chosen model does not
        depend on the planner passing it.
        """
        from services import audits as audits_service
        target = audits_service.check_target(target)
        if model in (None, ""):
            model = None
        elif not isinstance(model, str) or not proposals_model_name(model):
            raise audits_service.AuditError(400, "model: not a model name", "model")

        def check() -> str:
            manifest = self.manifest()
            if target != "project" and items_service.find(
                    items_service.items(self.project_root, manifest), target) is None:
                raise audits_service.AuditError(404, f"work item {target}: not found", "target")
            refusal = audits_service.start_refusal(self.project_root, manifest, target)
            if refusal:
                raise audits_service.AuditError(409, refusal, "target")
            return audits_service.index_request(self.project_root, manifest, target, model)
        text = await asyncio.to_thread(check)
        return await self.send(sessions.PROJECT if target == "project" else target, text,
                               {"audit_request": {"target": target, "model": model}})

    def _accept_audit_index(self, raw: dict, manifest: Any) -> dict:
        """
        FR-07: under writer.LOCK, validate the audit index again, check the
        start refusals, write <state_dir>/audit-index.md and the audit task
        file and start the audit run (engine_control.start(audit=True)) with
        the proposal's model, default the reviewer role's model, for worker
        and reviewer. A failed start removes both files (RequestError 409).
        The process is reaped by a daemon thread. Blocking.
        """
        from services import audits as audits_service
        with writer.LOCK:
            target, items, model, problems = audits_service.check_index(
                self.project_root, manifest, raw.get("target"), raw.get("items"), raw.get("model"))
            if problems:
                raise RequestError(422, "Proposal no longer valid: " + "; ".join(problems))
            refusal = audits_service.start_refusal(self.project_root, manifest, target)
            if refusal:
                raise RequestError(409, refusal)
            chosen = model or audits_service.default_model(self.project_root)
            index, task = audits_service.write_start_files(self.project_root, target, items)
            try:
                record, proc = engine_control.start(self.project_root, mode="loop", task=str(task),
                                                    worker_model=chosen, reviewer_model=chosen,
                                                    python=sys.executable, audit=True)
            except Exception as e:  # noqa: BLE001 - nothing of the start stays
                for path in (index, task):
                    path.unlink(missing_ok=True)
                raise RequestError(409, f"audit start: {e}") from None
            threading.Thread(target=proc.wait, name=f"audit-run-{proc.pid}", daemon=True).start()
        self.publish("state", {"areas": ["engine", "audits"]})
        root = Path(self.project_root).resolve()
        return {"index": index.relative_to(root).as_posix(), "task": task.relative_to(root).as_posix(),
                "record": record, "model": chosen}

    async def send(self, target: str, text: str, settings: dict | None = None) -> dict:
        """
        change-af917615 (FR-04 to FR-08): open the session of target ('new':
        a new session with settings recorded in a settings event and its
        index entry; 'project': the Project session; else a work item UUID:
        its session) and send text as the operator's message with the
        session's model and profile. For a new session the model and profile
        are checked before the session is created. Returns {session, title,
        uuid, kind, reply}. RequestError as start() and open_item() give.
        change-6a18c2a1 (FR-05): the settings of an existing session are
        recorded by start().
        """
        if target == "new":
            profile, binding_ = await asyncio.to_thread(self.defaults)
            await self._choice(None, None, {"profile": profile, "model": binding_})
            entry, _ = await asyncio.to_thread(self.open_new)
            if settings:
                def store() -> dict:
                    self.store.append(entry["id"], {"type": "settings", **settings})
                    return self.store.update(entry["id"], dict(settings))
                entry = await asyncio.to_thread(store)
        elif target == sessions.PROJECT:
            entry = await asyncio.to_thread(self.entry, sessions.PROJECT)
        else:
            entry, _ = await asyncio.to_thread(self.open_item, target)
        reply = await self.start(entry["id"], text, settings=settings if target != "new" else None)
        entry = await asyncio.to_thread(self.entry, entry["id"]) or entry
        return {"session": entry["id"], "title": entry.get("title"), "uuid": entry.get("uuid"),
                "kind": entry.get("kind"), "reply": reply}

    # --- commit proposals (change-4ada53af, FR-05, FR-06) ---

    def _proposal_model(self, session_id: str, proposal_id: str) -> str:
        """'<provider>:<model>' of the reply that recorded the proposal, else of the session."""
        events, _ = self.store.visible(session_id)
        index = next((i for i, e in enumerate(events) if e.get("type") == "proposal"
                      and isinstance(e.get("proposal"), dict) and e["proposal"].get("id") == proposal_id), None)
        model = None
        for e in reversed(events[:index] if index is not None else events):
            if isinstance(e.get("model"), dict) and e["model"].get("model"):
                model = e["model"]
                break
        if model is None:
            entry = self.store.get(session_id) or {}
            model = entry.get("model") if isinstance(entry.get("model"), dict) else None
        if not model:
            return "unknown"
        return f"{model.get('provider') or 'unknown'}:{model.get('model')}"

    def _accept_commit(self, session_id: str, proposal_id: str) -> dict:
        """
        Accept a commit proposal (FR-05): validate again, commit with the
        planner trailer and record the hash; with an open linked review,
        commit and approve under one hold of writer.LOCK (FR-06). Blocking.
        Returns {hash, approved, view}. change-a0ffeb1d (FR-03): with an open
        review, 409 unless the paths are exactly the review's uncommitted
        documents; checked first, so that a document committed meanwhile is
        named, and again inside the lock.
        """
        raw = self._pending(session_id, proposal_id)["proposal"]
        review_id = raw.get("review")
        events, _ = self.store.visible(session_id)
        review = reviews.find(events, review_id) if isinstance(review_id, str) else None
        linked = review is not None and reviews.state(events, review_id) == reviews.OPEN
        if linked:
            self._check_review_paths(review, raw.get("paths"))
        proposal, problems = proposals.validate_commit(self.project_root, {
            "paths": raw.get("paths"), "message": raw.get("message")})
        if problems:
            raise RequestError(422, "Proposal no longer valid: " + "; ".join(problems))
        trailer = f"Co-Authored-By: planner ({self._proposal_model(session_id, proposal_id)})"
        approved = False
        if linked:
            result = self._approve_locked(session_id, review_id, review["uuid"], review["stage"],
                                          commit_first=(proposal["paths"], proposal["message"], trailer),
                                          proposal_id=proposal_id)
            h = result.get("hash")
            approved = result["state"] == "approved"
        else:
            try:
                h = git_service.commit(self.project_root, proposal["paths"], proposal["message"], trailer)
            except git_service.GitError as e:
                raise RequestError(422, f"commit failed: {e}") from None
            proposals.decide(self.store, session_id, proposal_id, "accepted", hash=h)
        self.publish("state", {"areas": ["git"]})
        return {"hash": h, "approved": approved, "view": self.view(session_id, fresh=True)}

    def _check_review_paths(self, review: dict, paths: Any) -> None:
        """409 unless paths are exactly the review's uncommitted documents, as sets (change-a0ffeb1d, FR-03)."""
        needed = set(self._review_paths(review["uuid"], review["stage"]))
        given = set(paths or [])
        if given == needed:
            return
        parts = [f"{label}: {', '.join(sorted(found))}" for label, found in
                 (("missing", needed - given), ("in excess", given - needed)) if found]
        raise RequestError(409, "the proposal does not name exactly the review's uncommitted documents; "
                                f"use Commit first again ({'; '.join(parts)})", "paths")

    def _review_paths(self, uuid: str, stage: str) -> list[str]:
        """The uncommitted stage documents of uuid as repository-relative paths (FR-06). Blocking."""
        root = self.project_root
        manifest = self.manifest()
        found = items_service.item(root, manifest, uuid)
        if found is None:
            raise RequestError(404, f"work item {uuid}: not found", "uuid")
        prefix = items_service._git_prefix(root)
        if prefix is None:
            raise RequestError(409, "the project is not in a git repository")
        dirty = items_service.dirty_paths(root, prefix)
        docs = [d["path"].replace("\\", "/") for d in found.get("documents") or [] if d.get("stage") == stage]
        return [prefix + p for p in docs if p in dirty]

    async def commit_first_request(self, body: dict) -> dict:
        """
        POST /api/reviews/commit-first {session, review} (FR-06): sends, in
        the review's session, the request for a commit proposal of exactly
        the review's uncommitted stage documents, with origin 'commit-first'
        and the review id. 404 unknown session or review, 409 review not
        open, no uncommitted stage document, or while a reply runs. Returns
        {reply}.
        """
        session_id = self._session_of(body)
        review_id = body.get("review")

        def work() -> list[str]:
            events, _ = self.store.visible(session_id)
            review = reviews.find(events, review_id) if isinstance(review_id, str) else None
            if review is None:
                raise RequestError(404, f"review {review_id}: not found in session {session_id}", "review")
            if reviews.state(events, review_id) != reviews.OPEN:
                raise RequestError(409, f"review {review_id} is {reviews.state(events, review_id)}, not open",
                                   "review")
            found = self._review_paths(review["uuid"], review["stage"])
            if not found:
                raise RequestError(409, "the stage documents are committed; use Approve", "review")
            return found

        found = await self._act(session_id, work)
        text = "\n".join([COMMIT_FIRST_TEXT, *[f"- {p}" for p in found]])
        return {"reply": await self.start(session_id, text, body.get("model"), body.get("profile"),
                                          origin=COMMIT_FIRST, review=review_id)}

    def list_proposals(self, query: Any) -> dict:
        """
        GET /api/proposals?state=pending[&uuid=][&path=] (change-b93e1a9b,
        FR-02): {proposals} across all sessions, newest first. 400 for another
        state or a malformed uuid. Blocking: run in a thread.
        """
        state_ = query.get("state", "pending")
        if state_ != "pending":
            raise RequestError(400, "state: only 'pending' is listed", "state")
        uuid = query.get("uuid") or None
        if uuid is not None and not proposals.UUID.match(uuid):
            raise RequestError(400, "uuid: must be 8 lowercase hex characters", "uuid")
        path = query.get("path") or None
        listed = proposals.pending_all(self.store, self.project_root, self.manifest(), uuid=uuid, path=path)
        # change-94f50b11 (FR-03): running while a reply of the proposal's session runs
        running = set(self.running)
        return {"proposals": [{**p, "running": p["session"] in running} for p in listed]}

    @staticmethod
    def _from_yaml(body: dict) -> dict:
        """fields and groups of an edit given as YAML texts, parsed (change-b93e1a9b, FR-03)."""
        out = dict(body)

        def parse(text: Any, where: str) -> Any:
            try:
                return writer.parse_value(text)
            except writer.EditError as e:
                raise RequestError(400, e.message.replace("value:", f"{where}:", 1), where) from None

        if body.get("fields") is not None:
            out["fields"] = parse(body["fields"], "fields")
            if out["fields"] is None:
                out["fields"] = {}
        if body.get("groups") is not None:
            if not isinstance(body["groups"], dict):
                raise RequestError(400, "groups: must be an object of YAML texts", "groups")
            out["groups"] = {str(k): parse(v, f"groups.{k}") for k, v in body["groups"].items()}
        return out

    async def edit_proposal(self, proposal_id: str, body: dict) -> dict:
        """
        POST /api/proposals/{id}/edit {session, fields?, groups?, format?}
        (change-b93e1a9b, FR-03, FR-04-02): the pending proposal's fields and
        groups are replaced by those given, validated (400 with every
        problem) and recorded as a new proposal with origin operator and
        summary 'Edited by the operator: <original summary>' that supersedes
        the original. 404 unknown, 409 not pending or while a reply runs.
        Returns {proposal, view}. With format 'yaml' (the Documents screen's
        text areas), fields is a YAML text and each value of groups is a
        YAML text, parsed here (400 naming the part that does not parse).
        """
        proposal_id = self._proposal_id(proposal_id)
        session_id = self._session_of(body)
        body = dict(body)
        if body.get("format") not in (None, "yaml"):
            raise RequestError(400, "format: must be 'yaml' or left out", "format")
        if body.get("format") == "yaml":
            body = self._from_yaml(body)
        for key in ("fields", "groups"):
            if key in body and body[key] is not None and not isinstance(body[key], dict):
                raise RequestError(400, f"{key}: must be an object", key)

        def work() -> dict:
            raw = self._pending(session_id, proposal_id)["proposal"]
            if raw.get("kind") in proposals.NEW_KINDS:  # change-af917615: accepted or rejected only
                raise RequestError(400, f"a {raw.get('kind')} proposal cannot be edited; accept or reject it")
            if raw.get("kind") == proposals.COMMIT_KIND:  # change-4ada53af (FR-05): the message only
                proposal, problems = proposals.validate_commit(self.project_root, {
                    "paths": raw.get("paths"), "message": body.get("message")})
                if problems:
                    raise RequestError(400, "Edit not valid: " + "; ".join(problems), "message")
                if raw.get("review"):
                    proposal["review"] = raw["review"]
                pid = proposals.record(self.store, session_id, proposal, origin="operator",
                                       supersedes=[proposal_id])
                view = self.view(session_id)
                found = proposals.find(view["events"], pid) if view else None
                return {"proposal": found["proposal"] if found else None, "view": view}
            args = {key: raw.get(key) for key in ("op", "uuid", "doc", "fields", "groups")}
            for key in ("fields", "groups"):
                if body.get(key) is not None:
                    args[key] = body[key]
            args["summary"] = proposals.edited_summary(str(raw.get("summary") or ""))
            proposal, problems = self._for_session(session_id, self.manifest(), args)  # change-78bead3c (FR-01)
            if problems:
                raise RequestError(400, "Edit not valid: " + "; ".join(problems), "groups")
            pid = proposals.record(self.store, session_id, proposal, origin="operator",
                                   supersedes=[proposal_id])
            view = self.view(session_id)
            found = proposals.find(view["events"], pid) if view else None
            return {"proposal": found["proposal"] if found else None, "view": view}

        return await self._act(session_id, work)

    async def reject(self, proposal_id: str, body: dict) -> str:
        """
        POST /api/proposals/{id}/reject {session, reason, model?, profile?}
        (FR-08): append the rejected decision, then start a reply as POST
        .../messages does with the operator message 'Proposal <p-id>
        rejected: <reason>'. 400 missing reason, 404 unknown proposal or
        session, 409 not pending or while a reply runs. Returns the reply id.
        change-c797fb0f (FR-06): after the 404 and 409 checks and before the
        decision, the reply's model and profile are resolved and validated as
        start() does; on a failure the same 400 is raised and nothing is
        appended.
        """
        proposal_id = self._proposal_id(proposal_id)
        session_id = self._session_of(body)
        reason = body.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise RequestError(400, "reason: required", "reason")
        reason = reason.strip()
        model, profile = body.get("model"), body.get("profile")
        self._check_choice(model, profile)
        # change-c797fb0f (FR-06): 404 and 409 first, as before; then the reply's model and profile
        await self._act(session_id, lambda: self._pending(session_id, proposal_id))
        entry = await asyncio.to_thread(self.entry, session_id)
        if entry is None:
            raise RequestError(404, f"session {session_id}: not found")
        await self._choice(model, profile, entry)

        def work() -> None:
            self._pending(session_id, proposal_id)
            proposals.decide(self.store, session_id, proposal_id, "rejected", reason=reason)

        await self._act(session_id, work)
        return await self.start(session_id, f"Proposal {proposal_id} rejected: {reason}", model, profile)

    # --- reviews and approvals (change-6e97d1c0) ---

    def _assessor(self, session_id: str) -> Callable[[dict], str]:
        """The assess callable of a reply's ToolSet: records an assessment of this session's open review."""
        return lambda arguments: reviews.record_assessment(self.store, session_id, arguments)

    # change-81d5b289 (FR-03, FR-04): review binding and superseding

    def _stale_reason(self, manifest: Any, review: dict, work: dict | None = None,
                      report: Any = None) -> str | None:
        """
        Why an open review no longer stands, or None: reviews.NOT_NEEDED when
        its work item is gone or its stage is not in the item's approvals,
        else reviews.changed against the current binding. work: a fresh
        result of items_service.items (computed when None), never the cache.
        Blocking.
        """
        uuid, stage = review.get("uuid"), review.get("stage")
        if work is None and report is not None:  # change-4ada53af (FR-07, O-07): no second scan
            work_item, approvals = self._approvals_of(manifest, report, uuid)
            if work_item is None or stage not in approvals:
                return reviews.NOT_NEEDED
            return reviews.changed(review, reviews.binding_of(self.project_root, manifest, {"uuid": uuid},
                                                              stage, report))
        work = work if work is not None else items_service.items(self.project_root, manifest)
        found = items_service.find(work, uuid) if isinstance(uuid, str) else None
        if found is None or stage not in found["approvals"]:
            return reviews.NOT_NEEDED
        return reviews.changed(review, reviews.binding_of(self.project_root, manifest, found, stage, report))

    def _approvals_of(self, manifest: Any, report: Any, uuid: Any) -> tuple[Any, list[str]]:
        """
        (stages WorkItem, approvals) of uuid from a stages.scan report, as
        items() computes them (change-4ada53af, FR-07, O-07); (None, []) for
        an unknown item. Blocking.
        """
        work_item = report.work_items.get(uuid) if isinstance(uuid, str) else None
        if work_item is None:
            return None, []
        closed = bool(work_item.documents) and all(d.closed for d in work_item.documents)
        engine = engine_control.engine_state(paths.state_dir(self.project_root),
                                             project_root=self.project_root)  # as items(): change-ee853b77 (FR-01)
        return work_item, items_service.approval_stages(manifest, work_item, closed, engine,
                                                        lambda: engine_control.runs(self.project_root))

    @staticmethod
    def _unless_locked(fn: Callable[[], Any], default: Any = None) -> Any:
        """
        fn() holding writer.LOCK when it is free; default, without calling
        fn, while an approval or a write holds it (change-4ada53af, FR-07,
        audit-81d5b289 F-01).
        """
        if not writer.LOCK.acquire(blocking=False):
            return default
        try:
            return fn()
        finally:
            writer.LOCK.release()

    def _supersede(self, session_id: str, review_id: str, reason: str) -> None:
        """Append a supersede event unless the review is no longer open (under the store lock)."""
        with self.store._lock:
            events, _ = self.store.visible(session_id)
            if reviews.state(events, review_id) == reviews.OPEN:
                reviews.supersede(self.store, session_id, review_id, reason)

    def _supersede_changed(self, session_id: str) -> tuple[Any, Any] | None:
        """
        FR-04 (a): supersede each open review of the session whose content
        changed or whose stage no longer needs approval. Nothing is read when
        the session has no open review. Blocking.
        change-4ada53af (FR-07): skipped (None) while writer.LOCK is held;
        otherwise one stages.scan, whose (manifest, report) is returned for
        the view's status (O-07).
        """
        events, _ = self.store.visible(session_id)
        pending = [r for rid, r in reviews.reviews_by_id(events).items()
                   if reviews.state(events, rid) == reviews.OPEN]
        if not pending:
            return None

        def check() -> tuple[Any, Any]:
            manifest = self.manifest()
            report = stages.scan(str(self.project_root), manifest)
            for review in pending:
                reason = self._stale_reason(manifest, review, None, report)
                if reason:
                    self._supersede(session_id, review["id"], reason)
            return manifest, report

        return self._unless_locked(check)

    @staticmethod
    def _uuid_stage(body: dict) -> tuple[str, str]:
        uuid, stage = body.get("uuid"), body.get("stage")
        if not isinstance(uuid, str) or not sessions.UUID_PATTERN.match(uuid):
            raise RequestError(404, f"work item {uuid}: not found", "uuid")
        if not isinstance(stage, str) or not stage:
            raise RequestError(400, "stage: must be a stage id", "stage")
        return uuid, stage

    async def open_review(self, body: dict) -> tuple[int, dict]:
        """
        POST /api/reviews {uuid, stage} (FR-02): the stage must be in the work
        item's approvals (400; 404 unknown item). The item's planner session is
        opened as open_item does; an open review of that stage in it is
        returned (200). Otherwise a review event is appended and, when a planner
        model is configured and no reply of the session runs, a reply starts
        with the request message. Returns (201 or 200, {session, review,
        reply?, error?}); error says why no reply started.
        change-81d5b289 (FR-04 (b), FR-07 (c)): an open review whose content
        changed is superseded and a new review opened (201); the request
        message carries origin 'review'.
        change-ed2e387d (FR-01): an archived session gives 409 before any
        read or write of reviews; nothing is appended and no reply starts.
        """
        uuid, stage = self._uuid_stage(body)

        def work() -> tuple[int, dict]:
            manifest = self.manifest()
            found = items_service.item(self.project_root, manifest, uuid)  # fresh: no cache
            if found is None:
                raise RequestError(404, f"work item {uuid}: not found", "uuid")
            if stage not in found["approvals"]:
                raise RequestError(400, f"{uuid} {stage}: the stage does not need approval; "
                                        f"stages that do: {', '.join(found['approvals']) or 'none'}", "stage")
            entry, _ = self.open_item(uuid)
            self._check_writable(entry)  # change-ed2e387d (FR-01): archived: 409, nothing appended
            with self.store._lock:
                events, _ = self.store.visible(entry["id"])
                existing = reviews.open_review(events, uuid, stage)
            if existing is not None:
                # change-81d5b289 (FR-04 (b)): a changed open review is superseded and a new one opened
                # change-4ada53af (FR-07, F-01): not while writer.LOCK is held (an approval runs)
                def stale() -> str | None:
                    found_reason = self._stale_reason(manifest, existing)
                    if found_reason:
                        self._supersede(entry["id"], existing["id"], found_reason)
                    return found_reason
                reason = self._unless_locked(stale)
                if reason is None:
                    return 200, {"session": entry, "review": existing}
            saved = entry.get("model") or self.providers.planner()[0]
            review = reviews.build_review(self.project_root, manifest, found, stage, planner=bool(saved))
            with self.store._lock:  # a second request for the same stage meanwhile
                events, _ = self.store.visible(entry["id"])
                existing = reviews.open_review(events, uuid, stage)
                if existing is not None:
                    return 200, {"session": entry, "review": existing}
                reviews.record_review(self.store, entry["id"], review)
            return 201, {"session": self.store.get(entry["id"]) or entry, "review": review}

        status, out = await asyncio.to_thread(work)
        if status != 201 or not out["review"]["planner"] or out["session"]["id"] in self.running:
            return status, out
        review = out["review"]
        try:
            out["reply"] = await self.start(out["session"]["id"],
                                            reviews.request_message(stage, uuid, review["id"]),
                                            origin="review")  # change-81d5b289 (FR-07 (c))
        except RequestError as e:  # the review stays open; the operator can ask in the chat
            out["error"] = e.message
        return status, out

    def _open_review_of(self, session_id: str, review_id: Any, uuid: str, stage: str) -> dict:
        """The open review review_id of the session naming uuid and stage; 404 unknown, 409 otherwise."""
        events, _ = self.store.visible(session_id)
        if not isinstance(review_id, str) or not reviews.REVIEW_ID.match(review_id):
            raise RequestError(404, f"review {review_id}: not found in session {session_id}", "review")
        review = reviews.find(events, review_id)
        if review is None:
            raise RequestError(404, f"review {review_id}: not found in session {session_id}", "review")
        current = reviews.state(events, review_id)
        if current != reviews.OPEN:
            raise RequestError(409, f"review {review_id} is {current}, not open", "review")
        if review.get("uuid") != uuid or review.get("stage") != stage:
            raise RequestError(409, f"review {review_id} is the review of {review.get('stage')} of "
                                    f"{review.get('uuid')}, not of {stage} of {uuid}", "review")
        return review

    async def approve(self, body: dict) -> dict:
        """
        POST /api/approvals {uuid, stage, session, review} (FR-04, FR-05): the
        operator's Approve of an open review. 404 unknown session or review,
        409 review not open or not of that uuid and stage, while a reply of
        the session runs, or the stage no longer needs approval; 422 linter
        ERROR on the status change (WriteError) or approve.py failed
        (ApprovalError 422 with its output; the status change undone, the
        approval event failed, the review open). Returns {message,
        status_set, view}. change-81d5b289 (FR-04 (c)): 409 when the
        review's content changed or its stage no longer needs approval; the
        review is superseded, approve.py is not run and nothing is written.
        """
        uuid, stage = self._uuid_stage(body)
        session_id = self._session_of(body)
        review_id = body.get("review")
        commit_message = body.get("commit_message")  # change-4ada53af (FR-06, NFR-06)
        if commit_message is not None and (not isinstance(commit_message, str) or not commit_message.strip()):
            raise RequestError(400, "commit_message: a non-empty commit message is required", "commit_message")

        def work() -> dict:
            self._open_review_of(session_id, review_id, uuid, stage)
            commit_first = None
            if commit_message is not None:
                found = self._review_paths(uuid, stage)
                if not found:
                    raise RequestError(409, "the stage documents are committed; use Approve", "review")
                commit_first = (found, commit_message.strip(), None)
            result = self._approve_locked(session_id, review_id, uuid, stage, commit_first=commit_first)
            if result["state"] != "approved":
                raise approvals_service.ApprovalError(
                    422, reviews.first_line(result["message"]) or "approve.py failed", result["message"])
            out = {"message": result["message"], "status_set": result["status_set"],
                   "view": self.view(session_id, fresh=True)}
            if result.get("hash"):
                out["hash"] = result["hash"]
            return out

        out = await self._act(session_id, work)
        # change-6e97d1c0 amendment 1: ai/approvals.yaml is outside the hub's
        # watched areas, and an approval without a status write (prompt,
        # accept) changes nothing else there; this state event renews the
        # cached work items and dashboard and refreshes the open screens.
        self.publish("state", {"areas": ["workspace"]})
        return out

    def _approve_locked(self, session_id: str, review_id: str, uuid: str, stage: str, *,
                        commit_first: tuple | None = None, proposal_id: str | None = None) -> dict:
        """
        approvals.approve with the review check (change-81d5b289, FR-04 (c))
        and the approval event; change-4ada53af (FR-06): commit_first is
        passed on, and the accepted decision of proposal_id is appended as
        soon as the commit exists (change-a0ffeb1d, FR-03: in on_commit, so
        a later failure does not lose it). Blocking. Returns approve()'s result.
        """
        manifest = self.manifest()

        def check() -> None:
            """Inside writer.LOCK: the review is open and its content unchanged (change-81d5b289, FR-04 (c))."""
            review = self._open_review_of(session_id, review_id, uuid, stage)
            reason = self._stale_reason(manifest, review)
            if reason:
                self._supersede(session_id, review_id, reason)
                if reason == reviews.NOT_NEEDED:  # change-4ada53af (FR-07, O-06): nothing to review again
                    raise RequestError(409, f"review {review_id} is superseded: {reason}", "review")
                raise RequestError(409, f"review {review_id} is superseded: {reason}; "
                                        f"open a new review with Review and approve", "review")
            if proposal_id is not None and commit_first is not None:  # change-a0ffeb1d (FR-03)
                self._check_review_paths(review, commit_first[0])

        def committed(commit: str) -> None:
            """change-a0ffeb1d (FR-03): directly after the commit, before any later step."""
            if proposal_id is not None:
                proposals.decide(self.store, session_id, proposal_id, "accepted", hash=commit)
            self.publish("state", {"areas": ["git"]})

        result = approvals_service.approve(self.project_root, manifest, uuid, stage, check=check,
                                           commit_first=commit_first, on_commit=committed)
        reviews.record_approval(self.store, session_id, review_id, result["state"], result["message"],
                                result["status_set"], result["status_undone"])  # change-81d5b289 (FR-08)
        if commit_first is not None:
            self.publish("state", {"areas": ["git"]})
        return result

    async def _append(self, session_id: str, event: dict) -> None:
        await asyncio.to_thread(self.store.append, session_id, event)

    async def _run(self, session_id: str, reply: str, provider_name: str, model: str,
                   profile: profiles.Profile) -> None:
        provider = None
        model_ref = {"provider": provider_name, "model": model}
        try:
            config = self.providers.config()
            # off the loop: make_provider may block (change-6f872f37, audit-e534ddb0 F-01)
            provider = await asyncio.to_thread(self.providers.provider, provider_name, config)
            manifest = await asyncio.to_thread(self.manifest)
            client = await self.mcp.ensure(config)
            notice = self.mcp.take_notice()
            if notice:
                await self._append(session_id, {"type": "error", "text": notice, "time": _now()})
            toolset = await asyncio.to_thread(tools.ToolSet, self.project_root, manifest, client, self.hub,
                                              self._recorder(session_id),  # change-22173e83 (FR-01)
                                              self._assessor(session_id),  # change-6e97d1c0 (FR-03)
                                              lambda: self._session_uuid(session_id))  # change-78bead3c (FR-01)
            self._offered = toolset.offered  # change-b6ea5352 (FR-06, FR-11)
            window = await self.window(provider_name, model)
            entry = self.entry(session_id) or {"kind": sessions.kind_of(session_id)}
            limit = self.max_rounds(entry)  # change-b6ea5352 (FR-03)
            rounds = 0
            while True:
                offer = toolset.offered if rounds < limit else None
                # change-b6ea5352 (FR-11): the offered schemas count in the estimate
                built = await asyncio.to_thread(self._build, session_id, entry, profile, window, manifest, offer,
                                                target=model_ref)  # change-c174aa0a (FR-04)
                messages = built["messages"]
                if offer is None and messages and messages[-1].get("role") == "tool":
                    last = dict(messages[-1])
                    last["content"] = (last.get("content") or "") + ROUND_LIMIT_NOTE.format(n=limit)
                    messages = messages[:-1] + [last]
                text, reasoning, calls, stats, native = await self._stream(
                    session_id, reply, provider, model, messages, offer, profile.sampling)
                base = {"type": "message", "role": "assistant", "content": text,
                        "reasoning": reasoning or None, "stats": stats, "model": model_ref,
                        "profile": profile.name}
                if native is not None:
                    base["native"] = native  # change-c174aa0a (FR-04)
                if calls and offer:
                    await self._append(session_id, {**base, "tool_calls": [
                        {"id": c.id, "name": c.name, "arguments": c.arguments} for c in calls],
                        "time": _now()})
                    for call in calls:
                        result = await toolset.dispatch(call.name, call.arguments)
                        await self._append(session_id, {
                            "type": "message", "role": "tool", "tool_call_id": call.id,
                            "name": call.name, "content": result, "time": _now()})
                    rounds += 1
                    continue
                await self._append(session_id, {**base, "time": _now()})
                if not text.strip():  # change-78bead3c (FR-02): calls were asked for after the round limit
                    reason = NO_ANSWER_LIMIT.format(n=limit) if calls else NO_ANSWER_EMPTY
                    await self._append(session_id, {"type": "error", "text": reason, "time": _now()})
                break
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 - every failure becomes an error event
            text = f"{type(e).__name__}: {e}"
            if provider is not None and hasattr(provider, "redact"):
                text = provider.redact(text)  # NFR-02
            log.warning("chat reply %s in session %s failed: %s", reply, session_id, text)
            try:
                await self._append(session_id, {"type": "error", "text": text, "time": _now()})
            except Exception:  # noqa: BLE001 - the event still ends the reply in the browser
                log.warning("chat reply %s: the error event could not be written", reply)
        finally:
            self.running.pop(session_id, None)
        self.publish("chat.message", {"session": session_id, "reply": reply})

    async def _stream(self, session_id: str, reply: str, provider: Any, model: str,
                      messages: list[dict], offer: list[dict] | None,
                      sampling: dict) -> tuple[str, str, list, dict | None, list[dict] | None]:
        """
        One streamed reply, published as chat.delta events: (text, reasoning,
        tool calls, stats, native), native from the done event (change-c174aa0a,
        FR-04).
        """
        text: list[str] = []
        reasoning: list[str] = []
        calls: list = []
        stats = None
        native = None
        async for event in provider.stream(model, messages, offer, sampling=sampling or None):
            data: dict[str, Any] = {"session": session_id, "reply": reply, "kind": event.kind}
            if event.kind == "text":
                text.append(event.text)
                data["text"] = event.text
            elif event.kind == "reasoning":
                reasoning.append(event.text)
                data["text"] = event.text
            elif event.kind == "tool_call" and event.tool_call is not None:
                calls.append(event.tool_call)
                data["tool_call"] = {"id": event.tool_call.id, "name": event.tool_call.name,
                                     "arguments": event.tool_call.arguments}
            elif event.kind == "done":
                stats = event.stats
                native = getattr(event, "native", None)
                continue
            else:
                continue
            self.publish("chat.delta", data)
        return "".join(text), "".join(reasoning), calls, stats, native

    async def close(self) -> None:
        """Cancel running replies and close the MCP client (application cleanup)."""
        for task in list(self._tasks):
            task.cancel()
        for task in list(self._tasks):
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        await self.mcp.close()

