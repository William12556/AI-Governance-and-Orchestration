Created: 2026 December 9

```yaml
issue_info:
  id: "issue-866fc4ca"
  title: "In Over/under with the chat at its highest share, the context panel is too low to select a list row"
  date: "2026-12-09"
  status: "closed"  # change-866fc4ca verified 2026-12-09 (audit-866fc4ca)
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-866fc4ca"
    change_iteration: 1

source:
  origin: "user_report"  # operator live check in Safari, GTach, 2026-12-09
  description: >
    Operator live check of change-b93e1a9b in Safari: in Over/under with the
    chat divider at its highest position (chat share 0.85), the context
    panel is about 100 px high. The Work items and Documents heads take
    almost all of it, the list shrinks to a sliver, no row can be clicked,
    and the details heading is cut. Side by side works. FR-13 of
    change-b93e1a9b (every part inside the panel) holds; the screen is
    unusable in a layout reachable with one drag.

affected_scope:
  components:
    - { name: "shell styles", file_path: "ai/webui/static/app.css" }
    - { name: "shell", file_path: "ai/webui/static/app.js" }
  designs:
    - { design_ref: "requirements-7d400678 FR-01-08" }
  version: "main edb2edc"

behavior:
  expected: "In Over/under the context panel keeps a minimum height at every chat divider position, enough for the screen head, the list header with at least one row and the details heading."
  actual: "The chat region takes (100vh - header) x share with share up to 0.85, leaving about 100 px at a 900 px window."
  impact: "Work items and Documents cannot be used until the divider is moved."
  workaround: "Drag the chat divider down or use Side by side."

analysis:
  root_cause: "app.css 'body.stack aside' height is calc((100vh - var(--hdr)) * var(--chf)) with no bound for the context panel; app.js clamps the share only to 0.15 to 0.85."
  technical_notes: "Remediation round of change-b93e1a9b under governance P02.11 (one round)."

resolution:
  approach: "To be defined in change-866fc4ca."
  change_ref: "change-866fc4ca"

traceability:
  design_refs: ["requirements-7d400678 FR-01-08"]
  change_refs: ["change-866fc4ca", "change-b93e1a9b"]

notes: "Operator approval of the remediation 2026-12-09."

version_history:
  - version: "1.0"
    date: "2026-12-09"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-866fc4ca implemented and merged (cc69ee1) and verified (audit-866fc4ca-verification-2026-12-09). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
