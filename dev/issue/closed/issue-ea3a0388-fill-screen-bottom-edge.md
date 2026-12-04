Created: 2026 December 4

```yaml
issue_info:
  id: "issue-ea3a0388"
  title: "List screens extend below the context panel, so their last row or card cannot be fully shown"
  date: "2026-12-04"
  status: "closed"  # change-ea3a0388 verified 2026-12-04
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-ea3a0388"
    change_iteration: 1

source:
  origin: "code_review"  # audit-7517d2b2-verification-2026-12-04 F-01; operator browser check 2026-12-04
  description: >
    audit-7517d2b2 F-01 (regression of change-7517d2b2): in over/under with
    the chat at 85 % and no selection, the list card extends 20 px below
    the context panel, which no longer scrolls, so the last row cannot be
    fully shown. Operator check in GTach 2026-12-04: on Documents, the
    bottom edge of the last card of the details area cannot be scrolled
    into view.

affected_scope:
  components:
    - { name: "shell styles", file_path: "ai/webui/static/app.css" }
    - { name: "split helper", file_path: "ai/webui/static/split.js" }
  designs:
    - { design_ref: "requirements-7d400678 FR-01-08" }
  version: "main a5d9f32"

behavior:
  expected: "A list screen fits entirely inside the context panel; the last row of the list and the last card of the details area can always be scrolled fully into view, at any chat divider and list divider position, in both layouts."
  actual: "Parts of the fill screen lie below the panel's bottom edge: the list's minimum height (.fill>.tscroll min-height:90px, app.css :76) when the panel is small, and a few pixels at the bottom of the details area at the default position."
  impact: "The last row or the bottom of the last card is hidden; FR-01 of change-7517d2b2 is not met at small panel heights."
  workaround: "Move the chat divider or collapse the last group."

analysis:
  root_cause: "The fill screen's parts do not all shrink to the panel height; the exact contributions (minimum heights, margins of the divider and cards, padding) are to be measured by the implementing session."
  technical_notes: "Remediation round of change-7517d2b2 under governance P02.11 (one round)."

resolution:
  approach: "To be defined in change-ea3a0388."
  change_ref: "change-ea3a0388"

traceability:
  design_refs: ["requirements-7d400678 FR-01-08"]
  change_refs: ["change-ea3a0388", "change-7517d2b2"]

notes: "Operator approval of the remediation 2026-12-04."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Status closed: change-ea3a0388 implemented and merged (f252a56) and verified (audit-ea3a0388-verification-2026-12-04). Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
