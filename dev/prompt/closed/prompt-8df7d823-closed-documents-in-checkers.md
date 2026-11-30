Created: 2026 November 30

```yaml
prompt_info:
  id: "prompt-8df7d823"
  task_type: "debug"
  source_ref: "change-8df7d823"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-11-30"
  iteration: 1
  coupled_docs:
    change_ref: "change-8df7d823"
    change_iteration: 1

context:
  purpose: >
    Make linter.py and protocol_checker.py ignore documents in closed/
    directories. Closed documents are immutable (governance P00.14.6), so
    findings on them cannot be acted on. Closed documents stay readable as
    reference targets of active documents. Remediates issue-8df7d823.
  integration: >
    Line numbers are at main 3993b26; locate code by the quoted text if
    lines have moved.
    ai/engine/src/linter.py: check_yaml (:337-, closed-record branch
    :352-367, 'in_closed = "closed" in re.split(r"[\\/]", loc_path)',
    WARN with ' (closed record)'); resolve_class (:236, root-key inference
    only outside closed/, unchanged); check_coupling (:434); check_links
    (:483); run (:520-568: per file check_naming, then for governance
    documents check_structure, the file-name key in doc_index, check_links,
    check_yaml, the id in doc_index and the deferred list; second pass
    check_coupling).
    ai/engine/src/protocol_checker.py: WorkspaceDoc (:113, in_closed);
    load_workspace (:124-169, in_closed from the path below workspace_dir,
    returns (docs, warnings)); check_uuid_chain (:172); check_bidirectional
    (:203); check_one_to_one (:246); check_status_consistency (:279);
    check_lifecycle_placement (:335-366, terminal status required in
    closed/ :353, forbidden outside :358); check_prompt_self_contained
    (:368-406, WARN and ' (closed record)' for closed prompts :384-385);
    run (:408-420).
  knowledge_references:
    - "dev/change/change-8df7d823-closed-documents-in-checkers.md (scope A to E, proposed_behavior)"
    - "dev/issue/issue-8df7d823-closed-documents-in-checkers.md"
    - "ai/governance/software-engineering/governance.md P00.14.6 and Appendix A.5 (read only)"
    - "dev/task.md row 'First change after the freeze'"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Source changes are limited to ai/engine/src/linter.py and ai/engine/src/protocol_checker.py."
    - "Test changes are limited to tests/engine/test_linter.py and tests/engine/test_protocol_checker.py. Existing tests that assert closed-record behaviour (WARN, ' (closed record)', errors on closed documents) are rewritten to assert the new behaviour or removed; list each such test and what was done in the report. Other existing tests may change only where an assertion depends on behaviour changed by an FR below; record each such change."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit governance.md, manifest.yaml, any closed/ directory, the templates, dev/design/, README files or dev/task.md; the planner amends Appendix A.5 after review."
    - "No new dependencies, modules, command-line options or output lines. Standard library and PyYAML only. Exit codes and message texts of findings on active documents unchanged."
    - "Judge closed/ as today: a component of the path relative to the workspace directory equal to 'closed' (change-9377f9b9). Use one helper per module if useful; no shared module."
    - "Do not fix anything outside FR-01 to FR-05, even if you notice it. Record such observations in report §6.0 in one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if an FR conflicts with existing code or tests in a way not covered by the constraints above, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on an active document of dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Five changes, FR-01 to FR-05, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A, B; linter) In linter.run, for a governance document in closed/: run no check (no check_naming, check_structure, check_links, check_yaml findings and no check_coupling) and add no finding; still add its file-name key to doc_index and, if its first YAML block parses to a mapping whose class resolves (resolve_class with the relative path, as today) and whose id field is set, add the id to doc_index. It is not added to the deferred coupling list. A non-governance .md file in closed/ gets no check_naming finding either. Active documents are handled exactly as today, and their coupling resolves against closed documents in doc_index. Comment: change-8df7d823."
      - "FR-02 (D; linter) Remove the closed-record branch of check_yaml: an unparsable first YAML block is reported as ERROR as for an active document, without ' (closed record)'. Update the check_yaml docstring. Keep the workspace_dir parameter if resolve_class still needs the relative path. Comment: change-8df7d823."
      - "FR-03 (A, B; protocol checker) load_workspace is unchanged: closed documents are loaded with in_closed True and stay available to every lookup by id. check_uuid_chain reports only for an active source document. check_lifecycle_placement checks only active documents (an active document with a terminal status stays an ERROR; the rule for closed documents is removed). check_prompt_self_contained checks only active prompts. Comment at each site: change-8df7d823."
      - "FR-04 (C, D; protocol checker pair checks) check_bidirectional, check_one_to_one and check_status_consistency compute pairs over all loaded documents. A finding whose documents are all closed is dropped. Otherwise it is reported on the document it is reported on today if that document is active, else on the first active document of the pair (check_one_to_one: the first active owner in the existing owner order). Severity and message text are unchanged. Remove the WARN and ' (closed record)' branch of check_prompt_self_contained and update the docstrings. Comment at each site: change-8df7d823."
      - "FR-05 (tests) Add the cases under testing.unit_tests; rewrite or remove the closed-record tests named in testing.edge_cases. Docstrings name change-8df7d823."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards:
        - "PEP 8; type hints on changed signatures; docstrings in the existing module style"
        - "Comments referencing change-8df7d823 at each change site"

design:
  architecture: "No new modules. Local edits at the sites listed in context.integration."
  components:
    - name: "linter.run"
      type: "function"
      purpose: "Check active documents; index closed documents as reference targets only"
      interface:
        inputs: [{ name: "workspace_dir", type: "str", description: "unchanged" }]
        outputs: { type: "list[Finding]", description: "findings on active documents only" }
        raises: []
      logic: ["closed: index file-name key and parsable id, no findings", "active: unchanged checks", "coupling pass over active documents against the full index"]
    - name: "protocol_checker checks"
      type: "function"
      purpose: "Report findings only where an active document is involved"
      interface:
        inputs: [{ name: "docs", type: "list[WorkspaceDoc]", description: "all loaded documents, closed included" }]
        outputs: { type: "list[Finding]", description: "findings on active documents only" }
        raises: []
      logic: ["single-document checks: active only", "pair checks: drop all-closed pairs, attribute to an active document"]
  dependencies:
    internal: ["linter", "protocol_checker"]
    external: ["os", "re", "yaml"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-01, FR-02): workspace with closed/ documents carrying each defect kind: bad file name, missing sections, broken link, unparsable YAML, missing coupling partner", expected: "linter.run returns no finding whose path is in closed/" }
    - { scenario: "T2 (FR-01): an active change whose issue_ref names an issue that exists only in closed/ (with and without schema_type in the closed issue)", expected: "no coupling finding for the active change" }
    - { scenario: "T3 (FR-02): an active document with an unparsable first YAML block", expected: "ERROR 'YAML block does not parse: ...' without ' (closed record)'" }
    - { scenario: "T4 (FR-03): closed issue, change and prompt with non-terminal statuses, broken UUID chains and a prompt without deliverable files", expected: "protocol_checker.run returns no finding" }
    - { scenario: "T5 (FR-03): active document with a terminal status; active prompt not self-contained", expected: "ERROR as today, same messages" }
    - { scenario: "T6 (FR-04): pair with both documents closed and an inconsistent status, a missing back-reference and a duplicate owner", expected: "no finding" }
    - { scenario: "T7 (FR-04): active change referencing a closed issue that does not reference it back; and the reverse (closed change, active issue)", expected: "one bidirectional finding each, on the active document, message as today" }
    - { scenario: "T8 (FR-04): active issue with status inconsistent with its closed change; and an active and a closed change both claiming one issue", expected: "status_consistency finding on the active issue; one_to_one finding on the active owner; messages as today" }
    - { scenario: "T9 (FR-01, FR-03): a workspace below a directory named closed, and documents in directories whose names contain 'closed' (e.g. closed_old)", expected: "checked as active documents" }
  edge_cases:
    - "Use tmp_path; no network."
    - "Rewrite or remove, and list in the report: test_linter.py test_t1_t2_unparsable_yaml_closed_is_warn, test_dev_corpus_unparsable_closed_prompts_are_warned; test_protocol_checker.py test_prompt_self_contained_active_error_closed_warn, test_closed_documents_keep_severity_of_other_checks, test_t4_workspace_below_closed_prompt_self_containment, test_t10_closed_prompt_empty_deliverable_files_is_warn, test_am3_closed_change_without_schema_type_is_not_validated. Keep test_t4_workspace_below_closed_infers_class and test_t8_closed_substring_does_not_block_inference unless an assertion depends on FR-01 to FR-04."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts and the findings on active documents."
    - "After the change: the same commands; no new failures; all new tests pass; both checkers report no finding on a path in closed/ and the same findings on active documents of dev/ as the baseline."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) linter runs check_yaml findings for closed documents again: T1 fails; (M2) closed ids not added to doc_index: T2 fails; (M3) check_naming run again for documents in closed/: T1 fails; (M4) check_lifecycle_placement checks closed documents again: T4 fails; (M5) all-closed pairs not dropped in check_status_consistency: T6 fails; (M6) bidirectional finding reported on the closed document: T7 fails; (M7) one_to_one reported on the first owner regardless of state: T8 fails; (M8) closed judged by substring ('closed' in path): T9 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-8df7d823-closed-documents-in-checkers.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; source as fix(engine), tests as test, report and prompt move as docs(dev)"
  files:
    - { path: "ai/engine/src/linter.py", content: "modified (FR-01, FR-02)" }
    - { path: "ai/engine/src/protocol_checker.py", content: "modified (FR-03, FR-04)" }
    - { path: "tests/engine/test_linter.py", content: "modified (FR-05)" }
    - { path: "tests/engine/test_protocol_checker.py", content: "modified (FR-05)" }
    - path: "dev/reports/report-8df7d823-closed-documents-in-checkers.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md: unnumbered H1 title followed by the line 'Created: <year>
        <month> <day>'; unnumbered '## Table of Contents' as a bulleted list
        of the H2 sections linked by GitHub heading slugs (for example
        [1.0 Summary](#10-summary)); numbered sections; '---' between
        sections; '[Return to Table of Contents](#table-of-contents)' at the
        end of each section except Version History; Version History table;
        final '---' and the line 'Copyright (c) 2026 William Watson. MIT
        License.'. Sections: 1.0 Summary; 2.0 Files changed (with
        functions); 3.0 Test results (baseline and final counts, new test
        names, rewritten or removed tests, mutation results M1 to M8); 4.0
        Governance checks (both checkers on dev/ before and after, findings
        on closed/ and on active documents); 5.0 Deviations from this prompt
        (or 'None'); 6.0 Observations (pre-existing defects noticed in
        passing, one line each, not fixed) and open points for the planner;
        7.0 Session branch, starting commit and commit hashes.

success_criteria:
  - "FR-01 to FR-05 implemented as specified; all new tests present and passing"
  - "Mutations M1 to M8 fail their named tests"
  - "Full suite: no failures beyond the recorded baseline"
  - "Both checkers: no finding on a path in closed/ of dev/; findings on active documents of dev/ identical to the baseline"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and commit hashes"

notes: "The planner reviews the session branch before the operator merges it into main, then amends governance Appendix A.5 and sets governance and manifest.yaml to version 12.15. A verification audit by an independent session follows (governance P02.10.1); it checks the acceptance criteria, regressions and defects introduced on the changed lines only. Operator decision 2026-11-30: no count of skipped findings and no option to include closed documents."
```

Copyright (c) 2026 William Watson. MIT License.
