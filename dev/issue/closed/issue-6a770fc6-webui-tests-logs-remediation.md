Created: 2026 December 20

```yaml
issue_info:
  id: "issue-6a770fc6"
  title: "Tests runner records a false pass on long output lines; Logs screen escapes CON-06 through links"
  date: "2026-12-20"
  status: "closed"
  severity: "high"
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-6a770fc6"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "dev/audit/audit-c33c9452-verification-2026-12-19.md §8.0 F-01 to F-04"
  description: >
    The verification audit of change-c33c9452 (RC1 batch C1) found:
    F-01 (high) an output line over 64 KiB ends a test run with status pass,
    no exit code and the process group still running; F-02 (medium,
    security-relevant) a symbolic link inside the project lets the Logs
    screen read any project file, for example a git-ignored .env (CON-06);
    F-03 (low, security-relevant) a targets entry with a leading '@' reaches
    pytest, which reads arguments from that file; F-04 (low,
    security-relevant) the fixed-part rule of log patterns splits on '\',
    the glob does not. Stop condition not met; one remediation round
    (P02.11; dev/README.md §7.1 rule 3).

affected_scope:
  components:
    - { name: "test runner service", file_path: "ai/webui/src/services/tests.py" }
    - { name: "log service", file_path: "ai/webui/src/services/logs.py" }
  designs:
    - { design_ref: "design-7d400678 v1.25 §6.0, §7.8, §7.10" }
  version: "main after the merge of change-c33c9452 (24f5134)"

reproduction:
  steps:
    - "F-01: a test target whose run command prints a 70,000-byte line, then sleeps and exits 1; the record reads pass and the process keeps running."
    - "F-02: logs/x.log is a link to ../.env with readable_paths [logs/] and log_patterns ['logs/*.log']; the Logs screen shows .env."
    - "F-03: targets entry '@args' with a project file '@args'; pytest reads arguments from 'args'."
    - "F-04: pattern 'logs\\y.txt' lists a project-root file of that name under a logs/ root."
  frequency: "always"

behavior:
  expected: "Any runner failure gives status error after the process group is ended; only files whose real path lies below an allowed root are listed; targets cannot be options or argument files; the fixed-part rule and the glob agree."
  actual: "As in reproduction."
  impact: "False test results that feed the Outcome step and T05 proposals; orphaned processes; disclosure of project files outside the CON-06 allowed paths, which can reach the planner provider."
  workaround: "None in the GUI."

analysis:
  root_cause: "F-01: asyncio StreamReader.readline raises ValueError above its 64 KiB limit and only TimeoutError is handled. F-02: containment checks the project root, not the admitting root. F-03: only a leading '-' is refused. F-04: _segments splits on both separators."

resolution:
  approach: "change-6a770fc6, the remediation round of change-c33c9452."
  change_ref: "change-6a770fc6"

traceability:
  design_refs: ["design-7d400678 v1.25"]
  change_refs: ["change-6a770fc6", "change-c33c9452"]
  test_refs: ["audit-c33c9452-verification-2026-12-19"]

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-6a770fc6 verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
