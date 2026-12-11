"""Web GUI interaction reliability (change-94f50b11; prompt-94f50b11 T1 to T10).

Server parts: the running flag of proposals (FR-03), the review and proposal
ids of waiting entries (FR-04), the git area of the event hub (FR-06), the
model setting of a session (FR-07 (a)), Cache-Control and the model list
refresh (FR-08). Front-end parts are static checks of busy.js, chat.js,
app.js and the Documents, Work items and Dashboard screens (FR-01 to FR-09).
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from chat_support import PLANNER_MODEL, OTHER_MODEL, StubProvider, text_reply
from proposal_support import CONFIG, MANIFEST, args
from webui_support import PORT, REPO, TOKEN, headers, with_client

import events
import fixture_project as fx
from chat import proposals, sessions
from fixture_project import A
from providers import ConfigError
from services import approvals as approvals_service
from services import items as items_service
from services import status as status_service
from test_webui_approvals import (U, _review, build, events_of, make_app, post, post_headers,
                                  proposed_change, wait_idle)

STATIC = REPO / "ai" / "webui" / "static"
PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
BUSY_JS = STATIC / "busy.js"
CHAT_JS = STATIC / "chat.js"
APP_JS = STATIC / "app.js"
DOCS_JS = PLUGINS / "docs" / "screen.js"
ITEMS_JS = PLUGINS / "items" / "screen.js"
DASH_JS = PLUGINS / "dashboard" / "screen.js"


def _record(svc, session: str, kind: str = "issue", uuid: str | None = None) -> str:
    proposal, problems = proposals.validate(svc.project_root, MANIFEST, args(kind, uuid))
    assert problems == [], problems
    return proposals.record(svc.store, session, proposal)


# --- T1 (FR-03): running while a reply of the proposal's session runs ---

def test_t1_proposals_running(server, tmp_path):
    root = build(tmp_path)
    gate = asyncio.Event()
    provider = StubProvider(script=[text_reply("held")])
    app, svc = make_app(server, root, provider)
    svc.store.create("project")
    other = sessions.new_id()
    svc.store.create(other)
    held = _record(svc, "project")
    idle = _record(svc, other, "change", U)

    async def go(client):
        provider.gate = gate
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "hi"})
        assert r.status == 202
        during = await (await client.get("/api/proposals?state=pending", headers=headers())).json()
        gate.set()
        await wait_idle(svc)
        after = await (await client.get("/api/proposals?state=pending", headers=headers())).json()
        return during["proposals"], after["proposals"]

    during, after = with_client(app, go)
    running = {p["id"]: p["running"] for p in during}
    assert running == {held: True, idle: False}
    assert {p["id"]: p["running"] for p in after} == {held: False, idle: False}


# --- T2 (FR-04): waiting entries carry the review and proposal ids ---

def test_t2_waiting_entry_ids(server, tmp_path):
    root = build(tmp_path)
    proposed_change(root)
    app, svc = make_app(server, root, planner=False)
    rid = _review(svc, f"item-{U}")
    pid = _record(svc, "project")
    waiting = status_service.dashboard(root, MANIFEST)["waiting"]
    review = [w for w in waiting if w["kind"] == "review"]
    proposal = [w for w in waiting if w["kind"] == "proposal"]
    assert review == [{"kind": "review", "uuid": U, "review": rid,
                       "text": f"Review open: change of {U} Fix export paging"}]
    assert proposal == [{"kind": "proposal", "uuid": None, "path": None, "proposal": pid,
                         "text": "Proposal pending: issue of new work item"}]


# --- T3 (FR-06): commits and approvals made outside the GUI ---

def test_t3_git_area_events(server, tmp_path):
    root = build(tmp_path)  # work item A needs the change approval
    app = server.create_app(root, TOKEN, PORT)
    hub = app[server.HUB_KEY]
    manifest_fn = lambda: MANIFEST  # noqa: E731
    assert "git" in hub.areas and "git" in events.GENERATION_AREAS

    async def go():
        client = hub.subscribe()
        hub.prime()
        out = {"before": items_service.find(items_service.cached_items(root, hub, manifest_fn), A)}
        # a commit made with git outside the GUI, outside every other watched area
        (root / "notes.txt").write_text("outside the watched areas\n")
        fx.git(root, "add", "notes.txt")
        fx.git(root, "commit", "-q", "-m", "notes")
        generation = hub.generation
        out["commit"] = await hub.poll_once()
        out["commit_generation"] = hub.generation - generation
        out["message"] = client.queue.get_nowait()
        # approve.py as a subprocess: it writes and commits ai/approvals.yaml (not a watched area)
        ok, text = await asyncio.to_thread(approvals_service.run_approve, root, A, "change")
        assert ok, text
        generation = hub.generation
        out["approve"] = await hub.poll_once()
        out["approve_generation"] = hub.generation - generation
        out["after"] = items_service.find(items_service.cached_items(root, hub, manifest_fn), A)
        return out

    out = asyncio.run(go())
    assert out["commit"] == ["git"] and out["commit_generation"] == 1
    assert out["message"] == events.format_event("state", {"areas": ["git"]})
    assert out["approve"] == ["git"] and out["approve_generation"] == 1
    assert out["before"]["approvals"] == ["change"]
    assert out["after"]["approvals"] == [] and out["after"]["current_stage"] == "prompt"


# --- T4 (FR-06): outside git, and a project in a subfolder of a repository ---

def _minimal_project(root: Path) -> Path:
    (root / "ai" / "workspace").mkdir(parents=True)
    return root


def test_t4_git_area_paths(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    outside = _minimal_project(tmp_path / "plain")
    assert server.git_area(outside) is None
    app = server.create_app(outside, TOKEN, PORT)
    assert "git" not in app[server.HUB_KEY].areas
    assert app[server.HUB_KEY].snapshot()  # the other areas are scanned without error

    repo = tmp_path / "repo"
    repo.mkdir()
    fx.git(repo, "init", "-q")
    inner = _minimal_project(repo / "sub" / "project")
    git_dir = (repo / ".git").resolve()
    expected = [git_dir / "HEAD", git_dir / "index", git_dir / "packed-refs", git_dir / "refs"]
    assert [p.resolve() for p in server.git_area(inner)] == expected
    app = server.create_app(inner, TOKEN, PORT)
    assert [p.resolve() for p in app[server.HUB_KEY].areas["git"]] == expected
    # a list of paths: each scanned; a missing path (no packed-refs yet, no index) adds nothing
    scanned = events._scan_area(app[server.HUB_KEY].areas["git"])
    assert str(git_dir / "HEAD") in {str(Path(k).resolve()) for k in scanned}


# --- T5 (FR-07 (a)): the model choice is a session setting ---

def test_t5_settings_model(server, tmp_path):
    root = build(tmp_path)
    (root / "ai" / "config.yaml").write_text(CONFIG.replace(
        "providers:\n", "providers:\n  ant: {kind: anthropic, api_key_env: NOT_SET_94F5}\n", 1))
    app, svc = make_app(server, root)

    async def go(client):
        out = {}
        path = "/api/chat/sessions/project/settings"
        out["ok"] = await post(client, path, {"model": f"local/{OTHER_MODEL}"})
        out["view"] = await (await client.get("/api/chat/sessions/project", headers=headers())).json()
        before = len(events_of(root, "project"))
        out["unknown"] = await post(client, path, {"model": "local/no-such-model"})
        out["unusable"] = await post(client, path, {"model": "ant/claude-model"})
        out["shape"] = await post(client, path, {"model": 3})
        out["added"] = len(events_of(root, "project")) - before
        return out

    out = with_client(app, go)
    status, body = out["ok"]
    assert status == 200 and body["session"]["model"] == {"provider": "local", "model": OTHER_MODEL}
    assert out["view"]["session"]["model"] == {"provider": "local", "model": OTHER_MODEL}
    settings = [e for e in events_of(root, "project") if e.get("type") == "settings"]
    assert settings[-1]["model"] == {"provider": "local", "model": OTHER_MODEL}
    for name in ("unknown", "unusable", "shape"):
        status, body = out[name]
        assert status == 400 and body == {"error": "model: not a usable listed model", "field": "model"}, name
    assert out["added"] == 0
    index = json.loads((root / "ai" / "chat" / "sessions" / "index.json").read_text())
    stored = next(e for e in index["sessions"] if e["id"] == "project")
    assert stored["model"] == {"provider": "local", "model": OTHER_MODEL}


# --- T6 (FR-08): Cache-Control and the model list refresh ---

def test_t6_cache_control(server, tmp_path):
    root = build(tmp_path)
    app, svc = make_app(server, root)

    async def go(client):
        out = {}
        r = await client.get("/api/dashboard/", headers=headers())
        out["dashboard"] = (r.status, r.headers.get("Cache-Control"))
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "new"})
        out["create"] = (r.status, r.headers.get("Cache-Control"))
        r = await client.get("/api/chat/sessions/new-00000000", headers=headers())
        out["missing"] = (r.status, r.headers.get("Cache-Control"))
        r = await client.get("/api/shell", headers=headers(cookie=None))
        out["unsigned"] = (r.status, r.headers.get("Cache-Control"))
        r = await client.get("/static/app.js", headers=headers())
        out["static"] = (r.status, r.headers.get("Cache-Control"))
        r = await client.get("/api/events", headers=headers())
        out["events"] = (r.status, r.headers.get("Cache-Control"))
        r.close()
        return out

    out = with_client(app, go)
    assert out["dashboard"] == (200, "no-store")
    assert out["create"] == (201, "no-store")
    assert out["missing"] == (404, "no-store")
    assert out["unsigned"] == (401, "no-store")
    assert out["static"] == (200, None)
    assert out["events"] == (200, "no-cache")


def test_t6_models_refresh(server, tmp_path):
    root = build(tmp_path)
    app, svc = make_app(server, root)
    stub = StubProvider()
    state = {"fail": True, "built": 0}

    def factory(name, pcfg):
        state["built"] += 1
        if state["fail"]:
            raise ConfigError("no key for local")
        return stub

    svc.providers.factory = factory
    invalidated = []
    original = svc.providers.invalidate

    def spy():
        invalidated.append(True)
        original()

    svc.providers.invalidate = spy

    async def go(client):
        out = []
        for query in ("", "", "?refresh=1"):
            r = await client.get(f"/api/chat/models{query}", headers=headers())
            body = await r.json()
            local = next(p for p in body["providers"] if p["name"] == "local")
            out.append((r.status, r.headers.get("Cache-Control"), local["usable"], state["built"],
                        len(invalidated)))
            state["fail"] = False  # the provider can be built from now on
        return out

    first, cached, refreshed = with_client(app, go)
    assert first == (200, "no-store", False, 1, 0)
    assert cached == (200, "no-store", False, 1, 0)  # the list and the failure are remembered
    assert refreshed == (200, "no-store", True, 2, 1)  # invalidate, then the provider is built again


# --- T7 (FR-01, FR-02, FR-04, FR-05, FR-07, FR-08): busy.js and chat.js ---

def _no_unsafe(text: str) -> None:
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    assert ".style." not in text and "setAttribute('style'" not in text
    assert "<script" not in text and "eval(" not in text and "new Function" not in text
    assert not re.search(r"https?://", text)


def test_t7_busy_js():
    busy = BUSY_JS.read_text()
    assert "change-94f50b11" in busy
    for name in ("export async function runBusy(button, fn)", "export function interacting()",
                 "export function afterInteraction(fn)"):
        assert name in busy, name
    assert "if (button.dataset.busy) return undefined;" in busy
    assert "button.disabled = true;" in busy and "button.setAttribute('aria-busy', 'true');" in busy
    assert "button.textContent = label + SUFFIX;" in busy and "const SUFFIX = '…';" in busy
    assert re.search(r"\} finally \{[\s\S]*if \(button\.isConnected\) \{[\s\S]*button\.textContent = label;", busy)
    assert "return pressed || actions > 0;" in busy
    assert "addEventListener('pointerdown'" in busy and "addEventListener('pointerup'" in busy
    assert "const queue = new Set();" in busy  # a function queued twice runs once
    assert "setTimeout(flush, 0)" in busy      # after the click that follows the release
    _no_unsafe(busy)


def test_t7_chat_js():
    chat = CHAT_JS.read_text()
    assert "import { runBusy, interacting, afterInteraction } from '/static/busy.js';" in chat
    # FR-01: every action button through runBusy
    for text in ("busyButton('Approve', ", "busyButton('Accept', ", "busyButton('Regenerate', ",
                 "busyButton('Refresh models', ", "runBusy(sendReject, ", "runBusy(send, sendMessage)",
                 "const b = button(label, className, () => runBusy(b, fn));"):
        assert text in chat, text
    for label in ("Edit", "Delete"):
        assert re.search(rf"const b = button\('{label}', [\s\S]{{0,300}}runBusy\(b, \(\) => act\('{label}'", chat), label
    # FR-02: compare with the data last drawn; deferred while interacting
    assert "JSON.stringify({ view: state.view, models: state.models" in chat
    assert "if (key === state.drawn) return;" in chat
    assert "if (interacting()) { afterInteraction(requestDraw); return; }" in chat
    # FR-04: focus and keep in view; scrollEnd only conditionally
    assert "card.scrollIntoView({ block: 'center' })" in chat and "card.scrollIntoView({ block: 'nearest' })" in chat
    assert "else if (end || state.sent || state.fresh) scrollEnd();" in chat
    assert "msgs.scrollHeight - msgs.scrollTop - msgs.clientHeight <= END_SLACK" in chat and "const END_SLACK = 24;" in chat
    calls = [line for line in chat.splitlines() if "scrollEnd();" in line]
    assert calls and all("if (" in line for line in calls), calls
    assert "async function openItem(uuid, focus)" in chat and "openSession(body.session.id, focus);" in chat
    assert "card.dataset.review = r.id" in chat and "card.dataset.proposal = p.id" in chat
    # FR-05: the open session reloads on a 'chat' state event, debounced, not while a reply streams
    assert "const STATE_DEBOUNCE = 300;" in chat
    assert re.search(r"areas\.includes\('chat'\)[\s\S]{0,300}if \(!state\.pending\) loadSession\(\);[\s\S]{0,40}STATE_DEBOUNCE",
                     chat)
    # FR-07: saved at once; never replaced by another option
    assert "/settings`, { model: key });" in chat and "runBusy(send, async () => {" in chat
    assert "options[0]" not in chat
    assert "`${model} (unavailable: ${reason})`" in chat and "'not listed'" in chat
    assert ("`The session's model ${state.unavailable.key} is unavailable: ${state.unavailable.reason}. "
            "Choose a model or refresh the list.`") in chat
    assert "send.disabled = Boolean(state.view && state.view.reply) || Boolean(state.unavailable);" in chat
    # FR-08
    assert "get('/api/chat/models?refresh=1')" in chat
    _no_unsafe(chat)


# --- T8 (FR-01, FR-03, FR-09): the Documents screen ---

def test_t8_docs_js():
    docs = DOCS_JS.read_text()
    assert "import { runBusy, interacting, afterInteraction } from '/static/busy.js';" in docs
    assert "busyButton('Accept', " in docs and docs.count("busyButton('Save', ") == 2
    assert "runBusy(sendReject, " in docs and "runBusy(sendAsk, " in docs
    # FR-03
    assert "'A reply of the planner is running; the proposal can be decided when it ends.'" in docs
    assert re.search(r"if \(p\.running\) \{[^}]*RUNNING_NOTICE[^}]*return box;", docs)
    # FR-09: the open key goes only after the request succeeded; drafts kept while open
    assert "open.delete(`edit:" not in docs
    for route in ("/edit`, body);", "{ path, group, value: area.value });"):
        assert re.search(re.escape(route) + r"\s*closeEditor\(`edit:\$\{key\}`\);", docs), route
    assert "const drafts = new Map();" in docs and docs.count("draftArea(`edit:${key}`") == 2
    assert "function closeEditor(editKey)" in docs and "drafts.delete(editKey);" in docs
    # FR-02 and FR-04
    assert "if (interacting()) { afterInteraction(redraw); return; }" in docs and "if (key === drawn) return;" in docs
    assert "params.proposal ? PROPOSAL + params.proposal : null" in docs
    _no_unsafe(docs)


# --- T9 (FR-01, FR-04): Work items, Dashboard, app.js ---

def test_t9_items_dashboard_app():
    items = ITEMS_JS.read_text()
    dash = DASH_JS.read_text()
    app = APP_JS.read_text()
    for text in (items, dash):
        assert "import { runBusy, interacting, afterInteraction } from '/static/busy.js';" in text
        assert "if (interacting()) { afterInteraction(redraw); return; }" in text
        assert "const text = JSON.stringify(latest);" in text and "if (text === drawn) return;" in text
    assert "runBusy(b, async () => {" in items and "runBusy(planner, async () => {" in items
    assert "{ review: out.review.id }" in items and "api.openPlannerSession(item.uuid, focus)" in items
    assert "b.disabled = false;" not in items  # runBusy restores the button
    assert "return link => runBusy(link, async () => {" in dash
    assert "api.openPlannerSession(entry.uuid, { review: entry.review })" in dash
    assert "{ proposal: entry.proposal }" in dash
    assert "openPlannerSession(uuid, focus) { return chat ? chat.openItem(uuid, focus)" in app
    for text in (items, dash, app):
        assert "innerHTML" not in text and "<script" not in text


# --- T10 (FR-04 server): no sessions, no change ---

def test_t10_waiting_without_sessions(tmp_path):
    root = build(tmp_path)
    proposed_change(root)
    assert not (root / sessions.SESSIONS_REL).exists()
    work = items_service.items(root, MANIFEST)
    full = status_service.dashboard(root, MANIFEST, work)
    base = status_service._dashboard(root, MANIFEST, work)
    assert full["waiting"] == base["waiting"] and full["waiting"]
    assert all(set(w) <= {"kind", "uuid", "text"} for w in full["waiting"])
