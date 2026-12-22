/*
  AI-G&O web GUI shell (design-7d400678 §3.1, §5.0, §11.0, FR-01; change-12dc7ae4).
  Title bar, screen registry sidebar, context panel, chat region, layouts and
  live updates. Screens are plugins: an ES module exporting render(api).
  change-1577d969 (FR-09): api.open(screenId, params) selects another screen
  and passes params to its render as api.params (undefined from the sidebar).
  change-e534ddb0 (FR-10): the chat region is filled by chat.js; its event
  callbacks stay registered whichever screen is active.
  change-b6ea5352 (FR-08): api.openPlannerSession(uuid) opens a work item's
  planner session in the chat region, showing the region if it is hidden.
  change-94f50b11 (FR-04): api.openPlannerSession(uuid, focus) passes focus
  {review: r-id} or {proposal: p-id} to the chat, which centres that card.
  change-347c1afe (FR-02): api.active() is true while the screen is the one
  shown (the generation api.open checks); a queued redraw of an inactive
  screen draws nothing.
  change-9d647a8e (FR-02): mouse-over tips. Every control of the active screen
  and every navigation button gets its title from the help catalogue
  (GET /api/help/): its data-tip id, else <screen>.<element id>, else
  <screen>.<label slug>, else <screen>.<input kind>; stage.<id>, status.<name>
  and doc.<kind> use the manifest help. A MutationObserver applies them after
  each redraw. 'Show tips' is stored in localStorage key 'tips' (default on);
  off removes the titles set from the catalogue. Each screen's h1 gets a help
  button (?) that opens the Help screen at the screen's guide anchor.
  api.help() returns the help texts, api.tips() and api.setTips(on) read and
  set the switch.
  change-9d647a8e (FR-08): api.openSession(id, focus) opens the Project
  session ('project'), a new session ('new') or a work item's session (uuid)
  in the chat region; focus {send: text} sends text as the operator message.
  change-250201d5 (FR-03; audit-9d647a8e O-01): api.openSession(id, focus)
  also opens an existing session by its id ('item-<8 hex>', 'new-<8 hex>';
  'project' as before): chat.openItem recognises the session id and opens it.
  change-3a3db5d6 (FR-07): the title bar and the chat region get their tips in
  the same way, with the ids shell.<...> and chat.<...>; 'Show tips' acts on
  both at once.
  change-3a3db5d6 (FR-04): a screen module may export badge(api), which gives
  null or {text, alert, label}: the mark of its navigation button. All modules
  are asked at the start, and BADGE_DELAY ms after a state or activity event or
  the end of a test run; one round runs at a time and shares its answers.
  change-3a3db5d6 (FR-05): typed() tells the chat that the operator has typed
  text into a text field of the active screen (search fields left out), so a
  new proposal does not replace that screen.
  No external library, no inline script or style (Content-Security-Policy).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { initChat } from '/static/chat.js';  // change-e534ddb0

const $ = id => document.getElementById(id);
const TOKEN = document.querySelector('meta[name="aigo-token"]')?.content ?? '';

/* ---------- remembered preferences (localStorage; defaults without it) ---------- */
const DEFAULTS = { layout: 'stack', split: 0.6, chatOpen: true };
const KEY = 'aigo.shell';

function loadPrefs() {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch { saved = {}; }
  return {
    layout: saved.layout === 'side' || saved.layout === 'stack' ? saved.layout : DEFAULTS.layout,
    split: typeof saved.split === 'number' && saved.split >= 0.15 && saved.split <= 0.85 ? saved.split : DEFAULTS.split,
    chatOpen: typeof saved.chatOpen === 'boolean' ? saved.chatOpen : DEFAULTS.chatOpen,
  };
}

function savePrefs() {
  try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* storage unavailable: defaults apply next time */ }
}

const prefs = loadPrefs();

/* ---------- server access ---------- */
async function request(path, options) {
  const response = await fetch(path, { credentials: 'same-origin', ...options });
  let body = null;
  try { body = await response.json(); } catch { body = null; }
  if (!response.ok) throw new Error((body && body.error) || `${response.status} ${response.statusText}`);
  return body;
}

const get = path => request(path, { headers: { Accept: 'application/json' } });
const post = (path, body) => request(path, {
  method: 'POST',
  headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-AIGO-Token': TOKEN },
  body: JSON.stringify(body ?? {}),
});

/* ---------- live updates: one EventSource, callbacks of the active screen ---------- */
const source = new EventSource('/api/events');
const listening = new Set();
let handlers = new Map();   // event type -> Set(callback), active screen only
const shellHandlers = new Map();  // change-e534ddb0: event type -> Set(callback), the chat region

function dispatch(type, event) {
  let data = null;
  try { data = JSON.parse(event.data); } catch { data = event.data; }
  for (const callback of [...(handlers.get(type) || []), ...(shellHandlers.get(type) || [])]) {
    try { callback(data); } catch (err) { console.error(err); }
  }
}

function listen(type) {
  if (listening.has(type)) return;
  listening.add(type);
  source.addEventListener(type, event => dispatch(type, event));
}
listen('state');

function onShell(type, callback) {  // change-e534ddb0
  listen(type);
  if (!shellHandlers.has(type)) shellHandlers.set(type, new Set());
  shellHandlers.get(type).add(callback);
}

/* ---------- screens ---------- */
let screens = [];
let active = null;
let generation = 0;
let chat = null;  // change-b6ea5352: the object initChat returns

function message(text, isError) {
  const p = document.createElement('p');
  p.className = isError ? 'err' : 'muted';
  p.textContent = text;
  $('main').replaceChildren(p);
}

function renderNav() {
  const buttons = screens.map(s => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = s.label;
    markNav(b, s);  // change-3a3db5d6 (FR-04)
    b.dataset.id = s.id;
    b.dataset.tip = `screen.${s.id}`;  // change-9d647a8e (FR-02)
    b.classList.toggle('active', s.id === active);
    b.addEventListener('click', () => select(s.id));
    return b;
  });
  $('nav').replaceChildren(...buttons);
  applyTips($('nav'), null);
}

/* ---------- badges of the navigation (change-3a3db5d6 FR-04) ---------- */
const BADGE_DELAY = 500;
const badges = new Map();  // screen id -> {text, alert, label}
let badgeTimer = null, badgeRound = false, badgeAgain = false;

/* The badge of screen s in its button; its label is part of the button's accessible name */
function markNav(b, s) {
  const badge = badges.get(s.id);
  const old = b.querySelector('.badge');
  if (old) old.remove();
  if (!badge) { b.removeAttribute('aria-label'); return; }
  const mark = document.createElement('span');
  mark.className = badge.alert ? 'badge alertb' : 'badge';
  mark.textContent = badge.text;
  mark.setAttribute('aria-hidden', 'true');
  b.append(mark);
  b.setAttribute('aria-label', `${s.label}, ${badge.label}`);
}

async function askBadges() {
  badgeTimer = null;
  if (badgeRound) { badgeAgain = true; return; }
  badgeRound = true;
  const answers = new Map();  // path -> promise, shared within this round
  const api = { get(path) {
    if (!answers.has(path)) answers.set(path, get(path));
    return answers.get(path);
  } };
  await Promise.all(screens.map(async s => {
    let badge = null;
    try {
      const module = await import(s.screen);
      badge = module.badge ? await module.badge(api) : null;
    } catch { badge = null; }  // a module that fails has no badge
    if (badge) badges.set(s.id, badge); else badges.delete(s.id);
  }));
  for (const b of $('nav').querySelectorAll('button')) markNav(b, screens.find(s => s.id === b.dataset.id));
  badgeRound = false;
  if (badgeAgain) { badgeAgain = false; queueBadges(); }
}

function queueBadges() {
  if (badgeTimer === null) badgeTimer = setTimeout(askBadges, BADGE_DELAY);
}

/* ---------- help and tips (change-9d647a8e FR-02) ---------- */
const TIPS_KEY = 'tips';
let tipsOn = (() => { try { return localStorage.getItem(TIPS_KEY) !== 'off'; } catch { return true; } })();
let helpData = null;      // GET /api/help/ result
let helpRequest = null;   // its promise

function loadHelp() {
  if (!helpRequest) {
    helpRequest = get('/api/help/').then(data => { helpData = data; refreshTips(); return data; },
      err => { helpRequest = null; throw err; });
  }
  return helpRequest;
}

function tipText(id) {
  if (!helpData || !id) return '';
  const m = helpData.manifest || {}, gui = helpData.gui || {};
  const [head, ...rest] = id.split('.');
  const key = rest.join('.');
  if (head === 'stage') return (m.stages || {})[key] || '';
  if (head === 'status') return (m.statuses || {})[key] || '';
  if (head === 'doc') return (m.documents || {})[key] || '';
  if (head === 'screen') return ((gui.screens || {})[key] || {}).purpose || '';
  return (gui.controls || {})[id] || '';
}

function tipSlug(text) {
  return String(text || '').toLowerCase().replace(/[0-9]+/g, '').replace(/[^a-z]+/g, '-').replace(/^-+|-+$/g, '');
}

function labelOf(node) {
  if (node.tagName === 'BUTTON') return node.textContent;
  const own = node.getAttribute('aria-label') || node.getAttribute('placeholder');
  if (own) return own;
  if (node.id) {
    const lab = document.querySelector(`label[for="${CSS.escape(node.id)}"]`);
    if (lab) return lab.textContent;
  }
  const parent = node.closest('label');
  return parent ? parent.textContent : '';
}

function kindOf(node) {
  if (node.tagName === 'SELECT') return 'select';
  if (node.tagName === 'TEXTAREA') return 'textarea';
  if (node.tagName === 'INPUT') return node.type === 'checkbox' || node.type === 'search' ? node.type : 'text';
  return '';
}

/* The tip text of one element of screen (null: the navigation; change-3a3db5d6 FR-07: 'shell' the title
   bar, 'chat' the chat region) */
function tipFor(node, screen) {
  if (node.dataset.tip) return tipText(node.dataset.tip);
  if (!screen) return '';
  const ids = [];
  if (node.id) ids.push(`${screen}.${node.id}`);
  const slug = tipSlug(labelOf(node));
  if (slug && !(node.tagName === 'BUTTON' && node.classList.contains('link'))) ids.push(`${screen}.${slug}`);
  if (kindOf(node)) ids.push(`${screen}.${kindOf(node)}`);
  for (const id of ids) { const text = tipText(id); if (text) return text; }
  return '';
}

const tipTexts = new WeakMap();  // change-3a3db5d6 (FR-07): node -> the catalogue text set as its title

function applyTips(container, screen) {
  if (!container) return;
  for (const node of container.querySelectorAll('[data-tip], button, select, input, textarea')) {
    // change-3a3db5d6 (FR-07): a title set since, such as why a control is disabled, is the control's own
    if (node.dataset.tipSet !== undefined && node.title !== tipTexts.get(node)) delete node.dataset.tipSet;
    if (node.dataset.tipSet === undefined && node.title) continue;  // the screen's own title
    const text = tipsOn ? tipFor(node, screen) : '';
    if (text) {
      node.title = text;
      node.dataset.tipSet = '1';
      tipTexts.set(node, text);
    } else if (node.dataset.tipSet !== undefined) {
      node.removeAttribute('title');
      delete node.dataset.tipSet;
    }
  }
}

function refreshTips() {
  applyTips($('nav'), null);
  applyTips($('main'), active);
  applyTips(document.querySelector('header'), 'shell');  // change-3a3db5d6 (FR-07)
  applyTips($('chat'), 'chat');
}

function setTips(on) {
  tipsOn = !!on;
  try { localStorage.setItem(TIPS_KEY, tipsOn ? 'on' : 'off'); } catch { /* storage unavailable: this page only */ }
  refreshTips();
}

/* The help button (?) in the active screen's h1 (FR-17-04) */
const helpButton = document.createElement('button');
helpButton.type = 'button';
helpButton.className = 'b sm helpq';
helpButton.textContent = '?';
helpButton.setAttribute('aria-label', 'Help for this screen');
helpButton.dataset.tip = 'shell.help';
helpButton.addEventListener('click', () => { if (active && active !== 'help') select('help', { screen: active }); });

let tipQueued = false;
const observer = new MutationObserver(() => {
  if (tipQueued) return;
  tipQueued = true;
  requestAnimationFrame(() => {
    tipQueued = false;
    const h1 = $('main').querySelector('h1');
    if (active && active !== 'help' && h1 && helpButton.parentNode !== h1) h1.append(helpButton);
    applyTips($('main'), active);
  });
});
observer.observe($('main'), { childList: true, subtree: true });

/* change-3a3db5d6 (FR-07): the chat region, at most every CHAT_TIPS_MS, because a streamed reply
   changes it with every part */
const CHAT_TIPS_MS = 250;
let chatTimer = null;
let chatAt = -Infinity;
const chatObserver = new MutationObserver(() => {
  if (chatTimer !== null) return;
  chatTimer = setTimeout(() => {
    chatTimer = null;
    chatAt = performance.now();
    applyTips($('chat'), 'chat');
  }, Math.max(0, chatAt + CHAT_TIPS_MS - performance.now()));
});
chatObserver.observe($('chat'), { childList: true, subtree: true });

/* ---------- typed text of the active screen (change-3a3db5d6 FR-05) ---------- */
const TEXT_INPUTS = ['', 'text', 'number', 'password', 'email', 'url', 'tel'];
const isText = node => node.tagName === 'TEXTAREA' || (node.tagName === 'INPUT' && TEXT_INPUTS.includes(node.type));
const typedFields = new Map();  // field -> its text after the last input event

$('main').addEventListener('input', e => {
  if (!isText(e.target)) return;
  if (e.target.value === '') typedFields.delete(e.target); else typedFields.set(e.target, e.target.value);
});

/* True while a field holds typed text. A redraw may have replaced the field: then a field with its text counts. */
function typed() {
  const now = [...$('main').querySelectorAll('input, textarea')].filter(isText);
  for (const [field, text] of typedFields) {
    if (field.isConnected ? field.value !== '' : now.some(n => n.value === text)) return true;
    typedFields.delete(field);
  }
  return false;
}

async function select(id, params) {
  const screen = screens.find(s => s.id === id);
  if (!screen) return;
  typedFields.clear();  // change-3a3db5d6 (FR-05)
  const mine = ++generation;
  active = id;
  handlers = new Map();
  renderNav();
  const element = $('main');
  element.replaceChildren();
  const own = new Map();
  const api = {
    element,
    get,
    post,
    params,  // change-1577d969: set by api.open, undefined from the sidebar
    open(screenId, openParams) { if (mine === generation) select(screenId, openParams); },
    active() { return mine === generation; },  // change-347c1afe (FR-02)
    // change-b6ea5352; change-94f50b11 (FR-04): focus {review} or {proposal}
    openPlannerSession(uuid, focus) { return chat ? chat.openItem(uuid, focus) : Promise.reject(new Error('chat not ready')); },
    // change-9d647a8e (FR-08): id 'project', 'new' or a work item uuid; focus {send: text}
    // change-250201d5 (FR-03): or a session id 'item-<8 hex>' / 'new-<8 hex>', passed on to chat.openItem
    openSession(id, focus) {
      if (!chat) return Promise.reject(new Error('chat not ready'));
      return chat.openItem(id === 'project' ? null : id, focus);  // 'new': chat.js's New session path
    },
    help: loadHelp,           // change-9d647a8e (FR-02, FR-03)
    tips() { return tipsOn; },
    setTips,
    on(type, callback) {
      if (mine !== generation) return;
      listen(type);
      if (!own.has(type)) own.set(type, new Set());
      own.get(type).add(callback);
    },
  };
  handlers = own;
  try {
    const module = await import(screen.screen);
    if (mine !== generation) return;
    await module.render(api);
  } catch (err) {
    if (mine === generation) message(`Screen ${screen.label} could not be loaded: ${err.message}`, true);
  }
}

/* ---------- layout, divider, chat toggle ---------- */
function applyLayout() {
  const stack = prefs.layout === 'stack';
  document.body.classList.toggle('stack', stack);
  document.body.style.setProperty('--chf', String(prefs.split));
  for (const b of document.querySelectorAll('#layoutSeg button')) {
    b.classList.toggle('on', b.dataset.layout === prefs.layout);
    b.setAttribute('aria-pressed', String(b.dataset.layout === prefs.layout));
  }
  $('chat').classList.toggle('collapsed', !prefs.chatOpen);
  const toggle = $('chatToggle');
  toggle.textContent = prefs.chatOpen ? (stack ? 'Hide ▾' : 'Hide ›') : (stack ? 'Chat ▴' : 'Chat ‹');
  toggle.setAttribute('aria-expanded', String(prefs.chatOpen));
}

for (const b of document.querySelectorAll('#layoutSeg button')) {
  b.addEventListener('click', () => { prefs.layout = b.dataset.layout; savePrefs(); applyLayout(); });
}

$('chatToggle').addEventListener('click', () => { prefs.chatOpen = !prefs.chatOpen; savePrefs(); applyLayout(); });

function showChat() {  // change-b6ea5352 (FR-08)
  if (prefs.chatOpen) return;
  prefs.chatOpen = true;
  savePrefs();
  applyLayout();
}

$('split').addEventListener('pointerdown', e => {
  e.preventDefault();
  const total = window.innerHeight - $('main').getBoundingClientRect().top;
  const move = ev => {
    const below = window.innerHeight - ev.clientY;
    prefs.split = Math.max(0.15, Math.min(0.85, below / total));
    document.body.style.setProperty('--chf', String(prefs.split));
  };
  const up = () => {
    document.removeEventListener('pointermove', move);
    document.removeEventListener('pointerup', up);
    savePrefs();
  };
  document.addEventListener('pointermove', move);
  document.addEventListener('pointerup', up);
});

/* ---------- start ---------- */
async function start() {
  applyLayout();
  // change-e534ddb0; change-b6ea5352: show opens a hidden chat region, the result opens item sessions;
  // change-6e97d1c0 (FR-06 amendment 1): open lets a review card's document links open Documents
  chat = initChat({ element: $('chatBody'), region: $('chat'), get, post, on: onShell, show: showChat,
                    typed,  // change-3a3db5d6 (FR-05)
                    open: (id, params) => select(id, params) });
  let shell;
  try {
    shell = await get('/api/shell');
  } catch (err) {
    message(`The server did not answer: ${err.message}`, true);
    return;
  }
  $('model').textContent = `${shell.model.name} ${shell.model.version}`;
  $('project').textContent = shell.project;
  $('address').textContent = shell.address;
  document.title = `AI-G&O · ${shell.project}`;
  screens = shell.screens;
  loadHelp().catch(() => { /* no tips without the help texts */ });  // change-9d647a8e (FR-02)
  if (!screens.length) {
    renderNav();
    message('No screens installed.', false);
    return;
  }
  select(screens[0].id);
  askBadges();  // change-3a3db5d6 (FR-04)
  onShell('state', queueBadges);
  onShell('activity', queueBadges);
  onShell('tests.output', data => { if (data && data.ended) queueBadges(); });
}

start();
