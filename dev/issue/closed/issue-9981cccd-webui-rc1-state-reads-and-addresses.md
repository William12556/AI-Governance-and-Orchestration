Created: 2026 December 23

```yaml
issue_info:
  id: "issue-9981cccd"
  title: "Web GUI RC1: findings of audit-ee853b77 that block the release gate"
  date: "2026-12-23"
  status: "closed"
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-9981cccd"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-ee853b77 F-01 to F-03, O-01, O-03, O-06, O-07"
  description: >
    The joint verification audit of change-3a3db5d6 and change-ee853b77 found
    three low findings, two of them security-relevant (F-02, F-03), and
    related older observations.

affected_scope:
  components:
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py, gates.py" }
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "planner chat, oMLX admin client", file_path: "ai/webui/src/chat/runner.py, omlx_admin.py" }
  designs:
    - { design_ref: "design-7d400678 v1.31 §6.0, §9.1" }
  version: "main 82f7ebb"

reproduction:
  steps:
    - "F-02: BLOCKED.md, audit-report.md, audit-index.md or, with loop.log_archive_dir, an earlier log as a link: the engine writes the target's text into its log or into a regular file that the GUI shows."
    - "O-03: review-feedback.txt, task.md, work-summary.txt, audit-index.md or audit-report.md as a link: the target's text can reach a request to the worker or the reviewer."
    - "Found by the planner while scoping: the first line of a linked STOP is taken as the requester and shown on the Engine screen; gates.py reads work-summary.txt through a link; the engine appends to BLOCKED.md and work-summary.txt through a link."
    - "F-03, O-01: a base_url with a ';' parameter or a query, and an error text that repeats the request path: the parameter or query appears in the engine log, in BLOCKED.md, on the console, on the Engine screen or in the chat. For kind anthropic every HTTP error does this."
    - "F-01: one oMLX model list of the form {\"models\": 5}: GET /api/chat/bound answers 500 until the configuration changes, a model is loaded or unloaded, or the GUI restarts; the same as long as ai/config.yaml has keys of different types in one mapping. O-06: GET /api/chat/model answers 500 for such a list."
  frequency: "always"

behavior:
  expected: "No security-relevant finding is open (dev/README.md §7.0 item 2)."
  actual: "As listed."
  impact: "The release gate is not met. F-02 needs a link made by project code; F-03 needs a credential in an unusual part of base_url."
  workaround: "No credential in any part of base_url."

analysis:
  root_cause: "The engine has no common function for reading its state files, and the messages about providers were cleaned one by one instead of in the function that every error text passes."

resolution:
  approach: "change-9981cccd."
  change_ref: "change-9981cccd"

traceability:
  design_refs: ["design-7d400678 v1.31"]
  change_refs: ["change-9981cccd", "change-ee853b77", "change-3a3db5d6"]
  test_refs: ["audit-ee853b77-verification-2026-12-23"]

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-9981cccd verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
