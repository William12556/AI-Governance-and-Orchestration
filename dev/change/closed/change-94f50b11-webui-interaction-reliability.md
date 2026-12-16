Created: 2026 December 11

```yaml
change_info:
  id: "change-94f50b11"
  title: "Web GUI increment 3, change 2: busy state, stable redraws, live refresh, card focus, model choice kept, design v1.11"
  date: "2026-12-11"
  status: "verified"  # operator approval 2026-12-11; merged 93615ed; verified (audit-94f50b11) with remediation change-347c1afe; live check 2026-12-16
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-94f50b11"
    issue_iteration: 1
    prompt_ref: "prompt-94f50b11"

source:
  type: "issue"
  reference: "issue-94f50b11"
  description: "Live-check findings M4, L-02, L-03, L-04, L-05, L-06, L-10, L-11 (report-7d400678; operator agreement 2026-12-11)."

scope:
  summary: >
    Every action button shows a busy state at once and ignores a second
    click; screens redraw only when their data changed and not while a
    pointer is pressed (M4). The open chat session reloads on chat events
    (L-02). A git area makes commits made outside the GUI refresh the
    services (L-03). Navigation and actions keep the card in view (L-04).
    Proposal actions are hidden while their session's reply runs (L-05).
    The model picker's choice is saved at once and never replaced silently
    (L-06). API responses are not cached and the model list can be
    refreshed (L-10). A failed edit keeps its editor and text (L-11).
    Design v1.11 records the rules.
  affected_components:
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, ai/webui/static/app.js, ai/webui/static/app.css", change_type: "modify" }
    - { name: "busy helper", file_path: "ai/webui/static/busy.js", change_type: "add" }
    - { name: "screens", file_path: "ai/webui/src/plugins/docs/screen.js, items/screen.js, dashboard/screen.js", change_type: "modify" }
    - { name: "events", file_path: "ai/webui/src/events.py, ai/webui/src/server.py", change_type: "modify" }
    - { name: "security headers", file_path: "ai/webui/src/security.py", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/status.py, ai/webui/src/chat/runner.py, ai/webui/src/chat/binding.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["status line", "3.2", "5.3", "6.0", "8.2", "Version History"] }
  out_of_scope:
    - "The Git screen and commit-first (later changes of increment 3); the git area only refreshes existing services"
    - "Proposal layout and placement (M5, change C) and the model tab redesign (M6, change D)"
    - "audit-81d5b289 F-01 and F-02 (deferred to the approval flow change)"

rational:
  problem_statement: "See issue-94f50b11."
  proposed_solution: "Requirements FR-01 to FR-09 below, front end and server; no engine or ai/core change."
  requirements:
    - id: "FR-01"
      finding: "M4"
      text: >
        A shared helper (static/busy.js) runs an action for a button: the
        button is disabled and its label gets '…' at once; further clicks are
        ignored until the request settles; then the label and state return
        (unless the redraw replaced the button). Used by every action button
        of chat.js, the Documents, Work items and Dashboard screens.
    - id: "FR-02"
      finding: "M4"
      text: >
        The chat view and the Documents, Work items and Dashboard screens
        redraw on a state event only when the fetched data differs from the
        data shown (compared as JSON text). A redraw is deferred while a
        pointer button is pressed inside the screen or the chat region, or an
        action of FR-01 runs, and done once afterwards.
    - id: "FR-03"
      finding: "L-05"
      text: >
        GET /api/proposals entries carry running: true while a reply of the
        proposal's session runs. The Documents screen then shows 'A reply of
        the planner is running; the proposal can be decided when it ends.'
        instead of Accept, Edit and Reject. A decided proposal leaves the
        list on the action's own refresh.
    - id: "FR-04"
      finding: "L-04"
      text: >
        api.openPlannerSession(uuid, focus) takes an optional focus {review:
        r-id} or {proposal: p-id}; the chat opens the session and scrolls
        that card to the centre. The Dashboard's review entries carry review
        (r-id) and its proposal entries proposal (p-id); a proposal entry of
        a new document opens Documents with that proposal selected
        ({proposal: p-id}). A card action (Approve, Accept, Reject, Save)
        keeps its card in view. The chat scrolls to its end only when the
        view was at the end before the redraw, or a message is sent.
    - id: "FR-05"
      finding: "L-02"
      text: >
        chat.js reloads the open session on a state event naming 'chat'
        (debounced 300 ms, not while a reply streams), under FR-02.
    - id: "FR-06"
      finding: "L-03"
      text: >
        The hub gains an area 'git' watching the repository's HEAD, index,
        packed-refs and refs/ (git rev-parse --git-dir in the project root at
        start; no area outside git). EventHub accepts a list of paths for an
        area. 'git' joins GENERATION_AREAS, so the cached work items and the
        dashboard are recomputed after a commit or an approval made outside
        the GUI.
    - id: "FR-07"
      finding: "L-06"
      text: >
        (a) A change of the model picker is saved at once through POST
        /api/chat/sessions/{id}/settings {model: '<provider>/<model>'}
        (recorded as a settings event); the route accepts a model that the
        model list names. (b) When the session's model is not a usable
        listed model, the picker keeps it selected as an option marked
        '(unavailable: <reason>)', Send is disabled, and a notice says
        'The session's model <model> is unavailable: <reason>. Choose a
        model or refresh the list.' No other model is chosen without the
        operator.
    - id: "FR-08"
      finding: "L-10"
      text: >
        Every response under /api/ carries Cache-Control: no-store (the event
        stream keeps no-cache). GET /api/chat/models?refresh=1 calls
        Providers.invalidate() before listing; the chat composer has a
        'Refresh models' button that uses it.
    - id: "FR-09"
      finding: "L-11"
      text: >
        In the Documents screen, Edit directly and the proposal Edit close
        their editor only after a successful request. On an error the
        editor stays open with the operator's text and the error below it.
  alternatives_considered:
    - "M4: disable all redraws while the window has focus: rejected; stale views (L-02)"
    - "L-06: keep the picker choice only in the browser: rejected; lost on another device or a reload"
    - "L-03: run git status on each poll: rejected; file metadata polling is the hub's rule (design §3.2)"
  benefits:
    - "No lost or doubled clicks on approvals and decisions"
    - "No silent model switch"
    - "Views follow changes made outside the GUI"
  risks:
    - "Other tools that touch .git/index often cause more recomputations; mitigated: the recomputation is the existing cached path"
    - "A deferred redraw can show data a moment later; mitigated: it runs on pointer release"

technical_details:
  current_behavior: "See issue-94f50b11 behavior.actual."
  proposed_behavior: "FR-01 to FR-09 above; design v1.11 text given in prompt-94f50b11."
  implementation_approach: "Claude Code cloud session per prompt-94f50b11 on a session branch: first the design v1.11 text exactly as given (docs(dev) commit), then code and tests; planner review; operator fast-forward merge; independent verification audit; operator live check in solax-modbus with the other increment 3 changes before closure."
  code_changes:
    - { component: "busy", file: "ai/webui/static/busy.js", change_summary: "FR-01 helper", functions_affected: [] }
    - { component: "chat", file: "ai/webui/static/chat.js", change_summary: "FR-01, FR-02, FR-04, FR-05, FR-07, FR-08", functions_affected: [] }
    - { component: "screens", file: "ai/webui/src/plugins/*/screen.js", change_summary: "FR-01 to FR-04, FR-09", functions_affected: [] }
    - { component: "events", file: "ai/webui/src/events.py", change_summary: "FR-06 list of paths per area, git in GENERATION_AREAS", functions_affected: [] }
    - { component: "server", file: "ai/webui/src/server.py", change_summary: "FR-06 git area, FR-03 running flag, FR-07 settings model, FR-08 refresh", functions_affected: [] }
  interface_changes:
    - "GET /api/proposals entries: running; Dashboard waiting entries: review or proposal id; state events may name 'git'; GET /api/chat/models?refresh=1; POST /api/chat/sessions/{id}/settings accepts model; api.openPlannerSession(uuid, focus)"

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest for the server parts; static checks of the front end; headless browser smoke for clicks, redraws and focus (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-94f50b11 testing.unit_tests T1 to T10"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; design v1.11 text; server parts; busy helper; redraw rule; focus; model picker; edit areas; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Live check steps B1 to B8 in the increment 3 checklist (Claude Doc 'AI-G&O web GUI live check (increment 3)')."

traceability:
  related_changes: ["change-81d5b289 (increment 3, change 1)", "change-b6ea5352 (2b2a)", "change-b93e1a9b (2c2)"]
  related_issues: ["issue-94f50b11"]

notes: "The implementing session applies the design v1.11 text given in the prompt verbatim; the scope was agreed by the operator on 2026-12-11."

version_history:
  - version: "1.0"
    date: "2026-12-11"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status verified: audit-94f50b11-verification-2026-12-12; its F-01 to F-03 and O-07 remediated by change-347c1afe (audit-347c1afe); operator live check passed (report-7d400678-live-check-increment-3, B1 to B12). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
