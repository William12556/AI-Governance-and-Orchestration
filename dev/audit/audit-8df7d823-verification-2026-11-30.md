# Verification Audit — Closed Documents in Checkers (change-8df7d823)

Created: 2026 November 30

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-8df7d823 (issue-8df7d823; prompt-8df7d823, closed; report-8df7d823).
  - Baseline `0722e39`. Implementation `4f7e844` (source), `c2f2589` (tests), `3cf7a09` (report and prompt move), merged into `main` in `6f1c570`. Planner documents `a96b3fe` (governance 12.15, Appendix A.5).
  - Source line references are to `main` at `a96b3fe`; `a96b3fe` changes documents only, so source and tests are identical to `3cf7a09`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). `dev/README.md` puts `dev/` in place of `ai/workspace/`. This session did not implement the change. It treated the issue, change, prompt and report as claims and edited no source, test, governance or other document.
- **Verdict:**
  - FR-01 to FR-05 are implemented as specified. Each of T1 to T9 has a test that passes.
  - Mutations M1 to M8, re-run against the full offline suite, are all killed by their named tests.
  - Suite: baseline 894 passed, 4 skipped; HEAD 913 passed, 4 skipped. No regression.
  - Both checkers on `dev/`: 0 findings on a path in `closed/` (baseline: 114 linter, 20 protocol-checker warnings). Findings on active documents at `c2f2589` are identical to the baseline.
  - `git diff 0722e39..3cf7a09` touches only the prompt's `deliverable.files` and the prompt move.
  - Findings: none.
- **Recommendation:** close change-8df7d823 (P02.11 change stop condition met).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read governance P02.10 and P02.11, issue-8df7d823, change-8df7d823, prompt-8df7d823 and report-8df7d823.
- Created detached worktrees at `0722e39` (baseline) and `c2f2589` (implementation before the prompt move) in the session scratchpad. Installed `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest (Python 3.13, Linux, root).
- Ran at the baseline, at `c2f2589` and at `main` (`a96b3fe`):
  - `python3 -m pytest tests/engine tests/webui -q`
  - `python3 ai/engine/src/linter.py dev`
  - `python3 ai/engine/src/protocol_checker.py dev`
- Read `git diff 0722e39..3cf7a09` line by line against each FR and test case; cited `file:line` at `a96b3fe`.
- Applied each of M1 to M8 to its own detached worktree at `a96b3fe` as an exact text substitution (each asserted to match once) and ran the full offline suite. Where the prompt's wording of a mutation admits two forms (M4, M8), both were run.
- Compared `git diff --stat 0722e39..3cf7a09` with `deliverable.files`; confirmed the session branch on the remote with `git ls-remote`.
- Examined only lines changed by `0722e39..3cf7a09` for introduced defects. No exploratory mutation and no probe of unchanged code was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `linter.run`: closed governance document runs no check and is not deferred; file-name key and resolvable id still indexed; closed non-governance `.md` gets no `check_naming`; active documents unchanged and couple against closed ones; comment | `_in_closed` `ai/engine/src/linter.py:526-535` (component of `os.path.relpath` equal to `closed`); `run` `:538-603`: `check_naming` guarded `:557-561` before the governance test, so it covers non-governance files; file-name key `:567-570`; closed branch `:572-583` indexes the id via `resolve_class` with the relative path and `continue`s before `check_structure`, `check_links`, `check_yaml` and `deferred.append`; active path `:585-598` unchanged; coupling pass `:601-602` over `deferred` against the full `doc_index`. The closed branch indexes exactly what `check_yaml` indexed for the same document before the change (same parser, same `resolve_class` path, same id field) | Met |
| FR-02 | `check_yaml`: closed-record branch removed; unparsable block is ERROR without suffix; docstring updated; `workspace_dir` kept | `ai/engine/src/linter.py:367-374` (unconditional `ERROR`); docstring `:352-361`; `workspace_dir` still feeds `loc_path` `:365-366` and `resolve_class` `:386` | Met |
| FR-03 | `load_workspace` unchanged; `check_uuid_chain` active source only; `check_lifecycle_placement` active only, closed rule removed; `check_prompt_self_contained` active only; comment at each site | `load_workspace` unchanged by the diff; `ai/engine/src/protocol_checker.py:205-207`, `:406-408` (closed rule removed, `:419-422` keeps the active-terminal finding), `:442-444` | Met (see O-01 on severity) |
| FR-04 | Pair checks over all loaded documents; all-closed finding dropped; else reported on today's document if active, else first active of the pair (one_to_one: first active owner in owner order); severity and message unchanged; closed-record branch of `check_prompt_self_contained` removed; docstrings; comments | `_attribute` `ai/engine/src/protocol_checker.py:176-188`; `check_bidirectional` `:262-275` (`_attribute(target, doc)`; target was today's document); `check_one_to_one` `:309-318` (owner order preserved, message lists all owners as before); `check_status_consistency` `:361-386` (`on_issue` for the two rules that named the issue, `on_change` for the rule that named the change); suffix branch removed `:445-461`. Message strings compared with the baseline diff: unchanged | Met |
| FR-05 | Cases T1 to T9; closed-record tests rewritten or removed; docstrings name change-8df7d823 | §3.2; the seven named tests were rewritten (report §3.3 verified against `c2f2589`); `test_t4_workspace_below_closed_infers_class` and `test_t8_closed_substring_does_not_block_inference` unchanged; every new or rewritten test docstring names change-8df7d823 | Met |

### 3.2 Test Cases

| Test | Scenario (abridged) | Test (file:line) | Result |
|---|---|---|---|
| T1 | Closed documents with bad name, missing sections, broken links, unparsable YAML, missing partner: no linter finding in `closed/` | `tests/engine/test_linter.py:609`; control `:620` (same fixtures reported outside `closed/`); `:479` (parametrised unparsable cases) | Met |
| T2 | Active change → issue only in `closed/`, with and without `schema_type`: no coupling finding | `tests/engine/test_linter.py:630` (both parametrisations); `:638` (master-named closed issue, resolvable only through the indexed id) | Met |
| T3 | Active unparsable YAML: ERROR without `' (closed record)'` | `tests/engine/test_linter.py:651` | Met |
| T4 | Closed issue, change and prompt with non-terminal status, broken UUID chain, empty `deliverable.files`: no protocol finding | `tests/engine/test_protocol_checker.py:385` | Met |
| T5 | Active terminal status; active prompt not self-contained: today's findings | `tests/engine/test_protocol_checker.py:397` (lifecycle `WARN`, self-containment `ERROR`, messages as at the baseline; see O-01) | Met |
| T6 | All-closed pair with inconsistent status, missing back-reference, duplicate owner: no finding | `tests/engine/test_protocol_checker.py:412` | Met |
| T7 | Active change / closed issue and the reverse: one bidirectional finding on the active document, message as today | `tests/engine/test_protocol_checker.py:427` | Met |
| T8 | Active issue vs closed change status; active and closed change owning one issue | `tests/engine/test_protocol_checker.py:447`, `:458` (closed owner placed first to exercise the fallback) | Met |
| T9 | Workspace below `closed/`; directories `closed_old`, `enclosed`: checked as active | `tests/engine/test_linter.py:662`, `:674`; `tests/engine/test_protocol_checker.py:476` | Met |

- All new and rewritten cases pass at `a96b3fe`.

### 3.3 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 to FR-05 implemented; new tests present and passing | §3.1, §3.2 | Met |
| M1 to M8 fail their named tests | §4.0 | Met |
| Full suite: no failures beyond the baseline | §5.1 | Met |
| Both checkers: no finding on `closed/` of `dev/`; active findings identical to the baseline | §5.1: 0 on `closed/` in both checkers; `diff` of the baseline's active-document lines against `c2f2589` output is empty (6 identical lines). At `a96b3fe` the two lines on the then-active prompt-8df7d823 are absent because the prompt is now closed; the other 4 are identical | Met |
| `git diff <start>..HEAD` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| Pushed to the session branch, not merged by the session; report §7.0 lists branch, starting commit, hashes | `refs/heads/session/change-8df7d823-closed-documents-in-checkers` at `3cf7a09` on `origin`; report §7.0 lists `0722e39`, `4f7e844`, `c2f2589` (the third hash by reference, as the report explains) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to its own worktree at `a96b3fe`, and the full offline suite was run (`python3 -m pytest tests/engine tests/webui -q`). Unmutated: 913 passed, 4 skipped.

| ID | Mutation | Named test | Result | Failing tests |
|---|---|---|---|---|
| M1 | `linter.run` calls `check_yaml` for closed documents again | T1 | Killed (7 failed) | `test_linter.py::test_t1_closed_defects_produce_no_finding`, `::test_t1_t2_unparsable_yaml_closed_is_not_reported` (2), `::test_dev_corpus_reports_nothing_on_closed_documents`, `::test_checkers_complete_on_dev_corpus[linter.py]`; `test_protocol_checker.py::test_am3_closed_change_without_schema_type_is_not_validated`, `::test_closed_documents_are_not_checked_by_either_checker` |
| M2 | Closed ids not added to `doc_index` | T2 | Killed (1 failed) | `test_linter.py::test_t2_active_change_couples_to_closed_master_issue` |
| M3 | `check_naming` run for closed documents again | T1 | Killed (1 failed) | `test_linter.py::test_t1_closed_defects_produce_no_finding` |
| M4 | `check_lifecycle_placement` checks closed documents again (skip removed, closed rule restored) | T4 | Killed (5 failed) | `test_protocol_checker.py::test_t4_closed_documents_produce_no_protocol_finding`, `::test_t6_all_closed_pairs_are_dropped`, `::test_superseded_test_status`, `::test_lifecycle_placement`, `::test_closed_documents_are_not_checked_by_either_checker` |
| M4′ | As M4, skip removed only (closed rule not restored) | T4 | Killed (2 failed); T4 passes | `test_protocol_checker.py::test_superseded_test_status`, `::test_am3_closed_change_without_schema_type_is_not_validated` (see O-02) |
| M5 | All-closed pairs not dropped in `check_status_consistency` | T6 | Killed (1 failed) | `test_protocol_checker.py::test_t6_all_closed_pairs_are_dropped` |
| M6 | Bidirectional finding reported on the target regardless of state | T7 | Killed (3 failed) | `test_protocol_checker.py::test_t7_bidirectional_reported_on_the_active_document`, `::test_t4_…`, `::test_t6_…` |
| M7 | `one_to_one` reported on the first owner regardless of state (all-closed drop kept) | T8 | Killed (1 failed) | `test_protocol_checker.py::test_t8_one_to_one_reported_on_the_first_active_owner` |
| M8 | Closed judged by substring in both checkers | T9 | Killed (9 failed) | both `test_t9_closed_is_an_exact_component_below_the_workspace` (3 each), `test_linter.py::test_t9_in_closed_helper`, `::test_t4_workspace_below_closed_infers_class`, `test_protocol_checker.py::test_t4_workspace_below_closed_prompt_self_containment` |
| M8L / M8P | Substring in the linter only / protocol checker only | T9 | Killed (5 / 4 failed) | the T9 tests of the mutated module in each case |

- 8 of 8 named mutations killed by their named tests. The counts agree with report-8df7d823 §3.5 except M7 (report 2 failed, this audit 1; see O-03).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | Baseline `0722e39` | `c2f2589` | `main` `a96b3fe` |
|---|---|---|---|
| `python3 -m pytest tests/engine tests/webui -q` | 894 passed, 4 skipped | — | 913 passed, 4 skipped |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 120 warnings (114 on `closed/`) | 0 errors, 6 warnings (0 on `closed/`) | 0 errors, 4 warnings (0 on `closed/`) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 20 warnings (20 on `closed/`) | 0 errors, 0 warnings | 0 errors, 0 warnings |

- No test fails at HEAD; 19 tests are added (894 + 4 → 913 + 4). The 4 skips are root- and file-system-dependent (`test_stages.py:806`, `test_tracking_state_hygiene.py:207`, `test_overwatch.py:298`, `:574`) and occur at the baseline too (see O-04).
- Exit code 0 in every checker run.

### 5.2 Commit Scope

| Commit | Files |
|---|---|
| `4f7e844` | `ai/engine/src/linter.py`, `ai/engine/src/protocol_checker.py` |
| `c2f2589` | `tests/engine/test_linter.py`, `tests/engine/test_protocol_checker.py` |
| `3cf7a09` | `dev/reports/report-8df7d823-closed-documents-in-checkers.md` (added); prompt renamed to `dev/prompt/closed/` (R100) |

- `git diff --stat 0722e39..3cf7a09` lists 6 paths: the 5 entries of `deliverable.files` and the prompt move. No other path is touched.
- Existing tests changed beyond the seven named in `testing.edge_cases`: `test_superseded_test_status` and `test_lifecycle_placement`, both asserting the closed lifecycle rule FR-03 removes; the prompt's constraint permits this and report §3.4 records it. The remaining assertions of both still hold.
- Commit types follow `deliverable.format_requirements` (`fix(engine)`, `test`, `docs(dev)`).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

None.

### 6.5 Info

None.

Considered and not a finding:

- `_attribute` is computed in `check_bidirectional` before the back-reference test (`protocol_checker.py:263`), so a dropped pair skips both branches; the order changes no output.
- In `check_status_consistency`, a rule that names the issue may now be reported on an active change when the issue is closed (`:363`, `:369`, `:376`); the message still says "issue is …". This is FR-04's specified attribution, not a defect.
- `linter.run` sets the file-name key before `check_structure` instead of after (`linter.py:567-570`); `doc_index` is read only in the coupling pass, so finding order and content are unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

Not findings and no work created (P02.10.1).

- O-01: prompt-8df7d823 FR-03 and T5 say an active document with a terminal status "stays an ERROR"; at the baseline it is a `WARN` (`protocol_checker.py:419-422`). The implementation kept `WARN`, as the prompt's constraint on unchanged findings for active documents requires, and T5 asserts it; report §2.2 states this but §5.0 does not list it as a deviation.
- O-02: if M4 is read as removing only the `in_closed` skip, T4 does not detect it (its closed documents carry non-terminal statuses); the suite still kills it through `test_superseded_test_status`.
- O-03: report §3.5 gives M7 as 2 failed including `test_t6_all_closed_pairs_are_dropped`; that count implies its M7 form also stopped dropping all-closed owners. The named test fails under either form.
- O-04: report §3.1 states 917 passed and no skips; under root in this container the same total is 913 passed and 4 skipped, at the baseline and at HEAD alike.
- O-05: `6f1c570` is a merge commit, while CLAUDE.md §4.0 specifies a fast-forward merge into `main`; `main` was at `0722e39`, so a fast-forward was possible. Process only; the tree is unaffected.
- Report §6.0 observations (the `str.replace` test in `load_workspace`, three implementations of the `closed/` rule, no terminal-status check in `closed/`) were confirmed and are not repeated here.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-8df7d823"
  title: "Verification audit — change-8df7d823 closed documents in checkers"
  date: "2026-11-30"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/engine/src/linter.py, ai/engine/src/protocol_checker.py; tests/engine/test_linter.py, tests/engine/test_protocol_checker.py. Baseline 0722e39; commits 4f7e844, c2f2589, 3cf7a09; merge 6f1c570; main a96b3fe"
  criteria:
    - "prompt-8df7d823 FR-01 to FR-05, test cases T1 to T9 and success criteria"
    - "mutations M1 to M8 against the full offline suite"
    - "regressions: full suite at baseline and HEAD; linter.py dev and protocol_checker.py dev before and after"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by 0722e39..3cf7a09"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "change-8df7d823 validation criterion on a GTach copy (no copy in this repository; change v1.1 records the planner's GTach check)"
    - "Planner's governance 12.15 amendment (a96b3fe), not part of the implementation"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: prompt FR-03/T5 say active terminal status stays ERROR; baseline and implementation are WARN; report §5.0 omits it as a deviation"
  - "O-02: M4 as skip-removal only is not detected by T4; killed by test_superseded_test_status"
  - "O-03: report §3.5 M7 count (2 failed) reflects a different mutation form; named test fails in both forms"
  - "O-04: report §3.1 917 passed, no skips; as root here 913 passed, 4 skipped, same at baseline"
  - "O-05: merge 6f1c570 is a merge commit; CLAUDE.md §4.0 specifies fast-forward only"

metrics:
  items_audited: 28
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-8df7d823 with issue-8df7d823 and report-8df7d823 (P02.11 change stop condition met)"

traceability:
  design_refs:
    - "governance Appendix A.5 (12.15)"
  issue_refs:
    - "issue-8df7d823"
  related_audits:
    - { audit_ref: "audit-9377f9b9", relationship: "related" }
    - { audit_ref: "audit-f68d51c2", relationship: "related" }

notes: "Suite offline: 0722e39 894 passed, 4 skipped; a96b3fe 913 passed, 4 skipped. linter.py dev 0 errors (120 → 6 at c2f2589 → 4 at a96b3fe warnings; closed/ 114 → 0); protocol_checker.py dev 0 errors (20 → 0 warnings). M1 to M8 all killed by their named tests. Items audited: 5 FR, 9 test cases, 8 mutations, 6 success criteria."

version_history:
  - version: "1.0"
    date: "2026-11-30"
    changes: ["Initial verification audit"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- P02.11 change stop condition: no unmet acceptance criterion (§3.0), no regression (§5.1) and no introduced defect (§6.0). **change-8df7d823 may close.**
- No finding, so no remediation round and no task-register entry (P02.11).
- The observations in §7.0 create no work. O-01 and O-02 concern prompt drafting and may inform future prompts; O-05 concerns merge practice.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-11-30 | Initial verification audit of change-8df7d823 |

---

Copyright (c) 2026 William Watson. MIT License.
