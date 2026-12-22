"""Screens of the RC1 completion (change-3a3db5d6; prompt-3a3db5d6 G1, G7 to G11 and G13).

The screens, chat.js and app.js run under Node with a stub DOM.

FR-01  the project summary card and the button of the Planner card
FR-02  the Dashboard's Activity
FR-03  the load state on the Planner card and in the notices
"""

from __future__ import annotations

import pytest

from test_webui_hardening_screens import chat, needs_node, page

pytestmark = needs_node

DASHBOARD = {"engine": {"status": "idle"}, "budget": {"present": False}, "waiting": [], "pipeline": [], "notices": [],
             "git": {"repository": True, "changed": 0, "unpushed": 0}}
DASH_GETS = {"/api/dashboard/": DASHBOARD, "/api/git/": {"branch": "main"},
             "/api/chat/models": {"planner": "local/planner-model", "providers": []}}


# --- FR-01: the summary card and its button ---

def test_g1_the_summary_is_a_card_without_edit_and_delete(tmp_path, monkeypatch):
    events = [{"id": "e-1", "type": "message", "role": "user", "content": "hi"},
              {"id": "e-2", "type": "message", "role": "assistant", "content": "hello"},
              {"id": "l3", "type": "summary", "text": "Project summary (…)\nEngine: idle", "time": "2026-12-22T10:11:12+01:00"}]
    out = chat(tmp_path, monkeypatch, r"""
const card = walk(element).find(n => n instanceof El && n.className === 'msg summary');
const buttons = n => walk(n).filter(x => x instanceof El && x.tagName === 'BUTTON').map(x => x.textContent);
out.head = card.children[0].children.map(c => c.textContent);
out.text = card.children[1].textContent;
out.buttons = buttons(card);
out.others = walk(element).filter(n => n instanceof El && /^msg( user)?$/.test(n.className)).map(buttons);
""", events={"project": events})
    assert out["head"] == ["Project summary", "2026-12-22 10:11"]
    assert out["text"] == "Project summary (…)\nEngine: idle" and out["buttons"] == ["Copy"]
    assert out["others"] == [["Edit", "Delete"], ["Copy", "Delete", "Regenerate"]]  # the reply group is as without it


def test_g1_summarise_the_project(tmp_path):
    out = page(tmp_path, "dashboard", DASH_GETS, r"""
api.openSession = async (...a) => { opened.push(a); };
await press('Summarise the project');
out.first = [posts.splice(0), opened.splice(0)];
answer = () => { throw new Error('session project: a reply is running'); };
await press('Summarise the project');
const shown = () => all().filter(n => n.className === 'err small').map(n => n.textContent);
out.refused = [shown(), opened.length];
GETS['/api/dashboard/'].notices = ['changed'];
await emit('state', {});
out.redrawn = [text().includes('changed'), shown()];
""")
    assert out["first"] == [[["/api/chat/summary", {}]], [["project"]]]
    assert out["refused"] == [["Summary: session project: a reply is running"], 0]
    assert out["redrawn"] == [True, ["Summary: session project: a reply is running"]]


# --- FR-02: the Dashboard's Activity ---

def test_g4_dashboard_activity(tmp_path):
    out = page(tmp_path, "dashboard", DASH_GETS, r"""
const heads = () => all().filter(n => n.tagName === 'H2').map(n => n.textContent);
const card = () => { const all_ = all(); return all_[all_.findIndex(n => n.tagName === 'H2' && n.textContent === 'Activity') + 1].textContent; };
const get = api.get;
api.get = path => (path === '/api/dashboard/activity' ? Promise.reject(new Error('refused')) : get(path));
await emit('activity', {});
out.failed = [heads(), card()];
api.get = get;
GETS['/api/dashboard/activity'] = { activity: [] };
await emit('activity', {});
out.empty = card();
GETS['/api/dashboard/activity'] = { activity: [{ time: '2026-12-22T10:11:12+01:00', text: 'Git: pushed' }, { time: '2026-12-22T10:10:00+01:00', text: 'Engine state reset' }] };
await emit('activity', {});
out.lines = all().filter(n => n.className === 'dash-activity').map(n => n.textContent);
""")
    heads, failed = out["failed"]
    assert heads.index("Activity") == heads.index("Notices") + 1 and heads[-1] == "Activity"
    assert failed == "Activity could not be loaded: refused"
    assert out["empty"] == "No actions since the GUI was started."
    assert out["lines"] == ["2026-12-22 10:11 Git: pushed", "2026-12-22 10:10 Engine state reset"]


# --- FR-03: the load state on the Planner card and in the notices ---

BOUND_JS = r"""
const card = () => all().find(n => n.dataset.tip === 'dashboard.planner-card').children.map(c => c.textContent);
const role = (provider, load) => ({ provider, model: 'm', kind: load ? 'omlx' : 'mistral', load });
const set = async (planner, notices = []) => { GETS['/api/chat/bound'] = { planner, worker: null, reviewer: null, notices }; await emit('activity', {}); };
"""


def test_g5_the_planner_card_and_the_notices(tmp_path):
    out = page(tmp_path, "dashboard", {**DASH_GETS, "/api/dashboard/activity": {"activity": []}}, BOUND_JS + r"""
out.failed = card();
out.lines = [];
for (const load of ['loaded', 'loading', 'unloaded', 'unknown', null]) { await set(role('local', load)); out.lines.push(card()[2]); }
await set(null); out.unbound = card().length;
GETS['/api/dashboard/'].notices = ['from the server'];
await set(role('local', 'unloaded'), ['Planner model m is not loaded']);
await emit('state', {});
out.notices = all().filter(n => n.className === 'alert info').map(n => n.textContent);
const asked = async (type, data) => { gets.length = 0; await emit(type, data); return gets.filter(p => p === '/api/chat/bound').length; };
out.asked = [await asked('state', { areas: ['engine'] }), await asked('state', { areas: ['chat', 'config'] }),
  await asked('state', { areas: ['workspace'] }), await asked('activity', {})];
""")
    assert out["failed"][:2] == ["Planner", "local/planner-model"] and out["failed"][2] == "Summarise the project"
    assert out["lines"] == ["local · loaded", "local · loading", "local · not loaded", "local · load state unknown", "local"]
    assert out["unbound"] == len(out["failed"])
    assert out["notices"] == ["from the server", "Planner model m is not loaded"]
    assert out["asked"] == [1, 1, 0, 1]


def test_g5_the_dashboard_is_drawn_before_the_providers_answer(tmp_path):
    out = page(tmp_path, "dashboard", DASH_GETS, BOUND_JS + r"""
const get = api.get, waiting = {};
api.get = path => (path.startsWith('/api/chat/') ? new Promise(r => (waiting[path] ||= []).push(r)) : get(path));
api.element = new El('main'); for (const k of Object.keys(handlers)) delete handlers[k];  // a second, fresh screen
const drawn = render(api);
await tick(50);
out.before = [text().includes('Pipeline'), card()[1]];
await drawn;
await emit('state', { areas: ['config'] });
const answers = waiting['/api/chat/bound'];
answers[1]({ planner: role('newer', 'loaded'), notices: [] }); await tick();
answers[0]({ planner: role('older', 'loaded'), notices: [] }); await tick();
waiting['/api/chat/models'][0]({ planner: 'local/planner-model' }); await tick();
out.after = card();
""")
    assert out["before"] == [True, "Asking for the planner model…"]
    assert out["after"][:3] == ["Planner", "local/planner-model", "newer · loaded"]
