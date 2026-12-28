Created: 2026 December 23

```yaml
change_info:
  id: "change-0c72a526"
  title: "Web GUI RC1, remediation of audit-9981cccd: overlapping matches in redact, linked audit index"
  date: "2026-12-23"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-0c72a526"
    issue_iteration: 1
    prompt_ref: "prompt-0c72a526"

source:
  type: "issue"
  reference: "issue-0c72a526"
  description: "F-01 and F-02 of audit-9981cccd."

scope:
  summary: >
    The redaction of provider errors finds every match, also overlapping ones,
    and replaces each connected range. An audit run does not end with SHIP
    while its audit-index.md exists but is not read.
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "guide", file_path: "ai/engine/doc/guide-engine-operations.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/engine/test_rc1_state_reads.py", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-ael-orchestrator", sections: ["no change; §5.8 states the coverage check already"] }
  out_of_scope:
    - "audit-9981cccd F-03 (--task with another name of the state folder reads a linked task file; the operator names the file) and F-04 (unused branch of _archive_report)"
    - "audit-9981cccd O-01: an audit-index.md that is missing, a dangling link, emptied or checked off during a run ends in SHIP without the checks, as before change-9981cccd"
    - "The out_of_scope list of change-9981cccd v1.2"

rational:
  problem_statement: "See issue-0c72a526."
  proposed_solution: "FR-01 and FR-02 below; precisions in prompt-0c72a526."
  requirements:
    - id: "FR-01"
      finding: "audit-9981cccd F-01"
      text: "In an error text that passed redact, no character remains that belonged to an occurrence of the secret key or of a credential part of base_url, also when such occurrences overlap. All other characters stay as they are."
    - id: "FR-02"
      finding: "audit-9981cccd F-02"
      text: "While audit-index.md exists in the state folder but is not read (a link to an existing target, or no regular file), a run does not end with SHIP. The feedback and the log name the file and the reason, never the target. A regular file without read permission ends the run with an error, as before. Every other state of the index has the effect it has now."
  alternatives_considered:
    - "Replacing the secret key first and the address parts afterwards: rejected; pieces of address parts would remain, and a part could match inside a replacement"
    - "Accepting F-01: rejected; the correction is small, and accepting it would need an operator exception"
    - "Refusing the start of an audit run with a linked index: rejected; the link can also appear during the run, so the check of the loop is needed in any case"
  benefits:
    - "The findings part of the RC1 release gate can be met"
  risks:
    - "A linked index uses the iterations of the run without result, as before change-9981cccd"

technical_details:
  current_behavior: "See issue-0c72a526."
  proposed_behavior: "FR-01 and FR-02 above."
  implementation_approach: "The Claude Code cloud session of change-9981cccd per prompt-0c72a526; planner review; operator merge; verification by the audit session of audit-9981cccd, limited to this change."
  code_changes:
    - { component: "providers.py", file: "ai/core/src/providers.py", change_summary: "FR-01", functions_affected: ["_redacted"] }
    - { component: "orchestrator.py", file: "ai/engine/src/orchestrator.py", change_summary: "FR-02", functions_affected: ["_check_audit_scope", "run_loop"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per requirement, one of them with random texts against an independent check; mutations; the suite with two Python versions."
  test_cases:
    - "See prompt-0c72a526 testing.unit_tests L1 to L3"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one short session"
  implementation_steps:
    - "FR-01; FR-02; guide; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-9981cccd"]
  related_issues: ["issue-0c72a526"]

notes: "Exception to dev/README.md §7.1 rule 3 (one remediation round per batch), under the operator's standing approval of 2026-12-23."

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial change record, approved under the operator's standing approval of 2026-12-23"]
  - version: "1.1"
    date: "2026-12-23"
    changes: ["FR-02: an index without read permission ends the run with an error, without SHIP, as before (report-0c72a526 §5.0 item 1); accepted at the planner review"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-0c72a526-verification-2026-12-23; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
