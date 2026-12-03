Created: 2026 December 3

```yaml
issue_info:
  id: "issue-b572aa29"
  title: "Dashboard lists closed work items in Waiting for you and Notices"
  date: "2026-12-03"
  status: "closed"  # change-b572aa29 verified 2026-12-03
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-b572aa29"
    change_iteration: 1

source:
  origin: "user_report"  # operator browser check in GTach, 2026-12-03
  description: >
    In GTach, the Dashboard of change-1577d969 (merged de7a797) lists ten
    approvals for work items whose documents are all in closed/ (for
    example 'Approve prompt of 3f7a1b9c 1-rpm-bands') and reports such
    items as inactive (21 to 126 days), while the pipeline shows 0 and
    Work items shows no open item.

affected_scope:
  components:
    - { name: "items service", file_path: "ai/webui/src/services/items.py" }
    - { name: "status service", file_path: "ai/webui/src/services/status.py" }
  designs:
    - { design_ref: "design-7d400678 v1.3 §7.1 (closed item definition)" }
  version: "main de7a797"

behavior:
  expected: >
    A closed work item (all documents in closed/) is immutable and needs no
    action: it is never inactive and adds no Waiting for you entry and no
    notice. It remains visible with Show closed and in its details.
  actual: >
    Items closed before approval tracking have no entries in
    ai/approvals.yaml, so stages.scan places them at their first approval
    stage; the Waiting for you list and the inactive and anomaly notices
    include them.
  impact: "The Dashboard shows actions that cannot and need not be taken, and hides the real ones among them."
  workaround: "None in the GUI."

analysis:
  root_cause: >
    Specification defect in prompt-1577d969 FR-03 and FR-04 (planner):
    closed items were excluded from the pipeline and the default table but
    not from the waiting list, the inactive flag and the notices.
    items.py _build sets inactive from current_stage only (:166);
    status.py dashboard builds waiting (:66-84) and notices (:92-101) over
    all items.
  technical_notes: "Same principle as change-8df7d823 (closed documents are not checked): closed records are immutable."

resolution:
  approach: "To be defined in change-b572aa29."
  change_ref: "change-b572aa29"

traceability:
  design_refs: ["design-7d400678 §7.1"]
  change_refs: ["change-b572aa29", "change-1577d969"]

notes: "Operator approval of the fix 2026-12-03, given as amendment 1 of change-1577d969 before it was found that the branch had already been merged; recorded as a separate remediation change because the closed prompt-1577d969 is immutable."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Status resolved: change-b572aa29 implemented and merged (0a5632f, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status closed: change-b572aa29 verified (audit-1577d969-verification-2026-12-03). Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
