"""
Live updates of the web GUI server (design-7d400678 §5.3, §3.2 v1.2; change-12dc7ae4).

One Server-Sent Events stream per browser tab, GET /api/events. A poller
compares the modification time and size of every file in the watched areas
about once a second (no watcher package, design §3.2 v1.2) and sends one
'state' event naming the changed areas. publish() sends any typed event to
all clients. Each client has a bounded queue; a client whose queue is full
or whose connection is closed is dropped without affecting the others.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
from pathlib import Path
from typing import Any, Callable

from aiohttp import web

POLL_INTERVAL = 1.0
KEEPALIVE_INTERVAL = 15.0
QUEUE_SIZE = 100

Snapshot = dict[str, dict[str, tuple[int, int]]]


def format_event(event_type: str, data: Any) -> str:
    """One SSE message: event line, data line, blank line."""
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"


class Client:
    """One connected SSE client with its bounded queue."""

    def __init__(self, closed: Callable[[], bool], queue_size: int) -> None:
        self.queue: asyncio.Queue[str | None] = asyncio.Queue(maxsize=queue_size)
        self.dropped = False
        self._closed = closed

    def is_closed(self) -> bool:
        return self._closed()


def _scan_area(path: Path) -> dict[str, tuple[int, int]]:
    """(mtime_ns, size) of the file, or of every file under the folder; {} if missing."""
    out: dict[str, tuple[int, int]] = {}
    if path.is_file():
        try:
            st = path.stat()
            out[str(path)] = (st.st_mtime_ns, st.st_size)
        except OSError:
            pass
        return out
    if not path.is_dir():
        return out
    for dirpath, _dirs, files in os.walk(path):
        for name in files:
            full = os.path.join(dirpath, name)
            try:
                st = os.stat(full)
            except OSError:  # vanished between listing and stat
                continue
            out[full] = (st.st_mtime_ns, st.st_size)
    return out


class EventHub:
    """SSE clients and the file poll over the watched areas."""

    def __init__(self, areas: dict[str, Path], interval: float = POLL_INTERVAL,
                 keepalive: float = KEEPALIVE_INTERVAL, queue_size: int = QUEUE_SIZE) -> None:
        self.areas = dict(areas)
        self.interval = interval
        self.keepalive = keepalive
        self.queue_size = queue_size
        self.clients: list[Client] = []
        self._last: Snapshot = {}

    # --- clients ---

    def subscribe(self, closed: Callable[[], bool] = lambda: False) -> Client:
        client = Client(closed, self.queue_size)
        self.clients.append(client)
        return client

    def unsubscribe(self, client: Client) -> None:
        with contextlib.suppress(ValueError):
            self.clients.remove(client)

    def _drop(self, client: Client) -> None:
        client.dropped = True
        self.unsubscribe(client)
        with contextlib.suppress(asyncio.QueueFull):
            client.queue.put_nowait(None)  # wakes the stream so it ends

    def publish(self, event_type: str, data: Any) -> None:
        """Send one typed event to every client; drop closed and full clients."""
        message = format_event(event_type, data)
        for client in list(self.clients):
            if client.is_closed():
                self._drop(client)
                continue
            try:
                client.queue.put_nowait(message)
            except asyncio.QueueFull:
                self._drop(client)

    def close(self) -> None:
        """End every stream (application shutdown)."""
        for client in list(self.clients):
            self._drop(client)

    # --- poll ---

    def snapshot(self) -> Snapshot:
        return {name: _scan_area(path) for name, path in self.areas.items()}

    def prime(self) -> None:
        """Take the baseline snapshot."""
        self._last = self.snapshot()

    def changed_areas(self, new: Snapshot) -> list[str]:
        return sorted(name for name in new if new[name] != self._last.get(name, {}))

    async def poll_once(self) -> list[str]:
        new = await asyncio.to_thread(self.snapshot)
        changed = self.changed_areas(new)
        self._last = new
        if changed:
            self.publish("state", {"areas": changed})
        return changed

    async def run(self) -> None:
        """Poll until cancelled."""
        while True:
            await asyncio.sleep(self.interval)
            await self.poll_once()

    # --- HTTP ---

    async def handle(self, request: web.Request) -> web.StreamResponse:
        """GET /api/events: text/event-stream until the client or the server ends it."""
        def closed() -> bool:
            transport = request.transport
            return transport is None or transport.is_closing()

        client = self.subscribe(closed)
        response = web.StreamResponse(headers={"Content-Type": "text/event-stream",
                                               "Cache-Control": "no-cache"})
        try:
            await response.prepare(request)
            while not client.dropped:
                try:
                    message = await asyncio.wait_for(client.queue.get(), self.keepalive)
                except asyncio.TimeoutError:
                    message = ": keep-alive\n\n"
                if message is None or client.dropped:
                    break
                await response.write(message.encode("utf-8"))
        except (ConnectionResetError, ConnectionError):
            pass
        finally:
            self.unsubscribe(client)
        return response


def install(app: web.Application, hub: EventHub) -> None:
    """Start the poller with the application and stop it with the application."""

    async def poller(_app: web.Application):
        hub.prime()
        task = asyncio.create_task(hub.run())
        yield
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    async def on_shutdown(_app: web.Application) -> None:
        hub.close()

    app.cleanup_ctx.append(poller)
    app.on_shutdown.append(on_shutdown)
