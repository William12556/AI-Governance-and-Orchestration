"""
Work items routes (design-7d400678 §5.2, §7.1; change-1577d969).

GET /api/items/        {items, warnings} from the work items service, and
                       stages: the manifest's stage ids in order, for the
                       screen's stage filter and sort (FR-08)
GET /api/items/{uuid}  one work item, or 404 {error}
GET /api/items/activity?uuid=  engine runs, audit reports and test runs of
                       a work item (change-9d647a8e, FR-07); 400 {error}
                       for a uuid that is not 8 hex digits; test_line:
                       status.test_line of the item, for the chat's
                       acceptance review card (change-250201d5, FR-01)
GET /api/items/stages  {stages: [{id, owner, gates, on_blocked, evidence}]}
                       of the manifest, for the details' stage table
                       (change-9d647a8e, FR-06; a separate route, so the
                       list response is unchanged)

The service runs in a thread, so the poller and other requests are not
blocked.
"""

from __future__ import annotations

import asyncio

import re

from aiohttp import web

from manifest import ManifestError
from services import items as items_service
from services import status as status_service  # change-250201d5 (FR-01): test_line only


def register(app: web.Application, ctx) -> None:
    """Add GET / and GET /{uuid} under /api/items/."""

    async def load() -> dict:
        return await asyncio.to_thread(items_service.cached_items, ctx.project_root, ctx.hub, ctx.manifest)

    async def list_items(request: web.Request) -> web.Response:
        try:
            result = await load()
            stage_ids = [s.id for s in (await asyncio.to_thread(ctx.manifest)).stages]
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response({"items": result["items"], "warnings": result["warnings"],
                                  "stages": stage_ids})

    async def one_item(request: web.Request) -> web.Response:
        uuid = request.match_info["uuid"]
        try:
            result = await load()
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        found = items_service.find(result, uuid)
        if found is None:
            return web.json_response({"error": f"work item {uuid}: not found"}, status=404)
        return web.json_response(found)

    async def activity(request: web.Request) -> web.Response:
        """
        change-9d647a8e (FR-07): items_service.item_activity of ?uuid=;
        change-250201d5 (FR-01): with test_line, status.test_line of the item.
        """
        uuid = request.query.get("uuid", "")
        if not re.fullmatch(r"[0-9a-f]{8}", uuid):
            return web.json_response({"error": "uuid: must be 8 hex digits"}, status=400)
        found = await asyncio.to_thread(items_service.item_activity, ctx.project_root, uuid)
        line = await asyncio.to_thread(status_service.test_line, ctx.project_root, uuid)
        return web.json_response({**found, "test_line": line})

    async def stage_info(request: web.Request) -> web.Response:
        """change-9d647a8e (FR-06): owner, gates and evidence of each manifest stage."""
        try:
            manifest = await asyncio.to_thread(ctx.manifest)
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response({"stages": [{"id": s.id, "owner": s.owner, "gates": list(s.gates),
                                              "on_blocked": s.on_blocked, "evidence": bool(s.evidence)}
                                             for s in manifest.stages]})

    app.router.add_get("/", list_items)
    app.router.add_get("/activity", activity)  # before /{uuid}, which would match it
    app.router.add_get("/stages", stage_info)
    app.router.add_get("/{uuid}", one_item)
