"""
Git routes (design-7d400678 §5.2, §7.7, §12.0; requirements FR-12;
change-4ada53af FR-04).

Under /api/git/, behind the security middleware:

    GET  /              {repository, branch, groups, remote (ahead_behind),
                        rebase (rebase_state)}; outside a repository
                        {repository: false, error}
    GET  /diff?path=    {path, diff} of one changed file
    GET  /diff-stat?path=&path=
                        {stat}: 'git diff --stat' of the selected paths, the
                        text the 'Draft message with planner' request sends
    GET  /log           {commits}: services/git.log(50)
    GET  /show?hash=    services/git.show: message and diff of a commit that
                        /log lists, else 404 (change-a0ffeb1d FR-04)
    POST /commit        {paths, message}: commits exactly these paths, without
                        a trailer (a message typed in the Git screen); {hash}
    POST /fetch         {ok}
    POST /push          {ok} or {rejected: true, message}
    POST /pull-rebase   {ok} or {ok: false, message, rebase}
    POST /rebase-continue
                        as /pull-rebase
    POST /rebase-abort  {ok}

A refused path, an empty message or a git failure answers 400 (request) or
409 (git) with {error}. Each POST publishes a state event for the area git,
so the Dashboard and this screen refresh. All work runs in a thread
(services/git.py runs git synchronously with a timeout); the POST routes
hold the plugin context's write lock, so GUI git writes run one at a time.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Callable

from aiohttp import web

from manifest import ManifestError
from services import git as git_service
from services import items as items_service

LOG_COUNT = 50


def _error(message: str, status: int) -> web.Response:
    return web.json_response({"error": message}, status=status)


def overview(root: Path, titles: Callable[[str], str | None] | None) -> dict[str, Any]:
    """The GET / body (see the module docstring)."""
    try:
        git_service.toplevel(root)
    except git_service.GitError as e:
        return {"repository": False, "error": str(e)}
    return {"repository": True, "branch": git_service.branch(root),
            "groups": git_service.status(root, titles),
            "remote": git_service.ahead_behind(root),
            "rebase": git_service.rebase_state(root)}


def register(app: web.Application, ctx) -> None:
    """Mount the Git routes on the plugin's sub-application."""
    root = Path(ctx.project_root)

    def titles() -> Callable[[str], str | None] | None:
        try:
            work = (items_service.cached_items(root, ctx.hub, ctx.manifest) if ctx.hub is not None
                    else items_service.items(root, ctx.manifest()))
        except (ManifestError, OSError):
            return None
        by_uuid = {it["uuid"]: it.get("title") for it in work.get("items", [])}
        return by_uuid.get

    async def get_overview(request: web.Request) -> web.Response:
        def work() -> dict[str, Any]:
            return overview(root, titles())
        try:
            return web.json_response(await asyncio.to_thread(work))
        except git_service.GitError as e:
            return _error(str(e), 409)

    async def get_diff(request: web.Request) -> web.Response:
        path = request.query.get("path", "")
        try:
            text = await asyncio.to_thread(git_service.diff, root, path)
        except git_service.GitError as e:
            return _error(str(e), 400)
        return web.json_response({"path": path, "diff": text})

    async def get_diff_stat(request: web.Request) -> web.Response:
        paths = request.query.getall("path", [])
        try:
            text = await asyncio.to_thread(git_service.diff_stat, root, list(paths))
        except git_service.GitError as e:
            return _error(str(e), 400)
        return web.json_response({"stat": text})

    async def get_log(request: web.Request) -> web.Response:
        try:
            commits = await asyncio.to_thread(git_service.log, root, LOG_COUNT)
        except git_service.GitError as e:
            return _error(str(e), 409)
        return web.json_response({"commits": commits})

    async def get_show(request: web.Request) -> web.Response:
        try:
            found = await asyncio.to_thread(git_service.show, root, request.query.get("hash", ""), LOG_COUNT)
        except git_service.GitError as e:
            return _error(str(e), 409)
        return web.json_response(found) if found else _error("the commit is not in the history shown", 404)

    async def body_of(request: web.Request) -> dict | None:
        try:
            body = await request.json()
        except ValueError:
            return None
        return body if isinstance(body, dict) else None

    async def write(request: web.Request, fn: Callable[[], Any], status: int = 409) -> web.Response:
        if await body_of(request) is None:
            return _error("the request body must be a JSON object", 400)
        async with ctx.write_lock:
            try:
                out = await asyncio.to_thread(fn)
            except git_service.GitError as e:
                ctx.publish("state", {"areas": ["git"]})
                return _error(str(e), status)
        ctx.publish("state", {"areas": ["git"]})
        return web.json_response(out if isinstance(out, dict) else {"ok": True})

    async def commit(request: web.Request) -> web.Response:
        body = await body_of(request)
        if body is None:
            return _error("the request body must be a JSON object", 400)
        async with ctx.write_lock:
            try:
                h = await asyncio.to_thread(git_service.commit, root, body.get("paths"), body.get("message"))
            except git_service.GitError as e:
                return _error(str(e), 400)
        ctx.publish("state", {"areas": ["git"]})
        return web.json_response({"hash": h})

    async def fetch(request: web.Request) -> web.Response:
        return await write(request, lambda: git_service.fetch(root))

    async def push(request: web.Request) -> web.Response:
        return await write(request, lambda: git_service.push(root))

    async def pull_rebase(request: web.Request) -> web.Response:
        return await write(request, lambda: git_service.pull_rebase(root))

    async def rebase_continue(request: web.Request) -> web.Response:
        return await write(request, lambda: git_service.rebase_continue(root))

    async def rebase_abort(request: web.Request) -> web.Response:
        return await write(request, lambda: git_service.rebase_abort(root))

    app.router.add_get("/", get_overview)
    app.router.add_get("/diff", get_diff)
    app.router.add_get("/diff-stat", get_diff_stat)
    app.router.add_get("/log", get_log)
    app.router.add_get("/show", get_show)
    app.router.add_post("/commit", commit)
    app.router.add_post("/fetch", fetch)
    app.router.add_post("/push", push)
    app.router.add_post("/pull-rebase", pull_rebase)
    app.router.add_post("/rebase-continue", rebase_continue)
    app.router.add_post("/rebase-abort", rebase_abort)
