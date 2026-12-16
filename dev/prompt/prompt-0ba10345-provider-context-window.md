Created: 2026 December 16

```yaml
prompt_info:
  id: "prompt-0ba10345"
  task_type: "code_generation"
  source_ref: "change-0ba10345"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-16"
  iteration: 1
  coupled_docs:
    change_ref: "change-0ba10345"
    change_iteration: 1

context:
  purpose: >
    Make the provider authoritative for a model's context window in the
    engine and the web GUI (operator decision 2026-12-16), give kind
    openai_compatible a live window from the Models API, and merge
    consecutive operator messages in the chat request so oMLX chat
    templates accept a session with failed replies (live check LC3-01).
    Record the designs first.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/reports/report-7d400678-model-connections-review.md §3.3 to
    §3.5; ai/core/src/providers.py (query_omlx_context_window,
    OpenAICompatProvider.__init__, live_context_window, redact,
    make_provider); ai/engine/src/orchestrator.py (resolve_context_window
    and its caller in main_async); ai/webui/src/chat/context.py
    (context_window, context_window_source, build, _paired);
    ai/webui/src/chat/runner.py (window, model_info, window_query,
    Providers.provider use in _omlx_key); ai/webui/src/chat/binding.py
    (Providers.provider); tests/engine/test_providers.py (lines about 115
    to 340), tests/engine/test_runtime_hygiene.py (about 137 to 170),
    tests/webui/test_webui_chat_services.py (test_t7_window_sources),
    tests/webui/test_webui_chat_settings.py (about 370 to 420) and the
    'svc.window_query = lambda m, u: ...' helpers in tests/webui/.
    Facts checked by the planner on 2026-12-16: the oMLX admin API answers
    without a key; settings.max_context_window is null for a model without
    oMLX settings and an integer when the operator set it; model_context_length
    (393,216 for Devstral Small 2) is an unvalidated RoPE ceiling and is not
    used; the Mistral Models API returns max_context_length for GET
    /v1/models/{model_id}; the GUI's window_source is shown verbatim in
    chat-settings.js.
  knowledge_references:
    - "dev/change/change-0ba10345-provider-context-window.md (rational.requirements FR-01 to FR-06 are normative)"
    - "dev/issue/issue-0ba10345-provider-context-window.md"
    - "dev/reports/report-7d400678-model-connections-review.md"
    - "dev/design/design-14e05e35-engine-generalisation.md §4.1 to §4.3"
    - "dev/design/design-7d400678-web-gui.md §8.2"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation; no test reaches a real endpoint."
    - "Files: only those in deliverable.files. In dev/design/ change only design-14e05e35 and design-7d400678, and only with deliverable.design_text. No governance, template, checker or README.md (repository root) change."
    - "Existing tests: an assertion may change only where FR-01 to FR-04 change the value it checks, keeping its intent: the tier-order assertions of resolve_context_window in tests/engine/test_providers.py and tests/engine/test_runtime_hygiene.py (configuration before live becomes live before configuration; global before per-model becomes per-model before global; an unresolved window 'is None' becomes 32768), test_live_context_window_only_for_omlx (openai_compatible now has a live query; stub it), test_t7_window_sources and the window_source assertions of tests/webui/test_webui_chat_settings.py. The helpers 'svc.window_query = lambda m, u: ...' must keep working unchanged (positional arguments). Name each changed assertion, its file and line and its reason in report §2.0. No other existing assertion changes."
    - "Security: no key in any log line, exception text, response or test output; redact() on every error text of FR-02; no new route; the GUI never sends a key to the browser (NFR-02)."
    - "NFR-05: session files append-only; FR-04 changes the request only."
    - "Docstrings and comments of new or changed code name change-0ba10345 and the FR id; each changed code file's header comment or module docstring names change-0ba10345."
    - "Documentation (FR-06): change only the sentences that state the context-window order or the live sources, plus one Version History row per document; keep each document's layout."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Addition (planner and operator decision 2026-12-16 on report-0ba10345 §5.0): tests/webui/test_webui_chat_actions.py:335 may expect the merged message 'q1\\n\\nq2', tests/webui/test_webui_documents_proposals.py:338 may expect the merged message 'one\\n\\nProposal p-00000006 rejected: Bad.' while still checking that the decision line appears once, and tests/webui/test_webui_chat_settings.py:455 changes to the new context_window form, with the optional fifth argument 'query' of context.context_window removed."

specification:
  description: "FR-01 to FR-06 as written in change-0ba10345 rational.requirements, with the precisions below, and FR-07 (designs). Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 orchestrator.resolve_context_window(model_name, config, live_query=...): tier 1 live_query(model_name) when live_query is not None and the result is a positive int (bool excluded); tier 2 context.model_context_windows[model_name]; tier 3 context.context_window when not None; tier 4 providers.DEFAULT_CONTEXT_WINDOW (new constant, 32768) with the WARNING line listing the tiers tried and naming the default (operator decision 2026-12-16; the return type stays int | None for compatibility, but the function no longer returns None). Where the engine handled an unknown window (budget tracking off, the context-budget.md note to set context.context_window), keep the code path but record in report §6.0 that it is no longer reached from main_async. Never use oMLX's model_context_length. INFO lines: 'context window: N (tier 1: live <source>)' where <source> is 'oMLX admin query' for the legacy path and kind omlx and 'provider Models API' otherwise (pass the kind from the caller or derive it from the bound provider; keep the signature compatible with the existing callers and tests), 'tier 2: config per-model entry for <model>', 'tier 3: config global context_window'. The legacy default (no live_query argument) keeps the omlx.base_url query, now as tier 1. Update the docstring."
      - "FR-02 providers.OpenAICompatProvider.live_context_window(model): kind omlx unchanged (query_omlx_context_window). Kind openai_compatible with a base_url: urllib GET '<base_url without trailing slash>/models/<urllib.parse.quote(model, safe=\"\")>' with 'Accept: application/json' and, when the client's api_key is a non-empty string, 'Authorization: Bearer <api_key>'; timeout 10 s; return int(max_context_length) when it is a positive int (bool excluded), else None; any exception: WARNING 'live context window query failed for <model>: <redact(text)>' and None. No other kind changes. A module-level helper (for example query_models_api_context_window(base_url, key, model)) is allowed so tests can stub it."
      - "FR-03 GUI: context.context_window_source(config, model, kind, live) where live is a zero-argument callable returning int | None, or None; order: live (source 'oMLX' when kind == 'omlx', else 'provider'), model_context_windows (source 'ai/config.yaml'), context.context_window when a positive int (source 'ai/config.yaml'), DEFAULT_WINDOW (source 'default'; DEFAULT_WINDOW = providers.DEFAULT_CONTEXT_WINDOW). context.context_window keeps returning the window only. ChatService.window_query becomes (model, provider_name) -> int | None; its default builds the provider through self.providers.provider(provider_name, config) and calls live_context_window(model); ConfigError and any other exception give None. ChatService.window and model_info call it through asyncio.to_thread (never on the event loop thread). Existing test helpers 'lambda m, u: ...' keep working positionally."
      - "FR-04 context.build: after the decision prefixes and _paired, and before the size reduction, adjacent messages with role 'user' in the history are merged into one message (contents joined with '\\n\\n'); a merged message counts as one operator message for last_user (the last operator message and everything after it are never summarised). The summary line of a merged message is the line of its first event. A role 'tool', 'assistant' or 'system' message between two user messages prevents the merge."
      - "FR-05 documentation: ai/engine/config.template.yaml (context block comments), ai/engine/README.md (config example comments and the resolver sentence), ai/engine/doc/guide-engine-operations.md (§3.0 context comments, the 'Context windows are resolved per role; API models need an entry' sentence, §6.5), docs/guide-getting-started.md (§5.1 comment), docs/guide-orchestration.md (context row), ai/profiles/mistral_api.md (the live window replaces 'no live context query exists for API models'; an entry is a fallback), ai/profiles/mlx_devstral_magistral_heterogeneous.md (the window is set in oMLX as max_context_window; a config entry is the fallback). Each with one Version History row naming change-0ba10345."
      - "FR-06 (design) Apply deliverable.design_text exactly, in a separate first commit 'docs(dev): design-14e05e35 v1.35 and design-7d400678 v1.14 (provider context window)'."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/, ai/engine/src/ and ai/webui/src/"]

design:
  architecture: "No new module. One tier order in resolve_context_window and context_window_source; a Models API query for kind openai_compatible; the GUI's live value through the provider instance; a merge step in context.build."
  components:
    - name: "Models API window query"
      type: "Python function or method (ai/core/src/providers.py)"
      purpose: "Live context window of an openai_compatible provider"
      interface:
        inputs: [{ name: "base_url, key, model", type: "str, str, str", description: "provider endpoint, bearer key (may be empty), model id" }]
        outputs: { type: "int | None", description: "max_context_length when a positive int" }
        raises: []
      logic: ["GET <base_url>/models/<quoted model>, 10 s", "read max_context_length", "any failure: redacted WARNING, None"]
    - name: "request merge"
      type: "Python step (ai/webui/src/chat/context.py build)"
      purpose: "No two user messages in a row in a chat request"
      interface:
        inputs: [{ name: "history", type: "list of (event, message)", description: "after prefixes and pairing" }]
        outputs: { type: "list of (event, message)", description: "adjacent user messages merged" }
        raises: []
      logic: ["join contents with a blank line", "keep the first event for the summary line"]
  dependencies:
    internal: ["providers", "orchestrator", "chat.context", "chat.runner", "chat.binding"]
    external: []

testing:
  unit_tests:
    - { scenario: "E1 (FR-01): resolve_context_window with live 1000, per-model 40960, global 8192 in each combination", expected: "live 1000 wins whenever positive; without live, per-model before global; none: 32768 (DEFAULT_CONTEXT_WINDOW); live 0, -1, True or non-int ignored" }
    - { scenario: "E2 (FR-01): log lines", expected: "INFO names tier 1 live, tier 2 per-model, tier 3 global; WARNING lists the tiers tried" }
    - { scenario: "E3 (FR-02): openai_compatible live query with the HTTP call stubbed (urlopen patched): 200 with max_context_length 262144; 200 without the field; field 0, '262144', true; 401; timeout; non-JSON", expected: "262144; None for every other case; the request URL is '<base>/models/<quoted>', carries the bearer key only when non-empty; no key in any log record (caplog) or exception" }
    - { scenario: "E4 (FR-02): kind omlx and anthropic", expected: "omlx calls query_omlx_context_window as before; anthropic unchanged" }
    - { scenario: "E5 (FR-03): context_window_source for kind omlx and openai_compatible with live, per-model, global and none", expected: "(live, 'oMLX'), (live, 'provider'), (entry, 'ai/config.yaml'), (global, 'ai/config.yaml'), (32768, 'default') in the FR-01 order" }
    - { scenario: "E6 (FR-03): GET /api/chat/model for a session on a stub provider of kind openai_compatible whose live_context_window returns 131072, and with window_query raising", expected: "window 131072, window_source 'provider'; raising: the configuration or default value, no 500" }
    - { scenario: "E7 (FR-04): build with events user, user (no reply between), assistant, user, user", expected: "request messages user (both contents joined by a blank line), assistant, user (joined); the session file's events unchanged; estimate of the merged request; a tool message between two user messages prevents a merge" }
    - { scenario: "E8: full suite", expected: "no failure beyond the baseline" }
  edge_cases:
    - "A model id containing '/' (oMLX and Mistral ids may): quoted with safe=''."
    - "A merged user message after summarisation: last_user refers to the merged message."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; E1 to E8 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own worktree: (Q1) configuration before live restored in resolve_context_window: E1 fails. (Q2) global before per-model: E1 fails. (Q3) the bearer header sent with an empty key: E3 fails. (Q4) max_context_length taken without the positive-int check: E3 fails. (Q5) the GUI live value ignored for kind openai_compatible: E5 or E6 fails. (Q6) the merge removed: E7 fails. (Q7) a merge across a tool message: E7 fails. (Q8) tier 4 returns None again: E1 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-0ba10345-provider-context-window.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core), fix(engine), fix(webui) for code, test(...) for tests, docs(...) for the guides, docs(dev) for the designs, report and prompt move"
  design_text: |
    Edits to dev/design/design-14e05e35-engine-generalisation.md, applied exactly:
    (a) §4.1: replace 'is the provider's live query for tier 3 of the
        context-window chain (§3.0);' with 'is the provider's live query
        for tier 1 of the context-window chain (§4.2; change-0ba10345);'.
    (b) §4.2: in the bullet that begins '- `kind: omlx` keeps the live
        context-window query', replace 'the context window comes from
        configuration tiers 1 and 2 (global override, then per-model
        entry); the live query is tier 3 and applies to kind `omlx` only
        (change-86c958dd).' with 'its live context window is the
        `max_context_length` of `GET <base_url>/models/<model>`
        (change-0ba10345).' and add after that bullet the bullet:
        '- Context-window chain for every role (change-0ba10345; operator
        decision 2026-12-16: the provider is authoritative): tier 1 the
        provider's live value (`omlx`: `settings.max_context_window` of the
        oMLX admin API, set by the operator in oMLX; oMLX's
        `model_context_length` is not used; `openai_compatible`:
        `max_context_length` of the Models API); tier 2 the per-model entry
        `context.model_context_windows`; tier 3 the global
        `context.context_window`; tier 4 the conservative default of
        32,768 tokens (operator decision 2026-12-16), so budget tracking
        is always on.'
    (c) §4.3 table: replace '| Context window | Configuration tiers 1 and 3. |'
        with '| Context window | No live value; configuration tiers 2 and 3 (§4.2). |'.
    (d) Version History: insert above the 1.34 row the row
        '| 1.35 | 2026-12-16 | §4.1 to §4.3: provider value first in the context-window chain; live window for `openai_compatible` (change-0ba10345; operator decision 2026-12-16) |'.
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (e) Status line: replace 'and 2026-12-12 (v1.12 and v1.13).' with
        'and 2026-12-12 (v1.12 and v1.13) and 2026-12-16 (v1.14).'
    (f) §8.2: insert before the paragraph that begins 'Model choice
        (v1.11):' the paragraph 'Context window and request (v1.14): the
        window of the session's model is the provider's live value (oMLX
        `settings.max_context_window`, the Models API's
        `max_context_length`), else `context.model_context_windows`, else
        `context.context_window`, else 32,768; the Model tab names the
        source. Consecutive operator messages are merged into one in the
        request (contents joined by a blank line), so chat templates that
        require alternating roles accept a session with failed replies; the
        session file is unchanged (change-0ba10345).' followed by a blank line.
    (g) Version History: add after the 1.13 row the row
        '| 1.14 | 2026-12-16 | §8.2 context window from the provider first; consecutive operator messages merged in the request (change-0ba10345; operator decision 2026-12-16) |'.
  files:
    - { path: "dev/design/design-14e05e35-engine-generalisation.md", content: "design_text (a) to (d) only" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text (e) to (g) only" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-02)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-03, FR-04)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-03)" }
    - { path: "tests/engine/, tests/webui/", content: "added E1 to E7; existing assertions only as constraints permit" }
    - { path: "ai/engine/config.template.yaml, ai/engine/README.md, ai/engine/doc/guide-engine-operations.md, docs/guide-getting-started.md, docs/guide-orchestration.md, ai/profiles/mistral_api.md, ai/profiles/mlx_devstral_magistral_heterogeneous.md", content: "modified (FR-05)" }
    - path: "dev/reports/report-0ba10345-provider-context-window.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, E1 to E8, Q1 to Q8); 4.0 Governance checks; 5.0
        Deviations; 6.0 Observations, including what the operator should
        check live in solax-modbus; 7.0 Session branch, starting commit and
        all commit hashes. Version History row 1.0. Complete in one commit:
        no placeholders.

success_criteria:
  - "FR-01 to FR-06 met; E1 to E8 pass; Q1 to Q8 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No key in any log, error text or response"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Option A of report-7d400678-model-connections-review (operator decision 2026-12-16). The planner reviews the branch; the operator merges fast-forward only; a verification audit follows (P02.10.1); the operator checks live in solax-modbus after propagation: engine start lines show tier 1 for the Devstral 8Bit roles (262,144); the Model tab shows 'oMLX' for Devstral 8Bit, the configured value or 'default' for Devstral 6Bit until max_context_window is set in oMLX, and 'provider' with the model card's window for mistral-medium-3.5; a session with two operator messages in a row continues on oMLX."
```

Copyright (c) 2026 William Watson. MIT License.
