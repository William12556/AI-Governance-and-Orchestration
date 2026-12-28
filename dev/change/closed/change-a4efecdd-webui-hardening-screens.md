Created: 2026 December 22

```yaml
change_info:
  id: "change-a4efecdd"
  title: "Web GUI RC1 hardening, screens and documents"
  date: "2026-12-22"
  status: "verified"
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-a4efecdd"
    issue_iteration: 1
    prompt_ref: "prompt-a4efecdd"

source:
  type: "issue"
  reference: "issue-a4efecdd"
  description: "Hardening batch part 2 of design-7d400678 §14.1: screens, guides, documents and propagation."

scope:
  summary: >
    The drawer no longer covers the composer. Links to runs, test runs and
    audit reports select their target. Chips have tips. The Tests screen
    shows the test plan, and long outputs stay bounded. The guides describe
    the delivered screens. Version-history rows that were reworded are
    restored. Propagation recognises framework versions created by merges.
  affected_components:
    - { name: "shell and chat", file_path: "ai/webui/static/", change_type: "modify" }
    - { name: "Dashboard, Work items, Engine, Tests, Logs, Audits screens", file_path: "ai/webui/src/plugins/", change_type: "modify" }
    - { name: "work items service", file_path: "ai/webui/src/services/items.py", change_type: "modify" }
    - { name: "settings service and save", file_path: "ai/webui/src/services/settings.py, ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "guides and documents", file_path: "ai/webui/doc/, ai/engine/doc/, docs/, README.md, CLAUDE.md, ai/core/README.md", change_type: "modify" }
    - { name: "propagation", file_path: "bin/propagate.sh, .gitignore", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.27", sections: ["§4.0", "§7.1", "§7.8", "§7.12", "§7.13", "§8.0"] }
  out_of_scope:
    - "Services and engine: change-a0ffeb1d (hardening part 1)"
    - "report-c33c9452 O-07 (without a selected work item the Tests screen lists all runs): accepted for RC1"
    - "Open operator requests R-01 to R-06 and R-08, R-09, the usability rows of dev/task.md other than LC6-01, and the parity elements report-9d647a8e §5.0 item 16 left out"

rational:
  problem_statement: "See issue-a4efecdd."
  proposed_solution: "FR-01 to FR-09 below; precisions in prompt-a4efecdd."
  requirements:
    - id: "FR-01"
      finding: "LC6-01; FR-01-10"
      text: "The open Settings drawer and every other panel of the chat region leave the composer and its Send button visible and usable, in both layouts and at every size the layout allows."
    - id: "FR-02"
      finding: "audit-9d647a8e F-05; audit-af917615 O-01; FR-06-04"
      text: "A link to an engine run, a test run or an audit report opens the screen with that run or report selected. A target that no longer exists is named."
    - id: "FR-03"
      finding: "audit-9d647a8e F-04; FR-17-01"
      text: "Stage, state and status chips of all screens have tips from the help texts."
    - id: "FR-04"
      finding: "audit-c33c9452 F-08, F-09, O-02; design §7.13"
      text: "The Tests screen has the prototype's test-plan card with Open, loses no output that arrives before the start request is answered, and, like the Logs screen, keeps a bounded number of lines."
    - id: "FR-05"
      finding: "audit-250201d5 F-01, F-04; audit-af917615 O-02"
      text: "A late answer does not replace a newer test line. Opening an unknown session is an error for the caller. Proposal cards of the task, dispositions and audit-index kinds say what they propose."
    - id: "FR-06"
      finding: "audit-9d647a8e F-08"
      text: "Runs and audit reports are attributed to a work item by its whole UUID, not by a substring."
    - id: "FR-07"
      finding: "audit-9d647a8e F-03, F-06, O-03, O-07; audit-af917615 O-01; audit-4ada53af O-01, O-02"
      text: "Reworded historic version-history rows have their original text again. The guides describe Task register, Audits and Settings as delivered, and Reset as it works. ai/core/README.md names the present modules. The remaining Overwatch entries leave .gitignore, and the install guide tells downstream projects what to delete."
    - id: "FR-08"
      finding: "audit-9d647a8e O-04"
      text: "propagate.sh recognises a framework file version that a merge commit created and does not back it up as a local modification."
    - id: "FR-09"
      finding: "planner review of change-3da86f31; report-3da86f31 §6.0 items 1, 2; FR-13-04"
      text: "An unchanged role, planner or framework path whose provider, model or folder is not available does not stop the save of other settings; the operator sees a note. Changed values are checked as before."
  alternatives_considered:
    - "Closing the drawer automatically while typing: rejected; the settings are often read while composing"
  benefits:
    - "The combined live check can concentrate on the prototype comparison (V-10)"
  risks:
    - "Many small edits in screens; each has its own test"

technical_details:
  current_behavior: "See issue-a4efecdd and the named audits."
  proposed_behavior: "FR-01 to FR-09 above."
  implementation_approach: "Claude Code cloud session per prompt-a4efecdd, last of the queue; planner review; operator merge; verification audit after the queue."
  code_changes:
    - { component: "chat.js, app.css", file: "ai/webui/static/", change_summary: "FR-01, FR-05", functions_affected: ["loadTestLines", "openExisting", "proposal cards"] }
    - { component: "screens", file: "ai/webui/src/plugins/", change_summary: "FR-02, FR-03, FR-04", functions_affected: ["render"] }
    - { component: "items.py", file: "ai/webui/src/services/items.py", change_summary: "FR-06", functions_affected: ["_audits", "item_activity"] }
    - { component: "propagate.sh", file: "bin/propagate.sh", change_summary: "FR-08", functions_affected: ["retired framework file detection"] }
  interface_changes:
    - "Screens read api.params: engine {run}, tests {uuid, run}, audits {report}"

dependencies:
  external: []

testing_requirements:
  test_approach: "Screen tests in Node with a stubbed api, unit tests, document tests, mutations, headless smoke with measured positions."
  test_cases:
    - "See prompt-a4efecdd testing.unit_tests P1 to P13"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-01; FR-02; FR-03; FR-04; FR-05; FR-06; FR-08; FR-09; FR-07; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-9d647a8e", "change-250201d5", "change-c33c9452", "change-af917615", "change-4ada53af"]
  related_issues: ["issue-a4efecdd"]

notes: "Hardening batch part 2 (dev/README.md §7.1)."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-22"
    changes: ["FR-05 names the auditor model on the card; FR-09 added and the guide test allowed to change (planner review of change-3da86f31); approved by the operator"]
  - version: "1.3"
    date: "2026-12-28"
    changes: ["Status verified: audit-a4efecdd-verification-2026-12-22; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
