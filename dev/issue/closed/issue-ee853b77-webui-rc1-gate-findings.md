Created: 2026 December 22

```yaml
issue_info:
  id: "issue-ee853b77"
  title: "Web GUI RC1: findings of audit-9dac8a16 that block the release gate"
  date: "2026-12-22"
  status: "closed"
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-ee853b77"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-9dac8a16 F-01 to F-04, O-01"
  description: >
    The verification audit of change-9dac8a16 found three security-relevant
    low findings (F-01 to F-03), a test gap (F-04) and a security-relevant
    observation (O-01). The operator's acceptance of F-01 to F-03, recorded
    in audit v1.1, was given in error and is withdrawn (audit v1.2).

affected_scope:
  components:
    - { name: "engine control, providers, document parsing", file_path: "ai/core/src/engine_control.py, providers.py, docs.py" }
    - { name: "orchestrator, engine-mcp", file_path: "ai/engine/src/orchestrator.py, ai/engine/mcp/server.py" }
    - { name: "audit service, status service, Engine plugin, planner context", file_path: "ai/webui/src/" }
  designs:
    - { design_ref: "design-7d400678 v1.30 §6.0, §7.9, §9.1" }
  version: "main f4cac90"

reproduction:
  steps:
    - "F-01: mcp-run.json or run.json as a link to a JSON file outside the project, or a linked state folder: the Engine screen shows content of the target."
    - "F-01, found by the planner while scoping: work-summary.txt and awaiting-approval.md are read through links too (chat/context.py _evidence); their text goes to the planner model, which can be an external provider."
    - "F-02: a base_url with userinfo and a model that the server does not list: the 'not ready' message in the engine log, in BLOCKED.md and on the Engine screen holds the credential."
    - "F-03: an engine report with a '- No findings.' block and a finding that stands only on a '#' line; a T08 record with a repeated severity key or a repeated findings key: the finding is not listed and the audit can be closed."
    - "F-04: mutation V9 (keys in key names of tool arguments are not replaced) survives."
    - "O-01: an ordinary loop run that ships while ai/state/audit-report.md exists is archived as an audit report that no auditor wrote."
    - "FR-17-01 (report-3a3db5d6 §1.0 item 2): the explanations of the task register's keywords are in the GUI's help catalogue (register.status-*), not in the governance model's manifest."
    - "Test run records (report-ee853b77 v1.0 §6.0 item 1): <state folder>/tests/<id>.json as a link, or a linked folder: the Tests screen shows content of the target."
  frequency: "always"

behavior:
  expected: "No security-relevant finding is open (dev/README.md §7.0 item 2)."
  actual: "As listed."
  impact: "The release gate is not met. F-02 needs only a credential in base_url and a wrong model name."
  workaround: "No credential in base_url; read an engine audit report in full before Close."

analysis:
  root_cause: "prompt-9dac8a16 named the reads, messages and report forms one by one instead of stating the rule for all of them."

resolution:
  approach: "change-ee853b77."
  change_ref: "change-ee853b77"

traceability:
  design_refs: ["design-7d400678 v1.30"]
  change_refs: ["change-ee853b77", "change-9dac8a16"]
  test_refs: ["audit-9dac8a16-verification-2026-12-22", "report-3a3db5d6 §1.0 item 2"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Open part of FR-17-01 added (operator decision 2026-12-22)"]
  - version: "1.2"
    date: "2026-12-23"
    changes: ["Test run records behind a link added (operator decision 2026-12-23)"]
  - version: "1.3"
    date: "2026-12-28"
    changes: ["Status closed: change-ee853b77 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
