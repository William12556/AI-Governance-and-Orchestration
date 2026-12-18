Created: 2026 December 18

```yaml
issue_info:
  id: "issue-ad2cccfe"
  title: "_log_url logs a query or fragment credential that follows an '@' (no-netloc base_url)"
  date: "2026-12-18"
  status: "closed"
  severity: "medium"  # security-relevant low, treated as medium (P02.11)
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-ad2cccfe"
    change_iteration: 1

source:
  origin: "code_review"
  test_ref: "audit-ed2e387d-verification-2026-12-18 F-01"
  description: >
    change-ed2e387d FR-02 (as specified by the planner) cuts at the last '@'
    before the query and fragment. For a no-netloc base_url whose query or
    fragment holds '@', the text after it is logged at DEBUG:
    'omlx.local/v1?u=a@b&token=s3cret' gives 'b&token=s3cret' (the
    change-dc05ba17 order gave 'omlx.local/v1'). A userinfo holding '?' or
    '#' and a query holding '@' have the same shape, so no single cut order
    is safe for both. Remediation round of change-ed2e387d (P02.11).

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "tests", file_path: "tests/webui/test_webui_archived_review.py" }
  designs: []
  version: "main after the merge of audit-ed2e387d"

reproduction:
  steps:
    - "_log_url('omlx.local/v1?u=a@b&token=s3cret') returns 'b&token=s3cret'."
  frequency: "always (for that form)"

behavior:
  expected: "No credential in the log URL for any no-netloc form."
  actual: "The text after an '@' in the query or fragment is logged."
  impact: "A credential parameter in a DEBUG log line for a base_url urllib cannot open."
  workaround: "Write base_url in a valid form with '//'."

analysis:
  root_cause: "The planner's FR-02 specification fixed one cut order for an ambiguous shape."

resolution:
  approach: "Requirements FR-01 and FR-02 in change-ad2cccfe."
  change_ref: "change-ad2cccfe"

traceability:
  design_refs: []
  change_refs: ["change-ad2cccfe", "change-ed2e387d"]
  test_refs: ["audit-ed2e387d-verification-2026-12-18"]

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-ad2cccfe verified (audit-ad2cccfe; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
