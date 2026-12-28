Created: 2026 December 22

```yaml
change_info:
  id: "change-6a18c2a1"
  title: "Remediation of change-af917615: help catalogue, forged or hidden audit findings, audit run write scope, auditor model, read-only register"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-6a18c2a1"
    issue_iteration: 1
    prompt_ref: "prompt-6a18c2a1"

source:
  type: "issue"
  reference: "issue-6a18c2a1"
  description: "Remediation round of change-af917615 (audit-af917615 F-01, F-02, F-06, F-07, F-08; planner review P-01)."

scope:
  summary: >
    The help catalogue gains the Task register and Audits screens. Only
    dispositions the GUI recorded count, and no finding block disappears
    silently. An audit run's worker writes only in the state folder. The
    auditor model the operator chose is the one that runs. A register
    without rules is not written. The symlink refusal of report paths is
    tested.
  affected_components:
    - { name: "help catalogue", file_path: "ai/webui/src/help-catalogue.yaml", change_type: "modify" }
    - { name: "shared marker", file_path: "ai/core/src/scope.py", change_type: "modify" }
    - { name: "audit service", file_path: "ai/webui/src/services/audits.py", change_type: "modify" }
    - { name: "Audits screen", file_path: "ai/webui/src/plugins/audits/screen.js", change_type: "modify" }
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "chat runner", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "task register service", file_path: "ai/webui/src/services/tasks.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.26", sections: ["§7.6", "§7.9"] }
  out_of_scope:
    - "audit-af917615 F-03, F-04, F-05, F-09 and O-01 to O-07 (hardening batch)"
    - "The Settings entry of the help catalogue (batch B2)"

rational:
  problem_statement: "See issue-6a18c2a1."
  proposed_solution: "FR-01 to FR-06 below; precisions in prompt-6a18c2a1."
  requirements:
    - id: "FR-01"
      finding: "audit-af917615 F-01; FR-17-01, FR-17-04"
      text: "help-catalogue.yaml has screen entries for tasks (anchor 70-task-register) and audits (anchor 100-audits) and a text for every control of both screens."
    - id: "FR-02"
      finding: "audit-af917615 F-02 (forged dispositions); FR-11-05"
      text: "A dispositions block counts only when the GUI's marker line precedes it. The engine removes that marker from model-written text when it archives an audit report, so a marker in an archived report was written after the run. A block without the marker is ignored and reported."
    - id: "FR-03"
      finding: "audit-af917615 F-02 (hidden findings)"
      text: "A finding block is skipped only when it says No findings and has no field line. Every other block, and field lines outside a block, are listed as findings."
    - id: "FR-04"
      finding: "planner review P-01; CON-06"
      text: "When the audit recipes are selected and the task is not a T03 prompt, the worker's write scope is the state folder only."
    - id: "FR-05"
      finding: "audit-af917615 F-06; FR-11-02"
      text: "The auditor model of the operator's audit start is stored with the session and used for the proposed audit index of that target; the planner's value does not replace it."
    - id: "FR-06"
      finding: "audit-af917615 F-07, F-08"
      text: "The register is not written when the manifest has no task_register rules. The symlink refusal of report_path has a test."
  alternatives_considered:
    - "A marker without the engine's part (the audit's proposal): rejected; the auditor model could write the marker itself"
    - "Dispositions in a separate file: rejected; FR-11-05 records them in the report"
  benefits:
    - "The stop condition of change-af917615 can be met; audit runs are read-only by enforcement, not by instruction"
  risks:
    - "An audit recipe that writes outside the state folder would now be refused; the shipped recipe writes only state files"

technical_details:
  current_behavior: "See issue-6a18c2a1."
  proposed_behavior: "FR-01 to FR-06 above."
  implementation_approach: "Claude Code cloud session per prompt-6a18c2a1; planner review; operator merge; one verification audit."
  code_changes:
    - { component: "audits.py", file: "ai/webui/src/services/audits.py", change_summary: "FR-02, FR-03", functions_affected: ["_dispositions_span", "read_dispositions", "_with_block", "_render_block", "engine_findings", "_report"] }
    - { component: "orchestrator.py", file: "ai/engine/src/orchestrator.py", change_summary: "FR-02, FR-04", functions_affected: ["_archive_audit_artifacts", "main_async"] }
    - { component: "runner.py", file: "ai/webui/src/chat/runner.py", change_summary: "FR-05", functions_affected: ["audit_start", "_recorder"] }
    - { component: "tasks.py", file: "ai/webui/src/services/tasks.py", change_summary: "FR-06", functions_affected: ["register"] }
  interface_changes:
    - "GET /api/audits/ report views gain warnings (a list of texts)"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR, an engine run with a stub model, mutations, headless smoke."
  test_cases:
    - "See prompt-6a18c2a1 testing.unit_tests A1 to A10"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "a few hours of session work"
  implementation_steps:
    - "Baseline; FR-01; FR-04; FR-02; FR-03; FR-05; FR-06; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-af917615", "change-9d647a8e"]
  related_issues: ["issue-6a18c2a1", "issue-af917615"]

notes: "Remediation round of change-af917615 (dev/README.md §7.1 rule 3)."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-6a18c2a1-verification-2026-12-22; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
