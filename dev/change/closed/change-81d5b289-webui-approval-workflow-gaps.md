Created: 2026 December 11

```yaml
change_info:
  id: "change-81d5b289"
  title: "Web GUI increment 3, change 1: re-approval after a status reset, superseded reviews, engine evidence for the planner, design v1.10"
  date: "2026-12-11"
  status: "verified"  # operator approval 2026-12-11; merged a4a7dc0; verified (audit-81d5b289); live check 2026-12-16
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-81d5b289"
    issue_iteration: 1
    prompt_ref: "prompt-81d5b289"

source:
  type: "issue"
  reference: "issue-81d5b289"
  description: "Live-check findings M1, M2, M3 with L-01, L-08 and audit-6e97d1c0 F-01 (report-7d400678; operator decisions 2026-12-10 and 2026-12-11)."

scope:
  summary: >
    A stage whose open document has the manifest's approval_status.from
    status is offered for approval (M1). The next action follows the
    stages that need approval (L-01). A review is bound to the content it
    was opened on; a review whose documents or engine evidence changed is
    superseded and cannot be approved (M2). The planner's context and
    work_status carry the engine result, the pending approvals and, for
    the accept stage, the engine's work summary (M3, options 1 and 2a).
    The planner is pointed to the card's Approve and the review request is
    marked as such (L-08). A failed approval reports an undone status
    change only when there was one (audit-6e97d1c0 F-01). Design v1.10
    records the rules.
  affected_components:
    - { name: "work items service", file_path: "ai/webui/src/services/items.py", change_type: "modify" }
    - { name: "approvals service", file_path: "ai/webui/src/services/approvals.py", change_type: "modify" }
    - { name: "reviews", file_path: "ai/webui/src/chat/reviews.py", change_type: "modify" }
    - { name: "chat runner", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "planner context and tools", file_path: "ai/webui/src/chat/context.py, ai/webui/src/chat/tools.py", change_type: "modify" }
    - { name: "planner profile", file_path: "ai/governance/software-engineering/planner-profile.yaml", change_type: "modify" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, ai/webui/static/app.css", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["status line", "7.1", "7.4", "8.2", "8.3", "9.1", "Version History"] }
  out_of_scope:
    - "ai/core/src/stages.py and the engine (orchestrator.py, approve.py) are not changed"
    - "Persisting the reviewer's SHIP message (option 2b; dev/task.md with O-03)"
    - "The deliverable diff for the planner (dev/task.md)"
    - "The status reset caused by Edit directly when the operator edits the status field; the approval path is Review and approve"
    - "Refresh of other screens after a decision (L-02, change B)"

rational:
  problem_statement: "See issue-81d5b289."
  proposed_solution: >
    Requirements FR-01 to FR-08 below, all in the web GUI layer; the
    review binding reuses the blob hash rule of approve.py
    (stages.stage_blobs).
  requirements:
    - id: "FR-01"
      finding: "M1"
      text: >
        approval_stages (services/items.py) lists, in addition to rules (i)
        and (ii), a stage with evidence whose document kind has
        approval_status when an open (not closed) document of the stage has
        the status approval_status.from. A closed item still lists none.
        approvals.approve() needs no change: it already completes the
        status from -> to and runs approve.py, whose later entry replaces
        the earlier approval.
    - id: "FR-02"
      finding: "L-01"
      text: >
        _next_action takes the item's approvals. Order: no current stage ->
        Complete; approvals not empty -> {who: You, what: approve <first
        stage in approvals>}; a missing 'document' entry when an open
        document of that stage exists -> {who: <owner>, what: complete the
        <stage> document (status <status>)}; without such a document ->
        'write the <stage> document' as now; the remaining rules unchanged.
    - id: "FR-03"
      finding: "M2"
      text: >
        build_review records review.binding. Stage with evidence:
        {documents: {<path relative to ai/workspace/>: <blob hash>}} from
        stages.stage_blobs for the stage. Stage without evidence: {engine:
        {status, rc}, files: {work-summary.txt: <blob hash or null>,
        awaiting-approval.md: <blob hash or null>}} from the state folder.
        reviews.binding_of(project_root, manifest, item, stage) computes
        the current binding; reviews.changed(review, current) returns a
        one-line reason ('changed: <paths>', 'added: ...', 'removed: ...',
        'engine state changed', 'engine evidence changed') or None. A review
        without binding (opened before this change) counts as changed with
        the reason 'opened before document binding'.
    - id: "FR-04"
      finding: "M2"
      text: >
        A changed open review is superseded by appending {type: supersede,
        id, review: <r-id>, reason, time}; reviews.state returns
        'superseded' for it, open_review and open_all skip it. The check
        runs (a) when a session view is built, for each open review in it;
        (b) in open_review: a changed open review of the same stage is
        superseded and a new review is opened (201, with the request
        message as for any new review); (c) in approve, inside the writer
        lock through check(): a changed review is superseded and the call
        refused with 409 'review <r-id> is superseded: <reason>; open a new
        review with Review and approve'. The card of a superseded review
        shows the reason and no Approve. The planner gets no line for a
        supersede event (as for review events, change-6e97d1c0 FR-09).
    - id: "FR-05"
      finding: "M3 option 1"
      text: >
        items._build adds engine: {status, rc} when names_item(engine,
        uuid), else null. The context block adds 'Engine: <status> (rc
        <rc>), run of this work item' when engine is set and 'Approvals
        pending: <stages>' when approvals is not empty. work_status returns
        the new field (its description names it).
    - id: "FR-06"
      finding: "M3 option 2a"
      text: >
        When engine.status is ship and approvals contains a stage without
        evidence, the context block adds 'Engine run evidence (state
        folder):' with work-summary.txt (first EVIDENCE_CHARS = 8000
        characters, with a truncation line) and awaiting-approval.md (same
        limit), each under its file name; an absent file is named as
        absent. Read-only; no model call.
    - id: "FR-07"
      finding: "L-08"
      text: >
        (a) The context block replaces stages.py's '(python
        ai/engine/src/approve.py <uuid> <stage>)' and 'review and
        re-approve (python ai/engine/src/approve.py <uuid> <stage>)' in the
        Missing lines with '(the operator approves with Review and approve
        in the GUI)'; stages.py output is unchanged elsewhere.
        (b) planner-profile.yaml: 'You never approve. Approvals are
        operator actions recorded by approve.py.' becomes 'You never
        approve. The operator approves with Review and approve in the web
        GUI, which records the approval with approve.py; do not suggest
        running approve.py.'
        (c) The review request message event carries origin: review. It is
        sent to the model as a user message as now; chat.js shows it
        labelled 'Review request' without Edit and Delete, and edit and
        delete of such an event are refused with 400.
    - id: "FR-08"
      finding: "audit-6e97d1c0 F-01"
      text: >
        approvals.approve() returns status_undone: true only when it
        restored a status write, else false; the approval event records it;
        chat.js says 'The approval failed; the status change was undone.'
        only when status_undone is true, otherwise 'The approval failed.'
  alternatives_considered:
    - "M1: a separate re-approve action: rejected (operator decision 2026-12-11, one source of truth)"
    - "M2: refuse approval until a new review exists without superseding: rejected (operator decision 2026-12-11)"
    - "M2: compare modification times instead of blob hashes: rejected; blob hashes are the rule approve.py binds approvals with (operator agreement 2026-12-11)"
    - "M3: make accept current after SHIP in stages.py: rejected; shared with the engine's pre-run check (change-6e97d1c0 amendment 1)"
    - "M3: the reviewer's SHIP message (option 2b): not persisted by the engine; deferred with O-03 (operator decision 2026-12-11)"
  benefits:
    - "An approval always rests on a review of the content approved"
    - "Re-approval after a revision stays in the GUI"
    - "The planner can assess the accept stage from the engine's evidence"
  risks:
    - "Hashing documents on each session view adds file reads; mitigated: only open reviews of that session, a few documents each"
    - "Reviews opened before this change become superseded; mitigated: one click on Review and approve opens a bound review"
    - "work-summary.txt is the worker's own account, not an independent check; mitigated: the context names its source"

technical_details:
  current_behavior: "See issue-81d5b289 behavior.actual."
  proposed_behavior: "FR-01 to FR-08 above; design v1.10 text given in prompt-81d5b289."
  implementation_approach: "Claude Code cloud session per prompt-81d5b289 on a session branch: first the design v1.10 text exactly as given (docs(dev) commit), then code and tests; planner review; operator fast-forward merge; independent verification audit; operator live check in solax-modbus before closure."
  code_changes:
    - { component: "items", file: "ai/webui/src/services/items.py", change_summary: "FR-01 approval rule, FR-02 next action, FR-05 engine field", functions_affected: ["approval_stages", "_next_action", "_build"] }
    - { component: "reviews", file: "ai/webui/src/chat/reviews.py", change_summary: "FR-03 binding, FR-04 supersede event and state, FR-07c origin", functions_affected: ["build_review", "state", "open_review", "open_all", "annotate", "new: binding_of, changed, supersede"] }
    - { component: "runner", file: "ai/webui/src/chat/runner.py", change_summary: "FR-04 checks in view, open_review and approve; FR-07c origin and refused edit/delete", functions_affected: ["view", "open_review", "approve", "start", "edit", "delete_event"] }
    - { component: "context", file: "ai/webui/src/chat/context.py", change_summary: "FR-05, FR-06, FR-07a context block lines", functions_affected: ["context_block"] }
    - { component: "tools", file: "ai/webui/src/chat/tools.py", change_summary: "FR-05 work_status description", functions_affected: ["_gui_tools"] }
    - { component: "approvals", file: "ai/webui/src/services/approvals.py", change_summary: "FR-08 status_undone", functions_affected: ["approve"] }
  interface_changes:
    - "Work item JSON: new field engine ({status, rc} or null); next_action wording per FR-02"
    - "Session events: new type supersede; review.binding; message.origin (review); approval.status_undone"
    - "POST /api/approvals: 409 for a superseded review; POST /api/reviews: 201 when a changed open review was superseded"

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest with fixture git projects, the real approve.py and linter, the stub planner; static front-end checks; headless browser smoke (not committed); mutations on the new rules (not committed)."
  test_cases:
    - "T1 FR-01: after a status reset of an approved change, approvals contains change; Approve sets approved and re-approves; the stage advances"
    - "T2 FR-01: a closed item and a stage whose document has another status list no approval"
    - "T3 FR-02: next action for a proposed change, a reset change, a missing document, a SHIP naming the item (You: approve accept) and a complete item"
    - "T4 FR-03/04: a document changed after the review opened supersedes it on view, on open_review (new review 201) and on approve (409, approve.py not run, approvals.yaml unchanged)"
    - "T5 FR-03/04: for accept, a new work-summary.txt or a changed engine state supersedes the review; an unchanged one does not"
    - "T6 FR-03: a review event without binding counts as superseded"
    - "T7 FR-05/06: the context block of a shipped item names the engine result, the pending approvals and the evidence files, truncated at EVIDENCE_CHARS; an absent file is named"
    - "T8 FR-07: no approve.py command in the context block's Missing lines; the review request has origin review and edit/delete are refused"
    - "T9 FR-08: a failed approval without a status write records status_undone false; with one, true and the file restored"
    - "T10 regression: existing approval, review and context tests updated only where FR-01 to FR-08 change the expected output"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; mutations of the FR-01, FR-02 and FR-04 rules killed; operator live check"

implementation:
  effort_estimate: "1 day"
  implementation_steps:
    - "Baseline; design v1.10 text; items rules; review binding and supersede; runner checks; context and tools; approvals status_undone; planner profile; chat.js card states and review request; tests; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits; session files keep the new events, which the previous code ignores."
  deployment_notes: >
    Propagate to solax-modbus; operator live check there: revise an approved
    change and re-approve it in the GUI (M1); accept a revision while a
    review is open and confirm the card is superseded and Approve refused,
    then approve a new review (M2); after a SHIP, open the accept review and
    confirm the planner cites the engine result and the work summary (M3);
    a failing approval of a prompt shows no undone status (F-01).

traceability:
  related_changes: ["change-6e97d1c0 (2d)", "change-b93e1a9b (2c2)"]
  related_issues: ["issue-81d5b289"]

notes: "The implementing session applies the design v1.10 text given in the prompt verbatim; the decisions it records were taken by the operator on 2026-12-10 and 2026-12-11."

version_history:
  - version: "1.0"
    date: "2026-12-11"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status verified: audit-81d5b289-verification-2026-12-11 (F-01, F-02 to dev/task.md); operator live check passed (report-7d400678-live-check-increment-3, A1 to A8; A3 skipped). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
