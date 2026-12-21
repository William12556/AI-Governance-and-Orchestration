"""Remediation of change-9d647a8e: symlink-safe guide discovery, the review card's
test line and api.openSession with session ids (change-250201d5 FR-01 to FR-03;
prompt-250201d5 R1 to R7).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, with_client
import fixture_project as fx
from manifest import load_manifest, locate_manifest
from services import help as help_service
from chat import tools

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
STATIC = REPO / "ai" / "webui" / "static"
APP_JS = STATIC / "app.js"
CHAT_JS = STATIC / "chat.js"
NODE = shutil.which("node")


# --- R1 (FR-02): guide discovery skips symlinks and entries outside the folder ---

LINKS = ("outside.md", "project.md", "alias.md", "folder.md")


@pytest.fixture
def linked(tmp_path: Path) -> Path:
    """
    ai/webui/doc/ holds a regular guide and four links: to a file outside the
    project, to a project file, to a guide of the same folder, to a folder.
    ai/engine/doc/ is itself a link to a real folder with one guide.
    """
    root = fx.build(tmp_path / "proj", MANIFEST)
    doc = root / "ai" / "webui" / "doc"
    fx.write(root, "ai/webui/doc/guide-real.md", "# Real\n")
    outside = tmp_path / "outside" / "secret.md"
    outside.parent.mkdir()
    outside.write_text("outside the project\n")
    fx.write(root, "ai/webui/secret.md", "a project file\n")
    (tmp_path / "somedir.md").mkdir()
    os.symlink(outside, doc / "outside.md")
    os.symlink(root / "ai" / "webui" / "secret.md", doc / "project.md")
    os.symlink(doc / "guide-real.md", doc / "alias.md")
    os.symlink(tmp_path / "somedir.md", doc / "folder.md")
    real = tmp_path / "engine-doc"
    real.mkdir()
    (real / "guide-linked-folder.md").write_text("# Linked folder\n")
    engine = root / "ai" / "engine"
    engine.mkdir(parents=True, exist_ok=True)
    os.symlink(real, engine / "doc")
    return root


def test_r1_guide_files_skip_links(linked):
    found = tools.guide_files(linked, MANIFEST)
    assert found["guide-real.md"] == linked / "ai" / "webui" / "doc" / "guide-real.md"
    assert found["guide-linked-folder.md"] == linked / "ai" / "engine" / "doc" / "guide-linked-folder.md"
    for name in LINKS:
        assert name not in found, name
    webui = [n for n, p in found.items() if p.parent == linked / "ai" / "webui" / "doc"]
    assert webui == ["guide-real.md"]


def test_r1_guide_route_and_read_guide_refuse_links(server, linked):
    app = server.create_app(linked, TOKEN, PORT)

    async def go(client):
        out = {}
        for name in (*LINKS, "guide-real.md", "guide-linked-folder.md"):
            r = await client.get("/api/help/guide", params={"name": name}, headers=headers())
            out[name] = (r.status, await r.json())
        r = await client.get("/api/help/", headers=headers())
        out["list"] = await r.json()
        return out

    got = with_client(app, go)
    for name in LINKS:
        status, body = got[name]
        assert status == 404 and "text" not in body, name
        assert name not in got["list"]["guides"]
    assert got["guide-real.md"] == (200, {"name": "guide-real.md", "text": "# Real\n"})
    assert got["guide-linked-folder.md"][0] == 200
    for name in LINKS:
        with pytest.raises(help_service.HelpError) as e:
            help_service.read_guide(linked, MANIFEST, name)
        assert e.value.status == 404

    ts = tools.ToolSet(linked, MANIFEST)
    for name in LINKS:
        text = asyncio.run(ts.dispatch("read_guide", {"name": name}))
        assert text.startswith("Error: unknown guide"), (name, text)
    assert asyncio.run(ts.dispatch("read_guide", {"name": "guide-real.md"})) == "# Real\n"


# --- R2 (FR-01): /api/items/activity adds test_line ---

B2, A1 = "bbbbbbb2", "aaaaaaa1"


def _test_record(root: Path, run_id: str, uuid: str, passed: int, failed: int, ended: str) -> None:
    folder = root / "ai" / "state" / "tests"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run_id}.json").write_text(json.dumps({
        "id": run_id, "uuid": uuid, "status": "pass" if not failed else "fail", "started": ended, "ended": ended,
        "counts": {"passed": passed, "failed": failed, "errors": 0, "skipped": 0}}))


def test_r2_activity_route_has_test_line(server, tmp_path):
    from services import status as status_service
    root = fx.build(tmp_path / "proj", MANIFEST)
    _test_record(Path(root), "t-00000001", B2, 5, 1, "2026-12-20T09:00:00+00:00")
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        out = []
        for uuid in (B2, A1):
            r = await client.get(f"/api/items/activity?uuid={uuid}", headers=headers())
            out.append((r.status, await r.json()))
        return out

    (s1, with_run), (s2, without) = with_client(app, go)
    assert s1 == 200 and s2 == 200
    assert with_run["test_line"] == status_service.test_line(root, B2) == "Tests: 5 passed, 1 failed (2026-12-20)"
    assert without["test_line"] == status_service.test_line(root, A1) == "Tests: none recorded"
    assert [t["id"] for t in with_run["tests"]] == ["t-00000001"] and without["tests"] == []


# --- node harness: chat.js with a stub DOM, stub busy.js and chat-settings.js ---

DOM_JS = r"""
class Text_ { constructor(t) { this._t = String(t); this.children = []; } get textContent() { return this._t; } }
class El {
  constructor(tag) {
    this.tagName = String(tag || '').toUpperCase(); this.children = []; this._t = ''; this.dataset = {};
    this.attrs = {}; this.style = {}; this.listeners = {}; this.scrollTop = 0; this.scrollHeight = 0;
    this.clientHeight = 0; this.value = ''; this.selectedIndex = -1; this.isConnected = true;
    this.parentElement = null; this.hidden = false; this.disabled = false; this.className = '';
    this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } };
  }
  _add(x) {
    const n = typeof x === 'string' ? new Text_(x) : x;
    if (n && n.fragment) { for (const c of n.children) this._add(c); return; }
    if (n instanceof El) n.parentElement = this;
    this.children.push(n);
  }
  append(...xs) { for (const x of xs) this._add(x); }
  appendChild(x) { this._add(x); return x; }
  prepend(...xs) { const old = this.children; this.children = []; this.append(...xs); this.children.push(...old); }
  replaceChildren(...xs) { this.children = []; this._t = ''; this.append(...xs); }
  insertBefore(n) { this._add(n); return n; }
  remove() {} focus() {} blur() {} select() {} scrollIntoView() {} removeEventListener() {}
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  hasAttribute(k) { return k in this.attrs; }
  closest() { return null; }
  contains() { return false; }
  get lastElementChild() { return this.children[this.children.length - 1] || null; }
  get textContent() { return this._t + this.children.map(c => c.textContent).join(''); }
  set textContent(v) { this._t = String(v); this.children = []; }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  querySelectorAll(sel) {
    const out = [];
    const walk = n => { for (const c of n.children || []) { if (c instanceof El && c.tagName === sel.toUpperCase()) out.push(c); walk(c); } };
    walk(this);
    return out;
  }
}
globalThis.El = El;
globalThis.document = {
  createElement: t => new El(t),
  createTextNode: t => new Text_(t),
  createDocumentFragment: () => { const f = new El('#fragment'); f.fragment = true; return f; },
  activeElement: null,
};
globalThis.window = { confirm: () => true };
globalThis.localStorage = { getItem: () => null, setItem() {} };
globalThis.requestAnimationFrame = f => setTimeout(f, 0);
globalThis.cancelAnimationFrame = () => {};
export function walk(n, out = []) { out.push(n); for (const c of n.children || []) walk(c, out); return out; }
"""

BUSY_JS = """
export function interacting() { return false; }
export function afterInteraction(fn) { setTimeout(fn, 0); }
export async function runBusy(button, fn) { return fn(); }
"""

SETTINGS_JS = """
export function createSettings() {
  return { open() {}, close() {}, refresh() {}, configChanged() {}, toggle() {}, isOpen: () => false };
}
"""

# the stub server: sessions as given, item activity from LINES (a missing uuid fails)
HARNESS_JS = r"""
import { walk } from './dom.mjs';
import { initChat } from './chat.js';
const CFG = JSON.parse(process.argv[2]);
const requests = [];
const posts = [];
async function get(path) {
  requests.push(path);
  if (path.startsWith('/api/chat/models')) return { providers: [], planner: null };
  if (path.startsWith('/api/chat/profiles')) return { profiles: [], default: null };
  if (path.startsWith('/api/chat/context')) return { estimate: 0, window: 1 };
  const act = path.match(/^\/api\/items\/activity\?uuid=(.*)$/);
  if (act) {
    const uuid = decodeURIComponent(act[1]);
    if (uuid in CFG.lines) return { runs: [], audits: [], tests: [], test_line: CFG.lines[uuid] };
    throw new Error(`activity of ${uuid} failed`);
  }
  const one = path.match(/^\/api\/chat\/sessions\/([^/?]+)$/);
  if (one) {
    const id = decodeURIComponent(one[1]);
    return { session: { id, title: id }, events: (CFG.events || {})[id] || [], reply: null, status: null };
  }
  if (path.startsWith('/api/chat/sessions')) return { sessions: CFG.sessions || [] };
  throw new Error(`unexpected GET ${path}`);
}
async function post(path, body) {
  posts.push({ path, body });
  if (path === '/api/chat/sessions') {
    const id = body.kind === 'item' ? `item-${body.uuid}` : 'new-0000abcd';
    return { session: { id, title: id } };
  }
  return { ok: true };
}
const tick = (ms = 20) => new Promise(r => setTimeout(r, ms));
const element = new El('div');
const region = new El('div');
let shown = 0;
const chat = initChat({ element, region, get, post, on() {}, show: () => { shown += 1; } });
await tick(60);
const out = { keys: Object.keys(chat) };
function cards() {
  const res = {};
  for (const n of walk(element)) {
    if (n.dataset && n.dataset.review) {
      res[n.dataset.review] = walk(n).filter(c => c instanceof El && c.tagName === 'DIV' && c.textContent
        && !c.children.some(x => x instanceof El)).map(c => c.textContent);
    }
  }
  return res;
}
if (CFG.mode === 'cards') {
  out.requests = requests.filter(p => p.startsWith('/api/items/activity'));
  out.cards = cards();
} else if (CFG.mode === 'open') {
  // the api.openSession of app.js, bound to this chat
  const api = new Function('chat', `return { ${CFG.openSession} };`)(chat);
  out.calls = [];
  for (const [id, focus] of CFG.calls) {
    requests.length = 0; posts.length = 0;
    let result, error;
    try { result = await api.openSession(id, focus); } catch (err) { error = err.message; }
    await tick(40);
    out.calls.push({ id, result, error, posts: posts.map(p => p.path + ' ' + JSON.stringify(p.body)),
      loaded: requests.filter(p => /^\/api\/chat\/sessions\/[^/?]+$/.test(p)).map(p => decodeURIComponent(p.split('/').pop())) });
  }
}
console.log(JSON.stringify(out));
process.exit(0);
"""


def _app_open_session() -> str:
    """The openSession method of the api object in app.js, as source text."""
    text = APP_JS.read_text()
    m = re.search(r"\n    (openSession\(id, focus\) \{.*?\n    \}),", text, re.S)
    assert m, "api.openSession missing"
    return m.group(1)


def run_chat(tmp_path: Path, cfg: dict) -> dict:
    """Run chat.js under the stub DOM with cfg; the harness's JSON output."""
    d = tmp_path / "harness"
    d.mkdir(exist_ok=True)
    chat = CHAT_JS.read_text()
    chat = chat.replace("from '/static/chat-settings.js'", "from './chat-settings.js'")
    chat = chat.replace("from '/static/busy.js'", "from './busy.js'")
    (d / "chat.js").write_text("import './dom.mjs';\n" + chat)
    (d / "dom.mjs").write_text(DOM_JS)
    (d / "busy.js").write_text(BUSY_JS)
    (d / "chat-settings.js").write_text(SETTINGS_JS)
    (d / "package.json").write_text('{"type": "module"}')
    (d / "run.mjs").write_text(HARNESS_JS)
    proc = subprocess.run([NODE, str(d / "run.mjs"), json.dumps(cfg)], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


needs_node = pytest.mark.skipif(NODE is None, reason="node not available")


# --- R3, R4 (FR-01): the test line on the review card; one request per distinct uuid ---

LINE = "Tests: 5 passed, 1 failed (2026-12-20)"


def _review(rid: str, uuid: str, *, engine: bool, state: str = "open", stage: str = "accept") -> dict:
    review = {"id": rid, "uuid": uuid, "stage": stage, "state": state, "documents": [], "findings": [], "planner": False}
    if engine:
        review["engine"] = {"status": "complete", "rc": 0}
    else:
        review["documents"] = [{"path": f"ai/workspace/change/change-{uuid}-x.md", "committed": True}]
    return {"type": "review", "review": review}


@needs_node
def test_r3_r4_review_card_test_line(tmp_path):
    events = [_review("r-1", B2, engine=True), _review("r-2", B2, engine=True, state="approved"),
              _review("r-3", A1, engine=True, state="superseded"), _review("r-4", B2, engine=False, stage="change"),
              _review("r-5", "XYZ", engine=True)]
    out = run_chat(tmp_path, {"mode": "cards", "events": {"project": events}, "lines": {B2: LINE}})
    # R4: two acceptance reviews of B2 and one of A1: two requests; the invalid uuid none
    assert sorted(out["requests"]) == [f"/api/items/activity?uuid={A1}", f"/api/items/activity?uuid={B2}"]
    cards = out["cards"]
    assert set(cards) == {"r-1", "r-2", "r-3", "r-4", "r-5"}

    def tests_lines(rid):
        return [t for t in cards[rid] if t.startswith("Tests:")]

    # R3: below the engine line, for every review state
    for rid in ("r-1", "r-2"):
        assert tests_lines(rid) == [LINE], cards[rid]
        lines = cards[rid]
        assert lines.index(LINE) == lines.index("Engine: complete · rc 0") + 1
    assert tests_lines("r-3") == [f"Tests: not available (activity of {A1} failed)"]
    # a stage with evidence, and an invalid uuid: no line
    assert tests_lines("r-4") == [] and not any(t.startswith("Engine:") for t in cards["r-4"])
    assert tests_lines("r-5") == []


# --- R5, R6 (FR-03): api.openSession with session ids ---

def _open(tmp_path: Path, calls: list, sessions: list | None = None) -> list[dict]:
    out = run_chat(tmp_path, {"mode": "open", "openSession": _app_open_session(), "calls": calls, "lines": {},
                              "sessions": sessions or []})
    return out["calls"]


@needs_node
def test_r5_open_session_by_id(tmp_path):
    item, new, x = "item-1a2b3c4d", "new-5e6f7a8b", "x"
    got = _open(tmp_path, [[item, None], [new, {"send": x}], ["project", None], ["new", None], ["1a2b3c4d", None]],
                sessions=[{"id": new, "title": "New session N"}])
    by = {c["id"]: c for c in got}
    for c in got:
        assert c.get("error") is None, c
    # existing sessions: opened as they are, nothing created
    assert by[item]["result"] == {"id": item} and by[item]["posts"] == [] and by[item]["loaded"][-1] == item
    # resolves to the session's list entry, or {id} when it is not listed
    assert by[new]["result"] == {"id": new, "title": "New session N"} and new in by[new]["loaded"]
    assert by[new]["posts"] == [f"/api/chat/sessions/{new}/messages " + json.dumps({"content": x}, separators=(",", ":"))]
    assert by["project"]["posts"] == [] and by["project"]["loaded"][-1] == "project"
    # 'new': a new session; an 8-hex id: the work item's session
    assert by["new"]["posts"] == ['/api/chat/sessions {"kind":"new"}'] and by["new"]["result"]["id"] == "new-0000abcd"
    assert by["1a2b3c4d"]["posts"] == ['/api/chat/sessions {"kind":"item","uuid":"1a2b3c4d"}']
    assert by["1a2b3c4d"]["result"]["id"] == "item-1a2b3c4d" and by["1a2b3c4d"]["loaded"][-1] == "item-1a2b3c4d"


@needs_node
def test_r6_invalid_session_ids_keep_existing_paths(tmp_path):
    got = _open(tmp_path, [["item-XYZ", None], ["new-", None], ["../x", None]])
    for c in got:
        # not a session id: the work item path (POST kind item), as before this change
        assert c["posts"] == ['/api/chat/sessions ' + json.dumps({"kind": "item", "uuid": c["id"]}, separators=(",", ":"))], c
        assert c["id"] not in c["loaded"]


def test_r6_session_pattern_matches_sessions_id_pattern():
    from chat import sessions
    m = re.search(r"const SESSION_RE = /(.*?)/;", CHAT_JS.read_text())
    assert m and m.group(1) == r"^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})$"
    assert sessions.ID_PATTERN.pattern == r"^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})\Z"


# --- R7: initChat still returns exactly { openItem }; no innerHTML ---

def _code(path: Path) -> str:
    text = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    return re.sub(r"(?m)(^|[^:'\"`\\])//.*$", r"\1", text)


@needs_node
def test_r7_init_chat_returns_open_item_only(tmp_path):
    out = run_chat(tmp_path, {"mode": "cards", "events": {}, "lines": {}})
    assert out["keys"] == ["openItem"]
    assert "return { openItem };" in _code(CHAT_JS)


@pytest.mark.parametrize("path", [CHAT_JS, APP_JS])
def test_r7_no_inner_html_inline_style_or_script(path):
    code = _code(path)
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function",
                ".style.cssText", "setAttribute('style'", 'setAttribute("style"', "<script"):
        assert bad not in code, (path.name, bad)
    assert not re.search(r"\.style\.(?!setProperty\('--)[a-zA-Z]+\s*=", code), path.name
