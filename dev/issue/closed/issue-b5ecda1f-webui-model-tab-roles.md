Created: 2026 December 16

```yaml
issue_info:
  id: "issue-b5ecda1f"
  title: "Model tab manages only the chat session's model: engine roles, the planner default and context windows cannot be set in the GUI; provider state not shown; model names cut in the picker"
  date: "2026-12-16"
  status: "closed"  # change-b5ecda1f verified (audit-b5ecda1f); live check 2026-12-17
  severity: "medium"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-b5ecda1f"
    change_iteration: 1

source:
  origin: "user_report"  # live checks of increments 2 and 3; model connections review
  test_ref: "dev/reports/report-7d400678-live-check-increment-2.md §5.1 M6, §5.2 L-15; dev/reports/report-7d400678-model-connections-review.md §3.1, §3.2, §3.6, §5.0; dev/task.md R-06"
  description: >
    M6 (live check 2026-12-09/10): model selection is unclear; the chat
    picker decides which model the Model tab shows and manages; engine
    roles are visible only as a label. L-15: the Model tab does not follow
    the chat picker reliably. R-06 (2026-12-16): model names are cut in the
    chat picker. The model connections review (2026-12-16) found three
    model settings in three places (R1), provider failures shown only after
    long waits (R2), and load and unload limited to the chat's model (R6).
    Operator decisions 2026-12-16: Model tab with Planner, Worker and
    Reviewer sections in the chat drawer; the GUI writes the engine roles,
    webui.planner (button) and per-model context windows to ai/config.yaml;
    a legacy project gets a roles: block; role changes refused during an
    engine run; a provider state line only.

affected_scope:
  components:
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py (new)" }
    - { name: "chat service and routes", file_path: "ai/webui/src/chat/runner.py, ai/webui/src/chat/binding.py, ai/webui/src/server.py" }
    - { name: "settings drawer", file_path: "ai/webui/static/chat-settings.js" }
    - { name: "chat front end and styles", file_path: "ai/webui/static/chat.js, ai/webui/static/app.css" }
  designs:
    - { design_ref: "design-7d400678 v1.14 §7.11, §8.1, §16.0 DP-02" }
  version: "main after the merge of change-0ba10345"

reproduction:
  prerequisites: "solax-modbus with the web GUI."
  steps:
    - "Open the chat drawer's Model tab: it shows the chat session's model only; the Worker and Reviewer cannot be changed or loaded there."
    - "Change the chat picker: the Model tab follows it, sometimes late (L-15)."
    - "A new session starts with webui.planner; it can only be changed in ai/config.yaml."
    - "A model's context window can only be set in ai/config.yaml."
    - "A provider that does not answer is visible only when a request fails after up to 300 s."
    - "The chat picker cuts mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-6Bit and -8Bit to the same visible text."
  frequency: "Always"

behavior:
  expected: >
    The Model tab shows and manages the planner (this session), the worker
    and the reviewer separately; role, default planner and context window
    changes are written to ai/config.yaml without losing its comments; the
    provider state is visible before use; full model names are readable.
  actual: "See reproduction.steps."
  impact: "Engine roles changed only by hand-editing ai/config.yaml; confusion about which model the tab manages; late failure reports."
  workaround: "Edit ai/config.yaml by hand; restart runs."

analysis:
  root_cause: >
    The Model tab (chat-settings.js modelTab) reads GET /api/chat/model for
    the chat picker's model; no route writes ai/config.yaml (design §7.11,
    DP-02, planned for increment 4); the model list records provider errors
    without a time and the drawer does not show them; the picker's width is
    not set for long ids.
  technical_notes: >
    ai/config.yaml carries operator comments; a full YAML dump would drop
    them. roles entries appear in flow form ({ provider: x, model: "y" })
    in the projects; the block form must be handled too.

resolution:
  approach: "Requirements FR-01 to FR-09 in change-b5ecda1f; design-7d400678 v1.15."
  change_ref: "change-b5ecda1f"

traceability:
  design_refs: ["design-7d400678 v1.14"]
  change_refs: ["change-b5ecda1f", "change-0ba10345"]
  test_refs: ["report-7d400678-live-check-increment-2", "report-7d400678-model-connections-review"]

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status closed: change-b5ecda1f merged (e4e784c), verified (audit-b5ecda1f-verification-2026-12-17; F-01 to F-03 and O-01 to dev/task.md) and passed the operator live check (report-7d400678-live-check-changes-e-d; LC4-01 to dev/task.md). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
