"""Dashboard and Work items plugins, shell navigation and carried-over 1b items (change-1577d969).

T10 (routes with the real plugin folder), T12 (engine area re-resolved after
a configuration change), T13 (static checks of the screens and the shell)
and T14 (aiohttp floor) of prompt-1577d969. T11 is in test_webui_plugins.py.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from fixture_project import A, B, C
from manifest import load_manifest, locate_manifest
from services import items as items_service
from services import status as status_service

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
SCREENS = [PLUGINS / "dashboard" / "screen.js", PLUGINS / "items" / "screen.js",
           PLUGINS / "docs" / "screen.js"]  # docs: change-b82c3087 (prompt-b82c3087 amendment 2)
APP_JS = REPO / "ai" / "webui" / "static" / "app.js"
CHAT_JS = REPO / "ai" / "webui" / "static" / "chat.js"  # change-e534ddb0
SPLIT_JS = REPO / "ai" / "webui" / "static" / "split.js"  # change-7517d2b2
SETTINGS_JS = REPO / "ai" / "webui" / "static" / "chat-settings.js"  # change-b6ea5352


@pytest.fixture
def fixture_root(tmp_path: Path) -> Path:
    return fx.build(tmp_path / "proj", MANIFEST)


# --- T10 ---

def test_t10_routes(server, fixture_root):
    """FR-06: the core plugins answer with the service results; unknown UUID gives 404."""
    app = server.create_app(fixture_root, TOKEN, PORT)  # the real plugin folder

    async def go(client):
        out = {}
        for path in ("/api/shell", "/api/dashboard/", "/api/items/", f"/api/items/{B}", "/api/items/ffffffff"):
            r = await client.get(path, headers=headers())
            out[path] = (r.status, r.headers.get("Content-Type", ""), await r.json())
        r = await client.get("/api/items/", headers=headers(cookie=None))
        out["no-cookie"] = r.status
        return out

    got = with_client(app, go)
    screens = [(s["id"], s["label"], s["order"]) for s in got["/api/shell"][2]["screens"]]
    assert screens == [("dashboard", "Dashboard", 10), ("items", "Work items", 20),
                       ("docs", "Documents", 30),  # docs: change-b82c3087 (amendment 2)
                       ("tasks", "Task register", 40),  # change-af917615 FR-05
                       ("engine", "Engine", 50),  # change-4ada53af (operator decision 2026-12-19)
                       ("tests", "Tests", 60),  # change-c33c9452 (operator decision 2026-12-19)
                       ("audits", "Audits", 70),  # change-af917615 FR-08
                       ("logs", "Logs", 80),  # change-c33c9452 (operator decision 2026-12-19)
                       ("git", "Git", 90),  # change-4ada53af (operator decision 2026-12-19)
                       ("settings", "Settings", 100),  # change-3da86f31 (FR-03)
                       ("help", "Help", 110)]  # change-9d647a8e (FR-03)

    status, ctype, body = got["/api/dashboard/"]
    assert status == 200 and ctype.startswith("application/json")
    assert body == status_service.dashboard(fixture_root, MANIFEST)

    status, _, body = got["/api/items/"]
    expected = items_service.items(fixture_root, MANIFEST)
    assert status == 200
    assert body == {**expected, "stages": [s.id for s in MANIFEST.stages]}
    assert [i["uuid"] for i in body["items"]] == [A, B, C]

    status, _, body = got[f"/api/items/{B}"]
    assert status == 200 and body == items_service.item(fixture_root, MANIFEST, B)

    status, ctype, body = got["/api/items/ffffffff"]
    assert status == 404 and ctype.startswith("application/json") and "error" in body
    assert got["no-cookie"] == 401


# --- T12 ---

def test_t12_engine_area_follows_config(server, fixture_root):
    """FR-09: after loop.state_dir changes, the new state folder is watched."""
    app = server.create_app(fixture_root, TOKEN, PORT)
    hub = app[server.HUB_KEY]
    new_state = fixture_root / "ai" / "runtime"

    async def go():
        hub.prime()
        (fixture_root / "ai" / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n')
        first = await hub.poll_once()
        new_state.mkdir()
        (new_state / "run.json").write_text("{}")
        second = await hub.poll_once()
        return first, second

    first, second = asyncio.run(go())
    assert "config" in first
    assert hub.areas["engine"] == new_state.absolute()
    assert second == ["engine"]


def test_t12_generation_counts_state_events(tmp_path):
    """FR-05: the generation counts state events for workspace, engine and config only."""
    import events

    hub = events.EventHub({})
    for areas, expected in ((["chat"], 0), (["workspace"], 1), (["tasks", "engine"], 2), (["config"], 3)):
        hub.publish("state", {"areas": areas})
        assert hub.generation == expected
    hub.publish("toast", {"areas": ["workspace"]})
    assert hub.generation == 3


# --- T13 ---

@pytest.mark.parametrize("path", SCREENS + [APP_JS, SPLIT_JS, CHAT_JS, SETTINGS_JS],  # split.js: change-7517d2b2 (T4); chat.js: change-e534ddb0 (T12); chat-settings.js: change-b6ea5352 (T11)
                          ids=lambda p: p.parent.name + "/" + p.name)
def test_t13_static_checks(path):
    """FR-07 to FR-09: no external URL; no innerHTML; screens export render."""
    text = path.read_text()
    assert not re.search(r"https?://", text)
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    if path in SCREENS:
        assert re.search(r"^export (async )?function render\(api\)", text, re.M)
        assert "textContent" in text


def test_t13_shell_api_open():
    """FR-09: api gains open(screenId, params) and params."""
    text = APP_JS.read_text()
    assert re.search(r"async function select\(id, params\)", text)
    assert re.search(r"\n\s+params,", text)
    assert re.search(r"open\(screenId, openParams\) \{[^}]*select\(screenId, openParams\)", text)


# --- T14 ---

def test_t14_aiohttp_floor():
    """FR-09 (audit-12dc7ae4 F-02): aiohttp 3.10 or later."""
    lines = (REPO / "ai" / "webui" / "requirements.txt").read_text().splitlines()
    assert "aiohttp>=3.10,<4" in lines


# --- change-b82c3087 (prompt-b82c3087 T9, FR-07 part) ---

def test_b82_t9_table_header_rule():
    """change-b82c3087 FR-07: the sticky header has top 0 and an opaque background, and the
    scroll card has no top padding, so no scrolled row shows above the header."""
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    rule = re.search(r"\.tscroll thead th\{([^}]*)\}", css).group(1)
    assert "position:sticky" in rule and "top:0" in rule and "background:var(--bg)" in rule
    assert re.search(r"\.tscroll\{[^}]*padding-top:0[^}]*\}", css)


# --- change-b82c3087 (prompt-b82c3087 T9, FR-05 and FR-06 parts) ---

def test_b82_t9_docs_screen():
    """change-b82c3087 FR-05: the Documents screen reads only /api/docs/, follows api.params.path,
    re-fetches on state events and sets no service data as HTML."""
    text = (PLUGINS / "docs" / "screen.js").read_text()
    assert re.search(r"^export async function render\(api\)", text, re.M)
    assert "api.get('/api/docs/')" in text and "api.get(`/api/docs/view?path=${encodeURIComponent(" in text
    assert "params.path" in text and "api.on('state', refresh)" in text
    # prompt-b93e1a9b amendment 1 (d): the screen posts only to /api/proposals/, /api/docs/<uuid>/<kind>
    # and the chat messages route of the session api.openPlannerSession opens (change-b93e1a9b FR-08, FR-09)
    posts = re.findall(r"api\.post\(`([^`]*)`", text)
    assert posts and len(posts) == text.count("api.post(")
    for target in posts:
        assert (target.startswith("/api/proposals/${encodeURIComponent(p.id)}/")
                or target == "/api/docs/${encodeURIComponent(uuid)}/${encodeURIComponent(doc.kind)}"
                or (target == "/api/chat/sessions/${encodeURIComponent(session.id)}/messages"
                    and "const session = await api.openPlannerSession(" in text)), target
    assert "'generated'" in text and "'not in template'" in text and "Show closed" in text
    plugin = (PLUGINS / "docs" / "plugin.yaml").read_text()
    assert re.search(r"^id: docs$", plugin, re.M) and re.search(r"^order: 30$", plugin, re.M)


def test_b82_t9_items_links_open_docs():
    """change-b82c3087 FR-06: each document path in the Work items details panel is a link
    calling api.open('docs', {path}); no path is shown as plain code."""
    text = (PLUGINS / "items" / "screen.js").read_text()
    assert re.search(r"addEventListener\('click', \(\) => api\.open\('docs', \{ path \}\)\)", text)
    assert len(re.findall(r"docLink\(api, d\.path\)", text)) == 2
    assert "el('code', 'small', d.path)" not in text


# --- change-7517d2b2 (prompt-7517d2b2 T1 to T3) ---

def test_7517_t1_split_helper():
    """change-7517d2b2 FR-02: split.js exports splitPane, uses storage only inside try, keeps the
    share under 'aigo.split.' + key within 0.15 to 0.85 with default 0.45."""
    text = SPLIT_JS.read_text()
    assert re.search(r"^export function splitPane\(container, list, details, key\)", text, re.M)
    assert not re.search(r"https?://", text)
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    uses = [line for line in text.splitlines() if "localStorage" in line]
    assert uses and all(re.search(r"\btry \{", line) for line in uses)
    assert "const PREFIX = 'aigo.split.';" in text and "PREFIX + key" in text
    assert "const MIN = 0.15;" in text and "const MAX = 0.85;" in text and "const DEFAULT = 0.45;" in text
    assert "const STEP = 0.05;" in text and "'ArrowUp'" in text and "'ArrowDown'" in text
    assert "bar.tabIndex = 0;" in text and "setProperty('--split'" in text
    assert ".style." not in text.replace("container.style.setProperty", "")


@pytest.mark.parametrize("name", ["items", "docs"])
def test_7517_t2_screens_use_split(name):
    """change-7517d2b2 FR-03: each screen imports splitPane and splits its table card and details panel."""
    text = (PLUGINS / name / "screen.js").read_text()
    assert re.search(r"^import \{ splitPane \} from '/static/split\.js';$", text, re.M)
    assert re.search(rf"splitPane\(page, tableCard, details, '{name}'\)", text)


def test_7517_t3_fill_screen_bounded():
    """change-7517d2b2 FR-01: the context panel does not scroll when its child is a fill container;
    the divider and the shared height rules are present."""
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    assert re.search(r"main:has\(> \.fill\)\{[^}]*overflow:hidden[^}]*\}", css)
    assert re.search(r"\.fill\.split>\.splitbar\{display:block\}", css)
    assert re.search(r"\.fill\.split>\.tscroll\{[^}]*flex:var\(--split", css)
    assert re.search(r"\.fill\.split>\.details\{[^}]*flex:calc\(1 - var\(--split", css)
    assert re.search(r"\.splitbar\{[^}]*height:6px[^}]*cursor:row-resize[^}]*\}", css)


# --- change-ea3a0388 (prompt-ea3a0388 T1, T2) ---

def test_ea3_t1_list_shrinks():
    """change-ea3a0388 FR-01: the list of a fill screen sets no minimum height above 0, so it can
    shrink until every part of the screen ends inside the context panel."""
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    rule = re.search(r"\.fill>\.tscroll\{([^}]*)\}", css).group(1)
    heights = re.findall(r"min-height:([^;}]*)", rule)
    assert heights and all(h.strip() in ("0", "0px") for h in heights)


def test_ea3_t2_details_bottom_padding():
    """change-ea3a0388 FR-02: the details area has bottom padding, so the last card's bottom border
    stays inside the rounded scroll range."""
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    rule = re.search(r"\.fill\.split>\.details\{([^}]*)\}", css).group(1)
    assert re.search(r"padding-bottom:[1-9]\d*px", rule)


# --- change-b6ea5352 (prompt-b6ea5352 T11: FR-07, FR-08, FR-10) ---

@pytest.mark.parametrize("path", [SETTINGS_JS, CHAT_JS, APP_JS, PLUGINS / "items" / "screen.js"],
                         ids=lambda p: p.name if p.parent.name == "static" else p.parent.name + "/" + p.name)
def test_b6e_t11_no_inline_style_or_script(path):
    """No inline style attribute or element style, no inline script, no HTML strings (CSP)."""
    text = path.read_text()
    assert not re.search(r"\.style\.(?!setProperty\('--chf')", text), "inline style"
    assert "setAttribute('style'" not in text and 'setAttribute("style"' not in text
    assert "<script" not in text and "eval(" not in text and "new Function" not in text


def test_b6e_t11_settings_drawer():
    """FR-07: the drawer module, its tabs, Escape, and Save only with an edit; chat.js opens it."""
    text = SETTINGS_JS.read_text()
    assert re.search(r"^export function createSettings\(ctx\)", text, re.M)
    for tab in ("['profile', 'Profile']", "['model', 'Model']", "['chat', 'Chat']"):
        assert tab in text
    assert "e.key === 'Escape'" in text and "window.confirm(" in text
    assert "save.disabled = view.busy || readOnly || same(" in text
    for route in ("/api/chat/profiles", "/settings", "/api/chat/model?", "/api/chat/model/${action}", "/api/chat/tools?"):
        assert route in text, route
    chat = CHAT_JS.read_text()
    assert "import { createSettings } from '/static/chat-settings.js';" in chat
    assert "button('Settings'" in chat and "region.querySelector('.chead')" in chat
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    assert re.search(r"\.cbody\{position:relative\}", css)
    assert re.search(r"\.cdrawer\{position:absolute;top:0;right:0;bottom:0;[^}]*\}", css)
    assert re.search(r"\.cdbody\{[^}]*overflow:auto[^}]*\}", css)


def test_b6e_t11_tokens_per_second_rule():
    """FR-10: tokens/s only for a message with text and at least 16 generated tokens."""
    chat = CHAT_JS.read_text()
    assert "const MIN_RATE_TOKENS = 16;" in chat
    assert "stats.tokens_per_s != null && hasText && stats.completion_tokens >= MIN_RATE_TOKENS" in chat
    assert "statsLine(e.stats, Boolean(e.content && e.content.trim()))" in chat


def test_b6e_t11_planner_session_control():
    """FR-08: Work items details have a Planner session button; app.js passes openPlannerSession;
    initChat returns openItem, which posts {kind: item, uuid} and shows the chat region."""
    items = (PLUGINS / "items" / "screen.js").read_text()
    assert "'Planner session'" in items and "api.openPlannerSession(item.uuid)" in items
    app = APP_JS.read_text()
    # change-94f50b11 (FR-04): focus passed through
    assert re.search(r"openPlannerSession\(uuid, focus\) \{[^}]*chat\.openItem\(uuid, focus\)", app)
    assert "chat = initChat({" in app and "show: showChat" in app
    chat = CHAT_JS.read_text()
    assert "return { openItem };" in chat
    assert "post('/api/chat/sessions', { kind: 'item', uuid })" in chat and "if (show) show();" in chat


# --- change-866fc4ca (prompt-866fc4ca T1, T2) ---

def test_866_t1_context_panel_minimum():
    """change-866fc4ca FR-01: :root defines --ctxmin:260px; in Over/under the chat region's height
    is the smaller of its share and the space left after --ctxmin, never below 0."""
    css = (REPO / "ai" / "webui" / "static" / "app.css").read_text()
    root = re.search(r":root\{([^}]*)\}", css).group(1)
    assert re.search(r"--ctxmin:260px(;|$)", root)
    rule = re.search(r"body\.stack aside\{([^}]*)\}", css).group(1)
    height = re.search(r"(?:^|;)height:([^;]*)", rule).group(1).replace(" ", "")
    # change-9796bd57 (FR-07): the lower bound is --chmin (the chat head), no longer 0px
    assert height.startswith("max(var(--chmin),min(")
    assert "calc((100vh-var(--hdr))*var(--chf))" in height
    assert "calc(100vh-var(--hdr)-var(--ctxmin))" in height
    assert re.search(r"body\.stack aside\.collapsed\{height:auto\}", css)


def test_866_t2_app_js_custom_properties_only():
    """change-866fc4ca FR-01: app.js sets no element style except the --chf custom property, and
    keeps the stored share within 0.15 to 0.85 (the bound is in CSS only)."""
    app = APP_JS.read_text()
    assert re.findall(r"\.style\.\w+\(?'?[-\w]*", app) == [".style.setProperty('--chf"] * 2
    assert "saved.split >= 0.15 && saved.split <= 0.85" in app
    assert "Math.max(0.15, Math.min(0.85, below / total))" in app
