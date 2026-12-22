/*
  Git screen (design-7d400678 §7.7, §12.0; requirements FR-12;
  change-4ada53af FR-04), after the prototype's vGit.

  Changes grouped by work item ('Other' last) with group and file
  checkboxes; selecting a file shows its diff. A commit message field,
  'Draft message with planner' and 'Commit n file(s)' (disabled with no
  selection or an empty message). A message typed here commits without a
  trailer. 'Draft message with planner' opens the work item's planner session
  when every selected path belongs to one work item, else the project
  session, and sends the request for propose_commit_message with the paths
  and their 'git diff --stat' (change-4ada53af FR-05); the planner's card is
  accepted in the chat. Remote card: upstream, ahead and behind, Fetch and
  Push (disabled without an upstream, with nothing ahead or during a
  rebase); a rejected push shows git's text and 'Pull (rebase), then push';
  a stopped rebase lists the conflicting files with 'Continue rebase, then
  push' and 'Abort rebase' (Abort confirmed with window.confirm). History
  with the chips approval, from remote and not pushed; selecting a commit
  shows its message and diff in the diff card until a file is selected again
  (change-a0ffeb1d FR-04).

  Prototype-only controls are not built (design §7.13).
  Actions run through runBusy; text is set with textContent only; no inline
  script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const DRAFT_TEXT = 'Propose a commit message with propose_commit_message for these paths:';
const HISTORY_ROWS = 12;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/* tip: change-3a3db5d6 (FR-09): the chip's help text id */
function chip(text, className, tip) {
  const node = el('span', `chip ${className || ''}`.trim(), text);
  if (tip) node.dataset.tip = tip;
  return node;
}

function button(label, className, onClick) {
  const b = el('button', className, label);
  b.type = 'button';
  if (onClick) b.addEventListener('click', () => onClick(b));
  return b;
}

function checkbox(checked, label, onChange) {
  const c = el('input');
  c.type = 'checkbox';
  c.checked = checked;
  c.setAttribute('aria-label', label);
  c.addEventListener('click', ev => ev.stopPropagation());
  c.addEventListener('change', () => onChange(c.checked));
  return c;
}

export function draftText(paths, stat) {
  return [DRAFT_TEXT, '', ...paths.map(p => `- ${p}`), '', 'git diff --stat:', stat || '(no tracked changes)'].join('\n');
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar */
export async function badge(api) {
  const n = (await api.get('/api/dashboard/')).git.changed;
  return n ? { text: String(n), alert: false, label: `${n} changed file(s)` } : null;
}

export async function render(api) {
  const root = api.element;
  const ui = {
    data: null, commits: [], commit: null, chosen: new Set(), sel: null, diff: '', message: '',
    pushError: '', notice: '', error: '', drawn: null,
  };

  function files() {
    return ui.data && ui.data.groups ? ui.data.groups.flatMap(g => g.files) : [];
  }

  async function loadDiff() {
    if (!ui.sel) { ui.diff = ''; return; }
    try { ui.diff = (await api.get(`/api/git/diff?path=${encodeURIComponent(ui.sel)}`)).diff; } catch (e) { ui.diff = `Diff: ${e.message}`; }
  }

  /* change-a0ffeb1d (FR-04): ui.commit is the commit shown in the diff card; null: the selected file's diff */
  async function pickCommit(c) {
    try { ui.commit = await api.get(`/api/git/show?hash=${encodeURIComponent(c.hash)}`); } catch (e) {
      ui.commit = { hash: c.hash, subject: c.subject, body: '', diff: `Commit: ${e.message}` };
    }
    redraw();
    const box = root.querySelector('.diff');  // the history lies below the diff card
    if (box) box.parentElement.scrollIntoView({ block: 'start' });
  }

  async function refresh() {
    try {
      const [data, log] = await Promise.all([api.get('/api/git/'), api.get('/api/git/log').catch(() => ({ commits: [] }))]);
      ui.data = data;
      ui.commits = log.commits;
      ui.error = '';
    } catch (e) {
      ui.error = `Git status could not be loaded: ${e.message}`;
    }
    const paths = new Set(files().map(f => f.path));
    for (const p of [...ui.chosen]) if (!paths.has(p)) ui.chosen.delete(p);
    if (!ui.sel || !paths.has(ui.sel)) ui.sel = files().length ? files()[0].path : null;
    if (ui.commit && !ui.commits.some(c => c.hash === ui.commit.hash)) ui.commit = null;
    await loadDiff();
    redraw();
  }

  function redraw() {
    if (api.active && !api.active()) return;
    if (interacting()) { afterInteraction(redraw); return; }
    const key = JSON.stringify([ui.data, ui.commits, [...ui.chosen], ui.sel, ui.diff, ui.commit, ui.pushError, ui.notice, ui.error]);
    if (key === ui.drawn) return;
    ui.drawn = key;
    draw();
  }

  function changesCard() {
    const card = el('div', 'card');
    card.append(el('div', 'lbl', 'Changes, grouped by work item'));
    const table = el('table');
    const body = el('tbody');
    const groups = ui.data.groups || [];
    if (!groups.length) {
      const tr = el('tr');
      tr.append(el('td', 'muted', 'Working tree clean.'));
      body.append(tr);
    }
    for (const g of groups) {
      const head = el('tr', 'grp');
      const all = g.files.every(f => ui.chosen.has(f.path));
      const td0 = el('td', 'git-check');
      td0.append(checkbox(all, 'Select group', on => {
        g.files.forEach(f => (on ? ui.chosen.add(f.path) : ui.chosen.delete(f.path)));
        ui.drawn = null; redraw();
      }));
      const td1 = el('td');
      td1.colSpan = 2;
      if (g.uuid) td1.append(el('span', 'uuid', g.uuid), ` ${g.title || ''}`);
      else td1.append('Other');
      td1.append(` · ${g.files.length}`);
      head.append(td0, td1);
      body.append(head);
      for (const f of g.files) {
        const tr = el('tr', `click ${f.path === ui.sel && !ui.commit ? 'sel' : ''}`.trim());
        const c = el('td', 'git-check');
        c.append(checkbox(ui.chosen.has(f.path), 'Include in commit', on => {
          if (on) ui.chosen.add(f.path); else ui.chosen.delete(f.path);
          ui.drawn = null; redraw();
        }));
        const st = el('td', 'git-status');
        st.append(el('code', '', f.status));
        const p = el('td');
        p.append(el('code', '', f.orig ? `${f.orig} → ${f.path}` : f.path));
        tr.append(c, st, p);
        tr.tabIndex = 0;
        const pick = async () => { ui.sel = f.path; ui.commit = null; await loadDiff(); redraw(); };
        tr.addEventListener('click', pick);
        tr.addEventListener('keydown', ev => { if (ev.key === 'Enter') pick(); });
        body.append(tr);
      }
    }
    table.append(body);
    card.append(table);

    const msg = el('textarea', 'git-message');
    msg.rows = 3;
    msg.placeholder = 'Commit message (Conventional Commits)';
    msg.value = ui.message;
    const n = ui.chosen.size;
    const draft = button('Draft message with planner', 'b', b => runBusy(b, async () => {
      err.textContent = '';
      const paths = [...ui.chosen];
      const uuids = new Set(paths.map(p => {
        const g = (ui.data.groups || []).find(x => x.files.some(f => f.path === p));
        return g ? g.uuid : null;
      }));
      const uuid = uuids.size === 1 ? [...uuids][0] : null;
      try {
        const q = paths.map(p => `path=${encodeURIComponent(p)}`).join('&');
        const stat = (await api.get(`/api/git/diff-stat?${q}`)).stat;
        await api.openPlannerSession(uuid, { send: draftText(paths, stat) });
      } catch (e) { err.textContent = `Draft message: ${e.message}`; }
    }));
    draft.disabled = !n;
    const commit = button(`Commit ${n} file(s)`, 'b p', b => runBusy(b, async () => {
      err.textContent = '';
      try {
        const out = await api.post('/api/git/commit', { paths: [...ui.chosen], message: ui.message });
        ui.message = '';
        ui.chosen.clear();
        ui.notice = `Committed ${out.hash.slice(0, 7)}.`;
        await refresh();
      } catch (e) { err.textContent = `Commit: ${e.message}`; }
    }));
    commit.disabled = !n || !ui.message.trim();
    msg.addEventListener('input', () => {
      ui.message = msg.value;
      commit.disabled = !ui.chosen.size || !ui.message.trim();
    });
    const err = el('div', 'err small');
    const row = el('div', 'row git-actions');
    row.append(draft, commit);
    card.append(msg, row, err);
    if (ui.notice) card.append(el('div', 'note', ui.notice));
    return card;
  }

  function diffCard() {
    const card = el('div', 'card');
    const c = ui.commit;
    const diff = c ? c.diff : ui.diff;
    if (c) {
      card.append(el('div', 'lbl', `Commit · ${c.hash.slice(0, 7)}`), el('div', 'git-subject', c.subject));
      if (c.body) card.append(el('div', 'git-body small', c.body));
      if (c.author) card.append(el('div', 'muted small', `${c.author} · ${c.date}`));
      if (c.truncated) card.append(el('div', 'alert warn small', 'The diff is too large; only its start is shown.'));
    } else card.append(el('div', 'lbl', ui.sel ? `Diff · ${ui.sel}` : 'Diff'));
    const box = el('div', 'diff');
    if (!diff) box.append(el('span', 'hdr', 'No changes.'));
    for (const line of (diff || '').split('\n')) {
      if (!diff) break;
      const cls = line.startsWith('+') && !line.startsWith('+++') ? 'add'
        : line.startsWith('-') && !line.startsWith('---') ? 'del' : 'hdr';
      box.append(el('div', cls, line));
    }
    card.append(box);
    return card;
  }

  function remoteCard() {
    const card = el('div', 'card');
    const r = ui.data.remote || {};
    const rebase = ui.data.rebase || { active: false, conflicts: [] };
    const head = el('div', 'row between');
    head.append(el('span', '', r.upstream
      ? `${r.upstream} · ${r.ahead} ahead · ${r.behind} behind`
      : 'No upstream: push is disabled.'));
    const err = el('div', 'err small');
    const act = el('div', 'row');
    const doPush = async () => {
      const out = await api.post('/api/git/push', {});
      ui.pushError = out.rejected ? out.message : '';
      ui.notice = out.rejected ? '' : 'Pushed.';
    };
    const fetchB = button('Fetch', 'b', b => runBusy(b, async () => {
      err.textContent = '';
      try { await api.post('/api/git/fetch', {}); await refresh(); } catch (e) { err.textContent = `Fetch: ${e.message}`; }
    }));
    const pushB = button(`Push${r.ahead ? ` ${r.ahead}` : ''}`, 'b p', b => runBusy(b, async () => {
      err.textContent = '';
      try { await doPush(); await refresh(); } catch (e) { err.textContent = `Push: ${e.message}`; }
    }));
    pushB.disabled = !r.upstream || !r.ahead || rebase.active;
    act.append(fetchB, pushB);
    head.append(act);
    card.append(head, err);

    const afterRebase = async out => {
      if (out.ok) { await doPush(); } else { ui.pushError = ''; err.textContent = out.message || ''; }
      await refresh();
    };
    if (ui.pushError && !rebase.active) {
      const box = el('div', 'alert error git-alert');
      box.append(el('div', '', ui.pushError));
      const row = el('div', 'row');
      row.append(button('Pull (rebase), then push', 'b sm p', b => runBusy(b, async () => {
        err.textContent = '';
        try { await afterRebase(await api.post('/api/git/pull-rebase', {})); } catch (e) { err.textContent = `Pull: ${e.message}`; }
      })));
      box.append(row);
      card.append(box);
    }
    if (rebase.active) {
      const box = el('div', 'alert warn git-alert');
      const text = el('div');
      text.append(rebase.conflicts.length ? 'Rebase stopped: conflict in ' : 'Rebase stopped. ');
      rebase.conflicts.forEach((f, i) => { if (i) text.append(', '); text.append(el('code', '', f)); });
      text.append(rebase.conflicts.length ? '. ' : '',
        'Resolve the conflict outside the GUI (editor or terminal), then continue.');
      const row = el('div', 'row');
      row.append(
        button('Continue rebase, then push', 'b sm p', b => runBusy(b, async () => {
          err.textContent = '';
          try { await afterRebase(await api.post('/api/git/rebase-continue', {})); } catch (e) { err.textContent = `Continue: ${e.message}`; }
        })),
        button('Abort rebase', 'b sm', b => {
          if (!window.confirm('Abort the rebase? The branch returns to its state before the pull.')) return;
          runBusy(b, async () => {
            err.textContent = '';
            try { await api.post('/api/git/rebase-abort', {}); ui.pushError = ''; await refresh(); } catch (e) { err.textContent = `Abort: ${e.message}`; }
          });
        }));
      box.append(text, row);
      card.append(box);
    }
    return card;
  }

  function historyCard() {
    const card = el('div', 'card');
    const table = el('table');
    const body = el('tbody');
    if (!ui.commits.length) {
      const tr = el('tr');
      tr.append(el('td', 'muted', 'No commits.'));
      body.append(tr);
    }
    for (const c of ui.commits.slice(0, HISTORY_ROWS)) {
      const tr = el('tr', `click ${ui.commit && ui.commit.hash === c.hash ? 'sel' : ''}`.trim());
      tr.dataset.tip = 'git.history-commit';
      tr.tabIndex = 0;
      tr.addEventListener('click', () => pickCommit(c));
      tr.addEventListener('keydown', ev => { if (ev.key === 'Enter') pickCommit(c); });
      const h = el('td');
      h.append(el('code', '', c.short));
      const chips = el('td');
      if (c.approval) chips.append(chip('approval', 's-await', 'git.mark-approval'), ' ');
      if (c.remote) chips.append(chip('from remote', '', 'git.mark-from-remote'), ' ');
      if (c.not_pushed && !c.remote) chips.append(chip('not pushed', 's-current', 'git.mark-not-pushed'));
      tr.append(h, el('td', '', c.subject), chips);
      body.append(tr);
    }
    table.append(body);
    card.append(table);
    return card;
  }

  function draw() {
    const title = el('h1', '', 'Git ');
    if (!ui.data) {
      root.replaceChildren(title, el('p', 'err', ui.error || 'Loading…'));
      return;
    }
    if (!ui.data.repository) {
      root.replaceChildren(title, el('p', 'err', ui.data.error ? `Git unavailable: ${ui.data.error}` : 'Not a git repository'));
      return;
    }
    title.append(el('span', 'muted small', ui.data.branch ? `branch ${ui.data.branch}` : 'detached HEAD'));
    const grid = el('div', 'grid');
    grid.append(changesCard(), diffCard());
    const parts = [title, grid];
    if (ui.error) parts.push(el('p', 'err', ui.error));
    parts.push(el('h2', '', 'Remote'), remoteCard(), el('h2', '', 'History'), historyCard());
    const page = el('div', 'git-screen');
    page.append(...parts);
    root.replaceChildren(page);
  }

  api.on('state', data => {
    const areas = (data && data.areas) || [];
    if (areas.some(a => ['git', 'workspace'].includes(a))) refresh();
  });
  await refresh();
}
