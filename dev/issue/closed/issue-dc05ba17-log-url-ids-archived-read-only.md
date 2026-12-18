Created: 2026 December 17

```yaml
issue_info:
  id: "issue-dc05ba17"
  title: "_log_url keeps credentials of a base_url without '//'; id patterns accept a trailing newline; archived sessions accept messages"
  date: "2026-12-17"
  status: "closed"
  severity: "medium"  # O-01 of audit-e7d4d183 is security-relevant
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-dc05ba17"
    change_iteration: 1

source:
  origin: "code_review"
  test_ref: "audit-e7d4d183-verification-2026-12-17 O-01; audit-d94195f2-verification-2026-12-17 O-02, O-03"
  description: >
    (a) audit-e7d4d183 O-01 (security-relevant, low, pre-existing since
    change-fede76db FR-05): _log_url keeps the userinfo and query of a
    base_url without '//' (urlsplit gives no netloc), so both DEBUG lines of
    the live context-window queries can log a password or token.
    (b) audit-d94195f2 O-02 (pre-existing): sessions.ID_PATTERN and
    UUID_PATTERN end with '$', which accepts a trailing newline; no file is
    reachable through it. (c) audit-d94195f2 O-03: the composer and the API
    accept messages and actions for an archived session, which stays
    archived and hidden. Operator decisions 2026-12-17: fix (a) and (b) now;
    an archived session is read-only until restored.

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js" }
  designs:
    - { design_ref: "design-7d400678 v1.20 §8.0, §9.1" }
  version: "main after the merge of audit-e7d4d183 and audit-d94195f2"

reproduction:
  steps:
    - "(a) base_url user:pw@127.0.0.1/v1 with DEBUG logging: both query DEBUG lines contain 'pw'."
    - "(b) sessions.valid_id('project\\n') is True."
    - "(c) Archive a session, open it from the Archived list and send a message: the reply runs; the session stays archived."
  frequency: "always"

behavior:
  expected: "No credential in any log line for any base_url form; ids with a trailing newline invalid; an archived session refuses messages and actions until restored."
  actual: "See source.description."
  impact: "A credential in a DEBUG log (a); latent id validation gap (b); hidden sessions keep changing (c)."
  workaround: "Write base_url with a scheme; restore a session before using it."

analysis:
  root_cause: "_log_url relies on urlsplit's netloc; '$' matches before a final newline; change-d94195f2 did not define the archived session's behaviour for sending."

resolution:
  approach: "Requirements FR-01 to FR-05 in change-dc05ba17."
  change_ref: "change-dc05ba17"

traceability:
  design_refs: ["design-7d400678 v1.20"]
  change_refs: ["change-dc05ba17", "change-fede76db", "change-d94195f2"]
  test_refs: ["audit-e7d4d183-verification-2026-12-17", "audit-d94195f2-verification-2026-12-17"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-dc05ba17 verified (audit-dc05ba17; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
