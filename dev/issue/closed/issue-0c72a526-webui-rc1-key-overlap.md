Created: 2026 December 23

```yaml
issue_info:
  id: "issue-0c72a526"
  title: "Web GUI RC1: findings of audit-9981cccd, a piece of a key in error text and a linked audit index"
  date: "2026-12-23"
  status: "closed"
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-0c72a526"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-9981cccd F-01, F-02"
  description: >
    The verification audit of change-9981cccd found two low findings that the
    change introduced. F-01 is security-relevant and keeps the release gate
    open (dev/README.md §7.0 item 2).

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py" }
  designs:
    - { design_ref: "design-ael-orchestrator §5.8" }
  version: "main d0c4a44"

reproduction:
  steps:
    - "F-01: base_url with ?key=KEYID123, secret key KEYID123.SECRETdummy, and a server that answers 'Incorrect API key=KEYID123.SECRETdummy': the text 'API-KEY-REDACTED.SECRETdummy' reaches the engine log, BLOCKED.md, the console and the GUI."
    - "F-02: an audit run with audit-index.md as a link to an index with open items, and a reviewer that answers SHIP: the run ends with SHIP; at 690be9e the coverage check refused it."
  frequency: "always"

behavior:
  expected: "No piece of a key in an error text; no SHIP of an audit run whose index the engine cannot check."
  actual: "As listed."
  impact: "F-01 needs the beginning of the key in base_url and a server that repeats the key directly after the same characters."
  workaround: "No part of a key, its id included, in base_url."

analysis:
  root_cause: "F-01: prompt-9981cccd asked for one pass, longest first. That order decides only between matches that begin at the same character, so a match that begins earlier and ends inside the key hides the key. F-02: the scope lock and the coverage check read 'no items' as 'nothing to check', also when the file exists but is not read."

resolution:
  approach: "change-0c72a526."
  change_ref: "change-0c72a526"

traceability:
  design_refs: ["design-7d400678 v1.31", "design-ael-orchestrator"]
  change_refs: ["change-0c72a526", "change-9981cccd"]
  test_refs: ["audit-9981cccd-verification-2026-12-23"]

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-0c72a526 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
