"""The shell of the RC1 completion: app.js with the real chat.js (change-3a3db5d6; prompt-3a3db5d6 G8, G9, G13).

app.js, chat.js, chat-settings.js, busy.js and split.js run under Node, as
modules of one folder, on the small DOM of SHELL_DOM: elements with
attributes, class list, selectors, bubbling events and a MutationObserver.
fetch() answers from GETS (longest matching path); an unknown path is an error.

FR-04  the badges of the navigation
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from webui_support import REPO

STATIC = REPO / "ai" / "webui" / "static"
PLUGINS = REPO / "ai" / "webui" / "src" / "plugins"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

SHELL_DOM = r"""
const VOID = new Set(['INPUT', 'META', 'LINK', 'BR']);
const observers = [];
class Node_ {
  constructor() { this.parentNode = null; this.childNodes = []; }
  get parentElement() { return this.parentNode instanceof El ? this.parentNode : null; }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n === document.root; }
  remove() { if (this.parentNode) { const p = this.parentNode; p.childNodes = p.childNodes.filter(c => c !== this); this.parentNode = null; changed(p); } }
}
class Text_ extends Node_ {
  constructor(t) { super(); this.data = String(t); }
  get textContent() { return this.data; }
  set textContent(v) { this.data = String(v); changed(this); }
}
function changed(node) {
  for (const o of observers) {
    if (o.queued || !o.targets.some(t => t === node || t.contains(node))) continue;
    o.queued = true;
    queueMicrotask(() => { o.queued = false; o.callback([]); });
  }
}
globalThis.MutationObserver = class {
  constructor(callback) { this.callback = callback; this.targets = []; observers.push(this); }
  observe(target) { this.targets.push(target); }
  disconnect() { this.targets = []; }
};
const kebab = k => 'data-' + k.replace(/[A-Z]/g, c => '-' + c.toLowerCase());
class El extends Node_ {
  constructor(tag) {
    super();
    this.tagName = tag.toUpperCase(); this.attrs = {}; this.listeners = {}; this.disabled = false; this.hidden = false;
    this._value = ''; this.selectionStart = 0; this.selectionEnd = 0; this.scrollTop = 0; this.scrollHeight = 0; this.clientHeight = 0;
    this.style = { props: {}, setProperty(k, v) { this.props[k] = v; }, removeProperty(k) { delete this.props[k]; } };
    this.dataset = new Proxy({}, {
      get: (_, k) => (typeof k === 'string' && kebab(k) in this.attrs ? this.attrs[kebab(k)] : undefined),
      set: (_, k, v) => { this.attrs[kebab(k)] = String(v); return true; },
      deleteProperty: (_, k) => { delete this.attrs[kebab(k)]; return true; },
      has: (_, k) => kebab(k) in this.attrs });
    const names = () => (this.attrs.class || '').split(/\s+/).filter(Boolean);
    this.classList = {
      contains: c => names().includes(c),
      add: (...cs) => { this.attrs.class = [...new Set([...names(), ...cs])].join(' '); },
      remove: (...cs) => { this.attrs.class = names().filter(c => !cs.includes(c)).join(' '); },
      toggle: (c, on) => { const want = on === undefined ? !names().includes(c) : !!on; if (want) this.classList.add(c); else this.classList.remove(c); return want; } };
  }
  get children() { return this.childNodes.filter(c => c instanceof El); }
  get childElementCount() { return this.children.length; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { return this.children[this.children.length - 1] || null; }
  get textContent() { return this.childNodes.map(c => c.textContent).join(''); }
  set textContent(v) { for (const c of this.childNodes) c.parentNode = null; this.childNodes = []; if (String(v)) this._put(new Text_(v)); changed(this); }
  get value() { if (this.tagName === 'SELECT') { const o = this.querySelectorAll('option').find(x => x.selected) || this.querySelector('option'); return o ? o.value : ''; } return this._value; }
  set value(v) { if (this.tagName === 'SELECT') { for (const o of this.querySelectorAll('option')) o.selected = o.value === String(v); } else this._value = String(v); }
  _put(x, at) {
    const n = x instanceof Node_ ? x : new Text_(x);
    if (n.fragment) { for (const c of [...n.childNodes]) this._put(c, at); n.childNodes = []; return; }
    if (n.parentNode) n.remove();
    n.parentNode = this;
    if (at === undefined) this.childNodes.push(n); else this.childNodes.splice(at, 0, n);
  }
  append(...xs) { for (const x of xs) this._put(x); changed(this); }
  appendChild(x) { this.append(x); return x; }
  prepend(...xs) { [...xs].reverse().forEach(x => this._put(x, 0)); changed(this); }
  after(...xs) { const p = this.parentNode, at = p.childNodes.indexOf(this) + 1; [...xs].reverse().forEach(x => p._put(x, at)); changed(p); }
  before(...xs) { const p = this.parentNode, at = p.childNodes.indexOf(this); [...xs].reverse().forEach(x => p._put(x, at)); changed(p); }
  insertBefore(n, ref) { this._put(n, ref ? this.childNodes.indexOf(ref) : undefined); changed(this); return n; }
  replaceChildren(...xs) { for (const c of this.childNodes) c.parentNode = null; this.childNodes = []; this.append(...xs); }
  replaceWith(...xs) { this.after(...xs); this.remove(); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  hasAttribute(k) { return k in this.attrs; }
  contains(n) { for (; n; n = n.parentNode) if (n === this) return true; return false; }
  matches(sel) { return sel.split(',').some(one => hit(this, one.trim().split(/\s+/))); }
  closest(sel) { for (let n = this; n instanceof El; n = n.parentNode) if (n.matches(sel)) return n; return null; }
  querySelectorAll(sel) { return walk(this).filter(n => n !== this && n instanceof El && n.matches(sel)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  removeEventListener(t, f) { this.listeners[t] = (this.listeners[t] || []).filter(x => x !== f); }
  dispatch(type, extra = {}) {
    const event = { type, target: this, stopped: false, preventDefault() {}, stopPropagation() { this.stopped = true; }, ...extra };
    for (let n = this; n && !event.stopped; n = n.parentNode) for (const f of [...((n.listeners || {})[type] || [])]) { event.currentTarget = n; f(event); }
    if (!event.stopped) for (const f of [...(document.listeners[type] || [])]) f(event);
  }
  click() { if (!this.disabled) this.dispatch('click'); }
  focus() { document.activeElement = this; }
  blur() { if (document.activeElement === this) document.activeElement = document.body; }
  select() {} scrollIntoView() {} setSelectionRange(a, b) { this.selectionStart = a; this.selectionEnd = b; }
  getBoundingClientRect() { return { top: 0, bottom: 0, left: 0, right: 0, height: 0, width: 0 }; }
}
for (const [prop, attr] of [['id', 'id'], ['className', 'class'], ['title', 'title'], ['type', 'type'], ['htmlFor', 'for'], ['placeholder', 'placeholder']]) {
  Object.defineProperty(El.prototype, prop, { get() { return this.attrs[attr] || ''; }, set(v) { this.attrs[attr] = String(v); } });
}
function simple(node, sel) {
  const parts = sel.match(/^[a-z][a-z0-9]*|#[\w-]+|\.[\w-]+|\[[^\]]+\]/gi) || [];
  if (parts.join('') !== sel) throw new Error(`selector ${sel}`);
  return parts.every(p => {
    if (p[0] === '#') return node.id === p.slice(1);
    if (p[0] === '.') return node.classList.contains(p.slice(1));
    if (p[0] === '[') { const [k, v] = p.slice(1, -1).split('='); return v === undefined ? node.hasAttribute(k) : node.getAttribute(k) === v.replace(/^"|"$/g, ''); }
    return node.tagName === p.toUpperCase();
  });
}
function hit(node, chain) {
  if (!simple(node, chain[chain.length - 1])) return false;
  if (chain.length === 1) return true;
  for (let n = node.parentNode; n instanceof El; n = n.parentNode) if (hit(n, chain.slice(0, -1))) return true;
  return false;
}
export function walk(n, out = []) { out.push(n); for (const c of n.childNodes) walk(c, out); return out; }
const make = (tag, attrs = {}, ...kids) => { const n = new El(tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); n.append(...kids); return n; };
globalThis.El = El; globalThis.Node = Node_; globalThis.HTMLElement = El;
globalThis.document = { listeners: {}, title: '', visibilityState: 'visible', activeElement: null,
  createElement: t => new El(t), createTextNode: t => new Text_(t),
  createDocumentFragment: () => { const f = new El('fragment'); f.fragment = true; return f; },
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }, removeEventListener(t, f) { this.listeners[t] = (this.listeners[t] || []).filter(x => x !== f); },
  getElementById(id) { return walk(this.root).find(n => n instanceof El && n.id === id) || null; },
  querySelector(s) { return this.root.querySelector(s); }, querySelectorAll(s) { return this.root.querySelectorAll(s); } };
globalThis.Option = function (text, value) { const o = new El('option'); o.textContent = text; o.value = value; return o; };
globalThis.window = { confirm: () => true, innerHeight: 900, addEventListener() {}, removeEventListener() {} };
globalThis.CSS = { escape: s => s };
const store = {};
globalThis.localStorage = { getItem: k => (k in store ? store[k] : null), setItem(k, v) { store[k] = String(v); }, removeItem(k) { delete store[k]; } };
globalThis.requestAnimationFrame = f => setTimeout(f, 0);
globalThis.cancelAnimationFrame = t => clearTimeout(t);
Object.defineProperty(globalThis, 'navigator', { value: { clipboard: { writeText: async () => {} } }, configurable: true });
const sources = [];
globalThis.EventSource = class { constructor() { this.listeners = {}; sources.push(this); } addEventListener(t, f) { (this.listeners[t] ||= []).push(f); } };
document.body = make('body', {});
document.root = make('html', {}, make('meta', { name: 'aigo-token', content: 'T' }), document.body);
document.body.append(
  make('header', {}, make('span', { id: 'model' }), make('strong', { id: 'project' }), make('span', { id: 'address' }),
    make('span', { id: 'layoutSeg' }, make('button', { type: 'button', 'data-layout': 'stack' }, 'Over/under'), make('button', { type: 'button', 'data-layout': 'side' }, 'Side by side'))),
  make('nav', { id: 'nav' }), make('main', { id: 'main' }),
  make('aside', { id: 'chat' }, make('div', { id: 'split', title: 'Drag to resize' }),
    make('div', { class: 'chead' }, make('h2', {}, 'Chat'), make('button', { type: 'button', class: 'b sm', id: 'chatToggle' })), make('div', { id: 'chatBody' })));

/* the server: GETS by the longest matching path; a function answers itself */
export const GETS = JSON.parse(process.argv[2]);
export const asked = [], posts = [];
export const answer = { post: () => ({}) };
globalThis.fetch = async (path, options = {}) => {
  const reply = (status, body) => ({ ok: status < 400, status, statusText: 'error', json: async () => JSON.parse(JSON.stringify(body)) });
  try {
    if (options.method === 'POST') { const body = JSON.parse(options.body); posts.push([path, body]); return reply(200, await answer.post(path, body)); }
    asked.push(path);
    const key = Object.keys(GETS).filter(k => path === k || path.startsWith(k)).sort((a, b) => b.length - a.length)[0];
    if (key === undefined) return reply(404, { error: `unexpected GET ${path}` });
    const value = GETS[key];
    return reply(200, typeof value === 'function' ? await value(path) : value);
  } catch (err) { return reply(500, { error: err.message }); }
};
export const emit = (type, data) => { for (const f of sources[0].listeners[type] || []) f({ data: JSON.stringify(data) }); };
export const tick = (ms = 10) => new Promise(r => setTimeout(r, ms));
export const $ = id => document.getElementById(id);
export const buttonIn = (id, label) => $(id).querySelectorAll('button').find(b => b.textContent === label);
"""

RUN_JS = r"""
import { GETS, asked, posts, answer, emit, tick, $, buttonIn, walk } from './dom.js';
const out = {};
await import('./app.js');
await tick(60);
"""

PROJECT = {"id": "project", "kind": "project", "uuid": None, "title": "Project", "profile": "Default", "model": None,
           "messages": 0, "last_use": "2026-12-22T10:00:00+00:00", "created": "2026-12-22T09:00:00+00:00", "archived": False}


def shell_gets(**more) -> dict:
    """The answers app.js and chat.js need; more by keyword path=answer is merged by the caller."""
    return {"/api/shell": {"model": {"name": "software-engineering", "version": "1"}, "project": "demo", "address": "127.0.0.1",
                           "screens": more.pop("screens", [])},
            "/api/chat/sessions": {"sessions": [PROJECT]},
            "/api/chat/sessions/project": {"session": PROJECT, "events": [], "warnings": [], "running": None},
            "/api/chat/models": {"providers": [], "planner": None, "notice": "none"},
            "/api/chat/profiles": {"profiles": [], "default": "Default"},
            "/api/items/": {"items": []}, **more}


def shell(tmp_path: Path, gets: dict, script: str, screens: dict[str, str] | None = None) -> dict:
    """The value of out after app.js started and script ran; screens: id -> source of its module."""
    folder = tmp_path / "shell"
    folder.mkdir()
    (folder / "package.json").write_text('{"type": "module"}')
    listed = []
    for name, source in (screens or {}).items():
        (folder / f"screen-{name}.js").write_text(source.replace("'/static/", "'./"), encoding="utf-8")
        listed.append({"id": name, "label": name.capitalize(), "screen": f"./screen-{name}.js"})
    gets = {**gets, "/api/shell": {**gets["/api/shell"], "screens": listed}}
    for name in ("app", "chat", "chat-settings", "busy", "split"):
        text = (STATIC / f"{name}.js").read_text(encoding="utf-8")
        (folder / f"{name}.js").write_text(text.replace("'/static/", "'./"), encoding="utf-8")
    (folder / "dom.js").write_text(SHELL_DOM, encoding="utf-8")
    (folder / "run.js").write_text(RUN_JS + script + "\nconsole.log(JSON.stringify(out));\nprocess.exit(0);\n", encoding="utf-8")
    done = subprocess.run([shutil.which("node"), str(folder / "run.js"), json.dumps(gets)], capture_output=True,
                          text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- G8 (FR-04): the badges ---

RENDER = "export function render(api) { api.element.append(document.createElement('h1')); }\n"
NAV_JS = r"""
const nav = () => Object.fromEntries($('nav').querySelectorAll('button').map(b => {
  const mark = b.querySelector('.badge');
  return [b.dataset.id, [mark && mark.textContent, mark && mark.className, b.getAttribute('aria-label')]];
}));
"""


def own(name: str) -> str:
    return (PLUGINS / name / "screen.js").read_text(encoding="utf-8")


def dashboard(status: str = "idle", waiting: tuple = (), changed: int = 0) -> dict:
    return {"engine": {"status": status}, "budget": {"present": False}, "pipeline": [], "notices": [],
            "waiting": [{"kind": k, "text": k} for k in waiting], "git": {"repository": True, "changed": changed, "unpushed": 0}}


def test_g8_the_values_of_each_screen(tmp_path):
    names = ("dashboard", "items", "docs", "engine", "tests", "git", "help")
    gets = shell_gets(**{"/api/dashboard/": dashboard("running", ("approval", "approval", "ready"), 4),
                         "/api/proposals": {"proposals": [{}, {}]}, "/api/tests/": {"active": {"id": "t-1"}}})
    out = shell(tmp_path, gets, NAV_JS + r"""
await tick(100);
out.values = nav();
out.paths = asked.filter(p => p === '/api/dashboard/').length;
const at = async status => { GETS['/api/dashboard/'].engine.status = status; emit('state', { areas: ['engine'] }); await tick(620); return nav().engine; };
out.engine = [await at('blocked'), await at('ship'), await at('stopped')];
GETS['/api/dashboard/'] = { engine: { status: 'idle' }, waiting: [], git: { changed: 0 } };
GETS['/api/proposals'] = { proposals: [] };
GETS['/api/tests/'] = { active: null };
emit('tests.output', { run: 't-1', lines: [] }); await tick(620);
out.unended = nav().tests;
emit('tests.output', { run: 't-1', lines: [], ended: true, status: 'pass' }); await tick(620);
out.zero = nav();
""", {n: own(n) for n in names})
    assert out["values"] == {
        "dashboard": ["3", "badge alertb", "Dashboard, 3 waiting for you"],
        "items": ["2", "badge alertb", "Items, 2 to approve"],
        "docs": ["2", "badge alertb", "Docs, 2 pending proposal(s)"],
        "engine": ["●", "badge", "Engine, run in progress"],
        "tests": ["●", "badge", "Tests, a test run is active"],
        "git": ["4", "badge", "Git, 4 changed file(s)"],
        "help": [None, None, None]}
    assert out["engine"] == [["!", "badge alertb", "Engine, run blocked"], ["✓", "badge", "Engine, run shipped"], [None] * 3]
    assert out["unended"][0] == "●"  # output of a run that goes on asks nothing
    assert set(map(tuple, out["zero"].values())) == {(None, None, None)}


def test_g8_a_failing_module_and_one_without_badge(tmp_path):
    screens = {"first": RENDER + "export const badge = async api => ({ text: '1', alert: false, label: 'one' });",
               "fails": RENDER + "export const badge = async api => { await api.get('/api/unknown'); return { text: 'x' }; };",
               "throws": RENDER + "export function badge() { throw new Error('broken'); }",
               "none": RENDER, "syntax": "export function render( {"}
    out = shell(tmp_path, shell_gets(), NAV_JS + "await tick(50); out.nav = nav(); $('nav').querySelectorAll('button')[3].click(); await tick(50); out.after = nav();", screens)
    nothing = [None, None, None]
    assert out["nav"] == {"first": ["1", "badge", "First, one"], "fails": nothing, "throws": nothing, "none": nothing,
                          "syntax": nothing}
    assert out["after"] == out["nav"]  # the marks stay when another screen opens


def test_g8_events_share_one_round(tmp_path):
    badge = "export const badge = async api => { await api.get('/api/slow'); return { text: 'x', alert: false, label: 'l' }; };"
    out = shell(tmp_path, shell_gets(**{"/api/slow": {}}), r"""
const count = () => asked.filter(p => p === '/api/slow').length;
out.start = count();
for (let i = 0; i < 5; i += 1) { emit(['state', 'activity'][i % 2], {}); await tick(60); }
await tick(400); out.five = count();
await tick(600); out.quiet = count();
let running = 0, most = 0;
GETS['/api/slow'] = async () => { running += 1; most = Math.max(most, running); await tick(700); running -= 1; return {}; };
for (let i = 0; i < 12; i += 1) { emit('state', {}); await tick(150); }
await tick(1300);
out.slow = count() - out.quiet; out.most = most;
""", {"one": RENDER + badge, "two": RENDER + badge})
    assert out["start"] == 1 and out["five"] == out["quiet"] == 2  # one round for five events, one request per path
    assert out["most"] == 1 and 2 <= out["slow"] <= 4
