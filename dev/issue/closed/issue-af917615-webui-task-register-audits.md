Created: 2026 December 20

```yaml
issue_info:
  id: "issue-af917615"
  title: "The web GUI has no Task register or Audits screen"
  date: "2026-12-20"
  status: "closed"
  severity: "high"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-af917615"
    change_iteration: 1

source:
  origin: "requirement_change"  # RC1 plan, design-7d400678 v1.26 §14.1 batch B1
  test_ref: "dev/reports/report-7d400678-rc1-coverage.md §3.0 (FR-10, FR-11)"
  description: >
    FR-10 (task register) and FR-11 (audits) are not implemented; the
    manifest has no task_register block (DEP-04). Operator decisions
    2026-12-20: batch B is split into B1 (Task register, Audits) and B2
    (Settings); an ad-hoc audit is started through a planner-proposed audit
    index (design-7d400678 v1.26 §7.9).

affected_scope:
  components:
    - { name: "task register and audit services", file_path: "ai/webui/src/services/" }
    - { name: "new plugins", file_path: "ai/webui/src/plugins/tasks/, ai/webui/src/plugins/audits/" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py" }
    - { name: "manifest", file_path: "ai/governance/software-engineering/manifest.yaml" }
  designs:
    - { design_ref: "design-7d400678 v1.26 §7.6, §7.9, §8.3, §8.4, §10.2, §14.1, §14.2" }
  version: "main after the merge of change-6a770fc6"

reproduction:
  steps:
    - "Start the web GUI in a downstream project; there is no Task register or Audits screen."
  frequency: "always"

behavior:
  expected: "Task register and Audits screens as in requirements FR-10 and FR-11 and the prototype views vTasks and vAudits."
  actual: "ai/task.md and audit reports are edited by hand; audits are prepared and started outside the GUI."
  impact: "RC1 cannot be released."
  workaround: "Edit the files and run the engine outside the GUI."

analysis:
  root_cause: "Not yet built (design-7d400678 §14.1 batch B1)."

resolution:
  approach: "change-af917615 under the RC1 rules of dev/README.md §7.1."
  change_ref: "change-af917615"

traceability:
  design_refs: ["design-7d400678 v1.26"]
  change_refs: ["change-af917615"]
  test_refs: ["report-7d400678-rc1-coverage"]

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-af917615 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
