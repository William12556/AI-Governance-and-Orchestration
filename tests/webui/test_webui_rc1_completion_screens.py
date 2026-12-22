"""Screens of the RC1 completion (change-3a3db5d6; prompt-3a3db5d6 G1, G7 to G11 and G13).

The screens, chat.js and app.js run under Node with a stub DOM.

FR-01  the project summary card and the button of the Planner card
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
