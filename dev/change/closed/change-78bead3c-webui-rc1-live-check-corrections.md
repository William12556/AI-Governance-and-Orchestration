Created: 2026 December 24

```yaml
change_info:
  id: "change-78bead3c"
  title: "Web GUI RC1: corrections after the combined live check"
  date: "2026-12-24"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-78bead3c"
    issue_iteration: 1
    prompt_ref: "prompt-78bead3c"

source:
  type: "issue"
  reference: "issue-78bead3c"
  description: "Observations LC7-06, 08, 09, 10, 12, 13, 14, 15, 18, 20 and 21 of test-7d400678-live-check-rc1."

scope:
  summary: >
    A document proposed in a work item's session belongs to that work item; an
    empty reply no longer blocks a session; an accepted work item counts as
    finished in the register, the stored data and the session list; an audit
    run can append to its report, and its SHIP is no evidence for accepting an
    implementation. Six small corrections of texts and layout.
  affected_components:
    - { name: "chat", file_path: "ai/webui/src/chat/{runner,tools,proposals,context}.py", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/{items,tasks}.py", change_type: "modify" }
    - { name: "engine plugin", file_path: "ai/webui/src/plugins/engine/{routes.py,screen.js}", change_type: "modify" }
    - { name: "tests screen", file_path: "ai/webui/src/plugins/tests/screen.js", change_type: "modify" }
    - { name: "settings screen", file_path: "ai/webui/src/plugins/settings/screen.js", change_type: "modify" }
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py", change_type: "modify" }
    - { name: "guide", file_path: "ai/webui/doc/guide-webui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["the sentences that state the former behaviour; header and References: requirements v1.4; version 1.32"] }
  out_of_scope:
    - "A GUI function that closes a work item's documents (governance P00.14.4); dev/task.md, after RC1"
    - "LC7-01 (update check against GitHub, first change after RC1), LC7-02 to LC7-05, LC7-07, LC7-11, LC7-16, LC7-17 and LC7-19; dev/task.md, after RC1"
    - "What the planner's MCP file tools may read (operator decision 2026-12-23: unchanged)"
    - "Acceptance after a Reset: the engine state is the evidence, as before"

rational:
  problem_statement: "See issue-78bead3c."
  proposed_solution: "FR-01 to FR-07 below; precisions in prompt-78bead3c."
  requirements:
    - id: "FR-01"
      finding: "LC7-08"
      text: "In a session linked to a work item, a create proposal without a uuid for a document kind with coupled references belongs to that work item when the item has no document of the kind. When the item has one, a further document of the kind that started the item still gives a new work item; every other kind is refused with a text that names the UUID and op group. The rule applies when a proposal is recorded, edited and accepted."
    - id: "FR-02"
      finding: "LC7-09"
      text: "A reply that ends without text shows a notice with the reason, and the next message of the session works. A session that holds an empty reply from before this change works again without an action of the operator."
    - id: "FR-03"
      finding: "LC7-15"
      text: "A work item is finished when all its documents are closed or when it has no stage left. The register row of a finished work item is removed; its sessions can be rendered to the trace, archived and deleted. The meaning of closed elsewhere stays as it is."
    - id: "FR-04"
      finding: "LC7-18"
      text: "The protection of audit-report.md lets a write of the tool create pass whose entry for this file has append true. Every other write that would lose content stays refused, and the refusal names append as a way."
    - id: "FR-05"
      finding: "LC7-20"
      text: "The SHIP of an audit run is no evidence for a stage after the loop stage. While the engine state is that of an audit run of the item, the stage needs approval only if the item's latest loop run in the run history ended SHIPPED. The Engine screen offers Review and accept only while that stage needs approval."
    - id: "FR-06"
      finding: "LC7-06, LC7-10, LC7-14, LC7-21"
      text: "Texts: the message about a missing summary names it as an argument of the tool; the request for a result document holds the start and end time of the test run; the preview of the test commands shows the entered paths also inside a longer argument; the Access tab and the guide say that the readable paths limit the Logs screen and ad-hoc audits, not the planner's file tools."
    - id: "FR-07"
      finding: "LC7-12, LC7-13"
      text: "A run stopped by force has the outcome stopped in the run history, also after a Reset or a later run. The run history shows the ten newest runs and offers the others. In the chat only the list of sessions scrolls; its heading, buttons and search field stay in place."
  alternatives_considered:
    - "FR-01, naming the UUID in the request texts of the GUI only: rejected; the planner left it out although the request named it (p-ef8f83e6)"
    - "FR-01, refusing every missing uuid in a linked session: rejected; a model would need another round, and a new issue raised in an item's session is valid today"
    - "FR-02, not storing the empty reply: rejected; its statistics and reasoning would be lost, and sessions that hold one would stay blocked"
    - "FR-03, closing the documents on acceptance: rejected for RC1; it changes files and commits, needs a decision on the statuses, and is planned after RC1"
    - "FR-05, no acceptance after any audit run: rejected; the order loop run, audit, acceptance is the usual one"
  benefits:
    - "The findings part of the RC1 release gate can be met"
  risks:
    - "FR-01: a planner that wants a separate work item with a change document only must work in a new session; the refusal or the card names the UUID"
    - "FR-03: a finished item that is reopened by a revision has no register row until the operator adds one"

technical_details:
  current_behavior: "See issue-78bead3c."
  proposed_behavior: "FR-01 to FR-07 above."
  implementation_approach: "One Claude Code cloud session per prompt-78bead3c; planner review; operator merge; one verification audit in another session; macOS suite; a short live check of FR-01 to FR-05 in solax-modbus."
  code_changes:
    - { component: "chat", file: "ai/webui/src/chat/", change_summary: "FR-01, FR-02, FR-03, FR-06", functions_affected: ["ToolSet._propose", "ChatService.accept", "ChatService._run", "ChatService._item_states", "ChatService._check_removable", "to_openai", "validate"] }
    - { component: "services", file: "ai/webui/src/services/", change_summary: "FR-03, FR-05", functions_affected: ["approval_stages", "_apply_facts"] }
    - { component: "engine", file: "ai/engine/src/orchestrator.py", change_summary: "FR-04", functions_affected: ["_validate_audit_report_write"] }
    - { component: "engine control", file: "ai/core/src/engine_control.py", change_summary: "FR-07", functions_affected: ["force_stop"] }
    - { component: "screens", file: "ai/webui/src/plugins/, ai/webui/static/app.css", change_summary: "FR-05, FR-06, FR-07", functions_affected: ["outcomeCard", "historyCard", "summary", "commandView"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit and screen tests per requirement; mutations; the suite with two Python versions."
  test_cases:
    - "See prompt-78bead3c testing.unit_tests R1 to R7"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-01 to FR-07 in this order, one commit each; design and guide; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus after the audit; then the short live check and the release gate."

traceability:
  design_updates: ["design-7d400678 v1.32"]
  related_changes: ["change-0c72a526"]
  related_issues: ["issue-78bead3c"]

notes: "Approved under the operator's standing approval of 2026-12-23. The small items FR-06 and FR-07 are taken in because they touch the same functions or were asked for by the operator in the live check."

version_history:
  - version: "1.0"
    date: "2026-12-24"
    changes: ["Initial change record, approved under the operator's standing approval of 2026-12-23"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status verified: audit-78bead3c-verification-2026-12-26; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
