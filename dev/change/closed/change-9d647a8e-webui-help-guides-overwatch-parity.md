Created: 2026 December 20

```yaml
change_info:
  id: "change-9d647a8e"
  title: "RC1 batch C2: help and tips, guides, Overwatch removal, parity of existing screens"
  date: "2026-12-20"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-9d647a8e"
    issue_iteration: 1
    prompt_ref: "prompt-9d647a8e"

source:
  type: "issue"
  reference: "issue-9d647a8e"
  description: "RC1 batch C2, wave 2 (design-7d400678 v1.26 §14.1); runs in parallel with change-af917615 (batch B1) under §14.2."

scope:
  summary: >
    The manifest gains help texts (DEP-10) and the GUI a help catalogue,
    mouse-over tips with a switch, a Help screen, a help button per screen
    and planner answers from the guides (FR-17). Two guides are written: the
    web GUI operator guide (DEP-08, R-08) and the operator testing guide
    (DEP-09). Overwatch and its references are removed (FR-14-03, DEP-11;
    governance 12.19). Dashboard, Work items and Documents are brought to
    their prototype views (design §7.13), with engine runs, audit reports and
    test runs in the work item details (FR-06-04) and the latest test result
    on the acceptance review card (FR-15-08). Screens gain api.openSession;
    the Engine screen's gate columns follow the manifest.
  affected_components:
    - { name: "manifest", file_path: "ai/governance/software-engineering/manifest.yaml", change_type: "modify" }
    - { name: "manifest loader", file_path: "ai/core/src/manifest.py", change_type: "modify" }
    - { name: "help plugin", file_path: "ai/webui/src/plugins/help/", change_type: "add" }
    - { name: "help catalogue and service", file_path: "ai/webui/src/services/help.py, ai/webui/src/help-catalogue.yaml", change_type: "add" }
    - { name: "shell and chat", file_path: "ai/webui/static/app.js, chat.js, app.css, ai/webui/src/server.py", change_type: "modify" }
    - { name: "existing screens", file_path: "ai/webui/src/plugins/dashboard/, items/, docs/, engine/screen.js", change_type: "modify" }
    - { name: "guides", file_path: "ai/webui/doc/guide-webui.md, ai/governance/software-engineering/doc/guide-testing.md", change_type: "add" }
    - { name: "Overwatch removal", file_path: "ai/webui/src/overwatch.py, tests/webui/test_overwatch.py and the documents of DEP-11", change_type: "delete / modify" }
    - { name: "tests", file_path: "tests/", change_type: "add / modify" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.26", sections: ["§7.12", "§7.13", "§10.3", "§11.0"] }
  out_of_scope:
    - "Task register, Audits (batch B1, parallel) and Settings (batch B2); the tips switch moves into the Settings Web GUI tab with B2"
    - "Changes to engine_control.py (B1 only in wave 2)"
    - "Chat slash commands (requirements §8.0)"

rational:
  problem_statement: "See issue-9d647a8e."
  proposed_solution: "FR-01 to FR-09 below; precisions in prompt-9d647a8e."
  requirements:
    - id: "FR-01"
      finding: "DEP-10, FR-17-01, design §10.3"
      text: "The SE manifest gains help texts for stages, statuses and documents; the loader validates them; the GUI's own texts are in one help catalogue; GET /api/help serves both."
    - id: "FR-02"
      finding: "FR-17-01, FR-17-02, FR-17-04"
      text: "Controls, statuses and chips show mouse-over tips from the catalogue; tips can be switched off (browser preference); each screen has a help button that opens the matching guide section."
    - id: "FR-03"
      finding: "FR-17-03, FR-17-05, prototype vHelp"
      text: "Help screen (plugin help, order 110): the guides shipped in ai/, searchable by text, with Ask the planner; the planner answers from the guides with read_guide."
    - id: "FR-04"
      finding: "DEP-08 (R-08), DEP-09"
      text: "ai/webui/doc/guide-webui.md (screens, controls, session lifecycle, example requests) and ai/governance/software-engineering/doc/guide-testing.md (test types, on-target and hardware-in-the-loop testing, progressive validation, test targets)."
    - id: "FR-05"
      finding: "FR-14-03, DEP-11"
      text: "Overwatch removed: overwatch.py, its tests, dashboard-alerts.md from the declared project files, and the mentions in the DEP-11 documents and scripts; propagation moves downstream copies as retired files; governance 12.19."
    - id: "FR-06"
      finding: "design §7.13, FR-08, FR-06, FR-05"
      text: "Dashboard, Work items and Documents brought to vDashboard, vItems and vDocuments for every element whose data exists; remaining differences listed in the report."
    - id: "FR-07"
      finding: "FR-06-04, FR-15-08"
      text: "Work item details list the item's engine runs, audit reports and test runs; the acceptance review card states the latest test result."
    - id: "FR-08"
      finding: "report-c33c9452 D-12, O-02"
      text: "api.openSession(id, focus) opens any session (project, new or item) in the chat region; Tests and Logs use it."
    - id: "FR-09"
      finding: "audit-4ada53af F-12, FR-09-05; plugins README"
      text: "The Engine screen's gate columns are the manifest loop stage's gates, then any other gate found in the log; plugins README row for help."
  alternatives_considered:
    - "Planner edits the Overwatch documents: rejected (operator decision 2026-12-20)"
  benefits:
    - "FR-06-04, FR-14, FR-15-08 and FR-17 complete; an operator guide exists"
  risks:
    - "Many files touched; runner.py, items.py and chat code are also changed by B1, so the second merge may need manual resolution"

technical_details:
  current_behavior: "See issue-9d647a8e."
  proposed_behavior: "FR-01 to FR-09 above; precisions in prompt-9d647a8e."
  implementation_approach: "Claude Code cloud session per prompt-9d647a8e, in parallel with change-af917615; planner review; operator merge; one verification audit; the combined RC1 live check."
  code_changes:
    - { component: "help", file: "ai/webui/src/plugins/help/, services/help.py", change_summary: "FR-01 to FR-03", functions_affected: ["new"] }
    - { component: "Overwatch", file: "ai/webui/src/overwatch.py", change_summary: "FR-05", functions_affected: ["deleted"] }
  interface_changes:
    - "Manifest key help; GET /api/help, GET /api/help/{guide}; api.openSession; overwatch.py removed"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR, route tests, static front-end checks, document checks, mutations (not committed), headless Chromium smoke."
  test_cases:
    - "See prompt-9d647a8e testing.unit_tests H1 to H14 and smoke S1 to S6"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "one to two days of session work"
  implementation_steps:
    - "Baseline; steps 1 to 6 of the prompt, one commit each at least; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits (Overwatch returns with them)."
  deployment_notes: "Propagation moves downstream overwatch.py to the retired folder; combined RC1 live check."

traceability:
  related_changes: ["change-af917615", "change-c33c9452", "change-4ada53af"]
  related_issues: ["issue-9d647a8e"]

notes: "RC1 batch C2 (design-7d400678 v1.26 §14.1). RC1 rules of dev/README.md §7.1 apply."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-20"
    changes: ["Approved by the operator"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-9d647a8e-verification-2026-12-21, findings closed by change-250201d5; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
