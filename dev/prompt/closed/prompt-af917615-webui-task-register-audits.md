Created: 2026 December 20

```yaml
prompt_info:
  id: "prompt-af917615"
  task_type: "code_generation"
  source_ref: "change-af917615"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-20"
  iteration: 1
  coupled_docs:
    change_ref: "change-af917615"
    change_iteration: 1

context:
  purpose: >
    RC1 batch B1 of the web GUI: Task register and Audits screens, the
    manifest's task_register block, paused work items, and the ad-hoc audit
    start through a planner-proposed audit index (design-7d400678 v1.26
    §14.1).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. A second
    session implements change-9d647a8e (Help, guides, Overwatch removal,
    parity) in parallel; follow the shared touch-point rules below. Read
    first: dev/README.md §7.1; requirements-7d400678 v1.1 FR-04-06, FR-06,
    FR-10, FR-11, CON-07, CON-09, NFR-06; design-7d400678 v1.26 §7.1, §7.3,
    §7.5, §7.6, §7.9, §8.3, §8.4, §10.2, §14.1, §14.2;
    dev/mockups/webui-prototype.html vTasks (lines about 663 to 679) and
    vAudits (about 804 to 832) with their handlers; governance P00.20 (task
    register) and P02 (audit classes, T08) in
    ai/governance/software-engineering/governance.md; the audit recipes in
    ai/governance/software-engineering/recipes/ (audit-work.yaml finding
    format) and doc/guide-audit-loop.md; ai/core/src/manifest.py,
    engine_control.py (start, task_error); ai/engine/src/orchestrator.py
    (_archive_audit_artifacts, _select_recipe_set); ai/webui/src/services/
    (items.py, status.py, writer.py, documents.py); ai/webui/src/chat/
    (proposals.py with the commit kind of change-4ada53af as the model for a
    new kind, tools.py, runner.py, sessions.py); ai/webui/src/plugins/engine/
    routes.py (_ready_items, start); dev/task.md as an example of the
    register format; the existing tests for styles.
  knowledge_references:
    - "dev/change/change-af917615-webui-task-register-audits.md (rational.requirements FR-01 to FR-08 are normative)"
    - "dev/issue/issue-af917615-webui-task-register-audits.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work through the steps on your own; commit at least once per step; fix your own test failures; record each judgement call as a deviation in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Checkpoints: do the steps in the order of specification.description. If you run short of context or time, finish and commit the current step, write the report with the steps done and the steps left in §5.0, push, and stop."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to design-7d400678, requirements-7d400678, governance.md, templates, checkers, dev/task.md or README.md."
    - "Shared touch points with the parallel batch C2 (design §14.2): manifest.yaml: add task_register only; engine_control.py: B1 only; chat/: add the three kinds and their tools, do not rewrite existing kinds; app.js and chat.js: not changed (use the existing plugin API and chat routes); plugins/items/: not changed; app.css: additions in sections '/* tasks */' and '/* audits */'; status.py: new entries in new functions; plugins/README.md §4.0: add the tasks and audits rows only."
    - "Existing tests: no existing assertion changes, except extending the expected screen list of test_t10_routes and exact tool lists by the new screens and tools (as earlier batches did); any other conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; confirmation with window.confirm where an action cannot be undone."
    - "Opening sessions from the screens: the routes create or select the session and send the message server-side, and return {session: id}. The screens then call api.openSession(id) when it exists (added by the parallel batch C2) and otherwise api.openPlannerSession(uuid) for a work item session, or show 'Session <name> opened — select it in the chat list' for a project or new session. Tests cover both branches with a stubbed api."
    - "Security: every new route under the existing middleware; ids and paths from the browser validated; writes under writer.LOCK and atomic; audit index items must lie inside the project, below webui.readable_paths or the work item's deliverables; no model output becomes a command."
    - "Docstrings and comments name change-af917615 and the FR id."
    - "Low findings, observations and usability points outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): session branch from origin/main; record the starting commit; commit and push; do not merge, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: >
    FR-01 to FR-08 as written in change-af917615, with the precisions below.
    Where this prompt is more specific, it governs. Steps, in this order, at
    least one commit each: (1) FR-01 manifest block and loader; (2) FR-02,
    FR-03 task register service and paused items; (3) FR-04, FR-05 Task
    register screen, Start work item and task proposals; (4) FR-06 audit
    service and dispositions; (5) FR-07 audit start; (6) FR-08 Audits screen
    and README rows; then mutations, smoke and report.
  requirements:
    functional:
      - "FR-01 manifest.yaml: task_register exactly as design §10.2 (statuses Active, Planned, 'Open — not raised', Deferred, Parked; initial 'Open — not raised'; linked Active; paused [Deferred, Parked]; reason_required [defer, park, drop]; actions per status as listed). manifest.py validates: statuses a non-empty list of strings; initial and linked among them; paused a subset; actions keys among the statuses and values among plan, defer, park, drop, start, resume; reason_required among those actions. A manifest without task_register stays valid; the register screen then shows the table read-only with a notice."
      - "FR-02 services/tasks.py: parse ai/task.md: the first Markdown table whose header is ID | Item | Status | References (P00.20); rows keep their order and cell text; text outside the table is kept byte for byte on write; a missing file reads as an empty register and is created on the first write with a heading line and the table header. Status keyword = the leading status word or phrase before ' — ' (em dash) or end of cell, matched against the manifest statuses; the rest is the note (reason). A row is linked when its ID cell holds an 8-hex UUID (with or without backticks) of an existing work item. Automatic facts on each write and on GET (written only when they change something): a linked row whose work item is in progress and whose status is not paused gets the linked status; a linked row whose work item is accepted (all documents closed, as items.py decides) is removed. Actions: plan -> Planned; defer -> 'Deferred — <reason>'; park -> 'Parked — <reason>'; drop -> row removed; resume -> the status before the defer or park (kept in a trailing HTML comment in the Status cell, '<!-- prev: <status> -->', so the file stays readable; if absent, the initial status); start -> FR-04. Only actions the manifest allows for the row's status are offered and accepted (409 otherwise); a missing reason for a reason_required action gives 400 field reason. References for linked rows: the work item's document file names (derived; the References cell is rewritten only for linked rows). All writes run under writer.LOCK with an atomic replace, and each write re-reads the file first."
      - "FR-03 paused: tasks.paused(project_root, uuid) -> the row status when a linked row is Deferred or Parked, else None. The engine plugin's ready list leaves paused items out and POST /api/engine/start refuses them with 409 'paused: <status>'; the audit start refuses them likewise; status.py's ready entries leave them out (new function wrapping the existing list); items.py's next action shows 'Paused (<status>)' for them without changing other next actions. engine_control stays free of GUI imports: the check is made in the routes."
      - "FR-04 Start work item: POST /api/tasks/start {row} opens a new chat session (existing new-session code) with a settings event task_row: <row key> and sends the row's Item text as the first operator message (as the Tests screen's planner actions do). The row key is the row's text hash or index plus text, chosen so that a reordered file still finds the row; record the rule in the report. When a session with task_row gets its UUID through the first accepted document (the existing UUID creation path in runner.py), the GUI writes the UUID into that row's ID cell and sets the linked status, under the same writer lock hold; no second row is created. propose_task_entry {item, status?, references?, audit_ref?} records a proposal of kind task (validation: item non-empty single line without '|'; status, if given, a manifest status; default initial); Accept appends the row (or, with audit_ref, also records the audit disposition task of FR-06 with ref the new row's key). Add row in the operator's words: POST /api/tasks/add {item}."
      - "FR-05 plugin tasks (id tasks, label 'Task register', order 40): routes GET / (rows with status, note, linked uuid, item title, allowed actions, references; manifest rules), POST /action {row, action, reason?}, POST /add {item}, POST /start {row}, POST /ask {item?} (opens the project session and sends 'Word this as a task register entry with propose_task_entry:' plus the operator's text). Screen after vTasks: the table with status chips and the Actions column (buttons for the allowed actions; Defer, Park and Drop ask for the reason inline; Drop also window.confirm), a UUID link that opens the item's details (api.open('items', {uuid})), Add with a text field, 'Ask planner to word it'."
      - "FR-06 services/audits.py: list() -> reports of ai/workspace/audit/ and its closed/ folder: engine reports audit-<id>-report.md (findings parsed from the audit-work.yaml format: each '## <path> :: <name>  [iteration N]' block with Type, Location, Description and Severity lines; 'No findings.' blocks skipped; ids F-1, F-2 ... in file order) and T08 documents (findings from the YAML findings block, ids as written; class from audit_info.class). Each report: id, path, class (verification, ad-hoc; engine reports are ad-hoc), target (uuid from the file name, or project), status (open, closed by folder), finding counts by severity, dispositions, the autonomy recommendation text when the T08 record has one. dispose(report, finding, action, reason?, ref?) writes the dispositions block (a fenced code block with info string yaml, starting 'dispositions:' as the last element of the file, entries id, action, reason, ref, date; replaced as a whole on each write; T08 documents get the same block after the YAML record) under writer.LOCK, atomically. action issue: POST /api/audits/issue {report, finding} opens a new session seeded with the finding text ('Raise an issue for this audit finding:' plus report, id, severity, location, description) and records the disposition with ref 'session:<id>'; the audits view resolves a session ref to the work item UUID once the session is linked. action task: opens the project session with 'Word this audit finding as a task register entry with propose_task_entry, audit_ref <report> <finding>:'; the disposition is recorded when that proposal is accepted (FR-04). action none: reason required. close(report): refused (409 with the open finding ids) unless every finding has a disposition; moves the report and its index (audit-<id>-index.md, if present) to closed/ with git mv when tracked, else a plain move. propose_dispositions {report, items: [{finding, action, reason?, item?}]} validates every finding id and action (task items need item text; issue items need nothing more); Accept applies them together in order (issue: sessions opened as above; task: rows appended and dispositions recorded directly; none: recorded)."
      - "FR-07 audit start: POST /api/audits/start {target: 'project' | <uuid>, model?} refused 409 while the engine is running, when the target item is paused, or when audit-index.md already exists in the state folder (an earlier audit not reset). It opens the target's session (project session for 'project') and sends 'Propose an audit index for <target> with propose_audit_index: one item per significant file, class or function, in audit order.' with the target's deliverable paths or readable paths listed. propose_audit_index {target, items: [str]} validates: target as given; 1 to 200 items; each 'path' or 'path::name' with path project-relative, existing, inside the project, below webui.readable_paths or listed in the target item's deliverables, no '..', no leading '-'. Accept (under writer.LOCK): write <state_dir>/audit-index.md ('# Audit index' heading, then '- [ ] <item>' per item) and <state_dir>/audit-<id>-task.md (id: the target uuid, or a new 8-hex for project; content: 'Audit target: <target>', 'Items: audit-index.md in the state folder', 'Criteria: as the audit recipe states', the project root), then engine_control.start(project_root, mode='loop', task=<task file>, worker_model=m, reviewer_model=m, audit=True) with m the proposal's or request's model, default the reviewer role's model. engine_control.start gains audit: bool = False: with audit True the task_error check is skipped only when the task path lies in the state folder and audit-index.md exists there, otherwise EngineError 'audit start needs audit-index.md and a task file in the state folder'; all other refusals stay. A failed start removes the two written files. The run then appears in the Engine screen and its history with run type audit."
      - "FR-08 plugin audits (id audits, label Audits, order 70): routes GET / (reports, auditor default model, engine busy flag), GET /report?path=, POST /dispose {report, finding, action, reason?}, POST /issue, POST /task, POST /ask {report} (opens the project session and sends 'Suggest dispositions for these findings with propose_dispositions:' with the open findings), POST /close {report}, POST /start {target, model?}. Screen after vAudits: start card (target picker: Project and the open work items; auditor model picker defaulting to the reviewer role's model; Start audit, disabled with the reason while the engine runs), reports table (class, target, status, counts), report details with each finding (severity, location, text, disposition state and its three actions), 'Ask planner about this audit', 'Close audit' (enabled only when all findings have dispositions; window.confirm), the autonomy recommendation read-only. plugins/README.md §4.0 rows for tasks and audits."
    technical:
      language: "Python; JavaScript (ES modules); CSS; YAML; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/, ai/core/src/ and ai/webui/static/"]

design:
  architecture: "Two services and two plugins; three proposal kinds with their tools; one manifest block; one flag in engine_control.start."
  components:
    - name: "task register service"
      type: "Python module (ai/webui/src/services/tasks.py)"
      purpose: "Parse and write ai/task.md under the manifest rules (FR-02 to FR-04)"
      interface:
        inputs: [{ name: "row, action, reason", type: "str", description: "a register row and a manifest action" }]
        outputs: { type: "dict", description: "rows with statuses, allowed actions and references" }
        raises: ["TaskError (status code, field)"]
      logic: ["table parse preserving other text; automatic facts; actions per manifest; atomic write under writer.LOCK"]
    - name: "audit service"
      type: "Python module (ai/webui/src/services/audits.py)"
      purpose: "Reports, findings, dispositions, close and audit start (FR-06, FR-07)"
      interface:
        inputs: [{ name: "report, finding, action", type: "str", description: "a report path and finding id" }]
        outputs: { type: "dict", description: "reports with findings and dispositions" }
        raises: ["AuditError (status code, field)"]
      logic: ["two report formats; dispositions block; close by move; audit index and task file; engine start with audit=True"]
    - name: "tasks and audits plugins"
      type: "Plugins (ai/webui/src/plugins/tasks/, ai/webui/src/plugins/audits/)"
      purpose: "Task register and Audits screens (FR-05, FR-08)"
      interface:
        inputs: [{ name: "routes", type: "HTTP", description: "under /api/tasks/ and /api/audits/" }]
        outputs: { type: "JSON", description: "screen data" }
      logic: ["render after vTasks and vAudits"]
  dependencies:
    internal: ["ai/core/src/manifest.py", "ai/core/src/engine_control.py", "ai/webui/src/services", "ai/webui/src/chat"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): manifest with the block; with an unknown action; with initial not among statuses; without the block", expected: "valid; errors naming the key; valid and the register read-only" }
    - { scenario: "T2 (FR-02): parse a register with text before and after the table and a row with a note; write after an action", expected: "rows and notes parsed; text outside the table unchanged byte for byte" }
    - { scenario: "T3 (FR-02): each action from each status: allowed and refused per manifest; reason missing for defer, park, drop", expected: "statuses as specified; 409 for a disallowed action; 400 field reason" }
    - { scenario: "T4 (FR-02): resume after defer and after park; resume without the prev comment", expected: "previous status restored; initial status" }
    - { scenario: "T5 (FR-02): automatic facts: linked row of an item in progress; linked row of an accepted item; unlinked row", expected: "Active; removed; unchanged" }
    - { scenario: "T6 (FR-03): deferred linked row: engine ready list, POST /api/engine/start, audit start, status.py ready entry, items next action", expected: "left out; 409 'paused: Deferred — <reason>'; 409; left out; 'Paused (…)'" }
    - { scenario: "T7 (FR-04): Start work item, then the first document accepted in that session", expected: "session with task_row; row gets the UUID and Active; no second row" }
    - { scenario: "T8 (FR-04): propose_task_entry validation (empty, '|', unknown status) and Accept", expected: "tool errors; row appended with the initial status" }
    - { scenario: "T9 (FR-06): parse an engine report (two findings, one 'No findings.' block) and a T08 document", expected: "F-1 and F-2 with severity and location; the T08 findings and class" }
    - { scenario: "T10 (FR-06): dispose none without reason; dispose none with reason; dispose again for the same finding; the block re-read", expected: "400; recorded; replaced; one block, last in the file" }
    - { scenario: "T11 (FR-06): issue disposition opens a session with the finding text; the session later linked", expected: "disposition ref session:<id>; the view shows the UUID" }
    - { scenario: "T12 (FR-06): task disposition through propose_task_entry with audit_ref", expected: "row appended; disposition task with the row ref" }
    - { scenario: "T13 (FR-06): close with an open finding; close with all disposed (tracked and untracked report)", expected: "409 listing ids; report and index moved to closed/" }
    - { scenario: "T14 (FR-06): propose_dispositions validation and Accept of a mixed set", expected: "errors for unknown ids or actions; all applied in order" }
    - { scenario: "T15 (FR-07): audit start refusals: engine running, paused item, existing audit-index.md", expected: "409 each; no file written" }
    - { scenario: "T16 (FR-07): propose_audit_index validation (outside the project, '..', not below readable paths or deliverables, 0 and 201 items) and Accept (Popen stubbed)", expected: "errors naming the item; index and task file written; engine_control.start called with audit True and the model for worker and reviewer" }
    - { scenario: "T17 (FR-07): engine_control.start(audit=True) with a task outside the state folder, without audit-index.md, and correctly; a failed launch", expected: "EngineError; EngineError; started; written files removed" }
    - { scenario: "T18 (FR-05, FR-08): routes through server.create_app without token, cookie or with a foreign Origin; static checks of both screens", expected: "refused; no innerHTML or inline style; window.confirm before Drop and Close" }
  edge_cases:
    - "A register with no table: the first write appends a table after the existing text."
    - "Two rows with the same item text: the row key still distinguishes them."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no new failures; T1 to T18 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (M1) manifest validation of actions removed: T1 fails. (M2) text outside the table not preserved: T2 fails. (M3) disallowed action accepted: T3 fails. (M4) resume ignores prev: T4 fails. (M5) accepted item's row not removed: T5 fails. (M6) paused check removed from the engine start route: T6 fails. (M7) UUID not written to the started row: T7 fails. (M8) 'No findings.' counted as a finding: T9 fails. (M9) close without the all-disposed check: T13 fails. (M10) audit index item outside readable paths accepted: T16 fails. (M11) start(audit=True) without the state-folder check: T17 fails. Record results."
    - "Smoke (headless Chromium, as earlier batches, stub providers and stub orchestrator): (S1) Task register lists rows; Defer with a reason; the engine screen no longer lists the item; Resume; (S2) Start work item opens the session with the row text; a stub reply proposes a document; Accept writes the UUID into the row; (S3) Add row; Drop with reason and confirm; (S4) Audits lists an engine report; dispose F-1 none with reason; Ask planner with a stub reply proposing dispositions; Accept; Close audit moves the report; (S5) Start audit for the project; a stub reply proposes an index; Accept writes audit-index.md and starts the stub engine; the run shows type audit; (S6) the autonomy recommendation of a T08 report is shown read-only. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-af917615-webui-task-register-audits.md dev/prompt/closed/ when all steps are done; leave the issue and change documents active"
    - "Commits: feat(core), feat(webui), test(...), docs(...) per step"
  files:
    - { path: "ai/governance/software-engineering/manifest.yaml", content: "modified (FR-01, task_register only)" }
    - { path: "ai/core/src/manifest.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-07, audit flag)" }
    - { path: "ai/webui/src/services/tasks.py", content: "new (FR-02 to FR-04)" }
    - { path: "ai/webui/src/services/audits.py", content: "new (FR-06, FR-07)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-03 next action only)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-03, new function)" }
    - { path: "ai/webui/src/chat/proposals.py, tools.py, runner.py", content: "modified (FR-04, FR-06, FR-07 kinds, tools, accept paths, task_row link)" }
    - { path: "ai/webui/src/plugins/engine/routes.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/plugins/tasks/plugin.yaml, screen.js, routes.py", content: "new (FR-05)" }
    - { path: "ai/webui/src/plugins/audits/plugin.yaml, screen.js, routes.py", content: "new (FR-08)" }
    - { path: "ai/webui/src/plugins/README.md", content: "modified (rows only)" }
    - { path: "ai/webui/static/app.css", content: "modified (sections /* tasks */ and /* audits */ only)" }
    - { path: "tests/core/test_manifest_task_register.py, tests/webui/test_webui_tasks.py, tests/webui/test_webui_audits.py", content: "new (T1 to T18)" }
    - { path: "existing tests with exact screen or tool lists", content: "list extended only" }
    - path: "dev/reports/report-af917615-webui-task-register-audits.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final, T1 to T18, M1 to M11,
        smoke S1 to S6); 4.0 Governance checks; 5.0 Deviations and judgement
        calls (and steps left, if stopped at a checkpoint); 6.0 Observations;
        7.0 Session branch, starting commit and all commit hashes. Version
        History row 1.0.

success_criteria:
  - "FR-01 to FR-08 met; T1 to T18 pass; M1 to M11 each fail their tests; smoke S1 to S6 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "RC1 batch B1, wave 2, in parallel with change-9d647a8e. The planner reviews the branch; the operator merges; one verification audit follows; the live check is the combined RC1 live check after hardening."
```

Copyright (c) 2026 William Watson. MIT License.
