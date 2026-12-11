Created: 2026 December 7

```yaml
change_info:
  id: "change-22173e83"
  title: "Web GUI 2c1: document proposals, proposal cards, document writes with the linter"
  date: "2026-12-07"
  status: "verified"  # operator approval 2026-12-07 (with prompt amendment 1); implemented and merged 2026-12-07 (f41cc08); verified 2026-12-07 (audit-22173e83, F-01 remediated by change-b93e1a9b)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-22173e83"
    issue_iteration: 1
    prompt_ref: "prompt-22173e83"

source:
  type: "issue"
  reference: "issue-22173e83"
  description: "Web GUI work item 2c1 (design-7d400678 §14.0; operator decisions 2026-12-07)."

scope:
  summary: >
    The planner gains one proposal tool, propose_document, for a new
    document or one group revision. A valid proposal is stored as a
    proposal event in the session; an invalid one returns a tool error.
    The chat shows a proposal card with Accept and Reject. Accept builds
    or revises the document in ai/workspace/ from its template, writes it
    atomically, runs the linter and undoes the write on an ERROR; a
    revision of an approved change document sets its status back to
    proposed. Reject records the reason and sends it to the planner as the
    next operator message. The first accepted document of a new work item
    chooses its UUID and links the session to it.
  affected_components:
    - { name: "proposals", file_path: "ai/webui/src/chat/proposals.py", change_type: "add" }
    - { name: "document writer", file_path: "ai/webui/src/services/writer.py", change_type: "add" }
    - { name: "tools", file_path: "ai/webui/src/chat/tools.py", change_type: "modify" }
    - { name: "runner, sessions, context", file_path: "ai/webui/src/chat/runner.py, sessions.py, context.py", change_type: "modify" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, app.css", change_type: "modify" }
    - { name: "planner profile", file_path: "ai/governance/software-engineering/planner-profile.yaml", change_type: "none" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Documents screen changes, edit before accepting, Ask planner to revise, Edit directly and the 2c fix points (work item 2c2)"
    - "Proposals for commit messages (increment 3), task-register entries and audit dispositions (increment 4); git actions (increment 3); the task-register link of a new work item (increment 4); approvals (2d)"

rational:
  problem_statement: "See issue-22173e83."
  proposed_solution: "A proposal module in the chat services, a document writer service, two proposal routes and a proposal card."
  alternatives_considered:
    - "Rename the session file to the new UUID: rejected; NFR-05 (operator decision 2026-12-07)"
    - "Import linter.py: rejected; the GUI imports no engine code; it runs the linter as a subprocess, as it runs approve.py"
    - "Validate with a JSON Schema library: rejected; a new dependency. The template schema's required and enum rules are checked directly; the linter remains the authoritative check"
  benefits:
    - "FR-04-01 to FR-04-05 and FR-05-01 met for the chat; the planner can draft governance documents for the operator's decision"
  risks:
    - "A written document breaks a coupling rule of another document; mitigated: the reciprocal reference is written in the same accept and both writes are undone on an ERROR"
    - "The linter runs over the whole workspace; an ERROR in an unrelated document must not block; mitigated: only findings on the written files count"

technical_details:
  current_behavior: "See issue-22173e83 behavior.actual."
  proposed_behavior: "See prompt-22173e83 FR-01 to FR-09."
  implementation_approach: "Claude Code cloud session per prompt-22173e83 on a session branch; planner review; operator fast-forward merge; independent verification audit (P02.10.1); operator live check in GTach with the oMLX planner before closure."
  code_changes:
    - { component: "proposals", file: "ai/webui/src/chat/proposals.py", change_summary: "validation against template metadata and schema; proposal and decision events", functions_affected: [] }
    - { component: "writer", file: "ai/webui/src/services/writer.py", change_summary: "build and revise documents, linter run, undo", functions_affected: [] }
  interface_changes:
    - "New GUI tool propose_document. New routes POST /api/proposals/{id}/accept and /reject (design §5.2). New session events proposal and decision (design §9.1)."

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest with fixture projects and the stub provider; linter subprocess on fixture workspaces; static front-end checks; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-22173e83 testing.unit_tests T1 to T12"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; proposals; writer; tool; routes; card; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator live check in GTach: the oMLX planner proposes an issue for a new work item; accept; check the file, the linter result and the linked session; propose and accept a group revision of an approved change document; reject with a reason and see the revised proposal."

traceability:
  related_changes: ["change-fba779c0 (2b2b)", "change-b6ea5352 (2b2a)", "change-e534ddb0 (2b1)"]
  related_issues: ["issue-22173e83"]

notes: "Design §7.3 says the session is renamed to the new UUID; by operator decision 2026-12-07 it is linked instead. The design text is aligned with 2c2."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-22173e83-verification-2026-12-07; F-01 (low, accepts not serialized) remediated by change-b93e1a9b FR-01 (writer lock); operator live check 2026-12-09/10 (report-7d400678). Approver: operator, 2026-12-07 (change, with amendment 1), 2026-12-10 (closure)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
