Created: 2026 December 16

```yaml
issue_info:
  id: "issue-0ba10345"
  title: "Context window taken from configuration before the provider; no live window for the Mistral API; consecutive operator messages refused by oMLX chat templates"
  date: "2026-12-16"
  status: "closed"  # change-0ba10345 and remediation change-8e6618ed verified; live check 2026-12-17
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-0ba10345"
    change_iteration: 1

source:
  origin: "user_report"  # live check of web GUI increment 3 and the model connections review
  test_ref: "dev/reports/report-7d400678-live-check-increment-3.md §5.0 LC3-01, LC3-02; dev/reports/report-7d400678-model-connections-review.md §3.3 to §3.5"
  description: >
    Live check 2026-12-15/16: the GUI showed a 32,768-token window for an
    oMLX model (LC3-02), and oMLX refused a session with two operator
    messages in a row ('roles must alternate', LC3-01). The model
    connections review (2026-12-16) found that the engine and the GUI take
    the window from ai/config.yaml before the provider, and that no live
    window is read for kind openai_compatible. Operator decision
    2026-12-16: the providers are authoritative for the context window.

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "orchestrator", file_path: "ai/engine/src/orchestrator.py" }
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "configuration template and guides", file_path: "ai/engine/config.template.yaml, ai/engine/README.md, ai/engine/doc/guide-engine-operations.md, docs/guide-getting-started.md, docs/guide-orchestration.md, ai/profiles/mistral_api.md, ai/profiles/mlx_devstral_magistral_heterogeneous.md" }
  designs:
    - { design_ref: "design-14e05e35 v1.34 §4.1, §4.2, §4.3" }
    - { design_ref: "design-7d400678 v1.13 §8.2" }
  version: "main after the closure of web GUI increment 3 (2026-12-16)"

reproduction:
  prerequisites: "solax-modbus with the web GUI and oMLX; an oMLX model without its own oMLX settings; for LC3-01 a session whose last two events are operator messages."
  steps:
    - "LC3-02: choose mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-6Bit in the chat picker without a context.model_context_windows entry; the Model tab shows 32,768 tokens (default)."
    - "oMLX admin API 2026-12-16: the 6Bit model has settings.max_context_window null; the 8Bit model has 262,144 (set in oMLX)."
    - "Configuration first: with context.context_window or a model_context_windows entry set, the engine and the GUI use it even when the provider reports another value."
    - "Mistral API: a role or session on kind openai_compatible without a configuration entry has no window in the engine (budget tracking off) and 32,768 in the GUI, although GET /v1/models/{model_id} returns max_context_length."
    - "LC3-01: send a message whose reply fails, then another message; oMLX refuses the request because two user messages follow each other."
  frequency: "Always under the stated conditions"

behavior:
  expected: >
    The context window of a model is the provider's value when the
    provider gives one (oMLX settings.max_context_window, set by the
    operator in oMLX; the Mistral API's max_context_length); configuration
    is the fallback. A session with consecutive operator messages can be
    continued.
  actual: "See reproduction.steps."
  impact: "Summarising and budget limits based on a wrong window; a stale configured value after a model change; a chat session that cannot be continued without a new session."
  workaround: "Set the window in ai/config.yaml for each model; start a new session after failed replies."

analysis:
  root_cause: >
    (Window) orchestrator.resolve_context_window and
    context.context_window_source read configuration before the live
    query (change-86c958dd ordering); OpenAICompatProvider.live_context_window
    returns None for kind openai_compatible; the GUI calls the oMLX query
    only for kind omlx. (LC3-02) The 6Bit model has no oMLX setting and no
    configuration entry, so the default applies. (LC3-01) context.build
    sends one user message per operator message event; a failed reply
    leaves no assistant message between two of them.
  technical_notes: >
    oMLX also returns model_context_length (393,216 for Devstral Small 2),
    an unvalidated RoPE-scaling ceiling (guide-engine-operations §6.5); it
    is not used. The Mistral Models API documents max_context_length with a
    default of 32,768, so a returned value is checked live against the
    model card.

resolution:
  approach: "Requirements FR-01 to FR-06 in change-0ba10345; design-14e05e35 v1.35; design-7d400678 v1.14."
  change_ref: "change-0ba10345"

traceability:
  design_refs: ["design-14e05e35 v1.34", "design-7d400678 v1.13"]
  change_refs: ["change-0ba10345", "change-86c958dd"]
  test_refs: ["report-7d400678-live-check-increment-3", "report-7d400678-model-connections-review"]

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status closed: change-0ba10345 merged (3af5885) and verified (audit-0ba10345-verification-2026-12-16), remediated by change-8e6618ed (f8074d1, audit-8e6618ed-verification-2026-12-16); operator live check passed (report-7d400678-live-check-changes-e-d; LC4-02 to dev/task.md). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
