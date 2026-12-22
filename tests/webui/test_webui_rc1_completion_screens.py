"""Screens of the RC1 completion (change-3a3db5d6; prompt-3a3db5d6 G1, G7 to G11 and G13).

The screens, chat.js and app.js run under Node with a stub DOM.

FR-01  the project summary card and the button of the Planner card
FR-02  the Dashboard's Activity
FR-03  the load state on the Planner card and in the notices
FR-04  the buttons of Waiting for you; the task picker of the Engine screen
FR-06  the actions of the stage table, the related documents and their text
"""

from __future__ import annotations

import pytest

from test_webui_hardening_screens import ENGINE_GETS, ITEMS_GETS, chat, needs_node, page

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


# --- G7 (FR-04): the buttons of Waiting for you ---

WAITING = [
    {"kind": "approval", "uuid": "aaaaaaa1", "stage": "change", "text": "a"}, {"kind": "ready", "uuid": "bbbbbbb2", "text": "b"},
    {"kind": "review", "uuid": "aaaaaaa1", "review": "r-1", "text": "c"},
    {"kind": "proposal", "uuid": None, "path": None, "proposal": "p-1", "text": "d"},
    {"kind": "proposal", "uuid": "aaaaaaa1", "path": "x.md", "proposal": "p-2", "text": "e"},
    {"kind": "card", "session": "item-aaaaaaa1", "proposal": "p-3", "text": "f"},
    {"kind": "card", "session": "project", "proposal": "p-4", "text": "g"},
    {"kind": "audit", "report": "ai/workspace/audit/audit-1-report.md", "text": "h"},
    {"kind": "blocked", "text": "i"}, {"kind": "stopped", "text": "j"}, {"kind": "git", "text": "k"},
    {"kind": "uncommitted", "text": "l"}, {"kind": "unpushed", "text": "m"}]


def test_g7_the_button_of_each_entry_kind(tmp_path):
    out = page(tmp_path, "dashboard", {**DASH_GETS, "/api/dashboard/": {**DASHBOARD, "waiting": WAITING}}, r"""
api.openSession = async (...a) => { opened.push(['session', ...a]); };
api.openPlannerSession = async (...a) => { opened.push(['planner', ...a]); };
answer = path => (path === '/api/reviews' ? { review: { id: 'r-9' } } : {});
out.calls = {};
for (const tr of rows()) {
  const [text, act] = tr.children;
  const b = act.children.find(n => n.tagName === 'BUTTON');
  opened.length = 0; posts.length = 0;
  await click(b);
  out.calls[text.textContent] = [b.textContent, b.dataset.tip, [...posts], [...opened]];
}
""")
    go, waits = [], "dashboard.waiting"
    assert out["calls"] == {
        "a": ["Review and approve", "dashboard.review-and-approve", [["/api/reviews", {"uuid": "aaaaaaa1", "stage": "change"}]],
              [["planner", "aaaaaaa1", {"review": "r-9"}]]],
        "b": ["Start run", "dashboard.start-run", go, [["engine", {"uuid": "bbbbbbb2"}]]],  # no start request
        "c": ["Open review", waits, go, [["planner", "aaaaaaa1", {"review": "r-1"}]]],
        "d": ["Open proposal", waits, go, [["docs", {"proposal": "p-1"}]]],
        "e": ["Open proposal", waits, go, [["docs", {"path": "x.md"}]]],
        "f": ["Open proposal", waits, go, [["session", "item-aaaaaaa1", {"proposal": "p-3"}]]],
        "g": ["Open proposal", waits, go, [["session", "project", {"proposal": "p-4"}]]],
        "h": ["Open audit", waits, go, [["audits", {"report": "ai/workspace/audit/audit-1-report.md"}]]],
        "i": ["Open engine", waits, go, [["engine"]]], "j": ["Open engine", waits, go, [["engine"]]],
        "k": ["Open git", waits, go, [["git"]]], "l": ["Open git", waits, go, [["git"]]], "m": ["Open git", waits, go, [["git"]]]}


ENGINE_READY = {"uuid": "bbbbbbb2", "title": "Beta", "task": "t", "run_type": "loop"}


@pytest.mark.parametrize("uuid, picked, notice", [
    ("bbbbbbb2", "bbbbbbb2", []), ("ccccccc3", "aaaaaaa1", ["Work item ccccccc3 is not ready to run"]), (None, "aaaaaaa1", [])])
def test_g7_the_engine_selects_the_item_once_and_starts_nothing(tmp_path, uuid, picked, notice):
    status = {**ENGINE_GETS["/api/engine/"], "ready": [{**ENGINE_READY, "uuid": "aaaaaaa1"}, ENGINE_READY]}
    out = page(tmp_path, "engine", {**ENGINE_GETS, "/api/engine/": status}, r"""
const task = () => all().find(n => n.id === 'engineTask');
out.picked = task().value;
out.notice = all().filter(n => n.className === 'alert notice small').map(n => n.textContent);
task().value = 'aaaaaaa1'; task().listeners.change[0]({});
GETS['/api/engine/'].stopping = true;
await emit('state', { areas: ['engine'] });
out.later = task().value; out.posts = posts.length;
out.gone = all().filter(n => n.className === 'alert notice small').length;
""", params={"uuid": uuid} if uuid else None)
    assert out == {"picked": picked, "notice": notice, "later": "aaaaaaa1", "posts": 0, "gone": 0}


# --- G11 (FR-06): the actions of the stage table ---

STAGES = [{"id": "issue", "owner": "planner", "gates": [], "on_blocked": None, "evidence": True, "document": "issue"},
          {"id": "change", "owner": "planner", "gates": [], "on_blocked": None, "evidence": True, "document": "change"},
          {"id": "prompt", "owner": "planner", "gates": [], "on_blocked": None, "evidence": True, "document": "prompt"},
          {"id": "implement", "owner": "loop", "gates": ["syntax"], "on_blocked": "prompt", "evidence": False},
          {"id": "accept", "owner": "human", "gates": [], "on_blocked": None, "evidence": False}]
ITEM_UUID = "aaaaaaa1"
STAGE_JS = r"""
const table = () => Object.fromEntries(all().filter(n => n.tagName === 'TABLE')[1].children[1].children.map(tr => {
  const cell = tr.children[4];
  return [tr.children[0].textContent, walk(cell).filter(n => n instanceof El && n.tagName === 'BUTTON' || (n instanceof El && n.className === 'muted small'))
    .map(n => [n.textContent, n.disabled, n.title || null])];
}));
const labels = () => Object.fromEntries(Object.entries(table()).map(([k, v]) => [k, v.map(x => x[0])]));
"""


def stage_item(current: str | None, docs: dict[str, bool], next_action=("Planner", "write"), **more) -> dict:
    """An item whose documents are {stage: closed}."""
    return {"uuid": ITEM_UUID, "title": "Alpha", "path": "full", "current_stage": current, "closed": False, "inactive": False,
            "chips": [{"stage": s["id"], "state": "pending"} for s in STAGES], "last_activity": None, "anomalies": [],
            "next_action": {"who": next_action[0], "what": next_action[1]}, "approvals": [], "engine": None,
            "documents": [{"stage": s, "path": f"ws/{s}.md", "status": "open", "closed": c} for s, c in docs.items()], **more}


def stage_page(tmp_path, item: dict, script: str, **gets) -> dict:
    return page(tmp_path, "items", {**ITEMS_GETS, "/api/items/": {"items": [item], "warnings": [], "stages": [s["id"] for s in STAGES]},
                                    "/api/items/stages": {"stages": STAGES}, "/api/items/related": {"documents": [], "more": 0}, **gets},
                STAGE_JS + "await tick();\n" + script, {"uuid": item["uuid"]})


LOOP = ("Engine", "run the loop")


@pytest.mark.parametrize("item, expected", [
    (stage_item("change", {"issue": False}), {"issue": ["Open"], "change": ["Write with planner"], "prompt": ["Write with planner"]}),
    (stage_item("change", {"issue": True, "change": False}, approvals=["change"]),
     {"change": ["Review and approve", "Open"], "prompt": ["Write with planner"]}),
    (stage_item("implement", {"issue": False, "change": False, "prompt": False}, LOOP),
     {"issue": ["Open"], "change": ["Open"], "prompt": ["Open"], "implement": ["Start run"]}),
    (stage_item("implement", {"issue": False, "change": False, "prompt": False}, LOOP, engine={"status": "blocked", "rc": 1}),
     {"issue": ["Open"], "change": ["Open"], "prompt": ["Open"], "implement": ["Start run", "Open engine"]}),
    (stage_item("implement", {"issue": True, "change": True, "prompt": True}, ("", "Paused (deferred)"), engine={"status": "stopped"}),
     {"implement": ["paused (deferred): resume in the task register", "Open engine"]}),
    (stage_item("implement", {"issue": True, "change": True, "prompt": True}, LOOP, engine={"status": "ship"}), {"implement": ["Start run"]}),
    (stage_item("accept", {"issue": True, "change": True, "prompt": True}, ("You", "approve accept"), approvals=["accept"]),
     {"accept": ["Review and approve"]}),
    (stage_item(None, {"issue": True, "change": True}, ("", "Complete"), closed=True), {})])
def test_g11_the_actions_of_each_stage_state(tmp_path, item, expected):
    out = stage_page(tmp_path, item, "out.labels = labels();")
    assert {k: v for k, v in out["labels"].items() if v} == expected


def test_g11_what_the_actions_do(tmp_path):
    out = stage_page(tmp_path, stage_item("change", {"issue": False}), r"""
api.openPlannerSession = async (...a) => { opened.push(['planner', ...a]); };
await press('Open'); out.open = opened.splice(0);
const write = all().filter(n => n.textContent === 'Write with planner' && n.tagName === 'BUTTON');
out.later = [write[1].disabled, write[1].title];
out.now = [write[0].disabled, write[0].title || null];
await click(write[0]); out.write = opened.splice(0);
api.openPlannerSession = async () => { throw new Error('no session'); };
await press('Open'); out.failed = [opened.length, text().includes('Open: no session')];
out.posts = posts.length;
""")
    assert out["open"] == [["planner", ITEM_UUID], ["docs", {"path": "ws/issue.md"}]]
    assert out["later"] == [True, "Write the change document first"] and out["now"] == [False, None]
    assert out["write"] == [["planner", ITEM_UUID, {"send": "Draft the change document for this work item with propose_document."}]]
    assert out["failed"] == [0, True] and out["posts"] == 0


def test_g11_the_loop_stage_opens_the_engine(tmp_path):
    item = stage_item("implement", {"prompt": False}, LOOP, engine={"status": "running"})
    out = stage_page(tmp_path, item, "await press('Start run'); await press('Open engine'); out.opened = opened; out.posts = posts.length;")
    assert out == {"opened": [["engine", {"uuid": ITEM_UUID}], ["engine"]], "posts": 0}


# --- G12 (FR-06): the related documents in the details and in Documents ---

def test_g12_the_related_list(tmp_path):
    item = stage_item("change", {"issue": False})
    out = stage_page(tmp_path, item, r"""
const box = () => all().find(n => n.className === 'gap-top' && n.textContent.startsWith('Related'));
out.text = box().children.map(c => c.textContent);
for (const n of walk(box()).filter(n => n instanceof El && n.tagName === 'BUTTON')) await click(n);
out.opened = opened.splice(0);
GETS['/api/items/related'] = { documents: [], more: 0 }; GETS['/api/items/'].warnings = ['x'];
await emit('state', {}); await tick(); out.none = box().children.map(c => c.textContent);
GETS['/api/items/related'] = { error: 'refused' }; GETS['/api/items/'].warnings = ['y'];
await emit('state', {}); await tick(); out.failed = [box().children.map(c => c.textContent), text().includes('ws/issue.md')];
""", **{"/api/items/related": {"documents": ["ws/listed.md", "ws/other.md"], "more": 2},
        "/api/docs/": {"documents": [{"path": "ws/listed.md"}]}})
    assert out["text"] == ["Related", "ws/listed.mdOpen", "ws/other.mdOpen", "… and 2 more"]
    assert out["opened"] == [["docs", {"path": "ws/listed.md"}], ["docs", {"related": "ws/other.md"}]]
    assert out["none"] == ["Related", "None."]
    assert out["failed"] == [["Related", "Related documents could not be loaded: refused"], True]


@pytest.mark.parametrize("answer, shown", [({"path": "ws/other.md", "text": "# Text\n<b>x</b>"}, "# Text\n<b>x</b>"),
                                           ({"error": "document not found"}, "ws/other.md could not be read: document not found")])
def test_g12_documents_shows_the_text_without_actions(tmp_path, answer, shown):
    listed = {"kind": "issue", "uuid": ITEM_UUID, "path": "ws/issue.md", "closed": False, "status": "open", "title": "T"}
    out = page(tmp_path, "docs", {"/api/docs/": {"documents": [listed], "kinds": [{"kind": "issue"}]}, "/api/proposals": {"proposals": []},
                                  "/api/docs/related": answer, "/api/docs/view": {"error": "no view"}}, r"""
const details = () => all().find(n => n.className === 'details');
out.text = details().children.map(c => c.textContent);
out.buttons = walk(details()).filter(n => n instanceof El && ['BUTTON', 'TEXTAREA'].includes(n.tagName)).length;
await emit('state', {}); out.stays = details().children.length;
await click(rows().find(r => r.textContent.includes('ws/issue.md') || r.dataset.key === 'ws/issue.md'));
out.other = details().textContent.includes('Related');
""", {"related": "ws/other.md"})
    assert out["text"] == ["Related: ws/other.md", "Related document, read only.", shown]
    assert out["buttons"] == 0 and out["stays"] == 3 and out["other"] is False
