Created: 2026 December 7

```yaml
prompt_info:
  id: "prompt-b93e1a9b"
  task_type: "code_generation"
  source_ref: "change-b93e1a9b"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-07"
  iteration: 1
  coupled_docs:
    change_ref: "change-b93e1a9b"
    change_iteration: 1

context:
  purpose: >
    Complete work item 2c of the web GUI: proposals and edits in the
    Documents screen, a writer lock, the operator decisions of 2026-12-07
    on proposals, and the 2c defects and open points. Record the decisions
    in design-7d400678 v1.8 first. Web GUI work item 2c2.
  integration: >
    Amendment 1: a first session stopped on an existing test after
    implementing FR-01 to FR-07, FR-09 (server side), FR-10 and FR-14 on
    branch claude/happy-tesla-jkwk0z (commits 6978f07, 6759502, 3868942,
    e3f447c; report-b93e1a9b v1.0 §1.0 to §6.0 describe the state). Continue
    from that branch: create your session branch from
    origin/claude/happy-tesla-jkwk0z, keep its commits, read its report
    first, and complete what it lists as not done. Do not redo the design
    text. Read before editing: ai/webui/src/services/writer.py,
    ai/webui/src/chat/proposals.py, runner.py, sessions.py, context.py,
    services/documents.py, ai/core/src/docs.py, server.py, the plugins
    docs/ and items/ (screen.js, plugin.yaml), static/app.js (screen api,
    openPlannerSession), chat.js (proposalCard, proposalActions, act),
    split.js, app.css. Tests: tests/webui/ (test_webui_proposals.py,
    proposal_support.py, test_webui_documents.py, test_webui_screens.py,
    test_webui_chat_actions.py, fixture_project.py), tests/core/. Every
    existing assertion must keep passing unchanged, except those named in
    constraints; before changing a function, read its existing tests.
    Earlier reports and audits: dev/reports/report-22173e83-*.md §5.0,
    §6.0; dev/audit/audit-22173e83-verification-2026-12-07.md §6.4 F-01,
    §6.5 (P5); audit-fba779c0 §6.4 F-01; audit-b82c3087 F-01;
    audit-ea3a0388 F-01 (all under dev/audit/ or dev/audit/closed/).
  knowledge_references:
    - "dev/change/change-b93e1a9b-webui-documents-proposals.md"
    - "dev/issue/issue-b93e1a9b-webui-documents-proposals.md"
    - "dev/reports/report-b93e1a9b-webui-documents-proposals.md v1.0 (on branch claude/happy-tesla-jkwk0z)"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-04-02, FR-05-02 to FR-05-05, NFR-05"
    - "dev/design/design-7d400678-web-gui.md §5.2, §7.2, §7.3, §8.2"
    - "dev/task.md row 7d400678 (the 2c points)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change the engine, approve.py, the checkers, governance documents, the manifest, the templates, planner-profile.yaml, the Dashboard plugin, Overwatch, READMEs, dev/requirements/ or dev/task.md. In ai/core/ change only docs.py (FR-10). In dev/design/ change only design-7d400678, and only with deliverable.design_text (already applied in 6978f07)."
    - "Existing tests that describe behaviour this item changes by operator decision may be changed, and only as needed: (a) assertions that the decision on a proposal is sent as a system message (test_webui_proposals.py T10, T11 and any other) change to the FR-05 form; (b) a test that links the project session to a new work item moves its accept to a new session or asserts that the project session is not linked (FR-04); (c) an existing CSS assertion of test_webui_screens.py only where a layout fix of FR-11 to FR-13 requires it; (d, amendment 1) in test_webui_screens.py, test_b82_t9_docs_screen's 'api.post not in text' becomes an assertion that every api.post call of the Documents screen targets /api/proposals/, /api/docs/<uuid>/<kind> or the chat messages route (through openPlannerSession), and any other static assertion on docs/screen.js or items/screen.js only where FR-08 to FR-13 require it, keeping its intent (no innerHTML, no service data as HTML, the /api/docs/ reads, params.path, the state refresh, the labels it names). Name each changed assertion and its reason in report §2.0. No other existing assertion changes."
    - "CON-08: approvals.yaml is never written. CON-09: the planner's tools are unchanged; every project file write is an operator action (accept or Edit directly)."
    - "P00.14: closed documents are shown read-only: no Edit directly, no Ask planner to revise, no proposal for them."
    - "NFR-05: session files append-only; every project file write through the writer (write_atomic, linter, undo)."
    - "NFR-02 unchanged. Blocking work off the event loop (asyncio.to_thread)."
    - "Front end: no inline style attribute, no inline script, no external library; text through textContent."
    - "Governance changes are limited to the design text, revising the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/claude/happy-tesla-jkwk0z (amendment 1); record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Fourteen requirements with the tests under testing.unit_tests. Docstrings and comments of new or changed code name change-b93e1a9b. FR-01 to FR-07, the server side of FR-09, FR-10 and FR-14 are implemented on the base branch; keep them, and change them only as amendment 1 states."
  requirements:
    functional:
      - "FR-01 (writer lock, audit-22173e83 F-01) writer.py holds one process-wide threading.Lock from the start of an accept's or a direct edit's validation against the current workspace, through the writes and the linter run, to the end of the undo or the success. ChatService.accept performs its second validation inside that lock (pass a callable or move the validation into the writer). A second accept or edit in any session waits; it is never refused for the lock."
      - "FR-02 (proposal listing) GET /api/proposals?state=pending[&uuid=<8 hex>][&path=<document path>] returns {proposals: [{id, session, doc, op, uuid, group (for op group), path (the target document for op group), summary, fields, groups, origin (planner | operator), time}]} across all sessions, newest first, read from the visible events (pending only, superseded and decided excluded). Off the loop."
      - "FR-03 (edit before accepting, FR-04-02) POST /api/proposals/{id}/edit {session, fields?, groups?}: the proposal must be pending (404, 409 as accept); the edited values replace the proposal's fields and groups as given (YAML-derived objects), are validated as FR-02 of change-22173e83 (400 with every problem), and are recorded as a new proposal event with origin operator and summary 'Edited by the operator: <original summary>' that supersedes the original (a decision event superseded). Responds with the new proposal and the view. Accept and reject work on it as on any proposal. Amendment 1: the body may also carry format: 'yaml' with fields and each groups value as YAML text, parsed on the server (400 naming the part), as the base branch implements."
      - "FR-04 (project session not linked) Accepting a new-work-item proposal links the session to the uuid only when the session's kind is new. From the project session or an item session, nothing is linked; ChatService.open_item(uuid) then creates item-<uuid> as before. The accept response says which session, if any, was linked."
      - "FR-05 (decision line in the next operator message) context.build no longer sends a decision as a system message. The decision lines ('Proposal p-.. accepted: <path>' or 'rejected: <reason>') between two operator messages are put, one per line and in order, at the start of the content of the next operator message, followed by a blank line; a decision after the last operator message is put at the start of the request's last operator message only if it comes before it in time, else it waits for the next one. Superseded decisions are not sent (as in 2c1). The rejection message of reject (FR-08 of change-22173e83) already names its proposal, so its own decision line is not repeated in it."
      - "FR-06 (message actions supersede proposals) When delete, edit or regenerate hides a reply group, every pending proposal recorded in that group (proposal events between the group's first and last event, or recorded by a tool call of a hidden message) gets a decision event superseded with reason 'Its reply was removed.'. Decided proposals are left as they are."
      - "FR-07 (regenerate records model and profile, audit-fba779c0 F-01) When regenerate runs with a model or profile different from the session entry's, the entry is updated and a settings event {model, profile} (only the changed keys) is appended, so the pickers, the Model tab and a rebuilt index name what wrote the reply. SETTING_KEYS gains model; rebuild applies it as it applies profile."
      - "FR-08 (Documents screen: proposals, FR-05-03) The Documents list shows pending new-document proposals as rows marked 'Proposed' (kind, title or summary, 'new work item' or the uuid), above the documents. Selecting one shows the whole proposed document in the details area in the screen's structured form, highlighted as proposed. The details of a document with pending revisions show each revision next to the current group (current and proposed, the proposed one highlighted). Each proposal has Accept, Edit (YAML text area per proposed group, then Save, which calls FR-03), and Reject with a reason, with the card's rules (linter error shown, proposal kept pending). Data: FR-02; refreshed on the state event and after each action."
      - "FR-09 (Ask planner to revise and Edit directly, FR-05-04, FR-05-05) Each group (and the root fields as 'fields') of an open, not closed document has: Ask planner to revise, which asks for a short note and posts 'Please revise the <group> group of <path>: <note>' to the work item's planner session (openPlannerSession, then the messages route), showing the chat region; and Edit directly, a YAML text area with the group's current value (for fields: the non-generated root fields only) and Save. Save posts POST /api/docs/{uuid}/{kind} {path, group, value: <YAML text>}: parse (400 with the parse problem), validate (400 with every problem), write through the writer (FR-01 lock, version_history entry 'Edited directly (operator)', FR-07 status reset of change-22173e83, linter and undo: 422 with the first error). Amendment 1: a direct edit replaces the group with the value given (for fields: the non-generated root fields; generated ones are kept), because the operator edits the whole current value; a key removed in the text area is removed from the document. Proposals and proposal edits keep the key-by-key merge of change-22173e83. Responds with the new view, warnings and the status reset notice. No session event."
      - "FR-10 (documents without YAML, public parse helper) ai/core/src/docs.py gains a public parse(text) -> (mapping | None, problem | None) with the rules of services/documents._parse, which documents._parse then calls (behaviour unchanged). A document without a YAML block is listed and viewed with notice 'No YAML block: shown as text.' and error null, and the details show its text read-only as information, not as a parse error. A YAML block that does not parse stays an error, as today."
      - "FR-11 (late view response, audit-b82c3087 F-01) The Documents screen ignores a view response that does not belong to the currently selected row (request token or the selected path compared on arrival). Amendment 1: the Work items screen draws its details from the list response, so it applies a list response only when it belongs to the latest list request (request token)."
      - "FR-12 (details heading, centred row, table header) In Work items and Documents, the details heading (title line with the selection's name and actions) stays visible while the details area scrolls. When the details open or the selection changes, the selected row is scrolled so that it is centred in the shrunken list where the list allows it. Rows scrolled under the sticky table header do not show above or through it (header opaque and above the rows)."
      - "FR-13 (short windows, audit-ea3a0388 F-01) In windows down to 600 px high, at every chat divider position and list share, with and without a selection, in both layouts, every part of a list screen ends at or above the context panel's bottom, and the last list row and the last details card can be scrolled fully into view (the measurement of change-ea3a0388)."
      - "FR-14 (design v1.8) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.8 (proposal decisions)'. Done on the base branch (6978f07)."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "Writer as the single locked write path; proposal listing and edit in chat/proposals.py and runner.py; direct edits in a documents route; screen sections in the docs and items plugins."
  components:
    - name: "writer"
      type: "module"
      purpose: "Locked validate-write-lint-undo path for accepts and direct edits"
      interface:
        inputs: [{ name: "project_root, manifest, change, validate", type: "path, Manifest, dict, callable", description: "proposal or direct edit" }]
        outputs: { type: "dict", description: "{path, written, warnings, status_reset}" }
        raises: ["WriteError(status, message, findings)"]
      logic: ["lock; validate; write; lint; undo on ERROR; unlock"]
  dependencies:
    internal: ["docs", "manifest", "atomic", "stages", "services.documents", "chat.proposals", "chat.sessions"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): the audit-22173e83 P2 sequence (accept A refused by the linter after 1 s; accept B of the issue in another session meanwhile); also an accept and a direct edit of one document at once", expected: "B's revision kept after A's undo; B waited (start after A's end); both edits applied or one refused cleanly; no lost write" }
    - { scenario: "T2 (FR-02): pending proposals in three sessions, one superseded, one decided; filters uuid and path", expected: "only pending ones, newest first, with session, group and path; filters applied" }
    - { scenario: "T3 (FR-03): edit a pending proposal (objects and YAML text); invalid edit; edit a decided one; accept the edited one", expected: "new proposal origin operator, original superseded; 400 listing problems; 409; written with the edited values" }
    - { scenario: "T4 (FR-04): new-work-item accept from the project session, an item session and a new session", expected: "only the new session linked; open_item creates item-<uuid> for the other two" }
    - { scenario: "T5 (FR-05): build() with decisions before, between and after operator messages; a rejection", expected: "no system message for decisions; lines at the start of the next operator message in order; rejection not repeated" }
    - { scenario: "T6 (FR-06): delete, edit and regenerate of reply groups holding a pending and a decided proposal", expected: "the pending one superseded with the reason; the decided one unchanged" }
    - { scenario: "T7 (FR-07): regenerate with another model and profile, then index.json deleted", expected: "entry and rebuilt entry name the new model and profile; settings event in the file" }
    - { scenario: "T8 (FR-09): direct edit valid; a key removed in the value; YAML that does not parse; invalid group; linter ERROR; closed document; approved change", expected: "written with version entry; the key removed from the document; 400; 400; 422 undone; 409; status reset notice" }
    - { scenario: "T9 (FR-10): docs.parse on valid, missing and broken blocks; view of a document without a YAML block", expected: "same results as documents._parse before; notice and error null for the missing block; existing view tests unchanged" }
    - { scenario: "T10 (routes): GET /api/proposals, POST edit, POST /api/docs/{uuid}/{kind} without token; with a bad body", expected: "403; 400 with field" }
    - { scenario: "T11 (FR-08, FR-09): static checks of docs/screen.js", expected: "Proposed rows, Accept, Edit, Reject, Ask planner to revise, Edit directly; posts only to the routes of constraint (d); no inline style or script" }
    - { scenario: "T12 (FR-11): static checks of docs/screen.js and items/screen.js", expected: "a view response applied only for the selected row; a list response only for the latest request" }
    - { scenario: "T13 (FR-12, FR-13): static CSS checks", expected: "sticky details heading; opaque table header above the rows; the rules the measurement shows to be needed for short windows" }
    - { scenario: "T14 (FR-04, FR-05): the accept response names the linked session; the rejection reply's request", expected: "linked only for kind new; no system decision line in the provider's messages" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit, at the base branch head: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T14 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), fixture project with the 2c1 stub planner, light and dark: a proposed new document in the Documents list, opened, edited, accepted; a revision shown next to the current group, accepted with a status reset notice; Reject with a reason; Ask planner to revise opens the item session and sends the note; Edit directly with a linter ERROR (kept, error shown) and a valid save; a document without a YAML block shown as text; a late view response ignored (delay one response); details heading visible while scrolling; the selected row centred; no row visible above the table header. Layout matrix (change-ea3a0388 method): windows 1440x900 and 1280x600, chat 0.15, 0.45 and 0.85, list share 0.15, 0.45, 0.85, both layouts, with and without a selection, both screens: every part at or above the panel bottom, last row and last card fully scrollable into view. No console message other than specified 4xx responses. Record each step and the matrix in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) no writer lock: T1 fails. (M2) listing includes superseded proposals: T2 fails. (M3) edit does not supersede the original: T3 fails. (M4) the project session is linked: T4 fails. (M5) decisions sent as system messages: T5 fails. (M6) message actions leave proposals pending: T6 fails. (M7) regenerate records nothing: T7 fails. (M8) direct edit without undo on ERROR: T8 fails. (M9) missing block reported as an error: T9 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-b93e1a9b-webui-documents-proposals.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) and fix(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace '2026-12-07 (v1.7).' with
        '2026-12-07 (v1.7 and v1.8).'
    (b) §7.3, Accept bullet: replace 'record the git change' with 'leave
        the changed file for the Git screen of increment 3 (v1.8)', and
        replace 'renames the session to it and links the task-register row
        (FR-06-01, FR-10-06).' with 'links a new session to it with a
        `settings` event (v1.8: sessions are never renamed, NFR-05; the
        project session and item sessions are not linked) and, from
        increment 4, links the task-register row (FR-06-01, FR-10-06). All
        accepts and direct edits run under one writer lock (v1.8).'
    (c) §8.2: at the end of the paragraph that begins 'Message actions
        (v1.7, FR-03-06):', add the sentences: 'Removing a reply group
        supersedes the pending proposals recorded in it (v1.8). Decisions
        on proposals reach the model at the start of the next operator
        message, not as system messages (v1.8).'
    (d) Version History: add the row
        '| 1.8 | 2026-12-07 | §7.3 new work items link a new session, never rename it; the project session is not linked; files left for the Git screen; one writer lock; §8.2 message actions supersede proposals; decisions in the next operator message (operator decisions 2026-12-07) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-14; done on the base branch)" }
    - { path: "ai/core/src/docs.py", content: "modified (FR-10)" }
    - { path: "ai/webui/src/services/writer.py", content: "modified (FR-01, FR-09)" }
    - { path: "ai/webui/src/services/documents.py", content: "modified (FR-10)" }
    - { path: "ai/webui/src/chat/proposals.py", content: "modified (FR-02, FR-03, FR-06)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-01, FR-03, FR-04, FR-06, FR-07)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-07)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-05)" }
    - { path: "ai/webui/src/server.py", content: "modified (routes)" }
    - { path: "ai/webui/src/plugins/docs/screen.js", content: "modified (FR-08 to FR-13)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified (FR-11 to FR-13)" }
    - { path: "ai/webui/static/chat.js", content: "modified only if needed (FR-03, FR-04)" }
    - { path: "ai/webui/static/app.js", content: "modified only if needed (FR-09)" }
    - { path: "ai/webui/static/split.js", content: "modified only if needed (FR-12, FR-13)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-08, FR-12, FR-13)" }
    - { path: "tests/webui/, tests/core/", content: "added cases and helpers; existing assertions unchanged except as constraints permit" }
    - path: "dev/reports/report-b93e1a9b-webui-documents-proposals.md"
      content: >
        Revise the base branch's report to v1.1 (amendment 1): keep its
        layout (README.md style, Table of Contents, numbered sections, '---'
        separators, Return to Table of Contents links, Version History,
        copyright line). Sections: 1.0 Summary (complete implementation);
        2.0 Files changed (with every changed existing assertion and its
        reason, including those of the base branch); 3.0 Test results
        (baseline and final counts, T1 to T14, browser smoke steps, layout
        matrix, M1 to M9); 4.0 Governance checks; 5.0 Deviations (the stop of
        v1.0 and its resolution by amendment 1, and any others); 6.0
        Observations, including what the operator should check live in
        GTach; 7.0 Session branches (both), starting commits and all commit
        hashes. Version History row 1.1. Complete in one commit: no
        placeholders.

success_criteria:
  - "FR-01 to FR-14 met; T1 to T14 pass; M1 to M9 each fail their test; layout matrix all inside"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No project file written outside an accept or a direct edit; approvals.yaml never written"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists both branches, starting commits and all hashes"

notes: "Work item 2c2 of the web GUI, completing increment 2c. Amendment 1 (2026-12-07), after the first implementing session stopped on test_b82_t9_docs_screen (branch claude/happy-tesla-jkwk0z, back end done): permission for the Documents screen's posts and related static assertions; continue on that branch; direct edit replaces the group; Work items list request token; YAML text in proposal edits; report v1.1. The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in GTach before closure. Work item 2d (approvals) follows."
```

Copyright (c) 2026 William Watson. MIT License.
