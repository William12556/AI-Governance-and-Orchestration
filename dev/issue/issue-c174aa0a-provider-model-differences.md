Created: 2026 December 30

```yaml
issue_info:
  id: "issue-c174aa0a"
  title: "Models that restrict sampling or reply with content chunks cannot be used (Mistral 5 Flash)"
  date: "2026-12-30"
  status: "open"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-c174aa0a"
    change_iteration: 1

source:
  origin: "user_report"  # operator test in the web GUI of solax-modbus, 2026-12-30
  test_ref: ""
  description: >
    The operator selected mistral-5-flash in the planner chat of the web GUI
    (project solax-modbus) and sent 'Describe the functionality of
    solax-modbus'. With the profile 'software-engineering planner' the
    Mistral API refused the request with HTTP 400. With the profile System
    Default the request was accepted, and the reply failed in the GUI with a
    TypeError. requirements-7d400678 OQ-02 states that a sampling field that
    the Mistral API rejects is treated as a defect.

affected_scope:
  components:
    - { name: "planner profile", file_path: "ai/governance/software-engineering/planner-profile.yaml" }
    - { name: "provider interface", file_path: "ai/core/src/providers.py" }
    - { name: "chat request and token estimate", file_path: "ai/webui/src/chat/context.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "engine loop and token estimate", file_path: "ai/engine/src/orchestrator.py" }
  designs:
    - { design_ref: "design-7d400678 v1.35 §8.1, §8.2, §9.1, §10.4" }
    - { design_ref: "design-14e05e35 §4.1, §4.2" }
  version: "main b1a4959"

reproduction:
  prerequisites: "A project with the provider mistral (kind openai_compatible) and a valid key; the model mistral-5-flash is listed."
  steps:
    - "Defect A: in the planner chat select mistral-5-flash and the profile 'software-engineering planner (read-only)'; send any message."
    - "Defect B: select the profile System Default with the same model; send any message."
  frequency: "always"
  reproducibility_conditions: "Each defect was observed once, on 2026-12-30; both follow from the code (analysis)."
  error_output: |
    Defect A:
    ProviderError: BadRequestError: Error code: 400 - {'object': 'error', 'message': 'temperature is controlled by reasoning_effort for this model; omit it or use 1.0.', 'type': 'invalid_request_invalid_args', 'param': None, 'code': '3051', 'raw_status_code': 400}
    Defect B:
    TypeError: sequence item 0: expected str instance, list found

behavior:
  expected: >
    A listed chat model answers in the planner chat with the shipped planner
    profile. Reply text and reasoning are separated, whatever form the
    provider uses for the content of a message.
  actual: >
    Defect A: the request is refused, because the profile sends temperature
    0.3 and top_p 0.95 to every model. Defect B: the reply is received but
    cannot be stored or shown.
  impact: >
    mistral-5-flash cannot be used as the planner with any profile. Every
    other model that replies with a list of content chunks is affected in the
    same way. The engine has the same assumption in normalise(), so such a
    model as worker or reviewer would probably fail as well (from the code,
    not tested).
  workaround: "Use a model that accepts the profile's sampling values and replies with plain text, for example mistral-medium-3.5. No profile setting avoids defect B."

environment:
  os: "macOS (Apple Silicon)"

analysis:
  root_cause: >
    The framework assumes that all models behind an OpenAI-compatible API
    behave alike. (A) planner-profile.yaml holds sampling values, and
    OpenAICompatProvider.stream() passes them to every model;
    binding.ACCEPTED_SAMPLING distinguishes provider kinds, not models.
    (B) stream() and normalise() take message content as a string.
    stream() yields the received list as the text of a StreamEvent, and
    ChatService._stream() fails in ''.join(text).
  technical_notes: >
    (1) Reply form, from the Mistral documentation (Reasoning page, read
    2026-12-30): during the thinking phase delta.content is a list with a
    chunk {type: thinking, thinking: [{type: text, text: ...}]}; the
    transition is one list with a closing thinking chunk and the first text
    chunk; after it delta.content is a string. Some models, for example
    zai-glm-5-3, always reply with a list.
    (2) The same page asks clients to send the full assistant message,
    thinking chunks included, back in later requests and states that
    dropping them lowers the quality of the replies. It gives no rule for
    messages with tool calls.
    (3) Neither history holds the original content: the engine appends the
    text only (orchestrator.run_phase), and the chat stores text and
    reasoning separately (runner._run) and sends the text only
    (context.to_openai).
    (4) Both estimate_tokens functions would count a list wrongly. The one in
    context.py takes the number of its items; the one in orchestrator.py
    reads the key 'text' of each block and so ignores thinking chunks.
    (5) The Models API of Mistral does not list accepted sampling parameters.
    Its model card has default_model_temperature and reasoning_efforts, both
    of which may be null, so the conflict of defect A cannot be read from it.
    (6) oMLX is not affected: it returns the text in content and the
    reasoning in reasoning_content, both strings, which stream() reads.
  related_issues:
    - { issue_ref: "issue-e534ddb0", relationship: "related" }

resolution:
  approach: "Requirements FR-01 to FR-05 in change-c174aa0a."
  change_ref: "change-c174aa0a"

prevention:
  preventive_measures: >
    Shipped files send no optional parameter, and one function converts
    message content at the provider boundary, so a non-text value cannot
    reach the chat or the engine.
  process_improvements: >
    A 'Check model' action started by the operator (plain text, tool call,
    follow-up with the tool result) would show such differences before a
    model is used. It is not part of change-c174aa0a.

traceability:
  design_refs: ["design-7d400678 v1.35", "design-14e05e35"]
  change_refs: ["change-c174aa0a"]
  test_refs: []

notes: >
  Reference for technical_notes (1), (2): Mistral AI, Reasoning,
  https://docs.mistral.ai/studio-api/conversations/reasoning. Reference for
  (5): Mistral AI, Models Endpoints,
  https://docs.mistral.ai/api/endpoint/models. Both viewed 2026-12-30.

version_history:
  - version: "1.0"
    date: "2026-12-30"
    changes: ["Initial issue"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
