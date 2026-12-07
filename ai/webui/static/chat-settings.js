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
  Model    provider, kind, endpoint, key source, model, context window and its
           source, context use, engine roles; for oMLX the load state with
           Load or Unload.
  Chat     the tools offered to the planner and the session's tool round limit.

  ctx: {get, post, host, session(), modelKey(), currentProfile(), profiles(),
  changed(what)}; changed('profiles' | 'session') refreshes the chat's pickers
  and context indicator. Closed by its close button or Escape. Text is set
  with textContent; no inline script or style; no external library (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

const CUSTOM = 'Custom Parameters';
const FIELDS = {  // sampling inputs: min, max, step (change-b6ea5352, FR-01 ranges)
  temperature: { min: 0, max: 2, step: 0.01 },
  top_p: { min: 0, max: 1, step: 0.01 },
  presence_penalty: { min: -2, max: 2, step: 0.01 },
  frequency_penalty: { min: -2, max: 2, step: 0.01 },
  max_tokens: { min: 1, max: 1000000, step: 1 },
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

  const view = { tab: 'profile', selected: null, busy: false, seq: 0 };
  const TABS = [['profile', 'Profile'], ['model', 'Model'], ['chat', 'Chat']];
  const tabButtons = TABS.map(([id, label]) => {
    const b = button(label, '', () => { view.tab = id; render(); });
    b.setAttribute('role', 'tab');
    b.dataset.tab = id;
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

  /* ---------- Model tab ---------- */
  function modelTab() {
    const out = el('div');
    const err = el('div', 'err small');
    const info = el('dl', 'cdl');
    const actions = el('div', 'row');
    out.append(info, actions, err);
    const key = ctx.modelKey();
    if (!key) { info.append(el('dd', 'muted', 'No model selected.')); return out; }
    const mine = ++view.seq;
    const q = `model=${encodeURIComponent(key)}&session=${encodeURIComponent(ctx.sessionId())}`;
    info.append(el('dd', 'muted small', 'Loading…'));
    get(`/api/chat/model?${q}`).then(m => { if (mine === view.seq) show(m); })
      .catch(e => { if (mine === view.seq) { info.replaceChildren(); err.textContent = e.message; } });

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
      actions.replaceChildren();
      if (!m.load) return;
      row('Load state', m.load.state);
      if (m.load.error) err.textContent = m.load.error;
      drawLoad(m.load.state);
    }

    function drawLoad(state) {
      const load = button('Load', 'b sm', () => run('load'));
      const unload = button('Unload', 'b sm', () => run('unload'));
      load.disabled = state === 'loaded' || state === 'loading' || state === 'unloading';
      unload.disabled = state !== 'loaded';
      // the button for the current state (FR-07)
      actions.replaceChildren(state === 'loaded' ? unload : load);
      if (state === 'loading' || state === 'unloading') actions.append(el('span', 'muted small', `${state}…`));
    }

    async function run(action) {
      err.textContent = '';
      const loadBtns = actions.querySelectorAll('button');
      loadBtns.forEach(b => { b.disabled = true; });
      actions.append(el('span', 'muted small', action === 'load' ? 'loading…' : 'unloading…'));
      try {
        await post(`/api/chat/model/${action}`, { model: key });
        if (view.tab === 'model' && !drawer.hidden) render();
        ctx.changed('model');
      } catch (e) {
        err.textContent = e.message;
        actions.lastChild.remove();
        loadBtns.forEach(b => { b.disabled = false; });
      }
    }
    return out;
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

  return { open, close, refresh, toggle: () => (drawer.hidden ? open() : close()), isOpen: () => !drawer.hidden };
}
