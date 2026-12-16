Created: 2026 December 12

```yaml
change_info:
  id: "change-347c1afe"
  title: "Remediation of change-94f50b11: picker save state, active-screen redraws, bounded pointer guard, wiring tests"
  date: "2026-12-12"
  status: "verified"  # operator approval 2026-12-12; merged 071bc0c; verified (audit-347c1afe); live check 2026-12-16
  priority: "low"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-347c1afe"
    issue_iteration: 1
    prompt_ref: "prompt-347c1afe"

source:
  type: "issue"
  reference: "issue-347c1afe"
  description: "audit-94f50b11 F-01, F-02, F-03 and O-07; remediation round of change-94f50b11 (operator decision 2026-12-12)."

scope:
  summary: >
    The model picker saves under its own state and is disabled while a send
    or a save runs, so no change is lost (F-01). A queued screen redraw draws
    only while its screen is active (F-02). The pointer guard also ends on
    pointer movement without a pressed button, on a context menu and after a
    time limit (O-07). Tests reach the three untested wirings (F-03). No
    server, design or governance change.
  affected_components:
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, ai/webui/static/busy.js, ai/webui/static/app.js", change_type: "modify" }
    - { name: "screens", file_path: "ai/webui/src/plugins/dashboard/screen.js, docs/screen.js, items/screen.js", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/test_webui_interaction.py", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Server code, the design document and governance documents"
    - "Regenerate and Send rejection with an unavailable model (audit P4, O-09); the lingering composer error (O-06)"
    - "A committed browser test harness"

rational:
  problem_statement: "See issue-347c1afe."
  proposed_solution: "Requirements FR-01 to FR-04 below."
  requirements:
    - id: "FR-01"
      finding: "audit-94f50b11 F-01"
      text: >
        chat.js keeps a picker save state (state.saving). The picker is
        disabled while Send's action or a save runs; a change starts a save
        that sets state.saving, posts the settings request, reloads the
        session and clears it, without runBusy on Send. syncSend disables
        Send while state.saving is set. A failed save shows its error as
        now. No picker change is dropped without a request or a message.
    - id: "FR-02"
      finding: "audit-94f50b11 F-02"
      text: >
        app.js gives each screen api.active(), true while that screen is the
        one shown (the generation api.open already checks). A redraw that the
        Dashboard, Documents or Work items screen runs through
        afterInteraction draws only while api.active() is true; otherwise it
        does nothing.
    - id: "FR-03"
      finding: "audit-94f50b11 O-07"
      text: >
        busy.js also ends the pressed state on a pointermove or pointerover
        event whose buttons value is 0, on a contextmenu event, on a
        visibilitychange to hidden, and PRESS_LIMIT (10 s) after the
        pointerdown; each end runs the queued redraws as a release does.
    - id: "FR-04"
      finding: "audit-94f50b11 F-03"
      text: >
        Tests that fail when renderPickers no longer calls markUnavailable
        for an unusable wanted model (audit M14), when the pointerdown
        listener no longer sets the pressed state (M15), when the picker
        change no longer reloads the session after its save (M17), and when
        FR-01 to FR-03 are removed.
  alternatives_considered:
    - "F-01: queue the latest picker change until Send's action ends: rejected; the picker would show a choice not yet saved"
    - "FR-04 test harness with a committed headless browser: rejected; a browser dependency in the offline suite"
  benefits:
    - "No model choice lost; no wrong screen; no frozen redraws after a swallowed release"
  risks:
    - "A press held longer than PRESS_LIMIT (for example a slow divider drag) may see a redraw; mitigated: the divider keeps its own state"

technical_details:
  current_behavior: "See issue-347c1afe behavior.actual."
  proposed_behavior: "FR-01 to FR-04 above; precisions in prompt-347c1afe."
  implementation_approach: "Claude Code cloud session per prompt-347c1afe on a session branch; planner review; operator fast-forward merge; verification audit of the remediation (P02.10.1); operator live check in solax-modbus with the other increment 3 changes before closure of change-94f50b11 and this change."
  code_changes:
    - { component: "chat", file: "ai/webui/static/chat.js", change_summary: "FR-01 picker save state", functions_affected: ["modelSel change handler", "syncSend", "renderPickers"] }
    - { component: "busy", file: "ai/webui/static/busy.js", change_summary: "FR-03 release conditions and limit", functions_affected: [] }
    - { component: "shell", file: "ai/webui/static/app.js", change_summary: "FR-02 api.active()", functions_affected: [] }
    - { component: "screens", file: "ai/webui/src/plugins/*/screen.js", change_summary: "FR-02 active check of queued redraws", functions_affected: [] }
  interface_changes:
    - "api.active() for screens"

dependencies:
  external: []

testing_requirements:
  test_approach: "Static structural checks of the front-end files (function bodies, not only strings); headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-347c1afe testing.unit_tests R1 to R5"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; audit M14, M15, M17 and the prompt's mutations killed; operator live check"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; busy.js; app.js; chat.js; screens; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Live check steps B9 to B11 in the increment 3 checklist."

traceability:
  related_changes: ["change-94f50b11"]
  related_issues: ["issue-347c1afe", "issue-94f50b11"]

notes: "The remediation round of change-94f50b11 (P02.11: at most one)."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status verified: audit-347c1afe-verification-2026-12-12 (F-01, F-02 and O-05 implemented by change-9796bd57); closes the remediation round of change-94f50b11; operator live check passed (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
