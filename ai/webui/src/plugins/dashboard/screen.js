/*
  Dashboard screen (design-7d400678 §14.0; requirements FR-08, read-only part; change-1577d969).
  Cards Engine, Engine context budget and Git; Waiting for you; Pipeline;
  Notices. Data from GET /api/dashboard/; re-fetched on state events.
  change-6e97d1c0 (FR-08): a review entry opens its work item's planner
  session (api.openPlannerSession); a proposal entry opens Documents on its
  target document ({path}) or, without one, Documents. Other entries with a
  work item open it in Work items.
  change-94f50b11: a review entry opens its session with focus {review}
  through runBusy (FR-01, FR-04); a proposal entry without a path opens
  Documents with {proposal} selected (FR-04). A state event redraws only
  when the data changed, and not while interacting() (FR-02).
  Text is set with textContent only; no inline script or style (CSP).
  change-347c1afe (FR-02): a queued redraw draws nothing once another screen
  is shown (api.active()).
  change-9796bd57: the Git card says 'Not a git repository' only without
  git.error, else 'Git unavailable: <error>' (FR-03); refresh's error branch
  draws nothing once another screen is shown (FR-09).
  change-4ada53af (FR-08): the Engine card opens the Engine screen and the
  Git card the Git screen (api.open('engine'), api.open('git'); click or
  Enter); the stopped entry opens the Engine screen and the git entry
  (push rejected, rebase stopped) the Git screen; a stopped engine shows
  the chip 'stopped'.
  Copyright (c) 2026 William Watson. MIT License.
*/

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

const ENGINE_CLASS = { running: 's-run', ship: 's-done', blocked: 's-blocked', stopped: 's-blocked' };  // stopped: change-4ada53af
const ENGINE_LABEL = { ship: 'SHIP', blocked: 'BLOCKED' };

/* change-4ada53af (FR-08): a card that opens a screen */
function opens(api, card, screen) {
  card.classList.add('dash-open');
  card.tabIndex = 0;
  card.setAttribute('role', 'button');
  card.addEventListener('click', () => api.open(screen));
  card.addEventListener('keydown', ev => { if (ev.key === 'Enter') api.open(screen); });
  return card;
}

function engineCard(engine) {
  const card = el('div', 'card');
  card.append(el('div', 'lbl', 'Engine'));
  const big = el('div', 'big');
  big.append(chip(ENGINE_LABEL[engine.status] || engine.status, ENGINE_CLASS[engine.status]));
  card.append(big);
  const facts = [];
  if (engine.iteration !== null && engine.iteration !== undefined) facts.push(`iteration ${engine.iteration}`);
  if (engine.task_ref) facts.push(engine.task_ref);
  if (engine.status === 'ended' && engine.rc !== null && engine.rc !== undefined) facts.push(`rc ${engine.rc}`);
  if (facts.length) card.append(el('div', 'muted small', facts.join(' · ')));
  return card;
}

function budgetCard(budget) {
  const card = el('div', 'card');
  card.append(el('div', 'lbl', 'Engine context budget'));
  if (!budget.present) {
    card.append(el('div', 'muted', 'No budget report'));
  } else {
    const pct = budget.initial_pct;
    card.append(el('div', 'big', pct === null || pct === undefined ? budget.status : `${pct} %`));
    if (pct !== null && pct !== undefined) card.append(el('div', 'muted small', budget.status));
  }
  return card;
}

function gitCard(git) {
  const card = el('div', 'card');
  card.append(el('div', 'lbl', 'Git'));
  if (!git.repository) {
    // change-9796bd57 (FR-03): a git failure other than a missing repository names its error
    card.append(git.error ? el('div', 'err', `Git unavailable: ${git.error}`) : el('div', 'muted', 'Not a git repository'));
    return card;
  }
  card.append(el('div', 'big', `${git.changed} changed`));
  card.append(el('div', 'muted small',
    git.unpushed === null || git.unpushed === undefined ? 'no upstream' : `${git.unpushed} commits not pushed`));
  return card;
}

/* change-6e97d1c0 (FR-08): what a Waiting for you entry opens, or null.
   change-94f50b11 (FR-01, FR-04): a review entry opens its card, busy until the session is open;
   a proposal entry of a new document selects the proposed row in Documents. */
function entryAction(api, entry, err) {
  if (entry.kind === 'review' && entry.uuid && api.openPlannerSession) {
    return link => runBusy(link, async () => {
      err.textContent = '';
      try {
        await api.openPlannerSession(entry.uuid, { review: entry.review });
      } catch (e) {
        err.textContent = `Planner session: ${e.message}`;
      }
    });
  }
  if (entry.kind === 'stopped') return () => api.open('engine');  // change-4ada53af (FR-08)
  if (entry.kind === 'git') return () => api.open('git');
  if (entry.kind === 'proposal') {
    return () => api.open('docs', entry.path ? { path: entry.path } : (entry.proposal ? { proposal: entry.proposal } : undefined));
  }
  if (entry.uuid) return () => api.open('items', { uuid: entry.uuid });
  return null;
}

function waitingList(api, waiting) {
  const card = el('div', 'card');
  if (!waiting.length) {
    card.append(el('div', 'muted', 'Nothing is waiting for you.'));
    return card;
  }
  for (const entry of waiting) {
    const line = el('div');
    const err = el('span', 'err small');
    const action = entryAction(api, entry, err);
    if (action) {
      const link = el('button', 'link', entry.text);
      link.type = 'button';
      link.addEventListener('click', () => action(link));
      line.append(link, err);
    } else {
      line.textContent = entry.text;
    }
    card.append(line);
  }
  return card;
}

function pipelineCard(api, pipeline) {
  const card = el('div', 'card');
  const row = el('div', 'row');
  for (const entry of pipeline) {
    const b = el('button', 'b pcount');
    b.type = 'button';
    b.append(el('span', 'count', entry.count), el('span', 'muted small', entry.stage));
    b.addEventListener('click', () => api.open('items', { stage: entry.stage }));
    row.append(b);
  }
  card.append(row);
  return card;
}

function noticesCard(notices) {
  const card = el('div', 'card small');
  if (!notices.length) card.append(el('span', 'muted', 'No notices.'));
  for (const text of notices) card.append(el('div', 'alert info', text));
  return card;
}

export async function render(api) {
  const root = api.element;
  let drawn = null;    // change-94f50b11 (FR-02): JSON text of the data last drawn
  let latest = null;   // the data fetched last

  async function refresh() {
    let data;
    try {
      data = await api.get('/api/dashboard/');
    } catch (err) {
      if (api.active && !api.active()) return;  // change-9796bd57 (FR-09): another screen is shown
      drawn = null;
      root.replaceChildren(el('h1', '', 'Dashboard'), el('p', 'err', `Dashboard could not be loaded: ${err.message}`));
      return;
    }
    latest = data;
    redraw();
  }

  /* change-94f50b11 (FR-02): only changed data, and not while the operator interacts */
  function redraw() {
    if (api.active && !api.active()) return;  // change-347c1afe (FR-02): another screen is shown
    if (interacting()) { afterInteraction(redraw); return; }
    const text = JSON.stringify(latest);
    if (text === drawn) return;
    drawn = text;
    draw(latest);
  }

  function draw(data) {
    const cards = el('div', 'grid');
    cards.append(opens(api, engineCard(data.engine), 'engine'), budgetCard(data.budget),
      opens(api, gitCard(data.git), 'git'));  // change-4ada53af (FR-08)
    const waitingHead = el('h2', '', 'Waiting for you ');
    waitingHead.append(el('span', 'muted small', data.waiting.length));
    root.replaceChildren(
      el('h1', '', 'Dashboard'), cards,
      waitingHead, waitingList(api, data.waiting),
      el('h2', '', 'Pipeline'), pipelineCard(api, data.pipeline),
      el('h2', '', 'Notices'), noticesCard(data.notices),
    );
  }

  api.on('state', refresh);
  await refresh();
}
