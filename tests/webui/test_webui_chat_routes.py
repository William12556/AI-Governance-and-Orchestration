"""Planner chat routes, events, secrets and front end (change-e534ddb0; prompt-e534ddb0 T9 to T13).

Requests go through aiohttp's TestServer with the session cookie, the
X-AIGO-Token header and the GUI's Origin. The provider is a stub; no MCP
server is configured, so only the GUI tools are offered.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re

import pytest

from chat_support import CONFIG, PLANNER_MODEL, StubProvider, factory_for, text_reply, tool_reply
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from fixture_project import A, B
from manifest import load_manifest, locate_manifest
from services import items as items_service

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
KEY = "sk-live-key-do-not-leak-7f3a"


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    return r


def make_app(server, root, provider):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider)
    svc.window_query = lambda m, u: None
    seen: list[tuple[str, dict]] = []
    original = svc.publish

    def publish(event_type, data):
        seen.append((event_type, json.loads(json.dumps(data))))
        original(event_type, data)

    svc.publish = publish
    return app, svc, seen


async def wait_idle(svc, timeout: float = 5.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


# --- T9 (FR-08, FR-09) ---

def test_t9_message_reply_with_tool_round(server, root):
    gate = asyncio.Event()
    provider = StubProvider(script=[tool_reply("work_status", {"uuid": B}),
                                    text_reply("Item B is at implement.", reasoning="Check B.")], gate=None)
    app, svc, seen = make_app(server, root, provider)

    async def go(client):
        out = {}
        provider.gate = gate
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                              json={"content": "Where is B?", "model": f"local/{PLANNER_MODEL}"})
        out["first"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                              json={"content": "again"})
        out["busy"] = (r.status, await r.json())
        gate.set()
        await wait_idle(svc)
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "  "})
        out["empty"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                              json={"content": "x", "model": "local/unknown-model"})
        out["model"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                              json={"content": "x", "profile": "No Such Profile"})
        out["profile"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions/new-deadbeef/messages", headers=post_headers(),
                              json={"content": "x"})
        out["unknown"] = r.status
        r = await client.post("/api/chat/sessions/project/messages", headers=headers(**{"Origin": ORIGIN}),
                              json={"content": "x"})
        out["no-token"] = r.status
        r = await client.get("/api/chat/sessions/project", headers=headers())
        out["view"] = await r.json()
        r = await client.get("/api/chat/sessions", headers=headers())
        out["list"] = await r.json()
        r = await client.get(f"/api/chat/context?session=project&model=local/{PLANNER_MODEL}", headers=headers())
        out["context"] = (r.status, await r.json())
        r = await client.get("/api/chat/models", headers=headers())
        out["models"] = await r.json()
        r = await client.get("/api/chat/profiles", headers=headers())
        out["profiles"] = await r.json()
        return out

    out = with_client(app, go)
    status, body = out["first"]
    assert status == 202 and re.fullmatch(r"[0-9a-f]{8}", body["reply"])
    assert out["busy"][0] == 409 and "error" in out["busy"][1]
    assert out["empty"] == (400, {"error": "content: must be a non-empty string", "field": "content"})
    assert out["model"][0] == 400 and out["model"][1]["field"] == "model"
    assert out["profile"][0] == 400 and out["profile"][1]["field"] == "profile"
    assert out["unknown"] == 404 and out["no-token"] == 403

    reply = body["reply"]
    types = [t for t, d in seen if d.get("reply") == reply]
    assert types[-1] == "chat.message" and types.count("chat.message") == 1
    deltas = [d for t, d in seen if t == "chat.delta" and d["reply"] == reply]
    assert [d["kind"] for d in deltas] == ["tool_call", "reasoning", "text", "text"]
    assert deltas[0]["tool_call"] == {"id": "call00001", "name": "work_status", "arguments": {"uuid": B}}
    assert "".join(d["text"] for d in deltas if d["kind"] == "text") == "Item B is at implement."

    events = [e for e in out["view"]["events"] if e["type"] == "message"]
    assert [(e["role"], bool(e.get("tool_calls"))) for e in events] == [
        ("user", False), ("assistant", True), ("tool", False), ("assistant", False)]
    assert json.loads(events[2]["content"])["current_stage"] == "implement"
    final = events[3]
    assert final["content"] == "Item B is at implement." and final["reasoning"] == "Check B."
    assert final["stats"]["tokens_per_s"] == 10.0 and final["model"] == {"provider": "local", "model": PLANNER_MODEL}
    assert final["profile"] == "software-engineering planner"
    file_lines = (root / "ai" / "chat" / "sessions" / "project.jsonl").read_text().splitlines()
    assert [json.loads(line) for line in file_lines] == out["view"]["events"]

    sent = provider.calls[0]
    assert sent["model"] == PLANNER_MODEL and sent["sampling"] == {"temperature": 0.3, "top_p": 0.95}
    assert sent["messages"][0]["content"].startswith("You are the planner")
    assert sorted(t["function"]["name"] for t in sent["tools"]) == ["assess_approval", "propose_audit_index", "propose_commit_message", "propose_dispositions", "propose_document", "propose_task_entry", "read_guide", "read_template", "work_status"]  # propose_commit_message: change-4ada53af (operator decision 2026-12-19)
    assert provider.calls[1]["messages"][-1]["role"] == "tool"

    entry = out["list"]["sessions"][0]
    assert entry["id"] == "project" and entry["messages"] == 3  # user and assistant messages
    assert out["view"]["reply"] is None and out["view"]["status"] is None
    assert out["context"][0] == 200 and out["context"][1]["window"] == 32768 and out["context"][1]["estimate"] > 0
    local = next(p for p in out["models"]["providers"] if p["name"] == "local")
    assert PLANNER_MODEL in local["models"] and out["models"]["planner"] == f"local/{PLANNER_MODEL}"
    assert [p["name"] for p in out["profiles"]["profiles"]] == ["System Default", "software-engineering planner"]
    assert out["profiles"]["default"] == "software-engineering planner"


def test_t9_provider_error_ends_reply(server, root):
    provider = StubProvider(script=[RuntimeError("endpoint down")])
    app, svc, seen = make_app(server, root, provider)

    async def go(client):
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "hi"})
        reply = (await r.json())["reply"]
        await wait_idle(svc)
        r = await client.get("/api/chat/sessions/project", headers=headers())
        return reply, await r.json()

    reply, view = with_client(app, go)
    assert view["events"][-1]["type"] == "error" and "endpoint down" in view["events"][-1]["text"]
    assert ("chat.message", {"session": "project", "reply": reply}) in seen


def test_t9_no_planner_configured(server, root):
    (root / "ai" / "config.yaml").write_text("loop: {}\n")
    app, svc, seen = make_app(server, root, StubProvider())

    async def go(client):
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "hi"})
        m = await client.get("/api/chat/models", headers=headers())
        return r.status, await r.json(), await m.json()

    status, body, models = with_client(app, go)
    notice = "No planner model configured (webui.planner in ai/config.yaml)."
    assert status == 400 and body["error"] == notice and models["notice"] == notice


# --- T10 (FR-09, FR-03-04) ---

def test_t10_item_sessions(server, root):
    app, svc, seen = make_app(server, root, StubProvider())

    async def go(client):
        out = {}
        for name in ("first", "second"):
            r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "item", "uuid": A})
            out[name] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "item", "uuid": "ffffffff"})
        out["unknown"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "new"})
        out["new"] = (r.status, await r.json())
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "other"})
        out["bad"] = r.status
        r = await client.get(f"/api/chat/sessions/item-{A}", headers=headers())
        out["view"] = await r.json()
        r = await client.get(f"/api/chat/sessions?q={A}", headers=headers())
        out["search"] = await r.json()
        r = await client.get("/api/chat/sessions/item-ffffffff", headers=headers())
        out["missing"] = r.status
        return out

    out = with_client(app, go)
    assert out["first"][0] == 201 and out["first"][1]["created"] is True
    assert out["second"][0] == 200 and out["second"][1]["session"] == out["first"][1]["session"]
    session = out["first"][1]["session"]
    assert session["id"] == f"item-{A}" and session["kind"] == "item" and session["title"] == f"{A} Alpha title"
    assert session["model"] == {"provider": "local", "model": PLANNER_MODEL}
    assert out["unknown"][0] == 404 and "error" in out["unknown"][1]
    assert out["new"][0] == 201 and re.fullmatch(r"new-[0-9a-f]{8}", out["new"][1]["session"]["id"])
    assert out["bad"] == 400 and out["missing"] == 404
    expected = items_service.item(root, MANIFEST, A)
    assert out["view"]["status"] == {"current_stage": expected["current_stage"],
                                     "next_action": expected["next_action"]}
    assert out["view"]["status"]["current_stage"] == "change"
    assert [s["id"] for s in out["search"]["sessions"]] == [f"item-{A}"]


# --- T11 (NFR-02) ---

def test_t11_key_never_leaves_the_provider(server, root, caplog):
    provider = StubProvider(script=[RuntimeError(f"401 invalid key {KEY}")], secret=KEY)
    app, svc, seen = make_app(server, root, provider)
    bodies: list[str] = []

    async def go(client):
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "hi"})
        bodies.append(await r.text())
        await wait_idle(svc)
        for path in ("/api/chat/sessions/project", "/api/chat/sessions", "/api/chat/models",
                     "/api/chat/profiles", "/api/chat/context?session=project"):
            r = await client.get(path, headers=headers())
            bodies.append(await r.text())

    with caplog.at_level(logging.DEBUG):
        with_client(app, go)
    files = [p.read_text() for p in (root / "ai" / "chat" / "sessions").iterdir()]
    assert any("REDACTED" in f for f in files)
    for text in files + bodies + [json.dumps(seen)] + [r.getMessage() for r in caplog.records]:
        assert KEY not in text


# --- T12 (FR-10) ---

def test_t12_chat_front_end_static_checks():
    chat = (STATIC / "chat.js").read_text()
    app_js = (STATIC / "app.js").read_text()
    for text in (chat, app_js):
        assert not re.search(r"https?://", text)
        assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    assert re.search(r"^export function initChat\(api\)", chat, re.M)
    assert "on('chat.delta'" in chat and "on('chat.message'" in chat
    assert "e.key === 'Enter'" in chat and "!e.shiftKey" in chat
    assert "textContent" in chat and "createElement" in chat
    assert "import { initChat } from '/static/chat.js';" in app_js
    assert "initChat({" in app_js and "onShell" in app_js
    page = (STATIC / "index.html").read_text()
    assert 'id="chatBody"' in page and not re.search(r"\sstyle\s*=", page)


# --- T13 (FR-11) ---

def test_t13_config_template_planner_line():
    text = (REPO / "ai" / "engine" / "config.template.yaml").read_text()
    block = text[text.index("# webui:"):]
    assert ('#   planner: { provider: omlx, model: "<model>" }   # default planner model '
            '(design-7d400678 §9.2)') in block.splitlines()


# --- change-6f872f37 (audit-e534ddb0 F-01): providers are built off the event loop ---

LAG_LIMIT = 0.2  # seconds, against a 0.5 s blocking factory


def test_6f872f37_t1_models_off_loop(server, root):
    from chat_support import LoopLag, slow_factory_for
    provider = StubProvider()
    app, svc, _ = make_app(server, root, provider)
    made: list[str] = []
    svc.providers.factory = slow_factory_for(provider, 0.5, made)

    async def go(client):
        async with LoopLag() as lag:
            r = await client.get("/api/chat/models", headers=headers())
            body = await r.json()
        return r.status, body, lag.largest

    status, body, largest = with_client(app, go)
    assert status == 200 and made == ["local"]
    assert [e["name"] for e in body["providers"]] == ["local"] and PLANNER_MODEL in body["providers"][0]["models"]
    assert largest < LAG_LIMIT, f"event loop blocked for {largest:.3f} s"


def test_6f872f37_t2_reply_off_loop(server, root):
    from chat_support import LoopLag, slow_factory_for
    provider = StubProvider(script=[text_reply("Built off the loop.")])
    app, svc, _ = make_app(server, root, provider)
    made: list[str] = []
    svc.providers.factory = slow_factory_for(provider, 0.5, made)

    async def go(client):
        r = await client.get("/api/chat/models", headers=headers())   # model list cached
        assert r.status == 200
        # a changed provider configuration empties the instance cache; the list stays cached
        (root / "ai" / "config.yaml").write_text(CONFIG.replace(
            'base_url: "http://127.0.0.1:9/v1"', 'base_url: "http://127.0.0.1:9/v1"\n    request_timeout_seconds: 5'))
        async with LoopLag() as lag:
            r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                                  json={"content": "Build it", "model": f"local/{PLANNER_MODEL}"})
            status = r.status
            await wait_idle(svc)
        view = await (await client.get("/api/chat/sessions/project", headers=headers())).json()
        return status, view, lag.largest

    status, view, largest = with_client(app, go)
    assert status == 202 and made == ["local", "local"]
    assert view["events"][-1]["role"] == "assistant" and view["events"][-1]["content"] == "Built off the loop."
    assert largest < LAG_LIMIT, f"event loop blocked for {largest:.3f} s"
