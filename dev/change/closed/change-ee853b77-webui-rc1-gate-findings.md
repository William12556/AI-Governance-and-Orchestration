Created: 2026 December 22

```yaml
change_info:
  id: "change-ee853b77"
  title: "Web GUI RC1, remediation of audit-9dac8a16 and register keywords in the manifest"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-ee853b77"
    issue_iteration: 1
    prompt_ref: "prompt-ee853b77"

source:
  type: "issue"
  reference: "issue-ee853b77"
  description: "F-01 to F-04 and O-01 of audit-9dac8a16; the open part of FR-17-01 (report-3a3db5d6 §1.0 item 2); test run records behind a link (report-ee853b77 v1.0 §6.0 item 1)."

scope:
  summary: >
    Reads of the engine's state files follow no link. Messages about a
    provider that is not ready hold no credential of its address. A finding
    on a heading line, and a repeated key in a T08 record, are listed. Only
    audit runs archive an audit report. The governance model's manifest
    explains the keywords of the task register.
  affected_components:
    - { name: "engine control, providers, document parsing", file_path: "ai/core/src/engine_control.py, providers.py, docs.py", change_type: "modify" }
    - { name: "orchestrator, engine-mcp", file_path: "ai/engine/src/orchestrator.py, ai/engine/mcp/server.py", change_type: "modify" }
    - { name: "audit service, status service, Engine plugin, planner context", file_path: "ai/webui/src/", change_type: "modify" }
    - { name: "manifest help texts, help catalogue, Task register screen", file_path: "ai/governance/software-engineering/manifest.yaml, ai/webui/src/help-catalogue.yaml, ai/webui/src/plugins/tasks/screen.js", change_type: "modify" }
    - { name: "manifest loader", file_path: "ai/core/src/manifest.py", change_type: "modify" }
    - { name: "test runner service", file_path: "ai/webui/src/services/tests.py", change_type: "modify" }
    - { name: "GUI guide", file_path: "ai/webui/doc/guide-webui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.31", sections: ["no change; §6.0, §7.9, §9.1 and §10.3 state these rules already"] }
  out_of_scope:
    - "audit-9dac8a16 O-02 to O-07"
    - "A block heading '## path :: name' whose name holds the finding while '- No findings.' stands below it (audit §5.1): the name cannot be told from a finding"
    - "A T08 findings block under another key, for example 'Findings:' or inside audit_info (audit §5.1)"
    - "A key as a path segment of base_url (accepted, change-9dac8a16)"

rational:
  problem_statement: "See issue-ee853b77."
  proposed_solution: "FR-01 to FR-07 below; precisions in prompt-ee853b77 and, for the loader (FR-06) and FR-07, in the operator decision of 2026-12-23 (report-ee853b77 v1.1 §1.0)."
  requirements:
    - id: "FR-01"
      finding: "audit-9dac8a16 F-01"
      text: "No content of a link's target in the engine's state folder, and none of a state folder that is or passes through a link, reaches a screen, engine-mcp or the planner. The engine status is still determined. The launch record is written without following a link, and the Engine screen gets only its known fields."
    - id: "FR-02"
      finding: "audit-9dac8a16 F-02"
      text: "No message of a provider that is not ready holds userinfo, query, fragment or a ';' parameter of base_url, in the log, in BLOCKED.md, on the console or on a screen."
    - id: "FR-03"
      finding: "audit-9dac8a16 F-03"
      text: "A heading of an engine report that is no block heading and has neither text nor a subheading below it is listed as a finding of severity unknown. A repeated key in a T08 record is listed as a finding of severity unknown, so that the audit cannot be closed before the operator has decided on it."
    - id: "FR-04"
      finding: "audit-9dac8a16 F-04"
      text: "A test covers the replacement of keys in key names of tool arguments."
    - id: "FR-05"
      finding: "audit-9dac8a16 O-01"
      text: "The engine archives an audit report only after a run that uses the audit recipes."
    - id: "FR-06"
      finding: "report-3a3db5d6 §1.0 item 2 (FR-17-01, CON-07, V-09)"
      text: "The explanations of the task register's keywords come from help.statuses of the governance model's manifest, as design §10.3 says, and no longer from the GUI's help catalogue. The loader reads task_register before help and drops unknown help.statuses keys only of a manifest without a task_register block, so that such a manifest stays valid."
    - id: "FR-07"
      finding: "report-ee853b77 v1.0 §6.0 item 1"
      text: "A test run record that is a link, or lies in a tests or state folder that is or passes through a link, is not read. The active run of the GUI process stays visible."
  alternatives_considered:
    - "Accepting F-01 to F-03 for RC1: recorded in audit v1.1 by mistake, withdrawn by the operator on 2026-12-22"
    - "Refusing a T08 record with repeated keys, as the audit recommends: rejected; the service leaves out a record that it cannot read, so the whole audit would disappear from the list"
    - "Status 'unknown' for a linked state folder: rejected; the refusal of a second start and of a role change during a run depend on the status"
    - "A section help.keywords in the manifest loader (report-3a3db5d6 §1.0 item 2): not needed; help.statuses accepts the statuses of task_register already"
    - "Changing the set-up of the loader's tests instead of the loader (report-ee853b77 v1.0 §1.0 option 2): rejected; a manifest from which a user removes task_register would be invalid"
  benefits:
    - "The findings part of the RC1 release gate can be met"
  risks:
    - "A report with an empty heading, other than 'Findings', gets an additional unknown entry, and the F-n numbers after it move; the operator looks once at engine reports that already have dispositions"

technical_details:
  current_behavior: "See issue-ee853b77."
  proposed_behavior: "FR-01 to FR-07 above."
  implementation_approach: "The open Claude Code cloud session per prompt-ee853b77, after change-3a3db5d6 is merged; planner review; operator merge; one verification audit together with change-3a3db5d6."
  code_changes:
    - { component: "engine_control.py, server.py, context.py, reviews.py, status.py, engine routes", file: "ai/", change_summary: "FR-01", functions_affected: ["_valid_record", "read_launch_record", "engine_state", "start", "_read_run_record", "_evidence", "_file_hash", "status"] }
    - { component: "providers.py", file: "ai/core/src/providers.py", change_summary: "FR-02", functions_affected: ["OpenAICompatProvider.await_ready", "AnthropicProvider.await_ready"] }
    - { component: "audits.py, docs.py", file: "ai/", change_summary: "FR-03", functions_affected: ["_sections", "engine_findings", "t08_findings", "_report"] }
    - { component: "orchestrator.py", file: "ai/engine/src/orchestrator.py", change_summary: "FR-05", functions_affected: ["main_async"] }
    - { component: "manifest.yaml, help-catalogue.yaml, tasks/screen.js", file: "ai/", change_summary: "FR-06", functions_affected: ["STATUS_TIP"] }
    - { component: "manifest.py, services/tests.py", file: "ai/", change_summary: "FR-06, FR-07", functions_affected: ["load_manifest", "_load_help", "read_run"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per requirement, mutations, the suite with two Python versions, a short headless smoke."
  test_cases:
    - "See prompt-ee853b77 testing.unit_tests H1 to H9; H10 for FR-07 (report-ee853b77 §3.0)"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one short session"
  implementation_steps:
    - "FR-02; FR-03; FR-01; FR-05; FR-04; FR-06; FR-07; guide; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-9dac8a16", "change-3a3db5d6"]
  related_issues: ["issue-ee853b77"]

notes: "Exception to dev/README.md §7.1 rule 3 (one remediation round per batch), approved with this change by the operator on 2026-12-22."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator, including the exception to dev/README.md §7.1 rule 3 and one joint verification audit with change-3a3db5d6"]
  - version: "1.2"
    date: "2026-12-22"
    changes: ["FR-06 added: keywords of the task register explained by the manifest; approved by the operator 2026-12-22"]
  - version: "1.3"
    date: "2026-12-23"
    changes: ["FR-06 with a change of the manifest loader; FR-07 added: test run records behind a link; operator decision 2026-12-23"]
  - version: "1.4"
    date: "2026-12-28"
    changes: ["Status verified: audit-ee853b77-verification-2026-12-23, findings closed by change-9981cccd; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
