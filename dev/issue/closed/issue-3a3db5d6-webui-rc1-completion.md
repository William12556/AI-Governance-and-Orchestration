Created: 2026 December 22

```yaml
issue_info:
  id: "issue-3a3db5d6"
  title: "Web GUI RC1: approved requirements of the Dashboard, Work items, the chat and tips that are not built"
  date: "2026-12-22"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-3a3db5d6"
    change_iteration: 1

source:
  origin: "code_review"
  test_ref: "Planner comparison of the screens with requirements-7d400678 v1.1 on 2026-12-22, before the combined RC1 live check"
  description: >
    RC1 is the full scope of requirements-7d400678 (FR-01 to FR-17). The
    comparison of the code with the requirements found parts that no batch
    built. report-9d647a8e §5.0 item 16 names several of them as parity
    elements left out; change-a4efecdd put that list out of scope without
    saying that they are approved requirements, and no audit raised them as
    findings.

affected_scope:
  components:
    - { name: "Dashboard", file_path: "ai/webui/src/plugins/dashboard/, ai/webui/src/services/status.py" }
    - { name: "Work items", file_path: "ai/webui/src/plugins/items/, ai/webui/src/services/items.py" }
    - { name: "shell and chat region", file_path: "ai/webui/static/" }
    - { name: "chat service", file_path: "ai/webui/src/chat/" }
    - { name: "GUI guide", file_path: "ai/webui/doc/guide-webui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.30 §5.2, §7.1, §8.2, §9.1, §11.0" }
  version: "main 19bd23a"

reproduction:
  steps:
    - "FR-08-01, FR-08-06: the Dashboard has no 'Summarise the project'."
    - "FR-08-05: the Dashboard has no list of recent GUI actions."
    - "FR-08-01, FR-08-04: the Planner card shows no load state; no notice names a planner or engine-role model that is not loaded."
    - "FR-08-02: Waiting for you leaves out pending commit messages, task-register entries, dispositions and audit indexes, and audits that need dispositions or closure. The sidebar has no badge."
    - "FR-01-07: a document proposal of the planner appears in the chat only; the context panel does not open it."
    - "FR-06-04, FR-06-05: the work item details have no 'Write with planner', no Start run and no related documents."
    - "FR-17-01: the controls of the title bar and of the chat region take no tips from the help texts."
    - "guide-webui.md §4.0 and §5.0 describe buttons that do not exist."
  frequency: "always"

behavior:
  expected: "Every requirement FR-01-01 to FR-17-05 is met, or its deferral is approved in the requirements."
  actual: "As listed."
  impact: "RC1 does not have its approved scope; the combined live check would report the gaps one by one."
  workaround: "None."

analysis:
  root_cause: "Work item 1c and change-e534ddb0 deferred the elements to a later increment, no later batch named them, and the reviews compared each change with its own scope instead of with the requirements."

resolution:
  approach: "change-3a3db5d6, with a comparison of all 109 functional requirements with the code as part of the implementation report."
  change_ref: "change-3a3db5d6"

traceability:
  design_refs: ["design-7d400678 v1.30"]
  change_refs: ["change-3a3db5d6"]
  test_refs: ["report-9d647a8e §5.0 item 16", "requirements-7d400678 v1.1"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-3a3db5d6 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
