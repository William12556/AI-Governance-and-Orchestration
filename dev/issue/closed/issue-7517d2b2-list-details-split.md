Created: 2026 December 4

```yaml
issue_info:
  id: "issue-7517d2b2"
  title: "Work items and Documents: the list pushes the details panel out of view"
  date: "2026-12-04"
  status: "closed"  # change-7517d2b2 verified 2026-12-04 with remediation change-ea3a0388
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-7517d2b2"
    change_iteration: 1

source:
  origin: "user_report"  # operator browser check in GTach, 2026-12-04
  description: >
    With many rows (GTach, Show closed), the Work items table and the
    Documents list take the whole context panel; the details panel of the
    selected item or document is clipped below them, so only part of its
    heading is visible.

affected_scope:
  components:
    - { name: "Work items screen", file_path: "ai/webui/src/plugins/items/screen.js" }
    - { name: "Documents screen", file_path: "ai/webui/src/plugins/docs/screen.js" }
    - { name: "shell styles", file_path: "ai/webui/static/app.css" }
  designs:
    - { design_ref: "requirements-7d400678 FR-01-08" }
  version: "main 61d87d8"

behavior:
  expected: >
    FR-01-08: a list takes the space available and scrolls within it; the
    elements below it stay directly beneath it and remain visible when the
    panel is resized.
  actual: >
    The list grows to its content and the details panel is pushed below
    the visible area (rules .fill, .fill>.tscroll, .fill>.details in
    app.css :74-77 do not bound the list in the shell's main area).
  impact: "Details of an item or document cannot be read with a long list."
  workaround: "Use search or filters to shorten the list."

analysis:
  root_cause: >
    Specification defect (planner): prompt-1577d969 and prompt-b82c3087
    gave the list the remaining height without reserving space for the
    details panel; the fixtures and browser checks used short lists.
  technical_notes: "Operator decision 2026-12-04: list and details separated by a draggable divider, as the chat divider."

resolution:
  approach: "To be defined in change-7517d2b2."
  change_ref: "change-7517d2b2"

traceability:
  design_refs: ["requirements-7d400678 FR-01-08", "design-7d400678 §3.1 (shell)"]
  change_refs: ["change-7517d2b2"]

notes: "Operator decisions 2026-12-04: split with a draggable divider; fixed as a separate change before work item 2b."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Status resolved: change-7517d2b2 implemented and merged (7b1ae0b, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-04"
    changes: ["Status closed: change-7517d2b2 verified with its remediation change-ea3a0388 (audit-ea3a0388-verification-2026-12-04). Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
