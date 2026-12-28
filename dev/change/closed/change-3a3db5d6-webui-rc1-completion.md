Created: 2026 December 22

```yaml
change_info:
  id: "change-3a3db5d6"
  title: "Web GUI RC1, completion of the approved requirements"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-3a3db5d6"
    issue_iteration: 1
    prompt_ref: "prompt-3a3db5d6"

source:
  type: "issue"
  reference: "issue-3a3db5d6"
  description: "Requirements that no RC1 batch built."

scope:
  summary: >
    The Dashboard gets the project summary, the recent GUI actions, the load
    state of the bound models and a complete Waiting for you list. The
    sidebar shows badges. A document proposal opens in the context panel. The
    work item details get their actions and related documents. The title bar
    and the chat region get tips. The implementation report compares every
    functional requirement with the code.
  affected_components:
    - { name: "shell, chat region", file_path: "ai/webui/static/", change_type: "modify" }
    - { name: "server, plugin context", file_path: "ai/webui/src/server.py, ai/webui/src/plugins.py", change_type: "modify" }
    - { name: "chat service, sessions, context, proposals", file_path: "ai/webui/src/chat/", change_type: "modify" }
    - { name: "status, items, documents services", file_path: "ai/webui/src/services/", change_type: "modify" }
    - { name: "activity service", file_path: "ai/webui/src/services/activity.py", change_type: "add" }
    - { name: "dashboard, items, docs, engine, tests, git plugins", file_path: "ai/webui/src/plugins/", change_type: "modify" }
    - { name: "help texts, GUI guide", file_path: "ai/webui/src/help-catalogue.yaml, ai/webui/doc/guide-webui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.30", sections: ["§5.2", "§7.1", "§8.2", "§9.1", "§11.0"] }
  out_of_scope:
    - "Requirements that requirements-7d400678 §8.0 defers"
    - "Operator requests R-01 to R-05 and the usability rows of dev/task.md that no requirement asks for"
    - "The engine, the core modules and the checkers"

rational:
  problem_statement: "See issue-3a3db5d6."
  proposed_solution: "FR-01 to FR-09 below; precisions in prompt-3a3db5d6."
  requirements:
    - id: "FR-01"
      finding: "FR-08-01, FR-08-06"
      text: "'Summarise the project' on the Planner card posts a summary to the Project session. The GUI computes it from the project files without a model call, so it also works with no provider. The planner receives the latest summary with the operator's next message."
    - id: "FR-02"
      finding: "FR-08-05"
      text: "The Dashboard lists the recent actions made in the GUI with their time. The list is kept in memory and starts empty with each start of the GUI. It names work items, documents and counts, never message texts."
    - id: "FR-03"
      finding: "FR-08-01, FR-08-04"
      text: "The Planner card shows the load state of an oMLX planner model. A notice names a planner, worker or reviewer model that is not loaded. A provider that does not answer does not delay the Dashboard."
    - id: "FR-04"
      finding: "FR-08-02, FR-01-02, V-10"
      text: "Waiting for you also lists pending commit messages, task-register entries, dispositions and audit indexes, and audits that need dispositions or closure, each with one action. The sidebar shows the badges of the prototype; the Dashboard's is the number of entries that wait."
    - id: "FR-05"
      finding: "FR-01-07"
      text: "When a reply of the open session ends with a new document proposal, the context panel opens it in Documents, unless the operator has typed text in the active screen. The proposal card always offers 'Show in Documents'."
    - id: "FR-06"
      finding: "FR-06-04, FR-06-05"
      text: "The stage table of the work item details offers 'Write with planner' for a missing document, 'Open' for an existing one, and Start run or Open engine for the loop stage. The details list the item's related documents, which can be read in Documents."
    - id: "FR-07"
      finding: "FR-17-01, FR-17-02"
      text: "The controls of the title bar and the chat region, its cards and the settings drawer included, take their tips from the help texts and follow the tips switch."
    - id: "FR-08"
      finding: "DEP-08, FR-17-03"
      text: "guide-webui.md describes the delivered controls; no control is named that does not exist."
    - id: "FR-09"
      finding: "RC1 scope (operator decision 2026-12-18)"
      text: "The implementation report lists each of the 109 functional requirements with the code and the test that meet it. A gap that needs no new decision is closed in this change; any other gap is reported to the operator."
  alternatives_considered:
    - "Storing the actions in a file: rejected for RC1; approvals, commits, dispositions and sessions are recorded where they belong, and a new file in ai/chat/ would need ignore rules in every project"
    - "Sending the summary as a planner message: rejected; two planner messages in a row break the message order some chat templates require (live check LC4-02)"
    - "Opening a proposal while the reply still runs: rejected; Documents offers no actions during a reply (change-94f50b11 FR-03)"
    - "Moving the missing points to after RC1: rejected by the operator on 2026-12-22"
  benefits:
    - "RC1 has its approved scope, with a record that shows it for each requirement"
  risks:
    - "The context panel changes by itself after a reply; typed text is protected by the rule in FR-05"
    - "FR-09 may find further gaps; those that need a decision come back to the operator"

technical_details:
  current_behavior: "See issue-3a3db5d6."
  proposed_behavior: "FR-01 to FR-09 above."
  implementation_approach: "The open Claude Code cloud session per prompt-3a3db5d6, after merging origin/main; planner review; operator merge; one verification audit."
  code_changes:
    - { component: "runner.py, sessions.py, context.py, server.py", file: "ai/webui/src/", change_summary: "FR-01, FR-03", functions_affected: ["ChatService", "decision_prefixes", "_add_chat_routes"] }
    - { component: "activity.py, server.py, plugins.py, dashboard routes", file: "ai/webui/src/", change_summary: "FR-02", functions_affected: ["create_app", "PluginContext"] }
    - { component: "status.py, proposals.py", file: "ai/webui/src/", change_summary: "FR-04", functions_affected: ["dashboard", "cached_dashboard"] }
    - { component: "app.js, chat.js, chat-settings.js, app.css", file: "ai/webui/static/", change_summary: "FR-01, FR-04, FR-05, FR-07", functions_affected: ["renderNav", "applyTips", "proposalCard", "onMessage"] }
    - { component: "items.py, documents.py, items, docs and engine plugins", file: "ai/webui/src/", change_summary: "FR-06", functions_affected: ["drawDetails", "view"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per requirement, mutations, the suite with two Python versions, headless smoke, and the comparison of FR-09."
  test_cases:
    - "See prompt-3a3db5d6 testing.unit_tests G1 to G14"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed; no unexplained gap in the comparison of FR-09"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-01; FR-02; FR-03; FR-04; FR-05; FR-06; FR-07; FR-09; FR-08; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-1577d969", "change-e534ddb0", "change-9d647a8e", "change-a4efecdd"]
  related_issues: ["issue-3a3db5d6"]

notes: "Added to the RC1 plan by operator decision of 2026-12-22, after change-9dac8a16."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator, including the activity list in memory, the opening of proposals after the reply, the badges on six screens and Write with planner up to the current stage"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-ee853b77-verification-2026-12-23; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
