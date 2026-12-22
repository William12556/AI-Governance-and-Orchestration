"""
Logs routes (design-7d400678 §5.2, §7.10; requirements FR-16; change-c33c9452 FR-05).

GET  /api/logs/                  {files, errors, targets, items}: the log
                                 service listing, the test targets that
                                 have a collect command, and the open work
                                 items (the session picker of "Ask planner
                                 about these lines")
GET  /api/logs/read?path=&offset= {text, offset, size, truncated, reset}; 404
                                 for a path not in the current list, 400
                                 for an offset that is not a non-negative
                                 integer
POST /api/logs/collect           {target} -> {run, files}: the target's
                                 collect command through the tests service
                                 runner (refused with 409 while an engine or
                                 test run is in progress); files are those
                                 of the listing that are new or whose mtime
                                 or size changed during the collect

Paths from the browser are accepted only when they are in the current file
list; no command text comes from the request (design §6.0).
"""

from __future__ import annotations

import asyncio
from typing import Any

from aiohttp import web

from manifest import ManifestError
from services import items as items_service
from services import logs as logs_service
from services import tests as tests_service


def _error(message: str, status: int, field: str | None = None) -> web.Response:
    body: dict[str, Any] = {"error": message}
    if field:
        body["field"] = field
    return web.json_response(body, status=status)


def register(app: web.Application, ctx) -> None:
    """Add the Logs routes under /api/logs/ (change-c33c9452 FR-05)."""
    root = ctx.project_root

    def overview() -> dict:
        body = logs_service.listing(root)
        body["targets"] = [t["name"] for t in tests_service.targets(root)["targets"] if t["collect"].strip()]
        try:
            listed = items_service.cached_items(root, ctx.hub, ctx.manifest)["items"]
        except ManifestError:
            listed = []
        body["items"] = [{"uuid": i["uuid"], "title": i["title"]} for i in listed if not i["closed"]]
        return body

    async def get_overview(request: web.Request) -> web.Response:
        return web.json_response(await asyncio.to_thread(overview))

    async def read(request: web.Request) -> web.Response:
        path = request.query.get("path", "")
        raw = request.query.get("offset", "0") or "0"
        if not (raw.isascii() and raw.isdigit()):  # change-a0ffeb1d (FR-05): '²' is a digit to str, not to int
            return _error("offset: must be a non-negative integer", 400, "offset")
        try:
            body = await asyncio.to_thread(logs_service.read, root, path, int(raw))
        except KeyError:
            return _error(f"log file not found: {path}", 404, "path")
        except OSError as e:
            return _error(f"log file cannot be read: {e.strerror or e}", 404, "path")
        return web.json_response(body)

    async def collect(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except (ValueError, UnicodeDecodeError):
            body = None
        if not isinstance(body, dict):
            return _error("the request body must be a JSON object", 400)
        runner = tests_service.runner(ctx)
        before = await asyncio.to_thread(logs_service.stamps, root)
        try:
            await runner.start_locked(None, body.get("target"), None, [], only="collect")  # change-9dac8a16 (FR-07)
        except tests_service.TestRunError as e:
            return _error(e.message, e.status, e.field)
        assert runner.task is not None
        record = await runner.task
        after = await asyncio.to_thread(logs_service.files, root)
        now = await asyncio.to_thread(logs_service.stamps, root, after)
        changed = [f for f in after if before.get(f["path"]) != now.get(f["path"])]
        return web.json_response({"run": record, "files": changed})

    app.router.add_get("/", get_overview)
    app.router.add_get("/read", read)
    app.router.add_post("/collect", collect)
