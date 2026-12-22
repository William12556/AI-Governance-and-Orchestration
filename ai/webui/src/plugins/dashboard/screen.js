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
  change-9d647a8e (FR-06): parity with the prototype's vDashboard: the
  Engine and Git cards have 'Open engine' and 'Open git' buttons, the Git
  card names the branch, the budget card a bar, a Planner card names the
  planner model (GET /api/chat/models; the Git card's branch from GET
  /api/git/), Waiting for you is a table with one
  action button per entry, and Pipeline lists 'stage n' buttons with '›'
  and a note. Controls carry data-tip ids of the help catalogue (FR-02).
  (FR-07): a review entry with tests shows that line under its text.
  change-3a3db5d6 (FR-01): the Planner card's 'Summarise the project' posts
  the project summary (POST /api/chat/summary, no model call) and opens the
  Project session at its end; an error stays on the card (planner.error).
  change-3a3db5d6 (FR-02): Activity, the recent actions made in the GUI (GET
  /api/dashboard/activity), is read again on the event 'activity'.
  change-3a3db5d6 (FR-03): the Planner card names the provider and the load
  state of its model, and the notices name bound models that are not loaded
  (GET /api/chat/bound). The screen is drawn before the providers answer.
  change-3a3db5d6 (FR-04): 'Waiting for you' lists the pending proposals of
  the chat cards and the open audits; 'Review and approve' opens the review of
  an approval entry as the work item details do; 'Start run' opens the Engine
  screen with the item selected. badge(api) counts the entries.
  change-3a3db5d6 (FR-09): the notices end with the governance linter's
  findings on the open documents (GET /api/dashboard/compliance), read once
  per render and again after a change of the workspace.
  Copyright (c) 2026 William Watson. MIT License.
*/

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

const STATE_TIP = { idle: 'engine.state-idle', running: 'engine.state-running', ship: 'engine.state-ship',
  blocked: 'engine.state-blocked', stopped: 'engine.state-stopped', ended: 'engine.state-ended', unknown: 'engine.state-unknown' };  // change-a4efecdd (FR-03)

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
  big.append(chip(ENGINE_LABEL[engine.status] || engine.status, ENGINE_CLASS[engine.status], STATE_TIP[engine.status]));
  card.append(big);
  const facts = [];
  if (engine.iteration !== null && engine.iteration !== undefined) facts.push(`iteration ${engine.iteration}`);
  if (engine.task_ref) facts.push(engine.task_ref);
  if (engine.status === 'ended' && engine.rc !== null && engine.rc !== undefined) facts.push(`rc ${engine.rc}`);
  if (facts.length) card.append(el('div', 'muted small', facts.join(' · ')));
  return card;
}

/* change-9d647a8e (FR-06): a card's 'Open <screen>' button, besides the card's own click */
function openButton(api, card, label, screen, tip) {
  const row = el('div', 'row dash-actions');
  const b = el('button', 'b sm', label);
  b.type = 'button';
  b.dataset.tip = tip;
  b.addEventListener('click', ev => { ev.stopPropagation(); api.open(screen); });
  row.append(b);
  card.append(row);
  return card;
}

/* change-3a3db5d6 (FR-03): the text of a load state; none for a provider without one */
const LOAD_TEXT = { loaded: 'loaded', loading: 'loading', unloaded: 'not loaded', unknown: 'load state unknown' };

/* change-9d647a8e (FR-06): the planner model of /api/chat/models, or its notice;
   change-3a3db5d6 (FR-01): 'Summarise the project'; planner.error survives a redraw */
function plannerCard(api, planner) {
  const models = planner.models;
  const card = el('div', 'card');
  card.dataset.tip = 'dashboard.planner-card';
  card.append(el('div', 'lbl', 'Planner'));
  if (!models) {
    card.append(el('div', 'muted small', planner.asked ? 'Planner model unknown' : 'Asking for the planner model…'));
  } else if (models.planner) {
    const line = el('div', 'small');
    line.append(el('code', '', models.planner));
    card.append(line);
  } else {
    card.append(el('div', 'muted small', models.notice || 'No planner model configured'));
  }
  const bound = models && models.planner && planner.bound && planner.bound.planner;  // change-3a3db5d6 (FR-03)
  if (bound) card.append(el('div', 'muted small', [bound.provider, LOAD_TEXT[bound.load]].filter(Boolean).join(' · ')));
  const row = el('div', 'row dash-actions');
  const b = el('button', 'b sm p', 'Summarise the project');
  b.type = 'button';
  b.dataset.tip = 'dashboard.summarise';
  const err = el('div', 'err small', planner.error);
  b.addEventListener('click', () => runBusy(b, async () => {
    planner.error = err.textContent = '';
    try {
      await api.post('/api/chat/summary', {});
      await api.openSession('project');
    } catch (e) {
      planner.error = err.textContent = `Summary: ${e.message}`;
    }
  }));
  row.append(b);
  card.append(row, err);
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
    if (pct !== null && pct !== undefined) {
      const bar = el('progress', 'dash-bar');  // change-9d647a8e (FR-06): the budget bar
      bar.max = 100;
      bar.value = Math.max(0, Math.min(100, Number(pct)));
      card.append(bar, el('div', 'muted small', budget.status));
    }
  }
  return card;
}

function gitCard(git) {
  const card = el('div', 'card');
  card.append(el('div', 'lbl', git.branch ? `Git (${git.branch})` : 'Git'));  // change-9d647a8e (FR-06)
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
  // change-3a3db5d6 (FR-04): as 'Review and approve' of the work item details; nothing is approved here
  if (entry.kind === 'approval' && entry.stage) {
    return link => runBusy(link, async () => {
      err.textContent = '';
      try {
        const out = await api.post('/api/reviews', { uuid: entry.uuid, stage: entry.stage });
        await api.openPlannerSession(entry.uuid, out && out.review && out.review.id ? { review: out.review.id } : undefined);
      } catch (e) {
        err.textContent = `Review and approve: ${e.message}`;
      }
    });
  }
  if (entry.kind === 'ready') return () => api.open('engine', { uuid: entry.uuid });  // selects the item; starts nothing
  if (entry.kind === 'card') {
    return link => runBusy(link, async () => {
      err.textContent = '';
      try {
        await api.openSession(entry.session, { proposal: entry.proposal });
      } catch (e) {
        err.textContent = `Planner session: ${e.message}`;
      }
    });
  }
  if (entry.kind === 'audit') return () => api.open('audits', { report: entry.report });
  if (entry.kind === 'stopped') return () => api.open('engine');  // change-4ada53af (FR-08)
  if (entry.kind === 'git') return () => api.open('git');
  if (entry.kind === 'proposal') {
    return () => api.open('docs', entry.path ? { path: entry.path } : (entry.proposal ? { proposal: entry.proposal } : undefined));
  }
  if (entry.uuid) return () => api.open('items', { uuid: entry.uuid });
  return null;
}

/* change-9d647a8e (FR-06): the action button's label of an entry */
const ACTION_LABEL = { review: 'Open review', proposal: 'Open proposal', approval: 'Review and approve',
  ready: 'Start run', card: 'Open proposal', audit: 'Open audit', stopped: 'Open engine', blocked: 'Open engine', git: 'Open git',
  uncommitted: 'Open git', unpushed: 'Open git' };

/* change-3a3db5d6 (FR-04): the tips of the buttons that do more than open a screen */
const ACTION_TIP = { approval: 'dashboard.review-and-approve', ready: 'dashboard.start-run' };

function waitingList(api, waiting) {
  const card = el('div', 'card');
  if (!waiting.length) {
    card.append(el('div', 'muted', 'Nothing is waiting for you.'));
    return card;
  }
  const table = el('table', 'dash-waiting');  // change-9d647a8e (FR-06): a table with one button per entry
  const body = el('tbody');
  for (const entry of waiting) {
    const tr = el('tr');
    const text = el('td');
    text.append(el('div', '', entry.text));
    if (entry.tests) text.append(el('div', 'muted small', entry.tests));  // change-9d647a8e (FR-07)
    const act = el('td', 'dash-act');
    const err = el('span', 'err small');
    const action = entry.kind === 'blocked' ? () => api.open('engine') :
      ((entry.kind === 'uncommitted' || entry.kind === 'unpushed') ? () => api.open('git') : entryAction(api, entry, err));
    if (action) {
      const link = el('button', 'b sm', ACTION_LABEL[entry.kind] || 'Open');
      link.type = 'button';
      link.dataset.tip = ACTION_TIP[entry.kind] || 'dashboard.waiting';
      link.addEventListener('click', () => action(link));
      act.append(err, link);
    }
    tr.append(text, act);
    body.append(tr);
  }
  table.append(body);
  card.append(table);
  return card;
}

function pipelineCard(api, pipeline) {
  const card = el('div', 'card');
  const row = el('div', 'row');
  pipeline.forEach((entry, i) => {
    if (i) row.append(el('span', 'muted', '›'));  // change-9d647a8e (FR-06)
    const b = el('button', 'b sm pcount');
    b.type = 'button';
    b.dataset.tip = entry.stage === 'complete' ? 'dashboard.pipeline' : `stage.${entry.stage}`;
    b.append(document.createTextNode(`${entry.stage} `), el('strong', 'count', entry.count));
    b.addEventListener('click', () => api.open('items', { stage: entry.stage }));
    row.append(b);
  });
  card.append(row, el('div', 'note', 'Counts of work items by current stage. Select a stage to open Work items filtered to it.'));
  return card;
}

/* compliance: change-3a3db5d6 (FR-09), {findings, more, error} or null before the answer */
function noticesCard(notices, compliance) {
  const card = el('div', 'card small');
  const { findings = [], more = 0, error = '' } = compliance || {};
  if (!notices.length && !findings.length && !error) card.append(el('span', 'muted', 'No notices.'));
  for (const text of notices) card.append(el('div', 'alert info', text));
  for (const text of findings) card.append(el('div', 'alert info', `Compliance: ${text}`));
  if (more) card.append(el('div', 'muted', `… and ${more} more compliance findings`));
  if (error) card.append(el('div', 'err', `Compliance check: ${error}`));
  return card;
}

/* change-3a3db5d6 (FR-02): the recent actions, newest first */
function activityCard(activity) {
  const card = el('div', 'card small');
  if (activity.error) card.append(el('span', 'err', activity.error));
  else if (!activity.entries.length) card.append(el('span', 'muted', 'No actions since the GUI was started.'));
  for (const entry of activity.entries) {
    const line = el('div', 'dash-activity');
    line.append(el('span', 'muted', String(entry.time || '').slice(0, 16).replace('T', ' ')), ' ', el('span', '', entry.text));
    card.append(line);
  }
  return card;
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar */
export async function badge(api) {
  const n = (await api.get('/api/dashboard/')).waiting.length;
  return n ? { text: String(n), alert: true, label: `${n} waiting for you` } : null;
}

export async function render(api) {
  const root = api.element;
  let drawn = null;    // change-94f50b11 (FR-02): JSON text of the data last drawn
  let latest = null;   // the data fetched last
  // change-9d647a8e (FR-06): GET /api/chat/models, read once per render; change-3a3db5d6 (FR-03): bound, GET /api/chat/bound
  const planner = { models: null, asked: false, bound: null, error: '' };
  let boundRequest = 0;
  let activity = { entries: [] };  // change-3a3db5d6 (FR-02)
  let compliance = null;  // change-3a3db5d6 (FR-09)
  let branch = null;   // change-9d647a8e (FR-06): branch of GET /api/git/, read once per render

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
    if (!latest) return;
    const text = JSON.stringify(latest);
    if (text === drawn) return;
    drawn = text;
    draw(latest);
  }

  function draw(fetched) {
    const data = { ...fetched, git: { ...fetched.git, branch } };  // change-9d647a8e (FR-06)
    const cards = el('div', 'grid');
    cards.append(openButton(api, opens(api, engineCard(data.engine), 'engine'), 'Open engine', 'engine', 'dashboard.open-engine'),
      budgetCard(data.budget),
      openButton(api, opens(api, gitCard(data.git), 'git'), 'Open git', 'git', 'dashboard.open-git'),
      plannerCard(api, planner));  // change-4ada53af (FR-08); change-9d647a8e (FR-06)
    const waitingHead = el('h2', '', 'Waiting for you ');
    waitingHead.append(el('span', 'muted small', data.waiting.length));
    root.replaceChildren(
      el('h1', '', 'Dashboard'), cards,
      waitingHead, waitingList(api, data.waiting),
      el('h2', '', 'Pipeline'), pipelineCard(api, data.pipeline),
      el('h2', '', 'Notices'), noticesCard([...data.notices, ...((planner.bound || {}).notices || [])], compliance),
      el('h2', '', 'Activity'), activityCard(activity),
    );
  }

  async function loadActivity() {  // change-3a3db5d6 (FR-02)
    try {
      activity = { entries: (await api.get('/api/dashboard/activity')).activity || [] };
    } catch (err) {
      activity = { entries: [], error: `Activity could not be loaded: ${err.message}` };
    }
    drawn = '';  // redraw compares the answer of /api/dashboard/ only
    redraw();
  }

  async function loadModels() {  // change-9d647a8e (FR-06)
    try {
      planner.models = await api.get('/api/chat/models');
    } catch (err) {
      planner.models = null;
    }
    planner.asked = true;
    drawn = '';
    redraw();
  }

  async function loadBound() {  // change-3a3db5d6 (FR-03): the newest answer is shown
    const mine = boundRequest += 1;
    let bound = null;
    try { bound = await api.get('/api/chat/bound'); } catch (err) { bound = null; }
    if (mine !== boundRequest) return;
    planner.bound = bound;
    drawn = '';
    redraw();
  }

  async function loadCompliance() {  // change-3a3db5d6 (FR-09)
    try { compliance = await api.get('/api/dashboard/compliance'); } catch (err) { compliance = { error: err.message }; }
    drawn = '';
    redraw();
  }

  api.on('state', data => {
    refresh();
    if (((data && data.areas) || []).includes('workspace')) loadCompliance();
    if (((data && data.areas) || []).some(a => a === 'engine' || a === 'config')) loadBound();
  });
  api.on('activity', () => { loadActivity(); loadBound(); });
  loadModels();  // change-3a3db5d6 (FR-03): not awaited, a provider may answer late
  loadBound();
  loadCompliance();  // not awaited: the linter runs for a moment
  try {
    branch = (await api.get('/api/git/')).branch || null;
  } catch (err) {
    branch = null;
  }
  await loadActivity();
  await refresh();
}
