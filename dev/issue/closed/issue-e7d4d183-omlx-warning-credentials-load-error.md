Created: 2026 December 17

```yaml
issue_info:
  id: "issue-e7d4d183"
  title: "oMLX WARNING line can log base_url credentials; Load or Unload failure text lost on a Model tab redraw"
  date: "2026-12-17"
  status: "closed"
  severity: "medium"  # O-02 is security-relevant
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-e7d4d183"
    change_iteration: 1

source:
  origin: "code_review"
  test_ref: "audit-fede76db-verification-2026-12-17 §6.1, §6.2, §8.0 F-01, §9.0 O-01, O-02"
  description: >
    O-02 (security-relevant, pre-existing): query_omlx_context_window logs
    str(exc) at WARNING. With base_url http://user:<password>@host/v1 (no
    port) the text holds the password (http.client InvalidURL 'nonnumeric
    port'); with a scheme-less base_url it holds the full URL including a
    query token. F-01 (low, introduced by change-fede76db FR-01): Load and
    Unload in the Model tab do not run through runBusy, so a redraw during
    the request (engine state event, reply of the open session) detaches the
    section and the failure text is written to detached elements. O-01
    (pre-existing): after a failed action the captured Load button is
    re-enabled under the stale drawn state. Operator decision 2026-12-17:
    one small change for O-02 and F-01.

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "chat settings drawer", file_path: "ai/webui/static/chat-settings.js" }
  designs:
    - { design_ref: "design-7d400678 v1.18 §8.1 (no text change)" }
  version: "main after the merge of audit-fede76db"

reproduction:
  steps:
    - "O-02: set providers.<omlx>.base_url to http://user:secret@omlx.local/v1 and open the Model tab or start an engine run; the WARNING line holds 'secret'."
    - "F-01: start a Load that fails after a delay; during the delay an engine state event or a reply of the open session arrives; no error text is shown."
  frequency: "always (O-02 for those base_url forms); intermittent (F-01)"

behavior:
  expected: "No credential of base_url in any log line; a failed Load or Unload shows its error text after any redraw."
  actual: "See source.description."
  impact: "A password or token in the engine run log and the GUI log (O-02); the operator does not see why a Load failed (F-01)."
  workaround: "Do not put credentials in base_url; reopen the drawer and retry the Load."

analysis:
  root_cause: "The oMLX WARNING line was not included in change-8e6618ed FR-01; run() predates runBusy and keeps its error in elements a redraw replaces."

resolution:
  approach: "Requirements FR-01 to FR-03 in change-e7d4d183."
  change_ref: "change-e7d4d183"

traceability:
  design_refs: ["design-7d400678 v1.18"]
  change_refs: ["change-e7d4d183", "change-fede76db", "change-8e6618ed"]
  test_refs: ["audit-fede76db-verification-2026-12-17"]

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Closed: change-e7d4d183 verified (audit-e7d4d183; live check report-7d400678-live-check-five-changes)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
