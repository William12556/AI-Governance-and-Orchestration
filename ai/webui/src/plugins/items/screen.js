/*
  Work items screen (design-7d400678 §7.1 v1.3; requirements FR-06-02 to FR-06-04,
  FR-01-08; change-1577d969).
  Table of work items with search, stage filter and "Show closed"; sorted by
  current stage in manifest order (complete last), then last activity, newest
  first. Selecting a row shows the details panel below the table. Re-fetched on state events, keeping search, filter and
  selection. api.params: {stage} sets the filter, {uuid} selects an item.
  Document paths in the details panel open the Documents screen
  (change-b82c3087).
  List and details are divided by a draggable divider (change-7517d2b2).
  change-b6ea5352 (FR-08): the details area has a 'Planner session' button
  that opens the item's planner session in the chat region
  (api.openPlannerSession).
  change-b93e1a9b: the details are drawn from the list response, so a list
  response is applied only when it belongs to the latest list request
  (FR-11); the details heading stays visible while the details scroll and
  the selected row is centred in the list when the details open or the
  selection changes (FR-12).
  change-6e97d1c0 (FR-07): the stage table row of each stage in the item's
  approvals (none for a closed item) has 'Review and approve': it posts
  /api/reviews and opens the item's planner session, where the review card
  is shown, with the chat region shown (api.openPlannerSession). The
  approval itself is the card's Approve; nothing is approved here.
  Amendment 1: the accept row offers it when the server lists accept in
  the item's approvals (a SHIP whose run names the item).
  change-94f50b11: Review and approve and Planner session run through
  runBusy (FR-01); Review and approve opens the session with focus {review}
  on the opened card (FR-04). A state event redraws only when the data
  changed, and not while interacting() (FR-02).
  Text is set with textContent only; no inline script or style (CSP).
  change-347c1afe (FR-02): a queued redraw draws nothing once another screen
  is shown (api.active()).
  change-9d647a8e (FR-06): parity with the prototype's vItems: a Planner
  session column (GET /api/chat/sessions: message count and last use), stage
  filter options with counts, a 'New work item' button (api.openSession
  ('new')), the sort note, and a stage table with Owner, evidence or gates,
  state and actions and a current-stage note (GET /api/items/stages).
  Controls carry data-tip ids of the help catalogue (FR-02).
  (FR-07): the details list Engine runs, Audit reports and Test runs of the
  item (GET /api/items/activity?uuid=): a run opens the Engine screen, a
  report the Documents screen, a test run the Tests screen at the item.
  change-3a3db5d6 (FR-06): the stage table offers the next step of a stage:
  'Open' (session and document), 'Write with planner' (sends the request to
  the item's session), 'Start run' and 'Open engine' (the Engine screen;
  nothing starts here) or the pause of the task register. The Documents card
  lists the related documents (GET /api/items/related?uuid=).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { splitPane } from '/static/split.js';
import { runBusy, interacting, afterInteraction } from '/static/busy.js';  // change-94f50b11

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

/* change-a4efecdd (FR-03): tips of the stage states, engine outcomes and audit states */
const STATE_TIP = { done: 'items.state-done', current: 'items.state-current', pending: 'items.state-pending' };
const AUDIT_TIP = { open: 'audit.state-open', closed: 'audit.state-closed' };
const outcomeTip = o => ({ running: 'engine.state-running', SHIPPED: 'engine.state-ship', BLOCKED: 'engine.state-blocked',
  stopped: 'engine.state-stopped' }[o] || (/^rc=/.test(o || '') ? 'engine.state-ended' : null));

/* change-9dac8a16 (FR-09): the class of a run's result, as on the Engine screen */
const OUTCOME_CLASS = { SHIPPED: 's-done', running: 's-run' };

const CHIP_CLASS = { done: 's-done', current: 's-current' };

function ago(iso) {
  if (!iso) return '—';
  const ms = Date.now() - new Date(iso).getTime();
  if (Number.isNaN(ms)) return iso;
  const min = Math.max(0, Math.floor(ms / 60000));
  if (min < 1) return 'just now';
  if (min < 60) return `${min} min ago`;
  const h = Math.floor(min / 60);
  if (h < 24) return `${h} h ago`;
  return `${Math.floor(h / 24)} d ago`;
}

function chips(item) {
  const pipe = el('span', 'pipe');
  item.chips.forEach((c, i) => {
    if (i) pipe.append(el('span', 'arrow', '›'));
    pipe.append(chip(c.stage + (c.state === 'done' ? ' ✓' : ''), CHIP_CLASS[c.state], `stage.${c.stage}`));
  });
  return pipe;
}

function nextAction(item) {
  const na = item.next_action;
  return na.who ? `${na.who}: ${na.what}` : na.what;
}

/* change-6e97d1c0 (FR-07): open a review card for a stage, then the item's planner session */
function reviewButton(api, item, stage) {
  const box = el('span', 'row');
  const err = el('span', 'err small');
  const b = el('button', 'b sm p', 'Review and approve');
  b.type = 'button';
  b.dataset.tip = 'items.review-and-approve';  // change-9d647a8e (FR-02)
  b.title = `Open a review card for the ${stage} stage of ${item.uuid} in its planner session`;
  // change-94f50b11 (FR-01): busy at once, one request; (FR-04) the opened card is centred
  b.addEventListener('click', () => runBusy(b, async () => {
    err.textContent = '';
    try {
      const out = await api.post('/api/reviews', { uuid: item.uuid, stage });
      const focus = out && out.review && out.review.id ? { review: out.review.id } : undefined;
      if (api.openPlannerSession) await api.openPlannerSession(item.uuid, focus);
    } catch (e) {
      err.textContent = `Review and approve: ${e.message}`;
    }
  }));
  box.append(b, err);
  return box;
}

/* change-3a3db5d6 (FR-06): a button of the stage table; its error stands next to it */
function stageButton(label, tip, name, fn) {
  const box = el('span', 'row');
  const err = el('span', 'err small');
  const b = el('button', 'b sm', label);
  b.type = 'button';
  b.dataset.tip = tip;
  b.addEventListener('click', () => runBusy(b, async () => {
    err.textContent = '';
    try { await fn(); } catch (e) { err.textContent = `${name}: ${e.message}`; }
  }));
  box.append(b, err);
  return box;
}

/* change-3a3db5d6 (FR-06): the actions of one stage. si: its entry of /api/items/stages, docs: its documents,
   later: it comes after the item's current stage. Nothing is started, approved or written here. */
function stageActions(api, item, stage, si, docs, later) {
  const out = [];
  const current = docs.find(d => !d.closed);
  if (si.evidence && current) {
    out.push(stageButton('Open', 'items.stage-open', 'Open', async () => {
      await api.openPlannerSession(item.uuid);
      api.open('docs', { path: current.path });
    }));
  }
  if (si.evidence && !docs.length && !item.closed) {
    const box = stageButton('Write with planner', 'items.write-with-planner', 'Write with planner', () =>
      api.openPlannerSession(item.uuid, { send: `Draft the ${si.document || stage} document for this work item with propose_document.` }));
    if (later) {
      box.children[0].disabled = true;
      box.children[0].title = `Write the ${item.current_stage} document first`;
    }
    out.push(box);
  }
  if (si.owner === 'loop' && stage === item.current_stage) {
    const paused = /^Paused \((.*)\)$/.exec(item.next_action.what);
    if (paused) out.push(el('span', 'muted small', `paused (${paused[1]}): resume in the task register`));
    if (item.next_action.who === 'Engine' && item.next_action.what === 'run the loop') {
      out.push(stageButton('Start run', 'items.start-run', 'Start run', () => api.open('engine', { uuid: item.uuid })));
    }
    if (item.engine && ['running', 'blocked', 'stopped'].includes(item.engine.status)) {
      out.push(stageButton('Open engine', 'items.open-engine', 'Open engine', () => api.open('engine')));
    }
  }
  return out;
}

/* change-3a3db5d6 (FR-06): the related documents below the item's own; rel: the answer, {error} or null */
function relatedList(api, rel) {
  const box = el('div', 'gap-top');
  box.append(el('div', 'lbl', 'Related'));
  if (!rel) box.append(el('div', 'muted small', 'Loading…'));
  else if (rel.error) box.append(el('div', 'err small', rel.error));
  else if (!rel.documents.length) box.append(el('div', 'muted small', 'None.'));
  for (const path of (rel && rel.documents) || []) {
    const line = el('div', 'row between');
    line.append(el('code', 'small', path), stageButton('Open', 'items.related-open', 'Open', async () => {
      // the Documents view when Documents lists the path, else its text
      const listed = (await api.get('/api/docs/')).documents.some(d => d.path === path);
      api.open('docs', listed ? { path } : { related: path });
    }));
    box.append(line);
  }
  if (rel && rel.more) box.append(el('div', 'muted small', `… and ${rel.more} more`));
  return box;
}

/* change-b82c3087 (FR-06): a document path opens the Documents screen on that document */
function docLink(api, path) {
  const b = el('button', 'link');
  b.type = 'button';
  b.dataset.tip = 'items.doc-link';  // change-9d647a8e (FR-02)
  b.append(el('code', 'small', path));
  b.addEventListener('click', () => api.open('docs', { path }));
  return b;
}

/* change-9d647a8e (FR-07): a link button of the activity lists */
function actLink(label, tip, onClick) {
  const b = el('button', 'link', label);
  b.type = 'button';
  b.dataset.tip = tip;
  b.addEventListener('click', onClick);
  return b;
}

/* change-9d647a8e (FR-07): the Engine runs, Audit reports and Test runs cards of an item */
function activityCards(api, act) {
  const runs = el('div', 'card');
  runs.append(el('div', 'lbl', 'Engine runs'));
  const audits = el('div', 'card');
  audits.append(el('div', 'lbl', 'Audit reports'));
  const tests = el('div', 'card');
  tests.append(el('div', 'lbl', 'Test runs'));
  if (!act) {
    for (const c of [runs, audits, tests]) c.append(el('div', 'muted small', 'Loading…'));
    return [runs, audits, tests];
  }
  if (act.error) {
    for (const c of [runs, audits, tests]) c.append(el('div', 'err small', act.error));
    return [runs, audits, tests];
  }
  if (!act.runs.length) runs.append(el('div', 'muted small', 'No engine runs.'));
  for (const r of act.runs) {
    const line = el('div', 'row between');
    line.append(actLink(r.id, 'items.run-link', () => api.open('engine', { run: r.id })),
      el('span', 'row'));
    line.lastChild.append(el('span', 'muted small', ago(r.date)),
      chip(r.result || 'no result', OUTCOME_CLASS[r.result] || (r.result ? 's-blocked' : ''), outcomeTip(r.result)));
    runs.append(line);
  }
  // change-a4efecdd (FR-02): a report that the Audits screen lists opens there, any other in Documents
  if (!act.audits.length) audits.append(el('div', 'muted small', 'None.'));
  for (const a of act.audits) {
    const line = el('div', 'row between');
    const link = act.listed.has(a.path)
      ? actLink('', 'items.audit-report', () => api.open('audits', { report: a.path }))
      : actLink('', 'items.audit-link', () => api.open('docs', { path: a.path }));
    link.append(el('code', 'small', a.path));
    line.append(link, chip(a.status, a.status === 'closed' ? 's-done' : '', AUDIT_TIP[a.status]));
    audits.append(line);
  }
  if (!act.tests.length) tests.append(el('div', 'muted small', 'No test runs.'));
  for (const t of act.tests) {
    const line = el('div', 'row between');
    const counts = t.passed === null || t.passed === undefined ? 'no counts'
      : `${t.passed} passed, ${t.failed || 0} failed`;
    line.append(actLink(t.id, 'items.test-link', () => api.open('tests', { uuid: act.uuid, run: t.id })),
      el('span', 'muted small', `${counts} · ${ago(t.date)}`));
    tests.append(line);
  }
  return [runs, audits, tests];
}

/* change-9d647a8e (FR-06): the Planner session cell: message count and last use, or — */
function sessionInfo(sessions, uuid) {
  const s = (sessions || []).find(x => x.uuid === uuid);
  return s ? `${s.messages} msgs · ${ago(s.last_use)}` : '—';
}

function cell(content, className) {
  const td = el('td', className);
  if (content instanceof Node) td.append(content); else td.textContent = content;
  return td;
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar, the approvals of Waiting for you */
export async function badge(api) {
  const n = (await api.get('/api/dashboard/')).waiting.filter(w => w.kind === 'approval').length;
  return n ? { text: String(n), alert: true, label: `${n} to approve` } : null;
}

export async function render(api) {
  const root = api.element;
  const params = api.params || {};
  const view = { search: '', filter: 'all', showClosed: false, selected: null };
  if (params.stage) view.filter = params.stage === 'complete' ? 'complete' : params.stage;
  if (params.uuid) view.selected = params.uuid;
  let data = { items: [], warnings: [], stages: [] };
  let error = null;
  let listToken = 0;  // change-b93e1a9b (FR-11)
  let centred = null;  // change-b93e1a9b (FR-12): the selection last centred
  let drawn = null;    // change-94f50b11 (FR-02): JSON text of the list response last drawn
  let latest = null;   // the list response fetched last: {got, failed}

  /* ---------- controls ---------- */
  const search = el('input');
  search.type = 'search';
  search.placeholder = 'Search UUID or title';
  search.setAttribute('aria-label', 'Search UUID or title');
  search.dataset.tip = 'items.search';  // change-9d647a8e (FR-02)
  search.addEventListener('input', () => { view.search = search.value; draw(); });

  const filter = el('select');
  filter.id = 'itemFilter';
  filter.addEventListener('change', () => { view.filter = filter.value; draw(); });
  const filterLabel = el('label', 'muted small', 'Stage');
  filterLabel.htmlFor = 'itemFilter';

  const closed = el('input');
  closed.type = 'checkbox';
  closed.addEventListener('change', () => { view.showClosed = closed.checked; draw(); });
  const closedLabel = el('label', 'small');
  closedLabel.append(closed, document.createTextNode(' Show closed'));
  closedLabel.dataset.tip = 'items.show-closed';

  /* change-9d647a8e (FR-06): New work item opens a new planner session */
  const newItem = el('button', 'b p', 'New work item');
  newItem.type = 'button';
  newItem.dataset.tip = 'items.new-item';
  const newErr = el('span', 'err small');
  newItem.addEventListener('click', () => runBusy(newItem, async () => {
    newErr.textContent = '';
    try {
      await api.openSession('new');
    } catch (e) {
      newErr.textContent = `New work item: ${e.message}`;
    }
  }));

  const head = el('div', 'row between');
  const controls = el('div', 'row');
  controls.append(search, filterLabel, filter, closedLabel, newErr, newItem);
  head.append(el('h1', '', 'Work items'), controls);

  const tbody = el('tbody');
  const table = el('table');
  const thead = el('thead');
  const hr = el('tr');
  for (const h of ['UUID', 'Title', 'Stages', 'Next action', 'Planner session', 'Last activity']) hr.append(el('th', '', h));
  thead.append(hr);
  table.append(thead, tbody);
  const tableCard = el('div', 'card tscroll');
  tableCard.append(table);

  const status = el('div', 'note');
  // change-9d647a8e (FR-06): the sort note of the prototype; warnings stay in status
  const sortNote = el('div', 'note', 'Sorted by current stage in manifest order, then by last activity. Closed (complete) items are hidden unless shown. Last activity over 7 days is highlighted.');
  const details = el('div', 'details');
  let sessions = [];     // change-9d647a8e (FR-06): GET /api/chat/sessions entries
  let stageInfo = [];    // change-9d647a8e (FR-06): GET /api/items/stages, read once per render
  const activity = {};   // change-9d647a8e (FR-07): uuid -> item_activity result or {error}
  const related = {};    // change-3a3db5d6 (FR-06): uuid -> the related documents or {error}

  const page = el('div', 'fill');
  page.append(head, tableCard, status, sortNote, details);
  root.replaceChildren(page);
  splitPane(page, tableCard, details, 'items');  // change-7517d2b2; the status note stays with the list

  /* ---------- drawing ---------- */
  function rank(item) {
    const i = item.current_stage === null ? -1 : data.stages.indexOf(item.current_stage);
    return i < 0 ? data.stages.length : i;
  }

  function visible() {
    const q = view.search.trim().toLowerCase();
    return data.items
      .filter(i => view.showClosed || !i.closed)
      .filter(i => view.filter === 'all'
        || (view.filter === 'complete' ? i.current_stage === null : i.current_stage === view.filter))
      .filter(i => !q || i.uuid.includes(q) || (i.title || '').toLowerCase().includes(q))
      .sort((a, b) => rank(a) - rank(b)
        || (b.last_activity ? Date.parse(b.last_activity) : 0) - (a.last_activity ? Date.parse(a.last_activity) : 0)
        || a.uuid.localeCompare(b.uuid));
  }

  function drawFilter() {
    // change-9d647a8e (FR-06): each option with its count of work items
    const count = v => data.items.filter(i => v === 'complete' ? i.current_stage === null : i.current_stage === v).length;
    const options = [['all', `all (${data.items.length})`], ...data.stages.map(s => [s, `${s} (${count(s)})`]),
      ['complete', `complete (${count('complete')})`]];
    filter.replaceChildren(...options.map(([value, label]) => {
      const o = el('option', '', label);
      o.value = value;
      return o;
    }));
    if (!options.some(([value]) => value === view.filter)) view.filter = 'all';
    filter.value = view.filter;
  }

  function drawRows() {
    const rows = visible().map(item => {
      const tr = el('tr', `click${item.uuid === view.selected ? ' sel' : ''}`);
      tr.tabIndex = 0;
      tr.dataset.key = item.uuid;
      const pick = () => { view.selected = item.uuid; draw(); };
      tr.addEventListener('click', pick);
      tr.addEventListener('keydown', e => { if (e.key === 'Enter') pick(); });
      tr.append(
        cell(el('span', 'uuid', item.uuid)),
        cell(item.title),
        cell(chips(item)),
        cell(nextAction(item)),
        cell(sessionInfo(sessions, item.uuid), 'small muted'),  // change-9d647a8e (FR-06)
        cell(ago(item.last_activity), `small ${item.inactive ? 'stale' : 'muted'}`),
      );
      return tr;
    });
    if (!rows.length) {
      const tr = el('tr');
      const td = cell(error ? `Work items could not be loaded: ${error}` : 'No matching work items.', error ? 'err' : 'muted');
      td.colSpan = 6;
      tr.append(td);
      rows.push(tr);
    }
    tbody.replaceChildren(...rows);
    status.textContent = data.warnings.length ? data.warnings.join(' · ') : '';
  }

  function drawDetails() {
    const item = data.items.find(i => i.uuid === view.selected);
    if (!item) { details.replaceChildren(); return; }
    const h2 = el('h2', '', 'Details: ');
    h2.append(el('span', 'uuid', item.uuid), document.createTextNode(` ${item.title}`));
    if (item.path) h2.append(el('span', 'muted small', ` · path ${item.path}`));
    const head = el('div', 'row between dhead');  // change-b93e1a9b (FR-12): sticky heading
    head.append(h2);
    if (api.openPlannerSession) {  // change-b6ea5352 (FR-08)
      const planner = el('button', 'b sm', 'Planner session');
      planner.type = 'button';
      planner.title = `Open the planner chat session of ${item.uuid}`;
      planner.dataset.tip = 'items.planner-session';  // change-9d647a8e (FR-02)
      const err = el('span', 'err small');
      planner.addEventListener('click', () => runBusy(planner, async () => {  // change-94f50b11 (FR-01)
        err.textContent = '';
        try {
          await api.openPlannerSession(item.uuid);
        } catch (e) {
          err.textContent = `Planner session: ${e.message}`;
        }
      }));
      const side = el('span', 'row');
      side.append(err, planner);
      head.append(side);
    }

    const stageTable = el('table');
    const sh = el('tr');
    // change-9d647a8e (FR-06): Owner, and gates for a stage without a document
    for (const h of ['Stage', 'Owner', 'Evidence / controls', 'Status', 'State']) sh.append(el('th', '', h));
    const info = id => stageInfo.find(x => x.id === id) || {};
    const sHead = el('thead');
    sHead.append(sh);
    const sBody = el('tbody');
    for (const c of item.chips) {
      const docs = item.documents.filter(d => d.stage === c.stage);
      const paths = el('div');
      const si = info(c.stage);
      if (!docs.length) {
        paths.append(el('span', 'muted small', si.evidence ? '—' : (si.gates && si.gates.length
          ? `gates: ${si.gates.join(', ')} · on BLOCKED → ${si.on_blocked || '—'}` : 'operator acceptance')));
      }
      for (const d of docs) {
        const line = el('div');
        line.append(docLink(api, d.path));
        paths.append(line);
      }
      const statuses = docs.map(d => d.status).filter(s => s !== null && s !== undefined);
      const tr = el('tr');
      const state = el('span', 'row');
      state.append(chip(c.state, CHIP_CLASS[c.state], STATE_TIP[c.state]));
      // change-6e97d1c0 (FR-07): a stage that needs the operator's approval
      if (!item.closed && (item.approvals || []).includes(c.stage)) state.append(reviewButton(api, item, c.stage));
      const at = item.chips.findIndex(x => x.stage === item.current_stage);  // change-3a3db5d6 (FR-06)
      state.append(...stageActions(api, item, c.stage, si, docs, at >= 0 && item.chips.indexOf(c) > at));
      const stageCell = el('span', '', c.stage);
      stageCell.dataset.tip = `stage.${c.stage}`;  // change-9d647a8e (FR-02)
      tr.append(cell(stageCell), cell(si.owner || '—', 'muted'), cell(paths), cell(statuses.length ? statuses.join(', ') : '—', 'small'),
        cell(state));
      sBody.append(tr);
    }
    stageTable.append(sHead, sBody);
    const stagesCard = el('div', 'card');
    stagesCard.append(stageTable);
    // change-9d647a8e (FR-06): the current-stage note
    stagesCard.append(item.current_stage
      ? el('div', 'note', `Current stage: ${item.current_stage}. 'Review and approve' opens a review in the item's planner session; only you can approve (approve.py).`)
      : el('div', 'note ok', 'All stages complete.'));

    const docsCard = el('div', 'card');
    docsCard.append(el('div', 'lbl', 'Documents'));
    if (!item.documents.length) docsCard.append(el('div', 'muted small', 'No documents.'));
    for (const d of item.documents) {
      const line = el('div', 'row between');
      line.append(docLink(api, d.path),
        el('span', 'muted small', [d.status, d.closed ? 'closed' : 'active'].filter(Boolean).join(' · ')));
      docsCard.append(line);
    }
    docsCard.append(relatedList(api, related[item.uuid]));  // change-3a3db5d6 (FR-06)
    const anomaliesCard = el('div', 'card');
    anomaliesCard.append(el('div', 'lbl', 'Anomalies'));
    if (!item.anomalies.length) anomaliesCard.append(el('div', 'muted small', 'None.'));
    for (const a of item.anomalies) anomaliesCard.append(el('div', 'alert info small', a));
    const grid = el('div', 'grid');
    grid.append(docsCard, anomaliesCard, ...activityCards(api, activity[item.uuid]));  // change-9d647a8e (FR-07)
    grid.classList.add('gap-top');
    if (!(item.uuid in activity)) loadActivity(item.uuid);
    if (!(item.uuid in related)) loadRelated(item.uuid);

    details.replaceChildren(head, stagesCard, grid);
  }

  /* change-b93e1a9b (FR-12): the selected row centred in the list, below the sticky header */
  function centre() {
    if (!view.selected || centred === view.selected || !details.childElementCount) return;
    const key = view.selected;
    requestAnimationFrame(() => {
      const tr = [...tbody.children].find(r => r.dataset.key === key);
      if (!tr || view.selected !== key) return;
      centred = key;
      const box = tableCard.getBoundingClientRect();
      const header = thead.getBoundingClientRect().height;
      const r = tr.getBoundingClientRect();
      const room = tableCard.clientHeight - header;
      tableCard.scrollTop += (r.top - box.top - tableCard.clientTop - header) - (room - r.height) / 2;
    });
  }

  /* change-9d647a8e (FR-07): the item's activity, fetched once per selection and state event */
  async function loadActivity(uuid) {
    activity[uuid] = null;
    try {
      const act = await api.get(`/api/items/activity?uuid=${encodeURIComponent(uuid)}`);
      const known = act.audits.length ? await api.get('/api/audits/').catch(() => ({ reports: [] })) : { reports: [] };
      activity[uuid] = { ...act, uuid, listed: new Set(known.reports.map(r => r.path)) };
    } catch (e) {
      activity[uuid] = { error: `Activity could not be loaded: ${e.message}` };
    }
    if (view.selected === uuid && (!api.active || api.active())) drawDetails();
  }

  /* change-3a3db5d6 (FR-06): the item's related documents, fetched as its activity is */
  async function loadRelated(uuid) {
    related[uuid] = null;
    let got;
    try {
      got = { documents: [], ...await api.get(`/api/items/related?uuid=${encodeURIComponent(uuid)}`) };
    } catch (e) {
      got = { error: `Related documents could not be loaded: ${e.message}`, documents: [] };
    }
    related[uuid] = got;
    if (view.selected === uuid && (!api.active || api.active())) drawDetails();
  }

  function draw() {
    drawRows();
    drawDetails();
    centre();
  }

  async function refresh() {
    const token = ++listToken;  // change-b93e1a9b (FR-11)
    let got = null;
    let failed = null;
    try {
      got = await api.get('/api/items/');
    } catch (err) {
      failed = err.message;
    }
    try {
      const out = await api.get('/api/chat/sessions');  // change-9d647a8e (FR-06)
      sessions = out.sessions || [];
    } catch (err) {
      sessions = [];
    }
    if (token !== listToken) return;  // a newer list request is under way
    latest = { got, failed, sessions };
    redraw();
  }

  /* change-94f50b11 (FR-02): only a changed response, and not while the operator interacts */
  function redraw() {
    if (api.active && !api.active()) return;  // change-347c1afe (FR-02): another screen is shown
    if (interacting()) { afterInteraction(redraw); return; }
    const text = JSON.stringify(latest);
    if (text === drawn) return;
    drawn = text;
    for (const key of Object.keys(activity)) delete activity[key];  // change-9d647a8e (FR-07): re-read on change
    for (const key of Object.keys(related)) delete related[key];
    const { got, failed } = latest;
    if (failed === null) {
      data = got;
      error = null;
    } else {
      error = failed;
      data = { items: [], warnings: [], stages: data.stages };
    }
    drawFilter();
    draw();
  }

  api.on('state', refresh);
  try {
    stageInfo = (await api.get('/api/items/stages')).stages || [];  // change-9d647a8e (FR-06)
  } catch (err) {
    stageInfo = [];
  }
  await refresh();
}
