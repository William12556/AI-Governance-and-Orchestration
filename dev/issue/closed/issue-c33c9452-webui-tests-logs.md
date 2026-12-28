Created: 2026 December 19

```yaml
issue_info:
  id: "issue-c33c9452"
  title: "The web GUI has no Tests or Logs screen"
  date: "2026-12-19"
  status: "closed"
  severity: "high"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-c33c9452"
    change_iteration: 1

source:
  origin: "requirement_change"  # RC1 plan, operator decisions 2026-12-18 and 2026-12-19
  test_ref: "dev/reports/report-7d400678-rc1-coverage.md §3.0 (FR-15, FR-16)"
  description: >
    RC1 is the full scope of requirements-7d400678 v1.1. FR-15 (Tests) and
    FR-16 (Logs) are not implemented. design-7d400678 v1.24 §14.1 assigns
    them to batch C1, wave 1, in parallel with batch A. ai/config.yaml of the
    downstream projects has no webui.test_targets or webui.log_patterns yet;
    the Settings screen that writes them comes in batch B. Operator
    decisions 2026-12-19: a built-in local test target and the engine logs
    as defaults.

affected_scope:
  components:
    - { name: "test runner service", file_path: "ai/webui/src/services/tests.py" }
    - { name: "log service", file_path: "ai/webui/src/services/logs.py" }
    - { name: "new plugins", file_path: "ai/webui/src/plugins/tests/, ai/webui/src/plugins/logs/" }
  designs:
    - { design_ref: "design-7d400678 v1.24 §5.2, §5.3, §6.0, §7.8, §7.10, §7.13, §9.2, §14.1, §14.2" }
  version: "main after the commit of the RC1 plan (requirements v1.1, design v1.24)"

reproduction:
  steps:
    - "Start the web GUI in a downstream project; there is no Tests or Logs screen."
  frequency: "always"

behavior:
  expected: "Tests and Logs screens as specified in requirements FR-15 and FR-16 and the prototype views vTests and vLogs."
  actual: "Tests are run and logs are read in a terminal."
  impact: "The GUI is not the single point of access required by requirements-7d400678 §1.0; RC1 cannot be released."
  workaround: "Use a terminal."

analysis:
  root_cause: "Not yet built: increment 5 of design-7d400678 §14.0 (now batch C1 of §14.1)."

resolution:
  approach: "Batch C1 of the RC1 plan, change-c33c9452, under the RC1 rules of dev/README.md §7.1."
  change_ref: "change-c33c9452"

traceability:
  design_refs: ["design-7d400678 v1.24"]
  change_refs: ["change-c33c9452"]
  test_refs: ["report-7d400678-rc1-coverage"]

version_history:
  - version: "1.0"
    date: "2026-12-19"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-c33c9452 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
