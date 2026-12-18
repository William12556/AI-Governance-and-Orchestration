Created: 2026 December 17

```yaml
change_info:
  id: "change-dc05ba17"
  title: "_log_url for every base_url form; strict id patterns; archived sessions read-only"
  date: "2026-12-17"
  status: "verified"
  priority: "high"  # FR-01 closes a security-relevant item that blocks a release
  iteration: 1
  coupled_docs:
    issue_ref: "issue-dc05ba17"
    issue_iteration: 1
    prompt_ref: "prompt-dc05ba17"

source:
  type: "issue"
  reference: "issue-dc05ba17"
  description: "audit-e7d4d183 O-01; audit-d94195f2 O-02, O-03; operator decisions 2026-12-17."

scope:
  summary: >
    _log_url removes userinfo, query and fragment for a base_url with or
    without '//'. The session id and work item uuid patterns reject a
    trailing newline. An archived session refuses messages, regenerate,
    message actions, proposal and review actions and settings with 409 until
    restored; the GUI shows it read-only with a notice.
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§8.0", "§9.1", "Version History"] }
  out_of_scope:
    - "audit-d94195f2 I-01 (_acting test gap), unless a test is added for FR-03 anyway"
    - "Other log lines; other id patterns (plugins.py)"

rational:
  problem_statement: "See issue-dc05ba17."
  proposed_solution: "Requirements FR-01 to FR-05 below."
  requirements:
    - id: "FR-01"
      finding: "audit-e7d4d183 O-01"
      text: >
        _log_url(url): when urlsplit gives a netloc, as now. Otherwise the
        query ('?' onwards) and fragment ('#' onwards) are removed, and in
        the part before the first '/', only the text after the last '@' is
        kept. '<url>' on any exception, as now.
    - id: "FR-02"
      finding: "audit-d94195f2 O-02"
      text: "sessions.ID_PATTERN and UUID_PATTERN end with \\Z instead of $; their callers are unchanged."
    - id: "FR-03"
      finding: "audit-d94195f2 O-03"
      text: >
        ChatService refuses with 409 'The session is archived; restore it
        first' every request that writes to an archived session: start
        (send), regenerate, delete, edit, proposal edit, accept and reject,
        approve, and settings. The check is in one helper, called where
        _check_idle is called for those requests (_begin, _act, settings);
        archive() and remove() are unchanged.
    - id: "FR-04"
      finding: "audit-d94195f2 O-03"
      text: >
        chat.js: for an archived open session the text area, Send, the model
        and profile pickers are disabled, the notice 'This session is
        archived. Restore it to continue.' is shown with the other notices,
        and the message, proposal and review actions are not drawn (as while
        a reply runs). Restore in the header enables them again.
    - id: "FR-05"
      finding: "audit-d94195f2 O-03"
      text: >
        design-7d400678 v1.21: §8.0 sentence 'An archived session is shown
        read-only: the composer, the pickers and the message and card
        actions are disabled until it is restored (change-dc05ba17).' §9.1
        appended to the archive bullet: ' Requests that write to an archived
        session are refused with 409 (change-dc05ba17).'
  alternatives_considered:
    - "Sending restores the session: rejected by the operator (read-only)"
    - "Defer FR-01 and FR-02 to before release: rejected by the operator"
  benefits:
    - "No base_url credential in any log line; strict ids; archived sessions do not change"
  risks:
    - "A review card in an archived session cannot be approved until restored (archiving requires no open review, so this arises only for a review opened later, which open_review does not do for a closed item)"

technical_details:
  current_behavior: "See issue-dc05ba17 behavior.actual."
  proposed_behavior: "FR-01 to FR-05 above; precisions in prompt-dc05ba17."
  implementation_approach: "Claude Code cloud session per prompt-dc05ba17; planner review; operator merge; verification audit; included in the operator live check."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-01", functions_affected: ["_log_url"] }
    - { component: "session store", file: "ai/webui/src/chat/sessions.py", change_summary: "FR-02", functions_affected: ["ID_PATTERN", "UUID_PATTERN"] }
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-03", functions_affected: ["_begin", "_act", "settings", "new helper"] }
    - { component: "chat region", file: "ai/webui/static/chat.js", change_summary: "FR-04", functions_affected: ["syncSend", "renderNotices", "action drawing"] }
  interface_changes:
    - "409 for writing requests to an archived session"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit and route tests; static front-end checks; headless smoke; mutations (not committed)."
  test_cases:
    - "See prompt-dc05ba17 testing"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "2 to 3 hours"
  implementation_steps:
    - "Baseline; FR-01; FR-02; FR-03; FR-04; tests; FR-05 design text; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus; included in the combined live check."

traceability:
  related_changes: ["change-fede76db", "change-e7d4d183", "change-d94195f2"]
  related_issues: ["issue-dc05ba17"]

notes: "design-7d400678 v1.20 (audit-d94195f2 F-01 wording) was written by the planner before this change."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged a8b0c0b; audit-dc05ba17-verification-2026-12-18; live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
