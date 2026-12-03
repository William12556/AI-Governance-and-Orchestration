Created: 2026 December 3

```yaml
issue_info:
  id: "issue-1577d969"
  title: "Web GUI work item 1c: no Dashboard or Work items screen"
  date: "2026-12-03"
  status: "closed"  # change-1577d969 verified 2026-12-03
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-1577d969"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    The GUI shell (change-12dc7ae4) has no screens. Work item 1c adds the
    read-only Dashboard and Work items screens (requirements-7d400678
    FR-06, FR-08; design-7d400678 v1.3 §7.1, §14.0) and takes over the
    findings and open points of work item 1b (audit-12dc7ae4 F-01, F-02;
    change-12dc7ae4 v1.2). dev/task.md row 7d400678.

affected_scope:
  components:
    - { name: "web GUI", file_path: "ai/webui/src/ (services, plugins dashboard and items, events, plugins loader, server), ai/webui/static/app.js" }
    - { name: "shared code", file_path: "ai/core/src/engine_control.py, ai/core/src/docs.py (new)" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py" }
  designs:
    - { design_ref: "design-7d400678 v1.3 §5.2, §7.1, §11.0, §13.0, §14.0" }
  version: "main 4559a4c; governance 12.15"

behavior:
  expected: >
    The GUI shows a Dashboard (engine, context budget and git cards,
    Waiting for you, pipeline, notices) and a Work items screen (table with
    search, stage filter, Show closed, sorting, details panel), computed
    from project files without a model call.
  actual: "The sidebar shows no screens; Overwatch remains the only status view."
  impact: "The GUI is not yet usable in a downstream project."
  workaround: "Overwatch and engine-mcp work_status."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    Data available now: stages.scan report (ai/core/src/stages.py), the
    manifest, run.json and context-budget.md in the state folder, git.
    Data of later increments (planner, chat sessions, task register,
    audits, test runs, GUI activity) is left out (operator decision
    2026-12-03). Carried over from 1b: an unparsable plugin.yaml prints a
    multi-line message (audit-12dc7ae4 F-01); aiohttp 3.9 with a newer
    yarl answers 500 on sub-application routes (F-02); plugin ids shell and
    events are not reserved; the watched state folder is resolved only at
    start; engine-mcp _STATE_REL is unused.

resolution:
  approach: "To be defined in change-1577d969."
  change_ref: "change-1577d969"

traceability:
  design_refs: ["design-7d400678 v1.3", "requirements-7d400678 v1.0"]
  change_refs: ["change-1577d969"]

notes: "Operator decisions 2026-12-03: engine status from run.json with Overwatch's rules in engine_control.py; title from the earliest document's title field, else the file name; details panel with stages and documents only."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Status resolved: change-1577d969 implemented and merged (de7a797); defect found in the browser check tracked as issue-b572aa29; verification audit open"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status closed: change-1577d969 verified (audit-1577d969-verification-2026-12-03). Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
