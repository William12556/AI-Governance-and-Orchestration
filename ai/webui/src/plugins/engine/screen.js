/*
  Engine screen (design-7d400678 §7.5, §7.13, §12.0; requirements FR-09;
  change-4ada53af FR-03), after the prototype's vEngine.

  Status card (status, task, iteration, worker and reviewer, an override
  marked 'override', context budget); start card (the ready item picker, the
  run type, worker and reviewer pickers defaulting to the roles, with the
  models of the role's provider from GET /api/chat/models; Start run, Stop
  and Reset, Stop and Reset confirmed with window.confirm); the outcome: SHIP
  offers 'Review and accept' (POST /api/reviews, then the item's planner
  session on the review card); BLOCKED shows BLOCKED.md and 'Return to stage'
  with a picker of the stages before the loop stage, which opens the item's
  session and sends the revision request; a stopped run shows STOPPED.md.
  The current or selected run: gate table (rows iterations, columns the loop
  stage's gates in manifest order, then other gates found in the log;
  change-9d647a8e FR-09), the log with All, Worker, Reviewer and Gates filters and Follow,
  streamed by engine.log events while the run is live; 'Ask planner about
  this run' opens the item's session (the project session without an item)
  and sends the run's summary (a button only, FR-09-07). Run history table.

  Log filter markers: a line whose message starts 'phase start phase=WORKER'
  begins the worker part, 'phase start phase=REVIEWER' the reviewer part;
  'work phase rc=', 'review phase rc=' and 'loop iteration' end it; lines
  without the log's time prefix belong to the line before. Gates: the
  messages that start with 'gate='.

  change-a0ffeb1d (FR-02): an audit-index.md left in the engine state is
  announced next to Start run, and Start run then asks first.

  change-a4efecdd (FR-02): api.params.run selects that run as a click in the
  history does, once per opening; a run that is not listed or cannot be read
  is named in one line above the default view.

  change-3a3db5d6 (FR-04): api.params.uuid selects that work item in the task
  picker, once per opening; an item that is not ready is named in one line.
  Nothing starts. badge(api) shows a running, blocked or shipped run.

  change-78bead3c (FR-05): 'Review and accept' is offered only while the
  item's acceptance awaits approval (accept_open); a BLOCKED audit run has no
  'Return to stage'. (FR-07): the run history shows the HISTORY_ROWS newest
  runs and the selected one; a button below shows all.

  Prototype-only controls are not built (design §7.13).
  Actions run through runBusy; text is set with textContent only; no inline
  script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const INDEX_LEFT = 'audit-index.md is in the engine state: a run now uses the audit recipes. Reset the engine for a normal run.';
const AUDIT_TASK = /^audit-.+-task\.md$/;  // change-78bead3c (FR-05): as services/items.py audit_run
const LINE = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+ [A-Z]+ (.*)$/;
const KEEP_LINES = 5000;
const HISTORY_ROWS = 10;  // change-78bead3c (FR-07)
const ASK_LINES = 40;
const STATUS_CLASS = { running: 's-run', ship: 's-done', blocked: 's-blocked', stopped: 's-blocked' };
const STATUS_LABEL = { ship: 'SHIP', blocked: 'BLOCKED' };
const OUTCOME_CLASS = { SHIPPED: 's-done', running: 's-run' };
const FILTERS = [['all', 'All'], ['worker', 'Worker'], ['reviewer', 'Reviewer'], ['gate', 'Gates']];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/* tip: change-a4efecdd (FR-03): the chip's help text id, or nothing for an unknown state */
function chip(text, className, tip) {
  const node = el('span', `chip ${className || ''}`.trim(), text);
  if (tip) node.dataset.tip = tip;
  return node;
}

/* change-a4efecdd (FR-03) */
const STATE_TIP = { idle: 'engine.state-idle', running: 'engine.state-running', ship: 'engine.state-ship',
  blocked: 'engine.state-blocked', stopped: 'engine.state-stopped', ended: 'engine.state-ended', unknown: 'engine.state-unknown' };
const outcomeTip = o => ({ running: 'engine.state-running', SHIPPED: 'engine.state-ship', BLOCKED: 'engine.state-blocked',
  stopped: 'engine.state-stopped' }[o] || (/^rc=/.test(o || '') ? 'engine.state-ended' : null));

function button(label, className, onClick) {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', () => onClick(b));
  return b;
}

/* change-9d647a8e (FR-09): the gate table's columns: the loop stage's gates in manifest order
   (GET /api/engine/ loop_gates), then any other gate name found in the log, in log order. */
export function gateColumns(manifestGates, gates) {
  const names = [...(Array.isArray(manifestGates) ? manifestGates : [])];
  for (const g of gates) if (!names.includes(g.gate)) names.push(g.gate);
  return names;
}

/* The filter class of each log line: worker, reviewer or null; gate lines are marked separately. */
export function classify(lines) {
  let phase = null;
  return lines.map(line => {
    const m = LINE.exec(line);
    if (!m) return { phase, gate: false };
    const msg = m[1];
    if (msg.startsWith('phase start phase=WORKER')) phase = 'worker';
    else if (msg.startsWith('phase start phase=REVIEWER')) phase = 'reviewer';
    const own = { phase, gate: msg.startsWith('gate=') };
    if (msg.startsWith('work phase rc=') || msg.startsWith('review phase rc=') || msg.startsWith('loop iteration')) phase = null;
    return own;
  });
}

export function filterLines(lines, filter) {
  if (filter === 'all') return lines;
  const marks = classify(lines);
  return lines.filter((_, i) => (filter === 'gate' ? marks[i].gate : marks[i].phase === filter));
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar */
const BADGES = { running: { text: '●', alert: false, label: 'run in progress' },
  blocked: { text: '!', alert: true, label: 'run blocked' }, ship: { text: '✓', alert: false, label: 'run shipped' } };

export async function badge(api) {
  return BADGES[(await api.get('/api/dashboard/')).engine.status] || null;
}

export async function render(api) {
  const root = api.element;
  const ui = {
    status: null, runs: [], models: null, view: null,  // view: selected run id or null (current)
    run: null, lines: [], from: 0, filter: 'all', follow: true,
    pick: { task: '', worker: '', reviewer: '', stage: '' }, error: '', drawn: null,
    wanted: (api.params && api.params.run) || null, gone: '', reveal: false,  // change-a4efecdd (FR-02)
    allRuns: false,  // change-78bead3c (FR-07): the whole run history, until the screen is opened anew
    wantedTask: (api.params && api.params.uuid) || null, notReady: '',  // change-3a3db5d6 (FR-04)
  };

  async function loadStatus() {
    try {
      ui.status = await api.get('/api/engine/');
      ui.error = '';
    } catch (e) {
      ui.error = `Engine status could not be loaded: ${e.message}`;
    }
  }

  async function loadRuns() {
    try { ui.runs = (await api.get('/api/engine/runs')).runs; } catch { ui.runs = []; }
  }

  async function loadModels() {
    try { ui.models = await api.get('/api/chat/models'); } catch { ui.models = { providers: [] }; }
  }

  function shownId() {
    return ui.view || (ui.status && ui.status.current_run) || null;
  }

  async function loadRun() {
    const id = shownId();
    if (!id) { ui.run = null; ui.lines = []; ui.from = 0; return; }
    try {
      const out = await api.get(`/api/engine/runs/${encodeURIComponent(id)}`);
      ui.run = out;
      ui.lines = out.log;
      ui.from = out.from;
    } catch {
      ui.run = null; ui.lines = []; ui.from = 0;
    }
  }

  const pickRun = id => { ui.view = id === (ui.status && ui.status.current_run) ? null : id; };

  async function refresh() {
    await Promise.all([loadStatus(), loadRuns()]);
    if (ui.wanted && ui.status) {  // change-a4efecdd (FR-02): once, so a later choice of the operator stays
      const id = ui.wanted;
      ui.wanted = null;
      if (ui.runs.some(r => r.id === id)) pickRun(id);
      await loadRun();
      if (shownId() === id && ui.run) ui.reveal = true;
      else {
        ui.gone = `Run ${id} is no longer available`;
        ui.view = null;
        await loadRun();
      }
    } else await loadRun();
    if (ui.wantedTask && ui.status) {  // change-3a3db5d6 (FR-04): once, so a later choice of the operator stays
      const uuid = ui.wantedTask;
      ui.wantedTask = null;
      if (ui.status.ready.some(r => r.uuid === uuid)) ui.pick.task = uuid;
      else ui.notReady = `Work item ${uuid} is not ready to run`;
    }
    redraw();
  }

  function redraw() {
    if (api.active && !api.active()) return;
    if (interacting()) { afterInteraction(redraw); return; }
    const key = JSON.stringify([ui.status, ui.runs, ui.models, ui.view, ui.run && ui.run.run, ui.run && ui.run.gates,
      ui.lines.length, ui.from, ui.filter, ui.follow, ui.error, ui.gone, ui.notReady, ui.reveal, ui.allRuns]);
    if (key === ui.drawn) return;
    ui.drawn = key;
    draw();
  }

  /* --- status card --- */
  function modelLine(role) {
    const s = ui.status;
    const over = s.overrides && s.overrides[role];
    const live = s.engine.status === 'running' || s.engine.status === 'stopped';
    const span = el('span', 'small');
    const r = s.roles[role];
    const text = over && live ? over : (r ? `${r.provider}:${r.model}` : '—');
    span.append(el('code', '', text));
    if (over && live) span.append(' ', chip('override', 's-current', 'engine.override'));
    return span;
  }

  function statusCard() {
    const s = ui.status, e = s.engine;
    const card = el('div', 'card');
    const kv = el('div', 'kv');
    const st = el('span');
    st.append(chip(STATUS_LABEL[e.status] || e.status, STATUS_CLASS[e.status], STATE_TIP[e.status]));
    if (s.stopping && e.status === 'running') st.append(' ', el('span', 'muted small', 'stop requested'));
    const max = s.max_iterations ? ` / ${s.max_iterations}` : '';
    kv.append(el('span', 'muted', 'Status'), st,
      el('span', 'muted', 'Task'), el('span', 'small', e.task_ref || '—'),
      el('span', 'muted', 'Iteration'), el('span', '', `${e.iteration ?? '—'}${max}`),
      el('span', 'muted', 'Worker'), modelLine('worker'),
      el('span', 'muted', 'Reviewer'), modelLine('reviewer'));
    card.append(kv);
    const b = s.budget;
    card.append(el('div', 'lbl engine-budget', b.present
      ? `Context budget ${b.initial_pct === null || b.initial_pct === undefined ? b.status : `${b.initial_pct} % (${b.status})`}`
      : 'Context budget: no report'));
    return card;
  }

  /* --- start card --- */
  function modelPicker(role, running) {
    const sel = el('select');
    sel.setAttribute('aria-label', `${role} model`);
    const r = ui.status.roles[role];
    sel.append(new Option(r ? `${r.provider}:${r.model} (Settings)` : '(Settings)', ''));
    const provider = r && ui.models ? (ui.models.providers || []).find(p => p.name === r.provider) : null;
    for (const m of (provider && provider.usable ? provider.models : [])) {
      if (r && m === r.model) continue;
      sel.append(new Option(`${r.provider}:${m}`, m));
    }
    sel.value = ui.pick[role];
    if (sel.value !== ui.pick[role]) ui.pick[role] = '';
    sel.disabled = running;
    sel.addEventListener('change', () => { ui.pick[role] = sel.value; });
    return sel;
  }

  function startCard() {
    const s = ui.status, running = s.engine.status === 'running';
    const card = el('div', 'card');
    const kv = el('div', 'kv');
    const task = el('select');
    task.id = 'engineTask';
    if (!s.ready.length) task.append(new Option('No work item is ready', ''));
    for (const r of s.ready) task.append(new Option(`${r.uuid} · ${r.title || r.task}`, r.uuid));
    if (!s.ready.some(r => r.uuid === ui.pick.task)) ui.pick.task = s.ready.length ? s.ready[0].uuid : '';
    task.value = ui.pick.task;
    task.disabled = running || !s.ready.length;
    task.addEventListener('change', () => { ui.pick.task = task.value; ui.notReady = ''; });
    const taskLabel = el('label', 'muted', 'Task');
    taskLabel.htmlFor = 'engineTask';
    const chosen = s.ready.find(r => r.uuid === ui.pick.task);
    const rt = el('span', 'small');
    rt.append(`${chosen ? chosen.run_type : s.run_type.name} `,
      el('span', 'muted', `(${s.run_type.worker} / ${s.run_type.reviewer}; audits start from the Audits screen)`));
    kv.append(taskLabel, task, el('span', 'muted', 'Run type'), rt,
      el('span', 'muted', 'Worker'), modelPicker('worker', running),
      el('span', 'muted', 'Reviewer'), modelPicker('reviewer', running));
    card.append(kv);
    const err = el('div', 'err small');
    const start = button('Start run', 'b p', b => runBusy(b, async () => {
      err.textContent = '';
      if (s.audit_index_left && !window.confirm(`${INDEX_LEFT}\n\nStart the run with the audit recipes?`)) return;
      const body = { uuid: ui.pick.task };
      if (ui.pick.worker) body.worker_model = ui.pick.worker;
      if (ui.pick.reviewer) body.reviewer_model = ui.pick.reviewer;
      try {
        await api.post('/api/engine/start', body);
        ui.view = null;
        await refresh();
      } catch (e) { err.textContent = `Start: ${e.message}`; }
    }));
    start.disabled = running || !s.ready.length;
    const stop = button('Stop', 'b', b => {
      if (!window.confirm('Stop the engine run? It ends at its next check point and keeps its state.')) return;
      runBusy(b, async () => {
        err.textContent = '';
        try { await api.post('/api/engine/stop', {}); await refresh(); } catch (e) { err.textContent = `Stop: ${e.message}`; }
      });
    });
    stop.disabled = !running;
    const reset = button('Reset', 'b', b => {
      if (!window.confirm('Reset the engine state? This clears the run state (--mode reset); logs are kept.')) return;
      runBusy(b, async () => {
        err.textContent = '';
        try { await api.post('/api/engine/reset', {}); await refresh(); } catch (e) { err.textContent = `Reset: ${e.message}`; }
      });
    });
    reset.disabled = running;
    const row = el('div', 'row engine-actions');
    row.append(start, stop, reset);
    if (s.audit_index_left) row.append(el('span', 'alert notice small', INDEX_LEFT));  // change-a0ffeb1d (FR-02)
    card.append(row, err, el('div', 'note',
      'Model choices here override the Settings roles for one run (--worker-model, --reviewer-model). '
      + 'Stop ends the run at its next check point and keeps its state; if it has not ended 60 seconds later it is forced. '
      + 'Reset clears the state (--mode reset).'));
    return card;
  }

  /* --- outcome --- */
  function outcomeCard() {
    const s = ui.status, e = s.engine, it = s.item;
    const card = el('div', 'card engine-outcome');
    const err = el('div', 'err small');
    if (e.status === 'ship' && it && s.accept_stage && s.accept_open !== false) {
      const head = el('div');
      head.append(el('strong', 'ok', 'SHIP. '), `Stage ${s.accept_stage} awaits operator approval.`);
      const review = button('Review and accept', 'b p', b => runBusy(b, async () => {
        err.textContent = '';
        try {
          const out = await api.post('/api/reviews', { uuid: it.uuid, stage: s.accept_stage });
          const focus = out && out.review && out.review.id ? { review: out.review.id } : undefined;
          if (api.openPlannerSession) await api.openPlannerSession(it.uuid, focus);
        } catch (x) { err.textContent = `Review and accept: ${x.message}`; }
      }));
      const git = button('Review changes in git', 'b', () => api.open('git'));
      const row = el('div', 'row');
      row.append(review, git);
      card.append(head, row, err);
      return card;
    }
    if (e.status === 'blocked') {
      card.append(el('strong', 'err', 'BLOCKED. '), el('span', 'muted small', 'BLOCKED.md'),
        el('pre', 'code engine-text', e.blocked_detail || ''));
      const audit = AUDIT_TASK.test(String(e.task_file || e.task_ref || '').split('/').pop());
      if (it && s.stages_before.length && !audit) {
        const sel = el('select');
        sel.setAttribute('aria-label', 'Stage to return to');
        for (const st of s.stages_before) sel.append(new Option(st, st));
        if (!s.stages_before.includes(ui.pick.stage)) ui.pick.stage = s.stages_before[s.stages_before.length - 1];
        sel.value = ui.pick.stage;
        sel.addEventListener('change', () => { ui.pick.stage = sel.value; });
        const back = button('Return to stage', 'b p', b => runBusy(b, async () => {
          err.textContent = '';
          const text = `The engine run ended BLOCKED. Propose the revision of the ${ui.pick.stage} document that resolves this:\n\n${e.blocked_detail || ''}`;
          try { await api.openPlannerSession(it.uuid, { send: text }); } catch (x) { err.textContent = `Return to stage: ${x.message}`; }
        }));
        const row = el('div', 'row');
        row.append(back, sel);
        card.append(row, err);
      }
      return card;
    }
    if (e.status === 'stopped') {
      card.append(el('strong', '', 'Stopped. '), el('span', 'muted small', 'STOPPED.md'),
        el('pre', 'code engine-text', e.stopped_detail || ''));
      return card;
    }
    return null;
  }

  /* --- run view --- */
  function gateTable(gates) {
    if (!gates.length) return el('div', 'muted small', 'No gate results.');
    const names = gateColumns(ui.status && ui.status.loop_gates, gates);  // change-9d647a8e (FR-09)
    const iterations = [...new Set(gates.map(g => g.iteration))];
    const table = el('table');
    const head = el('tr');
    head.append(el('th', '', 'Iteration'), ...names.map(n => el('th', '', n)));
    const thead = el('thead');
    thead.append(head);
    const body = el('tbody');
    for (const n of iterations) {
      const tr = el('tr');
      tr.append(el('td', '', n ?? '—'));
      for (const g of names) {
        const found = gates.filter(x => x.iteration === n && x.gate === g).pop();
        const td = el('td');
        if (found) td.append(chip(found.result, /^(PASS|SHIP)$/.test(found.result) ? 's-done'
          : /^(FAIL|REVISE)$/.test(found.result) ? 's-blocked' : '', 'engine.gate-result'));
        else td.append(el('span', 'muted', '—'));
        tr.append(td);
      }
      body.append(tr);
    }
    table.append(thead, body);
    return table;
  }

  function askText(run) {
    const last = ui.lines.slice(-ASK_LINES).join('\n');
    return 'Explain this engine run. Do not propose changes while it is running.\n\n'
      + `Run: ${run.id}\nOutcome: ${run.outcome}\nIterations: ${run.iterations}\n\nLast ${ASK_LINES} log lines:\n\n${last}`;
  }

  function runSection() {
    const out = [];
    const run = ui.run && ui.run.run;
    const head = el('div', 'row between engine-runhead');
    const h = el('h2', '', ui.view ? `Run ${ui.view} ` : 'Current run ');
    if (run) h.append(chip(run.outcome, OUTCOME_CLASS[run.outcome] || (run.outcome === 'BLOCKED' ? 's-blocked' : ''), outcomeTip(run.outcome)));
    const actions = el('div', 'row');
    const err = el('span', 'err small');
    if (run) {
      actions.append(button('Ask planner about this run', 'b sm', b => runBusy(b, async () => {
        err.textContent = '';
        const uuid = run.task ? (/-([0-9a-f]{8})-/.exec(run.task.split('/').pop()) || [])[1] || null : null;
        try { await api.openPlannerSession(uuid, { send: askText(run) }); } catch (x) { err.textContent = `Ask planner: ${x.message}`; }
      })));
    }
    if (ui.view) actions.append(button('Back to current run', 'b sm', () => { ui.view = null; refresh(); }));
    actions.append(err);
    head.append(h, actions);
    out.push(head);
    out.push(el('h2', '', 'Gates'));
    const gcard = el('div', 'card');
    gcard.append(gateTable((ui.run && ui.run.gates) || []));
    out.push(gcard);

    const loghead = el('div', 'row between');
    const lh = el('h2', '', 'Log ');
    lh.append(el('span', 'muted small', run ? run.log : 'no run'));
    const seg = el('div', 'seg sm');
    for (const [k, label] of FILTERS) {
      const b = button(label, ui.filter === k ? 'on' : '', () => { ui.filter = k; redraw(); });
      b.setAttribute('aria-pressed', String(ui.filter === k));
      seg.append(b);
    }
    const follow = el('label', 'small');
    const box = el('input');
    box.type = 'checkbox';
    box.checked = ui.follow;
    box.addEventListener('change', () => { ui.follow = box.checked; if (ui.follow) scrollLog(); });
    follow.append(box, ' Follow');
    const tools = el('div', 'row');
    tools.append(seg, follow);
    loghead.append(lh, tools);
    out.push(loghead);
    const log = el('pre', 'engine-log');
    log.id = 'engineLog';
    const shown = filterLines(ui.lines, ui.filter);
    log.textContent = shown.length ? shown.join('\n') : 'No log lines.';
    out.push(log);
    return out;
  }

  function scrollLog() {
    const log = root.querySelector('#engineLog');
    if (log) log.scrollTop = log.scrollHeight;
  }

  function historyCard() {
    const card = el('div', 'card');
    if (!ui.runs.length) { card.append(el('div', 'muted small', 'No runs yet.')); return card; }
    const table = el('table');
    const head = el('tr');
    head.append(...['Started', 'Task', 'Type', 'Outcome', 'Iterations', 'Worker / reviewer'].map(t => el('th', '', t)));
    const thead = el('thead');
    thead.append(head);
    const body = el('tbody');
    // change-78bead3c (FR-07): a selected older run stays in the list
    for (const r of ui.runs.filter((x, i) => ui.allRuns || i < HISTORY_ROWS || x.id === shownId())) {
      const tr = el('tr', `click ${r.id === shownId() ? 'sel' : ''}`.trim());
      const outcome = el('td');
      outcome.append(chip(r.outcome, OUTCOME_CLASS[r.outcome] || (r.outcome === 'BLOCKED' ? 's-blocked' : ''), outcomeTip(r.outcome)));
      const models = el('td', 'small');
      models.append(el('code', '', r.models ? `${r.models.worker} / ${r.models.reviewer}` : '—'));
      tr.append(el('td', 'small', r.started), el('td', 'small', r.task || '—'), el('td', 'small', r.run_type || r.mode || '—'),
        outcome, el('td', '', r.iterations), models);
      tr.tabIndex = 0;
      tr.dataset.run = r.id;
      const pick = () => { pickRun(r.id); ui.gone = ''; refresh(); };
      tr.addEventListener('click', pick);
      tr.addEventListener('keydown', ev => { if (ev.key === 'Enter') pick(); });
      body.append(tr);
    }
    table.append(thead, body);
    card.append(table);
    if (ui.runs.length > HISTORY_ROWS) {
      const row = el('div', 'row');
      row.append(button(ui.allRuns ? `Show the newest ${HISTORY_ROWS}` : `Show all runs (${ui.runs.length})`, 'b sm',
        () => { ui.allRuns = !ui.allRuns; redraw(); }));
      card.append(row);
    }
    return card;
  }

  function draw() {
    if (!ui.status) {
      root.replaceChildren(el('h1', '', 'Engine'), el('p', 'err', ui.error || 'Loading…'));
      return;
    }
    const grid = el('div', 'grid');
    grid.append(statusCard(), startCard());
    const parts = [el('h1', '', 'Engine'), grid];
    if (ui.error) parts.push(el('p', 'err', ui.error));
    if (ui.notReady) parts.splice(1, 0, el('div', 'alert notice small', ui.notReady));  // change-3a3db5d6 (FR-04)
    if (ui.gone) parts.splice(1, 0, el('div', 'alert notice small', ui.gone));  // change-a4efecdd (FR-02)
    const outcome = outcomeCard();
    if (outcome) parts.push(outcome);
    parts.push(...runSection(), el('h2', '', 'Run history'), historyCard());
    const page = el('div', 'engine-screen');
    page.append(...parts);
    root.replaceChildren(page);
    if (ui.follow) scrollLog();
    if (ui.reveal) {  // change-a4efecdd (FR-02): the row of the run a link named
      ui.reveal = false;
      const row = [...root.querySelectorAll('tr')].find(tr => tr.dataset.run === shownId());
      if (row) row.scrollIntoView({ block: 'nearest' });
    }
  }

  /* engine.log: lines of the current run, each once (from: index of the first line) */
  function onLog(data) {
    if (!data || !ui.status || ui.view) return;
    if (data.run !== ui.status.current_run) { refresh(); return; }
    const have = ui.from + ui.lines.length;
    if (data.from > have) { refresh(); return; }
    const fresh = data.lines.slice(have - data.from);
    if (!fresh.length) return;
    ui.lines = ui.lines.concat(fresh);
    if (ui.lines.length > KEEP_LINES) {
      ui.from += ui.lines.length - KEEP_LINES;
      ui.lines = ui.lines.slice(-KEEP_LINES);
    }
    redraw();
  }

  api.on('engine.log', onLog);
  api.on('state', data => {
    const areas = (data && data.areas) || [];
    if (areas.includes('config')) loadModels().then(refresh);
    else if (areas.some(a => ['engine', 'workspace', 'git'].includes(a))) refresh();
  });
  await loadModels();
  await refresh();
}
