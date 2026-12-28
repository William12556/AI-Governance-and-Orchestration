Created: 2026 December 22

```yaml
issue_info:
  id: "issue-3da86f31"
  title: "The web GUI has no Settings screen"
  date: "2026-12-22"
  status: "closed"
  severity: "high"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-3da86f31"
    change_iteration: 1

source:
  origin: "requirement_change"  # RC1 plan, design-7d400678 §14.1 batch B2
  test_ref: "dev/reports/report-7d400678-rc1-coverage.md (FR-13)"
  description: >
    FR-13 (Settings) is implemented only in part: the chat drawer's Model tab
    writes the roles, the default planner and the context windows. The other
    keys of ai/config.yaml the GUI uses (gates, loop, readable paths, log
    patterns, test targets, port) are edited by hand. Sessions of completed
    work items cannot be rendered to the trace (FR-13-05), and there is no
    release check (FR-13-06). Operator decisions 2026-12-22: a rendered
    session holds messages and decisions, without the planner's reasoning and
    without tool results; B2 and the hardening batch are stacked in the
    session of change-6a18c2a1 and audited afterwards.

affected_scope:
  components:
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py" }
    - { name: "settings, trace and release services", file_path: "ai/webui/src/services/" }
    - { name: "new plugin", file_path: "ai/webui/src/plugins/settings/" }
    - { name: "chat runner and sessions", file_path: "ai/webui/src/chat/" }
  designs:
    - { design_ref: "design-7d400678 v1.27 §5.2, §7.11, §7.13, §9.1, §9.2, §14.1" }
  version: "main a7ef449 plus the session branch of change-6a18c2a1"

reproduction:
  steps:
    - "Start the web GUI in a downstream project; there is no Settings screen."
  frequency: "always"

behavior:
  expected: "A Settings screen with the ten tabs of FR-13-01, a draft saved with one validated write, trace rendering and a release check, as in requirements FR-13 and the prototype view vSettings."
  actual: "Most settings are edited in ai/config.yaml by hand."
  impact: "RC1 cannot be released."
  workaround: "Edit ai/config.yaml by hand; run bin/propagate.sh without a prior check."

analysis:
  root_cause: "Not yet built (design-7d400678 §14.1 batch B2)."

resolution:
  approach: "change-3da86f31 under the RC1 rules of dev/README.md §7.1."
  change_ref: "change-3da86f31"

traceability:
  design_refs: ["design-7d400678 v1.27"]
  change_refs: ["change-3da86f31"]
  test_refs: ["report-7d400678-rc1-coverage"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-3da86f31 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
