"""Web GUI layout and display (change-9796bd57; prompt-9796bd57 C1 to C7).

Server parts: the whole-word file-name slug (FR-04) and the git failure
message of the Dashboard (FR-03). Front-end parts are static checks of
app.css (FR-01, FR-02, FR-07), the Documents screen (FR-02, FR-06), the
Dashboard screen (FR-03, FR-09) and chat.js (FR-08 to FR-10), with function
bodies extracted as in change-347c1afe (FR-04).

change-c797fb0f: C2's run_git stand-ins take env (FR-04); C4 asserts the
--chmin value (FR-05); C5 checks the error and notes in the head part
(FR-02); C7 checks the picker error rule (FR-03). New checks D1 to D5 are in
test_webui_layout_remediation.py.
"""

from __future__ import annotations

import re
import subprocess

from proposal_support import MANIFEST
from webui_support import headers, with_client

import fixture_project as fx
from services import items as items_service
from services import status as status_service
from services import writer
from test_webui_approvals import build, make_app
from test_webui_interaction import CHAT_JS, DASH_JS, DOCS_JS, STATIC, _body, _no_unsafe

APP_CSS = STATIC / "app.css"
NONE = {"repository": False, "changed": 0, "unpushed": None}


# --- C1 (FR-04): writer.slug keeps whole words within SLUG_CHARS ---

def test_c1_slug_whole_words():
    assert writer.SLUG_CHARS == 40
    assert writer.slug("", "issue") == "issue"
    assert writer.slug("-- !! --", "change") == "change"  # only separators
    t39 = "a" * 39
    assert writer.slug(t39, "issue") == t39
    # the 41st character is a separator: the first 40 characters are kept
    t = "abcd-efgh-" * 3 + "abcdefghij" + "-tail"
    assert len(t) > 40 and t[40] == "-"
    assert writer.slug(t, "issue") == t[:40]
    long = writer.slug("Update the configuration section in the readme file", "issue")
    assert long == "update-the-configuration-section-in-the"
    assert len(long) <= 40 and "readm" not in long
    # a cut inside a word (the 40th character is a letter, the 41st too): back to the last whole word
    mid = writer.slug("Update configuration section in the readme file", "issue")
    assert mid == "update-configuration-section-in-the"
    assert writer.slug("x" * 50, "issue") == "x" * 40
    # a shorter title and normalisation are unchanged
    assert writer.slug("Fix: export, paging!", "issue") == "fix-export-paging"


# --- C2 (FR-03): git_info names a git failure other than a missing repository ---

def _plain(tmp_path):
    root = tmp_path / "plain"
    (root / "ai" / "workspace").mkdir(parents=True, exist_ok=True)
    return root


def test_c2_git_info_outside_git(tmp_path):
    assert status_service.git_info(_plain(tmp_path)) == NONE


def test_c2_git_info_git_cannot_run(tmp_path, monkeypatch):
    monkeypatch.setattr(items_service, "run_git", lambda root, *args, env=None: None)
    assert status_service.git_info(_plain(tmp_path)) == {**NONE, "error": "git could not be run"}


def test_c2_git_info_other_failure(tmp_path, monkeypatch):
    stderr = ("\nfatal: detected dubious ownership in repository at '/x'\n"
              "To add an exception for this directory, call:\n")
    proc = subprocess.CompletedProcess(["git"], 128, stdout="", stderr=stderr)
    monkeypatch.setattr(items_service, "run_git", lambda root, *args, env=None: proc)
    assert status_service.git_info(_plain(tmp_path)) == {
        **NONE, "error": "fatal: detected dubious ownership in repository at '/x'"}
    # no error text: the exit status; a long line: at most 200 characters
    proc.stderr = ""
    assert status_service.git_info(_plain(tmp_path))["error"] == "git failed with exit status 128"
    proc.stderr = "x" * 300
    assert status_service.git_info(_plain(tmp_path))["error"] == "x" * 200
    # 'not a git repository' in any case: no error
    proc.stderr = "fatal: Not A Git Repository (or any of the parent directories): .git\n"
    assert status_service.git_info(_plain(tmp_path)) == NONE


def test_c2_git_info_repository(tmp_path):
    root = fx.build(tmp_path / "proj", MANIFEST)
    got = status_service.git_info(root)
    assert got["repository"] is True and "error" not in got


# --- C3 (FR-03): GET /api/dashboard carries git.error ---

def test_c3_dashboard_git_error(server, tmp_path, monkeypatch):
    root = build(tmp_path)
    app, _svc = make_app(server, root, planner=False)
    failed = {**NONE, "error": "fatal: detected dubious ownership in repository at '/x'"}
    monkeypatch.setattr(status_service, "git_info", lambda project_root: dict(failed))

    async def go(client):
        r = await client.get("/api/dashboard/", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200
    assert body["git"] == failed


# --- C4 (FR-01, FR-02, FR-07): app.css ---

def _rule(css: str, selector: str) -> str:
    m = re.search(r"(?:^|\})\s*" + re.escape(selector) + r"\{([^}]*)\}", css, re.M)
    assert m, selector
    return m.group(1)


def test_c4_app_css():
    css = APP_CSS.read_text()
    primary = _rule(css, ".mact button.b.p")
    for decl in ("background:var(--accent)", "color:var(--accent-fg)", "border-color:var(--accent)", "opacity:1"):
        assert decl in primary, decl
    assert ".msg.prop .mact button.p" not in css
    assert "opacity:.5" in _rule(css, ".mact button.b.p:disabled")
    sticky = _rule(css, ".details .yedit>.mact")
    for decl in ("position:sticky", "bottom:0", "background:var(--bg)", "border-top:1px solid var(--border)", "z-index:1"):
        assert decl in sticky, decl
    assert "z-index:2" in _rule(css, ".dhead")
    # change-c797fb0f (FR-05): the open stacked chat region's lowest height is the aside's top border
    # (1px), the divider (6px) and .chead with its bottom border (44.4px measured), rounded up
    m = re.search(r"--chmin:(\d+)px", css)
    assert m and m.group(1) == "52"
    stack = _rule(css, "body.stack aside")
    assert re.search(r"height:max\(var\(--chmin\),min\(", stack)
    assert "max(0px" not in stack
    assert "calc(100vh - var(--hdr) - var(--ctxmin))" in stack
    assert "height:auto" in _rule(css, "body.stack aside.collapsed")


# --- C5 (FR-02, FR-06): Documents screen ---

def test_c5_docs_js():
    docs = DOCS_JS.read_text()
    assert "change-9796bd57" in docs[:docs.index("*/")]
    tools = _body(docs, "function proposalTools(p)")
    assert "return { head: [bar, ask, err, ...resultNote(key)], body: [editor] };" in tools  # change-c797fb0f
    proposed = _body(docs, "function drawProposed(p)")
    assert "const tools = proposalTools(p);" in proposed
    assert "const dhead = el('div', 'dhead');" in proposed
    assert re.search(r"dhead\.append\(h2, \.\.\.tools\.head\);", proposed)
    assert "card.append(...tools.body);" in proposed
    assert "card.append(proposalTools(p))" not in proposed
    pair = _body(docs, "function revisionPair(p, current)")
    assert "box.append(...tools.head, ...tools.body);" in pair
    rows = _body(docs, "function drawRows()")
    proposed_row = rows[:rows.index("for (const d of visible())")]
    assert "cell('—', 'small muted')" in proposed_row
    assert "p.summary && proposedTitle(p) ? p.summary" not in rows
    assert "matches(q, p.uuid, proposedTitle(p), p.summary)" in docs  # the search is unchanged
    _no_unsafe(docs)


# --- C6 (FR-03, FR-09): Dashboard screen ---

def test_c6_dashboard_js():
    dash = DASH_JS.read_text()
    git = _body(dash, "function gitCard(git)")
    assert "`Git unavailable: ${git.error}`" in git and "'Not a git repository'" in git
    assert re.search(r"git\.error \? el\('div', 'err', `Git unavailable: \$\{git\.error\}`\) : "
                     r"el\('div', 'muted', 'Not a git repository'\)", git)
    refresh = _body(dash, "async function refresh()")
    branch = refresh[refresh.index("} catch (err) {"):]
    assert branch.index("if (api.active && !api.active()) return;") < branch.index("root.replaceChildren(")
    _no_unsafe(dash)


# --- C7 (FR-08 to FR-10): chat.js ---

def test_c7_chat_js():
    chat = CHAT_JS.read_text()
    # FR-08: focus read before syncSend, restored after it in finally
    handler = _body(chat, "modelSel.addEventListener('change', async () =>")
    had = handler.index("const hadFocus = document.activeElement === modelSel;")
    assert had < handler.index("syncSend();")
    tail = handler[handler.index("} finally {"):]
    assert tail.index("syncSend();") < tail.index("if (hadFocus && !modelSel.disabled) modelSel.focus();")
    # FR-09: Regenerate and Send rejection disabled for an unavailable model, reason as title
    title = "b.title = `The session's model is unavailable: ${state.unavailable.reason}`;"
    regen = _body(chat, "function regenerateAction()")
    assert re.search(r"if \(state\.unavailable\) \{[^}]*b\.disabled = true;", regen) and title in regen
    actions = _body(chat, "function proposalActions(p, card, err)")
    assert re.search(r"if \(state\.unavailable\) \{[^}]*sendReject\.disabled = true;", actions)
    assert "sendReject.title = `The session's model is unavailable: ${state.unavailable.reason}`;" in actions
    assert "if (!sendReject.disabled) sendReject.click();" in actions
    # the pickers (which set state.unavailable) are drawn before the events and their actions
    view = _body(chat, "function renderView()")
    assert view.index("renderPickers();") < view.index("renderEvents(v.events, Boolean(v.reply));")
    # FR-10: a 'Model: ' error of the picker cleared once the session's reply has ended
    assert "modelError: null," in chat
    # change-c797fb0f (FR-03): set in the catch, before the reload, only when a reply ran
    mark = "if (state.view && state.view.reply) state.modelError = id;"
    assert mark in handler
    assert handler.index(mark) < handler.index("if (id === state.current) await loadSession();")
    assert re.search(r"if \(state\.modelError && state\.modelError === v\.session\.id && !v\.reply\) \{\s*"
                     r"if \(composerErr\.textContent\.startsWith\('Model: '\)\) composerErr\.textContent = '';\s*"
                     r"state\.modelError = null;\s*\}", view)
    # every action that clears the composer error resets state.modelError
    clears = [m.end() for m in re.finditer(r"composerErr\.textContent = '';", chat)]
    assert len(clears) >= 4
    for end in clears:
        after = chat[end:end + 120]
        assert re.match(r"\s*(?:\n\s*)?state\.modelError = null;", after), after
    _no_unsafe(chat)
