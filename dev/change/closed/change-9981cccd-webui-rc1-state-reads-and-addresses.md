Created: 2026 December 23

```yaml
change_info:
  id: "change-9981cccd"
  title: "Web GUI RC1, remediation of audit-ee853b77: state files of the engine, address parts in errors, bound models"
  date: "2026-12-23"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-9981cccd"
    issue_iteration: 1
    prompt_ref: "prompt-9981cccd"

source:
  type: "issue"
  reference: "issue-9981cccd"
  description: "F-01 to F-03, O-01, O-03, O-06 and O-07 of audit-ee853b77."

scope:
  summary: >
    The engine reads all its state files through one function that follows no
    link. The function that removes keys from provider errors also removes the
    query, the fragment and the ';' parameters of base_url. A malformed oMLX
    model list gives the state unknown.
  affected_components:
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py, gates.py", change_type: "modify" }
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "planner chat, oMLX admin client", file_path: "ai/webui/src/chat/runner.py, omlx_admin.py", change_type: "modify" }
    - { name: "guides", file_path: "ai/webui/doc/guide-webui.md, ai/engine/doc/guide-engine-operations.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.31", sections: ["no change; §6.0 and §9.1 state these rules already"] }
  out_of_scope:
    - "audit-ee853b77 O-02 (the SDK's HTTP client logs addresses at INFO; no handler writes them), O-04 (test run records written into a linked folder), O-05 (forms of an audit report without an entry), O-08"
    - "The engine's own work in a state folder that is itself a link: it reads and writes its files there; only the copies into the archives are left out (FR-01)"
    - "Reads and writes of the worker's MCP tools; they have their own path rules (the engine's write scope, the server's allowed folders)"
    - "Userinfo in base_url: no message shows it (audit-ee853b77 §5.2)"
    - "A credential of fewer than four characters in a query, fragment or ';' parameter"
    - "The JSON-escaped form of a value with '\"' or '\\' (report-9981cccd §6.0 item 1): neither character is allowed unencoded in a URL, and the percent-encoded form is replaced"
    - "A server that shows only a piece of a value or re-encodes it, for example as base64 (report-9981cccd §6.0 item 2)"

rational:
  problem_statement: "See issue-9981cccd."
  proposed_solution: "FR-01 to FR-03 below; precisions in prompt-9981cccd."
  requirements:
    - id: "FR-01"
      finding: "audit-ee853b77 F-02, O-03"
      text: "The engine neither reads a state file that is a link, nor appends to one, nor copies one into an archive. No text of a link's target reaches its log, its console, an archive or a request to a model. A run still ends as it does now: a linked BLOCKED.md blocks and a linked STOP stops. From a state folder that is or passes through a link below the project root, nothing is copied into an archive."
    - id: "FR-02"
      finding: "audit-ee853b77 F-03, O-01"
      text: "No error text of a provider (readiness, completion, stream, model list, oMLX call) shows the query, the fragment or a ';' parameter of base_url, as a whole or a value of it, in whatever part of the text it stands, with its traceback included."
    - id: "FR-03"
      finding: "audit-ee853b77 F-01, O-06"
      text: "A malformed oMLX model list gives the state unknown for each model. No answer of the bound models is kept longer than its normal time, also after an error. Every configuration that YAML can express gives an answer."
  alternatives_considered:
    - "Refusing a base_url with a query, a fragment or a ';' parameter (audit §8.0, first remedy): rejected; it would contradict existing tests that use such addresses with working providers, and stop configurations that work today"
    - "Replacing only the request path in the messages of await_ready (audit §8.0, second remedy): rejected; O-01 would stay"
    - "Correcting only the four reads that the audit names: rejected; the last two rounds each left neighbouring places"
    - "Accepting F-02 and F-03: rejected by the operator on 2026-12-23"
  benefits:
    - "The findings part of the RC1 release gate can be met"
  risks:
    - "A harmless query value of four or more characters is also replaced in error texts"
    - "An audit run in a linked state folder gives no archived report; the log names the reason"

technical_details:
  current_behavior: "See issue-9981cccd."
  proposed_behavior: "FR-01 to FR-03 above."
  implementation_approach: "The Claude Code cloud session of change-ee853b77 per prompt-9981cccd; planner review; operator merge; verification by the audit session of audit-ee853b77, limited to this change."
  code_changes:
    - { component: "orchestrator.py, gates.py", file: "ai/engine/src/", change_summary: "FR-01", functions_affected: ["read_state", "_archive_report", "_archive_audit_artifacts", "archive_prior_logs", "_parse_audit_items", "_extract_deliverables", "_annotate_blocked_return", "run_loop", "syntax_check"] }
    - { component: "providers.py", file: "ai/core/src/providers.py", change_summary: "FR-02", functions_affected: ["redact", "_without_address"] }
    - { component: "runner.py, omlx_admin.py", file: "ai/webui/src/chat/", change_summary: "FR-03", functions_affected: ["bound_models", "_ask_bound", "load_state"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per requirement, mutations, the suite with two Python versions."
  test_cases:
    - "See prompt-9981cccd testing.unit_tests J1 to J8"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one short session"
  implementation_steps:
    - "FR-02; FR-03; FR-01; guides; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-ee853b77", "change-3a3db5d6"]
  related_issues: ["issue-9981cccd"]

notes: "Exception to dev/README.md §7.1 rule 3 (one remediation round per batch), approved by the operator on 2026-12-23 before this change was written."

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-23"
    changes: ["Approved under the operator's standing approval of 2026-12-23, with FR-02 by removal instead of refusal and the observations of out_of_scope left until after RC1"]
  - version: "1.2"
    date: "2026-12-23"
    changes: ["Two limits of FR-02 named in out_of_scope after the planner review of report-9981cccd"]
  - version: "1.3"
    date: "2026-12-28"
    changes: ["Status verified: audit-9981cccd-verification-2026-12-23, findings closed by change-0c72a526; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
