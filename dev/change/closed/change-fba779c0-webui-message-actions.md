Created: 2026 December 7

```yaml
change_info:
  id: "change-fba779c0"
  title: "Web GUI 2b2b: message edit, delete, copy and regenerate; settings events; design v1.7"
  date: "2026-12-07"
  status: "verified"  # operator approval of the design 2026-12-07; implemented and merged 2026-12-07 (6cedea8); verified 2026-12-07 (audit-fba779c0, F-01 remediated by change-b93e1a9b)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-fba779c0"
    issue_iteration: 1
    prompt_ref: "prompt-fba779c0"

source:
  type: "issue"
  reference: "issue-fba779c0"
  description: "Web GUI work item 2b2b (design-7d400678 v1.7; operator decisions 2026-12-07)."

scope:
  summary: >
    New message and error events get an id; earlier events get an id from
    their line number. A delete event hides events from the view, the
    message count and later requests. Deleting a planner message deletes
    its reply group (the events between the preceding operator message and
    the next one); deleting an operator message deletes it and its reply
    group; editing deletes it and everything after it and returns its text;
    regenerating deletes the last reply group and runs a new reply on the
    same operator message. Copy is done in the browser. A settings event
    records changes of custom, max_rounds, profile and title, so a rebuilt
    index keeps them. Design v1.7 records these rules and the 2b2 split.
  affected_components:
    - { name: "sessions", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "runner", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "front end", file_path: "ai/webui/static/chat.js, app.css", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["status line", "8.2", "9.1", "14.0", "Version History"] }
  out_of_scope:
    - "Session archive (FR-13-05, increment 4), the reasoning level (deferred), proposals (2c)"

rational:
  problem_statement: "See issue-fba779c0."
  proposed_solution: "Event ids, delete and settings events in the append-only session file; routes for delete, edit and regenerate; message action buttons."
  alternatives_considered:
    - "Rewrite the session file without the deleted lines: rejected; NFR-05 append-only"
    - "Delete a single message only: rejected; a reply without its question, or a tool result without its call, would remain"
    - "Regenerate any reply: rejected; later messages would depend on the replaced one"
  benefits:
    - "FR-03-06 met; settings survive an index rebuild (audit-b6ea5352 O-04)"
  risks:
    - "Line-number ids depend on the file never being rewritten; mitigated: NFR-05, and a rewritten file is a defect in itself"

technical_details:
  current_behavior: "See issue-fba779c0 behavior.actual."
  proposed_behavior: "See prompt-fba779c0 FR-01 to FR-08 and the design text in its deliverable."
  implementation_approach: "Claude Code cloud session per prompt-fba779c0: first the design v1.7 text exactly as given (docs(dev) commit), then code and tests; planner review; operator fast-forward merge; independent verification audit; operator live check in GTach before closure."
  code_changes:
    - { component: "sessions", file: "ai/webui/src/chat/sessions.py", change_summary: "ids, visible events, delete and settings events, rebuild from events", functions_affected: ["read_events", "append", "update", "replace_profile", "rebuild_index"] }
    - { component: "runner", file: "ai/webui/src/chat/runner.py", change_summary: "delete, edit, regenerate; reply without a new user message", functions_affected: ["start", "view"] }
  interface_changes:
    - "New routes: POST /api/chat/sessions/{id}/delete, /edit, /regenerate. Session views carry event ids and omit deleted events."

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest services and routes with the stub provider; static front-end checks; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-fba779c0 testing.unit_tests T1 to T9"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "4-6 hours"
  implementation_steps:
    - "Baseline; design text; sessions; runner and routes; front end; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator live check in GTach: edit, delete, copy, regenerate with the oMLX planner model; delete the index and check that settings and titles return."

traceability:
  related_changes: ["change-b6ea5352 (2b2a)", "change-e534ddb0 (2b1)"]
  related_issues: ["issue-fba779c0"]

notes: "The implementing session applies the design v1.7 text given in the prompt verbatim; the design content was approved by the operator on 2026-12-07."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial change record; design approved by the operator on 2026-12-07, before implementation"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-fba779c0-verification-2026-12-07; F-01 (low, regenerate did not record model and profile) remediated by change-b93e1a9b (T7); operator live check 2026-12-09/10 (report-7d400678). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
