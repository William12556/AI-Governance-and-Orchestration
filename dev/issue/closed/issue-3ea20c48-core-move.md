Created: 2026 December 3

```yaml
issue_info:
  id: "issue-3ea20c48"
  title: "Code needed by the engine and the web GUI sits in ai/engine/src/"
  date: "2026-12-03"
  status: "closed"  # change-3ea20c48 verified 2026-12-03
  severity: "low"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-3ea20c48"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    The web GUI (requirements-7d400678 NFR-07, DEP-06; design-7d400678
    §13.0 v1.1) uses the provider, MCP client, manifest and stage code of
    the engine. ai/core/ is reserved for code shared between components
    and holds none yet (ai/core/README.md). dev/task.md row 7d400678, work
    item 1a.

affected_scope:
  components:
    - { name: "shared modules", file_path: "ai/engine/src/providers.py, mcp_client.py, manifest.py, stages.py, parser.py, scope.py" }
    - { name: "engine importers", file_path: "ai/engine/src/orchestrator.py, ai/engine/src/approve.py" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py" }
    - { name: "tests", file_path: "tests/engine/" }
  designs:
    - { design_ref: "design-7d400678 §13.0 (v1.1)" }
  version: "main d5fdc40; governance 12.15"

behavior:
  expected: >
    The six modules live in ai/core/src/, unchanged, and the engine,
    engine-mcp and the tests use them from there. ai/core/ imports no other
    component.
  actual: >
    The modules live in ai/engine/src/; the web GUI would have to import
    from the engine.
  impact: "Work item 1b (web GUI server) cannot start without importing engine code."
  workaround: "None needed before 1b."

analysis:
  root_cause: >
    The code was written for the engine alone. providers.py imports
    parser.py and mcp_client.py imports scope.py, so both move with them
    (design-7d400678 §13.0 v1.1).
  technical_notes: >
    Entry scripts find sibling modules by inserting their own directory in
    sys.path (orchestrator.py :61, approve.py :27, stages.py :524);
    tests/engine/conftest.py and test_runtime_hygiene.py insert
    ai/engine/src. engine-mcp runs a project's ai/engine/src/stages.py
    (server.py :38) in projects that may not yet be propagated.

resolution:
  approach: "To be defined in change-3ea20c48."
  change_ref: "change-3ea20c48"

traceability:
  design_refs: ["design-7d400678 §13.0", "requirements-7d400678 NFR-07, DEP-06"]
  change_refs: ["change-3ea20c48"]

notes: "Abbreviated triple (operator decision 2026-11-30: work item 1a is mechanical, no behaviour change). Scope decisions 2026-12-03: move only; engine-mcp falls back to the old stages.py path."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Status resolved: change-3ea20c48 implemented and merged (c55dcf3, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status closed: change-3ea20c48 verified (audit-3ea20c48-verification-2026-12-03). Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
