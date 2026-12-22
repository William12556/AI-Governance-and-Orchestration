"""
Dashboard routes (design-7d400678 §5.2; change-1577d969).

GET /api/dashboard/ returns the status service result (FR-08, read-only
part). change-9d647a8e (FR-07): review entries of an acceptance stage carry
tests, the item's latest test run (status.with_test_lines).
change-3a3db5d6 (FR-02): GET /api/dashboard/activity returns {activity:
[{time, text}]}, the newest actions made in the GUI since its start, newest
first (services/activity.py). change-3a3db5d6 (FR-09): GET
/api/dashboard/compliance returns {findings, more, error}, the governance
linter's findings on the open documents (status.compliance). The service runs in a thread, so the poller and other requests are
not blocked.
"""

from __future__ import annotations

import asyncio

from aiohttp import web

from manifest import ManifestError
from services import activity, status


def register(app: web.Application, ctx) -> None:
    """Add GET /, GET /activity and GET /compliance under /api/dashboard/."""

    async def dashboard(request: web.Request) -> web.Response:
        try:
            result = await asyncio.to_thread(status.cached_dashboard, ctx.project_root, ctx.hub, ctx.manifest)
            result = await asyncio.to_thread(status.with_test_lines, result, ctx.project_root,
                                             await asyncio.to_thread(ctx.manifest))  # change-9d647a8e (FR-07)
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        return web.json_response(result)

    async def recent(request: web.Request) -> web.Response:  # change-3a3db5d6 (FR-02)
        return web.json_response({"activity": ctx.activity.recent(activity.SHOWN) if ctx.activity else []})

    async def compliance(request: web.Request) -> web.Response:  # change-3a3db5d6 (FR-09)
        return web.json_response(await asyncio.to_thread(status.compliance, ctx.project_root))

    app.router.add_get("/", dashboard)
    app.router.add_get("/activity", recent)
    app.router.add_get("/compliance", compliance)
