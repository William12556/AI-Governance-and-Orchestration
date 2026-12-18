Created: 2026 December 17

```yaml
change_info:
  id: "change-e7d4d183"
  title: "oMLX WARNING line without exception text; Load and Unload under runBusy with a kept error"
  date: "2026-12-17"
  status: "verified"
  priority: "high"  # O-02 blocks a release (dev/README.md §7.0)
  iteration: 1
  coupled_docs:
    issue_ref: "issue-e7d4d183"
    issue_iteration: 1
    prompt_ref: "prompt-e7d4d183"

source:
  type: "issue"
  reference: "issue-e7d4d183"
  description: "audit-fede76db O-02 and F-01 (with O-01); operator decision 2026-12-17."

scope:
  summary: >
    The oMLX admin query logs failures by exception type and HTTP status
    only, as the Models API query does. Load and Unload in the Model tab run
    through runBusy, so a redraw waits for the action; a failed action's
    message is kept per model and shown by later draws, and the tab is
    redrawn after a failure instead of re-enabling the captured buttons.
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "chat settings drawer", file_path: "ai/webui/static/chat-settings.js", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: [] }  # no text change; behaviour within §8.1
  out_of_scope:
    - "Other log lines of providers.py"
    - "Any file of change-d94195f2 (chat.js, app.css, sessions.py, runner.py, server.py, design-7d400678)"

rational:
  problem_statement: "See issue-e7d4d183."
  proposed_solution: "Requirements FR-01 to FR-03 below."
  requirements:
    - id: "FR-01"
      finding: "audit-fede76db O-02"
      text: >
        query_omlx_context_window logs a failure at WARNING as
        "oMLX admin query failed for '<model>': <ExceptionType>[ (HTTP <code>)]",
        never the exception text or the URL. The DEBUG lines and the return
        value (None) are unchanged.
    - id: "FR-02"
      finding: "audit-fede76db F-01, O-01"
      text: >
        In chat-settings.js, the Load and Unload buttons of drawLoad run
        their action through runBusy(button, () => run(action)), so
        interacting() is true while the request runs and configChanged
        waits (afterInteraction). run() keeps a failed action's message in
        view.loadErrors[<model key>] and then calls render() when the Model
        tab is open; it no longer re-enables the captured buttons. A new
        Load or Unload of that model deletes the entry first; a successful
        one leaves it deleted. show() writes view.loadErrors[key] into the
        section's error line when present, otherwise m.load.error.
    - id: "FR-03"
      finding: "audit-fede76db O-02, F-01"
      text: "Tests and mutations as in prompt-e7d4d183."
  alternatives_considered:
    - "Redact the password from str(exc): rejected; exception texts vary and change-8e6618ed set the type-and-status form"
    - "Count run() in interacting() without runBusy: rejected; runBusy is the existing mechanism"
  benefits:
    - "No base_url credential in any log line; a Load failure stays visible"
  risks:
    - "The WARNING line is less specific; the exception type and the DEBUG URL remain for diagnosis"

technical_details:
  current_behavior: "See issue-e7d4d183 behavior.actual."
  proposed_behavior: "FR-01 to FR-03 above."
  implementation_approach: "Claude Code cloud session per prompt-e7d4d183; may run in parallel with change-d94195f2 (no shared file). Planner review; operator merge; verification audit; operator live check with change-fede76db."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-01", functions_affected: ["query_omlx_context_window"] }
    - { component: "chat settings drawer", file: "ai/webui/static/chat-settings.js", change_summary: "FR-02", functions_affected: ["drawLoad", "run", "show"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests with log capture; static front-end checks; headless smoke; mutations (not committed)."
  test_cases:
    - "See prompt-e7d4d183 testing"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "2 hours"
  implementation_steps:
    - "Baseline; FR-01; FR-02; tests; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus; checked in the change-fede76db live check."

traceability:
  related_changes: ["change-fede76db", "change-8e6618ed"]
  related_issues: ["issue-e7d4d183"]

notes: "No design text change, so the change shares no file with change-d94195f2."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged c93b5d2; audit-e7d4d183-verification-2026-12-17; live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
