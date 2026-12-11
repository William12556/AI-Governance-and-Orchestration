Created: 2026 December 7

```yaml
issue_info:
  id: "issue-b6ea5352"
  title: "Web GUI work item 2b2a: no chat settings drawer, project profiles or model load and unload"
  date: "2026-12-07"
  status: "closed"  # change-b6ea5352 verified 2026-12-07 (audit-b6ea5352)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-b6ea5352"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Work item 2b2 of the web GUI (design-7d400678 v1.6 §14.0), split by
    operator decision 2026-12-07 into 2b2a (this issue) and 2b2b (message
    edit, delete, copy and regenerate). 2b2a adds the chat settings drawer
    with the Profile, Model and Chat tabs (requirements-7d400678 FR-03-07 to
    FR-03-10, FR-03-12), project profiles in ai/chat/profiles.yaml, Custom
    Parameters and tool rounds per session, and oMLX model load and unload.
    It also takes the points of the operator's 2b1 live check (dev/task.md
    row 7d400678): a control to open a work item's planner session, distinct
    titles for new sessions, the reserved plugin id chat, tokens/s only when
    meaningful, and a context estimate that counts the tool schemas. The
    composer's reasoning level (FR-03-05) is deferred to the task register
    (operator decision 2026-12-07: no provider in use offers a separate
    reasoning control).

affected_scope:
  components:
    - { name: "chat services", file_path: "ai/webui/src/chat/" }
    - { name: "server routes", file_path: "ai/webui/src/server.py" }
    - { name: "plugin loader", file_path: "ai/webui/src/plugins.py" }
    - { name: "front end", file_path: "ai/webui/static/, ai/webui/src/plugins/items/screen.js" }
  designs:
    - { design_ref: "design-7d400678 v1.6 §5.2, §8.1, §8.2, §8.3, §9.1, §14.0" }
  version: "main 7020df5; governance 12.17"

behavior:
  expected: >
    The operator opens a settings drawer in the chat region: manages project
    profiles and the session's Custom Parameters, sees the model's provider,
    endpoint, key source, context window and engine role, loads and unloads
    oMLX models, and sees the planner's tools and sets the session's tool
    round limit. A work item's planner session opens from Work items.
  actual: "Only System Default and the planner profile exist and cannot be changed; the tool round limit is fixed at 8; models are loaded in the oMLX admin pages; a work item's session cannot be opened from the GUI."
  impact: "Planner sessions cannot be tuned per project or per session; model memory is managed outside the GUI."
  workaround: "oMLX admin pages; editing ai/chat/profiles.yaml by hand is not read in 2b1."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    oMLX admin API (local source 1b3c4f7f, omlx/admin/routes.py): GET
    /admin/api/models returns models[{id, loaded, is_loading, settings}];
    POST /admin/api/models/{model_id}/load and /unload, both accepting the
    main API key as a Bearer token (unload: 400 not loaded, 409 still
    loading, 202 queued while requests are active; load: 409 already
    loading, 500 on failure). The engine's run record (ai/state/run.json)
    holds no model names, so 'a running engine uses the model' is decided
    from the role bindings of ai/config.yaml.

resolution:
  approach: "To be defined in change-b6ea5352."
  change_ref: "change-b6ea5352"

traceability:
  design_refs: ["design-7d400678 v1.6", "requirements-7d400678 v1.0 FR-03-05 to FR-03-12, FR-13-03, CON-08, CON-09, NFR-02, NFR-05"]
  change_refs: ["change-b6ea5352"]

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-11"
    changes: ["Status closed: change-b6ea5352 implemented and merged (8b527ee) and verified (audit-b6ea5352-verification-2026-12-07). Approver: operator, 2026-12-10"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
