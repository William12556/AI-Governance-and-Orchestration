/*
  AI-G&O web GUI chat region (design-7d400678 §8.0, requirements FR-03-03 to
  FR-03-06; change-e534ddb0). Used by app.js: initChat(api) fills the chat
  region's body.

  Session list (collapsible, beside the conversation) with search, title,
  last use and message count, the project session first, and 'New session';
  the conversation header with the session title and, for a work-item
  session, the status line; messages rendered by a small built-in renderer
  (paragraphs, fenced code blocks, inline code, bold, bullet lists; DOM
  elements only), reasoning and tool calls collapsed, statistics in a muted
  line, error events as notices; the composer with a text area (Enter sends,
  Shift+Enter inserts a line break), Send, the model picker grouped by
  provider, the profile picker and the context indicator.

  chat.delta events update the running reply in place; chat.message reloads
  the session. No external library; text is set through textContent and
  created elements only; no inline script or style.

  change-b6ea5352: a Settings button in the chat region's title row opens the
  settings drawer (chat-settings.js, FR-07); the profile picker lists Custom
  Parameters (FR-03); tokens/s is shown only for a message with text and at
  least MIN_RATE_TOKENS generated tokens (FR-10); initChat returns
  {openItem(uuid)}, which opens a work item's session (FR-08).

  change-fba779c0 (work item 2b2b, FR-07): message actions. Each operator
  message shows Edit and Delete; each reply group (the messages and error
  notices after an operator message up to the next one) shows on its last
  planner message, or else its last notice, Copy (text of that message),
  Delete and, for the group after the last operator message, Regenerate;
  without such a group the last operator message offers Regenerate. Delete
  asks for confirmation; Edit puts the message text into the input, asking
  first when the input holds text. No action is shown while a reply runs.
  After an action the view, the session list and the context indicator are
  refreshed.
  Copyright (c) 2026 William Watson. MIT License.
*/

import { createSettings } from '/static/chat-settings.js';  // change-b6ea5352

const PREF_KEY = 'aigo.chat';
const CUSTOM = 'Custom Parameters';   // change-b6ea5352 (FR-03)
const MIN_RATE_TOKENS = 16;           // change-b6ea5352 (FR-10)
const RESULT_CHARS = 2000;   // tool result shown in the browser; the model gets up to 20000
const COPIED_MS = 1500;      // change-fba779c0 (FR-07): how long Copy reads 'Copied'

/* ---------- small helpers ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function button(label, className, onClick) {
  const b = el('button', className || 'b sm', label);
  b.type = 'button';
  b.addEventListener('click', onClick);
  return b;
}

function ago(iso) {
  if (!iso) return 'not used yet';
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return iso;
  const s = Math.max(0, Math.round((Date.now() - then) / 1000));
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}

function loadPrefs() {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(PREF_KEY) || '{}') || {}; } catch { saved = {}; }
  return { listOpen: typeof saved.listOpen === 'boolean' ? saved.listOpen : true };
}

function savePrefs(p) {
  try { localStorage.setItem(PREF_KEY, JSON.stringify(p)); } catch { /* storage unavailable */ }
}

/* ---------- text renderer: DOM elements only ---------- */
function inline(parent, text) {
  // `code` first, then **bold** in the rest
  const parts = text.split(/(`[^`\n]+`)/);
  for (const part of parts) {
    if (part.length > 2 && part.startsWith('`') && part.endsWith('`')) {
      parent.append(el('code', '', part.slice(1, -1)));
      continue;
    }
    const bits = part.split(/(\*\*[^*\n]+\*\*)/);
    for (const bit of bits) {
      if (bit.length > 4 && bit.startsWith('**') && bit.endsWith('**')) parent.append(el('strong', '', bit.slice(2, -2)));
      else if (bit) parent.append(document.createTextNode(bit));
    }
  }
}

export function renderText(text) {
  const out = document.createDocumentFragment();
  const lines = String(text ?? '').split('\n');
  let i = 0;
  let para = [];
  const flush = () => {
    if (!para.length) return;
    const p = el('p');
    para.forEach((line, k) => { if (k) p.append(el('br')); inline(p, line); });
    out.append(p);
    para = [];
  };
  while (i < lines.length) {
    const line = lines[i];
    const fence = line.match(/^\s*```(.*)$/);
    if (fence) {
      flush();
      const code = [];
      i += 1;
      while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) { code.push(lines[i]); i += 1; }
      i += 1;  // closing fence (or end of text while streaming)
      const pre = el('pre', 'code');
      pre.append(el('code', '', code.join('\n')));
      out.append(pre);
      continue;
    }
    if (/^\s*[-*]\s+/.test(line)) {
      flush();
      const ul = el('ul');
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        const li = el('li');
        inline(li, lines[i].replace(/^\s*[-*]\s+/, ''));
        ul.append(li);
        i += 1;
      }
      out.append(ul);
      continue;
    }
    if (!line.trim()) flush();
    else para.push(line);
    i += 1;
  }
  flush();
  return out;
}

/* ---------- the chat region ---------- */
export function initChat(api) {
  const { element, region, get, post, on, show } = api;
  const prefs = loadPrefs();
  const state = {
    sessions: [], current: 'project', view: null, models: null, profiles: null,
    pending: null,   // {reply, box, think, thinkText, tools, toolEls, textEl, text, frame}
    query: '', listTimer: 0, stateTimer: 0,
  };

  /* --- skeleton --- */
  const list = el('div', 'sess');
  const search = el('input');
  search.type = 'search';
  search.placeholder = 'Search sessions';
  search.setAttribute('aria-label', 'Search sessions');
  const sessPane = el('div', 'cses');
  const sessHead = el('div', 'row between');
  sessHead.append(el('strong', '', 'Sessions'), button('New session', 'b sm', newSession));
  sessPane.append(sessHead, search, list);

  const listToggle = button('', 'b sm', () => { prefs.listOpen = !prefs.listOpen; savePrefs(prefs); applyList(); });
  const title = el('strong', 'ctitle');
  const status = el('span', 'cstat muted');
  const bar = el('div', 'cbar');
  bar.append(listToggle, title, status);
  const notices = el('div', 'cnotes');
  const msgs = el('div', 'msgs');
  msgs.setAttribute('aria-live', 'polite');

  const input = el('textarea');
  input.rows = 2;
  input.placeholder = 'Ask the planner. Enter sends, Shift+Enter adds a line.';
  input.setAttribute('aria-label', 'Message');
  const modelSel = el('select');
  modelSel.setAttribute('aria-label', 'Model');
  const profileSel = el('select');
  profileSel.setAttribute('aria-label', 'Profile');
  const ctxUse = el('span', 'ring', '');
  const send = button('Send', 'b sm p', () => sendMessage());
  const composerErr = el('div', 'err small');
  const tool = el('div', 'ctool');
  tool.append(modelSel, profileSel, ctxUse, send);
  const composer = el('div', 'composer');
  composer.append(input, tool, composerErr);

  const main = el('div', 'cmain');
  main.append(bar, notices, msgs, composer);
  element.replaceChildren(sessPane, main);

  /* --- settings drawer (change-b6ea5352, FR-07) --- */
  const settings = createSettings({
    get, post, host: element,
    session: () => (state.view ? state.view.session : null),
    sessionId: () => state.current,
    modelKey: () => modelKey(),
    currentProfile: () => profileSel.value || null,
    profiles: () => state.profiles,
    changed: async what => {
      if (what === 'profiles') await loadProfiles();
      await loadSession();
    },
    closed: () => settingsBtn.focus(),
  });
  const settingsBtn = button('Settings', 'b sm csettings', () => settings.toggle());
  settingsBtn.setAttribute('aria-label', 'Chat settings');
  const chead = region.querySelector('.chead');
  if (chead) chead.insertBefore(settingsBtn, chead.lastElementChild);
  else bar.append(settingsBtn);

  async function loadProfiles() {
    try {
      state.profiles = await get('/api/chat/profiles');
    } catch (err) {
      state.profiles = { profiles: [], default: null, error: `Profiles could not be loaded: ${err.message}` };
    }
  }

  function applyList() {
    sessPane.hidden = !prefs.listOpen;
    region.classList.toggle('lists', prefs.listOpen);
    listToggle.textContent = prefs.listOpen ? 'Hide sessions' : 'Sessions';
    listToggle.setAttribute('aria-expanded', String(prefs.listOpen));
  }

  /* --- session list --- */
  function renderList() {
    const project = state.sessions.filter(s => s.id === 'project');
    const rest = state.sessions.filter(s => s.id !== 'project');
    const rows = [...project, ...rest].map(s => {
      const b = el('button', s.id === state.current ? 'on' : '');
      b.type = 'button';
      b.title = s.title;
      b.append(document.createTextNode(s.title), el('span', 'when', `${ago(s.last_use)} · ${s.messages} message${s.messages === 1 ? '' : 's'}`));
      b.addEventListener('click', () => openSession(s.id));
      return b;
    });
    list.replaceChildren(...(rows.length ? rows : [el('span', 'muted small', 'No sessions match.')]));
  }

  async function loadList() {
    try {
      const q = state.query ? `?q=${encodeURIComponent(state.query)}` : '';
      state.sessions = (await get(`/api/chat/sessions${q}`)).sessions;
    } catch (err) {
      state.sessions = [];
      list.replaceChildren(el('span', 'err small', `Sessions could not be loaded: ${err.message}`));
      return;
    }
    renderList();
  }

  search.addEventListener('input', () => {
    clearTimeout(state.listTimer);
    state.listTimer = setTimeout(() => { state.query = search.value.trim(); loadList(); }, 200);
  });

  async function newSession() {
    try {
      const body = await post('/api/chat/sessions', { kind: 'new' });
      await loadList();
      openSession(body.session.id);
    } catch (err) {
      showComposerError(`New session: ${err.message}`);
    }
  }

  /* --- pickers and context indicator --- */
  function modelKey() { return modelSel.value || null; }

  function renderPickers() {
    const session = state.view ? state.view.session : null;
    const wanted = session && session.model ? `${session.model.provider}/${session.model.model}` : (state.models && state.models.planner);
    const groups = [];
    for (const p of (state.models ? state.models.providers : [])) {
      const g = el('optgroup');
      const why = !p.usable ? (p.reason || 'not usable') : p.error;
      g.label = why ? `${p.name} (${why})` : p.name;
      g.disabled = !p.usable;
      for (const m of p.models) {
        const o = el('option', '', m);
        o.value = `${p.name}/${m}`;
        g.append(o);
      }
      if (!p.models.length) {
        const o = el('option', '', p.usable ? 'no models listed' : 'not usable');
        o.disabled = true;
        o.value = '';
        g.append(o);
      }
      groups.push(g);
    }
    modelSel.replaceChildren(...groups);
    const options = [...modelSel.querySelectorAll('option')].filter(o => o.value && !o.disabled && !o.parentElement.disabled);
    const match = options.find(o => o.value === wanted) || options[0];
    if (match) modelSel.value = match.value;

    const profiles = state.profiles ? [...state.profiles.profiles, { name: CUSTOM, kind: 'custom' }] : [];
    profileSel.replaceChildren(...profiles.map(p => {
      const o = el('option', '', p.read_only && p.kind === 'planner' ? `${p.name} (read-only)` : p.name);
      o.value = p.name;
      return o;
    }));
    const wantedProfile = (session && session.profile) || (state.profiles && state.profiles.default);
    if (profiles.some(p => p.name === wantedProfile)) profileSel.value = wantedProfile;
  }

  function renderNotices() {
    const texts = [];
    if (state.models && state.models.notice) texts.push(state.models.notice);
    if (state.profiles && state.profiles.error) texts.push(state.profiles.error);
    for (const w of (state.view && state.view.warnings) || []) texts.push(w);
    notices.replaceChildren(...texts.map(t => el('div', 'alert info small', t)));
  }

  async function refreshContext() {
    const key = modelKey();
    if (!key) { ctxUse.textContent = ''; return; }
    try {
      const use = await get(`/api/chat/context?session=${encodeURIComponent(state.current)}&model=${encodeURIComponent(key)}`);
      ctxUse.textContent = `${use.estimate.toLocaleString('en')} / ${use.window.toLocaleString('en')} tokens`;
      ctxUse.title = 'Estimated context use of the next request (characters / 4) and the model’s context window';
    } catch {
      ctxUse.textContent = '';
    }
  }

  modelSel.addEventListener('change', () => { refreshContext(); settings.refresh(); });

  /* --- messages --- */
  function statsLine(stats, hasText) {
    if (!stats) return null;
    const parts = [];
    if (stats.prompt_tokens != null) parts.push(`${stats.prompt_tokens} prompt tokens`);
    if (stats.completion_tokens != null) parts.push(`${stats.completion_tokens} generated`);
    // change-b6ea5352 (FR-10): a rate only for a message with text and enough generated tokens
    if (stats.tokens_per_s != null && hasText && stats.completion_tokens >= MIN_RATE_TOKENS) parts.push(`${stats.tokens_per_s} tokens/s`);
    if (stats.duration_s != null) parts.push(`${stats.duration_s} s`);
    return parts.length ? el('div', 'mstat', parts.join(' · ')) : null;
  }

  function toolElement(call, result) {
    const d = el('details', 'tool');
    const args = JSON.stringify(call.arguments ?? {});
    d.append(el('summary', '', `${call.name}(${args.length > 80 ? args.slice(0, 80) + '…' : args})`));
    d.append(el('div', 'lbl', 'Arguments'), el('pre', 'code', JSON.stringify(call.arguments ?? {}, null, 1)));
    const res = el('pre', 'code');
    if (result === undefined) res.textContent = 'running…';
    else res.textContent = result.length > RESULT_CHARS ? `${result.slice(0, RESULT_CHARS)}\n[${result.length - RESULT_CHARS} more characters]` : result;
    d.append(el('div', 'lbl', 'Result'), res);
    return { d, res };
  }

  function thinkElement(text) {
    const d = el('details', 'think');
    d.append(el('summary', '', 'Reasoning'));
    const pre = el('div', 'thinktext', text);
    d.append(pre);
    return { d, pre };
  }

  /* change-fba779c0 (FR-07): message actions */
  function isUser(e) { return e.type === 'message' && e.role === 'user'; }

  async function act(what, fn) {
    composerErr.textContent = '';
    try {
      await fn();
    } catch (err) {
      showComposerError(`${what}: ${err.message}`);
      await loadSession();
    }
    loadList();
    refreshContext();
  }

  function showView(v) {
    if (v && v.session && v.session.id === state.current) { state.view = v; renderView(); }
  }

  function deleteAction(e, user) {
    return button('Delete', 'b sm', () => {
      const what = user ? 'this message and its reply' : 'this reply';
      if (!window.confirm(`Delete ${what}?`)) return;
      act('Delete', async () => {
        showView(await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/delete`, { event: e.id }));
      });
    });
  }

  function editAction(e) {
    return button('Edit', 'b sm', () => {
      if (input.value.trim() && input.value !== e.content
          && !window.confirm('Replace the text in the input with this message?')) return;
      act('Edit', async () => {
        const out = await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/edit`, { event: e.id });
        input.value = out.content;
        showView(out.view);
        input.focus();
      });
    });
  }

  function copyAction(text) {
    const b = button('Copy', 'b sm', async () => {
      try {
        await navigator.clipboard.writeText(text);
        b.textContent = 'Copied';
        setTimeout(() => { b.textContent = 'Copy'; }, COPIED_MS);
      } catch (err) {
        showComposerError(`Copy: ${err.message}`);
      }
    });
    return b;
  }

  function regenerateAction() {
    return button('Regenerate', 'b sm', () => {
      const body = {};
      if (modelKey()) body.model = modelKey();
      if (profileSel.value) body.profile = profileSel.value;
      act('Regenerate', async () => {
        await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/regenerate`, body);
        await loadSession();
      });
    });
  }

  function actionRow(...buttons) {
    const row = el('div', 'mact');
    row.append(...buttons);
    return row;
  }

  function renderEvents(events, running) {
    const results = new Map();
    for (const e of events) if (e.type === 'message' && e.role === 'tool') results.set(e.tool_call_id, e.content || '');
    const nodes = [];
    // change-fba779c0 (FR-07): reply groups of the shown events
    const shown = [];     // {e, node}
    for (const e of events) {
      if (e.type === 'error') {
        const n = el('div', 'alert notice small');
        n.append(el('div', '', e.text));
        nodes.push(n);
        shown.push({ e, node: n });
        continue;
      }
      if (e.type !== 'message' || e.role === 'tool') continue;
      const box = el('div', e.role === 'user' ? 'msg user' : 'msg');
      if (e.reasoning) box.append(thinkElement(e.reasoning).d);
      for (const call of e.tool_calls || []) box.append(toolElement(call, results.get(call.id)).d);
      if (e.content) { const t = el('div', 'mtext'); t.append(renderText(e.content)); box.append(t); }
      const s = statsLine(e.stats, Boolean(e.content && e.content.trim()));
      if (s) box.append(s);
      nodes.push(box);
      shown.push({ e, node: box });
    }
    if (!running) {
      const lastUser = shown.map(x => isUser(x.e)).lastIndexOf(true);
      let group = [];
      const closeGroup = last => {
        if (!group.length) return;
        const target = [...group].reverse().find(x => x.e.type === 'message') || group[group.length - 1];
        const buttons = [];
        if (target.e.type === 'message' && target.e.content) buttons.push(copyAction(target.e.content));
        buttons.push(deleteAction(target.e, false));
        if (last) buttons.push(regenerateAction());
        target.node.append(actionRow(...buttons));
        group = [];
      };
      shown.forEach((x, i) => {
        if (isUser(x.e)) {
          closeGroup(false);
          const buttons = [editAction(x.e), deleteAction(x.e, true)];
          if (i === lastUser && i === shown.length - 1) buttons.push(regenerateAction());
          x.node.append(actionRow(...buttons));
        } else group.push(x);
      });
      closeGroup(lastUser >= 0);
    }
    if (!nodes.length) nodes.push(el('p', 'muted small', 'No messages yet. The planner’s tools are read-only.'));
    msgs.replaceChildren(...nodes);
  }

  function scrollEnd() { msgs.scrollTop = msgs.scrollHeight; }

  function pendingFor(reply) {
    if (state.pending && state.pending.reply === reply) return state.pending;
    const box = el('div', 'msg pending');
    const textEl = el('div', 'mtext');
    const tools = el('div');
    box.append(tools, textEl, el('div', 'mstat', 'Generating…'));
    msgs.append(box);
    state.pending = { reply, box, think: null, tools, textEl, text: '', frame: 0 };
    return state.pending;
  }

  function onDelta(data) {
    if (!data || data.session !== state.current) return;
    const p = pendingFor(data.reply);
    if (data.kind === 'text') {
      p.text += data.text || '';
      if (!p.frame) {
        p.frame = requestAnimationFrame(() => { p.frame = 0; p.textEl.replaceChildren(renderText(p.text)); scrollEnd(); });
      }
    } else if (data.kind === 'reasoning') {
      if (!p.think) { p.think = thinkElement(''); p.box.prepend(p.think.d); }
      p.think.pre.textContent += data.text || '';
    } else if (data.kind === 'tool_call' && data.tool_call) {
      p.tools.append(toolElement(data.tool_call, undefined).d);
      scrollEnd();
    }
  }

  function onMessage(data) {
    if (!data) return;
    if (data.session === state.current) {
      if (state.pending && state.pending.frame) cancelAnimationFrame(state.pending.frame);
      state.pending = null;
      loadSession();
    }
    loadList();
  }

  /* --- session view --- */
  function renderView() {
    const v = state.view;
    title.textContent = v.session.title;
    if (v.status) {
      const na = v.status.next_action || {};
      status.textContent = `· stage ${v.status.current_stage || 'complete'} · next: ${na.who ? na.who + ': ' : ''}${na.what || ''}`;
    } else status.textContent = '';
    renderEvents(v.events, Boolean(v.reply));
    // a reply still running: keep the element the deltas already fill, else start one
    if (v.reply && state.pending && state.pending.reply === v.reply) msgs.append(state.pending.box);
    else if (v.reply) { state.pending = null; pendingFor(v.reply); }
    else state.pending = null;
    send.disabled = Boolean(v.reply);
    renderPickers();
    renderNotices();
    scrollEnd();
  }

  async function loadSession() {
    const id = state.current;
    try {
      const v = await get(`/api/chat/sessions/${encodeURIComponent(id)}`);
      if (id !== state.current) return;
      state.view = v;
    } catch (err) {
      msgs.replaceChildren(el('p', 'err', `Session ${id} could not be loaded: ${err.message}`));
      return;
    }
    renderView();
    refreshContext();
  }

  function openSession(id) {
    state.current = id;
    state.pending = null;
    composerErr.textContent = '';
    renderList();
    loadSession().then(() => settings.refresh());
  }

  /* change-b6ea5352 (FR-08): the Planner session control of Work items */
  async function openItem(uuid) {
    const body = await post('/api/chat/sessions', { kind: 'item', uuid });
    if (show) show();
    await loadList();
    openSession(body.session.id);
    return body.session;
  }

  /* --- composer --- */
  function showComposerError(text) { composerErr.textContent = text; }

  async function sendMessage() {
    const content = input.value;
    if (!content.trim() || send.disabled) return;
    const body = { content };
    if (modelKey()) body.model = modelKey();
    if (profileSel.value) body.profile = profileSel.value;
    send.disabled = true;
    composerErr.textContent = '';
    try {
      const { reply } = await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/messages`, body);
      input.value = '';
      await loadSession();
      if (state.view && state.view.reply === reply) send.disabled = true;
      loadList();
    } catch (err) {
      send.disabled = false;
      showComposerError(err.message);
    }
  }

  input.addEventListener('keydown', e => {
    // Enter sends; Shift+Enter keeps the default (a line break); not while composing text (IME)
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      sendMessage();
    }
  });

  /* --- live updates --- */
  on('chat.delta', onDelta);
  on('chat.message', onMessage);
  on('state', data => {
    const areas = (data && data.areas) || [];
    if (areas.includes('chat')) {
      clearTimeout(state.stateTimer);
      state.stateTimer = setTimeout(loadList, 300);
    }
    if (areas.includes('workspace') && state.view && state.view.status && !state.pending) loadSession();
  });

  /* --- start --- */
  async function start() {
    applyList();
    const [models, profiles] = await Promise.allSettled([get('/api/chat/models'), get('/api/chat/profiles')]);
    state.models = models.status === 'fulfilled' ? models.value : { providers: [], planner: null, notice: `Models could not be loaded: ${models.reason.message}` };
    state.profiles = profiles.status === 'fulfilled' ? profiles.value : { profiles: [], default: null, error: `Profiles could not be loaded: ${profiles.reason.message}` };
    await loadList();
    openSession('project');
  }
  start();
  return { openItem };  // change-b6ea5352 (FR-08)
}
