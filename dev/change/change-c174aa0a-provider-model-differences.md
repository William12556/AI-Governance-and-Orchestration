Created: 2026 December 30

```yaml
change_info:
  id: "change-c174aa0a"
  title: "Provider boundary: no default sampling values, one conversion of message content, original content replayed"
  date: "2026-12-30"
  status: "approved"
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-c174aa0a"
    issue_iteration: 1
    prompt_ref: "prompt-c174aa0a"

source:
  type: "issue"
  reference: "issue-c174aa0a"
  description: >
    Operator request 2026-12-30: generalise the framework so that such
    differences between models do not stop it. This change holds items 1 to 3
    of the proposal of that day; items 4 and 5 are out of scope.

scope:
  summary: >
    The shipped planner profile sends no sampling values. One function in
    providers.py converts message content, plain text or a list of chunks,
    into text and reasoning, for streamed and complete replies. When a reply
    came as a list, its original content is kept beside the text and sent
    back in later requests to the same model. Replies with plain text are
    handled as before.
  affected_components:
    - { name: "planner profile", file_path: "ai/governance/software-engineering/planner-profile.yaml", change_type: "modify" }
    - { name: "provider interface", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "chat request and token estimate", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "engine loop and token estimate", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "engine design", file_path: "dev/design/design-14e05e35-engine-generalisation.md", change_type: "modify" }
    - { name: "web GUI requirements", file_path: "dev/requirements/requirements-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["header", "§8.1", "§8.2", "§9.1", "§10.4", "Version History"] }
    - { design_ref: "design-14e05e35", sections: ["§4.1", "§4.2", "Version History"] }
  out_of_scope:
    - "Per-model exceptions in ai/config.yaml, for example parameters to omit (item 4 of the proposal; only when a model needs one)"
    - "A 'Check model' action (item 5 of the proposal; a separate change)"
    - "A reasoning_effort setting (requirements-7d400678 §8.0: deferred)"
    - "Retrying a refused request without the refused parameter"
    - "Replay of reasoning that a provider returns in reasoning_content (oMLX)"
    - "Anthropic provider: it requests no thinking, does not support streaming in the chat, and cannot be checked live without an API key. The new field leaves room for it"
    - "Sampling values that the operator sets in project profiles or Custom Parameters: they are sent as set, and a refusal is shown"

rational:
  problem_statement: "See issue-c174aa0a."
  proposed_solution: "Requirements FR-01 to FR-05 below."
  requirements:
    - id: "FR-01"
      finding: "issue-c174aa0a, defect A"
      text: >
        planner-profile.yaml has no sampling block; its header comment states
        that sampling values are left to the provider and why. The profile
        loader still accepts the block. A request with the planner profile
        holds none of the SAMPLING_KEYS.
    - id: "FR-02"
      finding: "issue-c174aa0a, defect B"
      text: >
        One function of providers.py converts message content into text and
        reasoning; stream() and normalise() both use it. A string is text. In
        a list, a chunk of type text gives text and a chunk of type thinking
        gives reasoning, where its field thinking is a string or a list of
        text chunks. Chunks may be mappings or objects. A chunk of another
        type gives neither and is logged once per reply at WARNING with its
        type name only, never with its content. Content that is neither a
        string, a list nor None is treated the same way. The order of the
        chunks is kept. StreamEvent.text and Completion.text are always
        strings. Plain-text tool calls are parsed from the text only.
    - id: "FR-03"
      finding: "issue-c174aa0a, technical notes (2), (3)"
      text: >
        Completion and the done event of a stream have a field native: the
        original content as a list of JSON-serialisable mappings when any
        content of the reply was a list, else None. For a stream the deltas
        are assembled in order: adjacent text (string deltas included) forms
        one text chunk and adjacent thinking forms one thinking chunk; of the
        other fields of joined chunks the last value applies. Chunks of
        another type are kept unchanged.
    - id: "FR-04"
      finding: "issue-c174aa0a, technical notes (2), (3)"
      text: >
        Replay. Engine: the assistant message that run_phase appends carries
        native as its content when it is not None; everything else in the
        phase uses the text. Chat: the message event stores native beside
        content and reasoning, only when it is not None. The request carries
        it as the content of that message only when provider and model of the
        event equal those of the request; otherwise it carries the text. A
        reply without text and without tool calls keeps the placeholder
        NO_REPLY. Tool calls stay in tool_calls. Events written before this
        change have no native and are sent as before.
    - id: "FR-05"
      finding: "issue-c174aa0a, technical note (4)"
      text: >
        Both estimate_tokens functions count the text and the thinking text
        of a content list. Results for string content do not change.
  alternatives_considered:
    - { option: "Remove the sampling values only", reason_rejected: "Defect B remains; the model still cannot be used" }
    - { option: "Omit temperature for Mistral 5 models by name", reason_rejected: "A list of models in the code becomes outdated with each release" }
    - { option: "Derive accepted parameters from the Models API", reason_rejected: "The API does not list them (issue-c174aa0a, technical note (5))" }
    - { option: "Retry without the refused parameter", reason_rejected: "Depends on the error text and changes the operator's settings without notice" }
    - { option: "A library such as LiteLLM", reason_rejected: "A large dependency with its own release cycle; the need is one conversion function" }
    - { option: "Drop the thinking chunks from the history", reason_rejected: "The provider's documentation states that this lowers the quality of the replies" }
    - { option: "Send native content to any model of the session", reason_rejected: "Another provider or model may refuse chunks it did not produce" }
  benefits:
    - "Models that restrict sampling parameters work with the shipped profile"
    - "Chat and engine receive text only, whatever content form the provider uses"
    - "Replies with plain text, including those of oMLX, are handled as before"
  risks:
    - risk: "Without temperature 0.3 the planner replies of all models use the provider's default and may vary more"
      mitigation: "The operator can set values in a project profile or Custom Parameters. The live check compares a planner reply of mistral-medium-3.5"
    - risk: "Replayed thinking chunks use context window and input tokens in every later request"
      mitigation: "FR-05 counts them, so the indicator, the summary of old messages and the engine's budget check take them into account"
    - risk: "The session file holds the reasoning twice, as reasoning and in native"
      mitigation: "Accepted. The files are local and not committed; the display keeps using reasoning"
    - risk: "The chunk form is taken from documentation and one observed error, not from a recorded reply"
      mitigation: "The implementation session has no key. The live check covers a tool round and a follow-up question; a difference found there is a defect of this change"

technical_details:
  current_behavior: "See issue-c174aa0a behavior.actual and analysis."
  proposed_behavior: >
    FR-01 to FR-05 above. Example of an assistant message in a later request
    to the same model:
    {role: assistant, content: [{type: thinking, thinking: [{type: text,
    text: 'Check the files.'}]}, {type: text, text: 'I will read them.'}],
    tool_calls: [...]}.
    The same message to another model: {role: assistant, content: 'I will
    read them.', tool_calls: [...]}.
  implementation_approach: "Claude Code cloud session with prompt-c174aa0a, written after approval of this change; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "planner profile", file: "ai/governance/software-engineering/planner-profile.yaml", change_summary: "FR-01", functions_affected: [] }
    - { component: "provider interface", file: "ai/core/src/providers.py", change_summary: "FR-02, FR-03", functions_affected: ["content conversion (new)", "OpenAICompatProvider.stream", "OpenAICompatProvider.normalise"], classes_affected: ["Completion", "StreamEvent"] }
    - { component: "chat request", file: "ai/webui/src/chat/context.py", change_summary: "FR-04, FR-05", functions_affected: ["to_openai", "build", "estimate_tokens"] }
    - { component: "session store", file: "ai/webui/src/chat/sessions.py", change_summary: "FR-04: module docstring names the key native", functions_affected: [] }
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-04", functions_affected: ["_stream", "_run", "_build and its callers"] }
    - { component: "engine", file: "ai/engine/src/orchestrator.py", change_summary: "FR-04, FR-05", functions_affected: ["run_phase", "estimate_tokens"] }
  data_changes:
    - { entity: "ai/chat/sessions/*.jsonl", change_type: "schema", details: "Optional key native in assistant message events; no migration; an earlier version of the GUI ignores it" }
  interface_changes:
    - { interface: "providers.Completion, providers.StreamEvent", change_type: "contract", details: "New optional field native, default None", backward_compatible: "yes" }
    - { interface: "context.to_openai, context.build", change_type: "signature", details: "New optional argument: provider and model of the request; without it the text is sent", backward_compatible: "yes" }

dependencies:
  external: []
  required_changes:
    - { change_ref: "change-41d4378e", relationship: "related" }

testing_requirements:
  test_approach: "Unit tests with recorded chunk forms and fake clients in tests/core, tests/webui and tests/engine; no network and no key; mutations (not committed)."
  test_cases:
    - { scenario: "Stream: thinking lists, transition list, string deltas", expected_result: "reasoning and text events in order, all strings; done event with the assembled native" }
    - { scenario: "Complete reply with a content list and tool calls", expected_result: "Text, reasoning_content, tool calls and native set" }
    - { scenario: "Plain string content, with and without reasoning_content", expected_result: "Same events and Completion as before; native is None" }
    - { scenario: "Chunk of an unknown type; content of another Python type", expected_result: "No exception; one WARNING with the type name and without content" }
    - { scenario: "Chat: tool round, then a follow-up with the same model", expected_result: "Both requests carry the native content of the earlier assistant messages" }
    - { scenario: "Chat: the model of the session is changed", expected_result: "The next request carries text only" }
    - { scenario: "Chat: session file written before this change", expected_result: "Request identical to the present one" }
    - { scenario: "Chat: reply with thinking only", expected_result: "Error event as before; NO_REPLY in the next request" }
    - { scenario: "Engine: phase with a tool round and a content list", expected_result: "The second call carries native; work-summary.txt holds the text only" }
    - { scenario: "Both token estimates with a content list", expected_result: "Text and thinking text counted; string results unchanged" }
    - { scenario: "Planner profile of the repository", expected_result: "sampling is empty; the request holds no sampling value" }
  regression_scope: ["tests/core", "tests/webui", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed"
    - "Existing assertions change only where they state the removed values: tests/webui/test_webui_chat_services.py (test_t3_repository_planner_profile and the cases sampling-key and sampling-value of test_t3_invalid_profiles) and tests/webui/test_webui_chat_routes.py (the sampling of the first planner request)"

implementation:
  effort_estimate: "one day"
  implementation_steps:
    - { step: "Baseline of the full suite", owner: "implementation session" }
    - { step: "Provider boundary (FR-02, FR-03) with tests", owner: "implementation session" }
    - { step: "Replay and estimates in chat and engine (FR-04, FR-05) with tests", owner: "implementation session" }
    - { step: "Planner profile (FR-01) and the named test assertions", owner: "implementation session" }
    - { step: "Documents: design-7d400678, design-14e05e35, requirements-7d400678 DEP-05 (sampling values optional) and OQ-02 (rejected field found, this change)", owner: "implementation session" }
    - { step: "Mutations and report", owner: "implementation session" }
  rollback_procedure: "Revert the implementation commits. Session files stay readable, because the earlier code ignores the key native."
  deployment_notes: >
    Propagate to solax-modbus. Live check with mistral-5-flash and the
    planner profile: a reply that uses a tool, a follow-up question, the
    reasoning display, a change to mistral-medium-3.5 in the same session and
    back; one planner reply of an oMLX model. An engine run with a Mistral 5
    model is optional; until it is done, the engine part is verified by unit
    tests only.

verification:
  implemented_date: ""
  implemented_by: ""
  verification_date: ""
  verified_by: ""
  test_results: ""

traceability:
  related_changes:
    - { change_ref: "change-e534ddb0", relationship: "introduced stream(), SAMPLING_KEYS and the planner profile" }
    - { change_ref: "change-53c6f252", relationship: "introduced normalise() and the provider interface" }
    - { change_ref: "change-78bead3c", relationship: "NO_REPLY placeholder kept by FR-04" }
  related_issues:
    - { issue_ref: "issue-c174aa0a", relationship: "source" }

notes: >
  Order of work: operator decision 2026-12-30 with the approval: this change
  comes before the update from GitHub, which dev/task.md named as the next
  change after change-41d4378e. If dev/README.md §7.0 items 3 and 4
  (freeze) apply, item 4 permits it: a defect of medium severity observed in
  use in solax-modbus.

version_history:
  - version: "1.0"
    date: "2026-12-30"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-30"
    changes: ["Status approved by the operator; order of work; prompt reference; docstring of sessions.py added to code_changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
