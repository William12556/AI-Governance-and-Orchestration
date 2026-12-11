Created: 2026 December 8

```yaml
change_info:
  id: "change-6e97d1c0"
  title: "Web GUI 2d: review cards, planner assessment, approvals through approve.py, design v1.9"
  date: "2026-12-08"
  status: "verified"  # operator approval 2026-12-08; implemented and merged 2026-12-08 (74bf61b; amendment 1 f2936f8); verified 2026-12-08 (audit-6e97d1c0)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-6e97d1c0"
    issue_iteration: 1
    prompt_ref: "prompt-6e97d1c0"

source:
  type: "issue"
  reference: "issue-6e97d1c0"
  description: "Web GUI work item 2d (design-7d400678 §14.0; operator decisions 2026-12-04 and 2026-12-08)."

scope:
  summary: >
    Work items offers Review and approve for each stage that needs the
    operator's approval. It opens a review card in the item's planner
    session with the stage's documents, their commit state, the linter
    findings and, requested automatically, the planner's assessment through
    a recording-only tool, assess_approval. The card's Approve is the only
    approval path: under the writer lock it sets the completing status
    (change: proposed to approved), runs approve.py as a subprocess and
    undoes the status on failure. Acceptance (the accept stage) uses the
    same card. Waiting for you lists open reviews and pending proposals.
    Design v1.9 records the subprocess rule and the review events.
  affected_components:
    - { name: "approvals service", file_path: "ai/webui/src/services/approvals.py", change_type: "add" }
    - { name: "reviews", file_path: "ai/webui/src/chat/reviews.py", change_type: "add" }
    - { name: "chat services", file_path: "ai/webui/src/chat/ (tools.py, runner.py, context.py)", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/ (items.py, status.py, writer.py)", change_type: "modify" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "screens", file_path: "ai/webui/src/plugins/items/screen.js, plugins/dashboard/screen.js, static/chat.js, static/app.css", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["status line", "7.4", "9.1", "Version History"] }
  out_of_scope:
    - "Commit documents, then approve (FR-07-03; increment 3); the test result on the acceptance card (FR-15-08; increment 5); BLOCKED and Return to stage (increment 3); approve.py itself"

rational:
  problem_statement: "See issue-6e97d1c0."
  proposed_solution: "Review events in the session file, a recording-only assessment tool, an approvals service that runs approve.py under the writer lock, and the screen entries."
  alternatives_considered:
    - "Import approve() from ai/engine/src/approve.py: rejected (operator decision 2026-12-04; the GUI imports no engine code)"
    - "Block approval while documents are uncommitted: rejected by the operator 2026-12-08; commit-first comes with increment 3"
    - "Assessment only on request: rejected by the operator 2026-12-08"
  benefits:
    - "FR-07-01, FR-07-02, FR-07-04, FR-07-05 met; increment 2 complete"
  risks:
    - "approve.py commits ai/approvals.yaml; a failing git (no identity, hook) leaves the approval unrecorded; mitigated: approve.py restores its file, the GUI undoes the status and shows the message"
    - "The status change leaves the change document uncommitted after approval; mitigated: the card says so"

technical_details:
  current_behavior: "See issue-6e97d1c0 behavior.actual."
  proposed_behavior: "See prompt-6e97d1c0 FR-01 to FR-10 and the design text in its deliverable."
  implementation_approach: "Claude Code cloud session per prompt-6e97d1c0: first the design v1.9 text exactly as given (docs(dev) commit), then code and tests; planner review; operator fast-forward merge; independent verification audit; operator live check in GTach before closure."
  code_changes:
    - { component: "approvals", file: "ai/webui/src/services/approvals.py", change_summary: "status completion, approve.py subprocess, undo", functions_affected: [] }
    - { component: "reviews", file: "ai/webui/src/chat/reviews.py", change_summary: "review, assessment and approval events", functions_affected: [] }
  interface_changes:
    - "New GUI tool assess_approval. New routes POST /api/reviews and POST /api/approvals {uuid, stage, session, review} (design §5.2; commit_first comes with increment 3). New session events review, assessment, approval. Work items carry the stages that need approval; Waiting for you gains review and proposal entries."

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest with fixture git projects, the real approve.py and linter, the stub planner; static front-end checks; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-6e97d1c0 testing.unit_tests T1 to T12"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; design text; reviews; assessment tool; approvals service; routes; screens; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator live check in GTach: Review and approve a proposed change (status set, approval committed, stage advances); a prompt; an acceptance after SHIP; a failing approval (status undone); the planner's assessment with the oMLX model."

traceability:
  related_changes: ["change-b93e1a9b (2c2)", "change-22173e83 (2c1)"]
  related_issues: ["issue-6e97d1c0"]

notes: "The implementing session applies the design v1.9 text given in the prompt verbatim; the decisions it records were taken by the operator on 2026-12-04 and 2026-12-08."

version_history:
  - version: "1.0"
    date: "2026-12-08"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-6e97d1c0-verification-2026-12-08; F-01 (info) to dev/task.md; operator live check 2026-12-09/10 (report-7d400678), findings M1 to M3 to dev/task.md. Approver: operator, 2026-12-08 (change), 2026-12-10 (closure)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
