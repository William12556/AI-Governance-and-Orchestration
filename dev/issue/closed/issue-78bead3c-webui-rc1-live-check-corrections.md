Created: 2026 December 24

```yaml
issue_info:
  id: "issue-78bead3c"
  title: "Web GUI RC1: defects found in the combined live check"
  date: "2026-12-24"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-78bead3c"
    change_iteration: 1

source:
  origin: "test"
  test_ref: "dev/test/test-7d400678-live-check-rc1.md"
  description: >
    The combined RC1 live check of 2026-12-23 and 2026-12-24 passed in all
    sections. It found two defects of medium severity (LC7-08, LC7-09), one
    requirement that is not met (LC7-15; FR-10-02 and FR-13-05) and a refused
    valid write of an audit run (LC7-18). They keep the release gate open
    (dev/README.md §7.0 item 2). Reading the code for LC7-20 showed one more
    defect: the SHIP of an audit run counts as the SHIP of the implementation.

affected_scope:
  components:
    - { name: "chat", file_path: "ai/webui/src/chat/" }
    - { name: "services", file_path: "ai/webui/src/services/" }
    - { name: "engine screen", file_path: "ai/webui/src/plugins/engine/" }
    - { name: "tests screen", file_path: "ai/webui/src/plugins/tests/screen.js" }
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py" }
  designs:
    - { design_ref: "design-7d400678 v1.31" }
  version: "main 6d726f5"

reproduction:
  steps:
    - "LC7-08: in the session of a work item the planner calls propose_document with op create, doc change and no uuid. The proposal is accepted as valid; Accept writes the change under a new UUID, apart from its issue. Observed twice (p-0b0605c6, p-ef8f83e6)."
    - "LC7-09: at the tool round limit the model answers with another tool call and no text. The reply is stored with empty text and without a notice. The next message fails with error 400 of the Mistral API (Assistant message must have either content or tool_calls), and so does every further one."
    - "LC7-15: accept a work item. Its register row stays Active, and Settings, Stored data shows its session as open without Render to trace, until all its documents are moved to closed/ outside the GUI."
    - "LC7-18: an audit run whose reviewer appends to audit-report.md with the tool create and append true. The write is refused as an overwrite."
    - "LC7-20: after an audit run of an item ends with SHIP, the Engine screen says 'Stage accept awaits operator approval', also for an accepted item. By the code (services/items.py, approval_stages rule (ii)) an item whose last loop run was BLOCKED can be accepted after an audit run of it ended with SHIP."
    - "LC7-06, LC7-10, LC7-12, LC7-13, LC7-14, LC7-21: see test-7d400678-live-check-rc1 §12.1."
  frequency: "LC7-08 and LC7-09 depend on the model; the others always"

behavior:
  expected: "As FR-03, FR-04, FR-09-06, FR-10-02 and FR-13-05 of requirements-7d400678."
  actual: "As listed."
  impact: "Documents apart from their work item; a session that refuses every message; a register that keeps finished work; lost audit entries and iterations; acceptance without a shipped implementation."
  workaround: "LC7-08: reject the proposal and name the UUID. LC7-09: Edit on the earlier message. LC7-15: move the documents by hand. LC7-18: the reviewer's next iteration. LC7-20: read the run type in the run history."

analysis:
  root_cause: >
    LC7-08: the validation does not know the session. LC7-09: the final reply
    is stored without a look at its text (chat/runner.py, _run), and an empty
    one is sent to the model (chat/context.py, to_openai). LC7-15: accepted is
    read as all documents closed, and the GUI closes no documents. LC7-18:
    _validate_audit_report_write knows no append. LC7-20: the engine state is
    compared with the UUID in the task name only, and the name of an audit
    task holds it too.

resolution:
  approach: "change-78bead3c."
  change_ref: "change-78bead3c"

traceability:
  design_refs: ["design-7d400678 v1.31"]
  change_refs: ["change-78bead3c"]
  test_refs: ["test-7d400678-live-check-rc1"]

version_history:
  - version: "1.0"
    date: "2026-12-24"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-78bead3c verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
