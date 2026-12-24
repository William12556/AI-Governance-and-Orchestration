/*
  Tests screen (design-7d400678 §7.8, §7.13; requirements FR-15-01 to FR-15-08;
  change-c33c9452 FR-03), after the prototype's vTests.
  A work-item picker (open work items); the five steps test plan (T04), test
  code, run, result (T05) and outcome with their state; target and level
  pickers with the target's commands shown read-only as argument lists (the
  argument '{targets}' replaced by the targets field); the targets field,
  prefilled per level and editable; Run (disabled with the reason while the
  engine runs or a test run is active) and Cancel (window.confirm); the
  output panel following tests.output events; after a pass the next level;
  after a finished run 'Propose result document (T05)', after a failure
  'Create issue with planner' and 'Ask planner about the failures'; the
  item's test runs (a row shows that run's output).
  Messages to the planner are sent with api.openSession (change-9d647a8e
  FR-08): the item's session (api.openSession(uuid, {send})) or a new
  session (api.openSession('new', {send})); the session is opened in the
  chat region.
  change-a4efecdd (FR-02): api.params {uuid, run} selects the item and shows
  that run, once per opening. A run that cannot be read is named in one line.
  A finished run chosen by a link or in the list stays shown while another
  run is active.
  change-a4efecdd (FR-04): the test-plan card names the T04 document with its
  type and status, or offers to write it. Output events are kept from the
  moment Run tests is pressed and matched to the run id of the answer. The
  view keeps the last KEEP_LINES lines; its first line counts the others.
  With no open work item the full-suite run is offered without an item.
  The prototype's "Simulated outcome" control is not built (design §7.13).
  Text is set with textContent only; no inline script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const LAST_LINES = 200;
const PLAN_TEXT = 'Propose the test plan (T04) for this work item with propose_document.';
const RESULT_TEXT = 'Propose the test result document (T05) for this run with propose_document.';
const ISSUE_TEXT = 'Raise an issue for these test failures.';
const ASK_TEXT = 'Explain these test failures.';
const FULL = 'full suite';

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function button(label, onClick, primary) {
  const b = el('button', primary ? 'b p' : 'b', label);
  b.type = 'button';
  b.addEventListener('click', () => runBusy(b, onClick));
  return b;
}

/* tip: change-a4efecdd (FR-03): the chip's help text id, or nothing for an unknown state */
function chip(text, className, tip) {
  const node = el('span', `chip ${className || ''}`.trim(), text);
  if (tip) node.dataset.tip = tip;
  return node;
}

/* change-a4efecdd (FR-03) */
const STATE_TIP = { running: 'tests.state-running', pass: 'tests.state-pass', fail: 'tests.state-fail', error: 'tests.state-error',
                    cancelled: 'tests.state-cancelled', interrupted: 'tests.state-interrupted' };

const KEEP_LINES = 5000;  // change-a4efecdd (FR-04)

const STATUS_CLASS = { pass: 's-done', running: 's-run', fail: 's-blocked', error: 's-blocked',
                       cancelled: 's-blocked', interrupted: 's-blocked' };

function countsText(run) {
  const c = run.counts;
  if (!c) return run.exit_codes && run.exit_codes.run !== undefined ? `exit ${run.exit_codes.run}` : '—';
  return `${c.passed} passed · ${c.failed} failed · ${c.errors} errors · ${c.skipped} skipped`;
}

function when(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function summary(run) {
  return [`Test run ${run.id}${run.uuid ? ` of work item ${run.uuid}` : ''}: target ${run.target}, level ${run.level},`
          + ` status ${run.status}, ${countsText(run)}.`,
          `Targets: ${(run.targets || []).join(' ') || '(none)'}`,
          ...Object.entries(run.commands || {}).map(([k, v]) => `${k}: ${v.join(' ')}`),
          `Started: ${run.started || 'unknown'}; ended: ${run.ended || 'unknown'}`].join('\n');  // change-78bead3c (FR-06)
}

function withLines(text, run, lines, dropped) {
  const last = lines.slice(-LAST_LINES);
  const cut = lines.length > LAST_LINES ? ` (the last ${LAST_LINES} of ${dropped + lines.length})` : '';
  return `${text}\n\n${summary(run)}\n\nOutput${cut}:\n\`\`\`\n${last.join('\n')}\n\`\`\``;
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar */
export async function badge(api) {
  return (await api.get('/api/tests/')).active ? { text: '●', alert: false, label: 'a test run is active' } : null;
}

export async function render(api) {
  const root = api.element;
  const st = {
    uuid: api.params && api.params.uuid ? api.params.uuid : undefined,
    target: null, level: null, targets: null, edited: false,
    data: null, shown: null, lines: [], note: '',
    wanted: (api.params && api.params.run) || null, picked: null, gone: '',  // change-a4efecdd (FR-02)
    // change-a4efecdd (FR-04): lines dropped from the start; the lines are those of an ended run's record;
    // the output events that arrive before the answer of the start request (null: no request is open)
    dropped: 0, final: false, early: null,
  };

  const head = el('div', 'row');
  const steps = el('div', 'tests-wf');
  const planBox = el('div');
  const form = el('div', 'card');
  const outHead = el('h2', null, 'Run output');
  const output = el('div', 'tests-log');
  const actions = el('div', 'row tests-actions');
  const noteLine = el('div', 'small muted');
  const runsHead = el('h2', null, 'Test runs');
  const runsBox = el('div', 'card');
  const errors = el('div');
  root.replaceChildren(el('h1', null, 'Tests'), head, errors, steps, planBox, form, outHead, output, actions, noteLine,
                       runsHead, runsBox);

  const target = () => (st.data ? st.data.targets.find(t => t.name === st.target) : null);

  const url = uuid => `/api/tests/${uuid ? `?uuid=${encodeURIComponent(uuid)}` : ''}`;

  async function load() {
    let data = await api.get(url(st.uuid));
    if (!api.active()) return;
    if (!data.items.some(i => i.uuid === st.uuid)) {  // first load, or the item was closed
      const first = data.items.length ? data.items[0].uuid : null;
      const fetched = st.uuid || null;
      st.uuid = first;
      if (first !== fetched) {
        data = await api.get(url(first));
        if (!api.active()) return;
      }
    }
    st.data = data;
    if (!data.targets.some(t => t.name === st.target)) { st.target = data.targets.length ? data.targets[0].name : null; st.level = null; }
    const levels = levelsOf(target());
    if (!levels.includes(st.level)) { st.level = levels[0] || null; st.edited = false; }
    if (!st.edited) st.targets = prefilled();
    if (st.wanted) {  // change-a4efecdd (FR-02): once, so a later choice of the operator stays
      const id = st.wanted, uuid = api.params.uuid;
      st.wanted = null;
      const rec = await api.get(`/api/tests/runs/${encodeURIComponent(id)}`).catch(() => null);
      if (!api.active()) return;
      if (rec) {
        showRun(rec);
        if (uuid && st.uuid !== uuid) st.gone = `Run ${id} belongs to work item ${uuid}, which is not open`;
      } else st.gone = `Run ${id} is no longer available`;
    }
    if (data.active && (!st.picked || st.picked === data.active.id)) {
      if (!st.shown || st.shown.id !== data.active.id) { take(data.active.output); st.final = false; }
      st.shown = data.active;
    } else if (st.shown && st.shown.status === 'running') {
      const done = await api.get(`/api/tests/runs/${encodeURIComponent(st.shown.id)}`).catch(() => null);
      if (!api.active()) return;
      if (done) {
        st.shown = done;
        // the record holds fewer lines than this view may have (services/tests.py OUTPUT_KEEP)
        if ((done.output || []).length >= st.lines.length) { take(done.output || []); st.final = done.status !== 'running'; }
      }
    }
    draw();
  }

  function showRun(rec) {
    st.shown = rec;
    take(rec.output || []);
    st.final = rec.status !== 'running';
    st.picked = rec.id;
  }

  /* change-a4efecdd (FR-04): the last KEEP_LINES of lines, and how many were left out */
  function take(lines) {
    st.dropped = Math.max(0, lines.length - KEEP_LINES);
    st.lines = lines.slice(st.dropped);
  }

  function levelsOf(t) {
    if (!t) return [];
    if (!st.uuid && t.levels.includes(FULL)) return [FULL];  // no work item: the full-suite run only
    return t.levels;
  }

  function prefilled() {
    const pre = st.data && st.data.prefill[st.target];
    return pre && pre[st.level] ? pre[st.level].join('\n') : '';
  }

  function targetList() {
    return (st.targets || '').split('\n').map(s => s.trim()).filter(Boolean);
  }

  function refusal() {
    if (!st.data) return 'Loading.';
    if (st.data.engine_running) return 'The engine is running; test runs wait until it finishes.';
    if (st.data.active) return 'A test run is in progress.';
    if (!target()) return 'No valid test target.';
    return '';
  }

  async function ask(kind, text) {
    // change-9d647a8e (FR-08): the shell opens the session and sends the text
    const session = await api.openSession(kind === 'item' ? st.uuid : 'new', { send: text });
    st.note = kind === 'item' ? `Sent to the planner session of ${st.uuid}.` : `Sent to the new planner session "${session.title}".`;
    noteLine.textContent = st.note;
  }

  async function guarded(fn) {
    try { await fn(); } catch (err) { st.note = err.message; noteLine.textContent = err.message; noteLine.className = 'small err'; return; }
    noteLine.className = 'small muted';
  }

  function drawHead() {
    const items = st.data.items;
    const sel = el('select');
    sel.id = 'testSel';
    if (!items.length) sel.append(el('option', null, '(no open work item)'));
    for (const i of items) {
      const o = el('option', null, `${i.uuid} · ${i.title || ''}`);
      o.value = i.uuid;
      o.selected = i.uuid === st.uuid;
      sel.append(o);
    }
    sel.disabled = !items.length;
    sel.addEventListener('change', () => { st.uuid = sel.value; st.edited = false; st.shown = null; take([]); st.picked = null; st.gone = ''; guarded(load); });
    const label = el('label', 'muted small', 'Work item');
    label.htmlFor = 'testSel';
    head.replaceChildren(label, sel);
    errors.replaceChildren(...st.data.errors.map(e => el('div', 'alert', `Test target not offered: ${e}`)));
    if (st.gone) errors.append(el('div', 'alert notice small', st.gone));  // change-a4efecdd (FR-02)
    if (!items.length) errors.append(el('div', 'muted small', 'No open work item: the full-suite run is offered without a work item.'));
  }

  function drawSteps() {
    const list = st.data.steps;
    const current = list.find(s => !s.done);
    const parts = [];
    list.forEach((s, i) => {
      if (i) parts.push(el('span', 'muted', '›'));
      const chipEl = el('span', `tests-step${s.done ? ' done' : ''}${s === current ? ' on' : ''}`,
                        s.label + (s.done ? ' ✓' : '') + (s.id === 'run' && s.detail ? ` (${s.detail})` : ''));
      if (s.detail) chipEl.title = s.detail;
      parts.push(chipEl);
    });
    steps.replaceChildren(...parts);
    drawPlan(list.some(s => s.id === 'plan'));
  }

  /* change-a4efecdd (FR-04): the T04 document of the item, or the way to write it */
  function drawPlan(hasItem) {
    if (!hasItem) { planBox.replaceChildren(); return; }
    const plan = st.data.plan;
    const card = el('div', 'card tests-plan');
    card.append(el('div', 'lbl', 'Test plan'));
    const row = el('div', 'row tests-actions');
    if (plan) {
      const path = el('div');
      path.append(el('code', 'small', plan.path));
      card.append(path, el('div', 'small muted', `${plan.type || 'no type'} · ${plan.status || 'no status'}`));
      const open = button('Open', () => api.open('docs', { path: plan.path }));
      open.dataset.tip = 'tests.plan-open';
      row.append(open);
    } else {
      card.append(el('div', 'small muted', 'No test plan yet.'));
      row.append(button('Write test plan with planner', () => guarded(() => ask('item', PLAN_TEXT))));
    }
    card.append(row);
    planBox.replaceChildren(card);
  }

  function commandView() {
    const t = target();
    const box = el('div', 'tests-cmds small');
    if (!t) return box;
    const list = targetList();
    for (const step of ['prepare', 'run', 'collect']) {
      const argv = t.display[step];
      if (!argv || !argv.length) continue;
      // change-78bead3c (FR-06): the paths also inside a longer argument, as in an ssh command
      const shown = argv.flatMap(a => (a === '{targets}' ? list : [a.split('{targets}').join(list.join(' '))]));
      const line = el('div');
      line.append(el('span', 'muted', `${step}: `), el('code', null, JSON.stringify(shown)));
      box.append(line);
    }
    return box;
  }

  function drawForm() {
    const t = target();
    const kv = el('div', 'tests-kv');
    const tSel = el('select');
    tSel.id = 'testTarget';
    for (const x of st.data.targets) {
      const o = el('option', null, x.name + (x.location ? ` (${x.location})` : ''));
      o.value = x.name;
      o.selected = x.name === st.target;
      tSel.append(o);
    }
    tSel.addEventListener('change', () => { st.target = tSel.value; st.level = levelsOf(target())[0]; st.edited = false; st.targets = prefilled(); drawForm(); });
    const lSel = el('select');
    lSel.id = 'testLevel';
    for (const lv of levelsOf(t)) {
      const o = el('option', null, lv);
      o.value = lv;
      o.selected = lv === st.level;
      lSel.append(o);
    }
    lSel.addEventListener('change', () => { st.level = lSel.value; st.edited = false; st.targets = prefilled(); drawForm(); });
    const area = el('textarea', 'tests-targets');
    area.id = 'testTargets';
    area.rows = 3;
    area.placeholder = 'One path per line, relative to the project; empty for the whole suite';
    area.value = st.targets || '';
    const cmdsNode = el('div');
    cmdsNode.append(commandView());
    area.addEventListener('input', () => { st.targets = area.value; st.edited = true; cmdsNode.replaceChildren(commandView()); });
    const lab = (text, forId) => { const l = el('label', 'muted', text); l.htmlFor = forId; return l; };
    kv.append(lab('Target', 'testTarget'), tSel, lab('Level', 'testLevel'), lSel, lab('Targets', 'testTargets'), area,
              el('span', 'muted', 'Commands'), cmdsNode);
    const reason = refusal();
    const runB = button('Run tests', () => guarded(startRun), true);
    runB.id = 'testRun';
    runB.disabled = Boolean(reason);
    if (reason) runB.title = reason;
    const cancelB = button('Cancel', () => guarded(cancelRun));
    cancelB.id = 'testCancel';
    cancelB.disabled = !st.data.active;
    const row = el('div', 'row tests-runrow');
    row.append(runB, cancelB);
    const hint = nextLevel();
    if (hint) {
      const h = el('button', 'link small', `Next level: ${hint}`);
      h.type = 'button';
      h.id = 'testNext';
      h.addEventListener('click', () => { st.level = hint; st.edited = false; st.targets = prefilled(); drawForm(); });
      row.append(h);
    }
    const why = el('div', 'note', `${reason && reason !== 'Loading.' ? reason + ' ' : ''}A test run you start may write outside ai/ (for example .pytest_cache) and on the device; the GUI itself does not.`);
    if (st.data.builtin) why.append(el('div', 'small muted', 'No test targets configured (webui.test_targets): the built-in target "local" is used.'));
    form.replaceChildren(kv, row, why);
  }

  function nextLevel() {
    const run = st.shown;
    if (!run || run.status !== 'pass') return null;
    const t = st.data.targets.find(x => x.name === run.target);
    if (!t) return null;
    const i = t.levels.indexOf(run.level);
    return i >= 0 && i + 1 < t.levels.length ? t.levels[i + 1] : null;
  }

  function drawOutput() {
    const run = st.shown;
    outHead.replaceChildren(document.createTextNode('Run output '));
    if (run) outHead.append(chip(run.status, STATUS_CLASS[run.status], STATE_TIP[run.status]), el('span', 'small muted', ` ${run.id} · ${run.target} · ${run.level || ''}`));
    output.replaceChildren(...(st.dropped ? [el('div', 'muted', droppedText())] : []),
      ...(st.lines.length ? st.lines.map(lineNode) : [el('span', 'muted', run ? 'No output.' : 'No run selected.')]));
    output.scrollTop = output.scrollHeight;
    const parts = [];
    if (run && run.status !== 'running') {
      if (run.status !== 'cancelled' && run.status !== 'interrupted' && run.uuid) {
        parts.push(button('Propose result document (T05)', () => guarded(() => ask('item', withLines(RESULT_TEXT, run, st.lines, st.dropped))), true));
      }
      if (run.status === 'fail' || run.status === 'error') {
        parts.push(button('Create issue with planner', () => guarded(() => ask('new', withLines(ISSUE_TEXT, run, st.lines, st.dropped)))));
        if (run.uuid) parts.push(button('Ask planner about the failures', () => guarded(() => ask('item', withLines(ASK_TEXT, run, st.lines, st.dropped)))));
      }
    }
    actions.replaceChildren(...parts);
  }

  const droppedText = () => `${st.dropped} earlier lines not shown`;

  /* change-a4efecdd (FR-04): adds lines below the shown ones and drops the oldest above KEEP_LINES */
  function appendLines(lines) {
    if (!lines.length) return;
    if (!st.lines.length) output.replaceChildren();
    const noted = st.dropped > 0;
    const before = st.dropped;
    take([...st.lines, ...lines]);
    st.dropped += before;
    output.append(...lines.slice(-KEEP_LINES).map(lineNode));
    if (st.dropped) {
      if (noted) output.firstElementChild.textContent = droppedText();
      else output.prepend(el('div', 'muted', droppedText()));
      while (output.children.length > st.lines.length + 1) output.children[1].remove();
    }
  }

  function lineNode(text) {
    return el('div', /\b(FAILED|ERROR|Error)\b/.test(text) ? 'err' : text.startsWith('$ ') ? 'muted' : null, text);
  }

  function drawRuns() {
    const list = st.data.runs;
    if (!list.length) { runsBox.replaceChildren(el('div', 'muted small', 'No test runs.')); return; }
    const table = el('table');
    const thead = el('thead');
    const hr = el('tr');
    for (const h of ['When', 'Target', 'Level', 'Status', 'Summary']) hr.append(el('th', null, h));
    thead.append(hr);
    const body = el('tbody');
    for (const r of list) {
      const tr = el('tr', 'tests-run');
      tr.dataset.id = r.id;
      const st2 = el('td');
      st2.append(chip(r.status, STATUS_CLASS[r.status], STATE_TIP[r.status]));
      tr.append(el('td', 'small', when(r.started)), el('td', null, r.target), el('td', null, r.level || r.kind || ''), st2,
                el('td', 'small', countsText(r)));
      tr.addEventListener('click', () => guarded(async () => {
        const rec = await api.get(`/api/tests/runs/${encodeURIComponent(r.id)}`);
        showRun(rec);
        st.gone = '';
        drawHead();
        drawOutput();
        drawForm();
      }));
      body.append(tr);
    }
    table.append(thead, body);
    runsBox.replaceChildren(table);
  }

  function draw() {
    if (!st.data) return;
    drawHead();
    drawSteps();
    drawForm();
    drawOutput();
    drawRuns();
  }

  async function startRun() {
    st.early = [];  // change-a4efecdd (FR-04): a short run can end before the answer arrives
    try {
      const res = await api.post('/api/tests/run', { uuid: st.uuid || null, target: st.target, level: st.level, targets: targetList() });
      st.shown = res.run;
      take([]);
      st.final = false;
      st.picked = null;
      st.gone = '';
    } finally {
      const early = st.early;
      st.early = null;
      early.forEach(onOutput);
    }
    await load();
  }

  async function cancelRun() {
    if (!window.confirm('Cancel the test run? Its processes are ended.')) return;
    await api.post('/api/tests/cancel', {});
    await load();
  }

  function onOutput(data) {
    if (!data || !api.active()) return;
    if (st.early) { st.early.push(data); return; }
    if (!st.shown || st.shown.id !== data.run) {
      if (!st.picked && st.data && st.data.active && st.data.active.id === data.run) st.shown = st.data.active;
      else { if (data.ended) guarded(load); return; }
    }
    if (!st.final) appendLines(data.lines || []);
    output.scrollTop = output.scrollHeight;
    if (data.ended) guarded(load);
  }
  api.on('tests.output', onOutput);

  api.on('state', data => {
    if (!api.active()) return;
    const areas = (data && data.areas) || [];
    if (!areas.some(a => ['workspace', 'engine', 'config'].includes(a))) return;
    // the targets field keeps its text while it has the focus: no redraw then
    const redo = () => { if (api.active() && !(document.activeElement && document.activeElement.id === 'testTargets')) guarded(load); };
    if (interacting()) afterInteraction(redo); else redo();
  });

  await guarded(load);
}
