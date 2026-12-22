"""Web GUI layout and display remediation (change-c797fb0f; prompt-c797fb0f D1 to D5).

Server parts: a rejection is refused before it is recorded when its reply's
model is not usable (FR-06, D1) and git_info's rev-parse call runs in the C
locale through run_git's environment addition (FR-04, D2). Front-end parts
are static checks of app.css (FR-01, D3), the Documents screen (FR-02, D4)
and chat.js (FR-03, D5), with function bodies extracted as in change-347c1afe
(FR-04). D6 (FR-05) is C4 of test_webui_layout_display.py.
"""

from __future__ import annotations

import re
import subprocess

from chat_support import CONFIG, PLANNER_MODEL, StubProvider, text_reply
from proposal_support import args, project
from webui_support import PORT, TOKEN, with_client

from providers import ConfigError
from chat import runner
from services import items as items_service
from services import status as status_service
from test_webui_interaction import CHAT_JS, DOCS_JS, STATIC, _body
from test_webui_proposals import events_of, post_headers, seed, wait_idle

APP_CSS = STATIC / "app.css"
# the fixture configuration with a second provider 'ant' before 'local'
ANT_CONFIG = CONFIG.replace("providers:\n", 'providers:\n  ant:\n    kind: omlx\n    base_url: "http://127.0.0.1:9/v1"\n', 1)


# --- D1 (FR-06): the reply's model is validated before the rejection is recorded ---

def _ant_app(server, tmp_path, provider):
    """The proposal fixture project with a second provider 'ant' whose factory raises ConfigError."""
    root = project(tmp_path)
    (root / "ai" / "config.yaml").write_text(ANT_CONFIG)
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]

    def factory(name, pcfg):
        if name == "ant":
            raise ConfigError("no key for ant")
        return provider

    svc.providers.factory = factory
    svc.window_query = lambda m, u: None
    return root, app, svc


def test_d1_reject_validates_model_first(server, tmp_path):
    provider = StubProvider(script=[text_reply("Revised.")])
    root, app, svc = _ant_app(server, tmp_path, provider)
    pid = seed(svc, "project", args("issue", None))
    svc.store.update("project", {"model": {"provider": "ant", "model": "ant-model"}})
    before = events_of(root, "project")

    async def go(client):
        out = {}
        # start() on the same session gives the message the rejection must give
        try:
            await svc.start("project", "probe")
        except runner.RequestError as e:
            out["start"] = (e.status, str(e))
        r = await client.post(f"/api/proposals/{pid}/reject", headers=post_headers(),
                              json={"session": "project", "reason": "Use severity high."})
        out["refused"] = (r.status, await r.json())
        out["after refused"] = events_of(root, "project")
        svc.store.update("project", {"model": {"provider": "local", "model": PLANNER_MODEL}})
        out["usable from"] = len(events_of(root, "project"))
        r = await client.post(f"/api/proposals/{pid}/reject", headers=post_headers(),
                              json={"session": "project", "reason": "Use severity high."})
        out["usable"] = (r.status, await r.json())
        await wait_idle(svc)
        return out

    out = with_client(app, go)
    status, message = out["start"]
    assert status == 400 and message == "model 'ant/ant-model' is not available"
    assert out["refused"][0] == 400
    assert message in str(out["refused"][1])
    # nothing appended: the proposal stays pending, no decision, the event count unchanged (NFR-05)
    assert out["after refused"] == before
    assert not any(e["type"] == "decision" for e in out["after refused"])
    assert out["usable"][0] == 202 and re.match(r"^[0-9a-f]{8}$", out["usable"][1]["reply"])
    stored = events_of(root, "project")[out["usable from"]:]
    decision = next(e for e in stored if e["type"] == "decision" and e["proposal"] == pid)
    assert decision["state"] == "rejected" and decision["reason"] == "Use severity high."
    user = [e for e in stored if e["type"] == "message" and e["role"] == "user"]
    assert [e["content"] for e in user] == [f"Proposal {pid} rejected: Use severity high."]
    assert [e["content"] for e in stored if e.get("role") == "assistant"] == ["Revised."]


# --- D2 (FR-04): git_info's rev-parse call in the C locale; run_git's environment addition ---

def test_d2_git_info_c_locale(tmp_path, monkeypatch):
    calls = []

    def fake(root, *a, env=None):
        calls.append((a, env))
        out = {"rev-parse": "true\n", "status": "", "rev-list": "0\n"}[a[0]]
        return subprocess.CompletedProcess(["git", *a], 0, stdout=out, stderr="")

    monkeypatch.setattr(items_service, "run_git", fake)
    got = status_service.git_info(tmp_path)
    assert got == {"repository": True, "changed": 0, "unpushed": 0}
    assert [a[0] for a, _ in calls] == ["rev-parse", "status", "rev-list"]
    assert calls[0] == (("rev-parse", "--is-inside-work-tree"), {"LC_ALL": "C", "LANGUAGE": "C"})
    assert calls[1][1] is None and calls[2][1] is None


def test_d2_run_git_env(tmp_path, monkeypatch):
    monkeypatch.setenv("AIGO_PROBE", "kept")
    monkeypatch.delenv("LC_ALL", raising=False)
    # change-a0ffeb1d (FR-07): one call per name; printenv of macOS prints the first name only
    show = ("-c", "alias.showenv=!for n in AIGO_PROBE LC_ALL LANGUAGE; do printenv $n; done; true", "showenv")
    plain = items_service.run_git(tmp_path, *show)
    assert plain is not None and plain.returncode == 0, plain
    assert plain.stdout.splitlines()[0] == "kept" and "C" not in plain.stdout.splitlines()
    merged = items_service.run_git(tmp_path, *show, env={"LC_ALL": "C", "LANGUAGE": "C"})
    assert merged is not None and merged.returncode == 0, merged
    assert merged.stdout.splitlines() == ["kept", "C", "C"]


# --- D3 (FR-01): app.css ---

def _rule(css: str, selector: str) -> str:
    m = re.search(r"(?:^|\})\s*" + re.escape(selector) + r"\{([^}]*)\}", css, re.M)
    assert m, selector
    return m.group(1)


def test_d3_app_css():
    css = APP_CSS.read_text()
    assert "change-c797fb0f" in css[:css.index("*/")]
    assert "container:details / size" in _rule(css, ".fill.split>.details")
    assert "container" not in _rule(css, ".fill>.details")
    assert not re.search(r"(?:^|\})\s*\.fill>\.details\{[^}]*container", css, re.M)
    m = re.search(r"@container details \((?:max-height:159\.98px|height ?< ?160px)\)\{\s*"
                  r"\.dhead\{position:static\}\s*\}", css)
    assert m
    # after the sticky rule, so it wins at the same specificity
    assert css.index(".dhead{position:sticky") < m.start()


# --- D4 (FR-02): Documents screen ---

def test_d4_docs_js():
    docs = DOCS_JS.read_text()
    assert "change-c797fb0f" in docs[:docs.index("*/")]
    tools = _body(docs, "function proposalTools(p)")
    returns = re.findall(r"return \{ head: \[([^\]]*(?:\[[^\]]*\][^\]]*)*)\], body: \[([^\]]*)\] \};", tools)
    assert len(returns) == 2, returns
    (run_head, run_body), (head, body) = returns
    assert "RUNNING_NOTICE" in run_head and "...resultNote(key)" in run_head and run_body == ""
    assert "err" in head.split(", ") and "...resultNote(key)" in head
    assert head.index("ask") < head.index("err")  # below the action and reason rows
    assert body == "editor"
    assert "err" not in body and "resultNote" not in body


# --- D5 (FR-03): chat.js picker handler ---

def test_d5_chat_js():
    chat = CHAT_JS.read_text()
    assert "change-c797fb0f" in chat[:chat.index("*/")]
    handler = _body(chat, "modelSel.addEventListener('change', async () =>")
    caught = _body(handler, "catch (err)")
    assert re.search(r"if \(state\.view && state\.view\.reply\) state\.modelError = id;", caught)
    assert len(re.findall(r"state\.modelError = id", handler)) == 1
    after = handler[handler.index("await loadSession();"):]
    assert "state.modelError" not in after
    assert "failed" not in handler
