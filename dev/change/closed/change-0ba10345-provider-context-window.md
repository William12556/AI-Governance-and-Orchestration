Created: 2026 December 16

```yaml
change_info:
  id: "change-0ba10345"
  title: "Provider value first in the context-window chain, live window for the Mistral API, consecutive operator messages merged in the chat request"
  date: "2026-12-16"
  status: "verified"  # operator approval 2026-12-16; merged 3af5885; verified (audit-0ba10345) with remediation change-8e6618ed; live check 2026-12-17
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-0ba10345"
    issue_iteration: 1
    prompt_ref: "prompt-0ba10345"

source:
  type: "issue"
  reference: "issue-0ba10345"
  description: "Live check findings LC3-01 and LC3-02; model connections review R3 and R5; operator decisions 2026-12-16 (option A; providers authoritative)."

scope:
  summary: >
    The engine and the web GUI resolve a model's context window in one
    order: the provider's live value, then the per-model configuration
    entry, then the global configuration value, then a conservative
    default of 32,768 tokens in both (FR-01, FR-03; operator decision
    2026-12-16). Kind openai_compatible gains a live value
    from GET <base_url>/models/<model> (FR-02). The chat request merges
    consecutive operator messages (FR-04). Designs and operator
    documentation state the new order (FR-05, FR-06).
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "orchestrator", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/engine/, tests/webui/", change_type: "modify" }
    - { name: "documentation", file_path: "ai/engine/config.template.yaml, ai/engine/README.md, ai/engine/doc/guide-engine-operations.md, docs/guide-getting-started.md, docs/guide-orchestration.md, ai/profiles/mistral_api.md, ai/profiles/mlx_devstral_magistral_heterogeneous.md", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-14e05e35", sections: ["4.1", "4.2", "4.3"] }
    - { design_ref: "design-7d400678", sections: ["8.2"] }
  out_of_scope:
    - "oMLX model_context_length (unvalidated RoPE ceiling; not used)"
    - "A live window for kind anthropic"
    - "Timeouts and provider state display (review R2), the Model tab (M6), R-06, and a context window set manually in the GUI (operator request 2026-12-16); change D"
    - "Downstream ai/config.yaml values (operator: solax-modbus context.context_window)"

rational:
  problem_statement: "See issue-0ba10345."
  proposed_solution: "Requirements FR-01 to FR-06 below; design-14e05e35 v1.35; design-7d400678 v1.14."
  requirements:
    - id: "FR-01"
      finding: "review R5; operator decision 2026-12-16"
      text: >
        orchestrator.resolve_context_window uses, in order: tier 1 the role
        provider's live value (live_query) when it returns a positive
        integer; tier 2 context.model_context_windows[model]; tier 3
        context.context_window when not null; tier 4 the conservative
        default DEFAULT_CONTEXT_WINDOW = 32768, one constant in
        ai/core/src/providers.py, with a WARNING naming the tiers tried
        (operator decision 2026-12-16: a conservative fallback when no value
        is found; replaces None, so budget tracking is always on). The log
        line names the tier and, for tier 1, the provider kind. Without a
        live_query argument the legacy omlx.base_url query is tier 1.
        oMLX's model_context_length is never used.
    - id: "FR-02"
      finding: "review R5"
      text: >
        OpenAICompatProvider.live_context_window for kind openai_compatible
        returns max_context_length of GET <base_url>/models/<model> (model
        URL-quoted) when it is a positive integer, else None. The request
        carries 'Authorization: Bearer <key>' when the provider has a key,
        is bounded at 10 s and never raises; failures are logged at WARNING
        with the text passed through redact(). Kind omlx keeps
        query_omlx_context_window (settings.max_context_window only).
    - id: "FR-03"
      finding: "LC3-02; review R3, R5"
      text: >
        The web GUI resolves the window of a session's model in the FR-01
        order, with 32,768 as the last value: the provider's live value for
        any provider kind (through the provider instance's
        live_context_window), then context.model_context_windows, then
        context.context_window, then DEFAULT_CONTEXT_WINDOW (the GUI's
        DEFAULT_WINDOW takes the shared constant). window_source is 'oMLX'
        for a live value of kind omlx, 'provider' for another kind,
        'ai/config.yaml' for either configuration value, 'default'
        otherwise. The 60 s window cache stays.
    - id: "FR-04"
      finding: "LC3-01"
      text: >
        context.build merges consecutive user-role messages of the request
        into one, their contents joined by a blank line, after the decision
        prefixes are placed; the session file is unchanged. The estimate is
        computed on the merged request.
    - id: "FR-05"
      finding: "design"
      text: "design-14e05e35 v1.35 and design-7d400678 v1.14 as given in prompt-0ba10345 deliverable.design_text."
    - id: "FR-06"
      finding: "documentation"
      text: >
        The listed documents state the FR-01 order where they state the
        current order, and that oMLX's value is settings.max_context_window
        set in oMLX; the Mistral API profile states the live
        max_context_length. Each changed document gets a Version History
        row. No other text changes.
  alternatives_considered:
    - "oMLX model_context_length as a live fallback: rejected; an unvalidated RoPE ceiling (393,216 for Devstral Small 2)"
    - "Keep configuration first and fix only LC3-01: rejected; operator decision 2026-12-16"
    - "One shared oMLX admin client for the GUI and the providers: deferred; not needed for these requirements"
  benefits:
    - "One window rule in the engine and the GUI; a provider change is reflected without a configuration edit; sessions with failed replies continue on oMLX"
  risks:
    - "With the 32,768 default, a run on a model whose window is found nowhere reaches the budget abort (95 %) at about 31,000 tokens; the operator sets the window in oMLX or ai/config.yaml (accepted: conservative by operator decision 2026-12-16)"
    - "A configured global window no longer forces a smaller window when the provider reports one; the operator limits a local model in oMLX instead"
    - "The Mistral Models API documents a default max_context_length of 32,768; a returned default would understate the window (checked live)"
    - "LC3-02 for a model without an oMLX setting still shows the configured value or the default until the operator sets max_context_window in oMLX"

technical_details:
  current_behavior: "See issue-0ba10345 behavior.actual."
  proposed_behavior: "FR-01 to FR-06 above; precisions in prompt-0ba10345."
  implementation_approach: "Claude Code cloud session per prompt-0ba10345 on a session branch; planner review; operator fast-forward merge; verification audit (P02.10.1); operator live check in solax-modbus (engine run start lines, Model tab windows for Devstral 6Bit and 8Bit and the Mistral model, a session after a failed reply)."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-02 live window for openai_compatible", functions_affected: ["OpenAICompatProvider.live_context_window"] }
    - { component: "orchestrator", file: "ai/engine/src/orchestrator.py", change_summary: "FR-01 tier order", functions_affected: ["resolve_context_window"] }
    - { component: "chat context", file: "ai/webui/src/chat/context.py", change_summary: "FR-03 order and sources; FR-04 merge", functions_affected: ["context_window", "context_window_source", "build"] }
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-03 live value through the provider instance", functions_affected: ["window", "model_info"] }
  interface_changes:
    - "context.context_window_source and context.context_window: the live value is given by a callable without the base_url argument (prompt-0ba10345)"
    - "ChatService.window_query(model, provider_name) -> int | None"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests of the chain, the Mistral live query (stubbed HTTP) and the merge; existing ordering assertions changed as the prompt permits; mutations (not committed)."
  test_cases:
    - "See prompt-0ba10345 testing.unit_tests E1 to E8"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; operator live check"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; designs; providers (FR-02); orchestrator (FR-01); GUI (FR-03, FR-04); documentation (FR-06); tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "After propagation to solax-modbus the operator sets context.context_window to null there, and sets max_context_window in oMLX for each local model in use."

traceability:
  related_changes: ["change-86c958dd"]
  related_issues: ["issue-0ba10345"]

notes: "Option A of report-7d400678-model-connections-review §4.0 (operator decision 2026-12-16); change D (M6) follows."

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Operator decisions 2026-12-16: conservative default of 32,768 tokens as the last tier in the engine and the GUI (FR-01, FR-03); oMLX model_context_length not used; a context window set manually in the GUI goes to change D. Status approved (operator, 2026-12-16)"]
  - version: "1.2"
    date: "2026-12-17"
    changes: ["Status verified: audit-0ba10345-verification-2026-12-16; its F-01 to F-04 remediated by change-8e6618ed (audit-8e6618ed); F-05, O-04, O-06 to dev/task.md; operator live check passed (report-7d400678-live-check-changes-e-d; L1 to L3 replaced as stated there; LC4-02 to dev/task.md). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
