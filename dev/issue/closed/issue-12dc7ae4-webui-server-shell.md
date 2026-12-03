Created: 2026 December 3

```yaml
issue_info:
  id: "issue-12dc7ae4"
  title: "Web GUI work item 1b: no server, security, start command, plugin loader, live updates or page shell"
  date: "2026-12-03"
  status: "closed"  # change-12dc7ae4 verified 2026-12-03
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-12dc7ae4"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    The approved web GUI requirements (requirements-7d400678 v1.0) and
    design (design-7d400678 v1.2) need a GUI server and page shell before
    any screen can be built. dev/task.md row 7d400678, work item 1b
    (operator decisions 2026-12-03: increment 1 split into 1a, 1b, 1c).

affected_scope:
  components:
    - { name: "web GUI", file_path: "ai/webui/ (new start command, src/, static/)" }
    - { name: "shared code", file_path: "ai/core/src/paths.py (new)" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py (_state_dir_from_config)" }
    - { name: "configuration template", file_path: "ai/engine/config.template.yaml" }
  designs:
    - { design_ref: "design-7d400678 v1.2 §3.0, §4.0, §5.1, §5.3, §6.0, §9.2, §11.0, §13.0, §14.0" }
  version: "main 7ca7d7d; governance 12.15"

behavior:
  expected: >
    'ai/webui/start' starts a GUI server for the project on 127.0.0.1 that
    meets the security design, loads screen plugins, streams file-change
    events and serves a page shell with title bar, sidebar, both layouts
    and an empty chat region.
  actual: "ai/webui/ holds only Overwatch, a static HTML generator without a server."
  impact: "Work item 1c and later increments have no server or shell to build on."
  workaround: "Overwatch remains in use until increment 5."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan, design-7d400678 §14.0)."
  technical_notes: >
    Requirements covered: CON-02 to CON-04, FR-01-01 to FR-01-06, FR-01-09,
    FR-02, NFR-01, NFR-07 (state folder). FR-01-07 and FR-01-08 need
    screens and chat and follow in 1c and increment 2. The state folder
    rule (loop.state_dir, default ai/state) exists in engine-mcp
    (server.py _state_dir_from_config) and Overwatch.

resolution:
  approach: "To be defined in change-12dc7ae4."
  change_ref: "change-12dc7ae4"

traceability:
  design_refs: ["design-7d400678 v1.2", "requirements-7d400678 v1.0"]
  change_refs: ["change-12dc7ae4"]

notes: "Operator decisions 2026-12-03: increment 1 split into 1a, 1b, 1c; screens show only what their increment computes, without placeholders; paths.py in 1b used by engine-mcp."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Status resolved: change-12dc7ae4 implemented and merged (9e8a640, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status closed: change-12dc7ae4 verified (audit-12dc7ae4-verification-2026-12-03). Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
