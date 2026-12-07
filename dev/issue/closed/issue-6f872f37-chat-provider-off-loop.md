Created: 2026 December 7

```yaml
issue_info:
  id: "issue-6f872f37"
  title: "Provider construction blocks the GUI event loop; item session title lost after an index rebuild; unpaired tool call after an interrupted reply"
  date: "2026-12-07"
  status: "closed"  # change-6f872f37 verified 2026-12-07
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-6f872f37"
    change_iteration: 1

source:
  origin: "code_review"  # audit-e534ddb0-verification-2026-12-06 F-01, O-02, O-03
  description: >
    audit-e534ddb0 F-01 (low): Providers.provider() calls make_provider on
    the event loop (binding.py:193 in Providers._list, runner.py:257 in
    ChatService._run). For api_key_keychain it runs /usr/bin/security
    synchronously (up to 10 s), which blocks every route, the SSE stream
    and the poller; a failed lookup is not cached and repeats on every
    model list and reply. Partly misses FR-09 of change-e534ddb0.
    O-02: a rebuilt session index titles an item session with its uuid
    only, and create() returns the existing entry unchanged, so the work
    item title is never restored. O-03: a stop between an assistant
    message with tool calls and its tool results leaves an unpaired tool
    call in every later request, which some servers reject.

affected_scope:
  components:
    - { name: "provider binding", file_path: "ai/webui/src/chat/binding.py" }
    - { name: "reply runner", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py" }
    - { name: "request context", file_path: "ai/webui/src/chat/context.py" }
  designs:
    - { design_ref: "requirements-7d400678 FR-03" }
    - { design_ref: "design-7d400678 §5.2" }
  version: "main 14d4fc4"

behavior:
  expected: "Provider construction never blocks the event loop; a failed key lookup is not repeated on every request; an item session keeps its work item title; every tool call in a request has a result."
  actual: "See source.description."
  impact: "With a Keychain-backed provider (for example Mistral in GTach), the whole GUI can freeze for up to 10 s per model list or reply; cosmetic title loss; a possible provider error after an interrupted reply."
  workaround: "Use api_key_env instead of api_key_keychain; unlock the Keychain."

analysis:
  root_cause: "F-01: the two call sites of Providers.provider() are not moved to a thread, unlike the other blocking work of change-e534ddb0. O-02: create() does not update an existing entry. O-03: context.build passes the stored history through without checking that each tool call has a result."
  technical_notes: "Remediation round of change-e534ddb0 under governance P02.11 (one round)."

resolution:
  approach: "To be defined in change-6f872f37."
  change_ref: "change-6f872f37"

traceability:
  design_refs: ["requirements-7d400678 FR-03", "design-7d400678 §5.2"]
  change_refs: ["change-6f872f37", "change-e534ddb0"]

notes: "Operator approval of the remediation, including O-02 and O-03, 2026-12-07."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-07"
    changes: ["Status closed: change-6f872f37 implemented and merged (1b2b013) and verified (audit-6f872f37-verification-2026-12-07). Approver: operator, 2026-12-07"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
