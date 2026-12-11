Created: 2026 December 7

```yaml
change_info:
  id: "change-b93e1a9b"
  title: "Web GUI 2c2: proposals and edits in the Documents screen, writer lock, 2c fixes, design v1.8"
  date: "2026-12-07"
  status: "verified"  # operator approval 2026-12-07; implemented and merged 2026-12-07/08 (756259e, 03b2698); verified 2026-12-08 (audit-b93e1a9b, remediation change-866fc4ca)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-b93e1a9b"
    issue_iteration: 1
    prompt_ref: "prompt-b93e1a9b"

source:
  type: "issue"
  reference: "issue-b93e1a9b"
  description: "Web GUI work item 2c2 (design-7d400678 §14.0; operator decisions 2026-12-07)."

scope:
  summary: >
    The Documents screen lists pending proposals (new documents among the
    rows, revisions in the selected document's details) with the proposed
    content highlighted, and offers Accept, Edit, Reject. Edit records an
    operator-edited proposal that supersedes the original. Each group of an
    open document has Ask planner to revise and Edit directly. Every accept
    and direct edit runs under one writer lock. Message actions supersede
    the pending proposals of removed reply groups; the project session is
    never linked to a new work item; decision lines reach the model at the
    start of the next operator message; regenerate records its model and
    profile. The listed 2c defects are fixed, and design v1.8 records the
    decisions.
  affected_components:
    - { name: "Documents screen", file_path: "ai/webui/src/plugins/docs/screen.js", change_type: "modify" }
    - { name: "Work items screen", file_path: "ai/webui/src/plugins/items/screen.js", change_type: "modify" }
    - { name: "chat services", file_path: "ai/webui/src/chat/ (proposals.py, runner.py, sessions.py, context.py)", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/writer.py, documents.py", change_type: "modify" }
    - { name: "core docs", file_path: "ai/core/src/docs.py", change_type: "modify" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "front end", file_path: "ai/webui/static/chat.js, app.css, split.js", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/, tests/core/", change_type: "modify" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["status line", "7.3", "8.2", "Version History"] }
  out_of_scope:
    - "Approvals (2d); git actions (increment 3); task register and audits (increment 4); the services cache following .git (increment 3)"

rational:
  problem_statement: "See issue-b93e1a9b."
  proposed_solution: "One write path (writer) under one lock; proposal listing and edit routes; Documents screen sections; targeted front-end fixes."
  alternatives_considered:
    - "Wait for the live check before moving the decision line: rejected by the operator 2026-12-07; the user-message form works with every chat template"
    - "Structured form inputs per field for edits: rejected for now; a YAML text area per group uses the existing validator and stays small"
  benefits:
    - "FR-04-02 and FR-05-03 to FR-05-05 met; increment 2c complete apart from approvals (2d)"
  risks:
    - "Layout fixes are browser-dependent; mitigated: measured in the browser smoke and checked live"

technical_details:
  current_behavior: "See issue-b93e1a9b behavior.actual."
  proposed_behavior: "See prompt-b93e1a9b FR-01 to FR-14 and the design text in its deliverable."
  implementation_approach: "Claude Code cloud session per prompt-b93e1a9b: first the design v1.8 text exactly as given (docs(dev) commit), then code and tests; planner review; operator fast-forward merge; independent verification audit; operator live check in GTach before closure."
  code_changes:
    - { component: "writer", file: "ai/webui/src/services/writer.py", change_summary: "process-wide lock; direct edits through the same path", functions_affected: ["apply"] }
    - { component: "proposals", file: "ai/webui/src/chat/proposals.py", change_summary: "listing across sessions; operator edits; supersede on message actions", functions_affected: [] }
  interface_changes:
    - "New routes: GET /api/proposals; POST /api/proposals/{id}/edit; POST /api/docs/{uuid}/{kind} (design §5.2). Document views carry a notice for a document without a YAML block."

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest with fixture projects and the real linter; static front-end checks; headless browser smoke with layout measurements (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-b93e1a9b testing.unit_tests T1 to T14"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; design text; writer lock; proposal services and routes; Documents screen; fixes; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator live check in GTach: proposals in Documents, edit and accept, Ask planner to revise, Edit directly with a linter ERROR and a status reset, the layout points in a short window."

traceability:
  related_changes: ["change-22173e83 (2c1)", "change-fba779c0 (2b2b)", "change-b82c3087 (2a)", "change-ea3a0388"]
  related_issues: ["issue-b93e1a9b"]

notes: "The implementing session applies the design v1.8 text given in the prompt verbatim; the decisions it records were taken by the operator on 2026-12-07."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-b93e1a9b-verification-2026-12-08; F-01 (low) and I-01 to dev/task.md; the context panel height found in the operator's Safari check remediated by change-866fc4ca (audit-866fc4ca-verification-2026-12-09); operator live check 2026-12-09/10 (report-7d400678). Approver: operator, 2026-12-07 (change), 2026-12-10 (closure)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
