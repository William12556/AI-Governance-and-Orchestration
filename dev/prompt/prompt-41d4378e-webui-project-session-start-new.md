Created: 2026 December 29

```yaml
prompt_info:
  id: "prompt-41d4378e"
  task_type: "code_generation"
  source_ref: "change-41d4378e"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-29"
  iteration: 1
  coupled_docs:
    change_ref: "change-41d4378e"
    change_iteration: 1

context:
  purpose: >
    Let the operator start the Project session of the web GUI new. The
    earlier conversation becomes an archived session.
  integration: >
    Base: a new session branch from origin/main with this prompt; run git
    fetch origin first. Read first: ai/webui/src/chat/sessions.py
    (SessionStore: _append_line, _entry_from_events, _write_index,
    rebuild_index, update, remove, project_placeholder);
    ai/webui/src/chat/runner.py (list_sessions, entry, summarise,
    _archive_action, _check_removable, _check_decided, archive, remove);
    ai/webui/src/server.py (chat routes, guarded, json_body, module and
    route docstrings); ai/webui/src/services/activity.py (TABLE);
    ai/webui/src/help-catalogue.yaml (controls: chat.*);
    ai/webui/static/chat.js (header comment, renderHeadActions,
    archiveAction, removeAction, act, openSession, loadSession);
    ai/webui/doc/guide-webui.md §15.0; design-7d400678 §5.2, §7.3, §8.0,
    §9.1; tests/webui/test_webui_session_archive.py (test style and the
    static checks of renderHeadActions).
  knowledge_references:
    - "dev/change/change-41d4378e-webui-project-session-start-new.md (rational.requirements FR-01 to FR-05 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-41d4378e-webui-project-session-start-new.md"
    - "CLAUDE.md"
  constraints:
    - "Start condition: change-41d4378e has the status approved. Otherwise write nothing, say so and stop."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No refactoring beside the functions named."
    - "Existing assertions and fixtures do not change. On a conflict leave that part out, complete the others and report it (CLAUDE.md §4.0)."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; actions through runBusy; confirmation with window.confirm."
    - "Security: the POST route runs under the existing middleware (token, cookie, Origin, Host). It takes no path, id or title from the request. Only files directly in ai/chat/sessions/ are renamed or written."
    - "Docstrings and comments of changed code name change-41d4378e and the FR id. The module docstrings of sessions.py, runner.py and server.py and the header comment of chat.js gain a change-41d4378e paragraph."
    - "Questions: ask none in the session. Put them into report §6.0 under 'Questions for the planner' with options, a recommendation and the reading used."
    - "Git (CLAUDE.md §4.0): record the starting commit; commit and push the session branch; no merge into main, pull request, force-push or history rewrite."
    - "If the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-05 as written in change-41d4378e rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 sessions.py, start_new_project() -> dict, all steps under self._lock. (1) entry = self.get(PROJECT); KeyError(PROJECT) when it is None or path(PROJECT) is no file. (2) Choose new_id() until neither the index nor the folder has it, because os.rename replaces an existing file. (3) Keep the other entries of self.entries() in memory, with their titles. (4) os.rename project.jsonl to <new id>.jsonl. (5) Append with _append_line to the new id one event {type: settings, title: T, archived: true, time: now_iso()}; T is 'Project <YYYY-MM-DD HH:MM>' in local time, built from TITLES['project'] in the format of new_title(). (6) Write the index with the other entries and {**entry, id: <new id>, kind: 'new', title: T, archived: True}. Return that entry."
      - "FR-01 details: last_use, created, messages, profile, model, custom, max_rounds and audit_request of the entry stay. title is not added to SETTING_KEYS; _entry_from_events already applies a title event to kind new. If step 5 or 6 raises, unlink index.json (missing_ok) and raise the error again; the next read then rebuilds the index. A failure of step 4 changes nothing. The module docstring names this rename as the one exception to 'No session file is rewritten, truncated or renamed'."
      - "FR-02 runner.py, async start_new() -> dict: through _archive_action(sessions.PROJECT, work). It gives 409 'A reply of this session is running' and publishes the state event of area chat on success. work, in this order: the visible events of the Project session; none -> RequestError 409 'The Project session is empty'; _check_decided(events); return {'archived': self.store.start_new_project()}; a KeyError of the store gives the 409 for an empty session. The unused Project session (the placeholder) gives the same 409 and writes nothing. _check_removable, archive, remove and their texts do not change."
      - "FR-03 server.py: POST /api/chat/start-new. The body is read with json_body and its content is not used. Answer 200 {archived: entry}. The path is not below /api/chat/sessions/{id}, because the route has no variable part."
      - "FR-03 activity.py: TABLE gets '/api/chat/start-new' with the text 'Project session started new; the earlier one is archived as <id>', the id from the answer. An existing test compares TABLE with the POST routes of the application."
      - "FR-04 chat.js, renderHeadActions: keep the two branches and their conditions !v.reply; an existing test requires exactly two occurrences of '!v.reply' and the text \"s.id !== 'project'\" in this function. The second branch becomes: no reply runs; for a session other than the Project session archiveAction(s); for the Project session startNewAction() when (v.events || []).length is not 0, else no button."
      - "FR-04 chat.js, startNewAction(): built as archiveAction: button('Start new', 'b sm', …); window.confirm with the text 'Start the Project session new? The present conversation moves to the archived sessions, where it can be opened, restored as an ordinary session or deleted.'; then runBusy(b, () => act('Start new', …)) with post('/api/chat/start-new', {}) and openSession('project'). act() reloads the list and shows a refusal as 'Start new: <message>'. Text typed in the composer stays."
      - "FR-04 help-catalogue.yaml, controls, after chat.archive: chat.start-new: \"Archives this conversation and opens an empty Project session.\" app.js finds it by the slug of the label; no data-tip is needed."
      - "FR-05 requirements-7d400678: in FR-03-03, after the sentence 'A session can be archived (hidden from the list, restorable) or deleted permanently after confirmation.', insert: 'The Project session itself is neither archived nor deleted; it can be started new after confirmation: its conversation becomes an archived session, and the Project session is empty.' Status line: add 'v1.5 approved with change-41d4378e.' Version row 1.5 with the date of the session, above row 1.4 (the rows are in descending order there)."
      - "FR-05 design-7d400678 v1.34: header (Status, Requirements v1.5) and References (v1.5). §5.2: the route. §7.3: in the parenthesis 'v1.8: sessions are never renamed, NFR-05; …' the first part becomes 'v1.8: linking does not rename a session, NFR-05'. §8.0, after the first sentence on the conversation header: ' For the Project session it offers Start new, confirmed, when the session holds events (change-41d4378e).' §9.1: the rename, the settings event with title and archived, the refusals, the defaults of the new session, kind new of the archived one, and the rename as the one exception to append-only files that keep their name. Version row 1.34 at the end of the table."
      - "FR-05 guide-webui.md §15.0: the Project session entry and the Lifecycle paragraph describe **Start new**: what it does, when it is refused, that model, profile and tool rounds start with the defaults, and that a restored conversation is an ordinary session, in which the first accepted document creates a work item. Version row 1.8. The last version row must contain 'change-a4efecdd': an existing test (test_webui_hardening_screens.py) asserts it, and the present rows end with 'after change-a4efecdd' for this reason. Bold names must be labels of controls (test_webui_rc1_completion_guide.py)."
    technical:
      language: "Python; JavaScript (ES modules); YAML; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat/ and ai/webui/static/"]

design:
  architecture: "No new module, event type or setting key. One method in SessionStore, one in ChatService, one route with its activity text, one header action with its tip."
  components:
    - name: "SessionStore.start_new_project"
      type: "Python method (ai/webui/src/chat/sessions.py)"
      purpose: "Turn the Project session into an archived session of kind new (FR-01)"
      interface:
        inputs: []
        outputs: { type: "dict", description: "the index entry of the archived session" }
        raises: ["KeyError (no Project session or no file)", "OSError (after removal of index.json when the rename was done)"]
      logic:
        - "under the lock: entry and file present; unused new id; rename; append the settings event; write the index"
        - "on an error after the rename: remove index.json, raise again"
    - name: "ChatService.start_new"
      type: "Python method (ai/webui/src/chat/runner.py)"
      purpose: "Refusals, the store call and the state event (FR-02)"
      interface:
        inputs: []
        outputs: { type: "dict", description: "{archived: entry}" }
        raises: ["RequestError 409 with the FR-02 messages"]
      logic: ["_archive_action(PROJECT, work): visible events, _check_decided, store.start_new_project"]
    - name: "startNewAction"
      type: "JavaScript function (ai/webui/static/chat.js)"
      purpose: "The header button Start new (FR-04)"
      interface:
        inputs: []
        outputs: { type: "HTMLButtonElement", description: "the button" }
        raises: []
      logic: ["confirm; POST; open the Project session; errors through act"]
  dependencies:
    internal: ["chat.sessions", "chat.runner", "services.activity", "server"]
    external: []

testing:
  unit_tests:
    - { scenario: "V1 (FR-01): a Project session with two messages and a summary, a work item session with a title and a new session; start_new_project()", expected: "project.jsonl is gone; the new file starts with the unchanged bytes of the old one and has one more line, the settings event; the entry has kind new, the title pattern 'Project YYYY-MM-DD HH:MM', archived true, and the old last_use, created and messages; list() has no project entry; list(archived=True) has the new one; the other entries are unchanged, titles included" }
    - { scenario: "V2 (FR-01): delete index.json afterwards and rebuild_index(); then restore the archived session", expected: "the rebuilt entry has the same id, kind, title, archived, messages and last_use; after restore it is listed with the same title, and the next user message does not change the title" }
    - { scenario: "V3 (FR-01): no Project session; an entry without a file; new_id() stubbed to give an id in use first; _append_line and _write_index failing in turn after the rename", expected: "KeyError with nothing written; a second id is taken and the existing file is unchanged; the error is raised, index.json is gone, the next entries() lists the conversation under the new id, and no line is lost" }
    - { scenario: "V4 (FR-02): the unused Project session; one whose messages are all deleted; a pending proposal; the same proposal decided; a running reply; an action in progress", expected: "409 'The Project session is empty' twice; 409 naming the p-id; success after the decision; 409 'A reply of this session is running' twice; nothing written or published on a refusal; one state event of area chat on success" }
    - { scenario: "V5 (FR-02): after start_new(): list_sessions(), entry('project'), then summarise(), and a message with the stub provider", expected: "the placeholder with the default model and profile and 0 messages; the summary and the message create a new project.jsonl; the request to the provider holds no message of the archived conversation" }
    - { scenario: "V6 (FR-02): the archived conversation: a message to it, restore, archive again, remove", expected: "409 while archived; the present results of an ordinary session; its file is gone after remove and the Project session is unchanged" }
    - { scenario: "V7 (FR-02): start_new twice with messages in between; archive and remove of the Project session", expected: "two archived sessions with different ids; 409 'The Project session cannot be archived or deleted' as before" }
    - { scenario: "V8 (FR-03): the route through server.create_app; again at once; without the token, without the cookie, with a foreign Origin; a body that is no JSON object; the activity list", expected: "200 {archived: entry}; 409 for the empty session; 403 or 401 as the other routes and no file changed; 400; one activity text with the id for the one success" }
    - { scenario: "V9 (FR-04): static check of chat.js and the catalogue; the header rendered with the DOM stub of the shell tests for the Project session with events, without events and with a running reply, for a new session, and for an archived session", expected: "the confirm text; window.confirm before the POST; runBusy; the button Start new only in the first case; Archive for the new session; Restore and Delete permanently for the archived one; chat.start-new in the catalogue" }
  edge_cases:
    - "A Project session with a summary card only: it has a visible event and can be started new. When it is restored, its first operator message becomes its title, as for every new session without messages; this is accepted."
    - "A second browser tab with the Project session open: the state event reloads it and it shows the empty session."
    - "The Sessions pane shows the archived list during Start new: the new entry appears there."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts and skips."
    - "After the change: the same commands; no new failures; V1 to V9 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy: (M1) the settings event without archived: V2 fails. (M2) the settings event without title: V2 fails. (M3) no check for an id in use: V3 fails. (M4) index.json kept after a failed step: V3 fails. (M5) the check for an empty session removed: V4 fails. (M6) _check_decided left out: V4 fails. (M7) the store called without _archive_action: V4 fails. (M8) no entry in the activity TABLE: the existing route test fails. (M9) window.confirm removed: V9 fails. (M10) the button also without events: V9 fails. Record results."
    - "Smoke in a headless browser with a fixture project and stub providers: (S1) two messages in the Project session, Start new, cancel the dialog: nothing changes; (S2) Start new, confirm: the Project session is empty, shows no Start new and accepts a message; (S3) the Archived toggle lists 'Project <date> <time>'; open it, Restore, archive it, Delete permanently; (S4) with a pending proposal the composer error shows the refusal. No console error. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-41d4378e-webui-project-session-start-new.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Commits: feat(webui) for code, test(webui) for tests, docs(webui) for the guide, docs(dev) for requirements, design, report and prompt move"
    - "Then push and stop"
  files:
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-02)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/services/activity.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified (FR-04)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-04)" }
    - { path: "ai/webui/doc/guide-webui.md", content: "modified (FR-05)" }
    - { path: "dev/requirements/requirements-7d400678-web-gui.md", content: "modified (FR-05, version 1.5)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-05, version 1.34)" }
    - { path: "tests/webui/test_webui_project_session_start_new.py", content: "new (V1 to V9)" }
    - path: "dev/reports/report-41d4378e-webui-project-session-start-new.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, V1 to V9, M1 to M10, smoke S1 to S4); 4.0 Governance checks;
        5.0 Deviations and judgement calls; 6.0 Observations and Questions
        for the planner; 7.0 Session branch, starting commit and commit
        hashes. Version History row 1.0. No placeholders.

success_criteria:
  - "FR-01 to FR-05 met; V1 to V9 pass; M1 to M10 each fail their tests; smoke S1 to S4 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit by another session follows (P02.10.1); then an operator live check in solax-modbus."
```

Copyright (c) 2026 William Watson. MIT License.
