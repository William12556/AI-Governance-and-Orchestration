"""
Task register routes (design-7d400678 §5.2, §7.6, §10.2; requirements FR-10;
change-af917615 FR-04, FR-05).

Under /api/tasks/, behind the security middleware:

    GET  /          {path, exists, rows, rules, read_only, notice}: the rows
                    of ai/task.md with status, note, linked uuid, item
                    title, allowed actions and references; the manifest's
                    rules (services/tasks.py register; the automatic facts
                    are written when they change something)
    POST /action    {row, action, reason?} -> the register; 400 field
                    action, reason or row; 404 unknown row; 409 an action
                    the manifest does not allow for the row's status
    POST /add       {item} -> {row, register}: a row in the operator's words
                    with the initial status; 400 field item
    POST /start     {row} -> {session, title, uuid, kind, reply}: Start work
                    item; a new planner session with the settings event
                    task_row: <row key> receives the row's item text as the
                    operator's first message (chat runner send); 409 when
                    the row's status does not allow start or the row has a
                    work item
    POST /ask       {item?} -> {session, ...}: the Project session receives
                    ASK_TEXT and the operator's text

Row keys come from GET (services/tasks.py row_key); ids and text from the
browser are validated by the service. Messages go to the chat service of
this process (chat.runner.service_of); no model output becomes a command.
"""

from __future__ import annotations

import asyncio
from typing import Any

from aiohttp import web

from chat import runner as chat_runner
from manifest import ManifestError
from services import items as items_service
from services import tasks as tasks_service

ASK_TEXT = "Word this as a task register entry with propose_task_entry:"
MAX_ASK_CHARS = 4000


def _error(message: str, status: int, field: str | None = None) -> web.Response:
    body: dict[str, Any] = {"error": message}
    if field:
        body["field"] = field
    return web.json_response(body, status=status)


async def _json(request: web.Request) -> dict | None:
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        return None
    return body if isinstance(body, dict) else None


def register(app: web.Application, ctx) -> None:
    """Add the task register routes under /api/tasks/ (module docstring)."""
    root = ctx.project_root

    def work_of(manifest) -> dict:
        return items_service.cached_items(root, ctx.hub, lambda: manifest)

    async def guarded(fn) -> web.Response:
        try:
            return await fn()
        except tasks_service.TaskError as e:
            return _error(e.message, e.status, e.field)
        except chat_runner.RequestError as e:
            return _error(e.message, e.status, e.field)
        except ManifestError as e:
            return _error(str(e), 500)

    async def get_register(request: web.Request) -> web.Response:
        async def go():
            def work() -> dict:
                manifest = ctx.manifest()
                return tasks_service.register(root, manifest, work_of(manifest))
            return web.json_response(await asyncio.to_thread(work))
        return await guarded(go)

    async def post_action(request: web.Request) -> web.Response:
        async def go():
            body = await _json(request)
            if body is None:
                return _error("the request body must be a JSON object", 400)

            def work() -> dict:
                manifest = ctx.manifest()
                return tasks_service.act(root, manifest, body.get("row"), body.get("action"),
                                         body.get("reason"), work_of(manifest))
            out = await asyncio.to_thread(work)
            ctx.publish("state", {"areas": ["tasks"]})
            return web.json_response(out)
        return await guarded(go)

    async def post_add(request: web.Request) -> web.Response:
        async def go():
            body = await _json(request)
            if body is None:
                return _error("the request body must be a JSON object", 400)

            def work() -> dict:
                manifest = ctx.manifest()
                return tasks_service.add(root, manifest, body.get("item"), work=work_of(manifest))
            out = await asyncio.to_thread(work)
            ctx.publish("state", {"areas": ["tasks"]})
            return web.json_response(out)
        return await guarded(go)

    async def post_start(request: web.Request) -> web.Response:
        async def go():
            body = await _json(request)
            if body is None:
                return _error("the request body must be a JSON object", 400)

            def check() -> dict:
                manifest = ctx.manifest()
                return tasks_service.start_row(root, manifest, body.get("row"), work_of(manifest))
            row = await asyncio.to_thread(check)
            chat = chat_runner.service_of(request)
            out = await chat.send("new", row["item"], {"task_row": row["key"]})
            return web.json_response(out)
        return await guarded(go)

    async def post_ask(request: web.Request) -> web.Response:
        async def go():
            body = await _json(request)
            if body is None:
                return _error("the request body must be a JSON object", 400)
            text = body.get("item")
            if text is None:
                text = ""
            if not isinstance(text, str) or len(text) > MAX_ASK_CHARS:
                return _error(f"item: must be text of at most {MAX_ASK_CHARS} characters", 400, "item")
            message = f"{ASK_TEXT}\n\n{text.strip()}" if text.strip() else ASK_TEXT
            out = await chat_runner.service_of(request).send("project", message)
            return web.json_response(out)
        return await guarded(go)

    app.router.add_get("/", get_register)
    app.router.add_post("/action", post_action)
    app.router.add_post("/add", post_add)
    app.router.add_post("/start", post_start)
    app.router.add_post("/ask", post_ask)
