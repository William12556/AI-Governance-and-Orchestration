Created: 2026 December 7

```yaml
issue_info:
  id: "issue-b93e1a9b"
  title: "Web GUI work item 2c2: the Documents screen does not show or edit proposals; 2c defects and open points remain"
  date: "2026-12-07"
  status: "closed"  # change-b93e1a9b verified 2026-12-08 (audit-b93e1a9b, remediation change-866fc4ca audit-866fc4ca)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-b93e1a9b"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Second part of web GUI work item 2c (operator decision 2026-12-07).
    Requirements FR-04-02 (edit a proposal, then accept), FR-05-03
    (proposal shown with its proposed content highlighted), FR-05-04 (Ask
    planner to revise per group), FR-05-05 (Edit directly). Operator
    decisions 2026-12-07 after audit-22173e83: a writer lock around every
    accept and direct edit (audit-22173e83 F-01); message actions supersede
    the pending proposals of the reply groups they remove; the project
    session is not linked to a new work item; decisions reach the model at
    the start of the next operator message, not as a system message. The
    2c points of dev/task.md row 7d400678: audit-b82c3087 F-01 (a late
    Documents view response replaces the selected document), a fixed
    details heading, the selected row centred when the details open,
    audit-ea3a0388 F-01 (short windows), a document without a YAML block
    shown as information, a public parse-error helper in docs.py, the Work
    items table header letting scrolled rows show above it, and
    audit-fba779c0 F-01 (regenerate does not record the chosen model and
    profile).

affected_scope:
  components:
    - { name: "Documents and Work items screens", file_path: "ai/webui/src/plugins/docs/, ai/webui/src/plugins/items/" }
    - { name: "chat services", file_path: "ai/webui/src/chat/" }
    - { name: "writer and documents services", file_path: "ai/webui/src/services/" }
    - { name: "core docs", file_path: "ai/core/src/docs.py" }
    - { name: "front end", file_path: "ai/webui/static/" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.7 §5.2, §7.2, §7.3, §8.2 (v1.8 with this work item)" }
  version: "main 0891df6 or later; governance 12.17"

behavior:
  expected: "Proposals are visible and editable in the Documents screen; a document group can be sent to the planner for revision or edited directly; accepts and edits cannot overwrite each other; the listed defects are fixed."
  actual: "Proposals exist only as chat cards with Accept and Reject; documents cannot be edited in the GUI; the defects and open points listed above remain."
  impact: "Document work still needs an editor outside the GUI; a lost accepted revision is possible in rare cases; some layouts clip."
  workaround: "Edit documents outside the GUI."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan); deferred findings of earlier work items."
  technical_notes: "services/writer.py (2c1) builds and revises documents with the linter and undo; it is the single write path for Edit directly as well. Tests that fix the decision line as a system message (test_webui_proposals.py T11) and any test that links the project session describe behaviour this item changes by operator decision."

resolution:
  approach: "To be defined in change-b93e1a9b."
  change_ref: "change-b93e1a9b"

traceability:
  design_refs: ["design-7d400678 v1.8", "requirements-7d400678 v1.0 FR-04-02, FR-05-02 to FR-05-05, NFR-05"]
  change_refs: ["change-b93e1a9b", "change-22173e83"]

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-b93e1a9b implemented and merged (756259e, 03b2698) and verified by audit-b93e1a9b-verification-2026-12-08 with its remediation change-866fc4ca (audit-866fc4ca-verification-2026-12-09). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
