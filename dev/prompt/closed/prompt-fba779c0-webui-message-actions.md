Created: 2026 December 7

```yaml
prompt_info:
  id: "prompt-fba779c0"
  task_type: "code_generation"
  source_ref: "change-fba779c0"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-07"
  iteration: 1
  coupled_docs:
    change_ref: "change-fba779c0"
    change_iteration: 1

context:
  purpose: >
    Add message actions to the planner chat (operator messages: edit,
    delete; planner messages: copy, regenerate, delete) on append-only
    session files, and a settings event so a rebuilt index keeps session
    settings and titles. Record the rules in design-7d400678 v1.7 first.
    Web GUI work item 2b2b.
  integration: >
    State: main 49d0e78 or later (2b2a merged). Read before editing:
    ai/webui/src/chat/sessions.py (SessionStore read_events, _append_line,
    append, update, replace_profile, create, rebuild_index,
    _entry_from_events, _counts; new_title, title_from_message),
    runner.py (ChatService start, _run, view, entry, settings,
    change_profile, running, publish), context.py (build, to_openai,
    _paired), server.py (_add_chat_routes, guarded), static/chat.js
    (renderEvents, onMessage, sendMessage, composer input, pendingFor),
    static/app.css. Tests: tests/webui/chat_support.py (StubProvider,
    text_reply, tool_reply), test_webui_chat_services.py,
    test_webui_chat_routes.py, test_webui_chat_settings.py,
    test_webui_screens.py. Every existing assertion must keep passing
    unchanged; check the existing tests of each function before changing
    it (for example T6 index rebuild and message counts, T9 replies).
  knowledge_references:
    - "dev/change/change-fba779c0-webui-message-actions.md"
    - "dev/issue/issue-fba779c0-webui-message-actions.md"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-03-06, NFR-05"
    - "dev/design/design-7d400678-web-gui.md §8.2, §9.1, §14.0"
    - "dev/audit/audit-b6ea5352-verification-2026-12-07.md O-04 (on branch claude/focused-mayer-63h3vu if not yet on main)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine, approve.py, the checkers, governance, the manifest, planner-profile.yaml, other plugins, Overwatch, READMEs, dev/requirements/ or dev/task.md. In dev/design/ change only design-7d400678, and only with the text of deliverable.design_text."
    - "NFR-05: no session file is rewritten, truncated or renamed; removal and settings are new events. index.json only through write_atomic."
    - "CON-08, CON-09 unchanged: no tool added; nothing written on behalf of the model."
    - "NFR-02 unchanged: no key value in any response, event, file or log."
    - "Blocking work off the event loop (asyncio.to_thread), as change-6f872f37 established."
    - "Front end: no inline style attribute, no inline script, no external library."
    - "Governance changes are limited to the design text, creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Eight requirements with the tests under testing.unit_tests. Docstrings and comments of new or changed code name change-fba779c0."
  requirements:
    functional:
      - "FR-01 (event ids) Every new event of type message or error gets id 'e-<8 hex>' (secrets.token_hex(4)) when appended. An event read without an id gets 'l<n>', n its line number in the file (1-based, counting every line, including skipped ones). read_events returns events with their ids; ids are unique in a session."
      - "FR-02 (delete event and visibility) A delete event {type: delete, ids: [<id>, ...], time} hides the named events. SessionStore.visible(session_id) returns (events without delete and settings events and without hidden events, warnings). The session view (ChatService.view), the request (context.build input) and the entry's message count use only visible events; the count after a delete is recomputed from the visible events. Deleted events stay in the file."
      - "FR-03 (reply groups and delete) The reply group of an operator message is the visible message and error events after it up to the next visible operator message. POST /api/chat/sessions/{id}/delete {event: <id>}: for an operator message, delete it and its reply group; for any other visible message or error event, delete the reply group that contains it (from after the preceding operator message, or from the session start, up to the next operator message). 404 for an unknown or hidden id, 409 while a reply runs. Responds with the new view."
      - "FR-04 (edit) POST /api/chat/sessions/{id}/edit {event: <id>}: the event must be a visible operator message (400 otherwise, 404 unknown, 409 running); delete it and every later visible message and error event; respond {content: <its text>, view}. The chat puts the text into the composer input, replacing what is there only after a confirmation when the input is not empty."
      - "FR-05 (regenerate) POST /api/chat/sessions/{id}/regenerate {model?, profile?}: the last visible operator message must exist (400 otherwise; 409 running); delete the reply group after it (if any) and start a new reply on the visible history without appending a new operator message, with model and profile chosen as POST .../messages does. Respond 202 {reply} like .../messages; the reply streams with chat.delta and ends with chat.message as today. Refactor ChatService.start so the reply part is shared, without changing its behaviour."
      - "FR-06 (settings events) SessionStore appends {type: settings, <key>: <value>, time} to the session file whenever update() changes custom or max_rounds (a None value is recorded as null and means removed), whenever replace_profile() changes a session's profile (key profile), and whenever a new session's title is set from its first operator message (key title). rebuild_index applies, in file order: user messages set model and profile as append() does; settings events set or remove their keys; the title of a new session is the last settings title, else 'New session <date time>' from its created time; the message count uses visible events. An item session title stays as today (restored on open)."
      - "FR-07 (message actions in the chat) Each visible operator message shows Edit and Delete; each reply group shows, on its last assistant message, Copy (the text of that message, navigator.clipboard.writeText; a short 'Copied' state), Delete and, for the last reply group only, Regenerate. Delete asks for confirmation naming what is removed ('this message and its reply' or 'this reply'). Actions are hidden while a reply of the session runs. After an action the view, the session list and the context indicator refresh."
      - "FR-08 (design v1.7) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.7 (message actions, settings events)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/chat/ and ai/webui/static/"]

design:
  architecture: "Event-sourced session view inside SessionStore; three routes in _add_chat_routes; action buttons in chat.js."
  components:
    - name: "SessionStore"
      type: "class"
      purpose: "Ids, visible events, delete and settings events, rebuild from events"
      interface:
        inputs: [{ name: "session_id, event ids", type: "str", description: "as routes give them" }]
        outputs: { type: "list[dict]", description: "visible events with ids" }
        raises: ["KeyError", "ValueError"]
      logic: ["ids on append; l<n> on read; delete hides; settings applied on rebuild"]
  dependencies:
    internal: ["atomic.write_atomic", "context", "runner"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): new events, a file written before this change, a file with a skipped line", expected: "e-<8 hex> ids on new events; l<n> on old ones with n the line number counting the skipped line; unique ids" }
    - { scenario: "T2 (FR-02): delete event naming two ids", expected: "hidden in visible(), the view and the request; count recomputed; file only appended (prefix byte-identical)" }
    - { scenario: "T3 (FR-03): delete an operator message; a planner message in a tool round; an error event; unknown id; hidden id; running reply", expected: "operator message and its reply group, or the whole group, deleted; 404; 404; 409" }
    - { scenario: "T4 (FR-04): edit the second of three operator messages; edit a planner message", expected: "content returned; it and all later events hidden; 400 for the planner message" }
    - { scenario: "T5 (FR-05): regenerate after a reply; after an operator message without a reply; with no operator message; while running", expected: "old group hidden and a new reply on the same question without a new operator event; reply only; 400; 409" }
    - { scenario: "T6 (FR-06): custom, max_rounds, a profile rename and a first-message title, then index.json deleted", expected: "settings events in the file; the rebuilt entry has the same custom, max_rounds, profile, title and visible count" }
    - { scenario: "T7 (FR-02): build() input after a delete inside a tool round", expected: "no tool result without its call in the request" }
    - { scenario: "T8 (FR-07): static checks of chat.js and app.css", expected: "Edit, Delete, Copy, Regenerate present; clipboard use; confirmation; no inline style or script" }
    - { scenario: "T9 (routes): delete, edit, regenerate without token; with a bad body", expected: "403; 400 with field" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T9 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), fixture project with the 2b1 stub provider, 1440x900, light and dark: edit, delete (operator message and reply), copy (clipboard permission granted), regenerate the last reply, actions hidden while a reply runs, index.json deleted and settings and title shown again after reload; no console message. Record each step in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) old events get no derived id: T1 fails. (M2) visible() ignores delete events: T2 fails. (M3) deleting an operator message keeps its reply group: T3 fails. (M4) edit keeps later events: T4 fails. (M5) regenerate appends a new operator message: T5 fails. (M6) rebuild ignores settings events: T6 fails. (M7) count not recomputed after a delete: T2 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-fba779c0-webui-message-actions.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: docs(dev) for the design text (first), feat(webui) for code, test for tests, docs(dev) for the report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace '2026-12-04 (v1.4 to v1.6).' with
        '2026-12-04 (v1.4 to v1.6) and 2026-12-07 (v1.7).'
    (b) §8.2: after item 3 of the numbered list, add this paragraph:
        'Message actions (v1.7, FR-03-06): every message and error event
        has an id (e-<8 hex>; events written before v1.7 take l<line
        number>). A delete event hides the events it names from the view,
        the message count and later requests. The reply group of an
        operator message is the events after it up to the next operator
        message. Deleting a planner message deletes its reply group;
        deleting an operator message deletes it and its reply group;
        editing deletes it and everything after it and returns its text to
        the input; regenerating deletes the last reply group and runs a new
        reply on the same operator message. Copy is done in the browser.
        No action is offered while a reply runs.'
    (c) §9.1, row ai/chat/sessions/<id>.jsonl: replace 'One JSON event per
        line: `message`, `proposal`, `decision`, `review`, `card`' with
        'One JSON event per line: `message`, `error`, `delete`, `settings`,
        `proposal`, `decision`, `review`, `card`'. After the bullet
        'Sessions are append-only: ...' add the bullet: '- A `delete` event
        hides events; a `settings` event records changes of Custom
        Parameters, the tool round limit, the profile and the title, so a
        rebuilt `index.json` keeps them (v1.7). Deleted text leaves the
        file only when the session is archived.'
    (d) §14.0, row 2: replace '2b2 settings drawer, project profiles,
        model load and unload, message edit, delete and regenerate)' with
        '2b2 settings drawer, project profiles, model load and unload,
        message edit, delete and regenerate; v1.7: 2b2 as 2b2a settings
        drawer with the 2b1 live-check points and 2b2b message actions with
        settings events; the composer reasoning level deferred to the task
        register)'.
    (e) Version History: add the row
        '| 1.7 | 2026-12-07 | §8.2 message ids, delete events, reply groups, edit and regenerate; §9.1 `error`, `delete` and `settings` events; §14.0 work item 2b2 as 2b2a and 2b2b, reasoning level deferred (operator decisions 2026-12-07) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-08)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-01, FR-02, FR-06)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-02 to FR-05)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified only if needed (FR-02)" }
    - { path: "ai/webui/src/server.py", content: "modified (routes)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-07)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-07)" }
    - { path: "tests/webui/", content: "added cases and helpers; existing assertions unchanged" }
    - path: "dev/reports/report-fba779c0-webui-message-actions.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final counts, T1 to T9,
        browser smoke steps, M1 to M7); 4.0 Governance checks; 5.0
        Deviations (or 'None'); 6.0 Observations, including what the
        operator should check live in GTach; 7.0 Session branch, starting
        commit and all commit hashes. Complete in one commit: no
        placeholders.

success_criteria:
  - "FR-01 to FR-08 met; T1 to T9 pass; M1 to M7 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged; both checkers 0 errors on dev/"
  - "No session file rewritten (T2)"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch, starting commit and all hashes"

notes: "Work item 2b2b of the web GUI. The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in GTach before closure."
```

Copyright (c) 2026 William Watson. MIT License.
