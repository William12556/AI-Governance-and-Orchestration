/*
  Logs screen (design-7d400678 §7.10, §7.13; requirements FR-16-01 to FR-16-04;
  change-c33c9452 FR-05), after the prototype's vLogs.
  The file list (engine logs and the files of webui.log_patterns); the file
  view with a text filter (case-insensitive substring: only matching lines
  are shown); Follow polls GET /api/logs/read every second from the last
  offset while enabled; a file that is gone stops the following and says
  so. Collect runs a test target's collect command (POST /api/logs/collect)
  and lists the collected files. "Ask planner about these lines" sends
  'Explain these log lines.' with the file name and the filtered lines (at
  most 200; the message says when they were cut) to the chosen session:
  Project, or an open work item's session (opened in the chat region with
  api.openPlannerSession).
  A file larger than one read shows its last part only.
  Text is set with textContent only; no inline script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy } from '/static/busy.js';

const MAX_LINES_SENT = 200;
const ASK_TEXT = 'Explain these log lines.';
const FOLLOW_MS = 1000;
const READ_BYTES = 262144;  // the service's max_bytes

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

function sizeText(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1048576) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1048576).toFixed(1)} MB`;
}

export async function render(api) {
  const root = api.element;
  const st = { data: null, sel: null, filter: '', follow: false, lines: [], partial: '', offset: 0,
               cut: false, gone: false, collected: null, session: 'project', note: '', timer: 0 };

  const bar = el('div', 'row logs-bar');
  const errors = el('div');
  const view = el('div', 'logs-view');
  const info = el('div', 'small muted');
  const collected = el('div', 'logs-collected');
  const noteLine = el('div', 'small muted');
  const foot = el('div', 'note');
  const wrap = el('div', 'fill logs');
  wrap.append(el('h1', null, 'Logs'), bar, errors, view, info, noteLine, collected, foot);
  root.replaceChildren(wrap);

  function setNote(text, isError) {
    noteLine.textContent = text;
    noteLine.className = isError ? 'small err' : 'small muted';
  }

  async function guarded(fn) {
    try { await fn(); } catch (err) { setNote(err.message, true); }
  }

  const readUrl = (path, offset) => `/api/logs/read?path=${encodeURIComponent(path)}&offset=${offset}`;

  function allLines() {
    return st.partial ? [...st.lines, st.partial] : st.lines;
  }

  function filtered() {
    const q = st.filter.toLowerCase();
    const lines = allLines();
    return q ? lines.filter(l => l.toLowerCase().includes(q)) : lines;
  }

  function add(text) {
    const parts = (st.partial + text).split('\n');
    st.partial = parts.pop();
    st.lines.push(...parts);
  }

  async function openFile(path) {
    stopFollow();
    st.sel = path; st.lines = []; st.partial = ''; st.offset = 0; st.cut = false; st.gone = false;
    if (!path) { drawView(); return; }
    let res = await api.get(readUrl(path, 0));
    if (res.truncated) {  // a large file: its last part only
      res = await api.get(readUrl(path, Math.max(0, res.size - READ_BYTES)));
      st.cut = true;
      const first = res.text.indexOf('\n');
      res.text = first >= 0 ? res.text.slice(first + 1) : res.text;  // drop the first, partial line
    }
    if (!api.active() || st.sel !== path) return;
    add(res.text);
    st.offset = res.offset;
    drawView();
    if (st.follow) startFollow();
  }

  async function poll() {
    if (!api.active()) { stopFollow(); return; }
    if (!st.follow || !st.sel) return;
    const path = st.sel;
    let res;
    try {
      res = await api.get(readUrl(path, st.offset));
    } catch (err) {
      if (st.sel !== path) return;
      st.gone = true;
      st.follow = false;
      stopFollow();
      drawBar();
      drawView();
      setNote(`The file ${path} is gone; following stopped.`, true);
      return;
    }
    if (st.sel !== path || !api.active()) return;
    if (res.reset) { st.lines = []; st.partial = ''; st.cut = false; }
    if (res.text) add(res.text);
    st.offset = res.offset;
    if (res.text || res.reset) drawView();
  }

  function startFollow() {
    stopFollow();
    st.timer = window.setInterval(() => { guarded(poll); }, FOLLOW_MS);
  }

  function stopFollow() {
    if (st.timer) window.clearInterval(st.timer);
    st.timer = 0;
  }

  async function collect(target) {
    const res = await api.post('/api/logs/collect', { target });
    st.collected = { target, run: res.run, files: res.files };
    await load();
  }

  async function ask() {
    if (!st.sel) { setNote('Choose a file first.', true); return; }
    const lines = filtered();
    const sent = lines.slice(-MAX_LINES_SENT);
    const cut = lines.length > MAX_LINES_SENT ? ` (the last ${MAX_LINES_SENT} of ${lines.length} lines)` : '';
    const filterText = st.filter ? `, filter "${st.filter}"` : '';
    const content = `${ASK_TEXT}\n\nFile: ${st.sel}${filterText}${cut}\n\`\`\`\n${sent.join('\n')}\n\`\`\``;
    let id = 'project';
    if (st.session !== 'project') {
      id = (await api.post('/api/chat/sessions', { kind: 'item', uuid: st.session })).session.id;
    }
    await api.post(`/api/chat/sessions/${encodeURIComponent(id)}/messages`, { content });
    if (st.session !== 'project') await api.openPlannerSession(st.session);
    setNote(`Sent ${sent.length} line(s) to the ${st.session === 'project' ? 'Project session' : `planner session of ${st.session}`}.`);
  }

  function drawBar() {
    const files = st.data.files;
    const sel = el('select');
    sel.id = 'logSel';
    if (!files.length) sel.append(el('option', null, '(no log files)'));
    for (const f of files) {
      const o = el('option', null, `${f.path} (${sizeText(f.size)}${f.source === 'engine' ? ', engine' : ''})`);
      o.value = f.path;
      o.selected = f.path === st.sel;
      sel.append(o);
    }
    sel.disabled = !files.length;
    sel.addEventListener('change', () => guarded(() => openFile(sel.value)));
    const filter = el('input');
    filter.id = 'logFilter';
    filter.placeholder = 'Filter lines';
    filter.value = st.filter;
    filter.addEventListener('input', () => { st.filter = filter.value; drawView(); });
    const followBox = el('input');
    followBox.type = 'checkbox';
    followBox.id = 'logFollow';
    followBox.checked = st.follow;
    followBox.disabled = !st.sel || st.gone;
    followBox.addEventListener('change', () => {
      st.follow = followBox.checked;
      if (st.follow) { startFollow(); guarded(poll); } else stopFollow();
    });
    const followLabel = el('label', 'small');
    followLabel.htmlFor = 'logFollow';
    followLabel.append(followBox, document.createTextNode(' Follow'));
    const collects = st.data.targets.map(t => button(`Collect from ${t}`, () => guarded(() => collect(t))));
    const sessSel = el('select');
    sessSel.id = 'logSession';
    const p = el('option', null, 'Project');
    p.value = 'project';
    sessSel.append(p);
    for (const i of st.data.items) {
      const o = el('option', null, `${i.uuid} · ${i.title || ''}`);
      o.value = i.uuid;
      sessSel.append(o);
    }
    sessSel.value = st.data.items.some(i => i.uuid === st.session) ? st.session : 'project';
    st.session = sessSel.value;
    sessSel.addEventListener('change', () => { st.session = sessSel.value; });
    const askB = button('Ask planner about these lines', () => guarded(ask));
    askB.id = 'logAsk';
    bar.replaceChildren(sel, filter, followLabel, ...collects, askB, sessSel);
    errors.replaceChildren(...st.data.errors.map(e => el('div', 'alert', `Not used: ${e}`)));
    foot.textContent = 'Engine logs (engine_*.LOG in the state folder and the log archive) and the files matching '
      + 'webui.log_patterns below ai/ or the readable paths. "Collect" runs the target\'s collect command.';
  }

  function drawView() {
    const lines = filtered();
    view.replaceChildren(...(lines.length ? lines.map(l => el('div', /ERROR|CRITICAL/.test(l) ? 'err' : /WARN/.test(l) ? 'warn' : null, l))
      : [el('span', 'muted', st.sel ? 'No lines.' : 'No file selected.')]));
    if (st.follow) view.scrollTop = view.scrollHeight;
    const total = allLines().length;
    const parts = [];
    if (st.sel) parts.push(st.filter ? `${lines.length} of ${total} lines match` : `${total} lines`);
    if (st.cut) parts.push('only the last part of the file is shown');
    if (st.gone) parts.push('the file is gone');
    info.textContent = parts.join(' · ');
  }

  function drawCollected() {
    const c = st.collected;
    if (!c) { collected.replaceChildren(); return; }
    const head = el('div', 'small', `Collect from ${c.target}: ${c.run.status}${c.run.message ? ` (${c.run.message})` : ''}`
      + ` · ${c.files.length} file(s) collected`);
    const list = el('ul', 'small');
    for (const f of c.files) {
      const li = el('li');
      const b = el('button', 'link', f.path);
      b.type = 'button';
      b.addEventListener('click', () => guarded(async () => { await openFile(f.path); drawBar(); }));
      li.append(b);
      list.append(li);
    }
    collected.replaceChildren(head, list);
  }

  async function load() {
    const data = await api.get('/api/logs/');
    if (!api.active()) return;
    st.data = data;
    drawBar();
    drawCollected();
    if (st.sel && !data.files.some(f => f.path === st.sel) && !st.gone) {
      st.gone = true; st.follow = false; stopFollow();
      drawBar();
      setNote(`The file ${st.sel} is gone.`, true);
    }
    drawView();
  }

  api.on('state', data => {
    if (!api.active()) { stopFollow(); return; }
    const areas = (data && data.areas) || [];
    if (areas.includes('engine') || areas.includes('config')) {
      if (document.activeElement && ['logFilter', 'logSel', 'logSession'].includes(document.activeElement.id)) return;
      guarded(load);
    }
  });

  await guarded(load);
  if (st.data && st.data.files.length) await guarded(() => openFile(st.data.files[0].path).then(drawBar));
}
