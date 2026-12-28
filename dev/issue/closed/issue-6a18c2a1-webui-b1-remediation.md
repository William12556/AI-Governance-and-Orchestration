Created: 2026 December 22

```yaml
issue_info:
  id: "issue-6a18c2a1"
  title: "Remediation of change-af917615: help catalogue, forged or hidden audit findings, audit run write scope, auditor model, read-only register"
  date: "2026-12-22"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-6a18c2a1"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-af917615-verification-2026-12-21 F-01, F-02, F-06, F-07, F-08; planner review 2026-12-22 P-01"
  description: >
    audit-af917615: stop condition not met. F-01 (medium): main fails
    test_h5_every_screen_has_a_catalogue_entry, because help-catalogue.yaml
    has no entries for tasks and audits. F-02 (medium, security-relevant):
    text the auditor model writes into an engine audit report can mark its
    findings as disposed or hide them, and Close then succeeds. F-06 (info,
    security-relevant): the operator's auditor model reaches Accept only
    through the planner's proposal. F-07 (info, security-relevant): the
    symlink refusal of report_path has no test. F-08 (info,
    security-relevant): a register without rules, shown as read-only, is
    still written.
    P-01 (medium, security-relevant; planner review, not in the audit): the
    engine builds a write scope only for a T03 prompt. The task file of an
    ad-hoc audit is not a T03 prompt, so the audit worker may write anywhere
    in the project, archived audit reports and source files included. The
    audit recipe forbids this in its text only.

affected_scope:
  components:
    - { name: "help catalogue", file_path: "ai/webui/src/help-catalogue.yaml" }
    - { name: "audit service", file_path: "ai/webui/src/services/audits.py" }
    - { name: "engine audit archive and write scope", file_path: "ai/engine/src/orchestrator.py" }
    - { name: "chat runner", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "task register service", file_path: "ai/webui/src/services/tasks.py" }
  designs:
    - { design_ref: "design-7d400678 v1.26 §7.6, §7.9" }
  version: "main 8b8a353"

reproduction:
  steps:
    - "F-01: run tests/webui/test_webui_help.py on main; one test fails."
    - "F-02: append a fenced yaml block starting with dispositions: to the text of an engine audit report; the Audits screen shows the findings as disposed and Close moves the report."
    - "F-02: add the line '- No findings.' to a finding block with a high severity; the finding is not listed."
    - "P-01: start an ad-hoc audit; the engine log says 'write scope: project root (task is not a T03 prompt)'."
  frequency: "always"

behavior:
  expected: "The suite passes on main; only the operator's dispositions count; every finding is listed; an audit worker writes only in the state folder; the operator's auditor model is used; a read-only register is not written."
  actual: "As described."
  impact: "The release gate is not met; an audit record can be altered by model output; an audit run can change source files."
  workaround: "None."

analysis:
  root_cause: "The catalogue entries were assigned to batch B2 although a test of batch C2 requires them (F-01). Dispositions and findings are read from model-written text without telling who wrote it (F-02). The write scope depends on the task being a T03 prompt, not on the run type (P-01)."

resolution:
  approach: "change-6a18c2a1, the one remediation round of change-af917615 (dev/README.md §7.1 rule 3)."
  change_ref: "change-6a18c2a1"

traceability:
  design_refs: ["design-7d400678 v1.26"]
  change_refs: ["change-af917615", "change-6a18c2a1"]
  test_refs: ["audit-af917615-verification-2026-12-21"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-6a18c2a1 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
