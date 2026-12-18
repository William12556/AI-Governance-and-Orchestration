Created: 2026 December 18

```yaml
issue_info:
  id: "issue-ed2e387d"
  title: "open_review writes to an archived session; _log_url residual for malformed base_url forms; composer disabled style; stale test docstring"
  date: "2026-12-18"
  status: "closed"
  severity: "medium"  # O-01 is security-relevant
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-ed2e387d"
    change_iteration: 1

source:
  origin: "code_review"
  test_ref: "audit-dc05ba17-verification-2026-12-18 F-01, O-01, O-04, O-05"
  description: >
    F-01 (low): design §9.1 v1.21 says requests that write to an archived
    session are refused with 409; open_review appends a review event (and a
    later view a supersede event), and change_profile rename or delete
    appends a settings event. O-01 (security-relevant, pre-existing, reduced
    by change-dc05ba17): _log_url keeps a credential at DEBUG for a base_url
    without a netloc whose userinfo holds an unencoded '/', '?' or '#', and
    for 'scheme:/'. O-04: a disabled composer text area looks enabled (no
    :disabled rule). O-05: the module docstring of
    tests/webui/test_webui_load_error_log.py is stale. Operator decision
    2026-12-18: one final small bundle before the combined live check.

affected_scope:
  components:
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "styles", file_path: "ai/webui/static/app.css" }
    - { name: "tests", file_path: "tests/webui/test_webui_load_error_log.py" }
  designs:
    - { design_ref: "design-7d400678 v1.21 §9.1" }
  version: "main after the merge of audit-dc05ba17"

reproduction:
  steps:
    - "F-01: archive the session of a closed work item, reopen the item, POST /api/reviews: 201, a review event is appended."
    - "O-01: base_url 'user:pa?ss@127.0.0.1/v1' with DEBUG logging: the DEBUG lines hold 'user:pa'."
  frequency: "always (for those states and forms)"

behavior:
  expected: "An archived session is not written except by the stated exceptions; no credential in any log line for any base_url form; a disabled composer looks disabled."
  actual: "See source.description."
  impact: "Hidden session changes (F-01); a credential fragment in a DEBUG log for an unusable base_url (O-01); unclear composer state (O-04)."
  workaround: "Restore before opening a review; write base_url in a valid form."

analysis:
  root_cause: "change-dc05ba17 covered _begin, _act and settings only; FR-01 cut the query before the last '@'."

resolution:
  approach: "Requirements FR-01 to FR-05 in change-ed2e387d."
  change_ref: "change-ed2e387d"

traceability:
  design_refs: ["design-7d400678 v1.21"]
  change_refs: ["change-ed2e387d", "change-dc05ba17"]
  test_refs: ["audit-dc05ba17-verification-2026-12-18"]

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-ed2e387d verified with its remediation round change-ad2cccfe (audit-ed2e387d, audit-ad2cccfe; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
