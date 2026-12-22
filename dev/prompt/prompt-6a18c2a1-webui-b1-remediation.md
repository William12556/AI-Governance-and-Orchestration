Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-6a18c2a1"
  task_type: "code_generation"
  source_ref: "change-6a18c2a1"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-6a18c2a1"
    change_iteration: 1

context:
  purpose: >
    Remediation round of change-af917615 (audit-af917615 F-01, F-02, F-06,
    F-07, F-08; planner review P-01): help catalogue entries, dispositions
    and findings that model text cannot forge or hide, an enforced
    read-only audit run, the operator's auditor model, and a read-only
    register that is not written.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. No other
    session changes code while this one runs. Read first: CLAUDE.md;
    dev/README.md §7.1; dev/audit/audit-af917615-verification-2026-12-21.md
    §5.3, §5.5, §6.0, §9.0; dev/reports/report-af917615-webui-task-register-audits.md
    §5.0; ai/webui/src/services/audits.py; ai/engine/src/orchestrator.py
    (_select_recipe_set, _archive_audit_artifacts, the write scope block of
    main_async after 'change-bdc6820f: write scope'); ai/core/src/scope.py
    (build_write_scope, check, signal_files);
    ai/governance/software-engineering/recipes/audit-work.yaml;
    ai/webui/src/chat/runner.py (audit_start, _accept_audit_index, send, the
    recorder passed to ToolSet, the handling of task_row);
    ai/webui/src/chat/proposals.py (the audit-index kind) and sessions.py
    (settings events and the index rebuild); ai/webui/src/services/tasks.py
    (register); ai/webui/src/help-catalogue.yaml and ai/webui/static/app.js
    (how a control's tip id is derived); the Task register and Audits
    screens; tests/webui/test_webui_audits.py, test_webui_tasks.py,
    test_webui_help.py; tests/engine/test_tracking_state_hygiene.py (T4),
    test_orchestrator_edge_cases.py and test_scope_gate_hardening.py (the
    tests that write audit-index.md).
  knowledge_references:
    - "dev/change/change-6a18c2a1-webui-b1-remediation.md (rational.requirements FR-01 to FR-06 are normative)"
    - "dev/issue/issue-6a18c2a1-webui-b1-remediation.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files."
    - "Existing tests: no existing assertion changes; any conflict: stop. In particular an archived audit report without the marker stays byte-identical to the state file (test_t4_audit_archive_does_not_overwrite), and T10 of test_webui_audits.py stays valid."
    - "Front end: no inline style, inline script or innerHTML; text through textContent."
    - "Docstrings and comments name change-6a18c2a1 and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them. audit-af917615 F-03, F-04, F-05 and F-09 belong to the hardening batch."
    - "Git (CLAUDE.md §4.0): session branch from origin/main; record the starting commit; commit and push after each FR; do not merge, open a pull request, force-push or rewrite history."
    - "Baseline: test_h5_every_screen_has_a_catalogue_entry fails before FR-01 and must pass after it. Any other baseline failure: record it, do not fix it, and judge the final run against it."

specification:
  description: >
    FR-01 to FR-06 of change-6a18c2a1 with the precisions below, in the order
    FR-01, FR-04, FR-02, FR-03, FR-05, FR-06; then mutations, smoke and
    report.
  requirements:
    functional:
      - "FR-01 help-catalogue.yaml: screens.tasks (title 'Task register', anchor 70-task-register) and screens.audits (title 'Audits', anchor 100-audits), each with a one-line purpose, placed in navigation order. controls: one text for every control of both screens, with the ids app.js derives (element id, label slug or input kind); for tasks at least the new-task field, Add, Ask planner to word it and the six actions; for audits at least target, auditor, Start ad-hoc audit, the three disposition actions, the reason field, Ask planner about this audit and Close audit. Correct the comment that says later batches add these entries: only Settings remains."
      - "FR-04 orchestrator main_async: when recipe_set is 'audit' and the task is not a T03 prompt (extract_deliverable_paths returned None, or the task is not a file), write_scope is S.build_write_scope(project_root, [], [], state_dir), so the worker writes only in the state folder. The manifest's writable_paths are not part of it. A T03 prompt keeps the scope of its deliverables, and a loop run without the audit recipes keeps project-root containment. The console and log lines name the scope as for a T03 prompt. The rule applies to worker mode and loop mode."
      - "FR-02 marker: one constant in ai/core/src/scope.py, DISPOSITIONS_MARKER = '<!-- aigo-gui: recorded dispositions -->', used by audits.py and the engine; no second copy of the text. audits.py: _dispositions_span returns a block only when the last non-empty line before its opening fence is exactly the marker; for an engine report the block must also be the last element of the file. _render_block writes the marker line directly before the fence, and a rewrite replaces marker and block together, so the file holds one marker and one GUI block. A fenced yaml block starting with 'dispositions:' without the marker is never read, replaced or removed; the report view then has warnings: ['The report text holds a dispositions block that was not recorded by the GUI; it is ignored.'] (warnings is [] otherwise), shown above the findings on the Audits screen. Both report formats follow the rule."
      - "FR-02 engine: _archive_audit_artifacts removes the marker's power from model text. When the report's bytes hold 'aigo-gui:' (any letter case), the archived copy is written with each occurrence replaced by 'removed-marker:' and a warning is logged naming the archived file; otherwise shutil.copy2 is used as now. The state file is not changed."
      - "FR-03 engine_findings: a block is skipped only when it has a '- No findings' line and no field line. A block with field lines is a finding even when a '- No findings' line is present. A block with neither is a finding with severity unknown and text 'This report entry has no readable finding; see the report.' A field line outside any block (for example after a heading that does not match the format) starts a finding with location '(no location)'. A field line is recognised with or without the bold markers and in any letter case. Numbering stays in file order."
      - "FR-05 runner.audit_start: before the request is sent, record a settings event {audit_request: {target, model}} in the session (model null when none was chosen), kept by an index rebuild as task_row is. When a reply of that session records an audit-index proposal for the same target, its model is set to the request's model (null means the reviewer role's model), whatever the planner passed, so the card shows the model that will run. Without an audit_request for that target the proposal keeps its own validated model. A successful Accept clears audit_request. _accept_audit_index itself needs no other change."
      - "FR-06 tasks.register: when the manifest has no task_register rules, no automatic fact is applied and nothing is written; the rows are shown as they are. With rules the behaviour is unchanged."
    technical:
      language: "Python; JavaScript (ES modules); YAML"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/, ai/engine/src/ and ai/core/src/"]

design:
  architecture: "The marker separates GUI-written text from model-written text; the engine guarantees that model text never carries it. The run type decides the audit write scope."
  components:
    - name: "recorded dispositions"
      type: "Constant (ai/core/src/scope.py) and functions (ai/webui/src/services/audits.py)"
      purpose: "Only dispositions the GUI recorded count (FR-02, FR-03)"
      interface:
        inputs: [{ name: "text", type: "str", description: "a report's text" }]
        outputs: { type: "dict", description: "dispositions, findings and warnings" }
      logic: ["marker line directly before the fence; unmarked blocks ignored and reported; every block with content listed"]
    - name: "audit archive and scope"
      type: "Python (ai/engine/src/orchestrator.py)"
      purpose: "Marker removed at archive time; audit worker limited to the state folder (FR-02, FR-04)"
      interface:
        inputs: [{ name: "recipe_set, task", type: "str", description: "the run's recipe set and task text" }]
        outputs: { type: "WriteScope", description: "the worker's write scope" }
      logic: ["audit recipes and no T03 prompt: state folder only"]
    - name: "audit request"
      type: "Python (ai/webui/src/chat/runner.py)"
      purpose: "The operator's auditor model reaches the proposal (FR-05)"
      interface:
        inputs: [{ name: "target, model", type: "str", description: "the audit start" }]
        outputs: { type: "settings event", description: "audit_request of the session" }
      logic: ["recorded before the request is sent; applied when the proposal is recorded; cleared by Accept"]
  dependencies:
    internal: ["ai/core/src/scope.py", "ai/core/src/engine_control.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "A1 (FR-01): test_h5_every_screen_has_a_catalogue_entry and the anchor test; every control id of the two screens as app.js derives it", expected: "pass; every id has a text" }
    - { scenario: "A2 (FR-04): stub engine runs with audit-index.md present and a task file that is no T03 prompt; the worker writes src/a.py, ai/task.md, ai/workspace/audit/audit-1a2b3c4d-report.md and the state folder's audit-report.md", expected: "the first three refused as outside the declared scope and unchanged; the last written" }
    - { scenario: "A3 (FR-04): the same task without audit-index.md; a T03 prompt with audit-index.md; an inline task text with audit-index.md", expected: "project-root containment; the prompt's deliverables; state folder only" }
    - { scenario: "A4 (FR-02): an engine report whose text holds an unmarked dispositions block for F-1", expected: "F-1 open; one warning; close refused with 409; a disposition by the GUI is appended after it and the unmarked block stays unchanged" }
    - { scenario: "A5 (FR-02): the auditor's report holds the marker (also in other letter case) and a block; it is archived by _archive_audit_artifacts", expected: "no marker in the archive; a warning in the log; F-1 open; the state file unchanged" }
    - { scenario: "A6 (FR-02): dispose twice, for an engine report and a T08 document; a marked block that is not the last element of an engine report", expected: "one marker and one block each; that block is not read" }
    - { scenario: "A7 (FR-03): blocks with fields and '- No findings.'; with neither; a field line after a heading without '::'; fields without bold markers; a plain No findings block", expected: "listed; listed with severity unknown; listed with '(no location)'; listed; skipped" }
    - { scenario: "A8 (FR-05): start with a chosen model and a planner proposal that omits it, or names another; a proposal for another target; an index rebuild between start and proposal; Accept", expected: "the chosen model in the proposal and in the engine start; the proposal's own model; the request kept; audit_request cleared" }
    - { scenario: "A9 (FR-06): GET /api/tasks/ with a manifest without rules and a register with a row of an accepted item; the same with rules", expected: "file unchanged byte for byte and the row shown; the row removed as before" }
    - { scenario: "A10 (F-07): a symlinked report in ai/workspace/audit/ through report_path, dispose, close and GET /report", expected: "404 each; the target unchanged" }
  edge_cases:
    - "A CRLF report keeps its line ends when the block is written or replaced."
    - "A report whose bytes are not valid UTF-8 is archived without an exception."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no failures; A1 to A10 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (K1) the audits screen entry removed from the catalogue: A1 fails. (K2) the audit scope rule removed: A2 fails. (K3) the marker not required: A4 fails. (K4) the archive does not remove the marker: A5 fails. (K5) a No findings line always skips the block: A7 fails. (K6) the planner's model wins: A8 fails. (K7) facts written without rules: A9 fails. (K8) the symlink check of report_path removed: A10 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (S1) the help buttons of Task register and Audits open their guide sections, and Close audit shows a tip; (S2) a report with an unmarked dispositions block shows the warning and Close stays disabled; after a disposition for every finding it closes; (S3) Start audit with a non-default model and a stub planner that omits the model: the card and the run show the chosen model. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-6a18c2a1-webui-b1-remediation.md dev/prompt/closed/ when done; leave the issue and change documents active"
  files:
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified (FR-01)" }
    - { path: "ai/core/src/scope.py", content: "modified (FR-02, the constant only)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-02 archive, FR-04 write scope)" }
    - { path: "ai/webui/src/services/audits.py", content: "modified (FR-02, FR-03)" }
    - { path: "ai/webui/src/plugins/audits/screen.js", content: "modified (FR-02, the warnings)" }
    - { path: "ai/webui/src/chat/runner.py, ai/webui/src/chat/sessions.py", content: "modified (FR-05; sessions.py only if the index rebuild needs the key)" }
    - { path: "ai/webui/src/services/tasks.py", content: "modified (FR-06)" }
    - { path: "tests/webui/test_webui_b1_remediation.py, tests/engine/test_audit_run_scope.py", content: "new (A1 to A10)" }
    - path: "dev/reports/report-6a18c2a1-webui-b1-remediation.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final, A1 to A10, K1 to K8,
        smoke S1 to S3); 4.0 Governance checks; 5.0 Deviations; 6.0
        Observations; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-06 met; A1 to A10 pass; K1 to K8 each fail their tests; smoke S1 to S3 pass"
  - "Full suite: no failures; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged"

notes: "Remediation round of change-af917615; one verification audit follows."
```

Copyright (c) 2026 William Watson. MIT License.
