Created: 2026 December 17

```yaml
issue_info:
  id: "issue-c618f79d"
  title: "Remediation of change-16b7d8f8: a summarised request can start the counted messages with an assistant message; two test gaps"
  date: "2026-12-17"
  status: "closed"  # change-c618f79d verified (audit-c618f79d); live check 2026-12-17
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-c618f79d"
    change_iteration: 1

source:
  origin: "code_review"  # verification audit of change-16b7d8f8
  test_ref: "dev/audit/audit-16b7d8f8-verification-2026-12-17.md §4.2, §5.0, §6.0, §8.0, §11.0"
  description: >
    The verification audit of change-16b7d8f8 found F-01 (medium): when
    build summarises, the cut can stop on the assistant tool-call message
    of an unanswered round; the request then holds assistant (tool call),
    tool, NO_REPLY, user, and the Mistral alternation rule counts NO_REPLY
    first and refuses it. At 0b23876 the same request passed. F-02 (info):
    no test has two unanswered rounds (A9 survives), and
    test_e7_tool_message_prevents_merge no longer isolates _merged (A7).
    Operator decision 2026-12-17: one remediation round (P02.11) that also
    covers the pre-existing case excluded by change-16b7d8f8 (audit O-07):
    a cut that leaves a plain assistant message, or an answered round's
    tool-call message, first.

affected_scope:
  components:
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py" }
    - { name: "tests", file_path: "tests/webui/" }
  designs:
    - { design_ref: "design-7d400678 v1.16 §8.2" }
  version: "main after the merge of audit-16b7d8f8"

reproduction:
  prerequisites: "main a8d34d8; the alternation rule of tests/webui/test_webui_chat_alternation.py (mistral_alternation)."
  steps:
    - "F-01 (P1): events user (2,000 characters), assistant with a tool call, its result, error, user; build with window 600: the request after the system messages is assistant (tc), tool, NO_REPLY, user and fails the rule (audit §6.1)."
    - "O-07 (P2): user (2,000 characters), assistant, user; window 600: assistant, user; fails the rule."
    - "O-07 (P3): user (2,000 characters), assistant (tc), tool, assistant, user; window 600: fails the rule."
    - "F-02: mutation A9 (placeholder after the first unanswered round only) and A7 (_merged across a tool round) survive test_e7 (audit §5.0)."
  frequency: "Under the stated conditions"

behavior:
  expected: "After any cut the first message the alternation rule counts is an operator message; the request passes the rule whenever the uncut history does."
  actual: "See reproduction.steps."
  impact: "A long session on an oMLX Mistral-family model is refused ('roles must alternate') once the cut stops on an assistant message; a retry does not recover (audit §6.2)."
  workaround: "Delete the tool-call message, or the messages before it."

analysis:
  root_cause: >
    The cut loop in build steps one entry at a time and then past tool and
    NO_REPLY entries only, so it can stop on any assistant entry. Since
    change-16b7d8f8, an assistant tool-call entry of an unanswered round is
    followed by NO_REPLY, which the rule counts first.
  technical_notes: "Remedy proposed by the audit: the cut stops only on an operator entry. A session whose first visible message is not an operator message (cut 0) is outside this issue."
  related_issues:
    - { issue_ref: "issue-16b7d8f8", relationship: "related" }

resolution:
  approach: "Requirements FR-01 to FR-03 in change-c618f79d."
  change_ref: "change-c618f79d"

traceability:
  design_refs: ["design-7d400678 v1.16"]
  change_refs: ["change-c618f79d", "change-16b7d8f8"]
  test_refs: ["audit-16b7d8f8-verification-2026-12-17"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status closed: change-c618f79d merged (73e7a17), verified (audit-c618f79d-verification-2026-12-17; F-01 info to dev/task.md) and passed the operator live check (report-7d400678-live-check-lc4-02). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
