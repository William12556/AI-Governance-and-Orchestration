Created: 2026 December 22

```yaml
issue_info:
  id: "issue-a0ffeb1d"
  title: "Web GUI RC1 hardening, services and engine: deferred findings of batches A, B1, C1 and C2, and the macOS test failures"
  date: "2026-12-22"
  status: "closed"
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-a0ffeb1d"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "audit-4ada53af F-03 to F-07, F-08 to F-11; audit-f7120c1b F-01, F-02; audit-c33c9452 F-05 to F-08, F-11, O-01; audit-6a770fc6 F-01, F-02; audit-250201d5 F-02; audit-af917615 F-03, F-04, F-05, F-09, O-04, O-07, D-07; macOS suite 2026-12-20"
  description: >
    The RC1 rules defer low findings to the hardening batch. Two of them are
    security-relevant and block the release (dev/README.md §7.0 item 2):
    audit-6a770fc6 F-01 (a readable path that is a link admits its target)
    and audit-250201d5 F-02 (a guide replaced by a link after discovery is
    read). Twelve tests fail on macOS, which also blocks the release.
    Planner analysis of the macOS failures, 2026-12-22: (1) eleven tests read
    the log through caplog, which needs the logger 'engine' to propagate.
    orchestrator.setup_logging sets propagate to False for the whole process.
    A test that runs the engine in the process without restoring it (on the
    Mac the live oMLX tests run; on Linux they are skipped) leaves caplog
    empty for every later test. This fits all observations (they pass alone,
    fail in the full suite, and pass on Linux); it is not proven. (2)
    test_d2_run_git_env calls printenv with three names; macOS's printenv
    prints only the first.

affected_scope:
  components:
    - { name: "web GUI services", file_path: "ai/webui/src/services/" }
    - { name: "chat runner, proposals, tools", file_path: "ai/webui/src/chat/" }
    - { name: "engine and Git plugins", file_path: "ai/webui/src/plugins/engine/, ai/webui/src/plugins/git/" }
    - { name: "engine control and orchestrator", file_path: "ai/core/src/engine_control.py, ai/engine/src/orchestrator.py" }
    - { name: "test fixtures", file_path: "tests/" }
  designs:
    - { design_ref: "design-7d400678 v1.27 §6.0, §7.4 to §7.10, §12.0" }
  version: "main a7ef449 plus the session branch after change-3da86f31"

reproduction:
  steps:
    - "See the named audits for each finding."
    - "macOS: python3 -m pytest tests/core tests/engine tests/webui -q on the operator's Mac: 12 failures."
  frequency: "always"

behavior:
  expected: "No open security-relevant finding; the suite passes on macOS; the deferred lows of the services are closed."
  actual: "As listed."
  impact: "The release gate of dev/README.md §7.0 is not met."
  workaround: "None."

analysis:
  root_cause: "Deferred under dev/README.md §7.1 rule 4; the macOS failures come from test isolation and a platform difference of printenv."

resolution:
  approach: "change-a0ffeb1d, hardening batch part 1 (dev/README.md §7.1)."
  change_ref: "change-a0ffeb1d"

traceability:
  design_refs: ["design-7d400678 v1.27"]
  change_refs: ["change-a0ffeb1d"]
  test_refs: ["audit-4ada53af-verification-2026-12-20", "audit-f7120c1b-verification-2026-12-20", "audit-c33c9452-verification-2026-12-19", "audit-6a770fc6-verification-2026-12-20", "audit-250201d5-verification-2026-12-21", "audit-af917615-verification-2026-12-21"]

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-a0ffeb1d verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
