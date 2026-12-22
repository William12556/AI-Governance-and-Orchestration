"""Web GUI interaction reliability (change-94f50b11; prompt-94f50b11 T1 to T10).

change-347c1afe (FR-04; prompt-347c1afe R1 to R3): structural checks that
extract function bodies (balanced braces) from the front-end files and check
the calls inside them, not only that a text occurs somewhere.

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
    # change-347c1afe (FR-01): the save runs through state.saving, no longer through runBusy(send, ...)
    assert "/settings`, { model: key });" in chat and "state.saving = key;" in chat
    assert "options[0]" not in chat
    assert "`${model} (unavailable: ${reason})`" in chat and "'not listed'" in chat
    assert ("`The session's model ${state.unavailable.key} is unavailable: ${state.unavailable.reason}. "
            "Choose a model or refresh the list.`") in chat
    # change-347c1afe (FR-01): syncSend also disables Send while Send is busy or a save runs
    assert ("send.disabled = Boolean(send.dataset.busy) || Boolean(state.view && state.view.reply)\n"
            "      || Boolean(state.unavailable) || Boolean(state.saving);") in chat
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
    # change-9796bd57 (FR-02): proposalTools returns {head, body}; the notice is its head
    assert re.search(r"if \(p\.running\) \{[^}]*return \{ head: \[[^\]]*RUNNING_NOTICE[^\]]*\], body:", docs)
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


# --- change-347c1afe (FR-04): function bodies of the front-end files ---

def _body(text: str, opening: str) -> str:
    """The body of the function or handler starting at ``opening`` (change-347c1afe, FR-04).

    ``opening`` occurs once; the body runs from the first ``{`` after it to
    the brace that balances it. Strings, template literals and comments are
    skipped, so their braces do not count.
    """
    assert text.count(opening) == 1, opening
    i = text.index("{", text.index(opening) + len(opening))
    start, depth, n = i, 0, len(text)
    while i < n:
        c = text[i]
        if c in "'\"`":
            i += 1
            while i < n and text[i] != c:
                i += 2 if text[i] == "\\" else 1
        elif text.startswith("//", i):
            i = text.index("\n", i)
        elif text.startswith("/*", i):
            i = text.index("*/", i) + 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
        i += 1
    raise AssertionError(f"unbalanced body after {opening!r}")


def _statement(body: str, start: str) -> str:
    """The statement of ``body`` that begins with ``start``, up to its ``;``."""
    assert body.count(start) == 1, start
    i = body.index(start)
    return body[i:body.index(";", i) + 1]


def test_r1_chat_js_bodies():
    """R1 (FR-04 (a), (c), (d); FR-01): renderPickers, syncSend, the picker handler, sendClicked."""
    chat = CHAT_JS.read_text()
    # (a) audit M14: an unmatched wanted model is marked unavailable; no first option chosen
    pickers = _body(chat, "function renderPickers()")
    assert re.search(r"const match = options\.find\(o => o\.value === wanted\);\s*"
                     r"if \(match\) modelSel\.value = match\.value;\s*"
                     r"else if \(wanted\) markUnavailable\(wanted, groups\);", pickers)
    assert "options[0]" not in pickers and "selectedIndex = 0" not in pickers
    mark = _body(chat, "function markUnavailable(wanted, groups)")
    assert "o.selected = true;" in mark and "modelSel.value = wanted;" in mark
    assert "state.unavailable = { key: wanted, reason };" in mark
    # (d) syncSend reads state.saving for Send and disables the picker
    sync = _body(chat, "function syncSend()")
    send_disabled = _statement(sync, "send.disabled =")
    assert "Boolean(state.saving)" in send_disabled and "Boolean(send.dataset.busy)" in send_disabled
    assert "Boolean(state.unavailable)" in send_disabled and "state.view.reply" in send_disabled
    # change-9796bd57 (FR-08): the picker statement verbatim (audit-347c1afe F-02)
    assert _statement(sync, "modelSel.disabled =") == \
        "modelSel.disabled = Boolean(state.saving) || Boolean(send.dataset.busy);"
    # (c) audit M17: the handler posts the settings and reloads after it; not through runBusy(send
    handler = _body(chat, "modelSel.addEventListener('change', async () =>")
    assert "runBusy(" not in handler
    assert "if (!key) return;" in handler
    saving = handler.index("state.saving = key;")
    posted = handler.index("await post(`/api/chat/sessions/${encodeURIComponent(id)}/settings`, { model: key });")
    reload = handler.index("if (id === state.current) await loadSession();")
    assert saving < handler.index("syncSend();") < posted < reload
    assert "showComposerError(`Model: ${err.message}`);" in handler and "state.drawn = null;" in handler
    tail = handler[handler.index("} finally {"):]
    assert handler.index("} finally {") > reload
    # change-9796bd57 (FR-08): after syncSend, focus returns to the picker that had it
    assert re.search(r"\} finally \{\s*state\.saving = false;\s*syncSend\(\);\s*"
                     r"if \(hadFocus && !modelSel\.disabled\) modelSel\.focus\(\);(\s*//[^\n]*)?\s*\}", tail)
    # sendClicked: the picker is disabled for the send, and enabled again after it
    clicked = _body(chat, "function sendClicked()")
    assert re.search(r"const done = runBusy\(send, sendMessage\);\s*syncSend\(\);\s*done\.then\(syncSend\);", clicked)


def test_r2_busy_js_bodies():
    """R2 (FR-04 (b), (f); FR-03): the pressed state, its ends and PRESS_LIMIT."""
    busy = BUSY_JS.read_text()
    assert "const PRESS_LIMIT = 10000;" in busy
    # (b) audit M15: pointerdown sets the pressed state and starts the limit timer
    down = _body(busy, "document.addEventListener('pointerdown', () =>")
    assert "pressed = true;" in down
    assert "pressTimer = setTimeout(release, PRESS_LIMIT);" in down
    release = _body(busy, "function release()")
    assert "clearTimeout(pressTimer);" in release
    assert release.index("pressed = false;") < release.index("schedule();")
    # (f) the further ends of a press
    up = _body(busy, "function releaseIfUp(event)")
    assert re.search(r"if \(pressed && event\.buttons === 0\) release\(\);", up)
    for event in ("pointermove", "pointerover"):
        assert f"document.addEventListener('{event}', releaseIfUp, true);" in busy, event
    assert "document.addEventListener('contextmenu', release, true);" in busy
    hidden = _body(busy, "document.addEventListener('visibilitychange', () =>")
    assert "if (document.visibilityState === 'hidden') release();" in hidden
    for event in ("pointerup", "pointercancel"):
        assert f"document.addEventListener('{event}', release, true);" in busy, event


def test_r3_screen_active():
    """R3 (FR-04 (e), (g); FR-02): api.active() and the active check of each queued redraw."""
    select = _body(APP_JS.read_text(), "async function select(id, params)")
    assert "active() { return mine === generation; }," in select
    assert "const mine = ++generation;" in select
    for path in (DASH_JS, DOCS_JS, ITEMS_JS):
        redraw = _body(path.read_text(), "function redraw()")
        check = redraw.index("if (api.active && !api.active()) return;")
        assert check < redraw.index("if (interacting()) { afterInteraction(redraw); return; }"), path


# --- T10 (FR-04 server): no sessions, no change ---

def test_t10_waiting_without_sessions(tmp_path):
    root = build(tmp_path)
    proposed_change(root)
    assert not (root / sessions.SESSIONS_REL).exists()
    work = items_service.items(root, MANIFEST)
    full = status_service.dashboard(root, MANIFEST, work)
    base = status_service._dashboard(root, MANIFEST, work)
    assert full["waiting"] == base["waiting"] and full["waiting"]
    assert all(set(w) <= {"kind", "uuid", "stage", "text"} for w in full["waiting"])
