Created: 2026 December 9

```yaml
change_info:
  id: "change-866fc4ca"
  title: "Context panel keeps a minimum height in Over/under"
  date: "2026-12-09"
  status: "verified"  # operator approval 2026-12-09; implemented and merged 2026-12-09 (cc69ee1); verified 2026-12-09 (audit-866fc4ca)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-866fc4ca"
    issue_iteration: 1
    prompt_ref: "prompt-866fc4ca"

source:
  type: "issue"
  reference: "issue-866fc4ca"
  description: "Remediation round of change-b93e1a9b (operator live check 2026-12-09)."

scope:
  summary: >
    In Over/under the chat region's height is bounded so that the context
    panel keeps at least CONTEXT_MIN (260 px), whatever the stored chat
    share. In a window too low for both, the context panel keeps its
    minimum and the chat region gets the rest. Side by side is unchanged.
  affected_components:
    - { name: "shell styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "shell", file_path: "ai/webui/static/app.js", change_type: "modify" }  # only if needed
    - { name: "tests", file_path: "tests/webui/test_webui_screens.py", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Side by side; the list share divider; the screens' content"

rational:
  problem_statement: "See issue-866fc4ca."
  proposed_solution: "A CSS bound on the chat region height (min of the share and the space left after CONTEXT_MIN); the stored share stays as it is."
  alternatives_considered:
    - "Lower the maximum share from 0.85: rejected; the usable share depends on the window height"
    - "Task register: rejected by the operator 2026-12-09"
  benefits:
    - "Work items and Documents usable at every divider position"
  risks:
    - "Very low windows leave little chat; mitigated: the chat region scrolls inside"

technical_details:
  current_behavior: "See issue-866fc4ca behavior.actual."
  proposed_behavior: "See prompt-866fc4ca FR-01, FR-02."
  implementation_approach: "Claude Code cloud session per prompt-866fc4ca; planner review; operator check in Safari; fast-forward merge. The verification audit of change-b93e1a9b's remediation covers this change."
  code_changes:
    - { component: "styles", file: "ai/webui/static/app.css", change_summary: "chat region height bounded by CONTEXT_MIN", functions_affected: [] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Static CSS checks in pytest; headless browser measurement (not committed) recorded in the report."
  test_cases:
    - "See prompt-866fc4ca testing.unit_tests T1, T2"
  regression_scope: ["tests/webui"]
  validation_criteria:
    - "Full suite passes; measurement matrix holds; operator check in Safari"

implementation:
  effort_estimate: "1-2 hours"
  implementation_steps:
    - "Baseline; CSS; tests; measurement; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator check in Safari: Over/under, chat divider at the top, select a row in Work items and in Documents."

traceability:
  related_changes: ["change-b93e1a9b (remediated)", "change-ea3a0388"]
  related_issues: ["issue-866fc4ca"]

notes: "Abbreviated triple. Remediation round of change-b93e1a9b under governance P02.11."

version_history:
  - version: "1.0"
    date: "2026-12-09"
    changes: ["Initial change record; remediation approved by the operator on 2026-12-09, before implementation"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-866fc4ca-verification-2026-12-09; F-01 (info) to dev/task.md; closes the remediation round of change-b93e1a9b; operator Safari check 2 passed (report-7d400678). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
