Created: 2026 December 20

```yaml
change_info:
  id: "change-af917615"
  title: "RC1 batch B1: Task register and Audits screens"
  date: "2026-12-20"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-af917615"
    issue_iteration: 1
    prompt_ref: "prompt-af917615"

source:
  type: "issue"
  reference: "issue-af917615"
  description: "RC1 batch B1, wave 2 (design-7d400678 v1.26 §14.1); runs in parallel with change-9d647a8e (batch C2) under §14.2."

scope:
  summary: >
    The manifest gains the task_register block (DEP-04). A task register
    service and the Task register screen implement FR-10, including paused
    work items that cannot be run. An audit service and the Audits screen
    implement FR-11: reports of both formats, dispositions recorded in the
    report, Ask planner, Close, and the ad-hoc audit start through a
    planner-proposed audit index. Three proposal kinds are added: task,
    dispositions and audit-index.
  affected_components:
    - { name: "manifest", file_path: "ai/governance/software-engineering/manifest.yaml", change_type: "modify" }
    - { name: "manifest loader", file_path: "ai/core/src/manifest.py", change_type: "modify" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py", change_type: "modify" }
    - { name: "task register service", file_path: "ai/webui/src/services/tasks.py", change_type: "add" }
    - { name: "audit service", file_path: "ai/webui/src/services/audits.py", change_type: "add" }
    - { name: "items and status", file_path: "ai/webui/src/services/items.py, ai/webui/src/services/status.py", change_type: "modify" }
    - { name: "chat", file_path: "ai/webui/src/chat/proposals.py, tools.py, runner.py", change_type: "modify" }
    - { name: "engine plugin", file_path: "ai/webui/src/plugins/engine/routes.py", change_type: "modify" }
    - { name: "tasks plugin", file_path: "ai/webui/src/plugins/tasks/", change_type: "add" }
    - { name: "audits plugin", file_path: "ai/webui/src/plugins/audits/", change_type: "add" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.26", sections: ["§7.6", "§7.9", "§8.3", "§8.4", "§10.2"] }
  out_of_scope:
    - "Settings (batch B2)"
    - "Help, tips, guides, Overwatch removal, parity and work item details (batch C2, parallel)"
    - "Acting on autonomy recommendations (requirements §8.0)"

rational:
  problem_statement: "See issue-af917615."
  proposed_solution: "FR-01 to FR-08 below; precisions in prompt-af917615."
  requirements:
    - id: "FR-01"
      finding: "DEP-04, design §10.2"
      text: >
        The SE manifest gains task_register (statuses, initial, linked,
        paused, reason_required, actions per status) as design §10.2; the
        manifest loader validates it. Content of the GUI's rules comes from
        the manifest (CON-07).
    - id: "FR-02"
      finding: "FR-10-01 to FR-10-05, FR-10-08, design §7.6"
      text: >
        services/tasks.py parses and writes the four-column table of
        ai/task.md; sets the linked status for rows whose work item is in
        progress and removes rows whose work item is accepted; offers the
        actions the manifest allows per status, with reasons where required;
        Resume returns to the previous status; derives references for linked
        rows. A deferred or parked row with a work item pauses it.
    - id: "FR-03"
      finding: "FR-10-05, FR-11-01"
      text: >
        A paused work item is not listed as ready and its engine start and
        audit start are refused with the row's status; its documents can
        still be written and approved.
    - id: "FR-04"
      finding: "FR-10-06, FR-10-07"
      text: >
        Start work item opens a new planner session seeded with the row's
        text and linked to the row; when that session's first document is
        accepted, the new UUID is written into the row. A row can be added in
        the operator's words or as a planner proposal (propose_task_entry).
    - id: "FR-05"
      finding: "FR-10, prototype vTasks"
      text: "Task register screen (plugin tasks, order 40) after vTasks."
    - id: "FR-06"
      finding: "FR-11-03 to FR-11-07, design §7.9 v1.26"
      text: >
        services/audits.py lists the audit reports of ai/workspace/audit/
        (engine reports and T08 documents), reads their findings, records
        one disposition per finding (issue, task, none with reason) in the
        report's dispositions block, and closes an audit when every finding
        has one. Ask planner returns a dispositions proposal applied
        together on Accept. An autonomy recommendation is shown read-only.
    - id: "FR-07"
      finding: "FR-11-01, FR-11-02, design §7.9 v1.26"
      text: >
        Ad-hoc audit start: the planner proposes the audit index
        (propose_audit_index); on Accept the GUI writes audit-index.md and
        an audit task file in the state folder and starts an audit run with
        the auditor model (default the reviewer role's model) through
        engine_control.start(audit=True).
    - id: "FR-08"
      finding: "FR-11, prototype vAudits; plugins README"
      text: "Audits screen (plugin audits, order 70) after vAudits; plugins README rows for tasks and audits."
  alternatives_considered:
    - "Deferring the ad-hoc audit start: rejected (operator decision 2026-12-20)"
  benefits:
    - "FR-10 and FR-11 complete"
  risks:
    - "runner.py and items.py are also changed by C2; the merge of the second branch may need a manual resolution"

technical_details:
  current_behavior: "See issue-af917615."
  proposed_behavior: "FR-01 to FR-08 above; precisions in prompt-af917615."
  implementation_approach: "Claude Code cloud session per prompt-af917615, in parallel with change-9d647a8e; planner review; operator merge; one verification audit; the combined RC1 live check."
  code_changes:
    - { component: "services", file: "ai/webui/src/services/tasks.py, audits.py", change_summary: "FR-02, FR-06, FR-07", functions_affected: ["new"] }
    - { component: "plugins", file: "ai/webui/src/plugins/tasks/, audits/", change_summary: "FR-05, FR-08", functions_affected: ["new"] }
  interface_changes:
    - "Manifest key task_register; routes under /api/tasks/ and /api/audits/; proposal kinds task, dispositions, audit-index; engine_control.start(audit=True)"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR, route tests through the security middleware, static front-end checks, mutations (not committed), headless Chromium smoke."
  test_cases:
    - "See prompt-af917615 testing.unit_tests T1 to T18 and smoke S1 to S6"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed; smoke passes"

implementation:
  effort_estimate: "one to two days of session work"
  implementation_steps:
    - "Baseline; steps 1 to 6 of the prompt, one commit each at least; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-9d647a8e", "change-4ada53af"]
  related_issues: ["issue-af917615"]

notes: "RC1 batch B1 (design-7d400678 v1.26 §14.1). RC1 rules of dev/README.md §7.1 apply."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-20"
    changes: ["Approved by the operator; prompt-af917615 adds the session-opening rule for screens (api.openSession when present)"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-af917615-verification-2026-12-21, findings closed by change-6a18c2a1; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
