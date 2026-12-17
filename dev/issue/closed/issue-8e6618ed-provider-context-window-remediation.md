Created: 2026 December 16

```yaml
issue_info:
  id: "issue-8e6618ed"
  title: "Remediation of change-0ba10345: key with a line break logged, bearer key sent on redirects, merged operator messages lost in summaries, template comments, surviving mutations"
  date: "2026-12-16"
  status: "closed"  # change-8e6618ed verified (audit-8e6618ed); live check 2026-12-17
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-8e6618ed"
    change_iteration: 1

source:
  origin: "code_review"  # verification audit of change-0ba10345
  test_ref: "dev/audit/audit-0ba10345-verification-2026-12-16.md §3.3, §4.0, §6.3 to §6.5"
  description: >
    The verification audit of change-0ba10345 found F-01 (medium), F-02
    (low, security-relevant, treated as medium), F-03 and F-04 (low) and
    F-05 (info). Operator decisions 2026-12-16: one remediation round
    (P02.11) covering F-01 to F-04 and the F-05 tests of the code it
    touches; the window-cache tests of F-05 go to dev/task.md; the
    Magistral-Small-2509 window stated in the documentation is 131,072.

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py" }
    - { name: "configuration template", file_path: "ai/engine/config.template.yaml" }
    - { name: "tests", file_path: "tests/engine/test_providers.py, tests/webui/" }
  designs:
    - { design_ref: "design-14e05e35 v1.35 §4.2" }
    - { design_ref: "design-7d400678 v1.14 §8.2" }
  version: "main 3af5885"

reproduction:
  prerequisites: "main 3af5885; a provider of kind openai_compatible."
  steps:
    - "F-01: api_key_env holding a key that ends in CR or LF; open the Model tab: two WARNING records 'Invalid header value b'Bearer <key>\\r'' hold the key (audit K4, K5, G3, G4)."
    - "F-02: a Models API endpoint that answers 302 to another host: the second host receives 'Authorization: Bearer <key>' (audit K3)."
    - "F-03: operator messages A and B in a row, then a long exchange; when the merged A+B entry is summarised only A's line remains (audit X1)."
    - "F-04: ai/engine/config.template.yaml lines 129 and 130 say the per-model entries override the live value."
    - "F-05: mutations M1, M3, R4, R6 and E2 survive (audit §4.0)."
  frequency: "Under the stated conditions"

behavior:
  expected: >
    No key in any log line for any key value; no request carries the key
    to a redirect target; every summarised operator message keeps its own
    line; the template states the FR-01 order; the touched code has tests
    that detect M1, M3, R4, R6 and E2.
  actual: "See reproduction.steps."
  impact: "Key exposure in the GUI's stderr; key sent to a third host; operator messages lost from the model's view in long sessions; misleading template."
  workaround: "Keys without trailing line breaks; endpoints without redirects."

analysis:
  root_cause: >
    (F-01) the failure text of query_models_api_context_window is
    str(exc); http.client's ValueError quotes the header in repr form,
    which the key replacement and redact() do not match. (F-02) the
    default urllib opener copies the Authorization header to any redirect
    target. (F-03) _merged keeps only the first event of a merged entry
    for summary_line. (F-04) two template comments were not reworded.
    (F-05) no test for those paths.
  technical_notes: "The OpenAI SDK's httpx client strips Authorization on cross-origin redirects; the engine reaches the query only after readiness, so F-01 occurs in the GUI."

resolution:
  approach: "Requirements FR-01 to FR-05 in change-8e6618ed."
  change_ref: "change-8e6618ed"

traceability:
  design_refs: ["design-14e05e35 v1.35", "design-7d400678 v1.14"]
  change_refs: ["change-8e6618ed", "change-0ba10345"]
  test_refs: ["audit-0ba10345-verification-2026-12-16"]

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status closed: change-8e6618ed merged (f8074d1), verified (audit-8e6618ed-verification-2026-12-16, no findings) and passed the operator live check (report-7d400678-live-check-changes-e-d). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
