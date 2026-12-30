Created: 2026 December 30

```yaml
prompt_info:
  id: "prompt-c174aa0a"
  task_type: "code_generation"
  source_ref: "change-c174aa0a"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-30"
  iteration: 1
  coupled_docs:
    change_ref: "change-c174aa0a"
    change_iteration: 1

context:
  purpose: >
    Models that restrict sampling parameters or reply with a list of content
    chunks (seen with mistral-5-flash) work in the planner chat and in the
    engine. Models that reply with plain text behave as before.
  integration: >
    Base: a new session branch from origin/main with this prompt; run git
    fetch origin first. Read first: ai/core/src/providers.py (Completion,
    StreamEvent, SAMPLING_KEYS, OpenAICompatProvider.complete, stream and
    normalise, _strip_reasoning_blocks, from_anthropic_response);
    ai/webui/src/chat/context.py (estimate_tokens, to_openai, _paired,
    _answered, _merged, build); ai/webui/src/chat/runner.py (_build and its
    two callers, _run, _stream); ai/webui/src/chat/sessions.py (module
    docstring: events); ai/engine/src/orchestrator.py (estimate_tokens,
    extract_reasoning, run_phase from the completion call to the assistant
    message); ai/webui/src/chat/profiles.py (load_profile);
    ai/governance/software-engineering/planner-profile.yaml;
    design-7d400678 §8.1, §8.2, §9.1, §10.4; design-14e05e35 §4.1, §4.2;
    tests/core/test_stream_atomic.py, tests/engine/test_providers.py,
    tests/engine/test_loop_robustness.py and tests/webui/chat_support.py
    (test style and stubs).
  knowledge_references:
    - "dev/change/change-c174aa0a-provider-model-differences.md (rational.requirements FR-01 to FR-05 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-c174aa0a-provider-model-differences.md (analysis.technical_notes: chunk forms)"
    - "CLAUDE.md"
  constraints:
    - "Start condition: change-c174aa0a has the status approved. Otherwise write nothing, say so and stop."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation; no provider is called and no key is needed."
    - "Files: only those in deliverable.files. No refactoring beside the functions named. No new dependency."
    - "Existing assertions and fixtures do not change, except the four named in FR-01 below. On any other conflict leave that part out, complete the others and report it (CLAUDE.md §4.0)."
    - "No model name and no provider name decides behaviour in the code. The form of the content decides."
    - "Log lines name types only, never message content (NFR-02 of requirements-7d400678)."
    - "Docstrings and comments of changed code name change-c174aa0a and the FR id. The module docstrings of providers.py, runner.py, context.py and sessions.py gain a change-c174aa0a paragraph."
    - "Questions: ask none in the session. Put them into report §6.0 under 'Questions for the planner' with options, a recommendation and the reading used."
    - "Git (CLAUDE.md §4.0): record the starting commit; commit and push the session branch; no merge into main, pull request, force-push or history rewrite."
    - "If the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-05 as written in change-c174aa0a rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 planner-profile.yaml: remove the sampling block. Replace the header line 'Sampling values are initial; they are settled in testing (design DP-05).' with a statement that the profile sets no sampling values, because some models refuse them, so the provider's defaults apply (change-c174aa0a). name and prompt do not change. profiles.py does not change."
      - "FR-01 tests, the only existing assertions that change: in tests/webui/test_webui_chat_services.py, test_t3_repository_planner_profile expects sampling == {}, and the cases sampling-key and sampling-value of test_t3_invalid_profiles build their text by appending a sampling block with the invalid entry to VALID (the present replace calls would have no effect); in tests/webui/test_webui_chat_routes.py the first planner request has sampling None, because _stream passes 'sampling or None'."
      - "FR-02 providers.py: one module-level function converts content into its parts. Suggested: content_parts(content) -> list of (kind, text, chunk) with kind text, reasoning or other. Rules: None and '' give nothing; a str is one text part; in a list each item is one part: a str is text; a mapping or object of type text gives its text; of type thinking gives the joined text of its field thinking, which is a str or a list whose items are str, or mappings or objects with a str field text; other items inside thinking are skipped. A text or thinking chunk whose value is missing or no str gives the empty string. Everything else is kind other."
      - "FR-02 stream(): for each delta the parts are taken in order; a text part yields StreamEvent text and a reasoning part StreamEvent reasoning; empty strings yield no event. first_delta is set as today, by the first event of any kind. delta.reasoning_content is handled first, as today. A string delta gives exactly the events of today."
      - "FR-02 normalise(): Completion.text is the joined text; reasoning_content is the joined reasoning, or message.reasoning_content when the content gave none. parse_tool_calls works on the joined text only. For string content the result is as today."
      - "FR-02 logging: one log.warning per reply and type, for example 'content chunk of type %r is not shown', with the type field cut to 40 characters, or the Python type name when there is no str type field."
      - "FR-03 field native: list[dict] | None = None on Completion and StreamEvent (the last field of each, so positional use stays valid); a stream sets it on the done event only. native is None unless at least one content value of the reply was a list. A mapping is copied; an object is converted with model_dump(mode='json') when it has that method, else with vars(). When the assembled list cannot be written with json.dumps, native is None and one warning names the exception type."
      - "FR-03 assembling: a str becomes {type: text, text: ...}. A text chunk directly after a text chunk is joined to it: the texts are concatenated and other keys of the later chunk overwrite. A thinking chunk directly after a thinking chunk is joined in the same way, and its field thinking becomes one list with one item {type: text, text: <joined>}. A thinking chunk without text (a closing chunk) still applies its other keys. An empty text chunk without other keys is left out. Chunks of another type are kept unchanged at their place. normalise() uses the same assembling for a complete list. The received objects are not modified."
      - "FR-04 engine, run_phase: only the key content of the appended assistant message changes: completion.native when it is not None, else content as today, in both branches (with and without tool calls). Panels, log, work-summary.txt, return values and the marker checks keep using content. A provider stub without the attribute native must work: read it with getattr(completion, 'native', None)."
      - "FR-04 runner.py: _stream returns native as a fifth value, taken from the done event with getattr(event, 'native', None). _run adds the key native to the message event only when it is not None; the order and content of the other keys do not change. _build takes the provider and model of the request and passes them to context.build; both callers give them: _run its model_ref, the context estimate the provider and model whose window it uses."
      - "FR-04 context.py: to_openai(event, target=None) and build(..., target=None) with target {provider, model}. For role assistant the content is event['native'] when all of these hold: target is given; event['model'] has the same provider and model; native is a non-empty list of dicts; the event has tool calls or its text is not blank. Otherwise the content is as today, NO_REPLY included. summary_line, _paired, _answered and _merged do not change. The stored event is not modified."
      - "FR-05 context.estimate_tokens and orchestrator.estimate_tokens: for list content count the characters of text and thinking text, taken with the function of FR-02 from providers. context.py keeps its rounding over all messages; orchestrator.py keeps len // 4 per part. A list of blocks {type: text, text: ...} gives the present result in orchestrator.py. String content gives the present results in both."
      - "Documents. design-7d400678: next version (1.36 if still free); §8.1 (conversion of content; no sampling values in the shipped profile), §8.2 (native content replayed to the same provider and model, text otherwise; counted in the estimate), §9.1 (key native of message events), §10.4 (sampling optional; the shipped profile has none and why); header Status and Version row at the end of the table. design-14e05e35: next version (1.36 if still free); §4.1 (field native) and §4.2 (conversion); Version row at the top of the table, where the newest row is. requirements-7d400678: next version (1.6 if still free); DEP-05 '(system prompt; sampling values optional)'; OQ-02: add that mistral-5-flash rejects temperature (2026-12-30) and that the shipped profile therefore sets none (change-c174aa0a); Status line; Version row at the top of the table."
    technical:
      language: "Python; YAML; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/, ai/webui/src/chat/ and ai/engine/src/"]

design:
  architecture: "The provider boundary converts; chat and engine receive text. The original content travels beside the text in one optional field and is used only to build later requests."
  components:
    - name: "content_parts"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "Convert message content into text, reasoning and other parts (FR-02)"
      interface:
        inputs:
          - { name: "content", type: "Any", description: "content of a message or a delta" }
        outputs: { type: "list[tuple[str, str, Any]]", description: "(kind, text, chunk) in order" }
        raises: []
      logic: ["none or empty; str; list items by their type; everything else is other"]
    - name: "native assembling"
      type: "Python function or small class (ai/core/src/providers.py)"
      purpose: "Build the native list of a complete or streamed reply (FR-03)"
      interface:
        inputs:
          - { name: "content", type: "Any", description: "each content value of the reply in order" }
        outputs: { type: "list[dict] | None", description: "native" }
        raises: []
      logic: ["join adjacent text and adjacent thinking; keep other chunks; None without a list or when not serialisable"]
    - name: "to_openai, build"
      type: "Python functions (ai/webui/src/chat/context.py)"
      purpose: "Use native for the same provider and model (FR-04)"
      interface:
        inputs:
          - { name: "target", type: "dict | None", description: "provider and model of the request" }
        outputs: { type: "dict | None; dict", description: "as today" }
        raises: []
      logic: ["the four conditions of FR-04; otherwise as today"]
  dependencies:
    internal: ["providers", "chat.context", "chat.runner", "orchestrator"]
    external: []

error_handling:
  strategy: "Unexpected content never raises: it is left out of the text and logged by type. A failure to serialise gives native None, so the next request carries text."
  logging:
    level: "WARNING"

testing:
  unit_tests:
    - { scenario: "C1 (FR-02, FR-03): stream with two thinking lists, one transition list (closing thinking chunk with an extra key, first text chunk), two string deltas and usage", expected: "events reasoning, reasoning, text, text, text in order, all with str text; native on the done event only: one thinking chunk with one joined item and the extra key, one text chunk with the joined text; json.dumps works" }
    - { scenario: "C2 (FR-02): the recorded string stream of test_stream_atomic.py, and one with reasoning_content", expected: "the same events as before; native None" }
    - { scenario: "C3 (FR-02, FR-03): normalise with a content list and a tool call; with chunks as objects; with thinking as a str; with a plain-text [TOOL_CALLS] call in the text chunk; the same marker in the thinking chunk only", expected: "text, reasoning_content, tool calls and native as specified; the marker in thinking gives no tool call" }
    - { scenario: "C4 (FR-02): a chunk of type reference twice between text chunks; content that is a dict; a chunk whose type is a long str; a content value that json cannot write", expected: "no exception; one warning per type without content, type cut to 40 characters; reference chunks kept in native; native None and a warning in the last case" }
    - { scenario: "C5 (FR-03): the received chunk lists after stream and normalise", expected: "unchanged (compared with a deep copy)" }
    - { scenario: "C6 (FR-04): chat with StubProvider: a tool round with native, the final reply with native, then an operator message with the same model", expected: "the second and third request carry the native lists; tool_calls are present and unchanged; the session file holds native, content and reasoning" }
    - { scenario: "C7 (FR-04): the session of C6 with another model, with another provider of the same model name, and back", expected: "text only for both; native again after the change back" }
    - { scenario: "C8 (FR-04): events without native; native that is no list, an empty list or a list with a str; a reply with thinking only and no tool call; thinking only with a tool call", expected: "text as today in the first four; the error event as today and NO_REPLY in the next request; native with tool_calls in the last case" }
    - { scenario: "C9 (FR-04): run_phase with a scripted completion with native and a tool call, then a final completion with native; the same with a stub without the attribute", expected: "the second call sees native as content; work-summary.txt and the returned text are the text; no error without the attribute" }
    - { scenario: "C10 (FR-05): both estimates for text and thinking of known length, for a list of plain text blocks and for strings; build with a small window and long native thinking", expected: "text and thinking counted; the present results for strings and for plain text blocks in the engine; build summarises old messages because of the thinking" }
    - { scenario: "C11 (FR-01): the repository profile and the first request of the planner profile through the route test", expected: "sampling {} and None; a project profile with temperature 0.7 still sends it" }
  edge_cases:
    - "A reply that ends at the round limit with tool calls refused: the event has no tool_calls key; native is used when the text is not blank."
    - "The tool call cap of the engine shortens tool_calls; native holds no tool calls and does not change."
    - "The view of a session gives the browser the key native too; chat.js ignores it."
    - "Regenerate and edit work on events; they need no change."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts and skips."
    - "After the change: the same commands; no new failures; C1 to C11 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy: (M1) stream yields the list as text: C1 fails. (M2) thinking text added to the text: C1 or C3 fails. (M3) native also for string content: C2 fails. (M4) adjacent chunks not joined: C1 fails. (M5) the warning includes the chunk: C4 fails. (M6) the comparison of the model left out in to_openai: C7 fails. (M7) the comparison of the provider left out: C7 fails. (M8) native used for a blank reply without tool calls: C8 fails. (M9) run_phase appends content instead of native: C9 fails. (M10) work-summary.txt written from native: C9 fails. (M11) thinking not counted, once in each estimate: C10 fails. (M12) the sampling block restored: C11 fails. (M13) the callers of _build pass no target: C6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-c174aa0a-provider-model-differences.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Commits: fix(core), fix(webui), fix(engine) for code, test for tests, docs(dev) for requirements, designs, report and prompt move"
    - "Then push and stop"
  files:
    - { path: "ai/governance/software-engineering/planner-profile.yaml", content: "modified (FR-01)" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-02, FR-03)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-04, FR-05)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-04)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (module docstring only: key native)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-04, FR-05)" }
    - { path: "tests/core/test_content_chunks.py", content: "new (C1 to C5)" }
    - { path: "tests/webui/test_webui_native_content.py", content: "new (C6 to C8, C10 and C11 for the chat)" }
    - { path: "tests/engine/test_native_content.py", content: "new (C9, C10 for the engine)" }
    - { path: "tests/webui/test_webui_chat_services.py", content: "modified (FR-01, the named assertions)" }
    - { path: "tests/webui/test_webui_chat_routes.py", content: "modified (FR-01, the named assertion)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (documents)" }
    - { path: "dev/design/design-14e05e35-engine-generalisation.md", content: "modified (documents)" }
    - { path: "dev/requirements/requirements-7d400678-web-gui.md", content: "modified (documents)" }
    - path: "dev/reports/report-c174aa0a-provider-model-differences.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, C1 to C11, M1 to M13); 4.0 Governance checks; 5.0 Deviations
        and judgement calls; 6.0 Observations and Questions for the planner;
        7.0 Session branch, starting commit and commit hashes. Version
        History row 1.0. No placeholders.

success_criteria:
  - "FR-01 to FR-05 met; C1 to C11 pass; M1 to M13 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "Existing assertions unchanged except the four named in FR-01"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit by another session follows (P02.10.1); then an operator live check in solax-modbus with mistral-5-flash. The chunk forms come from the provider's documentation and one observed error, so the live check is the first test against a real reply."
```

Copyright (c) 2026 William Watson. MIT License.
