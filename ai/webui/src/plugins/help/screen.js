/*
  Help screen (design-7d400678 §7.12, §7.13 vHelp; requirements FR-17-02,
  FR-17-03, FR-17-05; change-9d647a8e FR-02, FR-03).
  Lists the guides found in ai/governance/<model>/doc/, ai/engine/doc/ and
  ai/webui/doc/ (GET /api/help/), renders the selected guide (GET
  /api/help/guide?name=) with a minimal Markdown renderer: headings (with
  GitHub-style anchors), paragraphs, lists, tables, code blocks, inline code,
  bold and links. A link to another guide opens it here at its anchor; a link
  to an anchor scrolls to it; an external http(s) link opens in a new tab with
  rel=noopener; any other link is shown as text. The search lists the
  headings of all guides whose section contains the text. 'Show mouse-over
  tips' sets the shell's tips switch (api.setTips). 'Ask the planner' opens
  the Project session with the question (api.openSession('project',
  {send})). api.params: {guide, anchor} or {screen} (the screen's anchor in
  guide-webui.md, from the help catalogue).
  Every node is built with createElement and textContent: no innerHTML, no
  inline script or style (CSP).
  Copyright (c) 2026 William Watson. MIT License.
*/

import { runBusy } from '/static/busy.js';

const GUI_GUIDE = 'guide-webui.md';

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/* GitHub heading slug: lower case, punctuation dropped, spaces to '-' */
export function slug(text) {
  return String(text).trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');
}

/* Inline text: `code`, **bold**, [text](href) */
function inline(text, onLink) {
  const out = [];
  const re = /`([^`]+)`|\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^)\s]+)\)/g;
  let last = 0;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(document.createTextNode(text.slice(last, m.index)));
    if (m[1] !== undefined) out.push(el('code', '', m[1]));
    else if (m[2] !== undefined) out.push(el('strong', '', m[2]));
    else out.push(onLink(m[3], m[4]));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(document.createTextNode(text.slice(last)));
  return out;
}

function tableRow(line) {
  return line.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
}

/* Markdown text -> {nodes, headings: [{level, text, id}]} */
export function renderMarkdown(text, onLink) {
  const lines = String(text).replace(/\r\n?/g, '\n').split('\n');
  const nodes = [];
  const headings = [];
  const used = new Map();
  let i = 0;
  const isBlockStart = l => /^(#{1,6})\s/.test(l) || /^```/.test(l) || /^\s*([-*]|\d+\.)\s/.test(l)
    || /^\s*\|/.test(l) || /^---+\s*$/.test(l) || !l.trim();
  while (i < lines.length) {
    const line = lines[i];
    let m;
    if (!line.trim()) { i += 1; continue; }
    if ((m = /^(#{1,6})\s+(.*)$/.exec(line))) {
      const level = m[1].length;
      const textOf = m[2].trim();
      let id = slug(textOf);
      const n = used.get(id) || 0;
      used.set(id, n + 1);
      if (n) id = `${id}-${n}`;
      const h = el(`h${Math.min(level + 1, 6)}`, 'mdh');
      h.id = `g-${id}`;
      h.dataset.anchor = id;
      h.append(...inline(textOf, onLink));
      nodes.push(h);
      headings.push({ level, text: textOf, id });
      i += 1;
      continue;
    }
    if (/^```/.test(line)) {
      const body = [];
      i += 1;
      while (i < lines.length && !/^```/.test(lines[i])) { body.push(lines[i]); i += 1; }
      i += 1;
      nodes.push(el('pre', 'mdcode', body.join('\n')));
      continue;
    }
    if (/^---+\s*$/.test(line)) { nodes.push(el('hr')); i += 1; continue; }
    if (/^\s*\|/.test(line)) {
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) { rows.push(lines[i]); i += 1; }
      const table = el('table', 'mdtable');
      rows.forEach((r, k) => {
        if (k === 1 && /^[\s|:-]+$/.test(r)) return;
        const tr = el('tr');
        for (const c of tableRow(r)) {
          const cellNode = el(k === 0 ? 'th' : 'td');
          cellNode.append(...inline(c, onLink));
          tr.append(cellNode);
        }
        table.append(tr);
      });
      nodes.push(table);
      continue;
    }
    if ((m = /^\s*([-*]|\d+\.)\s+/.exec(line))) {
      const ordered = /\d/.test(m[1]);
      const list = el(ordered ? 'ol' : 'ul', 'mdlist');
      while (i < lines.length && (m = /^\s*([-*]|\d+\.)\s+(.*)$/.exec(lines[i]))) {
        const li = el('li');
        li.append(...inline(m[2], onLink));
        list.append(li);
        i += 1;
      }
      nodes.push(list);
      continue;
    }
    const para = [line.trim()];
    i += 1;
    while (i < lines.length && !isBlockStart(lines[i])) { para.push(lines[i].trim()); i += 1; }
    const p = el('p');
    p.append(...inline(para.join(' '), onLink));
    nodes.push(p);
  }
  return { nodes, headings };
}

/* Sections of a guide for the search: [{heading, id, text}] */
function sections(text) {
  const out = [];
  const used = new Map();
  let cur = null;
  for (const line of String(text).split('\n')) {
    const m = /^(#{1,6})\s+(.*)$/.exec(line);
    if (m) {
      let id = slug(m[2]);
      const n = used.get(id) || 0;
      used.set(id, n + 1);
      if (n) id = `${id}-${n}`;
      cur = { heading: m[2].trim(), id, text: m[2] };
      out.push(cur);
    } else if (cur) {
      cur.text += `\n${line}`;
    }
  }
  return out;
}

export async function render(api) {
  const root = api.element;
  const params = api.params || {};
  const st = { help: null, guide: null, anchor: null, query: '', texts: new Map(), error: '', note: '' };

  /* ---------- controls ---------- */
  const tipsBox = el('input');
  tipsBox.type = 'checkbox';
  tipsBox.checked = api.tips ? api.tips() : true;
  tipsBox.dataset.tip = 'help.tips';
  tipsBox.addEventListener('change', () => { if (api.setTips) api.setTips(tipsBox.checked); });
  const tipsLabel = el('label', 'small');
  tipsLabel.append(tipsBox, document.createTextNode(' Show mouse-over tips'));
  const head = el('div', 'row between');
  head.append(el('h1', '', 'Help'), tipsLabel);

  const search = el('input');
  search.type = 'search';
  search.id = 'helpQ';
  search.placeholder = 'Search the guides, or ask the planner';
  search.setAttribute('aria-label', 'Search the guides');
  search.dataset.tip = 'help.search';
  search.addEventListener('input', () => { st.query = search.value; drawResults(); });
  const ask = el('button', 'b', 'Ask the planner');
  ask.type = 'button';
  ask.dataset.tip = 'help.ask';
  ask.addEventListener('click', () => runBusy(ask, async () => {
    const question = search.value.trim();
    st.note = '';
    if (!question) { st.note = 'Type a question first.'; drawNote(); return; }
    try {
      await api.openSession('project', { send: question });
      st.note = 'Sent to the Project session.';
    } catch (e) {
      st.note = `Ask the planner: ${e.message}`;
    }
    drawNote();
  }));
  const bar = el('div', 'row help-bar');
  bar.append(search, ask);
  const note = el('div', 'small muted');

  const list = el('div', 'card help-list');
  const results = el('div', 'help-results');
  const view = el('div', 'card help-view');
  const body = el('div', 'help-body');
  body.append(list, view);
  const foot = el('div', 'note', 'Guides ship in ai/ with the web GUI, the engine and the governance model. '
    + 'The planner reads them with its read-only tools.');
  root.replaceChildren(head, bar, note, results, body, foot);

  function drawNote() {
    note.textContent = st.note;
    note.className = st.note.startsWith('Ask the planner:') ? 'small err' : 'small muted';
  }

  /* ---------- links ---------- */
  function guideOf(href) {
    const [file, anchor] = href.split('#');
    const name = file.split('/').pop();
    return st.help && st.help.guides.includes(name) ? { name, anchor: anchor || null } : null;
  }

  function onLink(label, href) {
    if (/^https?:\/\//i.test(href)) {
      const a = el('a', '', label);
      a.href = href;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      return a;
    }
    const target = href.startsWith('#') ? { name: st.guide, anchor: href.slice(1) } : guideOf(href);
    if (!target) {
      const span = el('span', 'mdref', label);
      span.title = href;
      return span;
    }
    const b = el('button', 'link', label);
    b.type = 'button';
    b.dataset.tip = 'help.link';
    b.addEventListener('click', () => openGuide(target.name, target.anchor));
    return b;
  }

  /* ---------- drawing ---------- */
  function drawList() {
    const items = (st.help ? st.help.guides : []).map(name => {
      const b = el('button', `link help-guide${name === st.guide ? ' on' : ''}`);
      b.type = 'button';
      b.dataset.tip = 'help.guide';
      b.append(el('span', '', name), el('code', 'small muted', (st.help.paths || {})[name] || ''));
      b.addEventListener('click', () => openGuide(name, null));
      return b;
    });
    list.replaceChildren(el('div', 'lbl', 'Guides'), ...(items.length ? items : [el('div', 'muted small', 'No guides found.')]));
  }

  async function textOf(name) {
    if (!st.texts.has(name)) {
      const got = await api.get(`/api/help/guide?name=${encodeURIComponent(name)}`);
      st.texts.set(name, got.text);
    }
    return st.texts.get(name);
  }

  async function openGuide(name, anchor) {
    st.guide = name;
    st.anchor = anchor;
    st.error = '';
    drawList();
    let text;
    try {
      text = await textOf(name);
    } catch (e) {
      if (st.guide !== name) return;
      view.replaceChildren(el('p', 'err', `Guide ${name} could not be loaded: ${e.message}`));
      return;
    }
    if (st.guide !== name || (api.active && !api.active())) return;
    const { nodes } = renderMarkdown(text, onLink);
    view.replaceChildren(...nodes);
    if (anchor) {
      const target = view.querySelector(`#g-${CSS.escape(anchor)}`);
      if (target) {
        target.classList.add('sel');
        target.scrollIntoView({ block: 'start' });
      }
    } else {
      view.scrollTop = 0;
    }
  }

  async function drawResults() {
    const q = st.query.trim().toLowerCase();
    if (!q || !st.help) { results.replaceChildren(); return; }
    const names = st.help.guides;
    try {
      await Promise.all(names.map(textOf));
    } catch (e) {
      results.replaceChildren(el('div', 'err small', `Search: ${e.message}`));
      return;
    }
    if (st.query.trim().toLowerCase() !== q) return;
    const hits = [];
    for (const name of names) {
      for (const s of sections(st.texts.get(name))) {
        if (s.text.toLowerCase().includes(q)) hits.push({ name, ...s });
      }
    }
    const card = el('div', 'card');
    card.append(el('div', 'lbl', `${hits.length} matching section${hits.length === 1 ? '' : 's'}`));
    for (const h of hits.slice(0, 50)) {
      const b = el('button', 'link help-hit');
      b.type = 'button';
      b.dataset.tip = 'help.result';
      b.append(el('span', '', h.heading), el('span', 'muted small', ` · ${h.name}`));
      b.addEventListener('click', () => openGuide(h.name, h.id));
      card.append(b);
    }
    if (!hits.length) card.append(el('div', 'muted small', 'No section matches.'));
    results.replaceChildren(card);
  }

  /* ---------- start ---------- */
  try {
    st.help = await api.help();
  } catch (e) {
    view.replaceChildren(el('p', 'err', `Help could not be loaded: ${e.message}`));
    return;
  }
  if (api.active && !api.active()) return;
  drawList();
  let guide = params.guide;
  let anchor = params.anchor || null;
  if (params.screen) {
    const entry = ((st.help.gui || {}).screens || {})[params.screen];
    guide = GUI_GUIDE;
    anchor = entry ? entry.anchor : null;
  }
  if (!guide || !st.help.guides.includes(guide)) guide = st.help.guides.includes(GUI_GUIDE) ? GUI_GUIDE : st.help.guides[0];
  if (guide) await openGuide(guide, anchor);
  else view.replaceChildren(el('p', 'muted', 'No guides found.'));
}
