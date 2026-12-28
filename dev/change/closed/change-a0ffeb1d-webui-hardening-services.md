Created: 2026 December 22

```yaml
change_info:
  id: "change-a0ffeb1d"
  title: "Web GUI RC1 hardening, services and engine"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-a0ffeb1d"
    issue_iteration: 1
    prompt_ref: "prompt-a0ffeb1d"

source:
  type: "issue"
  reference: "issue-a0ffeb1d"
  description: "Hardening batch part 1 of design-7d400678 §14.1: the services, the engine and the tests."

scope:
  summary: >
    Links no longer widen what the Logs screen and the guides may read. Stop,
    Start and audit start are consistent in the remaining edge cases.
    Commit-first commits exactly the review's documents and always records
    its commit. Git hooks see an unchanged environment, and the Git history
    shows a commit's diff. The test runner's output, targets and failure
    paths are corrected. Register links and audit dispositions keep a
    consistent state after a failure. The macOS test failures are removed.
  affected_components:
    - { name: "logs, tests, git, tasks, audits, approvals, status, help, writer services", file_path: "ai/webui/src/services/", change_type: "modify" }
    - { name: "chat runner, proposals, tools", file_path: "ai/webui/src/chat/", change_type: "modify" }
    - { name: "engine, git, logs plugins", file_path: "ai/webui/src/plugins/", change_type: "modify" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py", change_type: "modify" }
    - { name: "orchestrator", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.27", sections: ["§6.0", "§7.4 to §7.10", "§12.0"] }
  out_of_scope:
    - "Screens, guides and documents: change-a4efecdd (hardening part 2)"
    - "audit-9d647a8e F-07 (a GET with a foreign Origin): accepted as designed (§6.0; SameSite=Strict cookie, Host check, no CORS headers)"
    - "audit-250201d5 F-03 (hard links in guide folders): accepted; needs write access to a framework folder"
    - "audit-4ada53af F-12 (gate columns): done by change-9d647a8e FR-09"
    - "report-c33c9452 O-04 (a collect request stays open until the collect ends): accepted for RC1"

rational:
  problem_statement: "See issue-a0ffeb1d."
  proposed_solution: "FR-01 to FR-08 below; precisions in prompt-a0ffeb1d."
  requirements:
    - id: "FR-01"
      finding: "audit-6a770fc6 F-01, F-02; audit-250201d5 F-02 (security-relevant); CON-06"
      text: "A readable path, the state folder or the log archive folder that is, or passes through, a link inside the project admits nothing and is reported. A log or guide that is replaced by a link between check and read is not read."
    - id: "FR-02"
      finding: "audit-4ada53af F-03, F-04; audit-c33c9452 F-11; audit-af917615 F-04, O-04; FR-09-03"
      text: "A Stop given in the first second of a launched run is honoured. A finished run never blocks Start or Reset. An engine run does not start during a test run of the GUI. Engine start and audit start exclude each other. A run that would use the audit recipes because of a left-over audit index is announced before it starts."
    - id: "FR-03"
      finding: "audit-4ada53af F-05, F-06, F-11; FR-07-06"
      text: "Commit-first approves only when the proposal names exactly the review's uncommitted documents. A commit that was made is recorded whatever happens after it. A planner's commit message may not carry trailer lines."
    - id: "FR-04"
      finding: "audit-f7120c1b F-01; audit-4ada53af F-07, F-09, F-10; FR-12-03"
      text: "Paths are passed to git literally without an environment variable that reaches hooks. ssh never waits for a passphrase. A diverged branch is named as such. The Git history shows the message and diff of a selected commit."
    - id: "FR-05"
      finding: "audit-c33c9452 F-05 to F-08, O-01; audit-4ada53af F-08"
      text: "The offset of a log read accepts ASCII digits only. Test output appears within the publish interval also in quiet periods. A failed first record does not block the runner. The runner's output is bounded. A pytest node id is a valid target. Log line numbers are the same in the live log and in the stored run."
    - id: "FR-06"
      finding: "audit-af917615 F-03, F-05, F-09, O-07, D-07; planner review of change-6a18c2a1 and report-6a18c2a1 §6.0 items 1 to 3 (security-relevant)"
      text: "A register row is linked only when it is free and may be started, and the operator is told when it was not linked. A repeated Accept of dispositions opens no second session; Close moves both files or none. Every finding id of a report can receive a disposition. Every finding of an engine audit report is listed, also when one heading carries several findings or a No findings line stands beside other text; a report that cannot be decoded is listed and cannot be closed."
    - id: "FR-07"
      finding: "macOS suite 2026-12-20; dev/README.md §7.0 item 2"
      text: "Tests restore the engine logger, so that the log tests do not depend on what ran before them; test_d2_run_git_env does not depend on the platform's printenv."
    - id: "FR-08"
      finding: "audit-f7120c1b F-02"
      text: "The helper _validate_write_scope takes the protected set."
  alternatives_considered:
    - "Documenting GIT_LITERAL_PATHSPECS as a limitation: rejected; a pattern-scoped check in a project's hook would pass without checking"
    - "Skipping the failing tests on macOS: rejected; the release gate asks for a passing suite"
  benefits:
    - "The release gate items on security-relevant findings and on the macOS suite can be met"
  risks:
    - "The cause of the eleven macOS failures is inferred; the operator's run on the Mac confirms or refutes it"
    - "A project whose readable path is a link inside the project sees an error in Logs and must name the real folder"

technical_details:
  current_behavior: "See issue-a0ffeb1d and the named audits."
  proposed_behavior: "FR-01 to FR-08 above."
  implementation_approach: "Claude Code cloud session per prompt-a0ffeb1d, stacked after change-3da86f31; planner review; operator merge; verification audit after the queue."
  code_changes:
    - { component: "logs.py, help.py, tools.py", file: "ai/webui/src/", change_summary: "FR-01", functions_affected: ["_scan", "read", "guide_files", "_read_guide"] }
    - { component: "engine_control.py, orchestrator.py", file: "ai/core/src/, ai/engine/src/", change_summary: "FR-02, FR-08", functions_affected: ["start", "_remove_stale_stop", "_validate_write_scope"] }
    - { component: "runner.py, approvals.py, proposals.py", file: "ai/webui/src/", change_summary: "FR-03, FR-06", functions_affected: ["_accept_commit", "_approve_locked", "approve", "validate_commit", "_accept_dispositions"] }
    - { component: "git.py", file: "ai/webui/src/services/git.py", change_summary: "FR-04", functions_affected: ["run", "commit_locked", "diff", "show"] }
    - { component: "tests.py", file: "ai/webui/src/services/tests.py", change_summary: "FR-05", functions_affected: ["validate_targets", "Runner"] }
    - { component: "tasks.py, audits.py", file: "ai/webui/src/services/", change_summary: "FR-06", functions_affected: ["link_locked", "close", "finding_of"] }
  interface_changes:
    - "New route GET /api/git/show?hash="

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per finding, mutations, the suite with a polluted logger, headless smoke."
  test_cases:
    - "See prompt-a0ffeb1d testing.unit_tests H1 to H21"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes on Linux and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-07; FR-01; FR-08; FR-02; FR-03; FR-04; FR-05; FR-06; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-4ada53af", "change-f7120c1b", "change-c33c9452", "change-6a770fc6", "change-9d647a8e", "change-250201d5", "change-af917615"]
  related_issues: ["issue-a0ffeb1d"]

notes: "Hardening batch part 1 (dev/README.md §7.1)."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-22"
    changes: ["FR-06 extended: findings hidden in an engine audit report (planner review of change-6a18c2a1); approved by the operator"]
  - version: "1.3"
    date: "2026-12-28"
    changes: ["Status verified: audit-a0ffeb1d-verification-2026-12-22, findings closed by change-9dac8a16; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
