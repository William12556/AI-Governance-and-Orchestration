Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-d94195f2"
  task_type: "code_generation"
  source_ref: "change-d94195f2"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-d94195f2"
    change_iteration: 1

context:
  purpose: >
    Let the operator archive, restore and permanently delete chat sessions
    in the web GUI (operator request R-07, operator decisions 2026-12-17).
  integration: >
    Base: origin/main at or after the merge of change-fede76db and the
    commit that adds this prompt. Read first: ai/webui/src/chat/sessions.py
    (SessionStore, SETTING_KEYS, update, list, _entry_from_events,
    rebuild_index, _write_index); ai/webui/src/chat/runner.py (list_sessions,
    entry, view, running, _acting, item_status, open_item);
    ai/webui/src/chat/proposals.py (annotate); ai/webui/src/chat/reviews.py
    (annotate, OPEN); ai/webui/src/services/items.py (the closed flag of an
    item); ai/webui/src/server.py (the chat session routes, guarded,
    json_body); ai/webui/static/chat.js (session list, header bar, act,
    runBusy, loadList, openSession, state handler); ai/webui/static/app.css;
    dev/design/design-7d400678-web-gui.md §8.0, §9.1;
    tests/webui/test_webui_chat_actions.py and
    tests/webui/test_webui_model_tab_roles.py (route and static test styles).
  knowledge_references:
    - "dev/change/change-d94195f2-webui-session-archive-delete.md (rational.requirements FR-01 to FR-06 are normative)"
    - "dev/issue/issue-d94195f2-webui-session-archive-delete.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; actions through runBusy; confirmation with window.confirm."
    - "Security: both POST routes under the existing middleware (token, cookie, Origin, Host); the session id validated with sessions.valid_id; only files under ai/chat/sessions/ deleted, and only <id>.jsonl of a valid id."
    - "Docstrings and comments of changed code name change-d94195f2 and the FR id; each changed file's module docstring or header comment gains a change-d94195f2 paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-06 as written in change-d94195f2 rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 sessions.py: add 'archived' to SETTING_KEYS. update(id, {'archived': True}) records {type: settings, archived: true}; update(id, {'archived': None}) records {archived: null} and removes the key from the entry. list(query=None, archived=False): archived=False leaves out entries with archived true; archived=True gives only those. A settings event does not change last use (existing rule)."
      - "FR-02 sessions.py: remove(session_id) under the store lock: KeyError for an unknown session; ValueError('not archived') when the entry is not archived; otherwise unlink path(session_id) (missing_ok) and write the index without the entry. Returns the removed id."
      - "FR-03 runner.py: archive(session_id, archived: bool) and remove(session_id), blocking (run in a worker thread from the routes). Checks, in this order, each a RequestError: unknown id or unknown entry -> 404; session_id in self.running or self._acting -> 409 'A reply of this session is running'. For archive true and remove: PROJECT -> 409 'The Project session cannot be archived or deleted'; entry uuid of a work item that exists and is not closed (items_service, as item_status finds it) -> 409 'The session belongs to the open work item <uuid>'; a pending proposal (proposals.annotate state pending) -> 409 'Decide or reject the pending proposal <p-id> first'; an open review (reviews.annotate state open) -> 409 'Approve or close the open review <r-id> first'. remove additionally: not archived -> 409 'Archive the session first'. On success publish('state', {'areas': ['chat']}). list_sessions(query, archived=False) passes archived through and adds the Project placeholder only when archived is False."
      - "FR-04 server.py: POST /api/chat/sessions/{id}/archive body {archived: bool} (400 field archived otherwise) -> the entry; POST /api/chat/sessions/{id}/remove -> {removed: id}; GET /api/chat/sessions accepts archived=1. Same error mapping as the other chat routes."
      - "FR-05 chat.js: in the conversation bar, after the title and status, a header action area. For the open session (from state.view.session): Archive when not archived and id !== 'project'; Restore and Delete permanently when archived. Confirm texts as in the change. Archive and Delete permanently then openSession('project') and loadList(); Restore reloads the session and the list. A refusal: showComposerError('<Action>: <message>'). No action is shown while state.view.reply is set. In the Sessions pane header, an 'Archived' toggle button (aria-pressed) switches loadList to ?archived=1 and back; the search applies to the list shown; the Project session is not shown in the archived list. app.css: only the classes the new elements need."
      - "FR-06 design-7d400678: §8.0 chat region: ' The conversation header offers Archive for a session other than the Project session, and Restore and Delete permanently for an archived one, each confirmed; the Sessions pane has an Archived toggle (change-d94195f2).' §9.1 sessions: ' A session can be archived (a settings event archived: true; hidden from the session list, its file kept) and restored (archived: null). An archived session can be deleted permanently: its file and index entry are removed; this is the one exception to NFR-05. Archive and delete are refused for the Project session, a session linked to an open work item, a session with a pending proposal or an open review, and while a reply runs (change-d94195f2).' Version History row '| 1.19 | 2026-12-17 | §8.0, §9.1 session archive, restore and permanent delete (change-d94195f2; operator request R-07) |'; amend the Status line. No other design text."
    technical:
      language: "Python; JavaScript (ES modules); CSS; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat/ and ai/webui/static/"]

design:
  architecture: "No new module. One settings key and one method in SessionStore, two methods in ChatService, two routes and a query parameter, header actions and a toggle in the chat region."
  components:
    - name: "SessionStore.remove"
      type: "Python method (ai/webui/src/chat/sessions.py)"
      purpose: "Delete an archived session's file and index entry (FR-02)"
      interface:
        inputs: [{ name: "session_id", type: "str", description: "a valid session id" }]
        outputs: { type: "str", description: "the removed id" }
        raises: ["KeyError (unknown)", "ValueError (not archived)"]
      logic: ["under the lock: get entry; check archived; unlink <id>.jsonl; write the index without the entry"]
    - name: "ChatService.archive and ChatService.remove"
      type: "Python methods (ai/webui/src/chat/runner.py)"
      purpose: "Refusals and the store calls (FR-03)"
      interface:
        inputs:
          - { name: "session_id", type: "str", description: "session id" }
          - { name: "archived", type: "bool", description: "archive (true) or restore (false); archive only" }
        outputs: { type: "dict", description: "the entry (archive) or {removed: id} (remove)" }
        raises: ["RequestError 404 or 409 with the FR-03 messages"]
      logic: ["checks in the FR-03 order; store.update or store.remove; publish state chat"]
  dependencies:
    internal: ["chat.sessions", "chat.runner", "chat.proposals", "chat.reviews", "services.items", "server"]
    external: []

testing:
  unit_tests:
    - { scenario: "V1 (FR-01): archive a new session, then list()", expected: "the session is not listed; list(archived=True) lists it; the file gained one settings line and no other line changed" }
    - { scenario: "V2 (FR-01): restore it; and rebuild_index after deleting index.json in both states", expected: "listed again after restore; the rebuilt index has archived true after archive and no archived key after restore" }
    - { scenario: "V3 (FR-02): remove an archived session; remove a session that is not archived; remove an unknown id", expected: "the file and entry are gone; ValueError and the file unchanged; KeyError" }
    - { scenario: "V4 (FR-03): archive and remove the Project session", expected: "409 with the Project message; nothing written" }
    - { scenario: "V5 (FR-03): a session linked to an open work item, and to a closed one", expected: "open: 409 naming the uuid; closed: archived" }
    - { scenario: "V6 (FR-03): a session with a pending proposal, and with an open review", expected: "409 naming the p-id, then the r-id; after the proposal is decided, archive succeeds" }
    - { scenario: "V7 (FR-03): a session with a running reply (running set)", expected: "409 for archive, restore and remove" }
    - { scenario: "V8 (FR-04): the routes through server.create_app: archive true, list with archived=1, restore, archive again, remove; and archive with archived 'yes' (string)", expected: "200 bodies as specified; the archived list holds the session; 400 field archived for the string; a state event of area chat published per success" }
    - { scenario: "V9 (FR-04): both POST routes without the token, without the cookie, with a foreign Origin; and with an invalid id '../x'", expected: "403 or 401 as the other routes; 404 for the invalid id; no file changed or removed" }
    - { scenario: "V10 (FR-05): static check of chat.js", expected: "Archive, Restore, Delete permanently and the Archived toggle present; the two confirm texts; window.confirm before each POST; the POST paths /archive and /remove; no action while a reply runs" }
  edge_cases:
    - "Archiving the session that is open: the Project session opens afterwards."
    - "An archived item session of a closed work item opened again through Work items (openItem): it opens and shows Restore."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; V1 to V10 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) 'archived' not in SETTING_KEYS: V2 fails. (M2) list() does not filter archived: V1 fails. (M3) remove() without the archived check: V3 fails. (M4) the Project refusal removed: V4 fails. (M5) the open work item refusal removed: V5 fails. (M6) the pending proposal refusal removed: V6 fails. (M7) the running refusal removed: V7 fails. (M8) the archived body check removed: V8 fails. (M9) window.confirm removed before the remove POST: V10 fails. Record results."
    - "Smoke (headless Chromium, as audit-b5ecda1f §5.3, stub providers): (S1) a new session: Archive, confirm; it leaves the list and the Project session opens; (S2) the Archived toggle lists it; open it: Restore and Delete permanently shown; Restore brings it back; (S3) archive again, Delete permanently, confirm: it is gone from both lists and its file is removed; (S4) the Project session shows no Archive. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-d94195f2-webui-session-archive-delete.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: docs(dev) for the design text, feat(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-04)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-05)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-05, only the new classes)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-06 only)" }
    - { path: "tests/webui/test_webui_session_archive.py", content: "new (V1 to V10)" }
    - path: "dev/reports/report-d94195f2-webui-session-archive-delete.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, V1 to V10, M1 to M9, smoke S1 to S4); 4.0 Governance checks;
        5.0 Deviations; 6.0 Observations; 7.0 Session branch, starting commit
        and all commit hashes. Version History row 1.0. Complete in one
        commit: no placeholders.

success_criteria:
  - "FR-01 to FR-06 met; V1 to V10 pass; M1 to M9 each fail their tests; smoke S1 to S4 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Change 2 of 2 (operator decisions 2026-12-17). Starts after change-fede76db is merged (both change chat.js). The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows (P02.10.1); then an operator live check in solax-modbus."
```

Copyright (c) 2026 William Watson. MIT License.
