Created: 2026 December 22

```yaml
issue_info:
  id: "issue-a4efecdd"
  title: "Web GUI RC1 hardening, screens and documents: deferred findings of batches A, B1, C1 and C2"
  date: "2026-12-22"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-a4efecdd"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-9d647a8e F-03 to F-06, F-08, O-03, O-04, O-07; audit-250201d5 F-01, F-04; audit-c33c9452 F-08, F-09, O-02; audit-af917615 O-01, O-02; audit-4ada53af O-01, O-02; live check 2026-12-18 LC6-01"
  description: >
    Low findings deferred to the hardening batch (dev/README.md §7.1 rule 4)
    that concern the screens, the guides and the repository's documents. One
    of them leaves a requirement unmet: the open Settings drawer covers the
    chat composer's Send button (LC6-01; FR-01-10).

affected_scope:
  components:
    - { name: "shell and chat", file_path: "ai/webui/static/" }
    - { name: "Work items, Engine, Tests, Logs, Audits screens", file_path: "ai/webui/src/plugins/" }
    - { name: "work items service", file_path: "ai/webui/src/services/items.py" }
    - { name: "guides and documents", file_path: "ai/webui/doc/, ai/engine/doc/, docs/, README.md, CLAUDE.md" }
    - { name: "propagation", file_path: "bin/propagate.sh" }
  designs:
    - { design_ref: "design-7d400678 v1.27 §4.0, §7.1, §7.8, §7.12, §7.13, §8.0" }
  version: "main a7ef449 plus the session branch after change-a0ffeb1d"

reproduction:
  steps:
    - "See the named audits for each finding."
    - "LC6-01: open the chat's Settings drawer; the Send button is covered."
  frequency: "always"

behavior:
  expected: "FR-01-10 and FR-17-01 met on every screen; links reach their target; the guides describe the delivered GUI; version histories are unaltered records."
  actual: "As listed."
  impact: "FR-01-10 is unmet; the combined RC1 live check would find these points again."
  workaround: "Close the drawer before sending."

analysis:
  root_cause: "Deferred under dev/README.md §7.1 rule 4, or outside the file lists of the batches."

resolution:
  approach: "change-a4efecdd, hardening batch part 2 (dev/README.md §7.1)."
  change_ref: "change-a4efecdd"

traceability:
  design_refs: ["design-7d400678 v1.27"]
  change_refs: ["change-a4efecdd"]
  test_refs: ["audit-9d647a8e-verification-2026-12-21", "audit-250201d5-verification-2026-12-21", "audit-c33c9452-verification-2026-12-19", "audit-af917615-verification-2026-12-21", "audit-4ada53af-verification-2026-12-20", "report-7d400678-live-check-five-changes"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-a4efecdd verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
