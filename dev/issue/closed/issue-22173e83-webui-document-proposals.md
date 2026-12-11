Created: 2026 December 7

```yaml
issue_info:
  id: "issue-22173e83"
  title: "Web GUI work item 2c1: the planner cannot propose documents and the GUI cannot write them"
  date: "2026-12-07"
  status: "closed"  # change-22173e83 verified 2026-12-07 (audit-22173e83)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-22173e83"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Work item 2c of the web GUI (design-7d400678 v1.7 §14.0), split by
    operator decision 2026-12-07 into 2c1 (this issue: proposal tool,
    proposal records, chat cards with Accept and Reject, document writes
    with the linter, new work item UUID) and 2c2 (Documents screen:
    proposal view, edit before accepting, Ask planner to revise, Edit
    directly; and the 2c points of dev/task.md row 7d400678).
    Requirements FR-04-01 to FR-04-05, FR-05-01; design §7.2, §7.3, §8.3,
    §8.4. Operator decisions 2026-12-07: the session of a new work item is
    linked to its UUID, not renamed (NFR-05); accepting a changed change
    document sets its status from approved back to proposed; 2c writes the
    file only, git actions follow in increment 3; the task-register link
    of a new work item (FR-10-06) follows in increment 4.

affected_scope:
  components:
    - { name: "chat services", file_path: "ai/webui/src/chat/" }
    - { name: "document writes", file_path: "ai/webui/src/services/" }
    - { name: "routes", file_path: "ai/webui/src/server.py" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, app.css" }
  designs:
    - { design_ref: "design-7d400678 v1.7 §5.2, §7.2, §7.3, §8.3, §8.4, §9.1, §10.1" }
  version: "main dcc5b9f or later; governance 12.17"

behavior:
  expected: "The planner proposes a new document or one group revision; the operator accepts or rejects it in the chat; on acceptance the GUI writes the document from its template, runs the linter and undoes the write on an ERROR."
  actual: "The planner has read-only tools only; documents are written by hand."
  impact: "Planning in the GUI ends at advice; every document is still typed by the operator or a desktop planner."
  workaround: "Claude Desktop as planner."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    The manifest's documents: block gives per kind the template, root,
    folder, prefix, generated, fields, groups and approval_status
    (DocumentSpec in ai/core/src/manifest.py). Templates carry a Template
    and a Schema section (JSON Schema with required and enum). linter.py
    takes a workspace folder, prints 'SEVERITY [check] path: message' lines
    and exits 1 on an ERROR. Approvals record git blob hashes, so a changed
    document already makes its stage approval stale in the stage report.

resolution:
  approach: "To be defined in change-22173e83."
  change_ref: "change-22173e83"

traceability:
  design_refs: ["design-7d400678 v1.7", "requirements-7d400678 v1.0 FR-04-01 to FR-04-05, FR-05-01, CON-08, CON-09, NFR-02, NFR-05"]
  change_refs: ["change-22173e83"]

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-22173e83 implemented and merged (f41cc08) and verified (audit-22173e83-verification-2026-12-07). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
