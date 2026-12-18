Created: 2026 December 17

```yaml
change_info:
  id: "change-fede76db"
  title: "Web GUI defect bundle: Model tab redraws, Load disabled while unknown, config writer refuses unmatched parents and late hand edits, credential-free DEBUG URLs, audit test gaps"
  date: "2026-12-17"
  status: "verified"  # operator approval 2026-12-17; verified 2026-12-18
  priority: "low"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-fede76db"
    issue_iteration: 1
    prompt_ref: "prompt-fede76db"

source:
  type: "issue"
  reference: "issue-fede76db"
  description: "Deferred items from the live checks and audits of 2026-12-16/17 (operator decision 2026-12-17: two changes, this bundle first; R-07 separately)."

scope:
  summary: >
    The Model tab redraws on engine state and reply events and disables Load
    while the load state is unknown. The configuration writer refuses to
    append a top-level parent the parsed file already holds, and checks the
    file again immediately before the rename. The DEBUG lines of the live
    context-window queries log the URL without userinfo, query or fragment.
    Tests close the gaps named by four audits. design-7d400678 v1.18.
  affected_components:
    - { name: "chat settings drawer", file_path: "ai/webui/static/chat-settings.js", change_type: "modify" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py", change_type: "modify" }
    - { name: "atomic write", file_path: "ai/core/src/atomic.py", change_type: "modify" }
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/, tests/engine/, tests/core/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§7.11", "§8.1", "Version History"] }
  out_of_scope:
    - "audit-0ba10345 O-04 (model_info does not read the window cache)"
    - "O-LC4-1 (no record of which action wrote ai/config.yaml)"
    - "audit-b5ecda1f A4, A5, A8, A9 (covered by another layer)"
    - "R-07 (session archive and delete): separate change"
    - "Older items of increments 2 and 3 in dev/task.md"

rational:
  problem_statement: "See issue-fede76db."
  proposed_solution: "Requirements FR-01 to FR-07 below."
  requirements:
    - id: "FR-01"
      finding: "LC4-01, O-LC5-1"
      text: >
        An open Model tab is redrawn, under the existing rule of
        configChanged (after the interaction, not while a field of the drawer
        has focus), when a state event names area engine or config, and when
        a chat.message event for the open session arrives.
    - id: "FR-02"
      finding: "O-LC4-2"
      text: >
        In a Model tab section, Load is disabled while the load state is
        unknown, with the title 'oMLX is not reachable or does not list this
        model'.
    - id: "FR-03"
      finding: "audit-b5ecda1f F-01"
      text: >
        config_writer.apply refuses with 409, before any text is computed,
        when the parsed configuration holds the parent key of the change
        (roles, webui or context) but the line model finds no top-level line
        for it (a quoted key, a byte order mark). The message is
        '<key>: written in a form the GUI cannot edit (a quoted key or a byte
        order mark); edit ai/config.yaml by hand'. The file is unchanged.
    - id: "FR-04"
      finding: "audit-b5ecda1f F-02"
      text: >
        atomic.write_atomic gains an optional keyword argument check, called
        after the temporary file is written, synced and given its mode and
        immediately before os.replace; when it raises, the temporary file is
        removed and the exception propagates. config_writer.apply passes a
        check that refuses with CONCURRENT when ai/config.yaml no longer
        holds the bytes read at the start. Existing callers are unchanged.
    - id: "FR-05"
      finding: "audit-8e6618ed O-01"
      text: >
        The DEBUG lines 'querying Models API: %s' and 'querying oMLX admin
        API: %s' log the URL without userinfo, query string and fragment.
        The request itself is unchanged.
    - id: "FR-06"
      finding: "audit-b5ecda1f F-03; audit-0ba10345 F-05; audit-c618f79d F-01, O-02"
      text: >
        Tests for: the re-read refusal (A1) and the engine check under the
        lock (A2, A11); the GUI window cache read, key, expiry and write (C1
        to C3, C8) and the worker-thread calls of window() and model_info()
        (C4, C5); the cut of a session whose first entry is an assistant
        message (B3, B10); the exact summary length of
        test_t7_context_for_item_session (O-02).
    - id: "FR-07"
      finding: "FR-01 to FR-04"
      text: >
        design-7d400678 v1.18: §8.1 states when the Model tab redraws and
        that Load is disabled while the state is unknown; §7.11 states the
        refusal of FR-03 and the limit of FR-04.
  alternatives_considered:
    - "FR-04: state the race as a known limit only: rejected by the operator (scope confirmed 2026-12-17)"
    - "FR-03: a YAML loader that rejects duplicate keys on the new text: rejected; refusing before the edit names the key and writes nothing"
  benefits:
    - "The Model tab reflects the engine and the model; ai/config.yaml never gains a duplicate parent; no credential in a log; regressions in the named code fail the suite"
  risks:
    - "More frequent Model tab redraws; each redraw re-requests the model details"

technical_details:
  current_behavior: "See issue-fede76db behavior.actual."
  proposed_behavior: "FR-01 to FR-07 above; precisions in prompt-fede76db."
  implementation_approach: "Claude Code cloud session per prompt-fede76db on a session branch; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "chat region", file: "ai/webui/static/chat.js", change_summary: "FR-01", functions_affected: ["state handler", "onMessage"] }
    - { component: "chat settings drawer", file: "ai/webui/static/chat-settings.js", change_summary: "FR-02", functions_affected: ["details.drawLoad"] }
    - { component: "configuration writer", file: "ai/webui/src/services/config_writer.py", change_summary: "FR-03, FR-04", functions_affected: ["apply"] }
    - { component: "atomic write", file: "ai/core/src/atomic.py", change_summary: "FR-04", functions_affected: ["write_atomic"] }
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-05", functions_affected: ["query_omlx_context_window", "query_models_api_context_window", "new helper"] }
  interface_changes:
    - "atomic.write_atomic(path, data, check=None): keyword argument added; default behaviour unchanged"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit and route tests, static front-end checks, a headless Chromium smoke with stub providers; mutations (not committed)."
  test_cases:
    - "See prompt-fede76db testing.unit_tests K1 to K12 and the smoke steps"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; smoke steps pass"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; FR-04 atomic and writer; FR-03 writer; FR-05 providers; FR-01, FR-02 front end; tests; design text; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus; live check of the Model tab redraws and Load."

traceability:
  related_changes: ["change-b5ecda1f", "change-0ba10345", "change-8e6618ed", "change-c618f79d"]
  related_issues: ["issue-fede76db"]

notes: "Change 1 of the two changes decided on 2026-12-17; R-07 (session archive and delete) follows as change 2."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status approved (operator, 2026-12-17)"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged c870cc4; audit-fede76db-verification-2026-12-17; live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
