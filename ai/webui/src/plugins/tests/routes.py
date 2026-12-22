"""
Tests routes (design-7d400678 §5.2, §7.8; requirements FR-15; change-c33c9452 FR-03).

GET  /api/tests/?uuid=      {targets, errors, builtin, items, steps, runs,
                            active, prefill, python, plan}: the test targets, each
                            with display {prepare, run, collect} (argument
                            lists with {python} substituted and the argument
                            '{targets}' standing for the targets list), the
                            open work items for the picker, the item's five
                            steps, its runs (newest first, without output),
                            the active run (with its output so far) and the
                            targets prefilled per level of each target;
                            plan: {path, type, status} of the item's active
                            T04 document, or null (change-a4efecdd FR-04)
GET  /api/tests/runs/{id}   one run record with its output, or 404
POST /api/tests/run         {uuid, target, level, targets} -> {run};
                            409 {error, field} when refused (a test run or
                            an engine run is in progress, unknown target or
                            level), 400 {error, field: targets} for an
                            invalid targets entry
POST /api/tests/cancel      -> {run} (the cancelled record); 409 when idle

No command text is taken from the request (design §6.0): the commands are
the target's, from ai/config.yaml or the built-in target. The runner is
shared with the logs plugin (services.tests.runner). On application
cleanup an active run is cancelled, so no test process outlives the GUI.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from aiohttp import web

from manifest import ManifestError
from services import documents as documents_service
from services import items as items_service
from services import tests as tests_service

_UUID = re.compile(r"^[0-9a-f]{8}$")


def _error(message: str, status: int, field: str | None = None) -> web.Response:
    body: dict[str, Any] = {"error": message}
    if field:
        body["field"] = field
    return web.json_response(body, status=status)


def register(app: web.Application, ctx) -> None:
    """Add the Tests routes under /api/tests/ (change-c33c9452 FR-03)."""
    root = ctx.project_root

    def runner() -> tests_service.Runner:
        return tests_service.runner(ctx)

    def plan_of(steps: list[dict[str, Any]]) -> dict[str, Any] | None:
        """change-a4efecdd (FR-04): path, type and status of the T04 document the plan step names."""
        path = next((s["detail"] for s in steps if s["id"] == "plan" and s["done"]), None)
        view = documents_service.cached_view(root, ctx.hub, ctx.manifest, path) if path else None
        if view is None:
            return None
        fields = {f["name"]: f["value"] for f in view["fields"]}
        return {"path": path, "type": fields.get("type"), "status": fields.get("status")}

    def overview(uuid: str | None, active: dict | None) -> dict:
        manifest = ctx.manifest()
        found = tests_service.targets(root)
        py = tests_service.python(root)
        for target in found["targets"]:
            target["display"] = tests_service.commands(target, py, ["{targets}"])
        listed = items_service.cached_items(root, ctx.hub, ctx.manifest)
        open_items = [{"uuid": i["uuid"], "title": i["title"]} for i in listed["items"] if not i["closed"]]
        active_id = active["id"] if active else None
        item_runs = tests_service.runs(root, uuid, active_id) if uuid else tests_service.runs(root, None, active_id)
        prefill = {target["name"]: {level: tests_service.prefill(root, manifest, uuid, level)
                                    for level in target["levels"]}
                   for target in found["targets"]}
        steps = tests_service.steps(root, manifest, uuid, item_runs)
        return {"targets": found["targets"], "errors": found["errors"], "builtin": found["builtin"],
                "items": open_items, "steps": steps, "plan": plan_of(steps),
                "runs": item_runs, "active": active, "prefill": prefill, "python": py,
                "engine_running": tests_service.engine_running(root)}

    async def get_overview(request: web.Request) -> web.Response:
        uuid = request.query.get("uuid") or None
        if uuid is not None and not _UUID.match(uuid):
            return _error(f"uuid: not a work item id: {uuid}", 400, "uuid")
        try:
            body = await asyncio.to_thread(overview, uuid, runner().active)
        except ManifestError as e:
            return _error(str(e), 500)
        return web.json_response(body)

    async def one_run(request: web.Request) -> web.Response:
        run_id = request.match_info["id"]
        active = runner().active
        if active and active["id"] == run_id:
            return web.json_response(active)
        record = await asyncio.to_thread(tests_service.read_run, root, run_id, runner().active_id())
        if record is None:
            return _error(f"test run {run_id}: not found", 404)
        return web.json_response(record)

    async def start_run(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except (ValueError, UnicodeDecodeError):
            body = None
        if not isinstance(body, dict):
            return _error("the request body must be a JSON object", 400)
        uuid = body.get("uuid")
        if uuid is not None and (not isinstance(uuid, str) or not _UUID.match(uuid)):
            return _error("uuid: not a work item id", 400, "uuid")
        try:
            # change-9dac8a16 (FR-07): under writer.LOCK, which an engine start holds too
            record = await runner().start_locked(uuid, body.get("target"), body.get("level"), body.get("targets"))
        except tests_service.TestRunError as e:
            return _error(e.message, e.status, e.field)
        return web.json_response({"run": record})

    async def cancel_run(request: web.Request) -> web.Response:
        record = await runner().cancel()
        if record is None:
            return _error("no test run is in progress", 409)
        return web.json_response({"run": record})

    async def cleanup(_app: web.Application) -> None:
        await runner().cancel()

    app.on_cleanup.append(cleanup)
    app.router.add_get("/", get_overview)
    app.router.add_get("/runs/{id}", one_run)
    app.router.add_post("/run", start_run)
    app.router.add_post("/cancel", cancel_run)
