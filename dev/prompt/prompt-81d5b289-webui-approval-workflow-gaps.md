Created: 2026 December 11

```yaml
prompt_info:
  id: "prompt-81d5b289"
  task_type: "code_generation"
  source_ref: "change-81d5b289"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-11"
  iteration: 1
  coupled_docs:
    change_ref: "change-81d5b289"
    change_iteration: 1

context:
  purpose: >
    Close the approval workflow gaps found in the live check of web GUI
    increment 2: re-approval after a status reset (M1), reviews bound to
    the content they were opened on and superseded when it changes (M2),
    the engine result and evidence in the planner's context (M3, options 1
    and 2a), the next action (L-01), the planner's pointer to approve.py
    and the editable review request (L-08), and the failed-approval message
    (audit-6e97d1c0 F-01). Record the rules in design-7d400678 v1.10 first.
    Web GUI increment 3, change 1.
  integration: >
    Amendment 1 (2026-12-11): a first session stopped at a test conflict on
    branch claude/compassionate-thompson-awp23f after committing the design
    v1.10 text (58a2576) and report v1.0 (e76fc54); the operator has merged
    both into main. Read report-81d5b289 v1.0 first. Do not re-apply the
    design text (FR-10 is done). Amendment 1 settles D-01 with option (a):
    FR-01 stays as written (see its amendment note), the two assertions
    are permitted to change as stated under constraints, and T2 gains the
    cases that keep the intent of test_t8_refusals' 'no longer' case.
    Base: origin/main at or after the commit that adds amendment 1. Read
    before editing: ai/webui/src/services/items.py
    (approval_stages rules (i) and (ii), _next_action, names_item, _build,
    items), ai/webui/src/chat/reviews.py (build_review, state, open_review,
    open_all, annotate, record_review, record_approval,
    request_message), ai/webui/src/chat/runner.py (start, view, edit,
    delete_event, open_review, _open_review_of, approve),
    ai/webui/src/chat/context.py (context_block, item_status, to_openai,
    decision_prefixes), ai/webui/src/chat/tools.py (work_status),
    ai/webui/src/services/approvals.py (approve), ai/webui/static/chat.js
    (review card, approval result near line 630, message actions),
    ai/core/src/stages.py (stage_blobs, blob_hash, missing entries:
    'document ... (found: ...)', 'operator approval (python
    ai/engine/src/approve.py <uuid> <stage>)', 'the approval does not
    match ...; review and re-approve (python ai/engine/src/approve.py
    <uuid> <stage>)'), ai/core/src/engine_control.py (engine_state),
    ai/core/src/paths.py (state_dir), the SE manifest (stages with
    approval: change, prompt, accept; documents: change approval_status
    proposed -> approved), ai/governance/software-engineering/
    planner-profile.yaml. Engine facts checked by the planner: after SHIP
    the state folder holds work-summary.txt (the worker's final message
    with the observed writes) and awaiting-approval.md; the reviewer's SHIP
    message is not written to any file. Existing assertions known to be
    affected: tests/webui/test_webui_services.py:128 and :143 (next_action),
    tests/webui/test_webui_chat_services.py:203 (context block), and any
    assertion that compares a whole work item dict, review event, approval
    event or approvals.approve() result.
  knowledge_references:
    - "dev/change/change-81d5b289-webui-approval-workflow-gaps.md (rational.requirements FR-01 to FR-08 are normative)"
    - "dev/issue/issue-81d5b289-webui-approval-workflow-gaps.md"
    - "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1, §5.2"
    - "dev/design/design-7d400678-web-gui.md §7.1, §7.4, §8.2, §8.3, §9.1"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-07, CON-08, CON-09, NFR-05, NFR-06"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/ (stages.py included), the engine (orchestrator.py, approve.py), the checkers, governance.md, primer.md, the manifest, the templates, the Documents plugin, Overwatch, READMEs, dev/requirements/ or dev/task.md. In planner-profile.yaml change only the one line named in FR-07 (b). In dev/design/ change only design-7d400678, and only with deliverable.design_text."
    - "Existing tests: an assertion may change only where FR-01 to FR-08 change the expected value: next_action wording (FR-02), context block lines (FR-05 to FR-07), the added keys engine (work item), binding (review), origin (review request message), status_undone (approval event and approvals.approve() result), and the approval message text of FR-08. Amendment 1 also permits: (d) tests/webui/test_webui_approvals.py test_t8_refusals case 'no longer' (line 452): after approve.py run in a terminal on a change still proposed, Approve of the open review returns 200 and sets the status approved (FR-01); the 409 'no longer needs approval' path is kept by the new T2 case for a prompt; (e) test_webui_approvals.py test_t10_dashboard_entries (line 532): the expected waiting kinds gain the approval entry of U that FR-02 produces; (f) test helpers that record review events directly (for example _review in test_webui_approvals.py) may add a binding from reviews.binding_of so that a view does not supersede them; their assertions stay unchanged. Name each changed assertion, its file and line, and its reason in report §2.0. No other existing assertion changes."
    - "CON-08: the planner never approves; no tool is added or changed except the work_status description. approvals.yaml is written only by approve.py; no approval runs for a superseded review."
    - "CON-09: no project file is written by this change other than through the existing approval and writer paths."
    - "NFR-05: session files append-only; superseding is a new supersede event, never an edit of the review event."
    - "NFR-06: no model call to build any context, binding or next action. Blocking work off the event loop (asyncio.to_thread); the approval check runs inside writer.LOCK through check()."
    - "Front end: no inline style attribute, no inline script, no external library; text through textContent."
    - "Docstrings and comments of new or changed code name change-81d5b289 and the FR id."
    - "Governance changes are limited to the design text, the report named in deliverable.files and moving this prompt to dev/prompt/closed/."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Eight requirements, FR-01 to FR-08 as written in change-81d5b289 rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 (M1) approval_stages: add rule (iii): a stage with evidence whose document kind (approvals.stage_kind) has approval_status is listed when an open (not closed) document of that stage has the status approval_status.from. Keep rules (i) and (ii); a closed item lists none; the result stays in manifest stage order without duplicates. Amendment 1: this deliberately includes a stage whose committed approval matches its unchanged documents while the status is still approval_status.from (approve.py run in a terminal without the status change): the approval was recorded on the unapproved document, so the GUI offers Approve, which sets the status and records a new approval. approvals.stage_kind may be imported locally in items.py to avoid the import cycle (report v1.0 O-04)."
      - "FR-02 (L-01) _next_action(manifest, item, approvals): no current stage -> {who: '', what: 'Complete'}; approvals not empty -> {who: 'You', what: 'approve <approvals[0]>'}; first missing entry '<stage>: document ...' with an open document of that stage -> {who: <owner label>, what: 'complete the <stage> document (status <status of that document>)'}; the other rules unchanged. _build passes the item's approvals."
      - "FR-03 (M2) reviews.binding_of(project_root, manifest, item, stage) returns, for a stage with evidence, {documents: stages.stage_blobs(project_root, <stages WorkItem of the item>, stage)}; for a stage without evidence, {engine: {status, rc} of engine_control.engine_state(paths.state_dir(project_root)), files: {'work-summary.txt': <blob hash or None>, 'awaiting-approval.md': <blob hash or None>}} using stages.blob_hash on the state folder files. build_review stores it as review.binding. reviews.changed(review, current) returns None when equal, else one line: for documents 'changed: <names>', 'added: <names>', 'removed: <names>' joined by '; ' (names sorted); for engine 'engine state changed' or 'engine evidence changed'; a review without binding returns 'opened before document binding'."
      - "FR-04 (M2) reviews.supersede(store, session_id, review_id, reason) appends {type: supersede, id: e-<8 hex>, review: <r-id>, reason, time}. reviews.state returns 'superseded' when such an event names the review and no approved approval does (approved wins if both exist); open_review and open_all return only open reviews; annotate sets review.state and adds superseded: {reason, time} or None. Checks: (a) runner.view, for every open review in the session, computes binding_of for its uuid and stage (fresh items, not the cache) and supersedes it when changed; (b) open_review supersedes a changed open review of the same stage and continues as for a new review (201, request message and reply as now); (c) approve: the check() passed to approvals.approve() also compares the binding and, when changed, supersedes the review and raises RequestError(409, 'review <r-id> is superseded: <reason>; open a new review with Review and approve'); approve.py is not run and nothing is written. A work item that no longer exists or no longer needs the stage: supersede with reason 'the stage no longer needs approval'."
      - "FR-05 (M3 option 1) items._build adds 'engine': {'status', 'rc'} when names_item(engine, uuid), else None. context_block, for a work-item session, adds after the Next action line: 'Engine: <status> (rc <rc>), run of this work item' when engine is set, and 'Approvals pending: <stages joined by ', '>' when approvals is not empty. work_status's description: 'Stage report of one work item (uuid) or of all open work items: current stage, next action, stages that need the operator's approval, the engine result of a run that names the item, stage chips, documents. Computed from the project files.'"
      - "FR-06 (M3 option 2a) When the item's engine.status is 'ship' and its approvals contain a stage without evidence, context_block adds a blank line, 'Engine run evidence (state folder):', then for each of work-summary.txt and awaiting-approval.md: '<name>:' followed by its text (first EVIDENCE_CHARS = 8000 characters, then '[<name> truncated after 8000 characters]' when longer), or '<name>: absent'. context.item_status passes what context_block needs; files are read with errors='replace'."
      - "FR-07 (L-08) (a) context_block replaces, in each Missing line, the text matched by r'\\(python ai/engine/src/approve\\.py [0-9a-f]{8} \\S+\\)' and by r'review and re-approve \\(python ai/engine/src/approve\\.py [0-9a-f]{8} \\S+\\)' with '(the operator approves with Review and approve in the GUI)' (the second pattern first). (b) planner-profile.yaml: the line '  - You never approve. Approvals are operator actions recorded by approve.py.' becomes the two lines '  - You never approve. The operator approves with Review and approve in the' and '    web GUI, which records the approval with approve.py; do not suggest running approve.py.' (c) runner.start takes an optional origin; open_review passes origin='review'; the user message event then carries 'origin': 'review'. edit and delete_event of an event with origin 'review' raise RequestError(400, 'a review request cannot be edited or deleted'). chat.js renders such a message with the label 'Review request' and without Edit and Delete; Copy stays. to_openai is unchanged (it remains a user message)."
      - "FR-08 (audit-6e97d1c0 F-01) approvals.approve() returns status_undone: True when it restored a status write, False otherwise (False on success). runner.approve passes it to record_approval, which stores it on the approval event; an older failed approval event without the key is shown as status_undone false. chat.js: 'The approval failed; the status change was undone.' when status_undone is true, else 'The approval failed.'; the approve.py message stays below it."
      - "FR-09 (card) chat.js renders a superseded review card with its header, the documents and assessment as before, the line 'Superseded: <reason>. Use Review and approve on Work items to open a new review.' and no Approve; app.css gains only the class it needs."
      - "FR-10 (design v1.10) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.10 (approval workflow gaps)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "Rules in services/items.py; binding and supersede in chat/reviews.py; checks in chat/runner.py; context lines in chat/context.py; status_undone in services/approvals.py; card and request rendering in static/chat.js."
  components:
    - name: "reviews binding"
      type: "functions"
      purpose: "Bind a review to the content it was opened on and detect change"
      interface:
        inputs: [{ name: "project_root, manifest, item, stage", type: "path, Manifest, dict, str", description: "work item and stage of the review" }]
        outputs: { type: "dict | str | None", description: "binding_of: binding; changed: reason or None" }
        raises: []
      logic: ["evidence stage: stage_blobs", "no evidence: engine status, rc and two state-file blob hashes", "compare; reason line"]
  dependencies:
    internal: ["stages", "engine_control", "paths", "services.items", "services.approvals", "services.writer", "chat.sessions"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): git fixture: approve a change through the GUI path, accept a group revision of it (status reset to proposed), then list approvals and approve again with the real approve.py", expected: "change in approvals after the reset; status approved again with a version entry; approvals.yaml has a second change entry; the stage advances" }
    - { scenario: "T2 (FR-01): closed item with a proposed change; a change document with a status other than proposed and a recorded approval; amendment 1: a change approved with approve.py in a terminal while still proposed, then Approve of its open review; a prompt approved with approve.py in a terminal, then Approve of its open review", expected: "no approval listed for the first two; the terminal-approved proposed change listed, Approve 200 with the status set to approved and a second approvals.yaml entry; the terminal-approved prompt not listed, Approve 409 'no longer needs approval'" }
    - { scenario: "T3 (FR-02): next_action of an item with a proposed change and no approval; a reset change; no change document; the loop stage with a SHIP naming the item; a complete item", expected: "You: approve change; You: approve change; Planner: write the change document; You: approve accept; Complete" }
    - { scenario: "T4 (FR-03, FR-04): open a review of a proposed change, then change the document; build the view; open_review again; approve the first review", expected: "supersede event with 'changed: <path>'; card state superseded; a new review 201 with a request message; approve of the first review 409, approve.py not called (patched spy), approvals.yaml and the document unchanged" }
    - { scenario: "T5 (FR-03, FR-04): accept review after a SHIP; then rewrite work-summary.txt; separately change run.json so the engine state is ended", expected: "unchanged evidence: review stays open and approvable; changed work-summary.txt: 'engine evidence changed'; changed state: 'engine state changed'" }
    - { scenario: "T6 (FR-03): a review event without binding in the session", expected: "superseded on view with 'opened before document binding'; Approve refused" }
    - { scenario: "T7 (FR-05, FR-06): context block of a shipped item with a long work-summary.txt and no awaiting-approval.md; of an item whose run names another item", expected: "Engine and Approvals pending lines; evidence block with the truncation line and 'awaiting-approval.md: absent'; no Engine line and no evidence for the other item; work_status result has the engine field" }
    - { scenario: "T8 (FR-07): context block of an item missing an operator approval and of an item with a stale approval; open_review's request message; edit and delete of it; planner-profile.yaml", expected: "no 'python ai/engine/src/approve.py' in the block; the replacement text present; origin review on the event; 400 on edit and delete; profile line as specified and the profile still loads" }
    - { scenario: "T9 (FR-08): failing approve.py for a prompt (no status write) and for a change (status write restored)", expected: "status_undone false and true on the result and the approval event; file bytes restored in the second case" }
    - { scenario: "T10 (FR-07 (c), FR-08, FR-09): static checks of chat.js", expected: "review request label without Edit and Delete; superseded card text without Approve; the undone sentence conditional on status_undone; no inline style or script, no HTML strings" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T10 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), git fixture project with the stub planner, 1440x900: approve a change; revise it through a proposal; Review and approve is offered again and succeeds; open a review, accept a revision, the card shows Superseded without Approve and Review and approve opens a new review; the review request shows 'Review request' without Edit and Delete; an acceptance review after a SHIP; a failing prompt approval says 'The approval failed.' only; no console message other than specified 4xx responses. Record each step in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) rule (iii) removed: T1 fails. (M2) _next_action ignores approvals: T3 fails. (M3) changed() always None: T4 fails. (M4) approve check without binding comparison: T4 fails. (M5) engine evidence files left out of the binding: T5 fails. (M6) review without binding treated as unchanged: T6 fails. (M7) approve.py hint not replaced: T8 fails. (M8) status_undone always true: T9 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-81d5b289-webui-approval-workflow-gaps.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) and fix(webui) for code, test(webui) for tests, docs(dev) for the design, report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace 'and 2026-12-08 (v1.9).' with
        'and 2026-12-08 (v1.9) and 2026-12-11 (v1.10).'
    (b) §7.1: after the bullet '  - An item is closed when all its
        documents are in `closed/` folders.' add the bullet
        '- Amendment v1.10 (operator decisions 2026-12-11, increment 3
        change 1): a stage with evidence also needs approval when an open
        document of it has the status that approval completes
        (`approval_status.from`), as after a status reset. The next action
        names the first stage that needs approval before any other missing
        entry, and "complete the <stage> document" when the stage's
        document exists. Each work item carries the engine result
        (`status`, `rc`) when the current run names it.'
        (one bullet, one line in the file).
    (c) §7.4: after the paragraph that begins 'Review cards (v1.9,
        FR-07-01)' add this paragraph:
        'Review binding (v1.10, operator decisions 2026-12-11): a review
        records the content it was opened on: the blob hashes of the
        stage's documents (the rule `approve.py` uses) or, for a stage
        without evidence, the engine result and the blob hashes of
        `work-summary.txt` and `awaiting-approval.md`. When that content
        changes, the review is superseded: a `supersede` event records the
        reason, the card loses Approve, Review and approve opens a new
        review, and an Approve on the superseded review is refused (409).
        A review recorded before v1.10 has no binding and counts as
        superseded. A failed approval reports an undone status change only
        when one was made.'
        (one paragraph, one line in the file).
    (d) §8.2: after numbered item 3 and before the paragraph that begins
        'Message actions (v1.7, FR-03-06)', add this paragraph:
        'Context block additions (v1.10): for a work-item session, the
        engine result when the current run names the item and the stages
        that need approval; when the run shipped and a stage without
        evidence needs approval, the state folder's `work-summary.txt` and
        `awaiting-approval.md` (at most 8,000 characters each). The
        `approve.py` commands in the stage report's missing entries are
        replaced by a pointer to Review and approve. The review request is
        marked `origin: review`; it reaches the model as an operator
        message and cannot be edited or deleted.'
        (one paragraph, one line in the file).
    (e) §8.3, row `work_status`: replace 'Stage report and next actions'
        with 'Stage report, next actions, stages that need approval and
        the engine result (v1.10)'.
    (f) §9.1, row ai/chat/sessions/<id>.jsonl: replace '`review`,
        `assessment`, `approval`, `card`' with '`review`, `assessment`,
        `approval`, `supersede`, `card`'.
    (g) Version History: add after the 1.9 row the row
        '| 1.10 | 2026-12-11 | §7.1 approval after a status reset, next action, engine result per work item; §7.4 review binding and superseded reviews; §8.2 engine result and evidence in the context block, approve.py pointer, review request origin; §8.3 `work_status`; §9.1 `supersede` events (change-81d5b289; operator decisions 2026-12-10 and 2026-12-11) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-10)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-01, FR-02, FR-05)" }
    - { path: "ai/webui/src/services/approvals.py", content: "modified (FR-08)" }
    - { path: "ai/webui/src/chat/reviews.py", content: "modified (FR-03, FR-04, FR-08)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-04, FR-07 (c), FR-08)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-05, FR-06, FR-07 (a))" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-05 description only)" }
    - { path: "ai/webui/src/server.py", content: "modified only if a route must pass origin or map the 409/400 errors" }
    - { path: "ai/governance/software-engineering/planner-profile.yaml", content: "the one line of FR-07 (b)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-07 (c), FR-08, FR-09)" }
    - { path: "ai/webui/static/app.css", content: "modified only if FR-09 needs a class" }
    - { path: "tests/webui/", content: "added cases and helpers; existing assertions unchanged except as constraints permit" }
    - path: "dev/reports/report-81d5b289-webui-approval-workflow-gaps.md"
      content: >
        Amendment 1: revise report v1.0 (on main) to v1.1; §5.0 records
        D-01 and its resolution by amendment 1; §7.0 lists both session
        branches. Report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, T1 to T10, browser smoke steps, M1 to M8); 4.0 Governance
        checks; 5.0 Deviations; 6.0 Observations, including what the
        operator should check live in solax-modbus; 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.
        Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-10 met; T1 to T10 pass; M1 to M8 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No approval of a superseded review; approvals.yaml written only by approve.py; the planner never approves; stages.py and the engine unchanged"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Web GUI increment 3, change 1 (operator decisions 2026-12-10 option A; 2026-12-11: M1 option a, M2 option a with blob-hash binding, M3 options 1 and 2a). The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in solax-modbus before closure. Out of scope: the reviewer's SHIP message (option 2b, dev/task.md with O-03) and the deliverable diff (dev/task.md). Amendment 1 (2026-12-11), after the first session stopped at D-01 (branch claude/compassionate-thompson-awp23f; design v1.10 and report v1.0 merged into main): option (a), FR-01 unchanged with an explanatory note, assertions 452 and 532 permitted to change, review-recording test helpers may add a binding, T2 extended, report v1.1."
```

Copyright (c) 2026 William Watson. MIT License.
