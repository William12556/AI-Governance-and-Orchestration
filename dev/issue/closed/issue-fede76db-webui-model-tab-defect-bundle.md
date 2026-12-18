Created: 2026 December 17

```yaml
issue_info:
  id: "issue-fede76db"
  title: "Web GUI defect bundle: stale Model tab, Load while oMLX is unreachable, config writer edge cases, base_url credentials in DEBUG logs, test gaps"
  date: "2026-12-17"
  status: "closed"
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-fede76db"
    change_iteration: 1

source:
  origin: "test_result"  # live checks and verification audits
  test_ref: "dev/reports/report-7d400678-live-check-changes-e-d.md §4.0, §5.0; dev/reports/report-7d400678-live-check-lc4-02.md §4.0; dev/audit/closed/audit-b5ecda1f-verification-2026-12-17.md §7.4, §7.5; dev/audit/closed/audit-8e6618ed-verification-2026-12-16.md O-01; dev/audit/closed/audit-0ba10345-verification-2026-12-16.md F-05; dev/audit/closed/audit-c618f79d-verification-2026-12-17.md F-01, O-02"
  description: >
    Deferred low and info items from the live checks of 2026-12-17 and the
    verification audits of change-0ba10345, change-8e6618ed,
    change-b5ecda1f and change-c618f79d, bundled into one change by
    operator decision 2026-12-17 (R-07 session delete is a separate change).

affected_scope:
  components:
    - { name: "chat settings drawer", file_path: "ai/webui/static/chat-settings.js" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js" }
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py" }
    - { name: "atomic write", file_path: "ai/core/src/atomic.py" }
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "tests", file_path: "tests/webui/, tests/engine/, tests/core/" }
  designs:
    - { design_ref: "design-7d400678 v1.17 §7.11, §8.1" }
  version: "main after governance 12.18 (2026-12-17)"

reproduction:
  steps:
    - "LC4-01: start an engine run with the Model tab open, then reset: the tab keeps the running state until the drawer is reopened."
    - "O-LC5-1: send a message on an unloaded oMLX model with the Model tab open: the load state and context use stay as before the reply."
    - "O-LC4-2: quit oMLX, Refresh in the Worker section: the load state is unknown and Load stays enabled."
    - "audit-b5ecda1f F-01: ai/config.yaml with a quoted \"webui\": key holding only planner:, or a byte order mark before webui:; Use as default for new sessions: a second webui: block is written. With a quoted \"roles\": the refusal says 'roles cannot be resolved from the legacy omlx: block'."
    - "audit-b5ecda1f F-02: an editor save that lands while write_atomic runs (after the re-read) is overwritten without a refusal."
    - "audit-8e6618ed O-01: a base_url with userinfo or a query token: the DEBUG line 'querying Models API: <url>' (and 'querying oMLX admin API: <url>') holds the credentials."
    - "Test gaps: audit-b5ecda1f A1, A2, A11; audit-0ba10345 C1 to C5, C8; audit-c618f79d B3, B10 and O-02 survive the suite."
  frequency: "always under the stated conditions"

behavior:
  expected: "The Model tab follows engine and reply events; Load is offered only when it can work; the writer never writes a duplicate top-level key and refuses an edit saved during its write; no credential of a base_url reaches a log; the named mutations fail the suite."
  actual: "See reproduction.steps."
  impact: "Misleading GUI state; a duplicate key in ai/config.yaml in unusual layouts; a silently lost hand edit in a millisecond window; credentials in a DEBUG run log; regressions in the named code would pass the suite."
  workaround: "Reopen the drawer; edit ai/config.yaml with the GUI stopped; no credentials in base_url."

analysis:
  root_cause: >
    The Model tab re-renders only on state area config. The load controls
    ignore state unknown. config_writer finds top-level keys by an unquoted
    column-0 match and appends a parent when none is found, without checking
    the parsed configuration; its re-read precedes write_atomic, which has no
    hook before os.replace. The DEBUG lines log the URL as built. The tests
    named in the audits were never written.
  related_issues:
    - { issue_ref: "issue-b5ecda1f", relationship: "related" }
    - { issue_ref: "issue-0ba10345", relationship: "related" }
    - { issue_ref: "issue-c618f79d", relationship: "related" }

resolution:
  approach: "Requirements FR-01 to FR-07 in change-fede76db."
  change_ref: "change-fede76db"

traceability:
  design_refs: ["design-7d400678 v1.17"]
  change_refs: ["change-fede76db", "change-b5ecda1f", "change-0ba10345", "change-8e6618ed", "change-c618f79d"]
  test_refs: ["audit-b5ecda1f-verification-2026-12-17", "audit-0ba10345-verification-2026-12-16", "audit-8e6618ed-verification-2026-12-16", "audit-c618f79d-verification-2026-12-17"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-fede76db verified (audit-fede76db; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
