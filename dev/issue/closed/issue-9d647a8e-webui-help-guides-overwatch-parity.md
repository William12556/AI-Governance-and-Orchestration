Created: 2026 December 20

```yaml
issue_info:
  id: "issue-9d647a8e"
  title: "The web GUI has no help, tips or guides; Overwatch is still present; existing screens lack prototype parity"
  date: "2026-12-20"
  status: "closed"
  severity: "high"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-9d647a8e"
    change_iteration: 1

source:
  origin: "requirement_change"  # RC1 plan, design-7d400678 v1.26 §14.1 batch C2
  test_ref: "dev/reports/report-7d400678-rc1-coverage.md §3.0 (FR-06-04, FR-14, FR-15-08, FR-17); dev/task.md operator request R-08"
  description: >
    FR-17 (help and tips) and the guides DEP-08 (web GUI operator guide,
    operator request R-08) and DEP-09 (operator testing guide) are missing;
    the manifest has no help texts (DEP-10). Overwatch has not been removed
    (FR-14-03, DEP-11). Dashboard, Work items and Documents lack parts of the
    prototype views (design §7.13), the work item details lack engine runs,
    audit reports and test runs (FR-06-04), and the acceptance review card
    lacks the latest test result (FR-15-08). Screens cannot open a project or
    new session in the chat region (report-c33c9452 D-12, O-02); the Engine
    screen's gate columns come from the log, not the manifest
    (audit-4ada53af F-12, FR-09-05).

affected_scope:
  components:
    - { name: "help plugin and catalogue", file_path: "ai/webui/src/plugins/help/, ai/webui/static/" }
    - { name: "guides", file_path: "ai/webui/doc/, ai/governance/software-engineering/doc/" }
    - { name: "Overwatch", file_path: "ai/webui/src/overwatch.py and its references" }
    - { name: "existing screens", file_path: "ai/webui/src/plugins/dashboard/, items/, docs/, engine/screen.js" }
  designs:
    - { design_ref: "design-7d400678 v1.26 §7.12, §7.13, §10.3, §11.0, §14.1, §14.2" }
  version: "main after the merge of change-6a770fc6"

reproduction:
  steps:
    - "Start the web GUI; there is no Help screen, no tips and no help button; ai/webui/src/overwatch.py still exists."
  frequency: "always"

behavior:
  expected: "FR-06-04, FR-14, FR-15-08 and FR-17 met; guides shipped; the existing screens match their prototype views."
  actual: "As described."
  impact: "RC1 cannot be released; operators have no guide to the GUI."
  workaround: "None."

analysis:
  root_cause: "Not yet built (design-7d400678 §14.1 batch C2)."

resolution:
  approach: "change-9d647a8e under the RC1 rules of dev/README.md §7.1."
  change_ref: "change-9d647a8e"

traceability:
  design_refs: ["design-7d400678 v1.26"]
  change_refs: ["change-9d647a8e"]
  test_refs: ["report-7d400678-rc1-coverage"]

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-9d647a8e verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
