Created: 2026 December 8

```yaml
issue_info:
  id: "issue-6e97d1c0"
  title: "Web GUI work item 2d: approvals cannot be reviewed or recorded in the GUI"
  date: "2026-12-08"
  status: "closed"  # change-6e97d1c0 verified 2026-12-08 (audit-6e97d1c0)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-6e97d1c0"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Work item 2d of the web GUI (design-7d400678 §14.0), the last of
    increment 2. Requirements FR-07-01, FR-07-02, FR-07-04, FR-07-05 and the
    review and proposal entries of FR-08-02; design §7.4, §8.3
    (assess_approval). Operator decisions: approvals run approve.py as a
    subprocess and commit-first (FR-07-03) is deferred to increment 3
    (2026-12-04); the planner's assessment is requested automatically when
    a review opens; Approve is allowed with uncommitted documents, with a
    notice; 2d is one work item (2026-12-08).

affected_scope:
  components:
    - { name: "chat services", file_path: "ai/webui/src/chat/" }
    - { name: "services", file_path: "ai/webui/src/services/ (items.py, status.py, writer.py, new approvals.py)" }
    - { name: "routes", file_path: "ai/webui/src/server.py" }
    - { name: "screens", file_path: "ai/webui/src/plugins/items/, ai/webui/src/plugins/dashboard/, ai/webui/static/chat.js" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.8 §5.2, §7.4, §8.3, §9.1 (v1.9 with this work item)" }
  version: "main 70e7de3; governance 12.17"

behavior:
  expected: "A stage that needs the operator's approval offers Review and approve; a review card in the item's session shows the documents, their commit state, linter findings and the planner's assessment; Approve sets the completing status, runs approve.py and records the result; failures undo the status change."
  actual: "Approvals are recorded only by running approve.py in a terminal."
  impact: "The GUI cannot complete a stage that needs an approval."
  workaround: "python ai/engine/src/approve.py <uuid> <stage> in a terminal."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    approve.py (CLI '<uuid> <stage>', run from the project root; exit 0 with
    'approved and committed: ...' on stdout, exit 1 with the reason on
    stderr) records the blob hashes of the stage's evidence documents as
    they are on disk and commits ai/approvals.yaml alone. A stage without
    evidence (accept) records no hashes. Manifest stages with approval:
    change, prompt, accept; approval_status from/to only for change
    (proposed to approved). Existing tests fix the planner's exact tool set
    (three assertions) and 2c1 T2 requires propose_document to be the last
    GUI tool.

resolution:
  approach: "To be defined in change-6e97d1c0."
  change_ref: "change-6e97d1c0"

traceability:
  design_refs: ["design-7d400678 v1.9", "requirements-7d400678 v1.0 FR-07, FR-08-02, CON-08, CON-09, NFR-05"]
  change_refs: ["change-6e97d1c0"]

version_history:
  - version: "1.0"
    date: "2026-12-08"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-6e97d1c0 implemented and merged (74bf61b, f2936f8) and verified (audit-6e97d1c0-verification-2026-12-08). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
