Created: 2026 December 3

```yaml
change_info:
  id: "change-12dc7ae4"
  title: "Web GUI server, security, start command, plugin loader, live updates and page shell (work item 1b)"
  date: "2026-12-03"
  status: "verified"  # operator approval 2026-12-03 (given after implementation); amendment 1 2026-12-03; implemented 2026-12-03 (9e8a640); verified 2026-12-03 (audit-12dc7ae4)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-12dc7ae4"
    issue_iteration: 1
    prompt_ref: "prompt-12dc7ae4"

source:
  type: "issue"
  reference: "issue-12dc7ae4"
  description: "dev/task.md row 7d400678 work item 1b; design-7d400678 v1.2; operator decisions 2026-12-03."

scope:
  summary: >
    (A) ai/core/src/paths.py: the state folder rule; engine-mcp uses it.
    (B) GUI server in ai/webui/src/ on aiohttp: application factory,
    project checks, port selection, /api/shell, static files. (C) Security
    per design §6.0 v1.2. (D) Plugin loader per design §11.0. (E) Live
    updates: GET /api/events (SSE) fed by a one-second poll of the watched
    files. (F) Page shell in ai/webui/static/: title bar, sidebar from the
    screen registry, both layouts with divider and chat toggle, system
    light/dark theme; empty chat region. (G) Start command ai/webui/start.
    (H) Configuration: webui.port and webui.python, commented in the
    template; ai/webui/requirements.txt gains aiohttp.
  affected_components:
    - { name: "state folder", file_path: "ai/core/src/paths.py", change_type: "add" }  # A
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py", change_type: "modify" }  # A
    - { name: "GUI server", file_path: "ai/webui/src/server.py, security.py, events.py, plugins.py", change_type: "add" }  # B to E
    - { name: "core plugins folder", file_path: "ai/webui/src/plugins/README.md", change_type: "add" }  # D
    - { name: "page shell", file_path: "ai/webui/static/index.html, app.js, app.css", change_type: "add" }  # F
    - { name: "start command", file_path: "ai/webui/start", change_type: "add" }  # G
    - { name: "configuration", file_path: "ai/engine/config.template.yaml, ai/webui/requirements.txt", change_type: "modify" }  # H
    - { name: "tests", file_path: "tests/webui/, tests/core/test_paths.py", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["3.0", "4.0", "5.1", "5.3", "6.0", "9.2", "11.0", "13.0", "14.0"] }
  out_of_scope:
    - "Any screen: Dashboard and Work items are work item 1c; later screens their increments"
    - "Endpoints other than /, /static/, /plugins/<id>/, /api/shell, /api/events and plugin routes"
    - "Chat, providers, help catalogue content, settings writes"
    - "engine_control.py (1c read-only part; increment 3 actions); Overwatch; bin/ scripts"

rational:
  problem_statement: "See issue-12dc7ae4."
  proposed_solution: "Build the server and shell as designed, with tests that use aiohttp's own test utilities and no network."
  alternatives_considered:
    - "A file-watcher package: rejected (design v1.2 §3.2: polling, no new dependency)"
    - "Placeholders for later screens: rejected by the operator (2026-12-03)"
  benefits:
    - "1c and later increments add screens as plugins without touching the shell"
  risks:
    - "Security defects in the request checks; mitigated: one test and one mutation per measure"
    - "Front-end code has no automated test runner (no Node); mitigated: static checks in tests and an operator check in the browser before merge"

technical_details:
  current_behavior: "See issue-12dc7ae4 behavior.actual."
  proposed_behavior: "See prompt-12dc7ae4 FR-01 to FR-09."
  implementation_approach: "Claude Code cloud session per prompt-12dc7ae4 after operator approval, on a session branch. The planner reviews the branch, the operator checks the shell in a browser, the operator merges fast-forward only. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "paths", file: "ai/core/src/paths.py", change_summary: "A", functions_affected: ["state_dir_rel", "state_dir"] }
    - { component: "engine-mcp", file: "ai/engine/mcp/server.py", change_summary: "A", functions_affected: ["_state_dir_from_config"] }
    - { component: "GUI server", file: "ai/webui/src/*.py", change_summary: "B to E", functions_affected: ["create_app", "main", "security middleware", "load_plugins", "event poller"] }
  interface_changes:
    - { interface: "ai/config.yaml webui:", change_type: "addition", details: "port (default 8731), python (optional)", backward_compatible: "yes" }
    - { interface: "ai/webui/start", change_type: "addition", details: "new command", backward_compatible: "yes" }

dependencies:
  external: ["aiohttp>=3.9,<4"]

testing_requirements:
  test_approach: "pytest offline with aiohttp.test_utils (TestServer, TestClient) under asyncio.run; no pytest plugin added."
  test_cases:
    - "Each security measure: accepted and refused request"
    - "Plugin loader: valid, invalid and duplicate plugins; route prefix; static file confinement"
    - "SSE: a change in each watched area produces one state event naming the area"
    - "paths: default, configured, unreadable configuration"
    - "Start command: syntax; interpreter selection; arguments passed through"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers on dev/ unchanged"
    - "Operator check: ai/webui/start in a downstream project opens the shell; both layouts, divider, chat toggle and theme work in Safari"

implementation:
  effort_estimate: "4-6 hours"
  implementation_steps:
    - "Baseline; paths.py and engine-mcp; server and security; plugins; events; shell; start command; configuration; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagation copies ai/webui/ with the executable bit; aiohttp must be installed in the interpreter the start command uses."

traceability:
  related_changes: ["change-3ea20c48 (ai/core/ move)", "change-14cf601f (ai/webui/ component)"]
  related_issues: ["issue-12dc7ae4"]

notes: "Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Approved by the operator on 2026-12-03, after the first session had implemented it. Amendment 1 (operator approval 2026-12-03): change-3ea20c48 T1 asserts the six moved modules instead of a count of six, so paths.py is allowed (report-12dc7ae4 v1.0 §6.0 option a). Deviations 2 to 6 of report v1.0 §5.0 accepted by the operator on 2026-12-03. Resumed on branch claude/adoring-cannon-9xd8wf"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Implemented in two sessions per prompt-12dc7ae4 (report-12dc7ae4 v1.1; merged 9e8a640, fast-forward). Operator browser check in GTach, Safari, 2026-12-03: title bar, address, layout switch, empty sidebar with 'No screens installed.', over/under default and chat region shown as specified. ai/core/README.md 1.3. Open points for work item 1c (report v1.0 §6.0): reserve plugin ids shell and events; state folder watched as resolved at start; unused _STATE_REL in engine-mcp"]
  - version: "1.3"
    date: "2026-12-03"
    changes: ["Status verified: audit-12dc7ae4-verification-2026-12-03, no unmet security measure and no regression. F-01 (low, not security-relevant: unparsable plugin.yaml gives a multi-line message) and F-02 (info: aiohttp floor 3.10) disposed of per P02.11 and carried into work item 1c. Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
