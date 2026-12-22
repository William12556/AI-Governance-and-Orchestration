"""The shell of the RC1 completion: app.js with the real chat.js (change-3a3db5d6; prompt-3a3db5d6 G8, G9, G13).

app.js, chat.js, chat-settings.js, busy.js and split.js run under Node, as
modules of one folder, on the small DOM of SHELL_DOM: elements with
attributes, class list, selectors, bubbling events and a MutationObserver.
fetch() answers from GETS (longest matching path); an unknown path is an error.

FR-04  the badges of the navigation
FR-05  a new document proposal opens in Documents
FR-06  Write with planner through the real chat
FR-07  the tips of the title bar and the chat region
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from services import help as help_service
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
  make('aside', { id: 'chat' }, make('div', { id: 'split', 'data-tip': 'shell.split' }),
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
            "/api/chat/sessions/project": {"session": PROJECT, "events": [], "warnings": [], "reply": None},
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


# --- G9, G10 (FR-05): a new document proposal opens in Documents ---

WORK = RENDER.replace("api.element.append(", "api.element.append(Object.assign(document.createElement('input'), { id: 'message', type: 'text' }), "
                      "Object.assign(document.createElement('textarea'), { id: 'editor' }), "
                      "Object.assign(document.createElement('input'), { id: 'find', type: 'search' }), ")
DOCS = RENDER.replace("{ api.element", "{ (globalThis.docsOpened ||= []).push(api.params ?? null); api.element")
REPLY_JS = r"""
const view = GETS['/api/chat/sessions/project'];
const prop = (id, extra = {}) => ({ id: `e-${id}`, type: 'proposal', proposal: { id, kind: 'document', op: 'create', doc: 'issue', uuid: null, state: 'pending', fields: {}, groups: {}, ...extra } });
const revision = id => { GETS['/api/proposals'] = { proposals: [{ id, path: `ws/${id}.md` }] }; return prop(id, { op: 'group', uuid: 'aaaaaaa1', groups: { behavior: {} } }); };
globalThis.docsOpened ||= [];  // what the page load opened stays in it
const opened = () => docsOpened.splice(0);
const screen = () => $('nav').querySelectorAll('button').find(b => b.classList.contains('active')).dataset.id;
const back = async () => { $('nav').querySelectorAll('button')[0].click(); await tick(); };
/* a reply of session that ends with events added; the view is loaded while it runs, as after a send */
async function reply(...events) {
  view.reply = 'r-1'; emit('state', { areas: ['chat'] }); await tick(420);
  view.events.push(...events); emit('state', { areas: ['chat'] }); await tick(420);  // stored during the reply
  view.reply = null; emit('chat.message', { session: 'project', reply: 'r-1' }); await tick(40);
}
const type = (id, value) => { $(id).value = value; $(id).dispatch('input'); };
const hint = () => $('chatBody').querySelectorAll('.prophint').map(n => n.textContent);
const composer = $('chatBody').querySelector('textarea');
"""


def replies(tmp_path: Path, script: str, events: list | None = None) -> dict:
    gets = shell_gets(**{"/api/proposals": {"proposals": []}})
    gets["/api/chat/sessions/project"]["events"] = events or []
    return shell(tmp_path, gets, REPLY_JS + script, {"work": WORK, "docs": DOCS})


PENDING = {"id": "e-0", "type": "proposal", "proposal": {"id": "p-0", "kind": "document", "op": "create", "doc": "issue",
                                                       "uuid": None, "state": "pending", "fields": {}, "groups": {}}}


def test_g9_what_a_reply_opens(tmp_path):
    out = replies(tmp_path, r"""
out.load = opened();
composer.focus(); composer.value = 'half a sentence'; composer.setSelectionRange(4, 4);
await reply(prop('p-1')); out.created = [opened(), screen()]; await back();
await reply(revision('p-2')); out.revised = opened(); await back();
await reply(prop('p-3'), prop('p-4')); out.two = opened(); await back();
await reply(prop('p-5', { kind: 'commit', paths: ['a'], message: 'docs: x' }), prop('p-6', { kind: 'task', item: 'i' })); out.other = opened();
await reply(); out.none = opened();
emit('chat.message', { session: 'new-00000001', reply: 'r-9' }); await tick(40); out.foreign = opened();
view.events.push(prop('p-7')); emit('state', { areas: ['chat'] }); await tick(420); out.without = opened();  // no reply ran
view.events.find(e => e.id === 'e-p-1').proposal.state = 'rejected';
await reply(prop('p-8', { origin: 'planner' })); out.afterReject = opened();
out.composer = [document.activeElement === composer, composer.value, composer.selectionStart];
""", [PENDING])
    assert out["load"] == [] and out["created"] == [[{"proposal": "p-1"}], "docs"]
    assert out["revised"] == [{"path": "ws/p-2.md"}] and out["two"] == [{"proposal": "p-3"}]
    assert out["other"] == out["none"] == out["foreign"] == out["without"] == []
    assert out["afterReject"] == [{"proposal": "p-8"}]
    assert out["composer"] == [True, "half a sentence", 4]


def test_g9_another_session_and_its_first_view_open_nothing(tmp_path):
    other = {**PROJECT, "id": "new-00000001", "title": "Other session"}
    gets = shell_gets(**{"/api/proposals": {"proposals": []}, "/api/chat/sessions": {"sessions": [PROJECT, other]}})
    gets["/api/chat/sessions/project"]["events"] = [PENDING]
    gets["/api/chat/sessions/new-00000001"] = {"session": other, "events": [PENDING], "warnings": [], "reply": None}
    out = shell(tmp_path, gets, REPLY_JS + r"""
out.load = opened();
const away = GETS['/api/chat/sessions/new-00000001'];
away.events.push(prop('p-90'));
emit('chat.message', { session: 'new-00000001', reply: 'r-9' }); await tick(60); out.ended = opened();
view.reply = 'r-1'; emit('state', { areas: ['chat'] }); await tick(420);  // a reply runs in the project session
$('chatBody').querySelectorAll('button').find(b => b.textContent.includes('Other session')).click(); await tick(60);
out.switched = [opened(), $('chatBody').querySelectorAll('[data-proposal="p-90"]').length];
""", {"work": WORK, "docs": DOCS})
    assert out == {"load": [], "ended": [], "switched": [[], 1]}


def test_g9_accept_reject_and_edit_open_nothing(tmp_path):
    out = replies(tmp_path, r"""
answer.post = (path, body) => {
  if (path.endsWith('/accept')) { view.events[0].proposal.state = 'accepted'; return { view, path: 'x.md' }; }
  view.reply = 'r-2'; return { reply: 'r-2' };
};
buttonIn('chatBody', 'Accept').click(); await tick(60);
out.accept = [opened(), view.events[0].proposal.state];
""", [PENDING])
    assert out == {"accept": [[], "accepted"]}


def test_g9_a_reply_that_ends_before_the_first_view_of_it(tmp_path):
    out = replies(tmp_path, r"""
view.events.push(prop('p-1')); emit('chat.message', { session: 'project', reply: 'r-1' }); await tick(40);
out.fast = opened();
emit('state', { areas: ['chat'] }); await tick(420); out.again = opened();
""")
    assert out == {"fast": [{"proposal": "p-1"}], "again": []}


def test_g10_typed_text_keeps_the_screen(tmp_path):
    out = replies(tmp_path, r"""
const run = async id => { await reply(prop(id)); const got = [opened(), screen(), hint()]; return got; };
type('message', 'fix: x'); out.message = await run('p-1');
type('message', ''); type('editor', 'expected: y'); out.editor = await run('p-2');
out.both = $('chatBody').querySelectorAll('.prophint').length;
type('editor', ''); out.emptied = await run('p-3'); await back();
type('find', 'search text'); out.search = await run('p-4'); await back();
type('message', 'fix: x'); await back(); out.reopened = await run('p-5'); await back();
type('message', 'fix: x'); await reply(prop('p-6')); out.held = [opened(), screen()];
const card = $('chatBody').querySelectorAll('[data-proposal="p-6"]')[0];
card.querySelectorAll('button').find(b => b.textContent === 'Show in Documents').click(); await tick(20);
out.button = [opened(), screen(), hint().length]; await back();
view.events.find(e => e.id === 'e-p-1').proposal.state = 'accepted'; emit('state', { areas: ['chat'] }); await tick(420);
out.decided = hint().length;
""")
    line = "New proposal: use Show in Documents."
    assert out["message"] == [[], "work", [line]] and out["editor"] == [[], "work", [line, line]] and out["both"] == 2
    assert out["emptied"][:2] == [[{"proposal": "p-3"}], "docs"]
    assert out["search"][:2] == [[{"proposal": "p-4"}], "docs"]
    assert out["reopened"][:2] == [[{"proposal": "p-5"}], "docs"]
    assert out["held"] == [[], "work"]
    assert out["button"] == [[{"proposal": "p-6"}], "docs", 2]  # the lines of p-1 and p-2 stay
    assert out["decided"] == 1


def test_g10_a_redraw_of_the_field_and_a_pressed_pointer(tmp_path):
    out = replies(tmp_path, r"""
type('message', 'fix: x');
const again = document.createElement('input'); again.type = 'text'; again.value = 'fix: x';
$('message').replaceWith(again);  // the screen drew itself again with the text
await reply(prop('p-1')); out.redrawn = opened();
again.value = '';  // emptied by the screen, as after a commit
await reply(prop('p-2')); out.emptied = opened(); await back();
$('editor').dispatch('pointerdown'); await reply(prop('p-3')); out.pressed = opened();
""")
    assert out == {"redrawn": [], "emptied": [{"proposal": "p-2"}], "pressed": []}


def test_g10_a_revision_while_the_operator_starts_typing(tmp_path):
    out = replies(tmp_path, r"""
const event = revision('p-1');
GETS['/api/proposals'] = async () => { await tick(100); return { proposals: [{ id: 'p-1', path: 'ws/p-1.md' }] }; };
await reply(event); type('message', 'a'); await tick(150);
out.late = [opened(), hint().length];
""")
    assert out == {"late": [[], 1]}


# --- G11 (FR-06): Write with planner through the real chat ---

def test_g11_write_with_planner_while_a_reply_runs(tmp_path):
    from test_webui_rc1_completion_screens import STAGES, stage_item
    item = stage_item("change", {"issue": False})
    session = {**PROJECT, "id": "item-aaaaaaa1", "kind": "item", "uuid": "aaaaaaa1", "title": "Alpha"}
    gets = shell_gets(**{"/api/items/stages": {"stages": STAGES}, "/api/items/related": {"documents": [], "more": 0},
                         "/api/items/activity": {"runs": [], "audits": [], "tests": [], "test_line": ""},
                         "/api/chat/sessions/item-aaaaaaa1": {"session": session, "events": [], "warnings": [], "reply": None}})
    gets["/api/items/"] = {"items": [item], "warnings": [], "stages": [s["id"] for s in STAGES]}
    out = shell(tmp_path, gets, r"""
let busy = true;
answer.post = path => {
  if (path === '/api/chat/sessions') return { session: { id: 'item-aaaaaaa1' }, created: false };
  if (busy) throw new Error('session item-aaaaaaa1: a reply is running');
  return { reply: 'r-1' };
};
const press = async () => { buttonIn('main', 'Write with planner').click(); await tick(80); };
$('main').querySelector('tbody').querySelector('tr').click(); await tick(60);
await press();
out.refused = $('main').querySelectorAll('.err').map(n => n.textContent).filter(Boolean);
busy = false; posts.length = 0; await press();
out.sent = posts; out.cleared = $('main').querySelectorAll('.err').map(n => n.textContent).filter(Boolean);
""", {"items": own("items")})
    assert out["refused"] == ["Write with planner: session item-aaaaaaa1: a reply is running"]
    assert out["sent"][0] == ["/api/chat/sessions", {"kind": "item", "uuid": "aaaaaaa1"}]
    path, body = out["sent"][1]
    assert path == "/api/chat/sessions/item-aaaaaaa1/messages"
    assert body["content"] == "Draft the change document for this work item with propose_document." and out["cleared"] == []


# --- G13 (FR-07): the tips of the title bar and the chat region ---

HELP = {"manifest": {}, "gui": help_service.load_catalogue(), "guides": []}
CONTROLS = {**HELP["gui"]["controls"]}
TIPS_JS = r"""
const REGION = 'button, select, input, textarea';
const controls = () => [document.querySelector('header'), $('chat')].flatMap(n => n.querySelectorAll(REGION));
const name = n => n.dataset.tip || n.getAttribute('aria-label') || n.textContent || n.id || n.closest('label')?.textContent || n.tagName;
/* [name, title, set from the catalogue] of every control */
const titles = () => controls().map(n => [name(n), n.title, n.dataset.tipSet !== undefined]);
const passes = () => counted.length;
const counted = [];
const query = $('chat').querySelectorAll;
$('chat').querySelectorAll = sel => { if (sel.startsWith('[data-tip]')) counted.push(performance.now()); return query.call($('chat'), sel); };
"""
MODEL = {"provider": "omlx", "kind": "omlx", "endpoint": "local", "key_source": "none", "model": "m", "window": 1000,
         "window_source": "default", "window_entry": 5, "context": None, "roles": []}
LISTED = {"providers": [{"name": "omlx", "kind": "omlx", "usable": True, "models": ["m"], "checked": "2026-12-22T10:00:00+00:00"}],
          "planner": "omlx/m", "notice": None}
PROFILES = {"profiles": [{"name": "Default", "kind": "default", "read_only": True, "prompt": None, "sampling": {}},
                         {"name": "Mine", "kind": "project", "read_only": False, "prompt": "p", "sampling": {}}],
            "default": "Default", "accepted": {}}


def message(n: int, role: str) -> dict:
    return {"id": f"e-{n}", "type": "message", "role": role, "content": f"text {n}"}


def card(n: int, **fields) -> dict:
    return {"id": f"e-{n}", "type": "proposal", "proposal": {"id": f"p-{n}", "uuid": None, "state": "pending", "fields": {}, "groups": {}, **fields}}


def review(n: int, **fields) -> dict:
    return {"id": f"e-{n}", "type": "review", "review": {"id": f"r-{n}", "uuid": "aaaaaaa1", "stage": "change", "state": "open",
                                                         "documents": [{"path": "ws/a.md", "committed": False}], "findings": [], **fields}}


EVERY_CARD = [message(1, "user"), message(2, "assistant"), card(3, kind="document", op="create", doc="issue"),
              card(4, kind="commit", paths=["a"], message="docs: x"), card(5, kind="task", fields={"item": "i"}),
              card(6, kind="dispositions", fields={"report": "r"}), card(7, kind="audit-index", fields={"target": "t"}),
              review(8, planner=False), review(9), {"id": "e-10", "type": "summary", "text": "s", "time": "2026-12-22T10:00:00+00:00"}]


def tip_gets(load: str = "unloaded", **session) -> dict:
    entry = {**PROJECT, "id": "item-aaaaaaa1", "kind": "item", "uuid": "aaaaaaa1", "title": "Alpha", **session}
    gets = shell_gets(**{"/api/help/": HELP, "/api/chat/models": LISTED, "/api/chat/profiles": PROFILES, "/api/items/activity": {},
                         "/api/chat/context": {"estimate": 1, "window": 1000}, "/api/chat/model": {**MODEL, "load": {"state": load}},
                         "/api/chat/roles": {"roles": {"worker": {"provider": "omlx", "model": "m"}, "reviewer": None},
                                             "planner_default": "omlx/x", "engine_running": False, "source": "roles"},
                         "/api/chat/tools": {"tools": [], "max_rounds": 8},
                         "/api/chat/sessions/item-aaaaaaa1": {"session": entry, "events": EVERY_CARD, "warnings": [], "reply": None}})
    gets["/api/chat/sessions"] = {"sessions": [PROJECT, entry]}
    return gets


OPEN_ITEM = """
$('chatBody').querySelectorAll('button').find(b => b.textContent.startsWith('Alpha')).click(); await tick(320);
"""
DRAWER = r"""
buttonIn('chat', 'Settings').click(); await tick(320); out.states.push(titles());
for (const label of ['Model', 'Chat']) {
  $('chat').querySelectorAll('.cdrawer button').find(b => b.textContent === label).click(); await tick(320); out.states.push(titles());
}
$('chat').querySelectorAll('.cdrawer button').find(b => b.textContent === 'Profile').click();
const pick = $('chat').querySelectorAll('.cdrawer select')[0]; await tick();
const edit = $('chat').querySelectorAll('.cdrawer select')[0]; edit.value = 'Mine'; edit.dispatch('change'); await tick(320); out.states.push(titles());
"""


@pytest.mark.parametrize("load, archived", [("unloaded", False), ("loaded", False), ("unloaded", True)])
def test_g13_every_control_has_a_tip(tmp_path, load, archived):
    out = shell(tmp_path, tip_gets(load, archived=archived), TIPS_JS + "out.states = [titles()];" + OPEN_ITEM + "out.states.push(titles());" + DRAWER, {"work": RENDER})
    texts = set(CONTROLS.values())
    own_titles = {"Project", "Alpha"}
    bare = {(name, title) for state in out["states"] for name, title, _ in state if title not in texts | own_titles}
    assert not bare, sorted(bare)
    seen = {title for state in out["states"] for _, title, _ in state}
    used = {k for k, text in CONTROLS.items() if text in seen and k.startswith(("chat.", "shell."))}
    if archived:
        assert {"chat.restore", "chat.delete-permanently", "chat.copy"} <= used and "chat.archive" not in used
    else:
        assert {"chat.archive", "chat.accept", "chat.approve", "chat.regenerate", "chat.commit-and-approve", "chat.commit-documents-then-approve",
                "chat.show-in-documents", "chat.doc-link", "chat.edit-message", "chat.max-tokens", "chat.save-role",
                "chat.unload" if load == "loaded" else "chat.load", "chat.delete-profile", "chat.save-rounds", "shell.over-under",
                "shell.side-by-side"} <= used


def test_g13_the_switch_acts_at_once(tmp_path):
    out = shell(tmp_path, tip_gets(), TIPS_JS + OPEN_ITEM + r"""
const split = $('split');
out.on = [split.title, titles().filter(t => t[2]).length > 20];
globalThis.screenApi.setTips(false);
out.off = [split.title, titles().filter(t => t[2] || t[1]).map(t => t[1])];
buttonIn('chat', 'Settings').click(); await tick(320);
out.drawn = titles().filter(t => t[2]).length;
globalThis.screenApi.setTips(true);
out.again = [split.title, titles().filter(t => !t[1]).length];
""", {"work": RENDER.replace("{ api", "{ globalThis.screenApi = api; api", 1)})
    text = CONTROLS["shell.split"]
    assert out == {"on": [text, True], "off": ["", ["Project", "Alpha"]], "drawn": 0, "again": [text, 0]}


def test_g13_an_own_reason_stays(tmp_path):
    gets = tip_gets(model="omlx/gone")
    out = shell(tmp_path, gets, TIPS_JS + OPEN_ITEM + r"""
const send = buttonIn('chat', 'Send rejection'), again = buttonIn('chat', 'Regenerate');
const reasons = () => [send.title, again.title, send.disabled, again.disabled];
out.first = reasons(); globalThis.screenApi.setTips(false); out.off = reasons(); globalThis.screenApi.setTips(true); out.on = reasons();
const copy = buttonIn('chat', 'Copy'); out.copy = copy.title;
copy.title = 'Set by the control'; globalThis.screenApi.setTips(true); out.own = copy.title;
globalThis.screenApi.setTips(false); out.kept = copy.title;
""", {"work": RENDER.replace("{ api", "{ globalThis.screenApi = api; api", 1)})
    first = out["first"]
    assert all(t.startswith("The session's model is unavailable: ") for t in first[:2]) and first[2:] == [True, True]
    assert out["off"] == out["on"] == first
    assert out["copy"] == CONTROLS["chat.copy"] and out["own"] == out["kept"] == "Set by the control"


def test_g13_a_streamed_reply_is_processed_at_most_every_250_ms(tmp_path):
    out = shell(tmp_path, tip_gets(), TIPS_JS + r"""
await tick(300); counted.length = 0;
const from = performance.now();
for (let n = 0; n < 200; n += 1) { emit('chat.delta', { session: 'project', reply: 'r-1', kind: 'text', text: 'part ' }); await tick(4); }
out.lasted = performance.now() - from; await tick(300);
out.passes = counted.length; out.gaps = counted.slice(1).map((t, i) => t - counted[i]);
""", {"work": RENDER})
    assert 2 <= out["passes"] <= out["lasted"] / 250 + 2
    assert min(out["gaps"]) >= 245  # a timer may fire a little early


def test_g13_every_tip_id_of_the_chat_is_in_the_catalogue():
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'data-tip="([^"]+)"', index))
    for file in ("chat.js", "chat-settings.js"):
        ids |= set(re.findall(r"'(chat\.[a-z][a-z-]*)'", (STATIC / file).read_text(encoding="utf-8")))
    ids -= {"chat.delta", "chat.message", "chat.js"}  # server events
    assert {"shell.split", "chat.copy", "chat.tab-model"} <= ids and ids <= set(CONTROLS)
