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

function chip(text, className) {
  return el('span', `chip ${className || ''}`.trim(), text);
}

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
    pipe.append(chip(c.stage + (c.state === 'done' ? ' ✓' : ''), CHIP_CLASS[c.state]));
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

/* change-b82c3087 (FR-06): a document path opens the Documents screen on that document */
function docLink(api, path) {
  const b = el('button', 'link');
  b.type = 'button';
  b.append(el('code', 'small', path));
  b.addEventListener('click', () => api.open('docs', { path }));
  return b;
}

function cell(content, className) {
  const td = el('td', className);
  if (content instanceof Node) td.append(content); else td.textContent = content;
  return td;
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

  const head = el('div', 'row between');
  const controls = el('div', 'row');
  controls.append(search, filterLabel, filter, closedLabel);
  head.append(el('h1', '', 'Work items'), controls);

  const tbody = el('tbody');
  const table = el('table');
  const thead = el('thead');
  const hr = el('tr');
  for (const h of ['UUID', 'Title', 'Stages', 'Next action', 'Last activity']) hr.append(el('th', '', h));
  thead.append(hr);
  table.append(thead, tbody);
  const tableCard = el('div', 'card tscroll');
  tableCard.append(table);

  const status = el('div', 'note');
  const details = el('div', 'details');

  const page = el('div', 'fill');
  page.append(head, tableCard, status, details);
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
    const options = [['all', 'all'], ...data.stages.map(s => [s, s]), ['complete', 'complete']];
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
        cell(ago(item.last_activity), `small ${item.inactive ? 'stale' : 'muted'}`),
      );
      return tr;
    });
    if (!rows.length) {
      const tr = el('tr');
      const td = cell(error ? `Work items could not be loaded: ${error}` : 'No matching work items.', error ? 'err' : 'muted');
      td.colSpan = 5;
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
    for (const h of ['Stage', 'Evidence document', 'Status', 'State']) sh.append(el('th', '', h));
    const sHead = el('thead');
    sHead.append(sh);
    const sBody = el('tbody');
    for (const c of item.chips) {
      const docs = item.documents.filter(d => d.stage === c.stage);
      const paths = el('div');
      if (!docs.length) paths.append(el('span', 'muted small', '—'));
      for (const d of docs) {
        const line = el('div');
        line.append(docLink(api, d.path));
        paths.append(line);
      }
      const statuses = docs.map(d => d.status).filter(s => s !== null && s !== undefined);
      const tr = el('tr');
      const state = el('span', 'row');
      state.append(chip(c.state, CHIP_CLASS[c.state]));
      // change-6e97d1c0 (FR-07): a stage that needs the operator's approval
      if (!item.closed && (item.approvals || []).includes(c.stage)) state.append(reviewButton(api, item, c.stage));
      tr.append(cell(c.stage), cell(paths), cell(statuses.length ? statuses.join(', ') : '—', 'small'),
        cell(state));
      sBody.append(tr);
    }
    stageTable.append(sHead, sBody);
    const stagesCard = el('div', 'card');
    stagesCard.append(stageTable);

    const docsCard = el('div', 'card');
    docsCard.append(el('div', 'lbl', 'Documents'));
    if (!item.documents.length) docsCard.append(el('div', 'muted small', 'No documents.'));
    for (const d of item.documents) {
      const line = el('div', 'row between');
      line.append(docLink(api, d.path),
        el('span', 'muted small', [d.status, d.closed ? 'closed' : 'active'].filter(Boolean).join(' · ')));
      docsCard.append(line);
    }
    const anomaliesCard = el('div', 'card');
    anomaliesCard.append(el('div', 'lbl', 'Anomalies'));
    if (!item.anomalies.length) anomaliesCard.append(el('div', 'muted small', 'None.'));
    for (const a of item.anomalies) anomaliesCard.append(el('div', 'alert info small', a));
    const grid = el('div', 'grid');
    grid.append(docsCard, anomaliesCard);
    grid.classList.add('gap-top');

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
    if (token !== listToken) return;  // a newer list request is under way
    latest = { got, failed };
    redraw();
  }

  /* change-94f50b11 (FR-02): only a changed response, and not while the operator interacts */
  function redraw() {
    if (api.active && !api.active()) return;  // change-347c1afe (FR-02): another screen is shown
    if (interacting()) { afterInteraction(redraw); return; }
    const text = JSON.stringify(latest);
    if (text === drawn) return;
    drawn = text;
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
  await refresh();
}
