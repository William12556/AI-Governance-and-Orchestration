Created: 2026 December 4

```yaml
change_info:
  id: "change-7517d2b2"
  title: "List and details separated by a draggable divider on Work items and Documents"
  date: "2026-12-04"
  status: "verified"  # operator approval 2026-12-04; implemented 2026-12-04 (7b1ae0b); remediated by change-ea3a0388; verified 2026-12-04 (audit-ea3a0388)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-7517d2b2"
    issue_iteration: 1
    prompt_ref: "prompt-7517d2b2"

source:
  type: "issue"
  reference: "issue-7517d2b2"
  description: "Operator browser check in GTach, 2026-12-04; operator decisions 2026-12-04."

scope:
  summary: >
    On Work items and Documents, when a row is selected the context panel
    is split into the list (above) and the details panel (below) by a
    draggable divider; each part scrolls on its own; the list's share is
    remembered per screen; without a selection the list uses the full
    height. The split is a small shared front-end helper in
    ai/webui/static/ used by both screens.
  affected_components:
    - { name: "shared split helper", file_path: "ai/webui/static/split.js", change_type: "add" }
    - { name: "Work items screen", file_path: "ai/webui/src/plugins/items/screen.js", change_type: "modify" }
    - { name: "Documents screen", file_path: "ai/webui/src/plugins/docs/screen.js", change_type: "modify" }
    - { name: "shell styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_screens.py", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["3.1"] }  # planner after review: one sentence on the shared split helper
  out_of_scope:
    - "Dashboard; the chat divider; any server code; screen content"

rational:
  problem_statement: "See issue-7517d2b2."
  proposed_solution: "Bound the screen to the context panel's height and divide it between list and details with a divider."
  alternatives_considered:
    - "Fixed split without divider; details to the right of the list: not chosen by the operator (2026-12-04)"
  benefits:
    - "Details are always visible; the operator chooses the balance"
  risks:
    - "Front-end layout without automated layout tests; mitigated: static checks, a headless browser measurement with a long list, and the operator's browser check"

technical_details:
  current_behavior: "See issue-7517d2b2 behavior.actual."
  proposed_behavior: "See prompt-7517d2b2 FR-01 to FR-04."
  implementation_approach: "Claude Code cloud session per prompt-7517d2b2 after operator approval, on a session branch; planner review; operator browser check in GTach; merge fast-forward only. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "split helper", file: "ai/webui/static/split.js", change_summary: "new", functions_affected: ["splitPane"] }
    - { component: "screens", file: "items/screen.js, docs/screen.js", change_summary: "use the helper", functions_affected: ["render"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Static checks in pytest; headless browser measurement (not committed) recorded in the report."
  test_cases:
    - "Both screens use the helper; CSS bounds the screen to the panel"
    - "With 60 rows and a selection, the details panel is inside the visible panel in both layouts"
  regression_scope: ["tests/webui"]
  validation_criteria:
    - "Full suite passes; operator check in GTach"

implementation:
  effort_estimate: "2 hours"
  implementation_steps:
    - "Baseline; helper; CSS; both screens; tests; browser measurement; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "None."

traceability:
  related_changes: ["change-1577d969 (Work items)", "change-b82c3087 (Documents, header fix)"]
  related_issues: ["issue-7517d2b2"]

notes: "Abbreviated triple. Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Approved by the operator on 2026-12-04, before implementation"]
  - version: "1.2"
    date: "2026-12-04"
    changes: ["Implemented per prompt-7517d2b2 (report-7517d2b2; merged 7b1ae0b, fast-forward). Operator browser check in GTach 2026-12-04: list and details split by the divider on Documents; details scroll on their own; dark mode follows the system. Cosmetic defect seen: the details area cannot be scrolled far enough to show the bottom edge of its last card (the bottom of the fill screen lies under the panel edge); recorded in dev/task.md for work item 2c with a fixed details heading"]
  - version: "1.3"
    date: "2026-12-04"
    changes: ["audit-7517d2b2-verification-2026-12-04: F-01 (low; regression: at chat 85 % without selection the list ends 20 px below the panel). Operator decision 2026-12-04: one remediation round (P02.11) by change-ea3a0388, which also covers the bottom-edge defect from the browser check (moved out of the 2c list)"]
  - version: "1.4"
    date: "2026-12-04"
    changes: ["Status verified: audit-ea3a0388-verification-2026-12-04 with remediation change-ea3a0388. Its F-01 (low: in windows about 700 px high or less, chat 85 %, a row selected, the fixed parts exceed the panel) remains after the one remediation round and is recorded in dev/task.md for work item 2c (P02.11). Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
