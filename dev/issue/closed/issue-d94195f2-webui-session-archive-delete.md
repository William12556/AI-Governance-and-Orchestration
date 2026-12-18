Created: 2026 December 17

```yaml
issue_info:
  id: "issue-d94195f2"
  title: "Chat sessions cannot be archived or deleted in the web GUI"
  date: "2026-12-17"
  status: "closed"
  severity: "medium"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-d94195f2"
    change_iteration: 1

source:
  origin: "requirement_change"  # operator request R-07, live check 2026-12-17
  test_ref: "dev/reports/report-7d400678-live-check-changes-e-d.md §5.0 O-LC4-3; dev/task.md operator requests R-07"
  description: >
    The GUI can delete single messages but not a session, so empty and test
    sessions stay in the Sessions list. Operator request R-07 (important)
    and operator decisions 2026-12-17: archive by default (hidden from the
    list, file kept, restorable) and a permanent delete for archived
    sessions, which deletes the session file (a stated exception to NFR-05);
    a confirm dialog naming the session; refused while a proposal is pending
    or a review is open; not for the Project session or a session linked to
    an open work item; controls in the conversation header.

affected_scope:
  components:
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "server routes", file_path: "ai/webui/src/server.py" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js" }
    - { name: "tests", file_path: "tests/webui/" }
  designs:
    - { design_ref: "design-7d400678 v1.18 §8.0, §9.1" }
  version: "main after the merge of change-fede76db"

reproduction:
  steps:
    - "Create a new session and send nothing, or use a session for a test; there is no control to remove it from the Sessions list."
  frequency: "always"

behavior:
  expected: "An operator can archive a session (and restore it) and delete an archived session for good, with the refusals decided on 2026-12-17."
  actual: "Sessions accumulate in the list; the only way to remove one is to delete its file by hand with the GUI stopped."
  impact: "A cluttered Sessions list; test sessions mixed with work sessions."
  workaround: "Delete ai/chat/sessions/<id>.jsonl by hand with the GUI stopped (the index is rebuilt)."

analysis:
  root_cause: "Not designed: design-7d400678 §9.1 defines sessions as append-only files that are never rewritten, truncated or renamed (NFR-05), with no archive state."

resolution:
  approach: "Requirements FR-01 to FR-06 in change-d94195f2."
  change_ref: "change-d94195f2"

traceability:
  design_refs: ["design-7d400678 v1.18"]
  change_refs: ["change-d94195f2"]
  test_refs: ["report-7d400678-live-check-changes-e-d"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-d94195f2 verified (audit-d94195f2; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
