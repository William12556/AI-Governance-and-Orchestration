Created: 2026 December 8

```yaml
prompt_info:
  id: "prompt-6e97d1c0"
  task_type: "code_generation"
  source_ref: "change-6e97d1c0"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-08"
  iteration: 1
  coupled_docs:
    change_ref: "change-6e97d1c0"
    change_iteration: 1

context:
  purpose: >
    Let the operator review and approve stages in the GUI: Review and
    approve on Work items, a review card in the item's planner session with
    the planner's assessment, and Approve through approve.py. Record the
    rules in design-7d400678 v1.9 first. Web GUI work item 2d, the last of
    increment 2.
  integration: >
    Amendment 1: a first session stopped on two scope conflicts after
    implementing everything else on branch claude/youthful-dirac-zz5iwr
    (commits faf112f design v1.9, 74bf61b, e40aa29, 14ae956;
    report-6e97d1c0 v1.0 describes the state and the two conflicts). That
    branch also holds this amendment. Continue from it: create your session
    branch from origin/claude/youthful-dirac-zz5iwr, keep its commits, read
    the report first, and complete what amendment 1 changes (FR-01, FR-05,
    FR-06, T1, T9, M9). Do not redo the design text. Read before editing:
    ai/engine/src/approve.py (CLI '<uuid> <stage>' from the project root;
    exit 0 with 'approved and committed: ...' on stdout, exit 1 with the
    reason on stderr; records blob hashes of the files on disk; commits
    ai/approvals.yaml alone; a stage without evidence records no hashes)
    and ai/core/src/stages.py (scan, missing entries 'operator approval'
    and 'the approval does not match', stage_blobs, committed_approvals;
    the loop stage completes only when a later stage is complete, so accept
    never becomes current before its own approval). ai/core/src/
    engine_control.py engine_state (status 'ship', task_ref). The
    manifest's stages (approval: change, prompt, accept) and documents
    (approval_status: change proposed to approved). The base branch's
    services/approvals.py, chat/reviews.py, services/items.py
    (approval_stages), status.py, writer.py, chat/tools.py, runner.py,
    context.py, server.py, plugins/items/screen.js,
    plugins/dashboard/screen.js, static/chat.js, static/app.js (initChat
    call), static/app.css. Existing tests checked by the planner before
    this prompt: the exact tool-set assertions test_webui_chat_routes.py:141,
    test_webui_chat_services.py:289, test_webui_chat_settings.py:617-618;
    test_webui_proposals.py T2 (GUI_TOOL_NAMES[-1] == 'propose_document');
    test_webui_services.py test_t7_dashboard_waiting_git_pipeline (exact
    waiting list of a fixture without sessions); test_webui_screens.py
    test_b82_t9_items_links_open_docs (two docLink calls), the app.js
    checks of test_webui_chat_routes.py (import of initChat) and the static
    checks of items/screen.js, chat.js, app.js and dashboard/screen.js (no
    innerHTML, no inline style).
  knowledge_references:
    - "dev/change/change-6e97d1c0-webui-approvals.md"
    - "dev/issue/issue-6e97d1c0-webui-approvals.md"
    - "dev/reports/report-6e97d1c0-webui-approvals.md v1.0 (on the base branch)"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-07, FR-08-02, CON-08, CON-09, NFR-05"
    - "dev/design/design-7d400678-web-gui.md §5.2, §7.4, §8.3, §9.1"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine (approve.py included), the checkers, governance documents, the manifest, the templates, planner-profile.yaml, the Documents plugin, Overwatch, READMEs, dev/requirements/ or dev/task.md. In dev/design/ change only design-7d400678, and only with deliverable.design_text (applied on the base branch in faf112f)."
    - "Existing tests: (a) assess_approval is added to tools.GUI_TOOL_NAMES immediately before propose_document, so propose_document stays last; the three exact tool-set assertions named in context.integration may change only by adding assess_approval in that position. (b) An existing assertion that compares a whole work item dict, a whole dashboard body or a whole waiting list may change only by the keys or entries this item adds. (c, amendment 1) An existing static check of app.js may change only where passing open to initChat requires it, keeping its intent. Name each changed assertion and its reason in report §2.0. No other existing assertion changes."
    - "CON-08: the planner never approves. assess_approval records an assessment event only; the approval route is an operator action on an open review; nothing else runs approve.py. approvals.yaml is written only by approve.py."
    - "CON-09: no other tool is added; no project file is written except by the approval route (the status completion) and approve.py."
    - "NFR-05: session files append-only; the status completion through the writer (write_atomic, linter, undo); approve.py restores approvals.yaml itself on a git failure."
    - "NFR-02 unchanged. Blocking work off the event loop (asyncio.to_thread); the approval holds writer.LOCK from validation to the end of approve.py or the undo."
    - "Front end: no inline style attribute, no inline script, no external library; text through textContent."
    - "Governance changes are limited to the design text, revising the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/claude/youthful-dirac-zz5iwr (amendment 1); record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Ten requirements with the tests under testing.unit_tests. Docstrings and comments of new or changed code name change-6e97d1c0. FR-02 to FR-04 and FR-07 to FR-10 are implemented on the base branch; keep them, and change them only as amendment 1 states."
  requirements:
    functional:
      - "FR-01 (stages needing approval) services/items.py adds to each work item 'approvals', in stage order, the ids of its stages that need the operator's approval. Amendment 1: (i) a stage with evidence is listed when its missing entry is an operator approval or a stale approval ('operator approval' or 'the approval does not match') and the work item has an open (not closed) document of that stage; (ii) the accept stage is listed when the item's current stage is the loop stage (the stage with gates, implement), the project's engine_state status is 'ship' and its task_ref or task_file names the item's uuid, and the item has no committed accept approval. A closed item has none."
      - "FR-02 (open a review, FR-07-01) POST /api/reviews {uuid, stage}: the stage must be in the item's approvals (400 otherwise; 404 unknown item); the item's planner session is opened as open_item does; if that session already has an open review for the stage, it is returned (200) instead of a new one. Otherwise chat/reviews.py appends {type: review, id: e-<8 hex>, review: {id: r-<8 hex>, uuid, stage, documents: [{path, committed}], findings: [linter lines on those documents], engine: {status, rc} for a stage without evidence (engine_control.engine_state), state: open}, time}; committed is true when the file has no uncommitted change (items.dirty_paths); findings come from writer.run_linter filtered to the documents (writer.findings_on). Then, when a planner model is configured and no reply runs, a reply starts as POST .../messages does with the operator message 'Please assess the <stage> stage of <uuid> for approval (review <r-id>) and record it with assess_approval.'; without a planner the card says so. Responds 201 {session, review, reply?}."
      - "FR-03 (assess_approval tool) tools.py offers the GUI tool assess_approval {review: r-<8 hex>, recommendation: 'approve' | 'revise', assessment: text (at most 4000 characters)}. The description states that it records an assessment for the operator and never approves. Valid only for an open review in the calling session (else 'Error: <reason>'); appends {type: assessment, id, review: <r-id>, recommendation, assessment, time}; a later assessment replaces the earlier one in the card. The result is 'Assessment recorded for review <r-id>; the operator decides.'."
      - "FR-04 (approval, FR-07-01, FR-07-02, FR-07-04) POST /api/approvals {uuid, stage, session, review}: the review must be open in that session and name that uuid and stage (404, 409 otherwise; 409 while a reply of the session runs). services/approvals.py, holding writer.LOCK: re-scan the work item (the stage must still need approval by FR-01, else 409); if the stage's document has DocumentSpec approval_from/approval_to and its status field equals approval_from, set it to approval_to through the writer's revision path (version_history entry 'Status set to <to> for approval (operator)' when the document has version_history; linter ERROR on it: 422, nothing else done); then run '<sys.executable> ai/engine/src/approve.py <uuid> <stage>' from the project root, timeout 120 s. Exit 0: append {type: approval, id, review: <r-id>, state: approved, message: <stdout>, status_set: <field and value or null>, time}, the review is closed, respond 200 with the message. Exit not 0 or timeout: undo the status write (previous bytes), append the approval event with state failed and the stderr text, keep the review open, respond 422 {error: <stderr first line>, message}."
      - "FR-05 (acceptance, FR-07-05) The accept stage uses the same review and approval path, offered by FR-01 (ii). Its card has no documents; it shows the engine state of FR-02 instead. approve.py records it without hashes; after it, stages.py completes the loop stage and the accept stage, so the item is complete."
      - "FR-06 (review card) chat.js renders a review event as a card: 'Review: <stage> of <uuid>', the documents as links (api.open('docs', {path})) each marked committed or uncommitted, a notice when any is uncommitted ('Uncommitted documents: the approval records them as they are now. Commit them afterwards; the change document's status change, if any, is also left to commit.'), the linter findings (or 'No linter findings'), the latest assessment (recommendation and text) or 'Waiting for the planner's assessment' (or 'No planner model configured'), and the state. An open card has Approve; a running request disables it; the result (message, status set) or the failure is shown on the card. No action while a reply of the session runs. The approval event closes the card's actions. Amendment 1: app.js passes open: (id, params) => select(id, params) (or the shell's equivalent screen opener) to initChat, so the links work."
      - "FR-07 (Work items) items/screen.js shows 'Review and approve' in the stage table row of each stage in the item's approvals; it posts /api/reviews, then opens the item's planner session (api.openPlannerSession) with the chat region shown. Closed items show none. Amendment 1: the accept row offers it under FR-01 (ii)."
      - "FR-08 (Waiting for you, FR-08-02) status.dashboard adds, after the approval and ready entries and before the blocked entry: one 'review' entry per open review ({kind: review, uuid, text: 'Review open: <stage> of <uuid> <title>'}) and one 'proposal' entry per pending proposal ({kind: proposal, uuid or null, path or null, text: 'Proposal pending: <doc> of <uuid or new work item>'}). The dashboard screen opens a review entry's planner session and a proposal entry's Documents view ({path} when the proposal names one, else Documents). A fixture without sessions keeps its waiting list unchanged."
      - "FR-09 (model context) context.to_openai sends review, assessment and approval events like decisions (2c2 FR-05): not as system messages; an approval result is one line at the start of the next operator message ('Approval of <stage> of <uuid>: approved' or 'failed: <reason>'). The review's own request message names the review, so its review event adds no line."
      - "FR-10 (design v1.9) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.9 (approvals)'. Done on the base branch (faf112f)."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "chat/reviews.py (review, assessment, approval events), services/approvals.py (status completion, approve.py, undo under writer.LOCK), routes in server.py, card in chat.js, entries in the items and dashboard screens."
  components:
    - name: "approvals"
      type: "module"
      purpose: "Run one approval: re-check, complete the status, approve.py, undo on failure"
      interface:
        inputs: [{ name: "project_root, manifest, uuid, stage", type: "path, Manifest, str, str", description: "open review's work item and stage" }]
        outputs: { type: "dict", description: "{state, message, status_set}" }
        raises: ["WriteError", "ApprovalError(status, message)"]
      logic: ["lock; scan; status; approve.py; undo on failure; unlock"]
  dependencies:
    internal: ["stages", "manifest", "engine_control", "services.items", "services.writer", "chat.sessions", "chat.tools"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): fixture items with a missing change approval, a stale prompt approval, an approved stage, a closed item; amendment 1: a prompt stage needing approval without a prompt document", expected: "approvals lists the first two stage ids; none for the others; the prompt stage without its document is not listed" }
    - { scenario: "T2 (FR-02): open a review for a stage in approvals; again; for a stage not in approvals; unknown item; without a planner", expected: "201 with documents, committed flags, findings and a reply started; the same review 200; 400; 404; card notes no planner" }
    - { scenario: "T3 (FR-03): assess_approval for an open review in the session; for an unknown review; another session's review; an approved review; recommendation outside the enum", expected: "assessment event and the result text; tool errors; nothing written to the project" }
    - { scenario: "T4 (FR-03): ToolSet offer", expected: "assess_approval offered and directly before propose_document in GUI_TOOL_NAMES; propose_document last" }
    - { scenario: "T5 (FR-04): approve a proposed change in a git fixture with the real approve.py", expected: "change status approved in the file with the version entry; approvals.yaml committed with 'approve: <uuid> change'; the stage no longer needs approval; approval event approved; review closed" }
    - { scenario: "T6 (FR-04): approval where approve.py fails (fixture without a git identity or a failing hook) and where it times out (patched)", expected: "422; status restored byte for byte; approval event failed; review open; approvals.yaml unchanged" }
    - { scenario: "T7 (FR-04): approve a prompt (no approval_status) with an uncommitted prompt file", expected: "no status write; approved; the recorded blob equals the file's current blob" }
    - { scenario: "T8 (FR-04): refusals: closed review, wrong session, wrong stage, running reply, stage no longer needing approval, no token", expected: "404 or 409 as specified; 403 without token" }
    - { scenario: "T9 (FR-01 (ii), FR-05): item at the loop stage with a run record naming it and .complete (ship); the same with a run naming another item; with status ended", expected: "accept in approvals, review without documents and with the engine state, approved, approvals.yaml entry without hashes, the item complete afterwards; not listed for the other two" }
    - { scenario: "T10 (FR-08): dashboard with an open review and pending proposals; the fixture without sessions", expected: "review and proposal entries in the specified place and form; unchanged list without sessions" }
    - { scenario: "T11 (FR-09): build() after review, assessment and approval events", expected: "no system message for them; the approval line at the start of the next operator message" }
    - { scenario: "T12 (FR-06, FR-07, FR-08): static checks of chat.js, items/screen.js, dashboard/screen.js, app.js", expected: "review card with Approve, committed notice, assessment and document links through api.open; app.js passes open to initChat; Review and approve posts /api/reviews; dashboard review and proposal entries; no inline style or script, no HTML strings" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit, at the base branch head: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T12 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), git fixture project with the stub planner calling assess_approval, 1440x900, light and dark: Review and approve on a proposed change; the card with document links, an uncommitted notice and the assessment; a document link opens Documents; Approve; status and stage updated in Work items, and the prompt row offers no Review and approve before a prompt exists; a failing approval shown and the status restored; an acceptance review after a SHIP naming the item, approved, item complete; Waiting for you entries opening the review and the proposal; no console message other than specified 4xx responses. Record each step in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) approvals list ignores stale approvals: T1 fails. (M2) a second review is opened instead of reusing the open one: T2 fails. (M3) assess_approval accepts another session's review: T3 fails. (M4) no status completion: T5 fails. (M5) no undo on approve.py failure: T6 fails. (M6) approval accepted on a closed review: T8 fails. (M7) review entries missing from Waiting for you: T10 fails. (M8) approval results sent as system messages: T11 fails. (M9, amendment 1) accept listed without checking that the run names the item: T9 fails. (M10, amendment 1) a stage listed without its document: T1 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-6e97d1c0-webui-approvals.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) and fix(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace '2026-12-07 (v1.7 and v1.8).' with
        '2026-12-07 (v1.7 and v1.8) and 2026-12-08 (v1.9).'
    (b) §7.4, item 3: replace 'Call the `approve()` function of
        `approve.py` for the work item and stage (it returns an exit code
        and a message); it records' with 'Run `approve.py <uuid> <stage>`
        as a subprocess from the project root (v1.9; the GUI imports no
        engine code, operator decision 2026-12-04); it records'.
    (c) §7.4: after item 4 of the numbered list, add this paragraph:
        'Review cards (v1.9, FR-07-01): Review and approve opens a review
        event in the work item's planner session with the stage's documents,
        their commit state and the linter findings, and asks the planner for
        an assessment, which the recording-only tool `assess_approval` adds.
        The card's Approve is the only approval path; it runs under the
        writer lock. Until increment 3 brings commit-first, Approve is
        allowed with uncommitted documents: the approval records them as
        they are, and the card says so (operator decision 2026-12-08).'
    (d) §9.1, row ai/chat/sessions/<id>.jsonl: replace '`proposal`,
        `decision`, `review`, `card`' with '`proposal`, `decision`,
        `review`, `assessment`, `approval`, `card`'.
    (e) Version History: add the row
        '| 1.9 | 2026-12-08 | §7.4 approve.py as a subprocess; review cards with the planner assessment (`assess_approval`); approval allowed with uncommitted documents until increment 3; §9.1 `assessment` and `approval` events (operator decisions 2026-12-04 and 2026-12-08) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-10; done on the base branch)" }
    - { path: "ai/webui/src/services/approvals.py", content: "new (FR-04, FR-05)" }
    - { path: "ai/webui/src/chat/reviews.py", content: "new (FR-02, FR-03, FR-06 data)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-08)" }
    - { path: "ai/webui/src/services/writer.py", content: "modified only if needed (FR-04 status revision)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-02, FR-04)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-09)" }
    - { path: "ai/webui/src/chat/proposals.py", content: "modified only if needed (FR-08 listing)" }
    - { path: "ai/webui/src/server.py", content: "modified (routes)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified (FR-07)" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js", content: "modified (FR-08)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-06)" }
    - { path: "ai/webui/static/app.js", content: "modified (FR-06 amendment 1: open passed to initChat)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-06)" }
    - { path: "tests/webui/", content: "added cases and helpers; existing assertions unchanged except as constraints permit" }
    - path: "dev/reports/report-6e97d1c0-webui-approvals.md"
      content: >
        Revise the base branch's report to v1.1 (amendment 1), keeping its
        layout (README.md style, Table of Contents, numbered sections, '---'
        separators, Return to Table of Contents links, Version History,
        copyright line). Sections: 1.0 Summary (complete implementation);
        2.0 Files changed (with every changed existing assertion and its
        reason, including those of the base branch); 3.0 Test results
        (baseline and final counts, T1 to T12, browser smoke steps, M1 to
        M10); 4.0 Governance checks; 5.0 Deviations (the stop of v1.0 and its
        resolution by amendment 1, and any others); 6.0 Observations,
        including what the operator should check live in GTach; 7.0 Session
        branches (both), starting commits and all commit hashes. Version
        History row 1.1. Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-10 met; T1 to T12 pass; M1 to M10 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "approvals.yaml written only by approve.py; no approval without an open review; the planner never approves"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists both branches, starting commits and all hashes"

notes: "Work item 2d of the web GUI, completing increment 2. Amendment 1 (2026-12-08), after the first implementing session stopped (branch claude/youthful-dirac-zz5iwr, all else implemented): acceptance listed by the GUI from the engine state when the loop stage is current and the run names the item, without a stages.py change; a stage with evidence listed only when its document exists (report v1.0 §6.0); app.js passes open to initChat for the card's document links; continue on the base branch; report v1.1. The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in GTach before closure. Increment 3 (engine control, Git, commit-first) follows."
```

Copyright (c) 2026 William Watson. MIT License.
