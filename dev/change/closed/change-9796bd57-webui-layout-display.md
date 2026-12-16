Created: 2026 December 12

```yaml
change_info:
  id: "change-9796bd57"
  title: "Web GUI layout and display: proposal actions in view, git failure message, whole-word slug, scroll and chat bounds, composer residues"
  date: "2026-12-12"
  status: "verified"  # operator approval 2026-12-12; merged 6088b71; verified (audit-9796bd57) with remediation change-c797fb0f; live check 2026-12-16
  priority: "low"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-9796bd57"
    issue_iteration: 1
    prompt_ref: "prompt-9796bd57"

source:
  type: "issue"
  reference: "issue-9796bd57"
  description: "Web GUI increment 3, change C: M5, L-09, L-12, L-13, L-14, audit-866fc4ca F-01, audit-347c1afe F-01, F-02, O-05, audit-94f50b11 P4, O-06, O-09 (operator decisions 2026-12-12)."

scope:
  summary: >
    Primary buttons keep their accent fill in every action row; in
    Documents the proposed document's actions sit in the sticky details
    heading and the editor's Save and Cancel stay in view (M5). The Git card
    distinguishes a missing repository from other git failures (L-09). New
    file names end in whole words (L-12). List and details scroll to their
    end at every chat height (L-13). Proposed rows show no summary as a path
    (L-14). The stacked chat region keeps its head in view at any viewport
    height (866fc4ca F-01). The composer keeps keyboard focus on the picker,
    disables Regenerate and Send rejection with an unavailable model, and
    clears an outdated picker error; the Dashboard error branch checks the
    active screen; the picker statement is tested verbatim (347c1afe F-01,
    F-02, O-05; 94f50b11 P4, O-06, O-09). Design v1.12 records M5, L-09 and
    L-12.
  affected_components:
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "screens", file_path: "ai/webui/src/plugins/docs/screen.js, ai/webui/src/plugins/dashboard/screen.js", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/status.py, ai/webui/src/services/writer.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.2", "7.3", "7.7"] }
  out_of_scope:
    - "M6 and L-15 (model tab; change D after design work)"
    - "audit-81d5b289 F-01, F-02, report-81d5b289 O-06, O-07 (approval flow; a later approval change)"
    - "L-07, R-01 to R-03, O-03, O-04 (scoping)"
    - "Renaming existing documents with cut slugs"

rational:
  problem_statement: "See issue-9796bd57."
  proposed_solution: "Requirements FR-01 to FR-10 below; design-7d400678 v1.12."
  requirements:
    - id: "FR-01"
      finding: "M5 (a)"
      text: >
        The primary button (class p) of every action row (.mact) is drawn
        with the accent fill and full opacity in every screen and in the
        chat, as on chat proposal cards today. Other action-row buttons
        keep their current style.
    - id: "FR-02"
      finding: "M5 (b), (c)"
      text: >
        Documents: for a proposed new document, the row Accept, Edit and
        Reject and the rejection reason row are in the details heading
        (.dhead), which stays in view while the details scroll; the editor,
        the error and the result notes stay in the card below. The action
        row of each editor (proposal Edit and Edit directly: Save and
        Cancel) stays in view at the bottom of the details area while any
        part of its editor is in view. Revision proposals keep their tools
        beside their current and proposed pair.
    - id: "FR-03"
      finding: "L-09"
      text: >
        status.git_info returns repository false without error when git
        reports that the project is not in a repository (exit status not 0
        and 'not a git repository' in its error output, case ignored). When
        git cannot run, or fails otherwise, it returns repository false and
        error: the first non-empty line of git's error output, or 'git could
        not be run'. The Dashboard Git card shows 'Not a git repository'
        without error and 'Git unavailable: <error>' with it.
    - id: "FR-04"
      finding: "L-12"
      text: >
        writer.slug keeps, of a slug longer than SLUG_CHARS (40), the
        longest prefix of whole hyphen-separated words within 40
        characters; when the first word alone is longer than 40, it is cut
        at 40. Shorter slugs and the empty case are unchanged. Existing
        files are not renamed.
    - id: "FR-05"
      finding: "L-13"
      text: >
        In both layouts and at every chat divider position, including the
        chat at its maximum in Over/under, the list and the details area of
        Work items and Documents each scroll to their end. The implementing
        session reproduces the defect first and records its cause.
    - id: "FR-06"
      finding: "L-14"
      text: >
        The Path cell of a proposed row in Documents shows '—' (muted). The
        summary stays in the details and in the search.
    - id: "FR-07"
      finding: "audit-866fc4ca F-01"
      text: >
        In Over/under, the open chat region is never lower than its head
        (.chead, with the Hide/Chat control), also below a viewport of
        306 CSS px; the context panel then takes what remains.
    - id: "FR-08"
      finding: "audit-347c1afe F-01, F-02"
      text: >
        chat.js: when the model picker had focus at the start of its
        change, focus returns to it after the save (in the finally block,
        after syncSend). The test of syncSend checks the picker's disabled
        statement verbatim, as it checks Send's.
    - id: "FR-09"
      finding: "audit-94f50b11 P4, O-09; audit-347c1afe O-05"
      text: >
        chat.js: Regenerate and Send rejection are disabled while the
        session's model is unavailable (state.unavailable), with a title
        that names the reason; they are enabled again when a usable model is
        chosen. dashboard/screen.js: the error branch of refresh draws
        nothing when api.active() is false.
    - id: "FR-10"
      finding: "audit-94f50b11 O-06"
      text: >
        chat.js: a 'Model: ' composer error from a refused picker change is
        cleared at the first render of that session after its reply has
        ended; other composer errors are unchanged.
  alternatives_considered:
    - "M5 (a) and (b) only: rejected by the operator (2026-12-12); the proposal's actions would still scroll out of view"
    - "866fc4ca F-01 left as specified: rejected by the operator (2026-12-12)"
    - "Two triples (Documents and layout; composer and server): rejected by the operator (2026-12-12); a second audit cycle"
  benefits:
    - "Decisions visible and in reach; accurate git message; readable file names; no content out of reach; keyboard use of the picker"
  risks:
    - "Sticky rows overlap content at small heights; mitigated: background and the fill layout's container rules"
    - "L-13 may not reproduce headless; mitigated: the session records the geometry it used and the operator checks it live"

technical_details:
  current_behavior: "See issue-9796bd57 behavior.actual."
  proposed_behavior: "FR-01 to FR-10 above; precisions in prompt-9796bd57."
  implementation_approach: "Claude Code cloud session per prompt-9796bd57 on a session branch; planner review; operator fast-forward merge; verification audit (P02.10.1); operator live check in solax-modbus with the other increment 3 changes before closure."
  code_changes:
    - { component: "styles", file: "ai/webui/static/app.css", change_summary: "FR-01, FR-02 sticky rows, FR-05, FR-07", functions_affected: [] }
    - { component: "chat", file: "ai/webui/static/chat.js", change_summary: "FR-08 to FR-10", functions_affected: ["modelSel change handler", "regenerateAction", "proposalActions", "renderView"] }
    - { component: "documents", file: "ai/webui/src/plugins/docs/screen.js", change_summary: "FR-02, FR-06", functions_affected: ["drawProposed", "proposalTools", "drawRows"] }
    - { component: "dashboard", file: "ai/webui/src/plugins/dashboard/screen.js", change_summary: "FR-03 card text, FR-09 active check", functions_affected: ["gitCard", "refresh"] }
    - { component: "status", file: "ai/webui/src/services/status.py", change_summary: "FR-03", functions_affected: ["git_info"] }
    - { component: "writer", file: "ai/webui/src/services/writer.py", change_summary: "FR-04", functions_affected: ["slug"] }
  interface_changes:
    - "GET /api/dashboard: git gains an optional error key"

dependencies:
  external: []

testing_requirements:
  test_approach: "Server unit tests (slug, git_info); static structural checks of the front-end files; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-9796bd57 testing.unit_tests C1 to C9"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; operator live check"

implementation:
  effort_estimate: "one day"
  implementation_steps:
    - "Baseline; design v1.12; server (FR-03, FR-04); styles and Documents (FR-01, FR-02, FR-05 to FR-07); chat and Dashboard (FR-08 to FR-10); tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "The Change C steps of the increment 3 live check checklist."

traceability:
  related_changes: ["change-94f50b11", "change-347c1afe", "change-866fc4ca"]
  related_issues: ["issue-9796bd57"]

notes: "Web GUI increment 3, change C (operator decisions 2026-12-12)."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status verified: audit-9796bd57-verification-2026-12-12; its F-01 to F-05 and O-05 remediated by change-c797fb0f (audit-c797fb0f); operator live check passed (report-7d400678-live-check-increment-3, C1 to C14; C12 covered by audit). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
