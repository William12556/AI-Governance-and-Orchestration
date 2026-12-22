/*
  AI-G&O web GUI chat settings drawer (design-7d400678 §8.0; requirements
  FR-03-07 to FR-03-10, FR-03-12; change-b6ea5352, FR-07).

  createSettings(ctx) builds the drawer inside the chat region's body and
  returns {open, close, toggle}. Three tabs:

  Profile  the profiles of the picker: System Default and the planner profile
           read-only (disabled fields); project profiles with name, prompt and
           the sampling fields the session's provider accepts (empty means
           unset), Add, Rename, Delete (confirmed) and Save; Custom Parameters
           stored for the session. Save is enabled only with an unsaved edit.
  Model    change-b5ecda1f (FR-06, FR-07): three sections, Planner (this
           session), Worker (engine) and Reviewer (engine). Planner: the chat
           picker's model and 'Use as default for new sessions' (POST
           /api/chat/planner-default). Worker and Reviewer: the role's model
           from GET /api/chat/roles, a picker of the usable listed models and
           Save (POST /api/chat/roles), disabled with a note while an engine
           run is in progress. Each section: provider, kind, endpoint, key
           source, model, context window and its source, context use, engine
           roles; for oMLX the load state with Load or Unload; the context
           window fallback with Save and Clear (POST /api/chat/context-window);
           the provider's state with the time of its check and Refresh. A
           state event of area config re-renders an open Model tab
           (configChanged).
           change-fede76db (FR-01, FR-02): chat.js also calls configChanged
           for a state event of area engine and for a reply of the open
           session; Load is disabled while the load state is unknown.
           change-e7d4d183 (FR-02; audit-fede76db F-01, O-01): Load and Unload
           run through runBusy, so a redraw waits for the action; a failed
           action's message is kept in view.loadErrors[<model key>], the tab
           is redrawn, and later draws show it until a new Load or Unload of
           that model.
  Chat     the tools offered to the planner and the session's tool round limit.

  ctx: {get, post, host, session(), modelKey(), currentProfile(), profiles(),
  changed(what)}; changed('profiles' | 'session') refreshes the chat's pickers
  and context indicator. Closed by its close button or Escape. Text is set
  with textContent; no inline script or style; no external library (CSP).
  change-3a3db5d6 (FR-07): the tips come from the help catalogue (app.js), by
  the ids chat.<label slug> or a data-tip.
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, afterInteraction } from '/static/busy.js';  // change-b5ecda1f (FR-06)

const CUSTOM = 'Custom Parameters';
// change-b5ecda1f (FR-06): the Model tab's sections
const SECTIONS = [['planner', 'Planner (this session)'], ['worker', 'Worker (engine)'], ['reviewer', 'Reviewer (engine)']];
const FIELDS = {  // sampling inputs: min, max, step (change-b6ea5352, FR-01 ranges); tip: change-3a3db5d6 (FR-07)
  temperature: { min: 0, max: 2, step: 0.01, tip: 'chat.temperature' },
  top_p: { min: 0, max: 1, step: 0.01, tip: 'chat.top-p' },
  presence_penalty: { min: -2, max: 2, step: 0.01, tip: 'chat.presence-penalty' },
  frequency_penalty: { min: -2, max: 2, step: 0.01, tip: 'chat.frequency-penalty' },
  max_tokens: { min: 1, max: 1000000, step: 1, tip: 'chat.max-tokens' },
};
const ALL_FIELDS = Object.keys(FIELDS);
const ROUNDS_MAX = 32;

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

function field(label, control) {
  const wrap = el('label', 'cfield');
  wrap.append(el('span', 'lbl', label), control);
  return wrap;
}

function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

export function createSettings(ctx) {
  const { get, post, host } = ctx;
  const drawer = el('div', 'cdrawer');
  drawer.hidden = true;
  drawer.setAttribute('role', 'dialog');
  drawer.setAttribute('aria-label', 'Chat settings');
  const tabs = el('div', 'seg sm');
  tabs.setAttribute('role', 'tablist');
  const closeBtn = button('Close', 'b sm', () => close());
  const head = el('div', 'cdhead');
  head.append(el('strong', '', 'Settings'), tabs, closeBtn);
  const body = el('div', 'cdbody');
  drawer.append(head, body);
  host.append(drawer);

  const view = { tab: 'profile', selected: null, busy: false, seq: 0, loadErrors: {} };  // loadErrors: change-e7d4d183 FR-02
  const TABS = [['profile', 'Profile'], ['model', 'Model'], ['chat', 'Chat']];
  const TAB_TIPS = { profile: 'chat.tab-profile', model: 'chat.tab-model', chat: 'chat.tab-chat' };  // change-3a3db5d6 (FR-07)
  const tabButtons = TABS.map(([id, label]) => {
    const b = button(label, '', () => { view.tab = id; render(); });
    b.setAttribute('role', 'tab');
    b.dataset.tab = id;
    b.dataset.tip = TAB_TIPS[id];  // 'Profile' and 'Model' are labels of the composer too
    return b;
  });
  tabs.append(...tabButtons);

  function session() { return ctx.session(); }

  function accepted() {
    const listing = ctx.profiles() || {};
    const key = ctx.modelKey();
    const provider = key ? key.split('/')[0] : null;
    const map = listing.accepted || {};
    return provider && map[provider] ? map[provider] : ALL_FIELDS;
  }

  /* ---------- sampling inputs ---------- */
  function samplingInputs(stored, disabled, onInput) {
    const shown = accepted();
    const inputs = {};
    const grid = el('div', 'cgrid');
    for (const key of shown) {
      const spec = FIELDS[key];
      if (!spec) continue;
      const input = el('input');
      input.type = 'number';
      input.min = String(spec.min);
      input.max = String(spec.max);
      input.step = String(spec.step);
      input.disabled = disabled;
      input.value = stored && stored[key] != null ? String(stored[key]) : '';
      input.placeholder = 'unset';
      input.dataset.tip = spec.tip;
      input.addEventListener('input', onInput);
      inputs[key] = input;
      grid.append(field(key, input));
    }
    if (!shown.length) grid.append(el('span', 'muted small', 'This provider takes no sampling values.'));
    return { grid, inputs };
  }

  function samplingValue(stored, inputs) {
    // the fields not shown keep their stored values (FR-02)
    const out = {};
    for (const [k, v] of Object.entries(stored || {})) if (!(k in inputs)) out[k] = v;
    for (const [k, input] of Object.entries(inputs)) {
      if (input.value.trim() === '') continue;
      const n = Number(input.value);
      out[k] = Number.isFinite(n) ? n : input.value;
    }
    return out;
  }

  function normal(sampling) {
    const out = {};
    for (const k of Object.keys(sampling || {}).sort()) if (sampling[k] != null) out[k] = sampling[k];
    return out;
  }

  /* ---------- Profile tab ---------- */
  function profileTab() {
    const listing = ctx.profiles() || { profiles: [] };
    const entries = [...listing.profiles, { name: CUSTOM, kind: 'custom', read_only: false }];
    if (!entries.some(p => p.name === view.selected)) view.selected = ctx.currentProfile() || entries[0].name;
    const out = el('div');
    const err = el('div', 'err small');

    const pick = el('select');
    pick.setAttribute('aria-label', 'Profile to edit');
    pick.replaceChildren(...entries.map(p => {
      const o = el('option', '', p.read_only ? `${p.name} (read-only)` : p.name);
      o.value = p.name;
      return o;
    }));
    pick.value = view.selected;
    pick.addEventListener('change', () => { view.selected = pick.value; render(); });

    const addName = el('input');
    addName.type = 'text';
    addName.maxLength = 60;
    addName.placeholder = 'New profile name';
    addName.setAttribute('aria-label', 'New profile name');
    const addBtn = button('Add', 'b sm', async () => {
      const ok = await act(() => post('/api/chat/profiles', { action: 'add', name: addName.value, prompt: null, sampling: {} }), err);
      if (ok) { view.selected = addName.value; await ctx.changed('profiles'); render(); }
    });
    addBtn.disabled = true;
    addName.addEventListener('input', () => { addBtn.disabled = !addName.value.trim(); });
    const top = el('div', 'row');
    top.append(pick, addName, addBtn);
    out.append(top);

    const profile = entries.find(p => p.name === view.selected);
    const isCustom = profile.kind === 'custom';
    const stored = isCustom ? ((session() && session().custom) || { prompt: null, sampling: {} }) : profile;
    const readOnly = Boolean(profile.read_only);

    const name = el('input');
    name.type = 'text';
    name.maxLength = 60;
    name.value = profile.name;
    name.disabled = readOnly || isCustom;
    name.setAttribute('aria-label', 'Profile name');
    const prompt = el('textarea', 'cprompt');
    prompt.rows = 6;
    prompt.value = stored.prompt || '';
    prompt.disabled = readOnly;
    prompt.placeholder = 'No system prompt';
    prompt.setAttribute('aria-label', 'System prompt');

    const save = button('Save', 'b sm p', async () => {
      const value = { prompt: prompt.value === '' ? null : prompt.value, sampling: samplingValue(stored.sampling, s.inputs) };
      const ok = isCustom
        ? await act(() => post(`/api/chat/sessions/${encodeURIComponent(ctx.sessionId())}/settings`, { custom: value }), err)
        : await act(() => post('/api/chat/profiles', { action: 'save', name: profile.name, ...value }), err);
      if (ok) { await ctx.changed(isCustom ? 'session' : 'profiles'); render(); }
    });
    const rename = button('Rename', 'b sm', async () => {
      const ok = await act(() => post('/api/chat/profiles', { action: 'rename', name: profile.name, new_name: name.value }), err);
      if (ok) { view.selected = name.value; await ctx.changed('profiles'); render(); }
    });
    const del = button('Delete', 'b sm', async () => {
      if (!window.confirm(`Delete the profile "${profile.name}"? Sessions using it return to the default profile.`)) return;
      const ok = await act(() => post('/api/chat/profiles', { action: 'delete', name: profile.name }), err);
      if (ok) { view.selected = null; await ctx.changed('profiles'); render(); }
    });

    // change-3a3db5d6 (FR-07): labels that other controls of the chat region have too
    save.dataset.tip = 'chat.save-profile';
    del.dataset.tip = 'chat.delete-profile';

    function dirty() {
      // Save only when a field differs from the stored value (FR-07)
      const value = { prompt: prompt.value === '' ? null : prompt.value, sampling: normal(samplingValue(stored.sampling, s.inputs)) };
      save.disabled = view.busy || readOnly || same(value, { prompt: stored.prompt ?? null, sampling: normal(stored.sampling) });
      rename.disabled = view.busy || !name.value.trim() || name.value === profile.name;
    }
    const s = samplingInputs(stored.sampling, readOnly, dirty);
    prompt.addEventListener('input', dirty);
    name.addEventListener('input', dirty);

    const form = el('div', 'cform');
    if (!isCustom) form.append(field('Name', name));
    form.append(field('System prompt', prompt), el('div', 'lbl', 'Sampling (empty: unset)'), s.grid);
    const actions = el('div', 'row');
    if (readOnly) actions.append(el('span', 'muted small', profile.kind === 'planner'
      ? 'The governance model’s planner profile is read-only.' : 'System Default sends no system prompt and no sampling values.'));
    else if (isCustom) actions.append(save, el('span', 'muted small', 'Stored for this session only.'));
    else actions.append(save, rename, del);
    form.append(actions, err);
    out.append(form);
    dirty();
    return out;
  }

  async function act(fn, errEl) {
    view.busy = true;
    errEl.textContent = '';
    try {
      await fn();
      return true;
    } catch (e) {
      errEl.textContent = e.message;
      return false;
    } finally {
      view.busy = false;
    }
  }

  /* ---------- Model tab (change-b5ecda1f, FR-06, FR-07) ---------- */
  function modelTab() {
    const out = el('div');
    const mine = ++view.seq;
    const live = () => mine === view.seq && view.tab === 'model' && !drawer.hidden;
    const hosts = {};
    for (const [id, title] of SECTIONS) {
      const sec = el('section', 'csec');
      sec.dataset.section = id;
      const content = el('div');
      content.append(el('div', 'muted small', 'Loading…'));
      sec.append(el('h4', '', title), content);
      out.append(sec);
      hosts[id] = content;
    }
    Promise.allSettled([get('/api/chat/roles'), get('/api/chat/models')]).then(([r, m]) => {
      if (!live()) return;
      const roles = r.status === 'fulfilled' ? r.value : null;
      const rolesError = r.status === 'rejected' ? r.reason.message : null;
      const listing = m.status === 'fulfilled' ? m.value : { providers: [] };
      const listError = m.status === 'rejected' ? `Models could not be loaded: ${m.reason.message}` : null;
      plannerSection(hosts.planner, roles, listing, listError, live);
      for (const role of ['worker', 'reviewer']) roleSection(hosts[role], role, roles, rolesError, listing, listError, live);
    });
    return out;
  }

  /* change-b5ecda1f (FR-06): Planner, the session's model (the chat picker's) */
  function plannerSection(host, roles, listing, listError, live) {
    const key = ctx.modelKey();
    const parts = sectionParts(host);
    if (!key) { parts.info.append(el('dd', 'muted', 'No model selected.')); return; }
    const makeDefault = button('Use as default for new sessions', 'b sm', () => runBusy(makeDefault, async () => {
      const ok = await act(() => post('/api/chat/planner-default', { model: key }), parts.err);
      if (ok) render();
    }));
    makeDefault.disabled = !roles || roles.planner_default === key;
    parts.top.append(makeDefault);
    const q = `model=${encodeURIComponent(key)}&session=${encodeURIComponent(ctx.sessionId())}`;
    details(parts, key, `/api/chat/model?${q}`, listing, listError, live);
  }

  /* change-b5ecda1f (FR-06): Worker and Reviewer, the engine roles of ai/config.yaml */
  function roleSection(host, role, roles, rolesError, listing, listError, live) {
    const parts = sectionParts(host);
    if (!roles) { parts.err.textContent = rolesError || 'Roles could not be loaded.'; return; }
    const bound = roles.roles[role];
    const key = bound ? `${bound.provider}/${bound.model}` : null;
    const pick = modelPicker(listing, key);
    pick.setAttribute('aria-label', `${role} model`);
    const save = button('Save', 'b sm p', () => runBusy(save, async () => {
      const ok = await act(() => post('/api/chat/roles', { role, model: pick.value }), parts.err);
      if (ok) render();
    }));
    save.dataset.tip = 'chat.save-role';  // change-3a3db5d6 (FR-07)
    const sync = () => { save.disabled = roles.engine_running || !pick.value || pick.value === key; };
    pick.disabled = roles.engine_running;
    pick.addEventListener('change', sync);
    sync();
    parts.top.append(pick, save);
    if (roles.engine_running) parts.notes.append(el('div', 'alert notice small', 'An engine run is in progress; roles cannot be changed.'));
    if (roles.source === 'legacy') parts.notes.append(el('div', 'muted small', 'Saving writes a roles: block to ai/config.yaml.'));
    if (!key) { parts.info.append(el('dd', 'muted', 'No model bound (ai/config.yaml roles).')); return; }
    details(parts, key, `/api/chat/model?model=${encodeURIComponent(key)}`, listing, listError, live);
  }

  function sectionParts(host) {
    const parts = {
      top: el('div', 'row'), notes: el('div'), info: el('dl', 'cdl'), actions: el('div', 'row'),
      window: el('div', 'row'), provider: el('div', 'row'), err: el('div', 'err small'),
    };
    host.replaceChildren(parts.top, parts.notes, parts.info, parts.actions, parts.window, parts.provider, parts.err);
    return parts;
  }

  /* change-b5ecda1f (FR-06): the usable listed models grouped by provider, as the chat picker */
  function modelPicker(listing, key) {
    const pick = el('select');
    const groups = [];
    for (const p of listing.providers || []) {
      const g = el('optgroup');
      const why = !p.usable ? (p.reason || 'not usable') : p.error;
      g.label = why ? `${p.name} (${why})` : p.name;
      g.disabled = !p.usable;
      for (const m of p.models) {
        const o = el('option', '', m);
        o.value = `${p.name}/${m}`;
        o.title = m;
        g.append(o);
      }
      if (g.children.length) groups.push(g);
    }
    pick.replaceChildren(...groups);
    const usable = [...pick.querySelectorAll('option')].some(o => o.value === key && !o.parentElement.disabled);
    if (key && !usable) {
      const o = el('option', 'unavail', `${key} (not listed)`);
      o.value = key;
      o.title = key;
      pick.prepend(o);
    }
    if (key) pick.value = key;
    else pick.selectedIndex = -1;
    return pick;
  }

  /* change-b5ecda1f (FR-06): model details, oMLX load controls and the context window fallback */
  function details(parts, key, url, listing, listError, live) {
    const { info, actions, err } = parts;
    const name = key.split('/')[0];
    providerLine(parts.provider, name, listing, listError, err);
    info.append(el('dd', 'muted small', 'Loading…'));
    get(url).then(m => { if (live()) show(m); })
      .catch(e => { if (live()) { info.replaceChildren(); err.textContent = e.message; } });

    function row(term, value) { info.append(el('dt', '', term), el('dd', '', value ?? '—')); }

    function show(m) {
      info.replaceChildren();
      row('Provider', `${m.provider} (${m.kind || 'unknown kind'})`);
      row('Endpoint', m.endpoint);
      row('Key source', m.key_source);
      row('Model', m.model);
      row('Context window', `${Number(m.window).toLocaleString('en')} tokens (${m.window_source})`);
      if (m.context) row('Context use', `${m.context.estimate.toLocaleString('en')} / ${m.context.window.toLocaleString('en')} tokens`);
      row('Engine roles', m.roles.length ? m.roles.join(', ') : 'none (ai/config.yaml roles)');
      windowField(parts.window, key, m.window_entry, err);
      actions.replaceChildren();
      if (!m.load) return;
      row('Load state', m.load.state);
      // change-e7d4d183 FR-02: the kept Load or Unload error first; another error text stays when neither is set
      const loadError = view.loadErrors[key] || m.load.error;
      if (loadError) err.textContent = loadError;
      drawLoad(m.load.state);
    }

    function drawLoad(state) {
      // change-e7d4d183 FR-02: under runBusy, so interacting() holds redraws while the request runs
      const load = button('Load', 'b sm', () => runBusy(load, () => run('load')));
      const unload = button('Unload', 'b sm', () => runBusy(unload, () => run('unload')));
      load.disabled = state === 'loaded' || state === 'loading' || state === 'unloading' || state === 'unknown';
      // change-fede76db (FR-02): no Load while oMLX cannot be reached or does not list the model
      if (state === 'unknown') load.title = 'oMLX is not reachable or does not list this model';
      unload.disabled = state !== 'loaded';
      // the button for the current state (FR-07)
      actions.replaceChildren(state === 'loaded' ? unload : load);
      if (state === 'loading' || state === 'unloading') actions.append(el('span', 'muted small', `${state}…`));
    }

    /* change-e7d4d183 FR-02: a failure is kept in view.loadErrors[key] and the open tab redrawn;
       the captured buttons are not re-enabled */
    async function run(action) {
      delete view.loadErrors[key];
      err.textContent = '';
      const loadBtns = actions.querySelectorAll('button');
      loadBtns.forEach(b => { b.disabled = true; });
      actions.append(el('span', 'muted small', action === 'load' ? 'loading…' : 'unloading…'));
      try {
        await post(`/api/chat/model/${action}`, { model: key });
        if (view.tab === 'model' && !drawer.hidden) render();
        ctx.changed('model');
      } catch (e) {
        view.loadErrors[key] = e.message;
        if (view.tab === 'model' && !drawer.hidden) render();
        else {
          err.textContent = e.message;
          actions.lastChild.remove();
        }
      }
    }
  }

  /* change-b5ecda1f (FR-05, FR-06): context.model_context_windows[<model>], Save and Clear */
  function windowField(host, key, entry, err) {
    const input = el('input');
    input.type = 'number';
    input.min = '1';
    input.step = '1';
    input.placeholder = 'not set';
    input.value = entry != null ? String(entry) : '';
    input.setAttribute('aria-label', 'Context window (fallback)');
    const save = button('Save', 'b sm', () => runBusy(save, async () => {
      const ok = await act(() => post('/api/chat/context-window', { model: key, window: Number(input.value) }), err);
      if (ok) render();
    }));
    const clear = button('Clear', 'b sm', () => runBusy(clear, async () => {
      const ok = await act(() => post('/api/chat/context-window', { model: key, window: null }), err);
      if (ok) render();
    }));
    save.dataset.tip = 'chat.save-window';  // change-3a3db5d6 (FR-07)
    clear.dataset.tip = 'chat.clear-window';
    const sync = () => {
      const n = Number(input.value);
      save.disabled = !(input.value.trim() && Number.isInteger(n) && n > 0) || n === entry;
    };
    clear.disabled = entry == null;
    input.addEventListener('input', sync);
    sync();
    host.replaceChildren(field('Context window (fallback)', input), save, clear);
  }

  /* change-b5ecda1f (FR-07): the provider's state from the model list, with Refresh */
  function providerLine(host, name, listing, listError, err) {
    const p = (listing.providers || []).find(x => x.name === name);
    const at = p && p.checked ? `, checked ${p.checked.slice(11, 19)}` : '';
    let text;
    if (listError) text = `Provider ${name}: ${listError}`;
    else if (!p) text = `Provider ${name}: not listed`;
    else if (!p.usable) text = `Provider ${name}: ${p.reason || 'not usable'}${at}`;
    else if (p.error) text = `Provider ${name}: ${p.error}${at}`;
    else text = `Provider ${name}: reachable${at}`;
    const refresh = button('Refresh', 'b sm', () => runBusy(refresh, async () => {
      const ok = await act(() => get('/api/chat/models?refresh=1'), err);
      if (ok) render();
    }));
    refresh.dataset.tip = 'chat.refresh-models';  // change-3a3db5d6 (FR-07)
    host.replaceChildren(el('span', p && !p.error && p.usable && !listError ? 'small' : 'small err', text), refresh);
  }

  /* ---------- Chat tab ---------- */
  function chatTab() {
    const out = el('div');
    const err = el('div', 'err small');
    const notice = el('div');
    const table = el('table', 'small');
    const thead = el('thead');
    const hr = el('tr');
    for (const h of ['Tool', 'Source', 'Description']) hr.append(el('th', '', h));
    thead.append(hr);
    const tbody = el('tbody');
    table.append(thead, tbody);

    const rounds = el('input');
    rounds.type = 'number';
    rounds.min = '1';
    rounds.max = String(ROUNDS_MAX);
    rounds.step = '1';
    rounds.setAttribute('aria-label', 'Tool round limit');
    const save = button('Save', 'b sm p', async () => {
      const ok = await act(() => post(`/api/chat/sessions/${encodeURIComponent(ctx.sessionId())}/settings`, { max_rounds: Number(rounds.value) }), err);
      if (ok) { await ctx.changed('session'); render(); }
    });
    save.dataset.tip = 'chat.save-rounds';  // change-3a3db5d6 (FR-07)
    save.disabled = true;
    let stored = null;
    rounds.addEventListener('input', () => { save.disabled = view.busy || !rounds.value || Number(rounds.value) === stored; });
    const limit = el('div', 'row');
    limit.append(field('Tool round limit (1 to 32)', rounds), save);

    out.append(el('div', 'lbl', 'Tools offered to the planner (read-only)'), notice, table, limit, err);
    const mine = ++view.seq;
    const wait = el('tr');
    wait.append(el('td', 'muted', 'Loading…'));
    tbody.append(wait);
    get(`/api/chat/tools?session=${encodeURIComponent(ctx.sessionId())}`).then(t => {
      if (mine !== view.seq) return;
      notice.replaceChildren(...(t.notice ? [el('div', 'alert info small', t.notice)] : []));
      tbody.replaceChildren(...t.tools.map(tool => {
        const tr = el('tr');
        tr.append(el('td', '', tool.name), el('td', 'muted', tool.source === 'gui' ? 'GUI' : 'MCP'), el('td', '', tool.description));
        return tr;
      }));
      stored = t.max_rounds;
      rounds.value = String(t.max_rounds);
    }).catch(e => { if (mine === view.seq) err.textContent = e.message; });
    return out;
  }

  /* ---------- drawer ---------- */
  function render() {
    for (const b of tabButtons) {
      const on = b.dataset.tab === view.tab;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', String(on));
    }
    view.seq += 1;
    const content = view.tab === 'profile' ? profileTab() : view.tab === 'model' ? modelTab() : chatTab();
    body.replaceChildren(content);
  }

  function onKey(e) { if (e.key === 'Escape' && !drawer.hidden) { e.preventDefault(); close(); } }

  function open() {
    drawer.hidden = false;
    document.addEventListener('keydown', onKey);
    render();
    closeBtn.focus();
  }

  function close() {
    drawer.hidden = true;
    document.removeEventListener('keydown', onKey);
    if (ctx.closed) ctx.closed();
  }

  function refresh() { if (!drawer.hidden) render(); }

  /* change-b5ecda1f (FR-06): a state event of area config re-renders an open Model tab, after the
     interaction and not while a field of the drawer has focus */
  function configChanged() {
    if (drawer.hidden || view.tab !== 'model') return;
    afterInteraction(() => {
      const active = document.activeElement;
      if (active && body.contains(active) && /^(INPUT|SELECT|TEXTAREA)$/.test(active.tagName)) return;
      if (!drawer.hidden && view.tab === 'model') render();
    });
  }

  return { open, close, refresh, configChanged, toggle: () => (drawer.hidden ? open() : close()), isOpen: () => !drawer.hidden };
}
