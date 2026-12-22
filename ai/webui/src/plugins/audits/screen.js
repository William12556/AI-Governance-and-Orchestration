/*
  Audits screen (design-7d400678 §7.9, §7.13; requirements FR-11;
  change-af917615 FR-08), after the prototype's vAudits.
  Start card: target (the whole project or an open work item), auditor
  model (the reviewer role's provider's models, default the reviewer
  role's model) and Start ad-hoc audit, disabled with the reason while the
  engine runs; the planner proposes the audit index in the target's
  session and Accept there starts the run. Reports table (audit, class,
  target, status, findings by severity); the selected report's details:
  class, target, auditor, report path, the autonomy recommendation
  read-only, and each finding with severity, origin, location, text and
  its disposition or its three actions (Create issue with planner, Add to
  task register, No action with a reason). 'Ask planner about this audit'
  and 'Close audit' (enabled only when every finding has a disposition;
  window.confirm). Sessions opened by the routes are shown as the Task
  register screen does (showSession).
  change-6a18c2a1 (FR-02): the report's warnings, such as a dispositions
  block the GUI did not record, are shown above its findings. Text is set with textContent only;
  no inline script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const SEVERITY_ORDER = ['critical', 'high', 'medium', 'low', 'info'];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function button(label, onClick, className) {
  const b = el('button', className || 'b sm', label);
  b.type = 'button';
  b.addEventListener('click', () => runBusy(b, onClick));
  return b;
}

/* change-af917615 (FR-08): the session a route opened, shown in the chat region */
export async function showSession(api, out) {
  if (typeof api.openSession === 'function') {
    await api.openSession(out.session);
    return `Session ${out.title || out.session} opened.`;
  }
  if (out.kind === 'item' && out.uuid) {
    await api.openPlannerSession(out.uuid);
    return `Session ${out.title || out.session} opened.`;
  }
  return `Session ${out.title || out.session} opened — select it in the chat list`;
}

export function counts(report) {
  const c = report.counts || {};
  const shown = SEVERITY_ORDER.filter(s => c[s]).map(s => `${s[0].toUpperCase()} ${c[s]}`);
  // change-a0ffeb1d (FR-06): every other severity counts as unknown, so a report with findings never shows 'none'
  const unknown = Object.keys(c).filter(s => !SEVERITY_ORDER.includes(s)).reduce((n, s) => n + c[s], 0);
  if (unknown) shown.push(`${unknown} unknown`);
  return shown.length ? shown.join(' · ') : 'none';
}

export async function render(api) {
  const root = api.element;
  // wanted, gone: change-a4efecdd (FR-02): the report a link named, selected once; the line when it is not listed
  const st = { wanted: (api.params && api.params.report) || null, gone: '', data: null, models: null, sel: null, target: 'project', model: '', reasons: {} };

  const startCard = el('div', 'card audits-start');
  const reportsCard = el('div', 'card audits-reports');
  const goneLine = el('div');
  const detail = el('div', 'audits-detail');
  const noteLine = el('div', 'small muted');
  const screen = el('div', 'audits-screen');
  screen.append(el('h1', null, 'Audits'), goneLine, startCard, el('h2', null, 'Reports'), reportsCard, detail, noteLine);
  root.replaceChildren(screen);

  function say(text, isError) {
    noteLine.textContent = text;
    noteLine.className = isError ? 'small err' : 'small muted';
  }

  async function guarded(fn) {
    try { await fn(); } catch (err) { say(err.message, true); }
  }

  async function load() {
    const data = await api.get('/api/audits/');
    let models = st.models;
    if (!models) {
      try { models = await api.get('/api/chat/models'); } catch { models = { providers: [] }; }
    }
    if (!api.active()) return;
    st.data = data;
    st.models = models;
    if (st.wanted) {
      if (data.reports.some(r => r.path === st.wanted)) st.sel = st.wanted;
      else st.gone = `Report ${st.wanted} is no longer available`;
      st.wanted = null;
    }
    if (st.sel && !data.reports.some(r => r.path === st.sel)) st.sel = null;
    if (!st.sel && data.reports.length) st.sel = (data.reports.find(r => r.status === 'open') || data.reports[0]).path;
    draw();
  }

  function selected() {
    return st.data && st.data.reports.find(r => r.path === st.sel);
  }

  function drawStart() {
    const line = el('div', 'row');
    const target = el('select');
    target.id = 'audTarget';
    const whole = el('option', null, 'whole project');
    whole.value = 'project';
    target.append(whole);
    for (const t of st.data.targets) {
      const o = el('option', null, `work item ${t.uuid}${t.title ? ' · ' + t.title : ''}${t.paused ? ' (' + t.paused + ')' : ''}`);
      o.value = t.uuid;
      target.append(o);
    }
    target.value = st.target;
    if (target.value !== st.target) { st.target = 'project'; target.value = 'project'; }
    target.addEventListener('change', () => { st.target = target.value; });
    const model = el('select');
    model.id = 'audBy';
    const auditor = st.data.auditor;
    const provider = auditor && st.models ? (st.models.providers || []).find(p => p.name === auditor.provider) : null;
    const names = provider && provider.usable ? [...provider.models] : [];
    if (auditor && !names.includes(auditor.model)) names.unshift(auditor.model);
    if (!names.length) {
      const o = el('option', null, 'the engine roles\u2019 models');
      o.value = '';
      model.append(o);
    }
    for (const m of names) {
      const o = el('option', null, auditor && m === auditor.model ? `${m} (reviewer role)` : m);
      o.value = m;
      model.append(o);
    }
    model.value = st.model || (auditor ? auditor.model : '');
    model.addEventListener('change', () => { st.model = model.value; });
    const start = button('Start ad-hoc audit', () => guarded(async () => {
      const body = { target: st.target };
      if (model.value) body.model = model.value;
      const out = await api.post('/api/audits/start', body);
      say(`${await showSession(api, out)} The planner proposes the audit index; Accept starts the audit run.`);
    }), 'b p');
    start.disabled = !!st.data.engine_busy;
    if (st.data.engine_busy) start.title = st.data.busy_reason || 'The engine is busy.';
    const lt = el('label', 'muted', 'Target');
    lt.htmlFor = 'audTarget';
    const lm = el('label', 'muted', 'Auditor');
    lm.htmlFor = 'audBy';
    line.append(lt, target, lm, model, start);
    const note = el('div', 'note', 'An audit is an engine run of type audit; it appears in the Engine screen and its '
      + 'run history. The planner proposes the audit index in the target\u2019s session; Accept there writes it and '
      + 'starts the run. The auditor defaults to the reviewer role\u2019s model.'
      + (st.data.engine_busy ? ` ${st.data.busy_reason}.` : ''));
    startCard.replaceChildren(line, note);
  }

  function statusChip(r) {
    const [text, className, tip] = r.status === 'closed' ? ['closed', 'chip s-done', 'audit.state-closed']
      : r.open.length ? ['triage', 'chip s-await', 'audit.state-triage'] : ['ready to close', 'chip s-await', 'audit.state-ready'];
    const chip = el('span', className, text);
    chip.dataset.tip = tip;  // change-a4efecdd (FR-03)
    return chip;
  }

  function drawReports() {
    const table = el('table');
    const thead = el('thead');
    const hr = el('tr');
    for (const h of ['Audit', 'Class', 'Target', 'Status', 'Findings']) hr.append(el('th', null, h));
    thead.append(hr);
    const tbody = el('tbody');
    for (const r of st.data.reports) {
      const tr = el('tr', `click${r.path === st.sel ? ' sel' : ''}`);
      const id = el('td');
      id.append(el('code', null, r.id));
      const target = el('td');
      target.append(el('code', null, r.target));
      tr.append(id, el('td', null, r.class || '—'), target, el('td'), el('td', null, counts(r)));
      tr.children[3].append(statusChip(r));
      tr.addEventListener('click', () => { st.sel = r.path; st.gone = ''; draw(); });
      tbody.append(tr);
    }
    if (!st.data.reports.length) {
      const tr = el('tr');
      const td = el('td', 'muted small', 'No audit reports in ai/workspace/audit/.');
      td.colSpan = 5;
      tr.append(td);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    reportsCard.replaceChildren(table);
  }

  /* change-3a3db5d6 (FR-09): a disposition chip with its help text */
  function tipped(tip, text) {
    const node = el('span', 'chip s-done', text);
    node.dataset.tip = tip;
    return node;
  }

  function dispositionCell(r, f) {
    const td = el('td', 'audits-disp');
    const d = f.disposition;
    if (d) {
      if (d.action === 'issue') {
        const ref = d.uuid || (d.ref && d.ref.startsWith('session:') ? null : d.ref);
        td.append(tipped('audit.disposition-issue', ref ? `issue ${ref}` : 'issue (in planner session)'));
      } else if (d.action === 'task') {
        td.append(tipped('audit.disposition-task', 'task register'));
      } else {
        td.append(tipped('audit.disposition-none', 'no action'));
        if (d.reason) td.append(el('span', 'muted small', ` ${d.reason}`));
      }
      return td;
    }
    if (r.status !== 'open') return td;
    const acts = el('div', 'row');
    acts.append(
      button('Create issue with planner', () => guarded(async () => {
        const out = await api.post('/api/audits/issue', { report: r.path, finding: f.id });
        say(await showSession(api, out));
        await load();
      })),
      button('Add to task register', () => guarded(async () => {
        const out = await api.post('/api/audits/task', { report: r.path, finding: f.id });
        say(`${await showSession(api, out)} Accept the proposed entry to record the disposition.`);
      })));
    const none = el('div', 'row audits-none');
    const input = el('input');
    input.type = 'text';
    input.placeholder = 'Reason for no action';
    input.setAttribute('aria-label', `Reason for no action on ${f.id}`);
    input.value = st.reasons[`${r.path} ${f.id}`] || '';
    input.addEventListener('input', () => { st.reasons[`${r.path} ${f.id}`] = input.value; });
    const go = button('No action', () => guarded(async () => {
      const reason = input.value.trim();
      if (!reason) { say('Give a reason for no action.', true); input.focus(); return; }
      await api.post('/api/audits/dispose', { report: r.path, finding: f.id, action: 'none', reason });
      delete st.reasons[`${r.path} ${f.id}`];
      say(`${f.id}: no action recorded.`);
      await load();
    }));
    none.append(input, go);
    td.append(acts, none);
    return td;
  }

  function drawDetail() {
    const r = selected();
    if (!r) { detail.replaceChildren(); return; }
    const head = el('div', 'row between audits-head');
    const title = el('h2', null, r.id);
    const buttons = el('div', 'row');
    if (r.status === 'open' && r.open.length) {
      buttons.append(button('Ask planner about this audit', () => guarded(async () => {
        const out = await api.post('/api/audits/ask', { report: r.path });
        say(await showSession(api, out));
      })));
    }
    if (r.status === 'open') {
      const close = button('Close audit', () => guarded(async () => {
        if (!window.confirm(`Close ${r.id}? The report and its index move to ai/workspace/audit/closed/.`)) return;
        const out = await api.post('/api/audits/close', { report: r.path });
        st.sel = out.path;
        say(`Closed: ${out.path}`);
        await load();
      }), 'b sm p');
      close.disabled = r.open.length > 0;
      if (r.open.length) close.title = `Findings without a disposition: ${r.open.join(', ')}`;
      buttons.append(close);
    }
    head.append(title, buttons);

    const info = el('div', 'card small');
    const kv = el('div', 'kv');
    const pair = (label, value, code) => {
      kv.append(el('span', 'muted', label));
      const v = el('span');
      if (code) v.append(el('code', null, value)); else v.textContent = value;
      kv.append(v);
    };
    pair('Class', r.class || '—');
    pair('Target', r.target, true);
    pair('Auditor', r.auditor || '—', !!r.auditor);
    pair('Report', r.path, true);
    if (r.index) pair('Index', r.index, true);
    if (r.autonomy) {
      kv.append(el('span', 'muted', 'Autonomy recommendation'));
      const v = el('span', null, r.autonomy);
      v.append(el('span', 'muted', ' (read-only; not acted on until the recursive governance cycle exists)'));
      kv.append(v);
    }
    info.append(kv);

    // change-6a18c2a1 (FR-02): above the findings
    const warnings = (r.warnings || []).map(text => el('div', 'alert notice small', text));

    const findings = el('div', 'card audits-findings');
    const table = el('table');
    const thead = el('thead');
    const hr = el('tr');
    for (const h of ['Finding', 'Severity', 'Origin', 'Location', 'Text', 'Disposition']) hr.append(el('th', null, h));
    thead.append(hr);
    const tbody = el('tbody');
    for (const f of r.findings) {
      const tr = el('tr');
      const id = el('td');
      id.append(el('code', null, f.id));
      const loc = el('td', 'small');
      loc.append(el('code', null, f.location || '—'));
      tr.append(id, el('td', null, f.severity), el('td', 'muted small', f.origin), loc, el('td', null, f.text),
        dispositionCell(r, f));
      tbody.append(tr);
    }
    if (!r.findings.length) {
      const tr = el('tr');
      const td = el('td', 'muted small', 'No findings.');
      td.colSpan = 6;
      tr.append(td);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    findings.append(table, el('div', 'note', 'Every finding needs a disposition before the audit can be closed. '
      + 'Dispositions are recorded in the audit report. Low findings that are not security-relevant normally go to '
      + 'the task register (governance P02.11).'));
    detail.replaceChildren(head, info, ...warnings, findings);
  }

  function draw() {
    if (!st.data) return;
    goneLine.replaceChildren(...(st.gone ? [el('div', 'alert notice small', st.gone)] : []));
    drawStart();
    drawReports();
    drawDetail();
  }

  api.on('state', data => {
    if (!api.active()) return;
    const areas = (data && data.areas) || [];
    if (!areas.some(a => ['audits', 'workspace', 'engine', 'tasks', 'config'].includes(a))) return;
    const typing = () => document.activeElement && root.contains(document.activeElement)
      && ['INPUT', 'SELECT'].includes(document.activeElement.tagName);
    const redo = () => { if (api.active() && !typing()) guarded(load); };
    if (interacting()) afterInteraction(redo); else redo();
  });

  await guarded(load);
}
