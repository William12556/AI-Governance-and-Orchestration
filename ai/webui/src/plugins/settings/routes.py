"""
Settings routes (design-7d400678 §5.2, §7.11; requirements FR-13;
change-3da86f31 FR-03, FR-05, FR-06).

Under /api/settings/, behind the security middleware:

    GET  /   the view of services/settings.py: {revision, values, defaults,
             locked, providers, builtin_gates, error}
    POST /   {revision, values}: the whole draft, validated together and
             written to ai/config.yaml once (ChatService.save_settings).
             200 the new view with saved; 400 or 409 {error: 'Settings not
             saved', errors: [{field, message}]}, with changed: true when
             the file changed since revision
    GET  /data    {files}: the files below ai/chat/ (ChatService.stored_data)
    POST /trace   {session} or {all: true}: render sessions of closed work
             items to ai/workspace/trace/ and remove them
             (ChatService.render_sessions): {rendered, refused}
    GET  /release the release check (services/release.py): {installed,
             framework_path, latest, state, command, note}

No key value is part of an answer (NFR-02).

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import asyncio
from typing import Any

from aiohttp import web

from chat import runner as chat_runner
from manifest import ManifestError
from services import release as release_service
from services import settings as settings_service


def register(app: web.Application, ctx) -> None:
    """Add the settings routes under /api/settings/ (module docstring)."""
    root = ctx.project_root

    async def guarded(fn) -> web.Response:
        try:
            return web.json_response(await fn())
        except settings_service.SettingsError as e:
            body: dict[str, Any] = {"error": settings_service.NOT_SAVED, "errors": e.errors}
            if e.changed:
                body["changed"] = True
            return web.json_response(body, status=e.status)
        except chat_runner.RequestError as e:
            return web.json_response({"error": e.message}, status=e.status)
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)

    async def body_of(request: web.Request) -> Any:
        try:
            return await request.json()
        except (ValueError, UnicodeDecodeError, RecursionError):
            return None

    async def get_view(request: web.Request) -> web.Response:
        return await guarded(lambda: asyncio.to_thread(lambda: settings_service.view(root, ctx.manifest())))

    async def post_save(request: web.Request) -> web.Response:
        body = await body_of(request)
        return await guarded(lambda: chat_runner.service_of(request).save_settings(body))

    async def get_data(request: web.Request) -> web.Response:
        async def go() -> dict:
            return {"files": await asyncio.to_thread(chat_runner.service_of(request).stored_data)}
        return await guarded(go)

    async def post_trace(request: web.Request) -> web.Response:
        body = await body_of(request)
        return await guarded(lambda: chat_runner.service_of(request).render_sessions(body))

    async def get_release(request: web.Request) -> web.Response:
        return await guarded(lambda: asyncio.to_thread(lambda: release_service.check(root, ctx.manifest())))

    app.router.add_get("/", get_view)
    app.router.add_post("/", post_save)
    app.router.add_get("/data", get_data)
    app.router.add_post("/trace", post_trace)
    app.router.add_get("/release", get_release)
