/*
  Documents screen (design-7d400678 §5.2, §10.1; requirements FR-05-02;
  change-b82c3087).
  List of the governance documents of the kinds declared in the manifest's
  documents: block, with search by UUID, title or path, a kind filter and
  "Show closed" (off by default). Selecting a document shows its root fields,
  generated fields marked, then each other top-level key as a collapsible
  section; keys outside the template are marked "not in template"; a parse
  error is shown as text. api.params: {path} selects that document.
  Re-fetched on state events, keeping search, filter and selection.
  List and details are divided by a draggable divider (change-7517d2b2).

  change-b93e1a9b (work item 2c2):
  FR-08  pending new-document proposals (GET /api/proposals?state=pending)
         are rows marked 'Proposed' above the documents; selecting one shows
         the proposed fields and groups in the structured form, highlighted.
         A document's pending revisions are shown next to the current group.
         Each proposal has Accept, Edit (YAML text areas, then Save: POST
         /api/proposals/{id}/edit with format yaml) and Reject with a reason.
  FR-09  each group (and the root fields as 'fields') of an open, not closed
         document has Ask planner to revise (a note, posted to the work
         item's planner session through api.openPlannerSession and the chat
         messages route) and Edit directly (POST /api/docs/{uuid}/{kind}).
         Closed documents stay read-only (P00.14).
  FR-10  a document without a YAML block is shown as text with its notice.
  FR-11  a view response is applied only when it belongs to the selected row
         and the latest view request; a list response only when it belongs
         to the latest list request.
  FR-12  the details heading stays visible while the details scroll; the
         selected row is centred in the list when the details open or the
         selection changes.
  The screen posts only to /api/proposals/, /api/docs/<uuid>/<kind> and the
  chat messages route of the session api.openPlannerSession opens.

  change-94f50b11:
  FR-01  Accept, Save, Send rejection and Send to planner run through runBusy.
  FR-02  a state event redraws only when the fetched data differs from the
         data last drawn, and not while interacting().
  FR-03  a proposal whose session's reply runs shows a notice instead of
         Accept, Edit and Reject.
  FR-04  api.params {proposal: p-id} selects that proposed row.
  FR-09  Save of Edit directly and of the proposal Edit closes the editor
         only when the request succeeds; the text areas' text is kept in a
         drafts map while the editor is open, so an error leaves the editor
         open with the operator's text and the error below it.
  Text is set with textContent only; no inline script or style (CSP).
  change-347c1afe (FR-02): a queued redraw draws nothing once another screen
  is shown (api.active()).

  change-9796bd57:
  FR-02  proposalTools returns its parts: head (the action row and the
         rejection reason row, or the running notice) and body (the editor,
         the error and the result notes). drawProposed puts head in the
         sticky details heading (.dhead) after the h2 and body in the card;
         revisionPair keeps both as one block beside the pair.
  FR-06  the Path cell of a proposed row is '—'; the summary stays in the
         details and in the search.

  change-c797fb0f (FR-02): the error element and the result notes of a
  proposal's actions are in head, below the action and reason rows (or the
  running notice); body holds the editor only.
  change-9d647a8e (FR-06): parity with the prototype's vDocuments: status
  and closed state as chips (a status chip carries the tip status.<status>,
  FR-02) and the note under the list. The prototype's single State column
  is not followed: kind, title and path stay, as the list holds every kind.
  change-3a3db5d6 (FR-06): api.params {related: path} shows a workspace
  document that is not listed here as text, without actions.
  Copyright (c) 2026 William Watson. MIT License.
*/

import { splitPane } from '/static/split.js';
import { runBusy, interacting, afterInteraction } from '/static/busy.js';  // change-94f50b11

const ROOT_GROUP = 'fields';  // change-b93e1a9b: the root fields as a group (chat/proposals.py)
const PROPOSAL = 'proposal:';  // selection key prefix of a proposed new document
// change-94f50b11 (FR-03)
const RUNNING_NOTICE = 'A reply of the planner is running; the proposal can be decided when it ends.';

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function cell(content, className) {
  const td = el('td', className);
  if (content instanceof Node) td.append(content); else td.textContent = content;
  return td;
}

function button(text, className, onClick) {
  const b = el('button', className, text);
  b.type = 'button';
  b.addEventListener('click', onClick);
  return b;
}

/* change-94f50b11 (FR-01): a button whose action runs through runBusy */
function busyButton(text, className, fn) {
  const b = button(text, className, () => runBusy(b, fn));
  return b;
}

function isScalar(value) {
  return value === null || typeof value !== 'object';
}

function scalar(value) {
  return value === null ? 'null' : String(value);
}

/* Mappings and lists as indented key/value lines. */
function lines(value, indent, out) {
  const pad = ' '.repeat(indent);
  if (Array.isArray(value)) {
    if (!value.length) out.push(`${pad}[]`);
    for (const v of value) {
      if (isScalar(v)) out.push(`${pad}- ${scalar(v)}`);
      else { out.push(`${pad}-`); lines(v, indent + 2, out); }
    }
  } else if (!isScalar(value)) {
    const keys = Object.keys(value);
    if (!keys.length) out.push(`${pad}{}`);
    for (const k of keys) {
      const v = value[k];
      if (isScalar(v)) out.push(`${pad}${k}: ${scalar(v)}`);
      else { out.push(`${pad}${k}:`); lines(v, indent + 2, out); }
    }
  } else {
    out.push(pad + scalar(value));
  }
  return out;
}

function valueNode(value) {
  if (isScalar(value)) return el('span', '', scalar(value));
  return el('pre', 'doctext', lines(value, 0, []).join('\n'));
}

/* ---------- YAML text for the edit areas (change-b93e1a9b, FR-08, FR-09) ---------- */
const PLAIN = /^[A-Za-z_][A-Za-z0-9 _.,/()+'-]*$/;
const RESERVED = /^(true|false|yes|no|on|off|null|y|n|~)$/i;
const DATE = /^\d{4}-\d{2}-\d{2}$/;  // left plain, so a YAML date stays a date

function yamlString(s) {
  if (DATE.test(s)) return s;
  if (s !== '' && PLAIN.test(s) && !RESERVED.test(s) && s.trim() === s && !s.includes(': ') && !s.includes(' #')) return s;
  return JSON.stringify(s);  // a JSON string is a YAML double-quoted scalar
}

function yamlScalar(v) {
  if (v === null || v === undefined) return 'null';
  if (typeof v === 'string') return yamlString(v);
  return String(v);
}

function blockText(s, pad) {
  // a literal block for multi-line text; null (JSON quoting) when a literal block cannot hold it exactly
  if (!s.includes('\n') || /[\r\t]/.test(s)) return null;
  const body = s.endsWith('\n') ? s.slice(0, -1) : s;
  if (/^[ \n]/.test(body) || body.endsWith('\n')) return null;
  return `${s.endsWith('\n') ? '|' : '|-'}\n${body.split('\n').map(l => (l ? pad + l : '')).join('\n')}`;
}

function yamlValue(value, indent) {
  const pad = '  '.repeat(indent);
  if (Array.isArray(value)) {
    if (!value.length) return ' []';
    return '\n' + value.map(item => {
      if (!isScalar(item) && (Array.isArray(item) ? item.length : Object.keys(item).length)) {
        const sub = yamlValue(item, indent + 1).replace(/^\n/, '');
        return `${pad}- ${sub.trimStart()}`;
      }
      return `${pad}- ${inline(item, indent + 1)}`;
    }).join('\n');
  }
  if (!isScalar(value)) {
    const keys = Object.keys(value);
    if (!keys.length) return ' {}';
    return '\n' + keys.map(k => {
      const v = value[k];
      const nested = !isScalar(v) && (Array.isArray(v) ? v.length : Object.keys(v).length);
      return nested ? `${pad}${yamlString(k)}:${yamlValue(v, indent + 1)}` : `${pad}${yamlString(k)}: ${inline(v, indent + 1)}`;
    }).join('\n');
  }
  return ` ${inline(value, indent)}`;
}

function inline(v, indent) {
  if (Array.isArray(v)) return '[]';
  if (!isScalar(v)) return '{}';
  if (typeof v === 'string') return blockText(v, '  '.repeat(indent)) || yamlScalar(v);
  return yamlScalar(v);
}

function toYaml(value) {
  if (isScalar(value) || (Array.isArray(value) ? !value.length : !Object.keys(value).length)) return inline(value, 1) + '\n';
  return yamlValue(value, 0).replace(/^\n/, '') + '\n';
}

/* change-3a3db5d6 (FR-04): the mark of this screen in the sidebar */
export async function badge(api) {
  const n = (await api.get('/api/proposals?state=pending')).proposals.length;
  return n ? { text: String(n), alert: true, label: `${n} pending proposal(s)` } : null;
}

/* change-3a3db5d6 (FR-09): a chip with its help text */
function tipped(tip, text, className) {
  const node = el('span', `chip ${className || ''}`.trim(), text);
  node.dataset.tip = tip;
  return node;
}

export async function render(api) {
  const root = api.element;
  const params = api.params || {};
  // change-94f50b11 (FR-04): {proposal: p-id} selects the proposed row
  let related = params.related ? { path: params.related, text: null, error: null } : null;  // change-3a3db5d6 (FR-06)
  const view = { search: '', kind: 'all', showClosed: false,
    selected: params.path || (params.proposal ? PROPOSAL + params.proposal : null) };
  let data = { documents: [], kinds: [] };
  let proposals = [];  // change-b93e1a9b (FR-08): pending proposals, newest first
  let proposalError = null;
  let doc = null;
  let error = null;
  let docError = null;
  let first = true;
  let listToken = 0;  // change-b93e1a9b (FR-11)
  let viewToken = 0;
  let proposalToken = 0;
  let centred = null;  // change-b93e1a9b (FR-12): the selection last centred
  const notes = new Map();  // proposal id or group key -> {error} | {written, reset, warnings}
  let screenNote = null;  // the result of the last accept or direct edit
  const open = new Set();  // keys of the edit and ask areas left open across redraws
  const drafts = new Map();  // change-94f50b11 (FR-09): edit key -> {part name: text} while the editor is open
  let drawn = null;  // change-94f50b11 (FR-02): JSON text of the data last drawn

  /* ---------- controls ---------- */
  const search = el('input');
  search.type = 'search';
  search.placeholder = 'Search UUID, title or path';
  search.setAttribute('aria-label', 'Search UUID, title or path');
  search.addEventListener('input', () => { view.search = search.value; drawRows(); });

  const kind = el('select');
  kind.id = 'docKind';
  kind.addEventListener('change', () => { view.kind = kind.value; drawRows(); });
  const kindLabel = el('label', 'muted small', 'Kind');
  kindLabel.htmlFor = 'docKind';

  const closed = el('input');
  closed.type = 'checkbox';
  closed.addEventListener('change', () => { view.showClosed = closed.checked; drawRows(); });
  const closedLabel = el('label', 'small');
  closedLabel.append(closed, document.createTextNode(' Show closed'));

  const head = el('div', 'row between');
  const controls = el('div', 'row');
  controls.append(search, kindLabel, kind, closedLabel);
  head.append(el('h1', '', 'Documents'), controls);

  const tbody = el('tbody');
  const table = el('table');
  const thead = el('thead');
  const hr = el('tr');
  for (const h of ['UUID', 'Kind', 'Title', 'Status', 'Path']) hr.append(el('th', '', h));
  thead.append(hr);
  table.append(thead, tbody);
  const tableCard = el('div', 'card tscroll');
  tableCard.append(table);

  const details = el('div', 'details');
  // change-9d647a8e (FR-06): the prototype's note under the list
  const listNote = el('div', 'note', 'Documents are written with the planner. Proposals from the chat open here for review.');

  const page = el('div', 'fill');
  page.append(head, tableCard, listNote, details);
  root.replaceChildren(page);
  splitPane(page, tableCard, details, 'docs');  // change-7517d2b2

  /* ---------- data helpers ---------- */
  const rootOf = k => (data.kinds.find(x => x.kind === k) || {}).root || k;
  const proposed = () => proposals.filter(p => p.op === 'create');
  const revisionsOf = path => proposals.filter(p => p.op === 'group' && p.path === path);
  const selectedProposal = () => (view.selected && view.selected.startsWith(PROPOSAL)
    ? proposals.find(p => PROPOSAL + p.id === view.selected) || null : null);

  /* ---------- drawing ---------- */
  function matches(q, ...texts) {
    return !q || texts.some(t => (t || '').toLowerCase().includes(q));
  }

  function visible() {
    const q = view.search.trim().toLowerCase();
    return data.documents
      .filter(d => view.showClosed || !d.closed)
      .filter(d => view.kind === 'all' || d.kind === view.kind)
      .filter(d => !q || d.uuid.includes(q) || d.path.toLowerCase().includes(q)
        || (d.title || '').toLowerCase().includes(q));
  }

  function visibleProposed() {  // change-b93e1a9b (FR-08)
    const q = view.search.trim().toLowerCase();
    return proposed()
      .filter(p => view.kind === 'all' || p.doc === view.kind)
      .filter(p => matches(q, p.uuid, proposedTitle(p), p.summary));
  }

  function proposedTitle(p) {
    const t = p.fields && p.fields.title;
    return typeof t === 'string' && t ? t : '';
  }

  function drawKinds() {
    const options = [['all', 'all'], ...data.kinds.map(k => [k.kind, k.kind])];
    kind.replaceChildren(...options.map(([value, label]) => {
      const o = el('option', '', label);
      o.value = value;
      return o;
    }));
    if (!options.some(([value]) => value === view.kind)) view.kind = 'all';
    kind.value = view.kind;
  }

  function row(key, cells, extra) {
    const tr = el('tr', `click${key === view.selected ? ' sel' : ''}${extra ? ` ${extra}` : ''}`);
    tr.tabIndex = 0;
    tr.dataset.key = key;
    const pick = () => { select(key); };
    tr.addEventListener('click', pick);
    tr.addEventListener('keydown', e => { if (e.key === 'Enter') pick(); });
    tr.append(...cells);
    return tr;
  }

  function drawRows() {
    const rows = visibleProposed().map(p => row(PROPOSAL + p.id, [  // change-b93e1a9b (FR-08)
      cell(p.uuid ? el('span', 'uuid', p.uuid) : el('span', 'muted small', 'new work item')),
      cell(p.doc),
      cell(proposedTitle(p) || p.summary || '—', proposedTitle(p) || p.summary ? '' : 'muted'),
      cell(tipped('docs.mark-proposed', 'Proposed', 's-current')),
      cell('—', 'small muted'),  // change-9796bd57 (FR-06): no summary as a path
    ], 'prow'));
    for (const d of visible()) {
      // change-9d647a8e (FR-06): the status and closed state as chips; a status chip has its tip (FR-02)
      const statusCell = cell(d.status || d.closed ? '' : '—', 'small');
      if (d.status) {
        const c = el('span', 'chip', d.status);
        c.dataset.tip = `status.${d.status}`;
        statusCell.append(c);
      }
      if (d.closed) {
        const c = el('span', 'chip s-done', 'closed');
        c.dataset.tip = 'docs.state-closed';  // change-a4efecdd (FR-03)
        statusCell.append(document.createTextNode(' '), c);
      }
      if (!d.closed && revisionsOf(d.path).length) {
        statusCell.append(document.createTextNode(' '), tipped('docs.mark-revision', 'revision proposed', 's-current'));
      }
      rows.push(row(d.path, [
        cell(el('span', 'uuid', d.uuid)),
        cell(d.kind),
        cell(d.title || '—', d.title ? '' : 'muted'),
        statusCell,
        cell(el('code', 'small', d.path)),
      ]));
    }
    if (!rows.length) {
      const tr = el('tr');
      const td = cell(error ? `Documents could not be loaded: ${error}` : 'No matching documents.', error ? 'err' : 'muted');
      td.colSpan = 5;
      tr.append(td);
      rows.push(tr);
    }
    if (proposalError) {  // change-b93e1a9b (FR-08)
      const tr = el('tr');
      const td = cell(`Proposals could not be loaded: ${proposalError}`, 'err small');
      td.colSpan = 5;
      tr.append(td);
      rows.unshift(tr);
    }
    tbody.replaceChildren(...rows);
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

  function fieldTable(rootName, fields) {
    const t = el('table');
    const fh = el('tr');
    for (const h of [rootName, 'Value', '']) fh.append(el('th', '', h));
    const fHead = el('thead');
    fHead.append(fh);
    const fBody = el('tbody');
    for (const f of fields) {
      const tr = el('tr');
      tr.append(cell(el('code', 'small', f.name)), cell(valueNode(f.value)),
        cell(f.generated ? tipped('docs.mark-generated', 'generated') : '', 'small'));
      fBody.append(tr);
    }
    t.append(fHead, fBody);
    return t;
  }

  function resultNote(key) {
    const n = notes.get(key);
    if (!n) return [];
    const out = [];
    if (n.error) out.push(el('div', 'err small', n.error));
    for (const f of n.findings || []) out.push(el('div', 'alert info small', f));
    return out;
  }

  function screenNotes() {
    if (!screenNote) return [];
    const out = [];
    const ok = el('div', 'small');
    ok.append(document.createTextNode(`${screenNote.what}: `), el('code', '', screenNote.path || ''));
    out.push(ok);
    if (screenNote.reset) {
      const r = screenNote.reset;
      out.push(el('div', 'alert notice small', `Status reset: ${r.field} ${r.from} → ${r.to}; the approval of this stage is stale.`));
    }
    for (const w of screenNote.warnings || []) out.push(el('div', 'alert info small', w));
    return out;
  }

  /* ---------- proposals (FR-08) ---------- */
  /* An action, then the pending proposals again. The document list and views are cached by the
     server until its next state event, which follows a write within the poll interval and
     refreshes the rest (api.on('state', refresh)). */
  async function act(key, fn) {
    notes.delete(key);
    let ok = true;
    try {
      await fn();
    } catch (err) {
      ok = false;
      notes.set(key, { error: err.message });
    }
    await refreshProposals();
    return ok;
  }

  async function refreshProposals() {
    const token = ++proposalToken;
    let got = null;
    try {
      got = await api.get('/api/proposals?state=pending');
    } catch (err) {
      if (token === proposalToken) proposalError = err.message;
    }
    if (token !== proposalToken) return;
    if (got) { proposals = got.proposals; proposalError = null; }
    drawn = null;  // change-94f50b11 (FR-02): the action's own refresh is always drawn
    redraw();
  }

  /* change-94f50b11 (FR-02): what a redraw shows, as JSON text */
  function drawKey() {
    return JSON.stringify({ data, error, proposals, proposalError, doc, docError, selected: view.selected,
      screenNote, notes: [...notes], related });
  }

  /* change-94f50b11 (FR-02): only changed data, and not while the operator interacts */
  function redraw() {
    if (api.active && !api.active()) return;  // change-347c1afe (FR-02): another screen is shown
    if (interacting()) { afterInteraction(redraw); return; }
    const key = drawKey();
    if (key === drawn) return;
    drawn = key;
    drawKinds();
    drawRows();
    drawDetails();
    centre();
  }

  /* change-94f50b11 (FR-09): a text area that keeps the operator's text across redraws */
  function draftArea(editKey, name, value) {
    const area = el('textarea', 'yamltext');
    const kept = drafts.get(editKey);
    area.value = kept && kept[name] !== undefined ? kept[name] : toYaml(value);
    area.addEventListener('input', () => {
      drafts.set(editKey, { ...(drafts.get(editKey) || {}), [name]: area.value });
    });
    return area;
  }

  function closeEditor(editKey) {  // change-94f50b11 (FR-09): Cancel or success
    open.delete(editKey);
    drafts.delete(editKey);
  }

  /* change-9796bd57 (FR-02): {head, body}; head holds the action and reason rows (or the running
     notice) for the details heading, body the editor.
     change-c797fb0f (FR-02): the error and the result notes are in head, below the rows, so an
     action's message is shown where the action is */
  function proposalTools(p) {
    const key = p.id;
    const err = el('div', 'err small');

    if (p.running) {  // change-94f50b11 (FR-03): no decision while the session's reply runs
      return { head: [el('div', 'alert notice small', RUNNING_NOTICE), ...resultNote(key)], body: [] };
    }

    const accept = busyButton('Accept', 'b sm p', () => act(key, async () => {  // change-94f50b11 (FR-01)
      const out = await api.post(`/api/proposals/${encodeURIComponent(p.id)}/accept`, { session: p.session });
      screenNote = { what: 'Written', path: out.path, reset: out.status_reset, warnings: out.warnings };
      if (view.selected === PROPOSAL + p.id) { view.selected = out.path; doc = null; docError = null; ++viewToken; }
    }));
    const edit = button('Edit', 'b sm', () => { open.add(`edit:${key}`); bar.hidden = true; editor.hidden = false; });
    const reject = button('Reject', 'b sm', () => { open.add(`reject:${key}`); bar.hidden = true; ask.hidden = false; reason.focus(); });
    const bar = el('div', 'mact');
    bar.append(accept, edit, reject);

    // Reject with a reason (FR-08 of change-22173e83: the planner replies in the proposal's session)
    const reason = el('input', 'preason');
    reason.type = 'text';
    reason.placeholder = 'Reason for the planner';
    reason.setAttribute('aria-label', 'Rejection reason');
    const sendReject = button('Send rejection', 'b sm p', () => {
      if (!reason.value.trim()) { err.textContent = 'Give a reason.'; reason.focus(); return; }
      open.delete(`reject:${key}`);
      runBusy(sendReject, () => act(key, () => api.post(`/api/proposals/${encodeURIComponent(p.id)}/reject`,
        { session: p.session, reason: reason.value.trim() })));  // change-94f50b11 (FR-01)
    });
    reason.addEventListener('keydown', ev => {
      if (ev.key === 'Enter' && !ev.isComposing) { ev.preventDefault(); sendReject.click(); }
    });
    const ask = el('div', 'mact rejrow');
    ask.append(reason, sendReject, button('Cancel', 'b sm', () => {
      open.delete(`reject:${key}`); ask.hidden = true; bar.hidden = false; err.textContent = '';
    }));
    ask.hidden = !open.has(`reject:${key}`);

    // Edit: one YAML text area per proposed part, then Save (FR-03 with format yaml)
    const editor = el('div', 'yedit');
    const areas = [];
    const parts = p.op === 'create'
      ? [[ROOT_GROUP, p.fields || {}], ...Object.entries(p.groups || {})]
      : Object.entries(p.groups || {});
    for (const [name, value] of parts) {
      const label = el('label', 'lbl', name === ROOT_GROUP ? `fields (${rootOf(p.doc)})` : name);
      const area = draftArea(`edit:${key}`, name, value);  // change-94f50b11 (FR-09)
      area.rows = Math.min(16, Math.max(3, area.value.split('\n').length));
      area.spellcheck = false;
      area.setAttribute('aria-label', `YAML of ${name}`);
      label.htmlFor = area.id = `yaml-${p.id}-${name}`;
      areas.push([name, area]);
      editor.append(label, area);
    }
    const save = busyButton('Save', 'b sm p', () => {  // change-94f50b11 (FR-01)
      const body = { session: p.session, format: 'yaml', groups: {} };
      for (const [name, area] of areas) {
        if (p.op === 'create' && name === ROOT_GROUP) body.fields = area.value;
        else body.groups[name] = area.value;
      }
      return act(key, async () => {
        const out = await api.post(`/api/proposals/${encodeURIComponent(p.id)}/edit`, body);
        closeEditor(`edit:${key}`);  // change-94f50b11 (FR-09): only when the request succeeds
        // the edited proposal supersedes this one: a selected proposed document follows it
        if (out.proposal && view.selected === PROPOSAL + p.id) view.selected = PROPOSAL + out.proposal.id;
      });
    });
    const actions = el('div', 'mact');
    actions.append(save, button('Cancel', 'b sm', () => {
      closeEditor(`edit:${key}`); editor.hidden = true; bar.hidden = false;  // change-94f50b11 (FR-09)
    }));
    editor.append(actions);
    editor.hidden = !open.has(`edit:${key}`);
    bar.hidden = !ask.hidden || !editor.hidden;

    return { head: [bar, ask, err, ...resultNote(key)], body: [editor] };  // change-c797fb0f (FR-02)
  }

  function proposalMeta(p) {
    const meta = el('div', 'small muted');
    meta.textContent = [p.origin === 'operator' ? 'edited by the operator' : 'by the planner',
      `session ${p.session}`, p.id].join(' · ');
    return meta;
  }

  function drawProposed(p) {  // a proposed new document in the structured form
    const h2 = el('h2', '', `${p.doc}: `);
    h2.append(p.uuid ? el('span', 'uuid', p.uuid) : el('span', 'muted', 'new work item'),
      document.createTextNode(' '), tipped('docs.mark-proposed', 'Proposed', 's-current'));
    const tools = proposalTools(p);  // change-9796bd57 (FR-02)
    const dhead = el('div', 'dhead');
    dhead.append(h2, ...tools.head);  // change-9796bd57 (FR-02): the decision stays in view
    const parts = [dhead, ...screenNotes()];
    const card = el('div', 'card proposed');
    if (p.summary) card.append(el('div', '', p.summary));
    card.append(proposalMeta(p));
    card.append(el('div', 'small muted', 'Template defaults and generated fields (id, date, version history) are filled in when it is accepted.'));
    card.append(...tools.body);
    parts.push(card);
    const fields = Object.entries(p.fields || {}).map(([name, value]) => ({ name, value, generated: false }));
    if (fields.length) {
      const fc = el('div', 'card proposed gap-top');
      fc.append(fieldTable(rootOf(p.doc), fields));
      parts.push(fc);
    }
    for (const [name, value] of Object.entries(p.groups || {})) {
      const section = el('details', 'card proposed gap-top');
      section.open = true;
      const summary = el('summary');
      summary.append(el('code', '', name));
      section.append(summary, valueNode(value));
      parts.push(section);
    }
    details.replaceChildren(...parts);
  }

  function revisionPair(p, current) {  // FR-08: current and proposed side by side
    const wrap = el('div', 'gap-top');
    const pair = el('div', 'revpair');
    const cur = el('div', 'revside');
    cur.append(el('div', 'lbl', 'Current'), current === undefined ? el('span', 'muted small', 'not present') : valueNode(current));
    const pro = el('div', 'revside proposed');
    const value = (p.groups || {})[p.group];
    pro.append(el('div', 'lbl', 'Proposed (keys not given stay as they are)'), valueNode(value));
    pair.append(cur, pro);
    if (p.summary) wrap.append(el('div', 'small', p.summary));
    const tools = proposalTools(p);  // change-9796bd57 (FR-02): one block beside the pair, as before
    const box = el('div');
    box.append(...tools.head, ...tools.body);
    wrap.append(proposalMeta(p), pair, box);
    return wrap;
  }

  /* ---------- Ask planner to revise, Edit directly (FR-09) ---------- */
  function groupTools(group, current) {
    const key = `group:${doc.path}:${group}`;
    const box = el('div', 'gap-top');
    const err = el('div', 'err small');

    const askBtn = button('Ask planner to revise', 'b sm', () => { open.add(`ask:${key}`); bar.hidden = true; ask.hidden = false; note.focus(); });
    const editBtn = button('Edit directly', 'b sm', () => { open.add(`edit:${key}`); bar.hidden = true; editor.hidden = false; area.focus(); });
    const bar = el('div', 'mact');
    bar.append(askBtn, editBtn);

    const note = el('input', 'preason');
    note.type = 'text';
    note.placeholder = 'What should change';
    note.setAttribute('aria-label', `Note for the planner on ${group}`);
    const path = doc.path;
    const uuid = doc.uuid;
    const sendAsk = button('Send to planner', 'b sm p', () => {
      if (!note.value.trim()) { err.textContent = 'Give a note.'; note.focus(); return; }
      const content = `Please revise the ${group} group of ${path}: ${note.value.trim()}`;
      open.delete(`ask:${key}`);
      runBusy(sendAsk, () => act(key, async () => {  // change-94f50b11 (FR-01)
        const session = await api.openPlannerSession(uuid);
        await api.post(`/api/chat/sessions/${encodeURIComponent(session.id)}/messages`, { content });
        await api.openPlannerSession(uuid);  // shows the sent message and the running reply
      }));
    });
    note.addEventListener('keydown', ev => {
      if (ev.key === 'Enter' && !ev.isComposing) { ev.preventDefault(); sendAsk.click(); }
    });
    const ask = el('div', 'mact rejrow');
    ask.append(note, sendAsk, button('Cancel', 'b sm', () => {
      open.delete(`ask:${key}`); ask.hidden = true; bar.hidden = false; err.textContent = '';
    }));
    ask.hidden = !open.has(`ask:${key}`);

    const editor = el('div', 'yedit');
    const area = draftArea(`edit:${key}`, group, current);  // change-94f50b11 (FR-09)
    area.rows = Math.min(16, Math.max(3, area.value.split('\n').length));
    area.spellcheck = false;
    area.setAttribute('aria-label', `YAML of ${group}`);
    const save = busyButton('Save', 'b sm p', () => act(key, async () => {  // change-94f50b11 (FR-01)
      const out = await api.post(`/api/docs/${encodeURIComponent(uuid)}/${encodeURIComponent(doc.kind)}`,
        { path, group, value: area.value });
      closeEditor(`edit:${key}`);  // change-94f50b11 (FR-09): only when the request succeeds
      screenNote = { what: 'Edited directly', path: out.path, reset: out.status_reset, warnings: out.warnings };
      if (view.selected === out.path && out.view) { doc = out.view; docError = null; ++viewToken; }
    }));
    const actions = el('div', 'mact');
    actions.append(save, button('Cancel', 'b sm', () => {
      closeEditor(`edit:${key}`); editor.hidden = true; bar.hidden = false;  // change-94f50b11 (FR-09)
    }));
    editor.append(el('div', 'small muted', 'The text replaces the whole current value; a key removed here is removed from the document.'), area, actions);
    editor.hidden = !open.has(`edit:${key}`);
    bar.hidden = !ask.hidden || !editor.hidden;

    box.append(bar, ask, editor, err, ...resultNote(key));
    return box;
  }

  /* change-3a3db5d6 (FR-06): a workspace document that is not listed here, as text */
  function drawRelated() {
    const h2 = el('h2', '', 'Related: ');
    h2.append(el('span', 'muted small', related.path));
    const dhead = el('div', 'dhead');
    dhead.append(h2);
    const parts = [dhead, el('div', 'alert info small', 'Related document, read only.')];
    if (related.error) parts.push(el('div', 'note err', related.error));
    else {
      const textCard = el('div', 'card');
      textCard.append(el('pre', 'doctext', related.text || ''));
      parts.push(textCard);
    }
    details.replaceChildren(...parts);
  }

  function drawDetails() {
    if (!view.selected) { if (related) drawRelated(); else details.replaceChildren(); return; }
    const p = selectedProposal();
    if (view.selected.startsWith(PROPOSAL)) {
      if (p) drawProposed(p);
      else details.replaceChildren(...screenNotes(), el('div', 'note', 'The proposal is no longer pending.'));
      return;
    }
    if (docError) {
      details.replaceChildren(el('div', 'note err', `${view.selected}: ${docError}`));
      return;
    }
    if (!doc) {  // a document written a moment ago is listed after the server's next state event
      const listed = data.documents.some(d => d.path === view.selected);
      details.replaceChildren(...screenNotes(), ...(listed || screenNote ? [] : [el('div', 'note', `${view.selected} is not in the document list.`)]));
      return;
    }
    const h2 = el('h2', '', `${doc.kind}: `);
    h2.append(el('span', 'uuid', doc.uuid), el('span', 'muted small', ` · ${doc.path}${doc.closed ? ' · closed' : ''}`));
    const dhead = el('div', 'dhead');
    dhead.append(h2);
    const parts = [dhead, ...screenNotes()];
    if (doc.error) parts.push(el('div', 'alert info small err', `Parse error: ${doc.error}`));
    if (doc.notice) {  // change-b93e1a9b (FR-10): no YAML block, the text read-only
      parts.push(el('div', 'alert info small', doc.notice));
      const textCard = el('div', 'card');
      textCard.append(el('pre', 'doctext', doc.text || ''));
      parts.push(textCard);
    }
    const editable = !doc.closed && !doc.error && !doc.notice;  // P00.14: closed documents read-only
    const revisions = doc.closed ? [] : revisionsOf(doc.path);

    if (doc.fields.length) {
      const fieldsCard = el('div', 'card');
      fieldsCard.append(fieldTable(doc.root, doc.fields));
      const own = Object.fromEntries(doc.fields.filter(f => !f.generated).map(f => [f.name, f.value]));
      for (const r of revisions.filter(x => x.group === ROOT_GROUP)) fieldsCard.append(revisionPair(r, own));
      if (editable) fieldsCard.append(groupTools(ROOT_GROUP, own));
      parts.push(fieldsCard);
    }

    const shown = new Set();
    for (const g of doc.groups) {
      shown.add(g.name);
      const mine = revisions.filter(x => x.group === g.name);
      const section = el('details', 'card gap-top');
      section.open = mine.length > 0 || open.has(`section:${doc.path}:${g.name}`);
      section.addEventListener('toggle', () => {
        if (section.open) open.add(`section:${doc.path}:${g.name}`); else open.delete(`section:${doc.path}:${g.name}`);
      });
      const summary = el('summary');
      summary.append(el('code', '', g.name));
      if (g.generated) summary.append(document.createTextNode(' '), tipped('docs.mark-generated', 'generated'));
      if (!g.known) summary.append(document.createTextNode(' '), tipped('docs.mark-unknown', 'not in template', 's-blocked'));
      if (mine.length) summary.append(document.createTextNode(' '), tipped('docs.mark-revision', 'revision proposed', 's-current'));
      section.append(summary, valueNode(g.value));
      for (const r of mine) section.append(revisionPair(r, g.value));
      if (editable && g.known && !g.generated) section.append(groupTools(g.name, g.value));
      parts.push(section);
    }
    for (const r of revisions.filter(x => x.group !== ROOT_GROUP && !shown.has(x.group))) {
      const section = el('details', 'card gap-top');  // a revision of a group the document lacks
      section.open = true;
      const summary = el('summary');
      summary.append(el('code', '', r.group), document.createTextNode(' '), tipped('docs.mark-revision', 'revision proposed', 's-current'));
      section.append(summary, revisionPair(r, undefined));
      parts.push(section);
    }
    details.replaceChildren(...parts);
  }

  async function loadView() {
    const path = view.selected;
    if (!path || path.startsWith(PROPOSAL)) { doc = null; docError = null; return; }
    const token = ++viewToken;  // change-b93e1a9b (FR-11)
    if (!data.documents.some(d => d.path === path)) { doc = null; docError = null; return; }  // only listed paths
    let got = null;
    let failed = null;
    try {
      got = await api.get(`/api/docs/view?path=${encodeURIComponent(path)}`);
    } catch (err) {
      failed = err.message;
    }
    if (token !== viewToken || view.selected !== path) return;  // a late response of another row
    doc = got;
    docError = failed;
  }

  async function select(key) {
    if (key !== view.selected) screenNote = null;
    related = null;  // change-3a3db5d6 (FR-06)
    view.selected = key;
    drawRows();
    if (key.startsWith(PROPOSAL)) { doc = null; docError = null; drawDetails(); centre(); return; }
    await loadView();
    if (view.selected !== key) return;
    drawDetails();
    centre();
  }

  async function refresh() {
    const token = ++listToken;  // change-b93e1a9b (FR-11)
    const [docsOut, propsOut] = await Promise.allSettled([
      api.get('/api/docs/'), api.get('/api/proposals?state=pending')]);
    if (token !== listToken) return;  // a newer list request is under way
    if (docsOut.status === 'fulfilled') {
      data = docsOut.value;
      error = null;
    } else {
      error = docsOut.reason.message;
      data = { documents: [], kinds: data.kinds };
    }
    proposals = propsOut.status === 'fulfilled' ? propsOut.value.proposals : [];
    proposalError = propsOut.status === 'fulfilled' ? null : propsOut.reason.message;
    const chosen = data.documents.find(d => d.path === view.selected);
    if (first && chosen && chosen.closed) {  // opened with api.params {path} of a closed document
      view.showClosed = true;
      closed.checked = true;
    }
    first = false;
    const key = view.selected;
    await loadView();
    if (token !== listToken) return;
    if (view.selected !== key) { drawKinds(); return; }  // select() draws the rows and details
    redraw();  // change-94f50b11 (FR-02)
  }

  api.on('state', refresh);
  if (related) {  // change-3a3db5d6 (FR-06)
    try {
      related.text = (await api.get(`/api/docs/related?path=${encodeURIComponent(related.path)}`)).text;
    } catch (err) {
      related.error = `${related.path} could not be read: ${err.message}`;
    }
  }
  await refresh();
}
