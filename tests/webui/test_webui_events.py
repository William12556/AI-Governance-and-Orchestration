"""Live updates of the web GUI server (change-12dc7ae4, design-7d400678 §5.3, §3.2 v1.2).

T11 state events per watched area; T12 publish, closed and full clients.
"""

from __future__ import annotations

import asyncio
import json

from webui_support import PORT, TOKEN, headers, with_client

import events


async def next_event(resp, timeout: float = 3.0) -> tuple[str, object]:
    """Read one SSE event (comment lines skipped) within timeout seconds."""
    async def read():
        event_type, data = None, None
        while True:
            line = (await resp.content.readline()).decode()
            if not line:
                raise EOFError("stream ended")
            line = line.rstrip("\n")
            if line.startswith(":"):
                continue
            if line.startswith("event: "):
                event_type = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
            elif line == "" and event_type is not None:
                return event_type, data
    return await asyncio.wait_for(read(), timeout)


def test_t11_state_events(server, project, plugins_dir):
    (project / "ai" / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n')
    (project / "ai" / "runtime").mkdir()
    app = server.create_app(project, TOKEN, PORT, plugins_dir=plugins_dir)

    async def go(client):
        resp = await client.get("/api/events", headers=headers())
        assert resp.status == 200
        assert resp.headers["Content-Type"].startswith("text/event-stream")
        got = []
        (project / "ai" / "workspace" / "new.md").write_text("x")
        got.append(await next_event(resp))
        (project / "ai" / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"   # changed\n')
        got.append(await next_event(resp))
        (project / "ai" / "runtime" / "iteration.txt").write_text("1")
        got.append(await next_event(resp))
        resp.close()
        return got

    assert with_client(app, go) == [
        ("state", {"areas": ["workspace"]}),
        ("state", {"areas": ["config"]}),
        ("state", {"areas": ["engine"]}),
    ]


def test_t11_missing_areas_are_skipped(tmp_path):
    hub = events.EventHub({"chat": tmp_path / "chat", "tasks": tmp_path / "task.md"})
    hub.prime()
    assert asyncio.run(hub.poll_once()) == []
    (tmp_path / "task.md").write_text("x")
    assert asyncio.run(hub.poll_once()) == ["tasks"]


def test_t12_publish_reaches_open_client(server, app):
    async def go(client):
        resp = await client.get("/api/events", headers=headers())
        app[server.HUB_KEY].publish("toast", {"text": "hello"})
        event = await next_event(resp)
        resp.close()
        return event

    assert with_client(app, go) == ("toast", {"text": "hello"})


def test_t12_closed_and_full_clients_dropped():
    async def go():
        hub = events.EventHub({}, queue_size=100)
        open_client = hub.subscribe()
        closed_client = hub.subscribe(closed=lambda: True)
        full_client = hub.subscribe()
        for i in range(100):
            full_client.queue.put_nowait(f"event {i}")
        hub.publish("toast", {"text": "hi"})
        message = open_client.queue.get_nowait()
        return hub.clients, open_client, closed_client, full_client, message

    clients, open_client, closed_client, full_client, message = asyncio.run(go())
    assert message == 'event: toast\ndata: {"text": "hi"}\n\n'
    assert clients == [open_client]
    assert closed_client.dropped and full_client.dropped and not open_client.dropped
