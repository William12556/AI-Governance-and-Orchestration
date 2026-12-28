Created: 2026 December 21

```yaml
issue_info:
  id: "issue-250201d5"
  title: "Remediation of change-9d647a8e: review card test line, symlinked guides, openSession with session ids"
  date: "2026-12-21"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-250201d5"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-9d647a8e-verification-2026-12-21 F-01, F-02, O-01"
  description: >
    audit-9d647a8e: stop condition not met. F-01 (medium): the acceptance
    review card in the chat does not state the latest test result; only the
    Dashboard entry does (FR-15-08, FR-07-05). F-02 (low, security-relevant):
    guide_files follows symlinks, so a link in a guide folder to any file is
    listed and served by GET /api/help/guide and read_guide. O-01: batch B1
    (change-af917615) opens sessions with api.openSession(<session id>), but
    C2's api.openSession accepts only 'project', 'new' or a work item uuid.

affected_scope:
  components:
    - { name: "chat review card", file_path: "ai/webui/static/chat.js" }
    - { name: "item activity route", file_path: "ai/webui/src/plugins/items/routes.py" }
    - { name: "guide discovery", file_path: "ai/webui/src/chat/tools.py (guide_files)" }
    - { name: "shell api", file_path: "ai/webui/static/app.js" }
  designs:
    - { design_ref: "design-7d400678 v1.26 §7.4, §7.12, §14.2" }
  version: "main 707af5a"

reproduction:
  steps:
    - "F-01: open Review and approve for an acceptance stage of an item with a test run; the chat card shows no test result."
    - "F-02: ln -s /etc/hosts ai/webui/doc/x.md; GET /api/help/guide?name=x.md returns the file."
    - "O-01: api.openSession('new-1a2b3c4d') posts {kind: item, uuid: 'new-1a2b3c4d'} and is refused."
  frequency: "always"

behavior:
  expected: "FR-15-08 met on the chat card; only regular guide files inside the guide folders served; openSession opens existing sessions by id."
  actual: "As described."
  impact: "RC1 acceptance requirement unmet; file disclosure through a symlink; B1 screens open no session."
  workaround: "None."

analysis:
  root_cause: "prompt-9d647a8e restricted chat/ to tools.py (F-01); is_file() follows links (F-02); openSession interface defined without session ids (O-01)."

resolution:
  approach: "change-250201d5, one remediation round (dev/README.md §7.1 rule 3)."
  change_ref: "change-250201d5"

traceability:
  design_refs: ["design-7d400678 v1.26"]
  change_refs: ["change-9d647a8e", "change-250201d5"]
  test_refs: ["audit-9d647a8e-verification-2026-12-21"]

version_history:
  - version: "1.0"
    date: "2026-12-21"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-250201d5 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
