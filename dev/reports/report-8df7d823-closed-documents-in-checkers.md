# Closed Documents Excluded from the Checkers

Created: 2026 November 30

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations from the Prompt](#50-deviations-from-the-prompt)
- [6.0 Observations and Open Points](#60-observations-and-open-points)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

Implementation of `prompt-8df7d823-closed-documents-in-checkers.md` (change-8df7d823, issue-8df7d823): `ai/engine/src/linter.py` and `ai/engine/src/protocol_checker.py` no longer report findings on documents in a `closed/` directory, while those documents stay readable as reference targets of active documents.

FR-01 to FR-05 are all implemented as specified. No stop condition was triggered. The baseline suite had no failures; the final suite has none. Both checkers report 0 findings on any path in `closed/` of `dev/`, and the findings on active documents of `dev/` are identical to the baseline. All eight mutation checks M1 to M8 fail their named tests, M2 after an additional T2 case described in §5.0.

The visible effect on `dev/`: the linter drops from 120 warnings to 6 (the same 6 active findings as before), and the protocol checker from 20 warnings to 0.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Functions | Change |
|---|---|---|
| `ai/engine/src/linter.py` | `_in_closed` (new), `run`, `check_yaml`, module docstring | FR-01, FR-02 |
| `ai/engine/src/protocol_checker.py` | `_attribute` (new), `check_uuid_chain`, `check_bidirectional`, `check_one_to_one`, `check_status_consistency`, `check_lifecycle_placement`, `check_prompt_self_contained`, `run`, module docstring | FR-03, FR-04 |
| `tests/engine/test_linter.py` | — | FR-05 |
| `tests/engine/test_protocol_checker.py` | — | FR-05 |
| `dev/reports/report-8df7d823-closed-documents-in-checkers.md` | — | This report (new) |
| `dev/prompt/closed/prompt-8df7d823-closed-documents-in-checkers.md` | — | Prompt moved to `closed/` |

### 2.1 linter.py

- **`_in_closed(path, workspace_dir) -> bool`** (new helper, FR-01). Returns whether `'closed'` is an exact component of the path relative to `workspace_dir`, the rule of change-9377f9b9 unchanged: a directory named `closed` above the workspace is ignored, and a name merely containing `closed` (`closed_old`, `enclosed`) does not count.
- **`run`** (FR-01). For a document in `closed/`: `check_naming` is not called (so a non-governance `.md` file in `closed/` is also silent), and for a governance document no `check_structure`, `check_links` or `check_yaml` runs and nothing is appended to the deferred coupling list. The document still contributes its `NORMAL_RE` file-name key to `doc_index` and, when its first YAML block parses to a mapping whose class `resolve_class` resolves from the relative path and whose id field is set, its id. Active documents follow exactly the previous path; the coupling pass runs over active documents against the full index. The file-name `doc_index` key is now set before `check_structure` rather than between it and `check_links`; the order of the findings produced is unchanged.
- **`check_yaml`** (FR-02). The closed-record branch is removed: an unparsable first YAML block is `ERROR` with no `' (closed record)'` suffix. The `workspace_dir` parameter is kept, because `resolve_class` still needs the location path. Docstring updated.

### 2.2 protocol_checker.py

- **`load_workspace`** — unchanged (FR-03). Closed documents load with `in_closed` `True` and stay in every lookup by id.
- **`_attribute(primary, other) -> str | None`** (new helper, FR-04). Returns the path a pair finding is reported on: the document the finding named before when that is active, else the other document of the pair when that is active, else `None`, which drops the finding.
- **`check_uuid_chain`** (FR-03) — skips a closed source document.
- **`check_bidirectional`** (FR-04) — pairs over all loaded documents; the finding goes to `_attribute(target, doc)`. Severity and message text unchanged.
- **`check_one_to_one`** (FR-04) — `ref_owners` holds `WorkspaceDoc` objects instead of paths; the finding is reported on the first active owner in owner order and dropped when every owner is closed. The message, which lists all owner paths, is unchanged.
- **`check_status_consistency`** (FR-04) — the two rules that name the issue use `_attribute(issue_doc, doc)`, the rule that names the change uses `_attribute(doc, issue_doc)`; each rule is skipped when its attribution is `None`. Messages unchanged.
- **`check_lifecycle_placement`** (FR-03) — closed documents are skipped and the rule that a document in `closed/` must carry a terminal status is removed. An active document with a terminal status is still the `WARN` it was.
- **`check_prompt_self_contained`** (FR-04) — closed prompts are skipped; the `WARN` and `' (closed record)'` branch is removed. Docstring updated.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Counts

| Run | Command | Result |
|---|---|---|
| Baseline (at `0722e39`, before any edit) | `python3 -m pytest tests/engine tests/webui -q` | **898 passed**, 0 failed |
| Final | `python3 -m pytest tests/engine tests/webui -q` | **917 passed**, 0 failed |

The baseline had no failures, so the "judge against the baseline" stop condition did not apply. The final run has no failures and no skips.

### 3.2 New tests

`tests/engine/test_linter.py`:

| Test | Scenario |
|---|---|
| `test_t1_closed_defects_produce_no_finding` | T1 — closed documents carrying each defect kind give no finding |
| `test_t1_control_same_defects_outside_closed_are_reported` | T1 control — the same fixtures outside `closed/` are each reported |
| `test_t2_active_change_couples_to_closed_issue` | T2 — active change → closed issue, parametrised with and without `schema_type` |
| `test_t2_active_change_couples_to_closed_master_issue` | T2 — the closed issue is master-named, so only the indexed id resolves it (see §5.0) |
| `test_t3_active_unparsable_yaml_has_no_closed_record_suffix` | T3 — active unparsable YAML is `ERROR` with no suffix |
| `test_t9_closed_is_an_exact_component_below_the_workspace` | T9 — workspace below `closed/`, parametrised over `''`, `closed_old`, `enclosed` |
| `test_t9_in_closed_helper` | T9 — `_in_closed` unit cases, including `c-closed.md` |

`tests/engine/test_protocol_checker.py`:

| Test | Scenario |
|---|---|
| `test_t4_closed_documents_produce_no_protocol_finding` | T4 — closed issue, change and prompt with non-terminal status, broken UUID chain and empty `deliverable.files` |
| `test_t5_active_terminal_status_and_bare_prompt_are_reported` | T5 — active findings keep today's severity, path and message |
| `test_t6_all_closed_pairs_are_dropped` | T6 — inconsistent status, missing back-reference and duplicate owner, all closed |
| `test_t7_bidirectional_reported_on_the_active_document` | T7 — active change/closed issue, and the reverse |
| `test_t8_status_consistency_reported_on_the_active_issue` | T8 — active issue, closed change |
| `test_t8_one_to_one_reported_on_the_first_active_owner` | T8 — closed owner first in owner order |
| `test_t9_closed_is_an_exact_component_below_the_workspace` | T9 — as above, for the protocol checker |

The T1 control is additional to the prompt's list: without it a typo in a fixture would make T1 pass vacuously.

### 3.3 Rewritten tests

Every test named in `testing.edge_cases` was rewritten rather than removed, so the closed-document case keeps coverage under the new behaviour.

| Test | What was done |
|---|---|
| `test_linter.py::test_t1_t2_unparsable_yaml_closed_is_warn` | Renamed `…_closed_is_not_reported`; asserted `WARN` ending `' (closed record)'`, now asserts no finding at all |
| `test_linter.py::test_dev_corpus_unparsable_closed_prompts_are_warned` | Renamed `test_dev_corpus_reports_nothing_on_closed_documents`; named the two unparsable closed prompts of `dev/` and asserted their `WARN`, now asserts no finding on any path in `closed/` of `dev/` |
| `test_protocol_checker.py::test_prompt_self_contained_active_error_closed_warn` | Renamed `…_closed_silent`; the active assertions are unchanged, the closed prompt's two `WARN` findings become none |
| `test_protocol_checker.py::test_closed_documents_keep_severity_of_other_checks` | Renamed `test_closed_documents_are_not_checked_by_either_checker`; it asserted the opposite (a closed change's invalid status an `ERROR`, two closed documents' non-terminal statuses `ERROR`s) and now asserts both checkers are silent and both documents are still loaded with `in_closed` `True` |
| `test_protocol_checker.py::test_t4_workspace_below_closed_prompt_self_containment` | **Assertions unchanged** — a prompt in a workspace below a directory named `closed` is active, so its `ERROR` still holds. Only a docstring referencing change-8df7d823 was added |
| `test_protocol_checker.py::test_t10_closed_prompt_empty_deliverable_files_is_warn` | Renamed `…_is_silent`; asserted three `WARN` findings ending `' (closed record)'`, now asserts none |
| `test_protocol_checker.py::test_am3_closed_change_without_schema_type_is_not_validated` | Kept its name and its two structural assertions (the closed change without `schema_type` resolves to no class, so `load_workspace` skips it); its linter assertion changed from one `WARN` to no finding |
| `test_linter.py::test_t4_workspace_below_closed_infers_class` | **Kept unchanged** — no assertion depends on FR-01 to FR-04 |
| `test_linter.py::test_t8_closed_substring_does_not_block_inference` | **Kept unchanged** — same |

### 3.4 Other existing tests changed

Two tests not named in the prompt had assertions that depended on the lifecycle rule FR-03 removes. Both were re-fixtured rather than weakened:

| Test | Change |
|---|---|
| `test_protocol_checker.py::test_superseded_test_status` | The closed test document with status `executed` no longer gives an `ERROR`; the assertion became `closed_exe not in lifecycle`. The two assertions carrying the point of the test — that `superseded` is terminal for a closed and for an active document — are unchanged |
| `test_protocol_checker.py::test_lifecycle_placement` | The defective fixture of the pair was a closed change with a non-terminal status, which is no longer a finding. It is now an active change with the terminal status `verified` (`WARN`, message unchanged), and the former defective fixture serves as one of two valid ones |

One further line moved: `assert proto == []` belonged to `test_f68_t9_invalid_date_is_a_parse_finding` and sat at the end of the file; it is now inside that function, where it was always meant to be. No assertion was lost.

### 3.5 Mutation results

Each mutation was applied to a temporary copy of the repository at `/tmp/mut8df` (never committed) and the full offline suite was run. The copy passes 917 tests unmutated.

| Mutation | Applied | Result | Named test fails |
|---|---|---|---|
| M1 | `linter.run` calls `check_yaml` for closed documents again | 7 failed, 910 passed | **Yes** — `test_t1_closed_defects_produce_no_finding`, plus `test_t1_t2_unparsable_yaml_closed_is_not_reported` (both parametrisations), `test_dev_corpus_reports_nothing_on_closed_documents`, `test_checkers_complete_on_dev_corpus[linter.py]`, `test_am3_closed_change_without_schema_type_is_not_validated`, `test_closed_documents_are_not_checked_by_either_checker` |
| M2 | closed ids not added to `doc_index` | 1 failed, 916 passed | **Yes** — `test_t2_active_change_couples_to_closed_master_issue` |
| M3 | `check_naming` run for documents in `closed/` again | 1 failed, 916 passed | **Yes** — `test_t1_closed_defects_produce_no_finding` |
| M4 | `check_lifecycle_placement` checks closed documents again | 5 failed, 912 passed | **Yes** — `test_t4_closed_documents_produce_no_protocol_finding`, plus `test_t6_all_closed_pairs_are_dropped`, `test_superseded_test_status`, `test_lifecycle_placement`, `test_closed_documents_are_not_checked_by_either_checker` |
| M5 | all-closed pairs not dropped in `check_status_consistency` | 1 failed, 916 passed | **Yes** — `test_t6_all_closed_pairs_are_dropped` |
| M6 | bidirectional finding reported on the closed document | 3 failed, 914 passed | **Yes** — `test_t7_bidirectional_reported_on_the_active_document`, plus `test_t4_…`, `test_t6_…` |
| M7 | `one_to_one` reported on the first owner regardless of state | 2 failed, 915 passed | **Yes** — `test_t8_one_to_one_reported_on_the_first_active_owner`, plus `test_t6_…` |
| M8 | closed judged by substring (`'closed' in path`) | 9 failed, 908 passed | **Yes** — `test_t9_closed_is_an_exact_component_below_the_workspace` in both test modules (all three parametrisations each), plus `test_t9_in_closed_helper`, `test_t4_workspace_below_closed_infers_class`, `test_t4_workspace_below_closed_prompt_self_containment` |

The counts for M1 to M7 in the table are from the run with the final test files. M2 fails only because of `test_t2_active_change_couples_to_closed_master_issue`; see §5.0.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

Both commands were run from the repository root against `dev/`.

| Run | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|
| Baseline (`0722e39`) | 0 errors, 120 warnings | 0 errors, 20 warnings |
| After the change, before the prompt move | 0 errors, 6 warnings | 0 errors, 0 warnings |
| After the prompt move to `dev/prompt/closed/` | 0 errors, 4 warnings | 0 errors, 0 warnings |

Exit code 0 in every run.

### 4.1 Findings on paths in `closed/`

| Run | linter | protocol checker |
|---|---|---|
| Baseline | 114 warnings | 20 warnings |
| Final | **0** | **0** |

### 4.2 Findings on active documents

The baseline's 6 linter findings on active documents, and no protocol-checker finding on an active document:

```
WARN  [yaml]  dev/design/design-14e05e35-engine-generalisation.md: YAML block present but metadata.schema_type is missing
WARN  [yaml]  dev/design/design-7d400678-web-gui.md: YAML block present but metadata.schema_type is missing
WARN  [links] dev/design/design-eb782f83-protocol-template-reordering.md: anchor '#1.10 p09 prompt' not found in document headings
WARN  [yaml]  dev/design/design-eb782f83-protocol-template-reordering.md: YAML block present but metadata.schema_type is missing
WARN  [links] dev/prompt/prompt-8df7d823-closed-documents-in-checkers.md: anchor '#10-summary' not found in document headings
WARN  [links] dev/prompt/prompt-8df7d823-closed-documents-in-checkers.md: anchor '#table-of-contents' not found in document headings
```

After the change and before the prompt move, the output on active documents was byte-identical to this (verified with `diff`). The last two lines are findings on this prompt itself, which `deliverable.format_requirements` requires be moved to `dev/prompt/closed/`; once moved, the prompt is a closed document and the checkers are correctly silent on it. That is the behaviour this change introduces, not a regression, and it leaves the 4 findings on the remaining active documents unchanged.

Neither checker reports an error on an active document of `dev/`, so the third stop condition did not apply and `dev/` was not edited beyond the report and the prompt move.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from the Prompt

One addition, no omission or conflict.

**T2 needed a third case for M2 to be detectable.** As `testing.unit_tests` specifies T2 — an active change whose `issue_ref` names an issue that exists only in `closed/`, with and without `schema_type` — the coupling resolves through the closed issue's `NORMAL_RE` file-name key (`issue-1a2b3c4d`), which FR-01 keeps independently of the id index. So T2 as specified passes with or without mutation M2 ("closed ids not added to `doc_index`"), and `validation.mutation_check` requires M2 to fail T2. The two specified cases are implemented as `test_t2_active_change_couples_to_closed_issue`, parametrised over `schema_type` present and absent; `test_t2_active_change_couples_to_closed_master_issue` was added, in which the closed issue is master-named (`issue/closed/issue-recurring-master.md`), so `NORMAL_RE` does not match it, no file-name key is produced, and the coupling resolves only through the id FR-01 adds to `doc_index`. M2 now fails that test and nothing else.

Note for the record that the id of a closed document is indexed only when its class resolves, which FR-01 leaves to `resolve_class` with the relative path: a closed document without `metadata.schema_type` gets no root-key inference (change-e4428fd5 amendment 1), so its id is not indexed and only its file-name key resolves references to it. This is the specified behaviour, not a deviation, but it is the reason the master-named case was needed.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations and Open Points

Observations noticed in passing and **not fixed**, per governance P02.10.1 and the prompt's constraint:

- `protocol_checker.load_workspace` judges `closed/` with `root.replace(workspace_dir, "")` rather than `os.path.relpath`; `str.replace` strips every occurrence of the workspace path, not only the prefix, so a workspace path repeated inside its own subtree would be mis-stripped. The outcome is correct for all realistic inputs, and FR-03 required `load_workspace` to stay unchanged. Aligning it with `linter._in_closed` would remove the asymmetry.
- `linter._in_closed` and the `closed/` test in `protocol_checker.load_workspace` are now two implementations of one rule in two modules. The prompt's constraint was explicit ("Use one helper per module if useful; no shared module"), so this is by instruction, but it is a duplication the planner may want to retire later.
- `linter.resolve_class` still carries its own `"closed" in parts` test, which is a third place the rule is written. It governs class inference, not checking, so FR-01 and FR-02 correctly left it alone.
- `check_bidirectional` reports a *missing* back-reference against the target document rather than the document that is missing the field's partner. With FR-04 this now means an active change gets the finding when its closed issue lacks the back-reference — correct under this change, since only the active document can act, but the message still names `issue_info.coupled_docs.change_ref`, a field of the closed document the reader cannot edit. The message text was required to stay unchanged.
- `check_lifecycle_placement` no longer verifies anything about documents in `closed/`. Nothing else in the framework checks that a document moved to `closed/` carries a terminal status; the change record accepts this risk (`risks`, mitigated by P00.14 being a human-accepted step).
- `test_checkers_complete_on_dev_corpus` asserts 0 errors on `dev/`, which this change makes substantially easier to satisfy: the 114 linter and 20 protocol-checker findings it used to have to keep below the error threshold are gone. The assertion is still meaningful for active documents.

Open points for the planner:

1. Governance Appendix A.5 and the `closed/` rules of `linter.py` and `protocol_checker.py` need the amendment described in change-8df7d823 scope (E), with `governance.md` and `manifest.yaml` at version 12.15. Not done here — the prompt reserves it to the planner after review.
2. `dev/task.md` row "First change after the freeze" is untouched, per the prompt's governance constraint.
3. The change record `change-8df7d823` has `status: proposed`; the issue and change documents were left active as instructed, so their statuses still need advancing after the verification audit.
4. Propagation to GTach and solax-modbus is listed in the change record's `deployment_notes` and was not attempted here. The change record's validation criterion "both checkers report 0 findings on documents in `closed/` ... for a GTach copy" was not verifiable in this session: no GTach copy is present in this repository, and the constraints allow no network. It is verified for `dev/` (§4.1).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

| Item | Value |
|---|---|
| Session branch | `session/change-8df7d823-closed-documents-in-checkers` |
| Starting commit | `0722e39791ce6760bd48a4422ce475b8f26697c2` (`docs(dev): add T-Doc triple 8df7d823 to exclude closed documents from checkers`) |
| Branch not merged into `main` | Correct — the operator merges fast-forward after planner review (CLAUDE.md §4.0) |

| Commit | Type | Subject |
|---|---|---|
| `4f7e844` | `fix(engine)` | checkers skip closed documents (change-8df7d823) |
| `c2f2589` | `test` | closed documents are not checked (change-8df7d823, FR-05) |
| see §7.1 | `docs(dev)` | report and prompt move for change-8df7d823 |

### 7.1 Scope of the diff

`git diff 0722e39..HEAD --stat` over the first two commits touches only the four source and test files of `deliverable.files`:

```
 ai/engine/src/linter.py               |  60 ++++++++--
 ai/engine/src/protocol_checker.py     | 134 ++++++++++++++++------
 tests/engine/test_linter.py           | 137 +++++++++++++++++++---
 tests/engine/test_protocol_checker.py | 207 +++++++++++++++++++++++++++-------
```

The third commit adds this report and performs the prompt move (`git mv dev/prompt/prompt-8df7d823-closed-documents-in-checkers.md dev/prompt/closed/`); its hash is recorded in the push, since a commit cannot contain its own hash.

Two items in the working tree at the start of the session are **not** part of any commit and were left untouched: a modification to `.gitignore` (adding `**/graphify-out`) and two untracked files, `dev/reports/report-7aca6ac1-scheduled-daily-2026-11-26.md` and `dev/reports/report-cc044d1c-scheduled-daily-2026-11-28.md`. All files were staged by name, never with `git add -A`.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-11-30 | Initial report for change-8df7d823 |

---

Copyright (c) 2026 William Watson. MIT License.
