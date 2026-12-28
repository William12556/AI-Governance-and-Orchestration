Created: 2026 December 20

```yaml
change_info:
  id: "change-f7120c1b"
  title: "Remediation of change-4ada53af: literal git pathspecs; STOP and STOPPED.md as protected signal files"
  date: "2026-12-20"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-f7120c1b"
    issue_iteration: 1
    prompt_ref: "prompt-f7120c1b"

source:
  type: "issue"
  reference: "issue-f7120c1b"
  description: "Remediation round of change-4ada53af (audit-4ada53af F-01, F-02; P02.11)."

scope:
  summary: >
    The git service passes every path to git as a literal path
    (GIT_LITERAL_PATHSPECS=1), so a commit, add, rm --cached and diff act
    only on the named files. STOP and STOPPED.md become protected signal
    files, so the worker can neither write nor delete them.
  affected_components:
    - { name: "git service", file_path: "ai/webui/src/services/git.py", change_type: "modify" }
    - { name: "write scope", file_path: "ai/core/src/scope.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_git.py, tests/engine/test_engine_stop.py", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.25", sections: ["§7.7", "§12.0"] }
  out_of_scope:
    - "audit-4ada53af F-03 to F-12 (hardening batch)"

rational:
  problem_statement: "See issue-f7120c1b."
  proposed_solution: "FR-01 and FR-02 below; precisions in prompt-f7120c1b."
  requirements:
    - id: "FR-01"
      finding: "audit-4ada53af F-01 (security-relevant)"
      text: >
        GIT_ENV gains GIT_LITERAL_PATHSPECS=1, so every git command of the
        service treats paths as literal names. A commit of a selection
        contains exactly the selected files; diff and diff-stat show only the
        named file.
    - id: "FR-02"
      finding: "audit-4ada53af F-02 (security-relevant)"
      text: >
        scope.SIGNAL_FILES gains 'STOP' and 'STOPPED.md'. A worker write or
        delete of either file is refused as a scope violation; the
        orchestrator itself and engine_control still write and remove them.
  alternatives_considered:
    - "Refusing paths that contain pathspec magic characters: rejected; literal pathspecs cover all forms and keep such files committable"
  benefits:
    - "A commit cannot take more than the operator selected; the Stop cannot be defeated by model output"
  risks:
    - "None known: the service never relies on pathspec patterns"

technical_details:
  current_behavior: "See issue-f7120c1b."
  proposed_behavior: "FR-01 and FR-02 above."
  implementation_approach: "Claude Code cloud session per prompt-f7120c1b; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); the combined RC1 live check."
  code_changes:
    - { component: "git service", file: "ai/webui/src/services/git.py", change_summary: "FR-01", functions_affected: ["GIT_ENV"] }
    - { component: "write scope", file: "ai/core/src/scope.py", change_summary: "FR-02", functions_affected: ["SIGNAL_FILES"] }
  interface_changes:
    - "None"

dependencies:
  external: []

testing_requirements:
  test_approach: "New tests in the existing modules, mutations (not committed)."
  test_cases:
    - "See prompt-f7120c1b testing.unit_tests S1 to S4"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one hour of session work"
  implementation_steps:
    - "Baseline; FR-01; FR-02; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-4ada53af"]
  related_issues: ["issue-f7120c1b", "issue-4ada53af"]

notes: "Remediation round of change-4ada53af (P02.11; dev/README.md §7.1 rule 3)."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-20"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-f7120c1b-verification-2026-12-20; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
