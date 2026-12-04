Created: 2026 December 4

```yaml
change_info:
  id: "change-ea3a0388"
  title: "List screens fit inside the context panel at every divider position"
  date: "2026-12-04"
  status: "verified"  # operator approval 2026-12-04; implemented 2026-12-04 (f252a56); verified 2026-12-04 (audit-ea3a0388)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-ea3a0388"
    issue_iteration: 1
    prompt_ref: "prompt-ea3a0388"

source:
  type: "issue"
  reference: "issue-ea3a0388"
  description: "Remediation round of change-7517d2b2 (audit-7517d2b2 F-01) together with the operator's bottom-edge finding."

scope:
  summary: >
    A fill screen (Work items, Documents) fits entirely inside the context
    panel: the list may shrink below its current 90 px minimum when the
    panel is small, and no margin, padding or minimum height places any
    part below the panel's bottom edge, so the last list row and the last
    details card can be scrolled fully into view at any chat and list
    divider position in both layouts.
  affected_components:
    - { name: "shell styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "split helper", file_path: "ai/webui/static/split.js", change_type: "modify" }  # only if needed
    - { name: "tests", file_path: "tests/webui/test_webui_screens.py", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Fixed details heading and audit-b82c3087 F-01 (work item 2c); Dashboard; chat; server code"

rational:
  problem_statement: "See issue-ea3a0388."
  proposed_solution: "Remove the parts that do not shrink; verify by measuring bottom edges in a headless browser across divider positions."
  alternatives_considered:
    - "Defer to 2c: rejected; F-01 is a regression and P02.11 requires it resolved before change-7517d2b2 closes"
  benefits:
    - "change-7517d2b2 can close; FR-01-08 met at every divider position"
  risks:
    - "Layout only verifiable in a browser; mitigated: measured matrix in the report and the operator's check"

technical_details:
  current_behavior: "See issue-ea3a0388 behavior.actual."
  proposed_behavior: "See prompt-ea3a0388 FR-01, FR-02."
  implementation_approach: "Claude Code cloud session per prompt-ea3a0388 on a session branch; planner review; operator browser check in GTach; merge fast-forward only. One verification audit covers change-7517d2b2 (with audit-7517d2b2) and change-ea3a0388."
  code_changes:
    - { component: "styles", file: "ai/webui/static/app.css", change_summary: "fill screen parts shrink and stay inside the panel", functions_affected: [] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Static CSS checks in pytest; headless browser measurement matrix (not committed) recorded in the report."
  test_cases:
    - "No minimum height on the list that exceeds the panel; existing CSS assertions unchanged"
    - "Measured: bottom edges inside the panel at chat 15, 45, 85 % and list share 15, 45, 85 %, both layouts, both screens"
  regression_scope: ["tests/webui"]
  validation_criteria:
    - "Full suite passes; measurement matrix all inside; operator check in GTach"

implementation:
  effort_estimate: "1-2 hours"
  implementation_steps:
    - "Baseline; measure; fix CSS; tests; measurement matrix; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "None."

traceability:
  related_changes: ["change-7517d2b2 (remediated)", "change-b82c3087 (header rule)"]
  related_issues: ["issue-ea3a0388"]

notes: "Abbreviated triple. Remediation round of change-7517d2b2 under governance P02.11; findings remaining after this round are recorded in the task register."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial change record; approved by the operator on 2026-12-04, before implementation"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Operator browser check in Safari in GTach 2026-12-04: list and details fit; the last details card's bottom edge is visible. Cosmetic point seen: when the details open, the selected row is not scrolled into the middle of the shrunken list; recorded for work item 2c"]
  - version: "1.2"
    date: "2026-12-04"
    changes: ["Status verified: audit-ea3a0388-verification-2026-12-04, together with change-7517d2b2. F-01 (low) recorded in dev/task.md for work item 2c (P02.11: no second remediation round). Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
