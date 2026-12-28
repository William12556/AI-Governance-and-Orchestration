Created: 2026 December 19

```yaml
change_info:
  id: "change-c33c9452"
  title: "RC1 batch C1: Tests and Logs screens"
  date: "2026-12-19"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-c33c9452"
    issue_iteration: 1
    prompt_ref: "prompt-c33c9452"

source:
  type: "issue"
  reference: "issue-c33c9452"
  description: "RC1 batch C1, wave 1 (design-7d400678 v1.24 §14.1); runs in parallel with change-4ada53af (batch A) under §14.2 and dev/README.md §7.1."

scope:
  summary: >
    Two new plugins, tests and logs, with a test runner service and a log
    service, provide the Tests and Logs screens of FR-15 and FR-16 after the
    prototype views vTests and vLogs (design §7.13). Test targets are read
    from webui.test_targets, with a built-in local target when none is
    configured. Logs are the engine logs plus the files matched by
    webui.log_patterns. Settings are read only; the Settings screen that
    writes them comes in batch B.
  affected_components:
    - { name: "test runner service", file_path: "ai/webui/src/services/tests.py", change_type: "add" }
    - { name: "log service", file_path: "ai/webui/src/services/logs.py", change_type: "add" }
    - { name: "tests plugin", file_path: "ai/webui/src/plugins/tests/", change_type: "add" }
    - { name: "logs plugin", file_path: "ai/webui/src/plugins/logs/", change_type: "add" }
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "plugins README", file_path: "ai/webui/src/plugins/README.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.24", sections: ["§5.2", "§5.3", "§7.8", "§7.10", "§7.13", "§9.2"] }
  out_of_scope:
    - "Writing test targets, log patterns or readable paths (Settings, batch B)"
    - "The latest test result on the acceptance review card (FR-15-08, second sentence) and test runs in the work item details (FR-06-04): batch C2, because batch A changes the review code"
    - "The operator testing guide (DEP-09): batch C2"
    - "Engine, Git and approvals (batch A, parallel)"
    - "Changes to design-7d400678 or requirements-7d400678 (planner only)"

rational:
  problem_statement: "See issue-c33c9452."
  proposed_solution: "FR-01 to FR-07 below; precisions in prompt-c33c9452."
  requirements:
    - id: "FR-01"
      finding: "FR-15-04, design §9.2; operator decision 2026-12-19"
      text: >
        Test targets come from webui.test_targets in ai/config.yaml. When the
        key is absent or empty, one built-in target applies: name local, no
        prepare or collect, run '{python} -m pytest -q {targets}', levels
        targeted, integration and full suite. Invalid entries are shown with
        the reason and are not offered. The GUI stores no SSH keys or
        passwords.
    - id: "FR-02"
      finding: "FR-15-05, FR-15-06, design §6.0, §7.8"
      text: >
        A test run uses one target, one level and a targets list. It runs the
        target's prepare, run and collect commands in order as argument lists
        (no shell), with {python} and {targets} substituted, in the project
        root; output streams as tests.output events. Only one test run at a
        time; a run is refused while an engine run is in progress; Cancel ends
        the process group. Each finished run is recorded in
        <state_dir>/tests/<run-id>.json.
    - id: "FR-03"
      finding: "FR-15-01, FR-15-02, FR-15-05, FR-15-07, FR-15-08, prototype vTests"
      text: >
        Tests screen (plugin tests, order 60): a work-item picker; the five
        steps test plan (T04), test code, run, result (T05) and outcome with
        their state; target and level selection with the commands shown and
        the targets prefilled per level; Run and Cancel; streamed output;
        after a pass the next level is suggested; "Write test plan with
        planner" and "Propose result document (T05)" through the item's
        planner session; on failure "Create issue with planner" and "Ask
        planner about the failures"; the item's test runs.
    - id: "FR-04"
      finding: "FR-16-01, CON-06; operator decision 2026-12-19"
      text: >
        Log files: the engine logs (engine_*.LOG in the state folder and in
        loop.log_archive_dir) and the files matched by webui.log_patterns. A
        configured pattern must lie below ai/ or below one of
        webui.readable_paths; it lists its files explicitly, so a git-ignored
        file it matches is readable (CON-06, "unless listed").
    - id: "FR-05"
      finding: "FR-16-02 to FR-16-04, prototype vLogs"
      text: >
        Logs screen (plugin logs, order 80): the file list, a text filter, a
        file view that can follow a growing file, Collect from a test target
        (the target's collect command, refused while an engine or test run
        is in progress; the collected files are listed), and "Ask planner
        about these lines" to the project session or a work item's session.
    - id: "FR-06"
      finding: "NFR-01, design §6.0"
      text: >
        All new routes are under the existing security middleware. Paths from
        the browser are accepted only when they are in the current file list
        (logs) or validated test targets (tests). No command text comes from
        the browser or from a model.
    - id: "FR-07"
      finding: "plugins README"
      text: >
        ai/webui/src/plugins/README.md §4.0 gains rows for tests and logs
        (rows only; batch A adds its own rows).
  alternatives_considered:
    - "No default test target or log list until Settings exists: rejected (operator decision 2026-12-19)"
    - "Running target commands through a shell: rejected (design §6.0; pipes and && are left to project scripts)"
  benefits:
    - "Tests and logs are reached in the GUI; FR-15 and FR-16 are complete except the parts assigned to batch C2"
  risks:
    - "A project command that relies on shell syntax must be wrapped in a script; the screen shows the parsed argument list so this is visible"

technical_details:
  current_behavior: "See issue-c33c9452 behavior.actual."
  proposed_behavior: "FR-01 to FR-07 above; precisions in prompt-c33c9452."
  implementation_approach: "Claude Code cloud session per prompt-c33c9452 on a session branch, in parallel with change-4ada53af; planner review; operator merge (CLAUDE.md §4.0; the second merge of the wave uses --no-ff); one verification audit (P02.10.1); the combined live check after hardening (dev/README.md §7.1)."
  code_changes:
    - { component: "tests service", file: "ai/webui/src/services/tests.py", change_summary: "FR-01, FR-02", functions_affected: ["targets", "run", "cancel", "runs"] }
    - { component: "logs service", file: "ai/webui/src/services/logs.py", change_summary: "FR-04", functions_affected: ["files", "read"] }
    - { component: "plugins", file: "ai/webui/src/plugins/tests/, ai/webui/src/plugins/logs/", change_summary: "FR-03, FR-05", functions_affected: ["new"] }
  interface_changes:
    - "Routes under /api/tests/ and /api/logs/; event tests.output; run records in <state_dir>/tests/"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR with a temporary project, route tests through the security middleware, stub commands (small Python scripts) for prepare, run and collect, static front-end checks, mutations (not committed) and a headless Chromium smoke."
  test_cases:
    - "See prompt-c33c9452 testing.unit_tests V1 to V16 and smoke S1 to S6"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; smoke steps pass"

implementation:
  effort_estimate: "one to two days of session work"
  implementation_steps:
    - "Baseline; step 1 test targets and runner; step 2 Tests screen; step 3 log service and Logs screen; step 4 README rows; mutations; smoke; report. One commit per step at least."
  rollback_procedure: "Revert the implementation commits; the two plugins disappear from the sidebar."
  deployment_notes: "Propagate to solax-modbus for the combined live check after hardening."

traceability:
  related_changes: ["change-4ada53af"]
  related_issues: ["issue-c33c9452"]

notes: "RC1 batch C1 (design-7d400678 v1.24 §14.1). RC1 rules of dev/README.md §7.1 apply."

version_history:
  - version: "1.0"
    date: "2026-12-19"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-19"
    changes: ["Status approved by the operator; runs in parallel with change-4ada53af (wave 1)"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-c33c9452-verification-2026-12-19, findings closed by change-6a770fc6; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
