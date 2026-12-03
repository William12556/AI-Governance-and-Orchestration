Created: 2026 December 3

```yaml
change_info:
  id: "change-b572aa29"
  title: "Closed work items add no Waiting for you entry and no notice"
  date: "2026-12-03"
  status: "verified"  # operator approval of the fix 2026-12-03 (as amendment 1 of change-1577d969); implemented 2026-12-03 (0a5632f); verified 2026-12-03 (audit-1577d969)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-b572aa29"
    issue_iteration: 1
    prompt_ref: "prompt-b572aa29"

source:
  type: "issue"
  reference: "issue-b572aa29"
  description: "Operator browser check in GTach, 2026-12-03."

scope:
  summary: >
    A closed work item is never inactive, adds no Waiting for you entry
    and adds no notice (inactive or anomaly). It stays in the items list
    with closed true, so Show closed and the details panel are unchanged.
  affected_components:
    - { name: "items service", file_path: "ai/webui/src/services/items.py", change_type: "modify" }
    - { name: "status service", file_path: "ai/webui/src/services/status.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_services.py", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.1"] }  # planner after review: one sentence
  out_of_scope:
    - "Report warnings (not tied to an item); the pipeline and table rules of change-1577d969; any other screen behaviour"

rational:
  problem_statement: "See issue-b572aa29."
  proposed_solution: "Exclude closed items at the three sites."
  alternatives_considered:
    - "Record approvals for historical items: rejected; closed records are immutable and approvals.yaml would be rewritten for the past"
  benefits:
    - "Waiting for you shows only actions that can be taken"
  risks:
    - "None beyond the changed lines; covered by tests and one mutation per site"

technical_details:
  current_behavior: "See issue-b572aa29 behavior.actual."
  proposed_behavior: "See prompt-b572aa29 FR-01, FR-02."
  implementation_approach: "Claude Code cloud session per prompt-b572aa29 on a session branch; planner review; operator browser check in GTach; merge fast-forward only. One verification audit covers change-1577d969 and change-b572aa29 together (governance P02.10.1)."
  code_changes:
    - { component: "items", file: "ai/webui/src/services/items.py", change_summary: "inactive false when closed", functions_affected: ["_build"] }
    - { component: "status", file: "ai/webui/src/services/status.py", change_summary: "waiting and notices skip closed items", functions_affected: ["dashboard"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest offline in tests/webui/test_webui_services.py with the existing fixture project."
  test_cases:
    - "A closed item at an approval stage with an old commit and an anomaly: not inactive, no waiting entry, no notice"
    - "The same item is still listed with closed true"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers on dev/ unchanged"

implementation:
  effort_estimate: "1 hour"
  implementation_steps:
    - "Baseline; three exclusions; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "None."

traceability:
  related_changes: ["change-1577d969 (Dashboard and Work items)", "change-8df7d823 (closed documents not checked)"]
  related_issues: ["issue-b572aa29"]

notes: "Abbreviated triple. Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial change record; approved by the operator on 2026-12-03 (fix approved as amendment 1 of change-1577d969)"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Amendment 1 (operator decision 2026-12-03): a closed item adds no notice of any kind; change-1577d969 T8 may give its closed item one active document (report-b572aa29 v1.0 §5.0 option 1). Resumed on branch claude/determined-galileo-2v1ar2"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Implemented in two sessions per prompt-b572aa29 (report-b572aa29 v1.1; merged 0a5632f, fast-forward). Operator browser check in GTach 2026-12-03: Waiting for you shows only the uncommitted changes; no notices; Work items with Show closed lists the closed items in stage order with chips, next actions and last activity. Cosmetic defect seen: rows scrolled under the table header remain visible above it (sticky header not at the top of the scroll area); recorded in dev/task.md for increment 2"]
  - version: "1.3"
    date: "2026-12-03"
    changes: ["Status verified: audit-1577d969-verification-2026-12-03 (with change-1577d969), no findings. Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
