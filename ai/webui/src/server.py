#!/usr/bin/env python3
"""
AI-G&O web GUI server (design-7d400678 §3.0 to §6.0; change-12dc7ae4).

One asyncio process per project (CON-02, design §3.2). The project root is
three levels above this file (<root>/ai/webui/src/server.py). The server
binds 127.0.0.1 only (CON-04), creates a session token held only in memory,
prints the address with the token and opens it in the browser.

Routes:
    GET /                       the shell page with the token in a meta tag
    GET /static/<file>          files of ai/webui/static/
    GET /plugins/<id>/<file>    .js and .css files of a plugin folder
    GET /api/shell              project, governance model, address, screens
    GET /api/events             Server-Sent Events (events.py)
    /api/chat/...               planner chat (change-e534ddb0; chat/, _add_chat_routes)
    /api/proposals/...          proposal decisions (change-22173e83; _add_chat_routes)
    POST /api/docs/{uuid}/{kind}  direct edit of a document group (change-b93e1a9b;
                                _add_chat_routes, matched before the docs plugin's routes)
    POST /api/reviews           open a review card (change-6e97d1c0; _add_chat_routes)
    POST /api/approvals         approve an open review (change-6e97d1c0; _add_chat_routes)
    /api/chat/roles, /api/chat/planner-default, /api/chat/context-window
                                model settings in ai/config.yaml (change-b5ecda1f; _add_chat_routes)
    POST /api/chat/sessions/{id}/archive, /remove
                                archive, restore and permanent delete of a session
                                (change-d94195f2; _add_chat_routes)
    POST /api/chat/start-new    start the Project session new; the earlier conversation
                                is archived (change-41d4378e FR-03; _add_chat_routes)
    POST /api/reviews/commit-first
                                ask the planner for a commit proposal of a review's
                                uncommitted documents (change-4ada53af FR-06; _add_chat_routes:
                                reviews and replies belong to the chat service, not to a plugin)
    /api/<id>/...               plugin routes (plugins.py)

Every request passes the security middleware (security.py, design §6.0).

Start: ai/webui/start [--no-browser]
"""

from __future__ import annotations

import argparse
import asyncio
import html
import os
import secrets
import socket
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Callable

SRC_DIR = Path(os.path.abspath(__file__)).parent
# CON-02: <root>/ai/webui/src/server.py; symlinks are not resolved, so a
# project that links ai/webui/ in is served as itself.
PROJECT_ROOT = SRC_DIR.parents[2]
STATIC_DIR = SRC_DIR.parent / "static"
PLUGINS_DIR = SRC_DIR / "plugins"
CORE_SRC = SRC_DIR.parents[1] / "core" / "src"

for _p in (str(SRC_DIR), str(CORE_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:  # FR-08: a clear message when the interpreter lacks aiohttp
    from aiohttp import web
except ImportError:
    web = None  # type: ignore[assignment]

import yaml  # noqa: E402

import paths  # noqa: E402
from manifest import ManifestError, load_manifest, locate_manifest  # noqa: E402

if web is not None:
    import events  # noqa: E402
    import plugins as plugin_loader  # noqa: E402
    import security  # noqa: E402
    from chat.runner import ChatService, RequestError  # noqa: E402  change-e534ddb0
    from providers import ConfigError  # noqa: E402  change-b6ea5352
    from services import activity  # noqa: E402  change-3a3db5d6 (FR-02)
    from services import writer  # noqa: E402  change-b93e1a9b (FR-09)
    from services.writer import EditError, WriteError  # noqa: E402  change-22173e83, change-b93e1a9b
    from services.approvals import ApprovalError  # noqa: E402  change-6e97d1c0

HOST = "127.0.0.1"  # CON-04, design §6.0: never 0.0.0.0
DEFAULT_PORT = 8731
PORT_ATTEMPTS = 20
TOKEN_PLACEHOLDER = "__AIGO_TOKEN__"
CONTENT_TYPES = {
    ".html": "text/html",
    ".js": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

if web is not None:
    HUB_KEY = web.AppKey("hub", events.EventHub)
    PLUGINS_KEY = web.AppKey("plugins", list)
    CHAT_KEY = web.AppKey("chat", ChatService)  # change-e534ddb0


class StartError(Exception):
    """A reason the server refuses to start; the message is one line."""


# --- start checks (FR-02) ---

def check_project(root: Path) -> None:
    """Refuse a folder that is not a downstream project or has no governance model."""
    if not (root / "ai" / "workspace").is_dir():
        raise StartError(f"not a downstream project (CON-03): no {root / 'ai' / 'workspace'}/ directory")
    try:
        load_manifest(locate_manifest(str(root / "ai" / "governance")))
    except ManifestError as e:
        raise StartError(str(e)) from e


def read_port(root: Path) -> int:
    """webui.port from ai/config.yaml, default 8731; a missing file means defaults."""
    config = root / "ai" / "config.yaml"
    prefix = "configuration error (ai/config.yaml)"
    if not config.is_file():
        return DEFAULT_PORT
    try:
        data = yaml.safe_load(config.read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        first = (str(e).splitlines() or [type(e).__name__])[0]
        raise StartError(f"{prefix}: cannot be read: {first}") from e
    if not isinstance(data, dict):
        raise StartError(f"{prefix}: must be a mapping")
    webui = data.get("webui")
    if webui is None:
        return DEFAULT_PORT
    if not isinstance(webui, dict):
        raise StartError(f"{prefix}: webui: must be a mapping")
    port = webui.get("port", DEFAULT_PORT)
    if not isinstance(port, int) or isinstance(port, bool) or not 1024 <= port <= 65535:
        raise StartError(f"{prefix}: webui.port: must be an integer from 1024 to 65535, got {port!r}")
    return port


# --- port (FR-03) ---

def port_free(port: int) -> bool:
    """True when HOST:port can be bound now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # as aiohttp binds
        try:
            s.bind((HOST, port))
        except OSError:
            return False
    return True


def choose_port(start: int, probe: Callable[[int], bool] = port_free,
                attempts: int = PORT_ATTEMPTS) -> int:
    """webui.port, or the next free port above it (up to `attempts` ports)."""
    last = min(start + attempts - 1, 65535)
    for port in range(start, last + 1):
        if probe(port):
            return port
    raise StartError(f"no free port from {start} to {last} on {HOST}")


# --- git area (change-94f50b11, FR-06) ---

def git_area(root: Path) -> list[Path] | None:
    """
    The watched paths of the area 'git' (change-94f50b11, FR-06): HEAD,
    index, packed-refs and refs/ of the repository's git dir, from
    'git rev-parse --absolute-git-dir' run once in the project root at
    start; None when the project is not in git or git cannot run.
    """
    try:
        proc = subprocess.run(["git", "-C", str(root), "rev-parse", "--absolute-git-dir"],
                              capture_output=True, text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    out = proc.stdout.strip()
    if proc.returncode != 0 or not out:
        return None
    git_dir = Path(out)
    return [git_dir / "HEAD", git_dir / "index", git_dir / "packed-refs", git_dir / "refs"]


# --- application (FR-03) ---

def _content_type(path: Path) -> str:
    return CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream")


def _file_response(path: Path) -> "web.Response":
    ctype = _content_type(path)
    charset = "utf-8" if ctype.startswith("text/") or ctype == "application/json" else None
    return web.Response(body=path.read_bytes(), content_type=ctype, charset=charset)


def create_app(project_root: Path, token: str, port: int, *,
               plugins_dir: Path | None = None) -> "web.Application":
    """Build the application; raises PluginError for an invalid plugin."""
    root = Path(project_root)
    loaded = plugin_loader.load_plugins(plugins_dir if plugins_dir is not None else PLUGINS_DIR)
    by_id = {p.id: p for p in loaded}
    address = f"http://{HOST}:{port}/"

    areas: dict = {
        "workspace": root / "ai" / "workspace",
        "tasks": root / "ai" / "task.md",
        "engine": paths.state_dir(root),
        "config": root / "ai" / "config.yaml",
        "chat": root / "ai" / "chat",
    }
    git_paths = git_area(root)  # change-94f50b11 (FR-06): once at start; no area outside git
    if git_paths is not None:
        areas["git"] = git_paths
    hub = events.EventHub(areas, resolvers={"engine": lambda: paths.state_dir(root)})  # change-1577d969
    recorder = activity.Recorder()  # change-3a3db5d6 (FR-02): in memory, empty at each start
    app = web.Application(middlewares=[security.make_middleware(token, port),
                                       activity.middleware(recorder, hub.publish)])
    app.on_response_prepare.append(security.add_security_headers)
    app[HUB_KEY] = hub
    app[PLUGINS_KEY] = loaded
    events.install(app, hub)

    async def index(request: web.Request) -> web.Response:
        page = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        page = page.replace(TOKEN_PLACEHOLDER, html.escape(token, quote=True))
        return web.Response(text=page, content_type="text/html", charset="utf-8")

    async def static(request: web.Request) -> web.Response:
        name = request.match_info["name"]
        for entry in STATIC_DIR.iterdir():
            if entry.name == name and entry.is_file() and not name.startswith("."):
                return _file_response(entry)
        raise web.HTTPNotFound()

    async def plugin_static(request: web.Request) -> web.Response:
        plugin = by_id.get(request.match_info["id"])
        path = plugin.static_file(request.match_info["name"]) if plugin else None
        if path is None:
            raise web.HTTPNotFound()
        return _file_response(path)

    async def shell(request: web.Request) -> web.Response:
        try:
            manifest = load_manifest(locate_manifest(str(root / "ai" / "governance")))
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response({
            "project": root.name,
            "model": {"name": manifest.name, "version": manifest.version},
            "address": address,
            "screens": [{"id": p.id, "label": p.label, "order": p.order,
                         "screen": f"/plugins/{p.id}/{p.screen}"} for p in loaded],
        })

    app.router.add_get("/", index)
    app.router.add_get("/static/{name}", static)
    app.router.add_get("/plugins/{id}/{name}", plugin_static)
    app.router.add_get("/api/shell", shell)
    app.router.add_get("/api/events", hub.handle)

    _add_chat_routes(app, ChatService(root, hub.publish, hub))  # change-e534ddb0

    # change-1577d969: hub for FR-05; change-3a3db5d6 (FR-02): the activity recorder
    ctx = plugin_loader.PluginContext(root, hub.publish, hub, recorder)
    for plugin in loaded:
        if plugin.register is None:
            continue
        sub = web.Application()
        try:
            plugin.register(sub, ctx)
        except Exception as e:
            raise plugin_loader.PluginError(
                f"plugin {plugin.folder}: routes: register failed: {type(e).__name__}: {e}") from e
        app.add_subapp(f"/api/{plugin.id}/", sub)
    return app


# --- planner chat (change-e534ddb0; design §5.2, §8.0) ---

def _error(message: str, status: int, field: str | None = None) -> "web.Response":
    """design §5.1: {error, field?} with a 4xx or 5xx status."""
    body = {"error": message}
    if field:
        body["field"] = field
    return web.json_response(body, status=status)


def _add_chat_routes(app: "web.Application", chat: "ChatService") -> None:
    """
    The chat is part of the shell, not a screen plugin (change-e534ddb0, FR-09):

        GET  /api/chat/sessions[?q=]             entries, newest first
        POST /api/chat/sessions                  {kind: item, uuid} or {kind: new}
        GET  /api/chat/sessions/{id}             session, events, warnings, status, reply
        POST /api/chat/sessions/{id}/messages    {content, model?, profile?} -> 202 {reply}
        GET  /api/chat/models[?refresh=1]        providers and their models, planner, notice;
                                                 refresh=1 builds the providers again (change-94f50b11, FR-08)
        GET  /api/chat/profiles                  profiles, default, error, custom, accepted
        GET  /api/chat/context?session=&model=   {estimate, window}

    change-b6ea5352 (work item 2b2a), JSON POSTs under the security middleware:

        POST /api/chat/profiles                  {action, name, new_name, prompt, sampling}
        POST /api/chat/sessions/{id}/settings    {custom?, max_rounds?, model?} (model: change-94f50b11, FR-07)
        GET  /api/chat/model?model=&session=     model information and oMLX load state
        POST /api/chat/model/load                {model}
        POST /api/chat/model/unload              {model}
        GET  /api/chat/tools?session=            tools offered, MCP notice, round limit

    change-fba779c0 (work item 2b2b, message actions):

        POST /api/chat/sessions/{id}/delete      {event} -> the new view
        POST /api/chat/sessions/{id}/edit        {event} -> {content, view}
        POST /api/chat/sessions/{id}/regenerate  {model?, profile?} -> 202 {reply}

    change-22173e83 (work item 2c1, design §5.2, FR-08):

        POST /api/proposals/{id}/accept          {session} -> {path, uuid, warnings, status_reset,
                                                 linked, view}; 422 {error, findings} on a linter ERROR
        POST /api/proposals/{id}/reject          {session, reason, model?, profile?} -> 202 {reply}

    change-b93e1a9b (work item 2c2, design §5.2):

        GET  /api/proposals?state=pending[&uuid=][&path=]
                                                 {proposals} across all sessions, newest first (FR-02);
                                                 each with running (change-94f50b11, FR-03)
        POST /api/proposals/{id}/edit            {session, fields?, groups?} -> {proposal, view} (FR-03)
        POST /api/docs/{uuid}/{kind}             {path, group, value: <YAML text>} -> {path, warnings,
                                                 status_reset, view}; 400 {error, field, problems},
                                                 409 closed, 422 {error, findings} (FR-09)

    The last is registered here, before the plugin sub-applications, so it
    is matched before the docs plugin's GET routes under /api/docs/.

    change-4ada53af (FR-06):

        POST /api/reviews/commit-first           {session, review, model?, profile?} -> 202 {reply}:
                                                 asks the planner for a commit proposal of the
                                                 review's uncommitted stage documents. It is here,
                                                 not in a plugin, because reviews and replies
                                                 belong to the chat service of this module.

    change-6e97d1c0 (work item 2d, design §5.2, §7.4):

        POST /api/reviews                        {uuid, stage} -> 201 {session, review, reply?, error?},
                                                 200 for the open review of that stage (FR-02)
        POST /api/approvals                      {uuid, stage, session, review} -> {message, status_set,
                                                 view}; 422 {error, message} when approve.py fails,
                                                 422 {error, findings} on a linter ERROR (FR-04)

    change-b5ecda1f (design §7.11, §8.1), JSON POSTs under the security middleware:

        GET  /api/chat/roles                     {roles, source, planner_default, engine_running} (FR-03)
        GET  /api/chat/bound                     {planner, worker, reviewer, notices}: the bound models with
                                                 their load state (change-3a3db5d6 FR-03)
        POST /api/chat/roles                     {role, model} -> roles; 409 while an engine run is in
                                                 progress (FR-03)
        POST /api/chat/planner-default           {model} -> roles; writes webui.planner (FR-04)
        POST /api/chat/context-window            {model, window} -> {model, window_entry}; window null
                                                 removes the entry (FR-05)

    change-d94195f2 (operator request R-07, FR-04), JSON POSTs under the security middleware:

        GET  /api/chat/sessions?archived=1[&q=]  the archived sessions only
        POST /api/chat/sessions/{id}/archive     {archived: true|false} -> the entry; 400 field
                                                 archived for another value; 409 refusals (FR-03)
        POST /api/chat/sessions/{id}/remove      -> {removed: id}; 409 unless archived (FR-03)

    change-3a3db5d6, JSON POSTs under the security middleware:

        POST /api/chat/summary                   {} -> {session, event}: the project summary, posted
                                                 to the Project session without a model call; 409
                                                 while a reply of that session runs (FR-01)

    change-41d4378e (FR-03), a JSON POST under the security middleware:

        POST /api/chat/start-new                 {} -> {archived: entry}: the conversation of the
                                                 Project session as an archived session; the body's
                                                 content is not used; 409 refusals (FR-02). Not
                                                 below /sessions/{id}: the route has no variable part

    Services run in threads or as tasks, so the poller is not blocked; the
    route handlers read the service from app[CHAT_KEY].
    """
    app[CHAT_KEY] = chat

    async def cleanup(_app: "web.Application") -> None:
        await _app[CHAT_KEY].close()

    app.on_cleanup.append(cleanup)

    def service(request: web.Request) -> "ChatService":
        return request.app[CHAT_KEY]

    async def guarded(fn):
        try:
            return await fn()
        except RequestError as e:
            return _error(e.message, e.status, e.field)
        except ManifestError as e:
            return _error(str(e), 500)
        except ConfigError as e:  # change-b6ea5352: ai/config.yaml cannot be used; no key in the text
            return _error(f"Configuration: {e}", 500)
        except WriteError as e:  # change-22173e83 (FR-06): every write of the accept is undone
            return web.json_response({"error": e.message, "findings": e.findings}, status=e.status)
        except ApprovalError as e:  # change-6e97d1c0 (FR-04): refused, or approve.py failed
            body = {"error": e.message}
            if e.output is not None:
                body["message"] = e.output
            return web.json_response(body, status=e.status)
        except EditError as e:  # change-b93e1a9b (FR-09): refused before any write
            body = {"error": e.message, "problems": e.problems}
            if e.field:
                body["field"] = e.field
            return web.json_response(body, status=e.status)

    async def json_body(request: web.Request) -> dict:
        try:
            body = await request.json()
        except (ValueError, UnicodeDecodeError):
            raise RequestError(400, "the request body must be a JSON object") from None
        if not isinstance(body, dict):
            raise RequestError(400, "the request body must be a JSON object")
        return body

    async def list_sessions(request: web.Request) -> web.Response:
        async def go():
            # change-d94195f2 (FR-04): archived=1 lists the archived sessions
            entries = await asyncio.to_thread(service(request).list_sessions, request.query.get("q"),
                                              request.query.get("archived") == "1")
            return web.json_response({"sessions": entries})
        return await guarded(go)

    async def create_session(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            chat_ = service(request)
            if body.get("kind") == "item":
                entry, created = await asyncio.to_thread(chat_.open_item, body.get("uuid"))
            elif body.get("kind") == "new":
                entry, created = await asyncio.to_thread(chat_.open_new)
            else:
                raise RequestError(400, "kind: must be 'item' or 'new'", "kind")
            return web.json_response({"session": entry, "created": created},
                                     status=201 if created else 200)
        return await guarded(go)

    async def one_session(request: web.Request) -> web.Response:
        async def go():
            session_id = request.match_info["id"]
            view = await asyncio.to_thread(service(request).view, session_id)
            if view is None:
                raise RequestError(404, f"session {session_id}: not found")
            return web.json_response(view)
        return await guarded(go)

    async def post_message(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            reply = await service(request).start(request.match_info["id"], body.get("content"),
                                                 body.get("model"), body.get("profile"))
            return web.json_response({"reply": reply}, status=202)
        return await guarded(go)

    async def models(request: web.Request) -> web.Response:
        async def go():
            # change-94f50b11 (FR-08): refresh=1 calls Providers.invalidate() before listing
            return web.json_response(await service(request).models(request.query.get("refresh") == "1"))
        return await guarded(go)

    async def profiles_(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await asyncio.to_thread(service(request).profile_listing))
        return await guarded(go)

    # --- change-b6ea5352 (FR-01 to FR-06) ---

    async def change_profile(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await asyncio.to_thread(service(request).change_profile, body))
        return await guarded(go)

    async def session_settings(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).settings(request.match_info["id"], body))
        return await guarded(go)

    async def model_info(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await service(request).model_info(
                request.query.get("session") or None, request.query.get("model") or None))
        return await guarded(go)

    def model_action(action: str):
        async def handler(request: web.Request) -> web.Response:
            async def go():
                body = await json_body(request)
                return web.json_response(await service(request).load_model(body.get("model"), action))
            return await guarded(go)
        return handler

    async def tool_list(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await service(request).tool_list(request.query.get("session", "")))
        return await guarded(go)

    # --- change-d94195f2 (FR-04) ---

    async def archive_session(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            archived = body.get("archived")
            if not isinstance(archived, bool):
                raise RequestError(400, "archived: must be true or false", "archived")
            return web.json_response(await service(request).archive(request.match_info["id"], archived))
        return await guarded(go)

    async def remove_session(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await service(request).remove(request.match_info["id"]))
        return await guarded(go)

    # --- change-fba779c0 (FR-03 to FR-05) ---

    async def delete_event(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).delete_event(request.match_info["id"], body))
        return await guarded(go)

    async def edit_event(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).edit(request.match_info["id"], body))
        return await guarded(go)

    async def regenerate(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            reply = await service(request).regenerate(request.match_info["id"], body.get("model"),
                                                      body.get("profile"))
            return web.json_response({"reply": reply}, status=202)
        return await guarded(go)

    # --- change-22173e83 (FR-08) ---

    async def accept_proposal(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).accept(request.match_info["id"], body))
        return await guarded(go)

    async def reject_proposal(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            reply = await service(request).reject(request.match_info["id"], body)
            return web.json_response({"reply": reply}, status=202)
        return await guarded(go)

    # --- change-b93e1a9b (FR-02, FR-03, FR-09) ---

    async def list_proposals(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await asyncio.to_thread(service(request).list_proposals,
                                                             dict(request.query)))
        return await guarded(go)

    async def edit_proposal(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).edit_proposal(request.match_info["id"], body))
        return await guarded(go)

    async def edit_document(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            chat_ = service(request)

            def work() -> dict:
                return writer.edit_direct(chat_.project_root, chat_.manifest(), request.match_info["uuid"],
                                          request.match_info["kind"], body)

            return web.json_response(await asyncio.to_thread(work))
        return await guarded(go)

    # --- change-6e97d1c0 (FR-02, FR-04) ---

    async def open_review(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            status, out = await service(request).open_review(body)
            return web.json_response(out, status=status)
        return await guarded(go)

    async def approve(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).approve(body))
        return await guarded(go)

    async def commit_first(request: web.Request) -> web.Response:  # change-4ada53af (FR-06)
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).commit_first_request(body), status=202)
        return await guarded(go)

    # --- change-b5ecda1f (FR-03 to FR-05) ---

    async def roles(request: web.Request) -> web.Response:
        async def go():
            return web.json_response(await asyncio.to_thread(service(request).roles))
        return await guarded(go)

    async def set_role(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).set_role(body.get("role"), body.get("model")))
        return await guarded(go)

    async def planner_default(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).set_planner_default(body.get("model")))
        return await guarded(go)

    async def context_window(request: web.Request) -> web.Response:
        async def go():
            body = await json_body(request)
            return web.json_response(await service(request).set_context_window(body.get("model"),
                                                                               body.get("window")))
        return await guarded(go)

    async def bound(request: web.Request) -> web.Response:  # change-3a3db5d6 (FR-03)
        async def go():
            return web.json_response(await service(request).bound_models())
        return await guarded(go)

    async def summary(request: web.Request) -> web.Response:  # change-3a3db5d6 (FR-01)
        async def go():
            await json_body(request)
            return web.json_response(await service(request).summarise())
        return await guarded(go)

    async def start_new(request: web.Request) -> web.Response:  # change-41d4378e (FR-03)
        async def go():
            await json_body(request)
            return web.json_response(await service(request).start_new())
        return await guarded(go)

    async def context_use(request: web.Request) -> web.Response:
        async def go():
            session_id = request.query.get("session", "")
            return web.json_response(await service(request).context_use(
                session_id, request.query.get("model") or None))
        return await guarded(go)

    app.router.add_get("/api/chat/sessions", list_sessions)
    app.router.add_post("/api/chat/sessions", create_session)
    app.router.add_get("/api/chat/sessions/{id}", one_session)
    app.router.add_post("/api/chat/sessions/{id}/messages", post_message)
    app.router.add_get("/api/chat/models", models)
    app.router.add_get("/api/chat/profiles", profiles_)
    app.router.add_get("/api/chat/context", context_use)
    app.router.add_post("/api/chat/profiles", change_profile)  # change-b6ea5352
    app.router.add_post("/api/chat/sessions/{id}/settings", session_settings)
    app.router.add_get("/api/chat/model", model_info)
    app.router.add_post("/api/chat/model/load", model_action("load"))
    app.router.add_post("/api/chat/model/unload", model_action("unload"))
    app.router.add_get("/api/chat/tools", tool_list)
    app.router.add_get("/api/chat/roles", roles)  # change-b5ecda1f
    app.router.add_get("/api/chat/bound", bound)  # change-3a3db5d6 (FR-03)
    app.router.add_post("/api/chat/roles", set_role)
    app.router.add_post("/api/chat/planner-default", planner_default)
    app.router.add_post("/api/chat/context-window", context_window)
    app.router.add_post("/api/chat/summary", summary)  # change-3a3db5d6 (FR-01)
    app.router.add_post("/api/chat/start-new", start_new)  # change-41d4378e (FR-03)
    app.router.add_post("/api/chat/sessions/{id}/delete", delete_event)  # change-fba779c0
    app.router.add_post("/api/chat/sessions/{id}/edit", edit_event)
    app.router.add_post("/api/chat/sessions/{id}/regenerate", regenerate)
    app.router.add_post("/api/chat/sessions/{id}/archive", archive_session)  # change-d94195f2
    app.router.add_post("/api/chat/sessions/{id}/remove", remove_session)
    app.router.add_post("/api/proposals/{id}/accept", accept_proposal)  # change-22173e83
    app.router.add_post("/api/proposals/{id}/reject", reject_proposal)
    app.router.add_get("/api/proposals", list_proposals)  # change-b93e1a9b
    app.router.add_post("/api/proposals/{id}/edit", edit_proposal)
    app.router.add_post("/api/docs/{uuid:[0-9a-f]{8}}/{kind}", edit_document)
    app.router.add_post("/api/reviews", open_review)  # change-6e97d1c0
    app.router.add_post("/api/approvals", approve)
    app.router.add_post("/api/reviews/commit-first", commit_first)  # change-4ada53af (FR-06)


# --- main (FR-02, FR-03, FR-08) ---

def _serve(app: "web.Application", port: int) -> None:
    """Run until Ctrl-C."""
    web.run_app(app, host=HOST, port=port, print=None)


def main(argv: list[str] | None = None, *,
         port_probe: Callable[[int], bool] | None = None) -> int:
    if web is None:
        print(f"aiohttp is not installed for {sys.executable}; install ai/webui/requirements.txt",
              file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(prog="ai/webui/start", description="AI-G&O web GUI")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args(argv)

    root = PROJECT_ROOT
    try:
        check_project(root)
        port = choose_port(read_port(root), port_probe or port_free)
        token = secrets.token_urlsafe(32)  # design §6.0: in memory only, never written
        app = create_app(root, token, port)
    except (StartError, plugin_loader.PluginError) as e:
        print(str(e), file=sys.stderr)
        return 1

    url = f"http://{HOST}:{port}/?t={token}"
    print(f"AI-G&O web GUI: {url}")
    print("Stop with Ctrl-C", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        _serve(app, port)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
