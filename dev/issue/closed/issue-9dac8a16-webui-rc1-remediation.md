Created: 2026 December 22

```yaml
issue_info:
  id: "issue-9dac8a16"
  title: "Web GUI RC1: findings of the four verification audits of 2026-12-22 and older security-relevant findings that block the release"
  date: "2026-12-22"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-9dac8a16"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-6a18c2a1 F-01, O-02, O-03; audit-3da86f31 F-01 to F-03, O-02; audit-a0ffeb1d F-01 to F-07, O-01 to O-04; audit-a4efecdd F-01, O-01"
  description: >
    The audits of change-6a18c2a1, change-3da86f31, change-a0ffeb1d and
    change-a4efecdd found two medium findings: findings of an engine audit
    report can disappear without notice (audit-a0ffeb1d F-01,
    security-relevant), and the test suite does not run with Python 3.11
    (audit-3da86f31 F-01). Security-relevant low findings and older
    security-relevant defects that the audits noticed also block the release
    (dev/README.md §7.0 item 2).

affected_scope:
  components:
    - { name: "audit service", file_path: "ai/webui/src/services/audits.py" }
    - { name: "engine control, scope, providers", file_path: "ai/core/src/" }
    - { name: "orchestrator, engine-mcp", file_path: "ai/engine/src/orchestrator.py, ai/engine/mcp/server.py" }
    - { name: "security, git, guides, trace, test runner, settings", file_path: "ai/webui/src/" }
    - { name: "tests", file_path: "tests/" }
  designs:
    - { design_ref: "design-7d400678 v1.29 §6.0, §7.5, §7.8, §7.9, §7.11, §9.1" }
  version: "main f2d0910"

reproduction:
  steps:
    - "See the named audits; each finding names its probe."
    - "Python 3.11: python3.11 -m pytest tests/core tests/engine tests/webui -q stops at collection."
  frequency: "always"

behavior:
  expected: "No medium and no security-relevant finding is open; the suite runs with Python 3.11 and newer."
  actual: "As listed."
  impact: "The release gate of dev/README.md §7.0 is not met. A security finding of an auditor can be lost."
  workaround: "None."

analysis:
  root_cause: "Rules about links, credentials and report formats were applied in some places and not in others; the sessions tested with a newer Python than the operator uses."

resolution:
  approach: "change-9dac8a16, the one remediation round of change-3da86f31 and change-a0ffeb1d (dev/README.md §7.1 rule 3), extended by operator decision to the low findings listed in the change."
  change_ref: "change-9dac8a16"

traceability:
  design_refs: ["design-7d400678 v1.29"]
  change_refs: ["change-9dac8a16"]
  test_refs: ["audit-6a18c2a1-verification-2026-12-22", "audit-3da86f31-verification-2026-12-22", "audit-a0ffeb1d-verification-2026-12-22", "audit-a4efecdd-verification-2026-12-22"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-9dac8a16 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
