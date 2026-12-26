/*
  Settings screen (design-7d400678 §7.11, §7.13; requirements FR-13;
  change-3da86f31 FR-04), after vSettings of dev/mockups/webui-prototype.html.

  The tabs Roles, Gates, Loop, Access, Testing and Web GUI edit one draft of
  the settings in ai/config.yaml; Save posts the whole draft to
  POST /api/settings/, which validates it together and writes the file once.
  The draft is held in this module (held): it survives a change of tab and of
  screen, not a reload of the page.

    held.view    the latest answer of GET or POST /api/settings/
    held.base    the values the draft started from
    held.draft   the edited values, in the shape of view.values
    held.errors  [{field, message}] of the last refused save, until the next edit
    held.notes   [{field, message}] of the last save, until the next edit, a load of a changed
                 file or the next opening of the screen (change-a4efecdd FR-09)

  When the file changes (a state event of the area config, a 409 with
  changed), the view is loaded again and the draft rebased: a field equal to
  its old value takes the new one, a changed field is kept, with a notice;
  nothing is saved by itself. While a field has the focus nothing is loaded
  or redrawn; it follows when the field is left.

  Providers, Stored data, Release and Screens show; Stored data renders
  sessions of completed work items to the trace (window.confirm before).
  save() uses fetch itself: api.post gives the error text only, not the list.
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const TABS = [['providers', 'Providers'], ['roles', 'Roles'], ['gates', 'Gates'], ['loop', 'Loop'],
  ['access', 'Access'], ['tests', 'Testing'], ['webui', 'Web GUI'], ['data', 'Stored data'],
  ['release', 'Release'], ['screens', 'Screens']];
const EDITED = ['roles', 'gates', 'loop', 'access', 'tests', 'webui'];
const TAB_OF = { roles: 'Roles', planner: 'Roles', gates: 'Gates', loop: 'Loop', readable_paths: 'Access',
  log_patterns: 'Access', test_targets: 'Testing', port: 'Web GUI', framework_path: 'Web GUI' };
const NEW_TARGET = { name: 'new target', location: 'ssh: host-alias', run: '', levels: ['system'] };
const TARGET_FIELDS = [['name', 'Name', ''], ['location', 'Location', ''], ['prepare', 'Prepare', 'e.g. bin/deploy.sh --stage'],
  ['run', 'Run', ''], ['collect', 'Collect', 'e.g. bin/pull_logs.sh']];
const REQUIRED = ['name', 'run'];
const KEPT = 'ai/config.yaml changed outside this screen; your changes are kept.';
const COPIED_MS = 1500;
const TIPS = 'settings';

const held = { view: null, base: null, draft: null, tab: 'providers', errors: [], notes: [], notice: '', newPath: '', seq: 0 };

/* ---------- values ---------- */
const clone = value => JSON.parse(JSON.stringify(value));

export function same(a, b) {
  if (a === b) return true;
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) !== Array.isArray(b)) return false;
  const keys = Object.keys(a);
  return keys.length === Object.keys(b).length && keys.every(k => k in b && same(a[k], b[k]));
}

/* 'gates.pytest', 'port', ...: the fields of values, as services/settings.py names them */
function fieldsOf(values) {
  return Object.entries(values).flatMap(([group, value]) =>
    (value && typeof value === 'object' && !Array.isArray(value) ? Object.keys(value).map(k => `${group}.${k}`) : [group]));
}

function split(field) {
  const at = field.indexOf('.');
  return at < 0 ? [field, null] : [field.slice(0, at), field.slice(at + 1)];
}

function read(values, field) {
  const [group, name] = split(field);
  return name === null ? values[group] : (values[group] || {})[name];
}

function write(values, field, value) {
  const [group, name] = split(field);
  if (name === null) values[group] = value; else values[group][name] = value;
}

/* The draft on new values: a field equal to base takes the new value, another keeps the draft's */
export function rebase(base, draft, values, locked) {
  const out = clone(values);
  for (const field of fieldsOf(values)) {
    const mine = read(draft, field);
    if (mine !== undefined && !(field in locked) && !same(mine, read(base, field))) write(out, field, clone(mine));
  }
  return out;
}

const dirty = () => !!held.draft && !same(held.draft, held.base);

/* view becomes the current one; base: what the draft is compared with (the values sent, after a save) */
function take(view, base) {
  const changed = held.view && held.view.revision !== view.revision;
  if (changed) held.notes = [];  // the load that follows the save itself brings the same revision
  held.view = view;
  if (view.error) return;
  held.draft = held.draft ? rebase(base || held.base, held.draft, view.values, view.locked) : clone(view.values);
  held.base = clone(view.values);
  held.notice = dirty() ? (changed && !base ? KEPT : held.notice) : '';
}

/* ---------- elements ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/* The control's entry settings.<name> of help-catalogue.yaml (FR-07) */
function setTip(node, name) { node.dataset.tip = [TIPS, name].join('.'); }

function button(label, tip, onClick, className) {
  const b = el('button', className || 'b sm', label);
  b.type = 'button';
  setTip(b, tip);
  b.addEventListener('click', () => runBusy(b, onClick));
  return b;
}

function table(heads, rows, empty) {
  const node = el('table'), thead = el('thead'), hr = el('tr'), tbody = el('tbody');
  for (const h of heads) hr.append(el('th', null, h));
  thead.append(hr);
  for (const cells of rows) {
    const tr = el('tr');
    for (const c of cells) {
      const td = el('td');
      if (c instanceof Object) td.append(c); else td.textContent = c === null || c === undefined ? '' : String(c);
      tr.append(td);
    }
    tbody.append(tr);
  }
  if (!rows.length) {
    const tr = el('tr'), td = el('td', 'muted small', empty);
    td.colSpan = heads.length;
    tr.append(td);
    tbody.append(tr);
  }
  node.append(thead, tbody);
  return node;
}

function sizeText(n) { return n < 1024 ? `${n} B` : `${(n / 1024).toFixed(1)} KB`; }

function timeText(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso || '') : d.toLocaleString();
}

/* A number as a number, empty as null, anything else as typed: the server names the error */
export function numberOf(text) {
  if (!text) return null;
  const n = /^\d+(\.\d+)?$/.test(text) ? Number(text) : NaN;
  return Number.isNaN(n) || n > Number.MAX_SAFE_INTEGER ? text : n;
}

export function listOf(text) { return text.split(',').map(x => x.trim()).filter(Boolean); }

export async function render(api) {
  held.notes = [];
  const st = { models: null, modelsError: '', shell: null, files: null, filesError: '', refused: [], done: '',
    release: null, loadError: '', stale: false, dataSeq: 0 };
  const screen = el('div', 'settings-screen');
  const h1 = el('h1', null, 'Settings ');
  h1.append(el('span', 'muted small', 'ai/config.yaml'));
  const state = el('span', 'small muted');
  state.id = 'cfgState';
  state.setAttribute('role', 'status');
  const actions = el('div', 'row');
  const head = el('div', 'row between');
  head.append(h1, actions);
  const tabs = el('div', 'tabs');
  const messages = el('div');
  const body = el('div', 'card');
  const foot = el('div', 'note', 'Changes are kept as a draft across tabs until you save. Save validates all values '
    + 'together and writes ai/config.yaml once.');
  screen.append(head, tabs, messages, body, foot);
  api.element.replaceChildren(screen);

  let discard = null;
  let save = null;

  /* The entries {field, message}, each with the tab of its field */
  function listBox(className, title, entries) {
    const box = el('div', className, title);
    const list = el('ul');
    for (const e of entries) {
      const tab = TAB_OF[split(e.field || '')[0]];
      list.append(el('li', null, tab ? `${tab}: ${e.message}` : e.message));
    }
    box.append(list);
    return box;
  }

  /* ---------- the parts that follow each edit without a redraw of the fields ---------- */
  function drawState() {
    const changed = dirty();
    state.textContent = changed ? 'Unsaved changes' : 'Saved';
    state.className = changed ? 'small warnc' : 'small muted';
    if (discard && !discard.dataset.busy) discard.disabled = !changed;
    if (save && !save.dataset.busy) save.disabled = !changed || !!held.view.error;
    const boxes = [];
    if (st.loadError) boxes.push(el('div', 'alert error', st.loadError));
    if (held.view && held.view.error) boxes.push(el('div', 'alert error', held.view.error));
    if (held.notice) boxes.push(el('div', 'alert warn', held.notice));
    if (held.errors.length) boxes.push(listBox('alert error', 'Not saved:', held.errors));
    if (held.notes.length) boxes.push(listBox('alert warn', 'Saved. Please check:', held.notes));
    messages.replaceChildren(...boxes);
  }

  function edited() {
    held.errors = [];
    held.notes = [];
    drawState();
  }

  function draw() {
    discard = button('Discard', 'discard', () => {
      held.draft = clone(held.base);
      held.errors = [];
      held.notice = '';
      draw();
    }, 'b');
    save = button('Save', 'save', saveDraft, 'b p');
    discard.disabled = true;
    save.disabled = true;
    actions.replaceChildren(state, discard, save);
    tabs.replaceChildren(...TABS.map(([id, label]) => {
      const b = el('button', id === held.tab ? 'on' : null, label);
      b.type = 'button';
      setTip(b, `tab-${id}`);
      b.setAttribute('aria-pressed', String(id === held.tab));
      b.addEventListener('click', () => { held.tab = id; draw(); if (id === 'data') loadFiles(); });
      return b;
    }));
    const editing = EDITED.includes(held.tab);
    body.replaceChildren(...(editing && !held.draft ? [el('span', 'muted', held.view ? 'No values to edit.' : 'Loading…')]
      : BODIES[held.tab]()));
    foot.hidden = !editing;
    drawState();
  }

  /* A redraw that no click or field loses its element to */
  function redraw() {
    if (!api.active()) return;
    if (typing()) { st.stale = true; drawState(); return; }
    if (interacting()) afterInteraction(redraw); else draw();
  }

  function typing() {
    const a = document.activeElement;
    return !!a && screen.contains(a) && (a.tagName === 'SELECT' || (a.tagName === 'INPUT' && a.type !== 'checkbox'));
  }

  screen.addEventListener('focusout', () => {
    if (st.stale) afterInteraction(settle);
  });

  function settle() {
    if (!st.stale || !api.active() || typing()) return;
    st.stale = false;
    load();
  }

  /* ---------- server ---------- */
  async function load(now) {
    if (typing() && !now) { st.stale = true; return; }
    const seq = ++held.seq;
    let view = null;
    let error = '';
    try { view = await api.get('/api/settings/'); } catch (err) { error = `Settings could not be loaded: ${err.message}`; }
    const apply = () => {
      if (seq !== held.seq) return;  // a newer load or a save answered meanwhile
      if (typing() && !now) { st.stale = true; return; }
      st.loadError = error;
      if (view) take(view);
      redraw();
    };
    // the draft is not exchanged under a click or an action that is under way
    if (interacting() && !now) afterInteraction(apply); else apply();
  }

  async function saveDraft() {
    const sent = clone(held.draft);
    let answer = null;
    let ok = false;
    try {
      const response = await fetch('/api/settings/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { Accept: 'application/json', 'Content-Type': 'application/json',
          'X-AIGO-Token': document.querySelector('meta[name="aigo-token"]')?.content ?? '' },
        body: JSON.stringify({ revision: held.view.revision, values: sent }),
      });
      ok = response.ok;
      answer = await response.json();
    } catch (err) {
      answer = { error: err.message };
    }
    held.seq += 1;  // a load that started before the save shows an older file
    if (ok && answer.values) {
      held.errors = [];
      held.notice = '';
      take(answer, sent);
      held.notes = answer.notes || [];
    } else {
      held.errors = Array.isArray(answer.errors) ? answer.errors : [{ field: '', message: answer.error || 'no answer' }];
      if (answer.changed) await load(true);
    }
    if (api.active()) draw();
  }

  async function loadModels() {
    try {
      st.models = await api.get('/api/chat/models');
      st.modelsError = st.models.notice || '';
    } catch (err) {
      st.modelsError = `Models could not be loaded: ${err.message}`;
    }
    if (['providers', 'roles'].includes(held.tab)) redraw();
  }

  async function loadShell() {
    try { st.shell = await api.get('/api/shell'); } catch (err) { st.shell = null; st.loadError = err.message; }
    if (['webui', 'release', 'screens'].includes(held.tab)) redraw();
  }

  async function loadFiles() {
    const seq = ++st.dataSeq;
    let files = null;
    let error = '';
    try { files = (await api.get('/api/settings/data')).files; } catch (err) { error = `Stored data could not be loaded: ${err.message}`; }
    if (seq !== st.dataSeq) return;
    st.files = files;
    st.filesError = error;
    if (held.tab === 'data') redraw();
  }

  /* ---------- fields of the draft ---------- */
  const lockedBy = field => (held.view.locked || {})[field];

  /* One text field of the draft; get and set reach its value, so that a rebase is seen */
  function input(tip, label, text, onText, options) {
    const node = el('input', (options || {}).className);
    node.type = 'text';
    node.value = text;
    node.placeholder = (options || {}).placeholder || '';
    if ((options || {}).numeric) node.inputMode = 'numeric';
    node.setAttribute('aria-label', label);
    setTip(node, tip);
    node.addEventListener('input', () => { onText(node.value.trim()); edited(); });
    return node;
  }

  function field(name, make) {
    const reason = lockedBy(name);
    if (!reason) return make();
    const box = el('span'), node = el('input');
    node.type = 'text';
    node.value = String(read(held.draft, name) ?? '');
    node.disabled = true;
    node.setAttribute('aria-label', name);
    setTip(node, 'locked');
    box.append(node, el('div', 'note', reason));
    return box;
  }

  function numberField(name, tip, label, placeholder) {
    const value = read(held.draft, name);
    return input(tip, label, value === null ? '' : String(value), text => write(held.draft, name, numberOf(text)),
      { placeholder, numeric: true, className: 'settings-num' });
  }

  function kv(rows) {
    const box = el('div', 'kv');
    for (const [label, node] of rows) {
      box.append(el('span', 'muted', label), node instanceof Object ? node : el('span', 'small', node));
    }
    return box;
  }

  function note(text) { return el('div', 'note', text); }

  function mixed(...parts) {
    const box = el('span');
    box.append(...parts);
    return box;
  }

  /* ---------- tabs ---------- */
  /* The status chip with its help text (change-9dac8a16 FR-09); no control, so not under settings. */
  function providerChip(tip, className, label) {
    const node = el('span', className, label);
    node.dataset.tip = tip;
    return node;
  }

  function providerState(name) {
    if (!st.models) return el('span', 'muted small', st.modelsError || 'Loading…');
    const p = st.models.providers.find(x => x.name === name);
    if (!p) return el('span', 'muted small', 'not listed');
    const reason = p.usable ? p.error : p.reason || p.error || 'not usable';
    if (!reason) return providerChip('provider.state-ready', 'chip s-done', 'ready');
    const chip = p.usable ? providerChip('provider.state-silent', 'chip', 'not answering')
      : providerChip('provider.state-unusable', 'chip', 'not usable');
    return mixed(chip, el('div', 'muted small', reason));
  }

  function providersTab() {
    const rows = (held.view ? held.view.providers : []).map(p => [p.name, el('span', 'muted', p.kind || '—'),
      el('code', null, p.endpoint || '—'), el('span', 'small', p.key_source), providerState(p.name)]);
    return [table(['Provider', 'Kind', 'Endpoint', 'Key', 'Status'], rows, held.view ? 'No provider is configured.' : 'Loading…'),
      note('Providers are configured in ai/config.yaml by hand. Keys are read from the environment or the Keychain and are never shown.')];
  }

  function option(value, label, chosen, disabled) {
    const o = el('option', null, label);
    o.value = value;
    o.selected = chosen;
    o.disabled = !!disabled;
    return o;
  }

  function select(tip, label, options, onChange) {
    const node = el('select');
    node.setAttribute('aria-label', label);
    setTip(node, tip);
    node.append(...options);
    node.addEventListener('change', () => { onChange(node.value); edited(); });
    return node;
  }

  function roleField(name, tip, label) {
    const key = read(held.draft, name) || '';
    const at = key.indexOf('/');
    const provider = at < 0 ? '' : key.slice(0, at);
    const model = at < 0 ? '' : key.slice(at + 1);
    const listing = st.models ? st.models.providers : [];
    const current = listing.find(p => p.name === provider);
    const box = el('span', 'row');
    const providers = listing.map(p => {
      const blocked = !p.usable || !p.models.length;
      const why = !p.usable ? ' (not usable)' : blocked ? ' (no models)' : '';
      return option(p.name, p.name + why, p.name === provider, blocked && p.name !== provider);
    });
    if (!current) providers.unshift(option(provider, provider ? `${provider} (not listed)` : '— none —', true));
    // the planner's model is part of the list even when its provider does not offer it (binding.Providers)
    const models = (current ? current.models : []).map(m => option(m, m, m === model));
    const saved = String(read(held.base, name) || '');
    const extra = [...new Set([model, saved.startsWith(`${provider}/`) ? saved.slice(provider.length + 1) : ''])];
    for (const m of extra) {
      if ((m || !models.length) && !(current && current.models.includes(m))) {
        models.unshift(option(m, m ? `${m} (not listed)` : '— none —', m === model));
      }
    }
    box.append(
      select(`${tip}-provider`, `${label} provider`, providers, value => {
        const next = listing.find(p => p.name === value);
        write(held.draft, name, value && saved.startsWith(`${value}/`) ? saved
          : value ? `${value}/${(next && next.models[0]) || ''}` : null);
        draw();  // the list of models belongs to the provider
        screen.querySelector(`[data-tip="settings.${tip}-provider"]`)?.focus();
      }),
      select(`${tip}-model`, `${label} model`, models, value => write(held.draft, name, provider && value ? `${provider}/${value}` : null)));
    return box;
  }

  function rolesTab() {
    const out = [kv([['Worker', field('roles.worker', () => roleField('roles.worker', 'worker', 'Worker'))],
      ['Reviewer', field('roles.reviewer', () => roleField('roles.reviewer', 'reviewer', 'Reviewer'))],
      ['Planner (default)', field('planner', () => roleField('planner', 'planner', 'Planner'))]])];
    if (st.modelsError || !st.models) out.push(el('div', st.modelsError ? 'err small' : 'muted small', st.modelsError || 'Loading models…'));
    out.push(note('The planner default is used for new chat sessions; the model can still be changed in the chat composer. '
      + 'Planner profiles are managed in the chat drawer. Worker and reviewer cannot be changed while an engine run is in progress.'));
    return out;
  }

  function gatesTab() {
    const rows = (held.view.builtin_gates || []).map(g => [g, g === 'syntax' ? 'built-in (py_compile)'
      : g === 'reviewer' ? 'bound to the reviewer role' : 'built-in']);
    const last = rows.filter(r => r[0] === 'reviewer');
    const defaults = held.view.defaults.gates;
    const own = Object.keys(held.draft.gates).map(g => [g, field(`gates.${g}`, () => input('gate', `Command of gate ${g}`,
      held.draft.gates[g], text => { held.draft.gates[g] = text; }, { placeholder: defaults[g], className: 'settings-wide' }))]);
    return [kv([...rows.filter(r => r[0] !== 'reviewer'), ...own, ...last]),
      note('Gate defaults come from the manifest; values here override them under gates.<name> in ai/config.yaml. '
        + 'An empty field uses the default. {targets} stands for the files of the task and is required.')];
  }

  function loopTab() {
    const defaults = held.view.defaults.loop;
    return [kv(Object.keys(held.draft.loop).map(k => [k, field(`loop.${k}`,
      () => numberField(`loop.${k}`, `loop-${k.replace(/_/g, '-')}`, k, defaults[k]))])),
    note('A change applies to the next run. An empty field shows what the engine uses without the key.')];
  }

  function accessTab() {
    const paths = held.draft.readable_paths;
    const out = [el('div', 'lbl', 'Read and write'), el('div', null)];
    out[1].append(el('code', null, 'ai/'));
    out.push(el('div', 'lbl settings-gap', 'Read only (outside ai/)'));
    out.push(field('readable_paths', () => {
      const box = el('div');
      paths.forEach((p, i) => {
        const line = el('div', 'row settings-line');
        const b = button('Remove', 'remove-path', () => { held.draft.readable_paths.splice(i, 1); edited(); draw(); });
        b.setAttribute('aria-label', `Remove ${p}`);
        line.append(el('code', null, p), b);
        box.append(line);
      });
      if (!paths.length) box.append(el('div', 'muted small', 'none'));
      const line = el('div', 'row settings-line');
      const text = el('input');
      text.type = 'text';
      text.value = held.newPath;
      text.placeholder = 'e.g. docs/';
      text.setAttribute('aria-label', 'New readable path');
      setTip(text, 'new-path');
      text.addEventListener('input', () => { held.newPath = text.value; });
      const add = button('Add', 'add-path', () => {
        const value = text.value.trim();
        if (!value) { text.focus(); return; }
        held.draft.readable_paths.push(value);
        held.newPath = '';
        edited();
        draw();
      }, 'b');
      text.addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.isComposing) { ev.preventDefault(); add.click(); } });
      line.append(text, add);
      box.append(line);
      return box;
    }));
    // change-78bead3c (FR-06)
    out.push(note('These paths limit the Logs screen and ad-hoc audits. The planner reads files with the MCP servers of '
      + 'ai/config.yaml, as a rule in the whole project folder.'));
    out.push(el('div', 'lbl settings-gap', 'Log patterns (within the readable paths)'));
    out.push(field('log_patterns', () => commaField('log-patterns', 'Log patterns, separated by commas', held.draft.log_patterns,
      list => { held.draft.log_patterns = list; }, 'settings-full')));
    out.push(note('Files matched by .gitignore are excluded unless listed. Only the engine writes outside ai/, within each task’s '
      + 'write scope; test runs you start are the exception (Testing).'));
    return out;
  }

  /* A list as comma-separated text; not editable here when an entry has a comma itself */
  function commaField(tip, label, list, set, className) {
    const texts = Array.isArray(list) ? list : [];
    const node = input(tip, label, texts.join(', '), text => set(listOf(text)), { className });
    if (!texts.some(x => String(x).includes(','))) return node;
    node.disabled = true;
    const box = el('div');
    box.append(node, note('An entry contains a comma; edit this list in ai/config.yaml.'));
    return box;
  }

  function testsTab() {
    const targets = held.draft.test_targets;
    if (lockedBy('test_targets')) return [field('test_targets', null)];
    const out = targets.map((t, i) => {
      const card = el('div', 'card settings-target');
      const name = t.name || i + 1;
      const rows = TARGET_FIELDS.map(([k, label, placeholder]) => [label, input(`target-${k}`, `${label} of target ${name}`,
        t[k] === undefined || t[k] === null ? '' : String(t[k]), text => {
          if (text || REQUIRED.includes(k)) t[k] = text; else delete t[k];
        }, { placeholder, className: 'settings-wide' })]);
      rows.push(['Levels', commaField('target-levels', `Levels of target ${name}, separated by commas`, t.levels,
        list => { t.levels = list; }, 'settings-wide')]);
      const remove = button('Remove target', 'remove-target', () => { held.draft.test_targets.splice(i, 1); edited(); draw(); });
      const line = el('div', 'row settings-line');
      line.append(remove);
      card.append(kv(rows), line);
      return card;
    });
    if (!targets.length) out.push(el('div', 'muted small', 'No test target; the Tests screen offers the built-in target local.'));
    out.push(button('Add target', 'add-target', () => { held.draft.test_targets.push(clone(NEW_TARGET)); edited(); draw(); }));
    out.push(note('A test target is a named sequence of the project’s own commands. The GUI stores no SSH keys or passwords; it uses '
      + 'your SSH configuration. A test run you start may write outside ai/ and on the device.'));
    return out;
  }

  function webuiTab() {
    const address = st.shell ? el('code', null, st.shell.address) : 'Loading…';
    const tips = el('input');
    tips.type = 'checkbox';
    tips.checked = !!api.tips();
    setTip(tips, 'tips');
    tips.addEventListener('change', () => api.setTips(tips.checked));  // at once; not part of the draft
    const tipsLabel = el('label', 'small');
    tipsLabel.append(tips, document.createTextNode(' show (applies at once)'));
    const small = text => el('span', 'muted small', text);
    return [kv([
      ['Port', field('port', () => numberField('port', 'port', 'Port', String(held.view.defaults.port)))],
      ['Address', mixed(address, small(' (localhost only; a new port applies at the next start)'))],
      ['Framework path', field('framework_path', () => input('framework-path', 'Framework path', held.draft.framework_path,
        text => { held.draft.framework_path = text; }, { placeholder: 'e.g. ~/src/AI-Governance-and-Orchestration', className: 'settings-wide' }))],
      ['Start', mixed(el('code', null, 'ai/webui/start'), small(' (runs in the foreground, opens the browser)'))],
      ['Stop', 'Ctrl-C in that terminal'],
      ['Mouse-over tips', tipsLabel]]),
    note('The framework path is a local clone of the framework, used by Release only. If the port is taken, the next free port is '
      + 'used and the address is printed at startup. One GUI per project; no project switching. Engine runs are separate processes: '
      + 'they keep running when the GUI stops, and the GUI loads the current run state when it starts again.')];
  }

  /* ---------- Stored data ---------- */
  async function renderToTrace(request, question) {
    if (!window.confirm(`${question}\n\nThe session is written to ai/workspace/trace/ and the original is removed. `
      + 'The planner’s reasoning and the results of tool calls are not kept. '
      // change-9dac8a16 (FR-05)
      + 'Keys of the configured providers are replaced; other secrets typed into the chat are kept.')) return;
    st.refused = [];
    st.done = '';
    try {
      const out = await api.post('/api/settings/trace', request);
      st.refused = out.refused.map(r => `${r.session}: ${r.reason}`);
      st.done = out.rendered.length ? `Rendered: ${out.rendered.map(r => r.path).join(', ')}`
        : out.refused.length ? '' : 'No session to render.';
    } catch (err) {
      st.refused = [err.message];
    }
    await loadFiles();
    if (api.active() && held.tab === 'data') draw();
  }

  function itemChip(f) {
    // change-3a3db5d6 (FR-09): with their help texts
    if (!f.item) return f.session === 'project' ? providerChip('data.session-project', 'chip', 'project') : '';
    const done = f.item.state === 'closed';
    return providerChip('data.session-item', done ? 'chip s-done' : 'chip', done ? `${f.item.uuid} complete` : `${f.item.uuid} ${f.item.state}`);
  }

  function dataTab() {
    const files = st.files || [];
    const ready = files.filter(f => f.can_render);
    const out = [el('div', 'lbl', 'ai/chat/ (project-owned; not changed by propagation)')];
    if (st.filesError) out.push(el('div', 'alert error', st.filesError));
    out.push(table(['File', 'Size', 'Last use', 'Work item', ''], files.map(f => {
      const name = el('div');
      name.append(el('code', null, f.path));
      if (f.title) name.append(el('div', 'muted small', f.archived ? `${f.title} (archived)` : f.title));
      const action = f.can_render ? button('Render to trace', 'render', () => renderToTrace({ session: f.session },
        `Render the session "${f.title}" (${f.session}) to the trace?`))
        : f.session && f.item && f.item.state === 'closed' ? el('span', 'muted small', f.reason) : '';
      return [name, el('span', 'small', sizeText(f.size)), el('span', 'small muted', timeText(f.last_use)), itemChip(f), action];
    }), st.files ? 'No stored data.' : st.filesError ? '' : 'Loading…'));
    const line = el('div', 'row settings-line');
    const all = button('Render all completed sessions to trace', 'render-all', () => renderToTrace({ all: true },
      `Render ${ready.length} session${ready.length === 1 ? '' : 's'} of completed work items to the trace?\n\n`
      + ready.map(f => `${f.session}  ${f.title}`).join('\n')));
    all.disabled = !ready.length;
    line.append(all);
    out.push(line);
    if (st.done) out.push(el('div', 'alert info', st.done));
    if (st.refused.length) {
      const box = el('div', 'alert error', 'Not rendered:');
      const list = el('ul');
      for (const text of st.refused) list.append(el('li', null, text));
      box.append(list);
      out.push(box);
    }
    out.push(note('Rendering writes a session of a completed work item once to ai/workspace/trace/ as Markdown and removes it from '
      + 'ai/chat/sessions/. Commit the new file on the Git screen.'));
    return out;
  }

  /* ---------- Release and Screens ---------- */
  const STATES = { current: 'up to date', newer: 'an update is available', older: 'the clone is behind this project',
    unknown: 'not known' };

  function releaseTab() {
    const r = st.release;
    const installed = r ? r.installed : st.shell ? st.shell.model.version : 'Loading…';
    const latest = r ? mixed(document.createTextNode(r.latest || '—'), el('span', 'muted small', ` ${STATES[r.state] || r.state}`))
      : el('span', 'muted', 'not checked');
    const line = el('div', 'row settings-line');
    line.append(button('Check for release', 'check-release', async () => {
      try { st.release = await api.get('/api/settings/release'); st.loadError = ''; } catch (err) { st.loadError = `Release: ${err.message}`; }
      if (api.active() && held.tab === 'release') draw();
    }, 'b'));
    const out = [kv([['Installed', installed], ['Latest', latest]]), line];
    if (r) {
      if (r.note) out.push(el('div', 'alert info', r.note));
      const copy = el('button', 'b sm', 'Copy');
      copy.type = 'button';
      setTip(copy, 'copy');
      copy.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(r.command); copy.textContent = 'Copied'; } catch { copy.textContent = 'Copy failed'; }
        setTimeout(() => { copy.textContent = 'Copy'; }, COPIED_MS);
      });
      out.push(note('The GUI does not update itself. Run in a terminal:'), el('pre', 'settings-command', r.command), copy);
    }
    return out;
  }

  function screensTab() {
    const rows = (st.shell ? st.shell.screens : []).map(s => [el('code', null, s.id), s.label,
      el('code', 'muted', `ai/webui/src/plugins/${s.id}/`)]);
    return [table(['Screen', 'Label', 'Source'], rows, 'Loading…'),
      note('The sidebar is built from these folders; each holds a plugin.yaml.')];
  }

  const BODIES = { providers: providersTab, roles: rolesTab, gates: gatesTab, loop: loopTab, access: accessTab,
    tests: testsTab, webui: webuiTab, data: dataTab, release: releaseTab, screens: screensTab };

  api.on('state', data => {
    const areas = (data && data.areas) || [];
    if (areas.includes('config')) { load(); loadModels(); }
    if (held.tab === 'data' && (areas.includes('chat') || areas.includes('workspace'))) loadFiles();
  });

  draw();
  if (held.tab === 'data') loadFiles();
  await Promise.all([load(), loadModels(), loadShell()]);
}
