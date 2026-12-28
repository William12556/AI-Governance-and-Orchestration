Created: 2026 December 20

```yaml
issue_info:
  id: "issue-f7120c1b"
  title: "Git commits take more than the selection through pathspec names; the worker can cancel an operator's Stop"
  date: "2026-12-20"
  status: "closed"
  severity: "medium"
  type: "bug"
  iteration: 1
  coupled_docs:
    change_ref: "change-f7120c1b"
    change_iteration: 1

source:
  origin: "audit"
  test_ref: "dev/audit/audit-4ada53af-verification-2026-12-20.md §8.0 F-01, F-02"
  description: >
    The verification audit of change-4ada53af (RC1 batch A) found F-01
    (medium, security-relevant): selected paths reach git as pathspecs, so a
    changed file named ':!x' makes a one-file commit take every change (probe
    P-1), and a file named '*.md' stages unselected files; and F-02 (low,
    security-relevant): STOP and STOPPED.md are not protected signal files,
    so the engine worker can delete an operator's STOP, stop its own run or
    plant the stop record. Stop condition not met; one remediation round
    (P02.11; dev/README.md §7.1 rule 3).

affected_scope:
  components:
    - { name: "git service", file_path: "ai/webui/src/services/git.py" }
    - { name: "write scope", file_path: "ai/core/src/scope.py" }
  designs:
    - { design_ref: "design-7d400678 v1.25 §7.7, §12.0" }
  version: "main 13d8ab3 and later"

reproduction:
  steps:
    - "F-01: modify a.md and b.md, create an untracked file named ':!zz', select only ':!zz' and commit; all three files are committed."
    - "F-02: during a run, a worker tool call deletes <state_dir>/STOP after the operator pressed Stop; the run continues."
  frequency: "always"

behavior:
  expected: "A commit contains exactly the selected files; the worker cannot write or delete STOP or STOPPED.md."
  actual: "As in reproduction."
  impact: "Unselected files, possibly secrets, are committed and then pushed; model output can defeat the operator's Stop."
  workaround: "Avoid such file names; use a terminal to stop the engine process."

analysis:
  root_cause: "F-01: git interprets the arguments after '--' as pathspecs, not literal paths. F-02: scope.SIGNAL_FILES predates the Stop marker."

resolution:
  approach: "change-f7120c1b, the remediation round of change-4ada53af."
  change_ref: "change-f7120c1b"

traceability:
  design_refs: ["design-7d400678 v1.25"]
  change_refs: ["change-f7120c1b", "change-4ada53af"]
  test_refs: ["audit-4ada53af-verification-2026-12-20"]

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-28"
    changes: ["Status closed: change-f7120c1b verified; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
