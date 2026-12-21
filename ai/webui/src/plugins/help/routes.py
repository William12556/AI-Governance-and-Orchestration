"""
Help routes (design-7d400678 §7.12; requirements FR-17; change-9d647a8e FR-01, FR-03).

GET /api/help/ returns {manifest, gui, guides, paths} (services/help.py).
GET /api/help/guide?name=<file name> returns {name, text} for a name of the
discovered guide list; any other name, a path included, is 404. Both run
under the server's middleware (token, cookie, Origin) like every /api/ route.
"""

from __future__ import annotations

import asyncio

from aiohttp import web

from manifest import ManifestError
from services import help as help_service


def register(app: web.Application, ctx) -> None:
    """Add GET / and GET /guide under /api/help/."""

    async def texts(request: web.Request) -> web.Response:
        try:
            result = await asyncio.to_thread(help_service.help_texts, ctx.project_root, ctx.manifest())
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        except help_service.HelpError as e:
            return web.json_response({"error": str(e)}, status=e.status)
        return web.json_response(result)

    async def guide(request: web.Request) -> web.Response:
        name = request.query.get("name")
        try:
            text = await asyncio.to_thread(help_service.read_guide, ctx.project_root, ctx.manifest(), name)
        except ManifestError as e:
            return web.json_response({"error": str(e)}, status=500)
        except help_service.HelpError as e:
            return web.json_response({"error": str(e)}, status=e.status)
        return web.json_response({"name": name, "text": text})

    app.router.add_get("/", texts)
    app.router.add_get("/guide", guide)
