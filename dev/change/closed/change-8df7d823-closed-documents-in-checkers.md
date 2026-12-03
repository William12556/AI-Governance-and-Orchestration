Created: 2026 November 30

```yaml
change_info:
  id: "change-8df7d823"
  title: "Checkers skip closed documents; closed documents remain reference targets"
  date: "2026-11-30"
  status: "verified"  # operator approval 2026-11-30; implemented 2026-11-30 (6f1c570); verified 2026-11-30 (audit-8df7d823)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-8df7d823"
    issue_iteration: 1
    prompt_ref: "prompt-8df7d823"

source:
  type: "issue"
  reference: "issue-8df7d823"
  description: "dev/task.md row 'First change after the freeze'; operator decisions 2026-11-18 and 2026-11-30."

scope:
  summary: >
    (A) linter.py and protocol_checker.py report no finding on a document
    in closed/, judged on the path below the workspace directory. (B)
    Closed documents are still read, without checks, as reference targets:
    linter's doc_index and the protocol checker's lookups by id include
    them. (C) A finding about a pair of documents (bidirectional,
    one_to_one, status_consistency) is reported only if at least one
    document of the pair is active, and on an active document of the pair;
    the message text is unchanged. (D) The special handling of closed
    records — WARN with ' (closed record)' for unparsable YAML in
    linter.py and for prompt self-containment in protocol_checker.py — is
    removed, since closed documents are no longer checked. (E) Governance
    Appendix A.5 is amended (version 12.15) by the planner after review.
  affected_components:
    - { name: "linter", file_path: "ai/engine/src/linter.py", change_type: "modify" }  # A, B, D
    - { name: "protocol checker", file_path: "ai/engine/src/protocol_checker.py", change_type: "modify" }  # A, B, C, D
    - { name: "tests", file_path: "tests/engine/test_linter.py, tests/engine/test_protocol_checker.py", change_type: "modify" }
    - { name: "governance", file_path: "ai/governance/software-engineering/governance.md", change_type: "modify" }  # planner after review: Appendix A.5, version 12.15
    - { name: "manifest", file_path: "ai/governance/software-engineering/manifest.yaml", change_type: "modify" }  # planner after review: model.version 12.15
  affected_designs:
    - { design_ref: "governance Appendix A.5", sections: ["closed/ rules of linter.py and protocol_checker.py"] }
  out_of_scope:
    - "Audit archives without a Version History section (dev/task.md post-release backlog, propagation pre-check 2026-11-18)"
    - "Any option, flag or summary line for closed documents (operator decision 2026-11-30: closed documents are not checked)"
    - "Editing any document in a closed/ directory"
    - "Other checkers or tools (stages.py, Overwatch)"

rational:
  problem_statement: "See issue-8df7d823."
  proposed_solution: >
    Mark each document as closed or active when it is read (as
    protocol_checker.load_workspace already does with in_closed), skip all
    checks for closed documents, keep them in the reference indexes, and
    re-attach pair findings to an active document of the pair.
  alternatives_considered:
    - "Report findings on closed documents as WARN: rejected; they still cannot be acted on and still hide active findings"
    - "Print a count of skipped findings, or add --include-closed: rejected by the operator (2026-11-30): closed documents are not checked"
    - "Do not load closed documents at all: rejected; references from active documents to closed ones would be reported as unresolved"
  benefits:
    - "Checker output lists only findings that can be acted on"
    - "Downstream projects get meaningful error counts (GTach 321 errors on closed records today, 0 on active documents)"
    - "Simpler rules: the closed-record WARN special cases disappear"
  risks:
    - "A wrongly closed document escapes checking; mitigated: lifecycle placement still checks every active document, and moving a document to closed/ is a human-accepted step (P00.14)"
    - "Pair findings change location; mitigated: the message text is unchanged and tests fix the attachment rule"

technical_details:
  current_behavior: "See issue-8df7d823 behavior.actual and analysis.root_cause."
  proposed_behavior: >
    (A) A document is closed when a component of its path relative to the
    workspace directory is exactly 'closed'. linter.run runs check_naming,
    check_structure, check_links, check_yaml and check_coupling only for
    active documents. protocol_checker.run applies check_uuid_chain (source
    active), check_lifecycle_placement (active documents only) and
    check_prompt_self_contained (active prompts only). (B) For a closed
    document, linter.run still adds the file-name key and, if its first
    YAML block parses to a mapping with a resolvable class and id, the id
    to doc_index, producing no finding even if the block does not parse;
    protocol_checker.load_workspace still loads it with in_closed = True.
    (C) bidirectional, one_to_one and status_consistency compute pairs over
    all loaded documents; a finding whose documents are all closed is
    dropped; otherwise it is reported on the document named today if that
    is active, else on the first active document of the pair (for
    one_to_one: the first active owner in owner order). Severity and
    message are unchanged. (D) The ' (closed record)' branches in
    linter.check_yaml and protocol_checker.check_prompt_self_contained are
    removed with the checks they guarded. resolve_class keeps its rule that
    root-key inference applies only outside closed/.
  implementation_approach: "Claude Code cloud session per prompt-8df7d823 after operator approval, on a session branch. The planner reviews the branch, then amends governance Appendix A.5 and the governance and manifest versions (12.15). Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "linter", file: "ai/engine/src/linter.py", change_summary: "A, B, D", functions_affected: ["run", "check_yaml"] }
    - { component: "protocol checker", file: "ai/engine/src/protocol_checker.py", change_summary: "A, C, D", functions_affected: ["run", "check_uuid_chain", "check_bidirectional", "check_one_to_one", "check_status_consistency", "check_lifecycle_placement", "check_prompt_self_contained"] }
  interface_changes:
    - { interface: "linter.py and protocol_checker.py output", change_type: "behavior", details: "no findings on documents in closed/; pair findings reported on an active document", backward_compatible: "command lines and exit codes unchanged" }

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest offline in tests/engine/test_linter.py and tests/engine/test_protocol_checker.py, with workspaces built in tmp_path."
  test_cases:
    - "Closed documents with defects of every kind produce no finding in either checker"
    - "An active document referencing a closed one resolves (no coupling or missing-partner finding)"
    - "Pair findings: both closed → none; one active → reported on the active one, message unchanged"
    - "Lifecycle: closed document with a non-terminal status → none; active document with a terminal status → error as today"
    - "'closed' judged below the workspace: a workspace below a directory named closed, and names containing 'closed', are active"
    - "Active-document findings unchanged (existing tests)"
  regression_scope: ["tests/engine", "tests/webui"]
  validation_criteria:
    - "Both checkers report 0 findings on documents in closed/ for dev/ and for a GTach copy"
    - "Findings on active documents of dev/ unchanged"

implementation:
  effort_estimate: "2-3 hours"
  implementation_steps:
    - "Baseline: suite and both checkers on dev/"
    - "Implement A to D; update or replace the tests that assert closed-record behaviour"
    - "Add the new tests; run the mutation checks; write the report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Released with the next framework release and propagated to GTach and solax-modbus."

traceability:
  related_changes: ["change-e4428fd5 (class resolution, closed prompts)", "change-9377f9b9 (closed/ judged below the workspace; unparsable YAML)"]
  related_issues: ["issue-8df7d823"]

notes: "Operator decisions: 2026-11-18 (exclude closed documents; first task after the freeze); 2026-11-30 (closed documents are not checked; no count, no option). Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-11-30"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-11-30"
    changes: ["Approved by the operator and implemented per prompt-8df7d823 (report-8df7d823; merged 6f1c570). Governance 12.15 Appendix A.5 amended by the planner. GTach check 2026-11-30: 0 errors, 0 findings on closed documents"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Status verified: audit-8df7d823-verification-2026-11-30, no findings. Correction (audit O-01): prompt-8df7d823 FR-03 and T5 state that an active document with a terminal status stays an ERROR; it was and remains a WARN, and the implementation correctly kept it. Note (audit O-05): merge 6f1c570 was a merge commit, not fast-forward as CLAUDE.md §4.0 requires; later merges use --ff-only. Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
