Created: 2026 December 22

```yaml
change_info:
  id: "change-3da86f31"
  title: "Web GUI RC1 batch B2: Settings screen, one validated write of ai/config.yaml, trace rendering, release check"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-3da86f31"
    issue_iteration: 1
    prompt_ref: "prompt-3da86f31"

source:
  type: "issue"
  reference: "issue-3da86f31"
  description: "RC1 batch B2 of design-7d400678 §14.1 (requirements FR-13, V-05)."

scope:
  summary: >
    A Settings screen with the ten tabs of the prototype. Editable values are
    kept as a draft across tabs and saved with one validated, line-preserving
    write of ai/config.yaml. Sessions of completed work items are rendered to
    ai/workspace/trace/ and removed from ai/chat/sessions/. The Release tab
    compares the installed governance version with a local framework clone.
  affected_components:
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py", change_type: "modify" }
    - { name: "settings service", file_path: "ai/webui/src/services/settings.py", change_type: "add" }
    - { name: "trace service", file_path: "ai/webui/src/services/trace.py", change_type: "add" }
    - { name: "release service", file_path: "ai/webui/src/services/release.py", change_type: "add" }
    - { name: "log and test services", file_path: "ai/webui/src/services/logs.py, tests.py", change_type: "modify" }
    - { name: "chat runner and sessions", file_path: "ai/webui/src/chat/runner.py, sessions.py", change_type: "modify" }
    - { name: "Settings plugin", file_path: "ai/webui/src/plugins/settings/", change_type: "add" }
    - { name: "Audits routes", file_path: "ai/webui/src/plugins/audits/routes.py", change_type: "modify" }
    - { name: "help, guide, template", file_path: "ai/webui/src/help-catalogue.yaml, ai/webui/doc/guide-webui.md, ai/engine/config.template.yaml", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.27", sections: ["§5.2", "§7.11", "§9.1", "§9.2"] }
  out_of_scope:
    - "Editing providers:, mcp_servers:, readiness:, execution:, the budget percentages of context: and gate timeouts (by hand, as in the prototype)"
    - "loop.preflight_check, loop.state_dir and loop.log_archive_dir (not whole numbers; by hand)"
    - "webui.python (by hand)"
    - "Self-update of the GUI (CON-11)"

rational:
  problem_statement: "See issue-3da86f31."
  proposed_solution: "FR-01 to FR-07 below; precisions in prompt-3da86f31."
  requirements:
    - id: "FR-01"
      finding: "FR-13-02; design §7.11, DP-02; V-05"
      text: "The configuration writer applies several changes in one write: all are placed, checked together against the old configuration plus exactly the intended changes, and written once, or nothing is written and every refusal is reported. New keys: six loop values, gate command overrides, webui.port, webui.framework_path, webui.readable_paths, webui.log_patterns and webui.test_targets. A layout or an inner comment that cannot be kept is refused, naming the key."
    - id: "FR-02"
      finding: "FR-13-02, FR-13-03, FR-13-04, FR-13-08"
      text: "A settings service gives the current values with a revision of the file, and validates a whole draft: roles and planner, gates, loop, readable paths, log patterns, test targets, port, framework path. It lists every error; only changed values are written. A file changed since the draft was opened is refused."
    - id: "FR-03"
      finding: "FR-13-02, FR-03-09; design §5.2"
      text: "GET and POST /api/settings/. Saving goes through the chat service, so the model lists and window caches follow. A role change is refused while an engine run is in progress."
    - id: "FR-04"
      finding: "FR-13-01, FR-13-07, FR-13-08, FR-17-02; V-10"
      text: "The Settings screen with the tabs Providers, Roles, Gates, Loop, Access, Testing, Web GUI, Stored data, Release and Screens as in the prototype's vSettings. The draft is kept across tabs and screens; Save, Discard, the state text and the error list as in the prototype. The tips switch applies at once."
    - id: "FR-05"
      finding: "FR-13-05; design §9.1, DP-01; operator decision 2026-12-22"
      text: "Stored data lists the files of ai/chat/. A session of a completed work item is rendered to ai/workspace/trace/ and removed, one at a time or all at once. The rendered file holds messages, tool names with arguments, proposals with their outcome, reviews and approvals; it leaves out the planner's reasoning, tool results and deleted messages. An audit disposition that names a rendered session still resolves to its work item."
    - id: "FR-06"
      finding: "FR-13-06, CON-11; design §7.11"
      text: "The Release tab shows the installed governance version, the version in the framework clone named by webui.framework_path after a check, and the update command with a Copy button. No network call and no subprocess."
    - id: "FR-07"
      finding: "FR-17-01, FR-17-04; DEP-08"
      text: "Help catalogue entry and control texts of the Settings screen; guide-webui.md §13.0 describes the delivered screen; the configuration template shows the new webui keys as comments."
  alternatives_considered:
    - "A round-trip YAML library: rejected for RC1 (a new dependency; DP-02)"
    - "Writing only the tab that is open: rejected; FR-13-02 asks for one write of the whole draft"
    - "Rendering the full transcript: rejected by the operator (size, file contents in git)"
  benefits:
    - "The last screen of the RC1 scope; ai/config.yaml no longer needs editing by hand for daily use"
  risks:
    - "Gate and test-target commands become editable in the browser. The route has the same protection as every write (session token, request token, Origin check), the planner has no tool for it, and the engine worker cannot reach it"
    - "A rendered session is committed to git; the operator sees what is left out before confirming"

technical_details:
  current_behavior: "See issue-3da86f31."
  proposed_behavior: "FR-01 to FR-07 above."
  implementation_approach: "Claude Code cloud session per prompt-3da86f31, stacked on the session branch of change-6a18c2a1; planner review; operator merge; verification audit after the queue."
  code_changes:
    - { component: "config_writer.py", file: "ai/webui/src/services/config_writer.py", change_summary: "FR-01", functions_affected: ["apply", "apply_many", "edit_text", "_intended"] }
    - { component: "settings.py", file: "ai/webui/src/services/settings.py", change_summary: "FR-02", functions_affected: ["view", "validate", "changes"] }
    - { component: "runner.py", file: "ai/webui/src/chat/runner.py", change_summary: "FR-03, FR-05", functions_affected: ["save_settings", "render_sessions"] }
    - { component: "trace.py", file: "ai/webui/src/services/trace.py", change_summary: "FR-05", functions_affected: ["render", "write", "uuid_of"] }
    - { component: "release.py", file: "ai/webui/src/services/release.py", change_summary: "FR-06", functions_affected: ["check"] }
  interface_changes:
    - "New routes under /api/settings/"
    - "New optional key webui.framework_path in ai/config.yaml"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR, route tests, mutations, headless smoke."
  test_cases:
    - "See prompt-3da86f31 testing.unit_tests T1 to T16"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-01; FR-02; FR-03; FR-05; FR-06; FR-04; FR-07; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-b5ecda1f", "change-fede76db", "change-6a18c2a1", "change-d94195f2"]
  related_issues: ["issue-3da86f31"]

notes: "RC1 batch B2 (dev/README.md §7.1)."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-3da86f31-verification-2026-12-22, findings closed by change-9dac8a16; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
