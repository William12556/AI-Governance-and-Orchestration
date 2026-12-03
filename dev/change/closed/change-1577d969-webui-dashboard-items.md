Created: 2026 December 3

```yaml
change_info:
  id: "change-1577d969"
  title: "Web GUI read-only Dashboard and Work items (work item 1c)"
  date: "2026-12-03"
  status: "verified"  # operator approval 2026-12-03 (given after implementation); implemented 2026-12-03 (de7a797); verified 2026-12-03 (audit-1577d969)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-1577d969"
    issue_iteration: 1
    prompt_ref: "prompt-1577d969"

source:
  type: "issue"
  reference: "issue-1577d969"
  description: "dev/task.md row 7d400678 work item 1c; design-7d400678 v1.3; operator decisions 2026-12-03."

scope:
  summary: >
    (A) ai/core/src/engine_control.py: engine state from run.json with
    Overwatch's rules, context-budget reading, state-file helpers;
    engine-mcp uses the helpers with unchanged output. (B) ai/core/src/
    docs.py: first YAML block and title of a document. (C) Services in
    ai/webui/src/services/: work items (stage report, title, next action,
    chips, last activity, closed) and status (engine, budget, git, waiting
    list, pipeline, notices). (D) Core plugins dashboard and items with
    routes and screens; the shell gains navigation between screens. (E)
    Carried from 1b: one-line plugin.yaml error, aiohttp>=3.10, reserved
    plugin ids, state folder re-resolved after a configuration change,
    unused _STATE_REL removed.
  affected_components:
    - { name: "engine control", file_path: "ai/core/src/engine_control.py", change_type: "add" }  # A
    - { name: "documents", file_path: "ai/core/src/docs.py", change_type: "add" }  # B
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py", change_type: "modify" }  # A, E
    - { name: "services", file_path: "ai/webui/src/services/", change_type: "add" }  # C
    - { name: "plugins", file_path: "ai/webui/src/plugins/dashboard/, ai/webui/src/plugins/items/", change_type: "add" }  # D
    - { name: "GUI server and shell", file_path: "ai/webui/src/plugins.py, events.py, server.py, ai/webui/static/app.js, app.css, ai/webui/requirements.txt", change_type: "modify" }  # D, E
    - { name: "tests", file_path: "tests/core/, tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.1", "13.0", "14.0"] }
  out_of_scope:
    - "Planner card, chat session column, Activity list, Summarise the project, model notices (increment 2)"
    - "Any write or action button; engine start, stop, reset (increment 3); task register, audits (increment 4); tests (increment 5)"
    - "Overwatch; the orchestrator; stages.py and manifest.py interfaces"

rational:
  problem_statement: "See issue-1577d969."
  proposed_solution: "Services compute everything from project files on request; the two screens are core plugins built on the 1b shell."
  alternatives_considered:
    - "engine-mcp's mcp-run.json for the Engine card: rejected by the operator (2026-12-03); runs started outside engine-mcp would not be seen"
  benefits:
    - "First usable GUI release for downstream projects"
  risks:
    - "Scan time on large workspaces; mitigated: results cached until the next state event"
    - "Front end without automated tests; mitigated: static checks and an operator browser check before merge"

technical_details:
  current_behavior: "See issue-1577d969 behavior.actual."
  proposed_behavior: "See prompt-1577d969 FR-01 to FR-10."
  implementation_approach: "Claude Code cloud session per prompt-1577d969 after operator approval, on a session branch. The planner reviews the branch, the operator checks both screens in GTach, the operator merges fast-forward only. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "engine_control", file: "ai/core/src/engine_control.py", change_summary: "A", functions_affected: ["engine_state", "read_budget", "pid_alive", "present_state_files", "shipped", "blocked"] }
    - { component: "docs", file: "ai/core/src/docs.py", change_summary: "B", functions_affected: ["first_yaml_block", "title"] }
    - { component: "engine-mcp", file: "ai/engine/mcp/server.py", change_summary: "A, E", functions_affected: ["engine_status"] }
  interface_changes:
    - { interface: "GET /api/dashboard/, GET /api/items/, GET /api/items/{uuid}", change_type: "addition", details: "read-only JSON", backward_compatible: "yes" }
    - { interface: "ai/webui/requirements.txt", change_type: "dependency floor", details: "aiohttp>=3.10,<4", backward_compatible: "yes" }

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest offline; fixture projects with git init in tmp_path; aiohttp.test_utils for routes; static checks of the screens."
  test_cases:
    - "Engine state rules (each precedence case, stale markers); budget parsing; engine-mcp output unchanged"
    - "Title rule; next action per stage kind; chips; closed; last activity from git and from file times"
    - "Waiting list, pipeline and notices per source"
    - "Routes, sorting and filtering inputs; carried-over 1b items"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers on dev/ unchanged"
    - "Operator check in GTach: both screens show the project's items and status"

implementation:
  effort_estimate: "5-7 hours"
  implementation_steps:
    - "Baseline; core modules and engine-mcp; services; plugins and shell navigation; carried-over items; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagation copies ai/webui/ and ai/core/."

traceability:
  related_changes: ["change-12dc7ae4 (server and shell)", "change-3ea20c48 (ai/core/ move)", "change-b8a6c445, change-86c958dd (run.json status rules)"]
  related_issues: ["issue-1577d969"]

notes: "Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Approved by the operator on 2026-12-03, after implementation. Implemented per prompt-1577d969 (report-1577d969; merged de7a797, fast-forward). Operator browser check in GTach found closed work items in Waiting for you and Notices, a specification defect of prompt-1577d969 FR-03 and FR-04; remediated by change-b572aa29 (issue-b572aa29). One verification audit covers both changes. Open point for increment 3: the services cache ignores commits and pushes (watch .git/HEAD, .git/index, .git/refs as a git area)"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status verified: audit-1577d969-verification-2026-12-03 (with change-b572aa29), no findings. Dark mode and the side-by-side layout of the two screens were not checked in a browser. Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
