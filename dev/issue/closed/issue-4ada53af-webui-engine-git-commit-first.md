Created: 2026 December 19

```yaml
issue_info:
  id: "issue-4ada53af"
  title: "The web GUI has no Engine or Git screen, the engine has no Stop, and approvals cannot commit first"
  date: "2026-12-19"
  status: "closed"
  severity: "high"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-4ada53af"
    change_iteration: 1

source:
  origin: "requirement_change"  # RC1 plan, operator decisions 2026-12-18 and 2026-12-19
  test_ref: "dev/reports/report-7d400678-rc1-coverage.md §3.0 (FR-07, FR-09, FR-12)"
  description: >
    RC1 is the full scope of requirements-7d400678 v1.1. The coverage review
    of 2026-12-19 found that FR-09 (Engine) and FR-12 (Git) are not
    implemented, that the engine has no Stop (DEP-01), and that
    "Commit documents, then approve" (FR-07-03) is missing. The approval-flow
    findings deferred from change-81d5b289 (audit-81d5b289 F-01, F-02;
    report-81d5b289 O-06, O-07) are to be taken up with commit-first.
    design-7d400678 v1.24 §14.1 assigns all of this to batch A, wave 1.

affected_scope:
  components:
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py" }
    - { name: "approvals and reviews", file_path: "ai/webui/src/services/approvals.py, ai/webui/src/chat/reviews.py" }
    - { name: "chat proposals and tools", file_path: "ai/webui/src/chat/" }
    - { name: "new plugins", file_path: "ai/webui/src/plugins/engine/, ai/webui/src/plugins/git/" }
  designs:
    - { design_ref: "design-7d400678 v1.24 §5.2, §7.4, §7.5, §7.7, §7.13, §8.3, §8.4, §12.0, §14.1, §14.2" }
  version: "main after the commit of the RC1 plan (requirements v1.1, design v1.24)"

reproduction:
  steps:
    - "Start the web GUI in a downstream project; the sidebar has Dashboard, Work items and Documents only."
    - "Open a review card for a stage whose documents are uncommitted; only approval without commit is offered."
  frequency: "always"

behavior:
  expected: "Engine and Git screens as specified in requirements FR-09 and FR-12 and the prototype views vEngine and vGit; an engine Stop that keeps the run state; commit-first approvals."
  actual: "Engine runs are started and reset only through engine-mcp or a terminal; there is no Stop, no run history, no gate table, no commit or push in the GUI, and approvals record uncommitted documents as they are."
  impact: "The GUI is not the single point of access required by requirements-7d400678 §1.0; RC1 cannot be released."
  workaround: "Use engine-mcp, a terminal and git outside the GUI."

analysis:
  root_cause: "Increment 3 of design-7d400678 §14.0 was spent on approval and review fixes (changes 81d5b289, 94f50b11, 9796bd57); its engine and git scope was not built."

resolution:
  approach: "Batch A of the RC1 plan, change-4ada53af, under the RC1 rules of dev/README.md §7.1."
  change_ref: "change-4ada53af"

traceability:
  design_refs: ["design-7d400678 v1.24"]
  change_refs: ["change-4ada53af"]
  test_refs: ["report-7d400678-rc1-coverage"]

version_history:
  - version: "1.0"
    date: "2026-12-19"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-4ada53af verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
