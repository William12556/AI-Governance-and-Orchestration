Created: 2026 December 7

```yaml
change_info:
  id: "change-6f872f37"
  title: "Chat providers built off the event loop; item session title restored; unpaired tool calls completed"
  date: "2026-12-07"
  status: "verified"  # operator approval 2026-12-07; implemented 2026-12-07 (1b2b013); verified 2026-12-07 (audit-6f872f37)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-6f872f37"
    issue_iteration: 1
    prompt_ref: "prompt-6f872f37"

source:
  type: "issue"
  reference: "issue-6f872f37"
  description: "Remediation round of change-e534ddb0 (audit-e534ddb0 F-01, O-02, O-03)."

scope:
  summary: >
    Every construction of a chat provider runs in a worker thread, and a
    failed construction is remembered for a limited time, so a Keychain
    lookup never blocks the GUI and a failing one is not repeated on every
    request. Opening an existing item session restores the work item title
    when it differs. When a request is built, a tool call without a stored
    result gets a placeholder result, so every tool call is paired. Session
    files stay append-only.
  affected_components:
    - { name: "provider binding", file_path: "ai/webui/src/chat/binding.py", change_type: "modify" }
    - { name: "reply runner", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "request context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_chat_services.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_chat_routes.py", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Work item 2b2 points in dev/task.md; ai/core/src/providers.py; the front end; the engine"

rational:
  problem_statement: "See issue-6f872f37."
  proposed_solution: "asyncio.to_thread at the provider call sites with a time-limited failure cache in Providers; title update in SessionStore.create; placeholder tool results in context.build."
  alternatives_considered:
    - "Carry F-01 into 2b2: rejected by the operator 2026-12-07; F-01 partly misses FR-09 and affects GTach's Keychain-backed provider"
    - "Make Providers.provider async: rejected; more call-site changes for the same effect"
    - "O-03 by rewriting the session file: rejected; session files are append-only (NFR-05)"
  benefits:
    - "FR-09 of change-e534ddb0 fully met; change-e534ddb0 can close"
  risks:
    - "Two threads may build the same provider at once; mitigated by a lock around construction"

technical_details:
  current_behavior: "See issue-6f872f37 behavior.actual."
  proposed_behavior: "See prompt-6f872f37 FR-01 to FR-04."
  implementation_approach: "Claude Code cloud session per prompt-6f872f37 on a session branch based on claude/fervent-einstein-tcl3r3 (the audit and this triple); planner review; operator fast-forward merge. One verification audit covers change-6f872f37 and closes change-e534ddb0 with it."
  code_changes:
    - { component: "binding", file: "ai/webui/src/chat/binding.py", change_summary: "failure cache and lock in Providers.provider; _list builds in a thread", functions_affected: ["Providers.provider", "Providers._list"] }
    - { component: "runner", file: "ai/webui/src/chat/runner.py", change_summary: "_run builds the provider in a thread", functions_affected: ["ChatService._run"] }
    - { component: "sessions", file: "ai/webui/src/chat/sessions.py", change_summary: "create updates the title of an existing entry", functions_affected: ["SessionStore.create"] }
    - { component: "context", file: "ai/webui/src/chat/context.py", change_summary: "placeholder result for an unpaired tool call", functions_affected: ["build"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest with a slow and a failing stub factory, an event-loop lag measurement, and session fixtures; mutation checks not committed."
  test_cases:
    - "Loop lag stays small while a slow factory builds a provider for GET /api/chat/models and for a reply"
    - "A failing factory is called once within the failure time, again after it or after a configuration change"
    - "An item session opened after an index rebuild has the work item title"
    - "A stored tool call without a result is paired in the request; the session file is unchanged"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed"

implementation:
  effort_estimate: "2-3 hours"
  implementation_steps:
    - "Baseline; F-01; O-02; O-03; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Operator check after merge: open the chat model list in GTach with the Keychain-backed provider; with a locked Keychain the GUI stays responsive."

traceability:
  related_changes: ["change-e534ddb0 (remediated)"]
  related_issues: ["issue-6f872f37", "issue-e534ddb0"]

notes: "Abbreviated triple. Remediation round of change-e534ddb0 under governance P02.11; findings remaining after this round are recorded in the task register."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial change record; remediation approved by the operator on 2026-12-07, before implementation"]
  - version: "1.1"
    date: "2026-12-07"
    changes: ["Status verified: audit-6f872f37-verification-2026-12-07, no findings; closes the remediation round of change-e534ddb0. Approver: operator, 2026-12-07"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
