Created: 2026 December 20

```yaml
change_info:
  id: "change-6a770fc6"
  title: "Remediation of change-c33c9452: long output lines, link containment, '@' targets, backslash patterns"
  date: "2026-12-20"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-6a770fc6"
    issue_iteration: 1
    prompt_ref: "prompt-6a770fc6"

source:
  type: "issue"
  reference: "issue-6a770fc6"
  description: "Remediation round of change-c33c9452 (audit-c33c9452 F-01 to F-04; P02.11). Runs in parallel with change-4ada53af; the files do not overlap."

scope:
  summary: >
    The test runner reads command output without the 64 KiB line limit and
    turns any failure of a command into status error after ending the
    process group. The log service lists a file only when its real path
    lies below the real path of the root that admitted it. Targets with a
    leading '@' are refused. Backslashes are refused in log patterns and
    readable paths.
  affected_components:
    - { name: "test runner service", file_path: "ai/webui/src/services/tests.py", change_type: "modify" }
    - { name: "log service", file_path: "ai/webui/src/services/logs.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_tests_service.py, tests/webui/test_webui_logs.py", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.25", sections: ["§7.8", "§7.10"] }
  out_of_scope:
    - "audit-c33c9452 F-05 to F-09 and F-11 (hardening batch)"
    - "Screen code (plugins/tests/, plugins/logs/)"

rational:
  problem_statement: "See issue-6a770fc6."
  proposed_solution: "FR-01 to FR-04 below; precisions in prompt-6a770fc6."
  requirements:
    - id: "FR-01"
      finding: "audit-c33c9452 F-01"
      text: >
        Output is read in chunks, split into lines by the runner; a line
        longer than 8,192 characters is published and recorded cut at 8,192
        characters with ' [line cut]'. Any exception in a command or the run
        (other than cancellation by the operator) ends the process group,
        sets status error with a message naming the exception type and the
        step, and writes the record. A run never ends with the initial
        status unless every step completed.
    - id: "FR-02"
      finding: "audit-c33c9452 F-02 (security-relevant)"
      text: >
        A pattern file is listed only when its real path lies below the real
        path of ai/ or of the readable path that admitted the pattern. An
        engine log is listed only when its real path lies below the real
        path of the state folder or of loop.log_archive_dir. read() applies
        the same check to the opened file.
    - id: "FR-03"
      finding: "audit-c33c9452 F-03 (security-relevant)"
      text: "A targets entry with a leading '@' is refused like a leading '-' (field targets)."
    - id: "FR-04"
      finding: "audit-c33c9452 F-04 (security-relevant)"
      text: "A log pattern or readable path containing '\\' is refused and listed in errors."
  alternatives_considered:
    - "Raising the StreamReader limit only: rejected; a long line would still be held whole in memory"
  benefits:
    - "No false pass; CON-06 holds for links; browser targets cannot carry options or argument files"
  risks:
    - "A log file that is a link to a file below the same root stays readable; a link to another allowed root is refused (accepted)"

technical_details:
  current_behavior: "See issue-6a770fc6."
  proposed_behavior: "FR-01 to FR-04 above."
  implementation_approach: "Claude Code cloud session per prompt-6a770fc6; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); the combined RC1 live check."
  code_changes:
    - { component: "tests service", file: "ai/webui/src/services/tests.py", change_summary: "FR-01, FR-03", functions_affected: ["_command", "_run", "validate_targets"] }
    - { component: "logs service", file: "ai/webui/src/services/logs.py", change_summary: "FR-02, FR-04", functions_affected: ["_inside", "listing", "read", "pattern and readable path checks"] }
  interface_changes:
    - "None"

dependencies:
  external: []

testing_requirements:
  test_approach: "New tests in the existing modules, mutations (not committed)."
  test_cases:
    - "See prompt-6a770fc6 testing.unit_tests R1 to R6"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "two hours of session work"
  implementation_steps:
    - "Baseline; FR-01; FR-02; FR-03; FR-04; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-c33c9452"]
  related_issues: ["issue-6a770fc6", "issue-c33c9452"]

notes: "Remediation round of change-c33c9452 (P02.11; dev/README.md §7.1 rule 3)."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-20"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-6a770fc6-verification-2026-12-20; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
