Created: 2026 December 7

```yaml
issue_info:
  id: "issue-fba779c0"
  title: "Web GUI work item 2b2b: chat messages cannot be edited, deleted, copied or regenerated; a rebuilt index loses session settings"
  date: "2026-12-07"
  status: "closed"  # change-fba779c0 verified 2026-12-07 (audit-fba779c0)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-fba779c0"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Work item 2b2b of the web GUI (operator decision 2026-12-07: 2b2 split
    into 2b2a and 2b2b). requirements-7d400678 FR-03-06: operator messages
    can be edited and deleted; planner messages can be copied, regenerated
    and deleted; editing a message removes it and the messages after it and
    returns its text to the input. Session files are append-only (NFR-05),
    so removal is recorded as an event (design v1.7, approved by the
    operator 2026-12-07). The same approval adds a settings event, so a
    rebuilt index keeps Custom Parameters, the tool round limit, profile
    changes and new-session titles (report-b6ea5352 §6.0 item 1;
    audit-b6ea5352 O-04).

affected_scope:
  components:
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py" }
    - { name: "runner and context", file_path: "ai/webui/src/chat/runner.py, context.py" }
    - { name: "routes", file_path: "ai/webui/src/server.py" }
    - { name: "front end", file_path: "ai/webui/static/chat.js, app.css" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.6 §8.2, §9.1, §14.0 (v1.7 with this work item)" }
  version: "main 49d0e78; governance 12.17"

behavior:
  expected: "Each message offers its actions (operator: edit, delete; planner: copy, regenerate for the last reply, delete). Removed messages leave the view, the count and later requests, while the session file stays append-only. Session settings survive an index rebuild."
  actual: "Messages have no actions; a rebuilt index loses custom, max_rounds, profile changes and new-session titles."
  impact: "A wrong or unwanted exchange stays in every later request; a lost index silently resets settings."
  workaround: "Start a new session."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan); settings live only in index.json."
  technical_notes: "Messages carry no id today. SessionStore.read_events skips unreadable lines but keeps line numbers, which are stable in an append-only file and can serve as ids of earlier events."

resolution:
  approach: "To be defined in change-fba779c0."
  change_ref: "change-fba779c0"

traceability:
  design_refs: ["design-7d400678 v1.7", "requirements-7d400678 v1.0 FR-03-06, NFR-05"]
  change_refs: ["change-fba779c0", "change-b6ea5352"]

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-fba779c0 implemented and merged (6cedea8) and verified (audit-fba779c0-verification-2026-12-07). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
