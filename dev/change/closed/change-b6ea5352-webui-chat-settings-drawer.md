Created: 2026 December 7

```yaml
change_info:
  id: "change-b6ea5352"
  title: "Web GUI 2b2a: chat settings drawer, project profiles, model load and unload, 2b1 live-check points"
  date: "2026-12-07"
  status: "verified"  # operator approval 2026-12-07; implemented and merged 2026-12-07 (8b527ee); verified 2026-12-07 (audit-b6ea5352)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-b6ea5352"
    issue_iteration: 1
    prompt_ref: "prompt-b6ea5352"

source:
  type: "issue"
  reference: "issue-b6ea5352"
  description: "Web GUI work item 2b2a (design-7d400678 §14.0; operator decisions 2026-12-07)."

scope:
  summary: >
    A settings drawer in the chat region with three tabs. Profile: System
    Default and the planner profile (read-only), project profiles (add,
    rename, delete, save) stored in ai/chat/profiles.yaml, and Custom
    Parameters for the session; only the sampling fields the provider
    accepts are shown; Save only with unsaved edits. Model: provider,
    endpoint, key source, model, context window and its source, the
    session's context use, engine role binding, and for oMLX the load state
    with Load and Unload (Unload refused while a running engine uses the
    model). Chat: the tools offered to the planner and the session's tool
    round limit. Plus: a Planner session control on Work items, distinct
    titles for new sessions, the reserved plugin id chat, tokens/s only when
    meaningful, and tool schemas counted in the context estimate.
  affected_components:
    - { name: "profiles", file_path: "ai/webui/src/chat/profiles.py", change_type: "modify" }
    - { name: "binding", file_path: "ai/webui/src/chat/binding.py", change_type: "modify" }
    - { name: "runner", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "sessions", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "tools", file_path: "ai/webui/src/chat/tools.py", change_type: "modify" }
    - { name: "oMLX admin client", file_path: "ai/webui/src/chat/omlx_admin.py", change_type: "add" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "plugin loader", file_path: "ai/webui/src/plugins.py", change_type: "modify" }
    - { name: "front end", file_path: "ai/webui/static/chat.js, chat-settings.js (new), app.js, app.css, ai/webui/src/plugins/items/screen.js", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Message edit, delete, copy and regenerate (work item 2b2b, with design v1.7)"
    - "The composer's reasoning level (FR-03-05; deferred, task register)"
    - "Session archive and the Settings screen (increment 4); ai/core/; the engine; governance"

rational:
  problem_statement: "See issue-b6ea5352."
  proposed_solution: "New chat routes and services for profiles, session settings, model information, oMLX load and unload and the tool list; a drawer module in the front end."
  alternatives_considered:
    - "2b2 as one work item: rejected by the operator 2026-12-07 (size; message actions need a design decision)"
    - "oMLX load and unload through the omlx MCP server: rejected; the GUI talks to providers directly, and the MCP servers are the planner's read-only tools (CON-09)"
    - "Record the engine's models in run.json to decide 'in use': rejected for 2b2a; an engine change outside this work item. The role bindings of ai/config.yaml are used"
    - "Keep comments of ai/chat/profiles.yaml: not needed; the file is written only by the GUI and carries one header comment"
  benefits:
    - "FR-03-07 to FR-03-10 and FR-03-12 met; the 2b1 live-check points closed"
  risks:
    - "A model started with CLI overrides (--model) is not seen as in use; mitigated: the drawer names the rule, and oMLX itself aborts active requests only after a queued unload (202)"
    - "Loading a large model takes minutes; mitigated: the request runs in a thread with a 600 s limit and the drawer shows the state"

technical_details:
  current_behavior: "See issue-b6ea5352 behavior.actual."
  proposed_behavior: "See prompt-b6ea5352 FR-01 to FR-11."
  implementation_approach: "Claude Code cloud session per prompt-b6ea5352 on a session branch; planner review; operator live check in GTach (profiles, oMLX load and unload); fast-forward merge; verification audit by an independent session (P02.10.1)."
  code_changes:
    - { component: "chat services", file: "ai/webui/src/chat/", change_summary: "project profiles, session settings, model information, tool list, title rules, estimate with tool schemas", functions_affected: [] }
    - { component: "routes", file: "ai/webui/src/server.py", change_summary: "new chat routes under /api/chat/", functions_affected: ["_add_chat_routes"] }
  interface_changes:
    - "New routes: POST /api/chat/profiles; POST /api/chat/sessions/{id}/settings; GET /api/chat/model; POST /api/chat/model/load, /unload; GET /api/chat/tools. GET /api/chat/profiles gains project profiles and accepted sampling fields."

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest services and routes with stub providers, a stub oMLX admin server and fixture projects; static front-end checks; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-b6ea5352 testing.unit_tests T1 to T12"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; services; routes; front end; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator live check in GTach: add, rename, delete a project profile; Custom Parameters; Load and Unload the planner model; Unload refused while an engine run uses it."

traceability:
  related_changes: ["change-e534ddb0 (2b1)", "change-6f872f37"]
  related_issues: ["issue-b6ea5352"]

notes: "Design v1.6 §14.0 names 2b2 as one work item; the split into 2b2a and 2b2b and the message-action design are recorded in design v1.7 with the 2b2b triple."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status verified: audit-b6ea5352-verification-2026-12-07; F-01 (info) to dev/task.md; operator live check 2026-12-09/10 (report-7d400678). Approver: operator, 2026-12-07 (change), 2026-12-10 (closure)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
