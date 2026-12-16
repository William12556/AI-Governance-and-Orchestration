Created: 2026 December 11

```yaml
issue_info:
  id: "issue-81d5b289"
  title: "Web GUI increment 3, change 1: approval workflow gaps (M1, M2, M3)"
  date: "2026-12-11"
  status: "closed"  # change-81d5b289 verified (audit-81d5b289); live check 2026-12-16
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-81d5b289"
    change_iteration: 1

source:
  origin: "test_result"
  test_ref: "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1, §5.2"
  description: >
    Operator live check of web GUI increment 2 (2026-12-09/10, GTach and
    solax-modbus). Findings M1, M2 and M3 were scheduled as the first change
    of increment 3 (operator decision 2026-12-10, option A; dev/task.md).
    L-01, L-08 and audit-6e97d1c0 F-01 are included because they share the
    code path (operator agreement 2026-12-11).

affected_scope:
  components:
    - { name: "work items service", file_path: "ai/webui/src/services/items.py (approval_stages, _next_action, items)" }
    - { name: "approvals service", file_path: "ai/webui/src/services/approvals.py" }
    - { name: "review cards", file_path: "ai/webui/src/chat/reviews.py" }
    - { name: "planner context and tools", file_path: "ai/webui/src/chat/context.py, ai/webui/src/chat/tools.py (work_status)" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js (review card, approval result)" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.9 §7.4, §8.2, §8.3, §9.1" }
  version: "main fcadbf8; governance 12.17"

reproduction:
  prerequisites: "A project with the SE governance model and the web GUI of increment 2."
  steps:
    - "M1: approve the change stage of a work item; revise the approved change document through a planner proposal (Status reset: change_info.status approved -> proposed). Work items and the item session offer no Review and approve for the change stage."
    - "M2: open a review (Review and approve); accept a revision of one of its documents; the open review still offers Approve, and its assessment refers to the earlier content."
    - "M3: after an engine run ends with SHIP for the item, open the review of the accept stage; the planner states that implement is the current stage and declines to assess."
  frequency: "always"
  error_output: "None; the GUI shows no error."

behavior:
  expected: >
    (M1) A stage whose document awaits the operator's approval status after
    a status reset is offered for review and approval in the GUI.
    (M2) An approval always rests on a review of the documents as they are
    at approval time. (M3) The planner can assess the accept stage from the
    engine result. (L-01) The next action names what is actually missing.
    (L-08) The planner points to the card's Approve, not to approve.py.
    (audit-6e97d1c0 F-01) A failed approval reports an undone status change
    only when there was one.
  actual: >
    (M1) No stage is offered; the operator edits the status in the file and
    runs approve.py in a terminal. An edit of the status through Edit
    directly resets it again. (M2) The review stays open and approvable
    after its documents change (solax-modbus review r-92b02e51, opened
    15:01, revision accepted 15:32, approved 15:33). (M3) The planner sees
    implement as current and "Engine: run the loop" as next action; the
    SHIP result is not in its context. (L-01) "write the X document" is
    shown when the document exists with status proposed; "Engine: run the
    loop" after SHIP. (L-08) The review request appears as an operator
    message with Edit and Delete, and the planner recommends approve.py in
    Terminal. (audit-6e97d1c0 F-01) The card says the status change was
    undone also when none was made.
  impact: >
    M2 lets an approval be recorded on the strength of an assessment of
    different content. M1 and M3 force work outside the GUI or leave the
    acceptance unassessed.
  workaround: "M1: set the status in the file and run python ai/engine/src/approve.py <uuid> <stage>. M2: open a new review by hand. M3: none in the GUI."

analysis:
  root_cause: >
    (M1, L-01) After a status reset, stages.py reports the stage's missing
    entry as '<stage>: document ... (found: proposed)'. approval_stages
    (services/items.py) lists a stage only for the entries 'operator
    approval' and 'the approval does not match', and _next_action maps any
    'document' entry to 'write the <stage> document'.
    (M2) A review records its documents as {path, committed}, without the
    content it was opened on; nothing compares the documents at approval
    time with those at review time.
    (M3, L-01) stages.py keeps the loop stage current until the accept
    approval exists (deliberately, change-6e97d1c0 amendment 1). The
    engine state is read in items() only for approval_stages. The context
    block (chat/context.py) prints current stage, next action and missing
    entries, but neither the engine state nor the pending approvals;
    work_status returns approvals but no engine state; review events are
    not sent to the model (change-6e97d1c0 FR-09). After SHIP the state
    folder holds work-summary.txt and awaiting-approval.md; the
    reviewer's SHIP message is not written to any file.
    (L-08, inference) The context block's Missing list carries stages.py's
    text 'operator approval (python ai/engine/src/approve.py <uuid>
    <stage>)', which the planner repeats.
  technical_notes: >
    stages.py is shared through ai/core/ and drives the engine's pre-run
    check; this change does not modify it. The manifest's approval_status
    from/to applies to the change document only (proposed -> approved).
    approve.py stays the only writer of ai/approvals.yaml.

resolution:
  approach: >
    Operator decisions 2026-12-11:
    (M1, option a) extend approval_stages so that a stage whose open
    document has the manifest's approval_status.from as its status (as
    after a status reset) is listed for approval; no separate re-approve
    action.
    (M2, option a) a review whose documents change after it opened is
    closed as superseded and a new review is required; Approve on a
    superseded review is refused.
    (M3, options 1 and 2) pass the engine result (status, rc, whether the
    run names the item) and the pending approvals into the items service,
    the context block and work_status; _next_action gives 'You: approve
    accept' after a SHIP that names the item; for a stage without
    evidence (accept), the context includes the engine's work-summary.txt
    (the worker's final message and the files it wrote) and
    awaiting-approval.md, truncated (option 2a, operator decision
    2026-12-11). The engine does not persist the reviewer's SHIP message
    (orchestrator.py: the verdict is read from the reviewer's final
    message; only REVISE feedback is written); persisting it (option 2b)
    is out of scope and recorded in dev/task.md with O-03.
    stages.py and the engine unchanged.
    The deliverable diff for the planner is out of scope (dev/task.md row
    'Planner access to the deliverable diff').
    Details to be defined in change-81d5b289.
  change_ref: "change-81d5b289"

traceability:
  design_refs: ["design-7d400678 v1.9", "requirements-7d400678 v1.0 FR-07, CON-08, CON-09"]
  change_refs: ["change-81d5b289"]
  test_refs: ["report-7d400678-live-check-increment-2", "audit-6e97d1c0-verification-2026-12-08 F-01"]

version_history:
  - version: "1.0"
    date: "2026-12-11"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status closed: change-81d5b289 implemented and merged (a4a7dc0), verified (audit-81d5b289-verification-2026-12-11) and passed the operator live check (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
