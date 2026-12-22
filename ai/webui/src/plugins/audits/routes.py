"""
Audits routes (design-7d400678 §5.2, §7.9; requirements FR-11;
change-af917615 FR-06 to FR-08).

Under /api/audits/, behind the security middleware:

    GET  /            {reports, auditor, engine_busy, busy_reason, targets}:
                      the reports of ai/workspace/audit/ and closed/
                      (services/audits.py), the auditor default (the
                      reviewer role's {provider, model}), whether a run is in
                      progress and the open work items for the start card
    GET  /report      ?path= -> one report view; 400 or 404
    POST /dispose     {report, finding, action, reason?} -> the report view;
                      action none needs a reason (issue and task go through
                      /issue and /task); 400, 404, 409 closed
    POST /issue       {report, finding} -> {session, ..., report}: a new
                      session seeded with the finding; disposition issue
                      with ref session:<id>
    POST /task        {report, finding} -> {session, ...}: the Project
                      session asked to word the finding with
                      propose_task_entry and audit_ref
    POST /ask         {report} -> {session, ...}: the Project session asked
                      for dispositions of the open findings
    POST /close       {report} -> {path, index}; 409 with the open finding ids
    POST /start       {target, model?} -> {session, ...}: the target's
                      session asked for the audit index (FR-07); 409 while the
                      engine runs, for a paused item or with audit-index.md
                      left in the state folder

Paths and ids from the browser are validated by services/audits.py;
messages go to this process's chat service (chat.runner.service_of); no
model output becomes a command.
"""

from __future__ import annotations

import asyncio
from typing import Any

from aiohttp import web

from chat import binding
from chat import runner as chat_runner
from manifest import ManifestError
from services import audits as audits_service
from services import items as items_service
from services import tasks as tasks_service
from services import trace as trace_service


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
    """Add the audits routes under /api/audits/ (module docstring)."""
    root = ctx.project_root

    def work_of(manifest) -> dict:
        return items_service.cached_items(root, ctx.hub, lambda: manifest)

    def resolver(request: web.Request):
        try:
            chat = chat_runner.service_of(request)
        except chat_runner.RequestError:
            return None
        # change-3da86f31 (FR-05): a session rendered to the trace is no longer in the store
        return lambda sid: (chat.store.get(sid) or {}).get("uuid") or trace_service.uuid_of(root, sid)

    def known(work: dict) -> set[str]:
        return {i["uuid"] for i in work.get("items", [])}

    async def guarded(fn) -> web.Response:
        try:
            return await fn()
        except audits_service.AuditError as e:
            return _error(e.message, e.status, e.field)
        except tasks_service.TaskError as e:
            return _error(e.message, e.status, e.field)
        except chat_runner.RequestError as e:
            return _error(e.message, e.status, e.field)
        except ManifestError as e:
            return _error(str(e), 500)

    async def body_of(request: web.Request) -> dict:
        body = await _json(request)
        if body is None:
            raise audits_service.AuditError(400, "the request body must be a JSON object")
        return body

    async def get_index(request: web.Request) -> web.Response:
        async def go():
            resolve = resolver(request)

            def work() -> dict:
                manifest = ctx.manifest()
                items = work_of(manifest)
                roles = binding.engine_roles(binding.read_config(root))
                reviewer = roles.get("reviewer")
                refusal = audits_service.start_refusal(root, manifest, "project")
                running = refusal is not None and "running" in refusal
                paused = tasks_service.paused_map(root, manifest)
                return {"reports": audits_service.reports(root, known(items), resolve),
                        "auditor": {"provider": reviewer[0], "model": reviewer[1]} if reviewer else None,
                        "engine_busy": running, "busy_reason": refusal,
                        "targets": [{"uuid": i["uuid"], "title": i.get("title") or "",
                                     "paused": paused.get(i["uuid"])}
                                    for i in items.get("items", []) if not i.get("closed")]}
            return web.json_response(await asyncio.to_thread(work))
        return await guarded(go)

    async def get_report(request: web.Request) -> web.Response:
        async def go():
            resolve = resolver(request)
            path = request.query.get("path")

            def work() -> dict:
                manifest = ctx.manifest()
                return audits_service.report(root, path, known(work_of(manifest)), resolve)
            return web.json_response(await asyncio.to_thread(work))
        return await guarded(go)

    async def post_dispose(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            if body.get("action") != "none":
                return _error("action: only none is recorded here; issue and task use /issue and /task",
                              400, "action")
            out = await asyncio.to_thread(audits_service.dispose, root, body.get("report"),
                                          body.get("finding"), "none", body.get("reason"))
            ctx.publish("state", {"areas": ["audits"]})
            return web.json_response(out)
        return await guarded(go)

    async def post_issue(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            out = await chat_runner.service_of(request).audit_issue(body.get("report"), body.get("finding"))
            return web.json_response(out)
        return await guarded(go)

    async def post_task(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            out = await chat_runner.service_of(request).audit_task(body.get("report"), body.get("finding"))
            return web.json_response(out)
        return await guarded(go)

    async def post_ask(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            out = await chat_runner.service_of(request).audit_ask(body.get("report"))
            return web.json_response(out)
        return await guarded(go)

    async def post_close(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            out = await asyncio.to_thread(audits_service.close, root, body.get("report"))
            ctx.publish("state", {"areas": ["audits", "workspace"]})
            return web.json_response(out)
        return await guarded(go)

    async def post_start(request: web.Request) -> web.Response:
        async def go():
            body = await body_of(request)
            out = await chat_runner.service_of(request).audit_start(body.get("target"), body.get("model"))
            return web.json_response(out)
        return await guarded(go)

    app.router.add_get("/", get_index)
    app.router.add_get("/report", get_report)
    app.router.add_post("/dispose", post_dispose)
    app.router.add_post("/issue", post_issue)
    app.router.add_post("/task", post_task)
    app.router.add_post("/ask", post_ask)
    app.router.add_post("/close", post_close)
    app.router.add_post("/start", post_start)
