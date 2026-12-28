Created: 2026 December 26

```yaml
issue_info:
  id: "issue-69f29917"
  title: "Propagation writes a quarantine folder outside ai/; release.sh refuses a release candidate"
  date: "2026-12-26"
  status: "closed"
  severity: "medium"
  type: "enhancement"
  iteration: 1
  coupled_docs:
    change_ref: "change-69f29917"
    change_iteration: 1

source:
  origin: "user_report"
  test_ref: ""
  description: >
    Operator decisions of 2026-11-27 and 2026-11-30: ai/deprecated/ replaces
    ai-local/, so that no AI-G&O files sit in a project outside ai/. The work
    was deferred until after the release. Operator decision of 2026-12-26: it
    becomes part of RC1.

affected_scope:
  components:
    - { name: "propagation", file_path: "bin/propagate.sh" }
    - { name: "layout migration", file_path: "bin/migrate-layout.sh" }
    - { name: "term migration", file_path: "bin/migrate-terms.py" }
    - { name: "release", file_path: "bin/release.sh" }
    - { name: "governance", file_path: "ai/governance/software-engineering/governance.md" }
  designs:
    - { design_ref: "governance P10.2, P10.6" }
  version: "main f439e77, governance 12.19"

reproduction:
  steps:
    - "Run bin/propagate.sh for a project whose ai/ holds a file that the framework does not have. The file is moved to <project-root>/ai-local/, outside ai/."
    - "The rule ai-local/ is in the .gitignore template of P10.2 only. In solax-modbus it was missing, and the folder was committed (49a7ebc; removed with bf59cf0; report-a2b5b289 Finding 1)."
    - "Run bin/release.sh v1.0.0-rc.1: 'version must be in format vX.Y.Z', although governance P00.13 allows pre-release versions."
  frequency: "always"

behavior:
  expected: "Propagation writes only inside ai/. The quarantine is ignored by git without an entry in the project's own .gitignore. A release candidate can be published and is marked as a pre-release."
  actual: "As listed."
  impact: "AI-G&O is not isolated from the project; retired framework files can reach the project's repository; RC1 cannot be published with the script."
  workaround: "Add ai-local/ to .gitignore by hand."

analysis:
  root_cause: "P10.6 (governance 10.3) placed the quarantine beside ai/, so that propagation finds only framework files and declared project files in ai/."

resolution:
  approach: "change-69f29917."
  change_ref: "change-69f29917"

traceability:
  design_refs: ["governance P10.2, P10.6, P00.13", "requirements-7d400678 DEP-03, OQ-03"]
  change_refs: ["change-69f29917"]
  test_refs: ["report-a2b5b289"]

version_history:
  - version: "1.0"
    date: "2026-12-26"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-69f29917 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
