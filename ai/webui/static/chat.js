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

  change-22173e83 (work item 2c1, FR-09): a proposal event is shown as a
  card: document kind, op, work item (or 'new work item'), the summary, the
  proposed fields and groups as a collapsible YAML-like list, and its state.
  A pending card offers Accept and Reject; Reject asks for a reason in an
  inline input and starts the planner's reply. Accept shows the written
  path, the linter's warnings and a status reset notice; a refused accept
  (a linter ERROR) shows the error and the card stays pending. Decided cards
  show their state and reason. No card action while a reply runs. Decision
  events are shown only through their proposal's card.

  change-6e97d1c0 (work item 2d, FR-06): a review event is shown as a card:
  'Review: <stage> of <uuid>', the stage's documents each marked committed
  or uncommitted (links to Documents when the shell passes api.open, else
  the path), a notice when any is uncommitted, the engine state of a stage
  without documents, the linter findings, the latest assessment of the
  planner or why there is none, and the state. An open card offers Approve
  (POST /api/approvals); the button is disabled while the request runs and
  the result (message, status set) or the failure is shown on the card. No
  card action while a reply runs; an approved card has no action.
  Assessment and approval events are shown only through their review's card.

  change-81d5b289: the review request message (origin 'review') is labelled
  'Review request' and offers Copy instead of Edit and Delete (FR-07 (c)); a
  failed approval says that the status change was undone only when it was
  (status_undone, FR-08); a superseded review card shows the reason and no
  Approve (FR-09).

  change-94f50b11: every action button runs through runBusy (busy.js, FR-01).
  A view is drawn only when its data (the session view, models, profiles and
  card notes, compared as JSON text) differs from the data last drawn, and
  not while interacting(): it is then drawn through afterInteraction (FR-02).
  openItem(uuid, focus) scrolls the card of focus {review} or {proposal} to
  the centre; a card action keeps its card in view; the view scrolls to its
  end only when it was at its end before the redraw, after a sent message,
  or on the first render of a session without focus (FR-04). A state event
  naming 'chat' reloads the open session, debounced (FR-05). A change of the
  model picker is saved to the session (settings route); a session model
  that is not a usable listed model stays selected, marked unavailable, with
  Send disabled and a notice; no other model is chosen in its place (FR-07).
  'Refresh models' lists the models again with refresh=1 (FR-08).

  change-347c1afe (FR-01): a picker change is saved without runBusy on Send.
  state.saving holds the key being saved; while it is set, or while Send's
  action runs, the picker is disabled, and Send is disabled while a save
  runs. A failed save shows its error; no change is dropped silently.

  change-9796bd57:
  FR-08  when the picker had focus at the start of its change, focus returns
         to it after the save (finally block, after syncSend).
  FR-09  Regenerate and Send rejection are drawn disabled, with the reason as
         title, while the session's model is unavailable (state.unavailable);
         the pickers are drawn before the events, so a view drawn after a
         usable model is chosen draws them enabled. Send rejection's Enter key
         does nothing while it is disabled.
  FR-10  state.modelError holds the session id of a 'Model: ' error of the
         picker; the first render of that session without a running reply
         clears that error. Clearing the composer error resets it.
  change-c797fb0f (FR-03): the picker handler sets state.modelError only for a
  refusal while the session view had a running reply, before the reload; a
  refusal without a running reply keeps its error until the next action that
  clears the composer error.
  change-b5ecda1f: FR-08 each option of the model picker carries its full
  model id as its title (app.css lets the picker take the width of its
  longest option); FR-06 a state event naming 'config' re-renders an open
  Model tab of the settings drawer (configChanged).
  change-fede76db (FR-01; LC4-01, O-LC5-1): an open Model tab is also redrawn
  (configChanged, under its rules) when a state event names area engine and
  when a chat.message event of the open session arrives, after its reload.
  change-d94195f2 (operator request R-07, FR-05): the conversation bar has a
  header action area after the title and status. For the open session it
  offers Archive when the session is not archived and not the Project
  session, and Restore and Delete permanently when it is archived; Archive
  and Delete permanently ask first (window.confirm) and then open the
  Project session; Restore reloads the session. No action is shown while a
  reply runs; actions run through runBusy, a refusal shows '<Action>:
  <message>' in the composer error. The Sessions pane header has an
  'Archived' toggle (aria-pressed) that lists the archived sessions
  (archived=1) instead of the others; the search applies to the list shown.
  loadList draws only the response of its latest request, so an earlier
  request of the other list cannot replace the list shown.
  change-dc05ba17 (FR-04; audit-d94195f2 O-03): an archived open session is
  shown read-only (isArchived): syncSend also disables Send, the text area and
  the model and profile pickers; renderNotices shows 'This session is archived.
  Restore it to continue.' first; renderEvents draws no Edit, Delete or
  Regenerate (Copy stays) and the proposal and review cards no actions, as
  while a reply runs. The drawn-data comparison holds the session view with
  its archived flag, so Restore, which reloads the session, redraws.
  change-4ada53af (FR-03, FR-05): openItem(uuid, focus) opens the Project
  session when uuid is null, and with focus {send: text} sends text as an
  operator message in the opened session (sendText; the session's own model
  and profile), so the Engine and Git screens can ask the planner.
  change-4ada53af (FR-05, FR-06): a commit proposal card shows the paths and
  the message with Accept, Edit message and Reject; accepted, it shows the
  commit's hash (and the approval when it answered a commit-first request).
  A review card with uncommitted documents offers 'Commit documents, then
  approve' (POST /api/reviews/commit-first) besides Approve; without a
  usable planner model it offers the editable message 'docs(<uuid>):
  <stage> documents' with 'Commit and approve' (POST /api/approvals with
  commit_message, NFR-06).
  change-250201d5 (FR-01; audit-9d647a8e F-01): a review card of a stage
  without evidence (review.engine set) shows the item's latest test run below
  the engine line, 'Tests: …' as GET /api/items/activity returns it in
  test_line, or 'Tests: not available (<message>)'. Each loadSession fetches
  it once per distinct valid uuid; the lines (state.testLines) are part of the
  drawn data, so a new line redraws.
  change-250201d5 (FR-03; audit-9d647a8e O-01): openItem(x, focus) with a
  session id x ('project', 'item-<8 hex>', 'new-<8 hex>') opens that existing
  session and, with focus {send: text}, sends text in it; 'new', a work item
  uuid and null keep their paths.
  change-3da86f31 (FR-05): when a state event shows that the session on
  screen no longer exists (rendered to the trace on the Settings screen),
  the Project session is opened, as after Delete permanently.
  change-a4efecdd: FR-01 the settings drawer lies in the message area
  (.carea), above the composer. FR-05: activity answers are numbered per work
  item; openItem rejects for an existing session id that is neither listed
  nor loadable; the cards of the proposals that are no document name their
  kind and target (proposalTitle).
  change-3a3db5d6 (FR-01): a summary event of the Project session is drawn as
  a card 'Project summary' with its time and Copy; it is no message, so it
  has no Edit or Delete and belongs to no reply group.
  change-3a3db5d6 (FR-05): when a reply of the session on screen ends, the
  first document proposal that is pending and was not in the view before the
  reply opens in Documents (a revision: its target document). While the
  operator has typed text on the screen (api.typed) or interacts, the panel
  stays and a line below the card points to its 'Show in Documents' button.
  change-3a3db5d6 (FR-07): app.js sets the tips of this region from the help
  catalogue (chat.<label slug>); a control whose label changes has a data-tip.
  Only a title that names a reason or a full name is set here.
  change-41d4378e (FR-04): for the Project session the header action area
  offers Start new when the session holds events and no reply runs. It asks
  first (window.confirm); the conversation becomes an archived session
  (POST /api/chat/start-new) and the empty Project session opens. Text typed
  in the composer stays.
  Copyright (c) 2026 William Watson. MIT License.
*/

import { createSettings } from '/static/chat-settings.js';  // change-b6ea5352
import { runBusy, interacting, afterInteraction } from '/static/busy.js';  // change-94f50b11 (FR-01, FR-02)

const PREF_KEY = 'aigo.chat';
const CUSTOM = 'Custom Parameters';   // change-b6ea5352 (FR-03)
const MIN_RATE_TOKENS = 16;           // change-b6ea5352 (FR-10)
const RESULT_CHARS = 2000;   // tool result shown in the browser; the model gets up to 20000
const COPIED_MS = 1500;      // change-fba779c0 (FR-07): how long Copy reads 'Copied'
const END_SLACK = 24;        // change-94f50b11 (FR-04): px from the end that count as 'at the end'
const STATE_DEBOUNCE = 300;  // change-94f50b11 (FR-05)
const UUID_RE = /^[0-9a-f]{8}$/;  // change-250201d5 (FR-01): a work item id
const SESSION_RE = /^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})$/;  // change-250201d5 (FR-03): sessions.ID_PATTERN

/* ---------- small helpers ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/* change-3a3db5d6 (FR-09): the state chip of a card and the commit chip of a document, with their help texts */
const STATE_TIPS = { pending: 'chat.state-pending', accepted: 'chat.state-accepted', rejected: 'chat.state-rejected',
  superseded: 'chat.state-superseded', open: 'chat.state-open', approved: 'chat.state-approved' };

function stateChip(st) {
  const node = el('span', `chip pstate ${st}`, st);
  if (STATE_TIPS[st]) node.dataset.tip = STATE_TIPS[st];
  return node;
}

function commitChip(committed) {
  const node = el('span', `chip ${committed ? 's-done' : 's-blocked'}`, committed ? 'committed' : 'uncommitted');
  node.dataset.tip = committed ? 'chat.mark-committed' : 'chat.mark-uncommitted';
  return node;
}

function button(label, className, onClick) {
  const b = el('button', className || 'b sm', label);
  b.type = 'button';
  b.addEventListener('click', onClick);
  return b;
}

/* change-94f50b11 (FR-01): a button whose action runs through runBusy */
function busyButton(label, className, fn) {
  const b = button(label, className, () => runBusy(b, fn));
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
  const open = api.open;  // change-6e97d1c0 (FR-06): Documents links, when the shell passes it
  const prefs = loadPrefs();
  const state = {
    sessions: [], current: 'project', view: null, models: null, profiles: null,
    cardNotes: new Map(),   // change-22173e83: p-id -> {error} or {reset} shown on the card
    reviewNotes: new Map(), // change-6e97d1c0: r-id -> {error} shown on the review card
    pending: null,   // {reply, box, think, thinkText, tools, toolEls, textEl, text, frame}
    query: '', listTimer: 0, stateTimer: 0,
    drawn: null,        // change-94f50b11 (FR-02): JSON text of the data last drawn
    focus: null,        // change-94f50b11 (FR-04): {review} or {proposal} to centre after the next render
    fresh: false,       // change-94f50b11 (FR-04): the next render is the session's first
    sent: false,        // change-94f50b11 (FR-04): the operator sent a message
    unavailable: null,  // change-94f50b11 (FR-07 (b)): {key, reason} of an unusable session model
    saving: false,      // change-347c1afe (FR-01): false, or the model key being saved
    modelError: null,   // change-9796bd57 (FR-10): session id of a shown 'Model: ' error of the picker
    archived: false,    // change-d94195f2 (FR-05): the Sessions pane lists the archived sessions
    listSeq: 0,         // change-d94195f2 (FR-05): only the latest list request is drawn
    testSeq: new Map(),  // change-a4efecdd (FR-05): uuid -> number of the latest activity request
    testSeqLast: 0,
    testLines: new Map(),  // change-250201d5 (FR-01): uuid -> 'Tests: …' of the acceptance review cards
    replying: false,    // change-3a3db5d6 (FR-05): a reply of the session on screen runs or has just ended
    known: null,        // change-3a3db5d6 (FR-05): ids of the pending document proposals before the reply
    hints: new Set(),   // change-3a3db5d6 (FR-05): new proposals that did not open
  };

  /* --- skeleton --- */
  const list = el('div', 'sess');
  const search = el('input');
  search.type = 'search';
  search.placeholder = 'Search sessions';
  search.setAttribute('aria-label', 'Search sessions');
  const sessPane = el('div', 'cses');
  const sessHead = el('div', 'row between');
  // change-d94195f2 (FR-05): the Archived toggle lists the archived sessions instead of the others
  const archivedToggle = button('Archived', 'b sm', () => {
    state.archived = !state.archived;
    archivedToggle.setAttribute('aria-pressed', String(state.archived));
    loadList();
  });
  archivedToggle.setAttribute('aria-pressed', 'false');
  sessHead.append(el('strong', '', 'Sessions'), button('New session', 'b sm', newSession), archivedToggle);
  sessPane.append(sessHead, search, list);

  const listToggle = button('', 'b sm', () => { prefs.listOpen = !prefs.listOpen; savePrefs(prefs); applyList(); });
  listToggle.dataset.tip = 'chat.session-list';  // change-3a3db5d6 (FR-07): the label changes
  const title = el('strong', 'ctitle');
  const status = el('span', 'cstat muted');
  const headActions = el('span', 'cact');  // change-d94195f2 (FR-05): Archive, Restore, Delete permanently
  const bar = el('div', 'cbar');
  bar.append(listToggle, title, status, headActions);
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
  ctxUse.dataset.tip = 'chat.context-use';  // change-3a3db5d6 (FR-07)
  const send = button('Send', 'b sm p', () => sendClicked());
  // change-94f50b11 (FR-08): the model list again, with the providers built again
  const refreshModels = busyButton('Refresh models', 'b sm', async () => {
    try {
      state.models = await get('/api/chat/models?refresh=1');
    } catch (err) {
      showComposerError(`Refresh models: ${err.message}`);
    }
    requestDraw();
    refreshContext();
  });
  const composerErr = el('div', 'err small');
  const tool = el('div', 'ctool');
  tool.append(modelSel, refreshModels, profileSel, ctxUse, send);
  const composer = el('div', 'composer');
  composer.append(input, tool, composerErr);

  // change-a4efecdd (FR-01): the messages with the settings drawer over them, never over the composer
  const area = el('div', 'carea');
  area.append(msgs);
  const main = el('div', 'cmain');
  main.append(bar, notices, area, composer);
  element.replaceChildren(sessPane, main);

  /* --- settings drawer (change-b6ea5352, FR-07) --- */
  const settings = createSettings({
    get, post, host: area,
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
    const seq = ++state.listSeq;  // change-d94195f2 (FR-05): an older response does not replace a newer list
    try {
      // change-d94195f2 (FR-05): the archived sessions while the Archived toggle is on
      const params = [];
      if (state.query) params.push(`q=${encodeURIComponent(state.query)}`);
      if (state.archived) params.push('archived=1');
      const q = params.length ? `?${params.join('&')}` : '';
      const sessions = (await get(`/api/chat/sessions${q}`)).sessions;
      if (seq !== state.listSeq) return;
      state.sessions = sessions;
    } catch (err) {
      if (seq !== state.listSeq) return;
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
      g.dataset.provider = p.name;  // change-94f50b11 (FR-07 (b))
      const why = !p.usable ? (p.reason || 'not usable') : p.error;
      g.label = why ? `${p.name} (${why})` : p.name;
      g.disabled = !p.usable;
      for (const m of p.models) {
        const o = el('option', '', m);
        o.value = `${p.name}/${m}`;
        o.title = m;  // change-b5ecda1f (FR-08): the full model id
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
    // change-94f50b11 (FR-07 (b)): the session's model, or the planner binding, is never replaced silently
    state.unavailable = null;
    const match = options.find(o => o.value === wanted);
    if (match) modelSel.value = match.value;
    else if (wanted) markUnavailable(wanted, groups);
    else modelSel.selectedIndex = -1;  // no model to show: the operator chooses one

    const profiles = state.profiles ? [...state.profiles.profiles, { name: CUSTOM, kind: 'custom' }] : [];
    profileSel.replaceChildren(...profiles.map(p => {
      const o = el('option', '', p.read_only && p.kind === 'planner' ? `${p.name} (read-only)` : p.name);
      o.value = p.name;
      return o;
    }));
    const wantedProfile = (session && session.profile) || (state.profiles && state.profiles.default);
    if (profiles.some(p => p.name === wantedProfile)) profileSel.value = wantedProfile;
  }

  /* change-94f50b11 (FR-07 (b)): the wanted model as a selected option marked unavailable */
  function markUnavailable(wanted, groups) {
    const cut = wanted.indexOf('/');
    const providerName = cut > 0 ? wanted.slice(0, cut) : wanted;
    const model = cut > 0 ? wanted.slice(cut + 1) : wanted;
    const p = (state.models ? state.models.providers : []).find(x => x.name === providerName);
    const reason = (p && (p.reason || p.error)) || 'not listed';
    let g = groups.find(x => x.dataset.provider === providerName);
    if (!g) {
      g = el('optgroup');
      g.label = providerName;
      g.dataset.provider = providerName;
      modelSel.append(g);
    }
    const o = el('option', 'unavail', `${model} (unavailable: ${reason})`);
    o.value = wanted;
    o.title = model;  // change-b5ecda1f (FR-08)
    g.prepend(o);
    o.selected = true;
    modelSel.value = wanted;
    state.unavailable = { key: wanted, reason };
  }

  /* change-94f50b11 (FR-07 (b)): Send is disabled while a reply runs or the session's model is unavailable;
     change-347c1afe (FR-01): also while a picker save runs (and while Send's own action runs, so
     that a busy 'Send…' is never enabled); the picker is disabled during a save or Send's action */
  function syncSend() {
    const archived = isArchived();  // change-dc05ba17 (FR-04): read-only until restored
    send.disabled = Boolean(send.dataset.busy) || Boolean(state.view && state.view.reply)
      || Boolean(state.unavailable) || Boolean(state.saving);
    modelSel.disabled = Boolean(state.saving) || Boolean(send.dataset.busy);
    send.disabled ||= archived;  // change-dc05ba17 (FR-04), in addition to the conditions above
    modelSel.disabled ||= archived;
    profileSel.disabled = archived;
    input.disabled = archived;
  }

  /* change-dc05ba17 (FR-04): the open session is archived */
  function isArchived() {
    return Boolean(state.view && state.view.session && state.view.session.archived);
  }

  function renderNotices() {
    const texts = [];
    if (isArchived()) texts.push('This session is archived. Restore it to continue.');  // change-dc05ba17 (FR-04)
    if (state.unavailable) {  // change-94f50b11 (FR-07 (b))
      texts.push(`The session's model ${state.unavailable.key} is unavailable: ${state.unavailable.reason}. Choose a model or refresh the list.`);
    }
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
    } catch {
      ctxUse.textContent = '';
    }
  }

  /* change-94f50b11 (FR-07 (a)): the choice is saved to the session at once (a settings event);
     change-347c1afe (FR-01): through state.saving, not runBusy on Send, so no change is dropped */
  modelSel.addEventListener('change', async () => {
    const key = modelSel.value;
    const id = state.current;
    if (!key) return;
    const hadFocus = document.activeElement === modelSel;  // change-9796bd57 (FR-08): before syncSend disables it
    state.saving = key;
    syncSend();
    refreshContext();
    settings.refresh();
    try {
      composerErr.textContent = '';
      state.modelError = null;  // change-9796bd57 (FR-10)
      try {
        await post(`/api/chat/sessions/${encodeURIComponent(id)}/settings`, { model: key });
      } catch (err) {
        showComposerError(`Model: ${err.message}`);
        state.drawn = null;  // the picker returns to the session's model
        // change-c797fb0f (FR-03): marked for clearing only when a reply ran at the refusal; it is
        // then cleared by the first render of the session without a running reply
        if (state.view && state.view.reply) state.modelError = id;
      }
      if (id === state.current) await loadSession();
    } finally {
      state.saving = false;
      syncSend();
      if (hadFocus && !modelSel.disabled) modelSel.focus();  // change-9796bd57 (FR-08)
    }
  });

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
  function isReviewRequest(e) { return isUser(e) && e.origin === 'review'; }  // change-81d5b289 (FR-07 (c))

  async function act(what, fn) {
    composerErr.textContent = '';
    state.modelError = null;  // change-9796bd57 (FR-10)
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
    if (v && v.session && v.session.id === state.current) { state.view = v; noteProposals(v); requestDraw(); }
  }

  /* --- a new document proposal opens in Documents (change-3a3db5d6, FR-05) --- */
  const isDocument = p => (p.kind || 'document') === 'document';

  /* Compare the pending document proposals of a loaded view with those before the reply */
  function noteProposals(v) {
    const docs = (v.events || []).filter(e => e.type === 'proposal').map(e => e.proposal || {})
      .filter(p => p.id && isDocument(p) && (p.state || 'pending') === 'pending');
    const before = state.known;
    if (v.reply) {
      state.replying = true;
      if (before) return;  // a proposal stored during the reply is new when it ends
    }
    const ended = state.replying && !v.reply;
    if (ended) state.replying = false;
    state.known = new Set(docs.map(p => p.id));
    const fresh = ended && before ? docs.find(p => !before.has(p.id)) : null;
    if (fresh) showDocument(fresh, false);
  }

  /* Documents with the proposal, or with the target of a revision; asked: the operator pressed the button */
  async function showDocument(p, asked) {
    if (!open) return;
    const id = state.current;
    const held = () => !asked && (interacting() || Boolean(api.typed && api.typed()));
    let params = { proposal: p.id };
    if (!held() && p.op === 'group') {
      try {
        const found = ((await get('/api/proposals?state=pending')).proposals || []).find(x => x.id === p.id);
        if (found && found.path) params = { path: found.path };
      } catch { /* Documents names what it cannot show */ }
      if (id !== state.current) return;
    }
    if (held()) state.hints.add(p.id);
    else {
      state.hints.delete(p.id);
      open('docs', params);
    }
    requestDraw();
  }

  /* change-94f50b11 (FR-04): after a card action, its card stays in view */
  function keepInView(kind, id) {
    afterInteraction(() => {
      const card = cardOf(kind, id);
      if (card) card.scrollIntoView({ block: 'nearest' });
    });
  }

  function cardOf(kind, id) {
    return [...msgs.querySelectorAll('.prop')].find(c => c.dataset[kind] === id) || null;
  }

  function deleteAction(e, user) {
    const b = button('Delete', 'b sm', () => {
      const what = user ? 'this message and its reply' : 'this reply';
      if (!window.confirm(`Delete ${what}?`)) return;
      runBusy(b, () => act('Delete', async () => {  // change-94f50b11 (FR-01)
        showView(await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/delete`, { event: e.id }));
      }));
    });
    return b;
  }

  function editAction(e) {
    const b = button('Edit', 'b sm', () => {
      if (input.value.trim() && input.value !== e.content
          && !window.confirm('Replace the text in the input with this message?')) return;
      runBusy(b, () => act('Edit', async () => {  // change-94f50b11 (FR-01)
        const out = await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/edit`, { event: e.id });
        input.value = out.content;
        showView(out.view);
        input.focus();
      }));
    });
    return b;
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
    b.dataset.tip = 'chat.copy';  // change-3a3db5d6 (FR-07): the label changes to 'Copied'
    return b;
  }

  function regenerateAction() {
    const b = busyButton('Regenerate', 'b sm', () => {  // change-94f50b11 (FR-01)
      const body = {};
      if (modelKey()) body.model = modelKey();
      if (profileSel.value) body.profile = profileSel.value;
      return act('Regenerate', async () => {
        await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/regenerate`, body);
        await loadSession();
      });
    });
    if (state.unavailable) {  // change-9796bd57 (FR-09): it would fail with the unavailable model
      b.disabled = true;
      b.title = `The session's model is unavailable: ${state.unavailable.reason}`;
    }
    return b;
  }

  /* change-d94195f2 (FR-05): the header actions of the open session; none while a reply runs */
  function renderHeadActions(v) {
    const s = v.session;
    const buttons = [];
    if (!v.reply && s.archived) buttons.push(restoreAction(s), removeAction(s));
    else if (!v.reply) {
      if (s.id !== 'project') buttons.push(archiveAction(s));
      else if ((v.events || []).length) buttons.push(startNewAction());  // change-41d4378e (FR-04)
    }
    headActions.replaceChildren(...buttons);
  }

  function archiveAction(s) {
    const b = button('Archive', 'b sm', () => {
      if (!window.confirm(`Archive the session "${s.title}"? It is hidden from the list and can be restored.`)) return;
      runBusy(b, () => act('Archive', async () => {
        await post(`/api/chat/sessions/${encodeURIComponent(s.id)}/archive`, { archived: true });
        openSession('project');
      }));
    });
    return b;
  }

  /* change-41d4378e (FR-04): the conversation of the Project session is archived, an empty one opens */
  function startNewAction() {
    const b = button('Start new', 'b sm', () => {
      if (!window.confirm('Start the Project session new? The present conversation moves to the archived sessions, where it can be opened, restored as an ordinary session or deleted.')) return;
      runBusy(b, () => act('Start new', async () => {
        await post('/api/chat/start-new', {});
        openSession('project');
      }));
    });
    return b;
  }

  function restoreAction(s) {
    const b = busyButton('Restore', 'b sm', () => act('Restore', async () => {
      await post(`/api/chat/sessions/${encodeURIComponent(s.id)}/archive`, { archived: false });
      await loadSession();
    }));
    return b;
  }

  function removeAction(s) {
    const b = button('Delete permanently', 'b sm', () => {
      if (!window.confirm(`Delete the session "${s.title}" permanently? This cannot be undone.`)) return;
      runBusy(b, () => act('Delete permanently', async () => {
        await post(`/api/chat/sessions/${encodeURIComponent(s.id)}/remove`, {});
        openSession('project');
      }));
    });
    return b;
  }

  /* change-22173e83 (FR-09): proposal cards */
  function yamlLines(value, indent, out) {
    const pad = '  '.repeat(indent);
    if (Array.isArray(value)) {
      if (!value.length) out.push(`${pad}[]`);
      for (const item of value) {
        if (item !== null && typeof item === 'object') {
          const sub = [];
          yamlLines(item, indent + 1, sub);
          if (sub.length) sub[0] = `${pad}- ${sub[0].trimStart()}`;
          out.push(...sub);
        } else out.push(`${pad}- ${scalar(item)}`);
      }
    } else if (value !== null && typeof value === 'object') {
      for (const [k, v] of Object.entries(value)) {
        if (v !== null && typeof v === 'object' && Object.keys(v).length) {
          out.push(`${pad}${k}:`);
          yamlLines(v, indent + 1, out);
        } else out.push(`${pad}${k}: ${v !== null && typeof v === 'object' ? (Array.isArray(v) ? '[]' : '{}') : scalar(v)}`);
      }
    } else out.push(`${pad}${scalar(value)}`);
    return out;
  }

  function scalar(v) {
    if (v === null || v === undefined) return 'null';
    if (typeof v === 'string') return v === '' || /[:#\n]/.test(v) ? JSON.stringify(v) : v;
    return String(v);
  }

  /* change-4ada53af (FR-05): commit proposals */
  function commitCard(e, running) {
    const p = e.proposal || {};
    const d = e.decision || null;
    const st = p.state || 'pending';
    const card = el('div', `msg prop ${st}`);
    if (p.id) card.dataset.proposal = p.id;
    const head = el('div', 'prophead');
    head.append(el('strong', '', 'Proposal: commit'), stateChip(st));
    card.append(head, el('div', 'small muted',
      `${(p.paths || []).length} file(s)${p.review ? ` · commit-first for review ${p.review}` : ''} · ${p.id || ''}`));
    card.append(el('pre', 'code', p.message || ''));
    const files = el('details', 'propbody');
    files.append(el('summary', '', 'Paths'), el('pre', 'code', (p.paths || []).join('\n')));
    card.append(files);
    const note = state.cardNotes.get(p.id) || {};
    if (d && st === 'accepted') {
      const ok = el('div', 'small');
      ok.append(document.createTextNode('Committed: '), el('code', '', d.hash || ''));
      card.append(ok);
    } else if (d && d.reason) {
      card.append(el('div', 'small muted', `${st === 'rejected' ? 'Reason' : 'Note'}: ${d.reason}`));
    }
    const err = el('div', 'err small', note.error || '');
    if (note.error) card.append(err);
    if (st !== 'pending' || running) return card;
    const actions = proposalActions(p, card, err);
    const editBox = el('div', 'mact');
    const text = el('textarea', 'preason');
    text.rows = 3;
    text.value = p.message || '';
    text.setAttribute('aria-label', 'Commit message');
    const save = button('Save message', 'b sm p', () => runBusy(save, () => act('Edit', async () => {
      try {
        const out = await post(`/api/proposals/${encodeURIComponent(p.id)}/edit`, { session: state.current, message: text.value });
        showView(out.view);
      } catch (x) {
        state.cardNotes.set(p.id, { error: `Edit: ${x.message}` });
        await loadSession();
      }
    })));
    const cancel = button('Cancel', 'b sm', () => { editBox.hidden = true; actions.hidden = false; });
    editBox.append(text, save, cancel);
    editBox.hidden = true;
    const edit = button('Edit message', 'b sm', () => { actions.hidden = true; editBox.hidden = false; text.focus(); });
    actions.firstChild.append(edit);
    card.append(actions, editBox);
    return card;
  }

  /* change-a4efecdd (FR-05): the head of the proposals that are no document: their kind and target */
  function proposalTitle(p) {
    const f = p.fields || {};
    if (p.kind === 'task') return `Task register entry: ${f.item || ''}`;
    if (p.kind === 'dispositions') return `Audit dispositions: ${f.report || ''}`;
    if (p.kind === 'audit-index') {
      return `Audit index: ${f.target || ''} · auditor: ${f.model || 'default (reviewer model)'}`;
    }
    return null;
  }

  function proposalCard(e, running) {
    const p = e.proposal || {};
    if (p.kind === 'commit') return commitCard(e, running);  // change-4ada53af (FR-05)
    const d = e.decision || null;
    const st = p.state || 'pending';
    const card = el('div', `msg prop ${st}`);
    if (p.id) card.dataset.proposal = p.id;  // change-94f50b11 (FR-04): focus and keep in view
    const head = el('div', 'prophead');
    const title = proposalTitle(p);
    head.append(el('strong', '', title || `Proposal: ${p.op === 'group' ? 'revise' : 'create'} ${p.doc || ''}`),
      stateChip(st));
    const groups = p.groups || {};
    const groupName = p.op === 'group' ? Object.keys(groups)[0] : null;
    const meta = el('div', 'small muted');
    meta.textContent = title ? p.id || '' : `${p.uuid ? `Work item ${p.uuid}` : 'new work item'}${groupName ? ` · group ${groupName}` : ''} · ${p.id || ''}`;
    card.append(head, meta);
    if (p.summary) card.append(el('div', 'mtext', p.summary));
    const content = {};
    if (p.fields && Object.keys(p.fields).length) content.fields = p.fields;
    for (const [k, v] of Object.entries(groups)) content[k] = v;
    const det = el('details', 'propbody');
    det.append(el('summary', '', 'Proposed fields and groups'), el('pre', 'code', yamlLines(content, 0, []).join('\n') || '(none)'));
    card.append(det);
    const note = state.cardNotes.get(p.id) || {};
    if (d && st === 'accepted') {
      const ok = el('div', 'small');
      ok.append(document.createTextNode('Written: '), el('code', '', d.path || ''));
      card.append(ok);
      if (note.reset) card.append(el('div', 'alert notice small', `Status reset: ${note.reset.field} ${note.reset.from} → ${note.reset.to}; the approval of this stage is stale.`));
    } else if (d && d.reason) {
      card.append(el('div', 'small muted', `${st === 'rejected' ? 'Reason' : 'Note'}: ${d.reason}`));
    }
    for (const w of (d && d.warnings) || []) card.append(el('div', 'alert info small', w));
    const err = el('div', 'err small', note.error || '');
    if (note.error) card.append(err);
    if (st === 'pending' && !running) card.append(proposalActions(p, card, err));
    if (st === 'pending' && isDocument(p) && open) {  // change-3a3db5d6 (FR-05)
      const show = el('div', 'mact');
      show.append(button('Show in Documents', 'b sm', () => showDocument(p, true)));
      card.append(show);
    }
    return card;
  }

  function proposalActions(p, card, err) {
    const accept = busyButton('Accept', 'b sm p', () => act('Accept', async () => {  // change-94f50b11 (FR-01)
      state.cardNotes.delete(p.id);
      try {
        const out = await post(`/api/proposals/${encodeURIComponent(p.id)}/accept`, { session: state.current });
        if (out.status_reset) state.cardNotes.set(p.id, { reset: out.status_reset });
        if (out.hash && p.review) state.reviewNotes.delete(p.review);  // change-4ada53af (FR-06)
        showView(out.view);
      } catch (e) {
        state.cardNotes.set(p.id, { error: e.message });
        await loadSession();
      }
      keepInView('proposal', p.id);  // change-94f50b11 (FR-04)
    }));
    const reject = button('Reject', 'b sm', () => {
      row.hidden = true;
      ask.hidden = false;
      reason.focus();
    });
    const row = actionRow(accept, reject);
    const reason = el('input', 'preason');
    reason.type = 'text';
    reason.placeholder = 'Reason for the planner';
    reason.setAttribute('aria-label', 'Rejection reason');
    const sendReject = button('Send rejection', 'b sm p', () => {
      if (!reason.value.trim()) { err.textContent = 'Give a reason.'; card.append(err); reason.focus(); return; }
      const body = { session: state.current, reason: reason.value.trim() };
      if (modelKey()) body.model = modelKey();
      if (profileSel.value) body.profile = profileSel.value;
      runBusy(sendReject, () => act('Reject', async () => {  // change-94f50b11 (FR-01)
        await post(`/api/proposals/${encodeURIComponent(p.id)}/reject`, body);
        await loadSession();
        keepInView('proposal', p.id);  // change-94f50b11 (FR-04)
      }));
    });
    if (state.unavailable) {  // change-9796bd57 (FR-09): it would fail with the unavailable model
      sendReject.disabled = true;
      sendReject.title = `The session's model is unavailable: ${state.unavailable.reason}`;
    }
    const cancel = button('Cancel', 'b sm', () => { ask.hidden = true; row.hidden = false; });
    reason.addEventListener('keydown', ev => {
      // change-9796bd57 (FR-09): nothing while Send rejection is disabled
      if (ev.key === 'Enter' && !ev.isComposing) { ev.preventDefault(); if (!sendReject.disabled) sendReject.click(); }
    });
    const ask = el('div', 'mact rejrow');
    ask.append(reason, sendReject, cancel);
    ask.hidden = true;
    const box = el('div');
    box.append(row, ask);
    return box;
  }

  /* change-6e97d1c0 (FR-06): review cards */
  const UNCOMMITTED_NOTICE = 'Uncommitted documents: the approval records them as they are now. Commit them afterwards; the change document’s status change, if any, is also left to commit.';

  function docPath(path) {
    if (!open) return el('code', 'small', path);
    const b = el('button', 'link');
    b.type = 'button';
    b.append(el('code', 'small', path));
    b.dataset.tip = 'chat.doc-link';  // change-3a3db5d6 (FR-07)
    b.addEventListener('click', () => open('docs', { path }));
    return b;
  }

  function reviewCard(e, running) {
    const r = e.review || {};
    const a = e.assessment || null;
    const ap = e.approval || null;
    const st = r.state || 'open';
    const card = el('div', `msg prop review ${st}`);
    if (r.id) card.dataset.review = r.id;  // change-94f50b11 (FR-04): focus and keep in view
    const head = el('div', 'prophead');
    head.append(el('strong', '', `Review: ${r.stage || ''} of ${r.uuid || ''}`), stateChip(st));
    card.append(head, el('div', 'small muted', r.id || ''));

    const docs = r.documents || [];
    if (docs.length) {
      const list = el('div', 'rdocs');
      for (const d of docs) {
        const line = el('div', 'row');
        line.append(docPath(d.path), commitChip(d.committed));
        list.append(line);
      }
      card.append(list);
      if (docs.some(d => !d.committed)) card.append(el('div', 'alert notice small', UNCOMMITTED_NOTICE));
    } else card.append(el('div', 'small muted', 'No documents: this stage records no document hashes.'));
    if (r.engine) {
      const rc = r.engine.rc !== null && r.engine.rc !== undefined ? ` · rc ${r.engine.rc}` : '';
      card.append(el('div', 'small', `Engine: ${r.engine.status || 'unknown'}${rc}`));
      const tests = state.testLines.get(r.uuid);  // change-250201d5 (FR-01): every review state
      if (tests) card.append(el('div', 'small', tests));
    }

    const findings = r.findings || [];
    if (findings.length) {
      const det = el('details', 'propbody');
      det.open = true;
      det.append(el('summary', '', `Linter findings (${findings.length})`), el('pre', 'code', findings.join('\n')));
      card.append(det);
    } else card.append(el('div', 'small muted', 'No linter findings'));

    const verdict = el('div', 'rassess');
    if (a) {
      verdict.append(el('div', 'lbl', `Planner’s assessment: ${a.recommendation}`));
      const t = el('div', 'mtext');
      t.append(renderText(a.assessment || ''));
      verdict.append(t);
    } else verdict.append(el('div', 'small muted', r.planner === false ? 'No planner model configured' : 'Waiting for the planner’s assessment'));
    card.append(verdict);

    if (ap) {
      if (ap.state === 'approved') {
        card.append(el('pre', 'code', ap.message || 'approved'));
        if (ap.status_set) card.append(el('div', 'small', `Status set: ${ap.status_set.field} = ${ap.status_set.value} in ${ap.status_set.path}`));
      } else {
        // change-81d5b289 (FR-08): the undo is named only when a status write was undone
        const failed = ap.status_undone ? 'The approval failed; the status change was undone.' : 'The approval failed.';
        card.append(el('div', 'err small', failed), el('pre', 'code', ap.message || ''));
      }
    }
    if (st === 'superseded') {  // change-81d5b289 (FR-09): no Approve; a new review is opened on Work items
      const reason = (e.superseded && e.superseded.reason) || 'the reviewed content changed';
      card.append(el('div', 'alert notice small', `Superseded: ${reason}. Use Review and approve on Work items to open a new review.`));
    }
    const note = state.reviewNotes.get(r.id) || {};
    if (note.error) card.append(el('div', 'err small', note.error));
    if (st === 'open' && !running) {
      // change-94f50b11 (FR-01): disabled and 'Approve…' at once; a second click is ignored
      const approve = busyButton('Approve', 'b sm p', () => act('Approve', async () => {
        try {
          const out = await post('/api/approvals', { uuid: r.uuid, stage: r.stage, session: state.current, review: r.id });
          state.reviewNotes.delete(r.id);
          showView(out.view);
        } catch (err) {
          state.reviewNotes.set(r.id, { error: `Approve: ${err.message}` });
          await loadSession();
        }
        keepInView('review', r.id);  // change-94f50b11 (FR-04)
      }));
      const row = actionRow(approve);
      // change-4ada53af (FR-06): commit the uncommitted stage documents first
      if (docs.some(d => !d.committed)) {
        if (r.planner === false || state.unavailable) {
          const msg = el('input', 'preason');
          msg.type = 'text';
          msg.value = `docs(${r.uuid}): ${r.stage} documents`;
          msg.setAttribute('aria-label', 'Commit message');
          const both = busyButton('Commit and approve', 'b sm', () => act('Commit and approve', async () => {
            try {
              const out = await post('/api/approvals', { uuid: r.uuid, stage: r.stage, session: state.current,
                review: r.id, commit_message: msg.value });
              state.reviewNotes.delete(r.id);
              showView(out.view);
            } catch (err) {
              state.reviewNotes.set(r.id, { error: `Commit and approve: ${err.message}` });
              await loadSession();
            }
            keepInView('review', r.id);
          }));
          row.append(msg, both);
        } else {
          const first = busyButton('Commit documents, then approve', 'b sm', () => act('Commit documents', async () => {
            const body = { session: state.current, review: r.id };
            if (modelKey()) body.model = modelKey();
            if (profileSel.value) body.profile = profileSel.value;
            try {
              await post('/api/reviews/commit-first', body);
              state.reviewNotes.delete(r.id);
            } catch (err) {
              state.reviewNotes.set(r.id, { error: `Commit documents: ${err.message}` });
            }
            await loadSession();
          }));
          row.append(first);
        }
      }
      card.append(row);
    }
    return card;
  }

  /* change-3a3db5d6 (FR-01): the project summary the GUI computed */
  function summaryCard(e) {
    const card = el('div', 'msg summary');
    const head = el('div', 'prophead');
    head.append(el('strong', '', 'Project summary'), el('span', 'muted small', String(e.time || '').slice(0, 16).replace('T', ' ')));
    card.append(head, el('pre', 'sumtext', e.text || ''), actionRow(copyAction(e.text || '')));
    return card;
  }

  function actionRow(...buttons) {
    const row = el('div', 'mact');
    row.append(...buttons);
    return row;
  }

  /* change-dc05ba17 (FR-04): archived, as running, draws no card actions and, of the message
     actions, only Copy */
  function renderEvents(events, running) {
    const archived = isArchived();
    const results = new Map();
    for (const e of events) if (e.type === 'message' && e.role === 'tool') results.set(e.tool_call_id, e.content || '');
    const nodes = [];
    // change-fba779c0 (FR-07): reply groups of the shown events
    const shown = [];     // {e, node}
    for (const e of events) {
      if (e.type === 'proposal') {   // change-22173e83, change-dc05ba17
        nodes.push(proposalCard(e, running || archived));
        const p = e.proposal || {};  // change-3a3db5d6 (FR-05)
        if (state.hints.has(p.id) && (p.state || 'pending') === 'pending') {
          nodes.push(el('div', 'small muted prophint', 'New proposal: use Show in Documents.'));
        }
        continue;
      }
      if (e.type === 'review') { nodes.push(reviewCard(e, running || archived)); continue; }  // change-6e97d1c0, change-dc05ba17
      if (e.type === 'summary') { nodes.push(summaryCard(e)); continue; }  // change-3a3db5d6 (FR-01)
      if (e.type === 'error') {
        const n = el('div', 'alert notice small');
        n.append(el('div', '', e.text));
        nodes.push(n);
        shown.push({ e, node: n });
        continue;
      }
      if (e.type !== 'message' || e.role === 'tool') continue;
      const box = el('div', e.role === 'user' ? 'msg user' : 'msg');
      if (isReviewRequest(e)) box.append(el('div', 'small', 'Review request'));  // change-81d5b289 (FR-07 (c))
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
        if (!archived) buttons.push(deleteAction(target.e, false));  // change-dc05ba17 (FR-04)
        if (last && !archived) buttons.push(regenerateAction());
        if (buttons.length) target.node.append(actionRow(...buttons));
        group = [];
      };
      shown.forEach((x, i) => {
        if (isUser(x.e)) {
          closeGroup(false);
          // change-81d5b289 (FR-07 (c)): the review request cannot be edited or deleted; Copy stays
          if (archived && !isReviewRequest(x.e)) return;  // change-dc05ba17 (FR-04): no Edit, Delete or Regenerate
          const buttons = isReviewRequest(x.e) ? [copyAction(x.e.content || '')] : [editAction(x.e), deleteAction(x.e, true)];
          if (i === lastUser && i === shown.length - 1 && !archived) buttons.push(regenerateAction());
          x.node.append(actionRow(...buttons));
        } else group.push(x);
      });
      closeGroup(lastUser >= 0);
    }
    if (!nodes.length) nodes.push(el('p', 'muted small', 'No messages yet. The planner’s tools are read-only.'));
    msgs.replaceChildren(...nodes);
  }

  function scrollEnd() { msgs.scrollTop = msgs.scrollHeight; }

  /* change-94f50b11 (FR-04): the message list is scrolled to its end (within END_SLACK px) */
  function atEnd() { return msgs.scrollHeight - msgs.scrollTop - msgs.clientHeight <= END_SLACK; }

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
        // change-94f50b11 (FR-04): the streaming reply follows the end only when the view was there
        p.frame = requestAnimationFrame(() => {
          p.frame = 0;
          const end = atEnd();
          p.textEl.replaceChildren(renderText(p.text));
          if (end) scrollEnd();
        });
      }
    } else if (data.kind === 'reasoning') {
      if (!p.think) { p.think = thinkElement(''); p.box.prepend(p.think.d); }
      p.think.pre.textContent += data.text || '';
    } else if (data.kind === 'tool_call' && data.tool_call) {
      const end = atEnd();  // change-94f50b11 (FR-04)
      p.tools.append(toolElement(data.tool_call, undefined).d);
      if (end) scrollEnd();
    }
  }

  function onMessage(data) {
    if (!data) return;
    if (data.session === state.current) {
      if (state.pending && state.pending.frame) cancelAnimationFrame(state.pending.frame);
      state.pending = null;
      state.replying = true;  // change-3a3db5d6 (FR-05): also when no view was loaded while it ran
      loadSession();
      settings.configChanged();  // change-fede76db (FR-01): the open session's context use
    }
    loadList();
  }

  /* --- session view --- */
  /* change-94f50b11 (FR-02): what a render shows, as JSON text */
  function drawKey() {
    return JSON.stringify({ view: state.view, models: state.models, profiles: state.profiles,
      cardNotes: [...state.cardNotes], reviewNotes: [...state.reviewNotes],
      testLines: [...state.testLines], hints: [...state.hints] });  // change-250201d5 (FR-01)
  }

  /* change-94f50b11 (FR-02): render only changed data, and not while the operator interacts */
  function requestDraw() {
    if (!state.view) return;
    if (interacting()) { afterInteraction(requestDraw); return; }
    const key = drawKey();
    if (key === state.drawn) return;
    state.drawn = key;
    renderView();
  }

  function renderView() {
    const v = state.view;
    const end = atEnd();  // change-94f50b11 (FR-04): before the redraw
    const top = msgs.scrollTop;
    title.textContent = v.session.title;
    if (v.status) {
      const na = v.status.next_action || {};
      status.textContent = `· stage ${v.status.current_stage || 'complete'} · next: ${na.who ? na.who + ': ' : ''}${na.what || ''}`;
    } else status.textContent = '';
    renderHeadActions(v);  // change-d94195f2 (FR-05)
    // change-9796bd57 (FR-09): the pickers first, so state.unavailable is current for the actions
    renderPickers();
    renderEvents(v.events, Boolean(v.reply));
    // a reply still running: keep the element the deltas already fill, else start one
    if (v.reply && state.pending && state.pending.reply === v.reply) msgs.append(state.pending.box);
    else if (v.reply) { state.pending = null; pendingFor(v.reply); }
    else state.pending = null;
    // change-9796bd57 (FR-10): a picker error outdated once the session's reply has ended
    if (state.modelError && state.modelError === v.session.id && !v.reply) {
      if (composerErr.textContent.startsWith('Model: ')) composerErr.textContent = '';
      state.modelError = null;
    }
    syncSend();  // change-94f50b11 (FR-07 (b)): also disabled for an unavailable model
    renderNotices();
    // change-94f50b11 (FR-04): a focus card to the centre; the end only at the end, after a send or first
    const focus = state.focus;
    const card = focus ? cardOf(focus.review ? 'review' : 'proposal', focus.review || focus.proposal) : null;
    if (card) card.scrollIntoView({ block: 'center' });
    else if (end || state.sent || state.fresh) scrollEnd();
    else msgs.scrollTop = top;
    state.focus = null;
    state.fresh = false;
    state.sent = false;
  }

  /* change-a4efecdd (FR-05): resolves to the error when the session could not be loaded, else to null */
  async function loadSession() {
    const id = state.current;
    try {
      const v = await get(`/api/chat/sessions/${encodeURIComponent(id)}`);
      if (id !== state.current) return null;
      state.view = v;
      noteProposals(v);  // change-3a3db5d6 (FR-05)
    } catch (err) {
      // change-3da86f31 (FR-05): the session shown was rendered to the trace; as after Delete permanently
      if (id === state.current && id !== 'project' && state.view && state.view.session.id === id
          && err.message === `session ${id}: not found`) {
        openSession('project');
        return null;
      }
      state.drawn = null;  // change-94f50b11 (FR-02): the next view is drawn
      msgs.replaceChildren(el('p', 'err', `Session ${id} could not be loaded: ${err.message}`));
      return err;
    }
    requestDraw();  // change-94f50b11 (FR-02)
    refreshContext();
    loadTestLines(id, state.view.events);  // change-250201d5 (FR-01)
    return null;
  }

  /* change-250201d5 (FR-01): the latest test run of the item of each review of a stage without
     evidence (review.engine set); one request per distinct valid uuid of this load */
  function loadTestLines(id, events) {
    const uuids = new Set();
    for (const e of events || []) {
      const r = e.type === 'review' ? e.review || {} : {};
      if (r.engine && typeof r.uuid === 'string' && UUID_RE.test(r.uuid)) uuids.add(r.uuid);
    }
    for (const uuid of uuids) {
      const seq = ++state.testSeqLast;  // change-a4efecdd (FR-05): an older answer does not replace a newer line
      state.testSeq.set(uuid, seq);
      get(`/api/items/activity?uuid=${encodeURIComponent(uuid)}`)
        .then(body => (body && typeof body.test_line === 'string' ? body.test_line : 'Tests: not available (no test line)'),
          err => `Tests: not available (${err.message})`)
        .then(line => {
          if (id !== state.current || seq !== state.testSeq.get(uuid)) return;
          state.testLines.set(uuid, line);
          requestDraw();
        });
    }
  }

  function openSession(id, focus) {
    state.current = id;
    state.pending = null;
    state.drawn = null;  // change-94f50b11 (FR-02, FR-04): the first render of the session
    state.fresh = true;
    state.focus = focus || null;
    composerErr.textContent = '';
    state.modelError = null;  // change-9796bd57 (FR-10)
    state.replying = false;  // change-3a3db5d6 (FR-05): the first view of a session opens nothing
    state.known = null;
    state.testLines = new Map();  // change-250201d5 (FR-01): the lines of this session's loads
    renderList();
    return loadSession().then(err => { settings.refresh(); return err; });  // change-a4efecdd (FR-05)
  }

  /* change-b6ea5352 (FR-08): the Planner session control of Work items;
     change-94f50b11 (FR-04): focus {review: r-id} or {proposal: p-id} centres that card */
  async function openItem(uuid, focus) {
    // change-4ada53af (FR-03, FR-05): uuid null opens the Project session; focus {send} sends a message
    const send = focus && typeof focus.send === 'string' ? focus.send : null;
    if (typeof uuid === 'string' && SESSION_RE.test(uuid)) return openExisting(uuid, focus, send);  // change-250201d5 (FR-03)
    if (uuid === 'new') return openNew(send);  // change-9d647a8e (FR-08): api.openSession('new', focus)
    const body = uuid ? await post('/api/chat/sessions', { kind: 'item', uuid }) : { session: { id: 'project' } };
    if (show) show();
    await loadList();
    if (send) {
      openSession(body.session.id);
      await sendText(body.session.id, send);
      return body.session;
    }
    openSession(body.session.id, focus);
    return body.session;
  }

  /* change-250201d5 (FR-03): an existing session by its id; focus {send} sends text in it.
     Resolves to the session's list entry ({id, title, ...}), or {id} when it is not listed.
     change-a4efecdd (FR-05): rejects with the server's text, which the chat region shows too, for an
     id that is neither listed nor loadable; nothing is sent then. */
  async function openExisting(id, focus, send) {
    if (show) show();
    await loadList();
    const entry = state.sessions.find(s => s.id === id);
    const failed = await openSession(id, send ? null : focus);
    if (failed && !entry) throw failed;
    if (send) await sendText(id, send);
    return entry || { id };
  }

  /* change-9d647a8e (FR-08): the New session path for api.openSession('new', {send}) */
  async function openNew(send) {
    const body = await post('/api/chat/sessions', { kind: 'new' });
    if (show) show();
    await loadList();
    openSession(body.session.id);
    if (send) await sendText(body.session.id, send);
    return body.session;
  }

  /* change-4ada53af (FR-03, FR-05): an operator message sent by a screen; errors reach the caller */
  async function sendText(id, text) {
    await post(`/api/chat/sessions/${encodeURIComponent(id)}/messages`, { content: text });
    state.sent = true;
    if (state.current === id) await loadSession();
    loadList();
  }

  /* --- composer --- */
  function showComposerError(text) { composerErr.textContent = text; }

  /* change-94f50b11 (FR-01): Send runs through runBusy; Send stays disabled while the reply runs;
     change-347c1afe (FR-01): syncSend once runBusy has marked Send busy (the picker is disabled for
     the send) and again when it ends */
  function sendClicked() {
    if (!input.value.trim() || send.disabled) return;
    const done = runBusy(send, sendMessage);
    syncSend();
    done.then(syncSend);
  }

  async function sendMessage() {
    const content = input.value;
    const body = { content };
    if (modelKey()) body.model = modelKey();
    if (profileSel.value) body.profile = profileSel.value;
    composerErr.textContent = '';
    state.modelError = null;  // change-9796bd57 (FR-10)
    try {
      await post(`/api/chat/sessions/${encodeURIComponent(state.current)}/messages`, body);
      input.value = '';
      state.sent = true;  // change-94f50b11 (FR-04): the next render scrolls to the end
      await loadSession();
      loadList();
    } catch (err) {
      showComposerError(err.message);
    }
  }

  input.addEventListener('keydown', e => {
    // Enter sends; Shift+Enter keeps the default (a line break); not while composing text (IME)
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      sendClicked();
    }
  });

  /* --- live updates --- */
  on('chat.delta', onDelta);
  on('chat.message', onMessage);
  on('state', data => {
    const areas = (data && data.areas) || [];
    if (areas.includes('chat')) {
      // change-94f50b11 (FR-05): the open session too (not while a reply streams), drawn under FR-02
      clearTimeout(state.stateTimer);
      state.stateTimer = setTimeout(() => {
        loadList();
        if (!state.pending) loadSession();
      }, STATE_DEBOUNCE);
    }
    if (areas.includes('config')) settings.configChanged();  // change-b5ecda1f (FR-06)
    if (areas.includes('engine') && !areas.includes('config')) settings.configChanged();  // change-fede76db (FR-01)
    // change-22173e83: also a session linked to a work item whose status was not known yet
    if (areas.includes('workspace') && state.view && (state.view.status || state.view.session.uuid) && !state.pending) loadSession();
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
  return { openItem };  // change-b6ea5352 (FR-08); change-94f50b11 (FR-04): openItem(uuid, focus)
}
