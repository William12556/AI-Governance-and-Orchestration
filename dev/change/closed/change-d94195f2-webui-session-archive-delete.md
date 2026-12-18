Created: 2026 December 17

```yaml
change_info:
  id: "change-d94195f2"
  title: "Archive, restore and permanently delete chat sessions in the web GUI"
  date: "2026-12-17"
  status: "verified"
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-d94195f2"
    issue_iteration: 1
    prompt_ref: "prompt-d94195f2"

source:
  type: "issue"
  reference: "issue-d94195f2"
  description: "Operator request R-07 and operator decisions 2026-12-17 (change 2 of 2, after change-fede76db)."

scope:
  summary: >
    A session can be archived (a settings event; hidden from the list; file
    kept) and restored, and an archived session can be deleted for good
    (its file and index entry removed). Archive and delete are refused for
    the Project session, a session linked to an open work item, a session
    with a pending proposal or an open review, and a session whose reply
    runs. The conversation header offers Archive, or Restore and Delete
    permanently, with confirmations; the Sessions pane can show the archived
    sessions. design-7d400678 states the archive state and the one exception
    to NFR-05.
  affected_components:
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "server routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§8.0", "§9.1", "Version History"] }
  out_of_scope:
    - "Renaming a session"
    - "Archiving or deleting several sessions at once"
    - "Automatic archiving (by age or state)"
    - "Archive controls in the session list rows (operator decision: conversation header)"

rational:
  problem_statement: "See issue-d94195f2."
  proposed_solution: "Requirements FR-01 to FR-06 below."
  requirements:
    - id: "FR-01"
      finding: "R-07 (archive and restore)"
      text: >
        SessionStore.update(id, {archived: true}) records a settings event
        {archived: true}; {archived: None} records {archived: null} and
        removes the flag. 'archived' is a SETTING_KEY, so rebuild_index
        applies it. list() leaves out archived entries; list(archived=True)
        gives only archived entries. The session file is not rewritten.
    - id: "FR-02"
      finding: "R-07 (permanent delete)"
      text: >
        SessionStore.remove(id) deletes <id>.jsonl and the index entry of an
        archived session (index through write_atomic). It raises for an
        entry that is not archived. This is the one case in which the GUI
        deletes a session file; no file is rewritten, truncated or renamed.
    - id: "FR-03"
      finding: "R-07 (refusals)"
      text: >
        ChatService.archive(id, archived) and remove(id) refuse with 409 and
        a reason for: the Project session; a session whose entry has a uuid
        of a work item that is not closed; a session with a pending proposal
        or an open review (as the view annotates them); a session whose
        reply runs or that has an action in progress. Restore (archived
        false) is refused only for an unknown session (404) or a running
        reply. remove refuses a session that is not archived (409). An
        unknown session gives 404. Each success publishes a state event of
        area chat.
    - id: "FR-04"
      finding: "R-07 (routes)"
      text: >
        POST /api/chat/sessions/{id}/archive {archived: true|false} returns
        the entry; POST /api/chat/sessions/{id}/remove returns {removed: id};
        GET /api/chat/sessions?archived=1 lists the archived sessions (the
        query filter applies). Both POST routes run under the existing
        security middleware; the body is validated (archived must be a bool).
    - id: "FR-05"
      finding: "R-07 (front end; operator decision: conversation header)"
      text: >
        The conversation header shows, for the open session: Archive when it
        is not archived and not the Project session; Restore and Delete
        permanently when it is archived. Archive asks 'Archive the session
        "<title>"? It is hidden from the list and can be restored.'; Delete
        permanently asks 'Delete the session "<title>" permanently? This
        cannot be undone.'. After Archive or Delete permanently the Project
        session opens. A refusal shows its reason in the composer error. The
        Sessions pane has an 'Archived' toggle that lists the archived
        sessions instead of the others; search applies to the list shown.
        Actions run through runBusy and are not offered while a reply runs.
    - id: "FR-06"
      finding: "R-07"
      text: >
        design-7d400678 v1.19: §8.0 names the archive controls and the
        Archived toggle; §9.1 names the archived settings event, list
        behaviour, the permanent delete of an archived session as the one
        exception to NFR-05, and the refusals.
  alternatives_considered:
    - "Move a deleted file to a trash folder: rejected by the operator (delete the file)"
    - "Controls on the session list rows: rejected by the operator (conversation header)"
    - "Delete without archive: rejected (archive by default; operator decision)"
  benefits:
    - "The Sessions list holds only the sessions in use; deletion stays deliberate (archive first, confirm)"
  risks:
    - "A permanently deleted session cannot be recovered except from a backup; the two-step path and the confirmation are the safeguards"

technical_details:
  current_behavior: "See issue-d94195f2 behavior.actual."
  proposed_behavior: "FR-01 to FR-06 above; precisions in prompt-d94195f2."
  implementation_approach: "Claude Code cloud session per prompt-d94195f2 on a session branch, after change-fede76db is merged; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "session store", file: "ai/webui/src/chat/sessions.py", change_summary: "FR-01, FR-02", functions_affected: ["SETTING_KEYS", "list", "remove (new)"] }
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-03", functions_affected: ["list_sessions", "archive (new)", "remove (new)"] }
    - { component: "server routes", file: "ai/webui/src/server.py", change_summary: "FR-04", functions_affected: ["two POST routes, the archived query"] }
    - { component: "chat region", file: "ai/webui/static/chat.js", change_summary: "FR-05", functions_affected: ["header", "session list", "loadList"] }
  interface_changes:
    - "POST /api/chat/sessions/{id}/archive, POST /api/chat/sessions/{id}/remove; GET /api/chat/sessions?archived=1"

dependencies:
  external: []

testing_requirements:
  test_approach: "Store and service unit tests, route tests with the security middleware, static front-end checks, a headless Chromium smoke; mutations (not committed)."
  test_cases:
    - "See prompt-d94195f2 testing.unit_tests V1 to V10 and smoke S1 to S4"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; smoke steps pass"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; store (FR-01, FR-02); service (FR-03); routes (FR-04); front end (FR-05); tests; design text; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits; archived sessions then show again (the settings events are ignored as unknown keys only if 'archived' is removed from SETTING_KEYS)."
  deployment_notes: "Propagate to solax-modbus; live check: archive, restore and delete a test session; refusals for Project and a session with a pending proposal."

traceability:
  related_changes: ["change-fede76db", "change-fba779c0", "change-22173e83"]
  related_issues: ["issue-d94195f2"]

notes: "Change 2 of the two changes decided on 2026-12-17."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status approved by the operator; implementation starts after the merge of change-fede76db"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged ea2c167; audit-d94195f2-verification-2026-12-17; live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
