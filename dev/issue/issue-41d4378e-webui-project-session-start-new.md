Created: 2026 December 29

```yaml
issue_info:
  id: "issue-41d4378e"
  title: "The Project session of the web GUI cannot be cleared or started new"
  date: "2026-12-29"
  status: "open"
  severity: "low"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-41d4378e"
    change_iteration: 1

source:
  origin: "requirement_change"  # operator request 2026-12-29, in use on solax-modbus
  test_ref: ""
  description: >
    Operator request 2026-12-29: the Project session cannot be deleted; the
    operator wants to clear it and start new. Observed in the web GUI of
    solax-modbus, whose Project session holds 30 messages of the RC1 live
    check. Operator decision 2026-12-29, option A: the conversation moves to
    the archived sessions and an empty Project session opens.

affected_scope:
  components:
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "server routes", file_path: "ai/webui/src/server.py" }
    - { name: "activity texts", file_path: "ai/webui/src/services/activity.py" }
    - { name: "help catalogue", file_path: "ai/webui/src/help-catalogue.yaml" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js" }
    - { name: "web GUI guide", file_path: "ai/webui/doc/guide-webui.md" }
    - { name: "tests", file_path: "tests/webui/" }
  designs:
    - { design_ref: "design-7d400678 v1.33 §5.2, §7.3, §8.0, §9.1" }
  version: "main f1fded1"

reproduction:
  prerequisites: "A project whose Project session holds messages."
  steps:
    - "Open the web GUI and select the Project session: its header shows no Archive and no Delete permanently."
    - "POST /api/chat/sessions/project/archive {archived: true}: 409 'The Project session cannot be archived or deleted'."
  frequency: "always"

behavior:
  expected: "The operator can start the Project session new, without losing the earlier conversation unless it is deleted on purpose."
  actual: >
    The Project session grows without end. Single messages can be deleted
    one reply group at a time; the project summary cards cannot be deleted.
  impact: >
    Old content stays in the context of every new project-wide question and
    uses the context window. A new session is no full replacement: the
    project summary, Help questions, Task register questions, and the
    disposition and audit questions of the Audits screen always go to the
    Project session.
  workaround: >
    Stop the GUI, move ai/chat/sessions/project.jsonl and index.json away,
    and start the GUI. The index is rebuilt from the other session files;
    work item sessions show their UUID as title until they are opened.

analysis:
  root_cause: >
    By design (change-d94195f2, FR-03): archive and permanent delete are
    refused for the Project session, because screens address it by its fixed
    id 'project'. No other way to empty it was designed.
  technical_notes: >
    The code already handles a missing Project session: list_sessions() and
    entry() of chat/runner.py give a placeholder with the default model and
    profile, and the first message or summary creates the session. The kind
    of a session is derived from its id, which is its file name, so the
    earlier conversation needs another id to be an ordinary session.
    design-7d400678 §7.3 and §9.1 exclude renaming a session file.
  related_issues:
    - { issue_ref: "issue-d94195f2", relationship: "related" }

resolution:
  approach: "Requirements FR-01 to FR-05 in change-41d4378e."
  change_ref: "change-41d4378e"

traceability:
  design_refs: ["design-7d400678 v1.33"]
  change_refs: ["change-41d4378e"]
  test_refs: []

version_history:
  - version: "1.0"
    date: "2026-12-29"
    changes: ["Initial issue"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
