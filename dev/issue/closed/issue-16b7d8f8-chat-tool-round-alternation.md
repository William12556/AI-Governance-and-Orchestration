Created: 2026 December 17

```yaml
issue_info:
  id: "issue-16b7d8f8"
  title: "Chat request refused by oMLX ('roles must alternate') when an operator message follows a tool round whose reply failed"
  date: "2026-12-17"
  status: "closed"  # change-16b7d8f8 and remediation change-c618f79d verified; live check 2026-12-17
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-16b7d8f8"
    change_iteration: 1

source:
  origin: "test_result"  # operator live check of change-0ba10345, change-8e6618ed and change-b5ecda1f
  test_ref: "dev/reports/report-7d400678-live-check-changes-e-d.md §3.3 L2, L3, §4.0 LC4-02"
  description: >
    In the live check of 2026-12-17 the solax-modbus Project session was
    refused by oMLX (Devstral-Small-2 8-bit) with 400 "Chat template error:
    After the optional system message, conversation roles must alternate
    user and assistant roles except for tool calls and results." The
    session holds an operator message, an assistant message with a tool
    call, its tool result, an error event (the reply failed with a 503
    before the final answer) and the next operator message. change-0ba10345
    FR-04 merges adjacent operator messages only, so this case is not
    covered. Operator decision 2026-12-17: fix by a placeholder assistant
    message in the request; LC4-01 stays in dev/task.md.

affected_scope:
  components:
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py" }
    - { name: "tests", file_path: "tests/webui/" }
  designs:
    - { design_ref: "design-7d400678 v1.15 §8.2" }
  version: "main after the closure of change-0ba10345 and change-b5ecda1f (2026-12-17)"

reproduction:
  prerequisites: "A session on an oMLX model whose chat template checks alternation without tool calls and results (Mistral and Devstral templates)."
  steps:
    - "Send an operator message; the model calls a tool; the reply fails after the tool result (provider error, timeout or Stop)."
    - "Send the next operator message."
  frequency: "always"
  error_output: "ProviderError: BadRequestError: Error code: 400 - Chat template error: After the optional system message, conversation roles must alternate user and assistant roles except for tool calls and results."
  test_data: "solax-modbus ai/chat/sessions/project.jsonl events e-67d77f96, e-38faa50b, e-15c7d7bc, e-53d0b702, e-7771aaa6 (2026-12-15)."

behavior:
  expected: "The session continues: the request is accepted and the model replies."
  actual: "Every later message of the session is refused with 400 until the operator deletes the tool round."
  impact: "A session becomes unusable on oMLX after one failed reply that called a tool. The Mistral API accepts the same request."
  workaround: "Delete the assistant tool-call message of the failed reply (its results go with it)."

analysis:
  root_cause: >
    The request holds user, assistant (tool_calls), tool, user. The
    Mistral-family chat templates leave out tool results and assistant
    messages with tool calls when they check that user and assistant
    alternate, so they see two user messages in a row. context.build
    adds no assistant message after an unanswered tool round, and
    _merged does not merge across a tool result.
  technical_notes: >
    The same check applies to the MISSING_RESULT placeholder of an
    interrupted reply (change-6f872f37), which is followed by an operator
    message in the same way. Not observed, pre-existing and outside this
    issue: when build summarises, the cut can leave an assistant message
    first after the system messages, which the same templates refuse.
  related_issues:
    - { issue_ref: "issue-0ba10345", relationship: "related" }

resolution:
  approach: "Requirements FR-01 to FR-03 in change-16b7d8f8."
  change_ref: "change-16b7d8f8"

traceability:
  design_refs: ["design-7d400678 v1.15"]
  change_refs: ["change-16b7d8f8", "change-0ba10345"]
  test_refs: ["report-7d400678-live-check-changes-e-d"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status closed: change-16b7d8f8 merged (a8d34d8) and verified (audit-16b7d8f8-verification-2026-12-17), remediated by change-c618f79d (73e7a17, audit-c618f79d-verification-2026-12-17), which also covers the assistant-first cut excluded in technical_notes (operator decision 2026-12-17); operator live check passed (report-7d400678-live-check-lc4-02). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
