Created: 2026 November 30

```yaml
issue_info:
  id: "issue-8df7d823"
  title: "Checkers report findings on closed documents, which are immutable and cannot be acted on"
  date: "2026-11-30"
  status: "closed"  # change-8df7d823 verified 2026-11-30
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-8df7d823"
    change_iteration: 1

source:
  origin: "user_report"  # propagation pre-check 2026-11-18; operator decisions 2026-11-18 and 2026-11-30
  description: >
    linter.py and protocol_checker.py check every governance document in
    the workspace, including the documents in closed/ directories. Closed
    documents are immutable (governance P00.14.6), so their findings can
    never be acted on, and in the downstream test projects they hide the
    findings on active documents. dev/task.md row "First change after the
    freeze: exclude closed documents from checker findings" (operator
    decision 2026-11-18). Operator decision 2026-11-30: closed documents
    are not checked at all; no count of skipped findings and no option to
    include them.

affected_scope:
  components:
    - { name: "linter", file_path: "ai/engine/src/linter.py" }
    - { name: "protocol checker", file_path: "ai/engine/src/protocol_checker.py" }
  designs:
    - { design_ref: "governance Appendix A.5 (checker rules for closed/)" }
    - { design_ref: "governance P00.14.6 (closed documents are immutable)" }
  version: "main 3993b26; governance 12.14"

reproduction:
  prerequisites: "main 3993b26; GTach at the state of 2026-11-30"
  steps:
    - "python3 ai/engine/src/linter.py <GTach>/ai/workspace"
    - "python3 ai/engine/src/protocol_checker.py <GTach>/ai/workspace"
    - "Filter the ERROR lines by '/closed/'"
  frequency: "always"
  error_output: >
    linter.py: 107 errors (99 yaml, 5 structure, 3 coupling), all on
    documents in closed/. protocol_checker.py: 214 errors (111 lifecycle,
    98 status_consistency, 4 bidirectional, 1 one_to_one), all on
    documents in closed/. Active documents: 0 errors. On dev/: 0 errors,
    118 and 20 warnings, mostly on closed records.

behavior:
  expected: >
    A document in closed/ is not checked and produces no finding. Closed
    documents still resolve as reference targets of active documents. A
    finding about a pair of documents is reported only if at least one of
    the pair is active, and on an active document of the pair. Findings on
    active documents are unchanged.
  actual: >
    Every check runs on closed documents. Some findings on closed
    documents are downgraded to WARN with ' (closed record)' (unparsable
    YAML in linter.py; prompt self-containment in protocol_checker.py);
    all other checks keep their severity, so closed records produce
    errors.
  impact: >
    The checkers' error counts in downstream projects consist of findings
    nobody may fix, which hides findings on active documents and makes
    the release check of dev/README.md §7.0 meaningless for downstream
    use. Workaround during the freeze: filter the output with
    grep -v '/closed/'.
  workaround: "grep -v '/closed/' on the checker output"

environment:
  os: "platform-independent"

analysis:
  root_cause: >
    Line numbers at main 3993b26. linter.run (:520-566) walks every .md
    file and runs check_naming, check_structure, check_links, check_yaml
    and, in the second pass, check_coupling on each, with no test for
    closed/; only check_yaml marks a parse failure in closed/ as WARN
    (:352-367). protocol_checker.load_workspace (:124-169) loads closed
    documents with in_closed set, and run (:408-420) applies all six
    checks to them; only check_prompt_self_contained (:368-406) uses
    in_closed to downgrade, and check_lifecycle_placement (:335-366)
    requires terminal statuses in closed/, which historic records often
    do not carry.
  technical_notes: >
    Closed documents must still be loaded: an active document may
    reference a closed one (linter check_coupling uses doc_index; the
    protocol checks look partners up by id). Pair findings are attached to
    one document of the pair today (for example the target of a missing
    back-reference, or the issue of an inconsistent pair), which may be
    the closed one. closed/ is judged on the path below the workspace
    directory (change-9377f9b9), so a directory named closed above the
    workspace, or a name containing 'closed', does not count.

resolution:
  approach: "To be defined in change-8df7d823."
  change_ref: "change-8df7d823"

traceability:
  design_refs: ["governance Appendix A.5", "governance P00.14.6"]
  change_refs: ["change-8df7d823"]

notes: "dev/task.md row 'First change after the freeze'; propagation pre-check of 2026-11-18 (GTach 107 linter and 214 protocol-checker errors, solax-modbus 15 protocol-checker errors, all on closed documents); counts re-measured on GTach 2026-11-30."

version_history:
  - version: "1.0"
    date: "2026-11-30"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-11-30"
    changes: ["Status resolved: change-8df7d823 implemented and merged (6f1c570); verification audit open"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status closed: change-8df7d823 verified (audit-8df7d823-verification-2026-11-30). Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
