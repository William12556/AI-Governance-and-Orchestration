/*
  Task register screen (design-7d400678 §7.6, §7.13; requirements FR-10;
  change-af917615 FR-05), after the prototype's vTasks.
  The table of ai/task.md with the columns ID, Item, Status and References
  and the GUI's Actions column: a status chip with the note after it and
  '(automatic)' for a linked row with the linked status; a work item's UUID
  opens its details (api.open('items', {uuid})); one button per action the
  governance model allows for the row's status. Defer, Park and Drop ask
  for the reason inline; Drop also asks window.confirm. Below: a text field
  with Add (the operator's words) and 'Ask planner to word it'.
  Start work item and Ask planner open their session server-side; the
  screen then opens it with api.openSession(id) when the shell has it,
  else with api.openPlannerSession(uuid) for a work item session, else it
  says 'Session <name> opened — select it in the chat list'.
  Without task_register rules in the manifest the table is read-only with a
  notice. Text is set with textContent only; no inline script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy, interacting, afterInteraction } from '/static/busy.js';

const LABELS = { plan: 'Plan', defer: 'Defer', park: 'Park', drop: 'Drop', start: 'Start work item', resume: 'Resume' };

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

/* change-af917615 (FR-05): the session a route opened, shown in the chat region */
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

/* change-a4efecdd (FR-03): tips of the status keywords of ai/task.md (governance P00.20) */
const STATUS_TIP = { Active: 'register.status-active', Planned: 'register.status-planned', 'Open — not raised': 'register.status-open',
  Deferred: 'register.status-deferred', Parked: 'register.status-parked' };

export async function render(api) {
  const root = api.element;
  const st = { data: null, reasonFor: null, note: '', error: false };

  const head = el('h1', null, 'Task register ');
  const pathNote = el('span', 'muted small', 'ai/task.md');
  head.append(pathNote);
  const notice = el('div', 'alert info small');
  const tableCard = el('div', 'card tscroll grow');
  const addCard = el('div', 'card tasks-add');
  const noteLine = el('div', 'small muted');
  const screen = el('div', 'fill tasks-screen');
  screen.append(head, notice, tableCard, addCard, noteLine);
  root.replaceChildren(screen);

  function say(text, isError) {
    st.note = text;
    st.error = !!isError;
    noteLine.textContent = text;
    noteLine.className = isError ? 'small err' : 'small muted';
  }

  async function guarded(fn) {
    try { await fn(); } catch (err) { say(err.message, true); }
  }

  async function load() {
    const data = await api.get('/api/tasks/');
    if (!api.active()) return;
    st.data = data;
    draw();
  }

  function statusClass(row) {
    const rules = st.data.rules;
    if (!rules || !row.status) return '';
    if (row.status === rules.linked) return 's-current';
    if (rules.paused.includes(row.status)) return 's-await';
    return '';
  }

  function statusCell(row) {
    const td = el('td');
    const chip = el('span', `chip ${statusClass(row)}`.trim(), row.status || row.status_text || '—');
    if (STATUS_TIP[row.status]) chip.dataset.tip = STATUS_TIP[row.status];
    td.append(chip);
    if (row.note) td.append(el('span', 'muted small', ` — ${row.note}`));
    if (row.automatic) td.append(el('span', 'muted small', ' (automatic)'));
    return td;
  }

  function idCell(row) {
    const td = el('td');
    if (row.uuid) {
      const a = el('a', 'uuid', row.uuid);
      a.href = '#';
      a.title = row.title ? `${row.uuid} ${row.title}` : row.uuid;
      a.addEventListener('click', ev => { ev.preventDefault(); api.open('items', { uuid: row.uuid }); });
      td.append(a);
    } else {
      td.append(el('span', 'muted', row.id || '—'));
    }
    return td;
  }

  async function act(row, action, reason) {
    const body = { row: row.key, action };
    if (reason !== undefined) body.reason = reason;
    st.data = await api.post('/api/tasks/action', body);
    st.reasonFor = null;
    say(`${LABELS[action] || action}: ${row.item}`);
    draw();
  }

  function reasonBox(row, action) {
    const box = el('div', 'row tasks-reason');
    const input = el('input');
    input.type = 'text';
    input.placeholder = `Reason to ${action}`;
    input.setAttribute('aria-label', `Reason to ${action}`);
    const go = button(LABELS[action], async () => {
      const reason = input.value.trim();
      if (!reason) { say('Give a reason.', true); input.focus(); return; }
      if (action === 'drop' && !window.confirm(`Drop this row from ai/task.md?\n\n${row.item}`)) return;
      await guarded(() => act(row, action, reason));
    }, 'b sm p');
    const cancel = button('Cancel', () => { st.reasonFor = null; draw(); });
    input.addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.isComposing) { ev.preventDefault(); go.click(); } });
    box.append(input, go, cancel);
    setTimeout(() => input.focus(), 0);
    return box;
  }

  function actionsCell(row) {
    const td = el('td', 'tasks-actions');
    const rules = st.data.rules;
    if (st.reasonFor && st.reasonFor.key === row.key) {
      td.append(reasonBox(row, st.reasonFor.action));
      return td;
    }
    const box = el('div', 'row tasks-buttons');
    for (const action of row.actions) {
      if (action === 'start') {
        box.append(button(LABELS.start, () => guarded(async () => {
          const out = await api.post('/api/tasks/start', { row: row.key });
          say(await showSession(api, out));
        })));
      } else if (rules && rules.reason_required.includes(action)) {
        box.append(button(LABELS[action] || action, () => { st.reasonFor = { key: row.key, action }; draw(); }));
      } else {
        box.append(button(LABELS[action] || action, () => guarded(() => act(row, action))));
      }
    }
    td.append(box);
    return td;
  }

  function drawTable() {
    const table = el('table');
    const thead = el('thead');
    const hr = el('tr');
    for (const h of ['ID', 'Item', 'Status', 'References', 'Actions']) {
      const th = el('th', h === 'Actions' ? 'tasks-acthead' : null, h);
      hr.append(th);
    }
    thead.append(hr);
    const tbody = el('tbody');
    for (const row of st.data.rows) {
      const tr = el('tr');
      const refs = el('td', 'small');
      if (row.references) refs.append(el('code', null, row.references));
      tr.append(idCell(row), el('td', null, row.item), statusCell(row), refs, actionsCell(row));
      tbody.append(tr);
    }
    if (!st.data.rows.length) {
      const tr = el('tr');
      const td = el('td', 'muted small', st.data.exists ? 'No rows.' : 'ai/task.md does not exist yet; the first row creates it.');
      td.colSpan = 5;
      tr.append(td);
      tbody.append(tr);
    }
    table.append(thead, tbody);
    tableCard.replaceChildren(table);
  }

  function drawAdd() {
    const rules = st.data.rules;
    const line = el('div', 'row');
    const input = el('input', 'tasks-new');
    input.id = 'newTask';
    input.type = 'text';
    input.placeholder = 'New task, or a rough idea for the planner to word';
    input.setAttribute('aria-label', 'New task');
    const add = button('Add', () => guarded(async () => {
      const item = input.value.trim();
      if (!item) { say('Write the task first.', true); input.focus(); return; }
      const out = await api.post('/api/tasks/add', { item });
      st.data = out.register;
      say(`Added: ${out.row.item}`);
      draw();
    }), 'b');
    const ask = button('Ask planner to word it', () => guarded(async () => {
      const out = await api.post('/api/tasks/ask', { item: input.value.trim() });
      input.value = '';
      say(await showSession(api, out));
    }), 'b');
    add.disabled = !rules;
    ask.disabled = !rules;
    line.append(input, add, ask);
    const text = rules
      ? `ID, Item, Status and References are the columns of ai/task.md (governance P00.20); Actions is the GUI's column. `
        + `Facts are set automatically: a new row is “${rules.initial}”, a row with a work item in progress is `
        + `“${rules.linked}”, and a row is removed when its work item is accepted. Decisions are actions, offered only `
        + `where the governance model allows them; ${rules.reason_required.map(a => LABELS[a] || a).join(', ')} record `
        + `your reason. A ${rules.paused.join(' or ').toLowerCase()} work item cannot be run; its documents can still be `
        + 'written and approved.'
      : 'The governance model defines no task register rules; rows cannot be changed here.';
    addCard.replaceChildren(line, el('div', 'note', text));
  }

  function draw() {
    if (!st.data) return;
    notice.textContent = st.data.notice || '';
    notice.hidden = !st.data.notice;
    drawTable();
    drawAdd();
  }

  api.on('state', data => {
    if (!api.active()) return;
    const areas = (data && data.areas) || [];
    if (!areas.some(a => ['tasks', 'workspace', 'config'].includes(a))) return;
    const typing = () => document.activeElement && root.contains(document.activeElement)
      && document.activeElement.tagName === 'INPUT';
    const redo = () => { if (api.active() && !typing() && !st.reasonFor) guarded(load); };
    if (interacting()) afterInteraction(redo); else redo();
  });

  await guarded(load);
}
