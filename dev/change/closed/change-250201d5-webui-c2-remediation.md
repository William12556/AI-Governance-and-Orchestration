Created: 2026 December 21

```yaml
change_info:
  id: "change-250201d5"
  title: "Remediation of change-9d647a8e: review card test line, symlinked guides, openSession with session ids"
  date: "2026-12-21"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-250201d5"
    issue_iteration: 1
    prompt_ref: "prompt-250201d5"

source:
  type: "issue"
  reference: "issue-250201d5"
  description: "Remediation round of change-9d647a8e (audit-9d647a8e F-01, F-02, O-01); runs in parallel with change-af917615 (batch B1)."

scope:
  summary: >
    The chat's review card of an acceptance stage states the latest test
    result; guide discovery accepts only regular files inside the guide
    folders; api.openSession also opens an existing session by its id.
  affected_components:
    - { name: "chat review card", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "item activity route", file_path: "ai/webui/src/plugins/items/routes.py", change_type: "modify" }
    - { name: "guide discovery", file_path: "ai/webui/src/chat/tools.py", change_type: "modify" }
    - { name: "shell api", file_path: "ai/webui/static/app.js", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.26", sections: ["§7.4", "§7.12"] }
  out_of_scope:
    - "audit-9d647a8e F-03 to F-08, O-02 to O-07 (hardening batch)"
    - "Changes to chat/runner.py, chat/reviews.py, chat/proposals.py (batch B1 touch points)"

rational:
  problem_statement: "See issue-250201d5."
  proposed_solution: "FR-01 to FR-03 below; precisions in prompt-250201d5."
  requirements:
    - id: "FR-01"
      finding: "audit-9d647a8e F-01; FR-15-08, FR-07-05"
      text: "A review card of a stage without evidence (review.engine set) states the latest test run of the item as 'Tests: n passed, m failed (date)' or 'Tests: none recorded', the same text as status.test_line; the Dashboard line stays."
    - id: "FR-02"
      finding: "audit-9d647a8e F-02"
      text: "guide_files lists an entry only when it is not a symlink, is a regular file, and its resolved path lies inside the resolved guide folder."
    - id: "FR-03"
      finding: "audit-9d647a8e O-01"
      text: "api.openSession(id, focus) also accepts an existing session id ('project', 'item-<8 hex>', 'new-<8 hex>') and opens that session, sending focus.send when given."
  alternatives_considered:
    - "Adding the test line in chat/reviews.annotate: rejected, B1 touches chat/ files"
  benefits:
    - "Stop condition of change-9d647a8e reachable; B1 screens open their sessions"
  risks:
    - "chat.js fetches item activity per acceptance card; cached per session load"

technical_details:
  current_behavior: "See issue-250201d5."
  proposed_behavior: "FR-01 to FR-03 above."
  implementation_approach: "Claude Code cloud session per prompt-250201d5; planner review; operator merge; one verification audit."
  code_changes:
    - { component: "chat.js", file: "ai/webui/static/chat.js", change_summary: "FR-01 test line; FR-03 openItem accepts session ids", functions_affected: ["reviewCard", "openItem", "loadSession"] }
    - { component: "tools.py", file: "ai/webui/src/chat/tools.py", change_summary: "FR-02", functions_affected: ["guide_files"] }
  interface_changes:
    - "GET /api/items/activity adds test_line; api.openSession accepts session ids"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit and route tests, static checks of chat.js and app.js, mutations, headless smoke."
  test_cases:
    - "See prompt-250201d5 testing.unit_tests R1 to R7"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "a few hours of session work"
  implementation_steps:
    - "Baseline; FR-02; FR-01; FR-03; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-9d647a8e", "change-af917615"]
  related_issues: ["issue-250201d5", "issue-9d647a8e"]

notes: "Remediation round of change-9d647a8e (dev/README.md §7.1 rule 3)."

version_history:
  - version: "1.0"
    date: "2026-12-21"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-21"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-250201d5-verification-2026-12-21; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
