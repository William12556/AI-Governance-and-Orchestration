# Implementation Report: open_review Refused for an Archived Session, _log_url Residual, Composer Disabled Style

Created: 2026 December 18

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-ed2e387d (change-ed2e387d; audit-dc05ba17 F-01, O-01, O-04, O-05) is implemented.

- **FR-01:** `open_review`'s `work()` calls `self._check_writable(entry)` immediately after `entry, _ = self.open_item(uuid)`. An archived session gives 409 'The session is archived; restore it first'; no review or supersede is appended and no reply starts.
- **FR-02:** `_log_url`'s no-netloc branch is `s = url.rsplit('@', 1)[-1]`, then the cut at the first `#` and the first `?`. The netloc branch and the `'<url>'` fallback are unchanged. The four prompt examples give `127.0.0.1/v1`; the Q1 outputs of `test_webui_hardening_archived.py` are unchanged.
- **FR-03:** `app.css` has `.composer textarea:disabled,.ctool select:disabled{opacity:.65;cursor:not-allowed}` directly after `.composer textarea:focus-visible{…}`.
- **FR-04:** the P1 deviation paragraph of `tests/webui/test_webui_load_error_log.py` is replaced by a change-ed2e387d paragraph. P1 checks every record for all four inputs; the `SCHEMELESS_USERINFO` branch is removed and the constant stays as a parameter value.
- **FR-05:** design-7d400678 v1.22: the §9.1 sentence as written in change-ed2e387d FR-05, the Status line (`2026-12-18 (v1.22)`) and Version History row 1.22.
- **Result:** full suite 1450 passed, 4 skipped, no failures (baseline: 1441 passed, 4 skipped). R1 to R5 pass, M1 to M4 each fail their tests, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/runner.py` | FR-01: `_check_writable` call in `open_review`; method docstring and module docstring paragraph |
| `ai/core/src/providers.py` | FR-02: no-netloc branch of `_log_url`; function docstring and module docstring paragraph |
| `ai/webui/static/app.css` | FR-03: the disabled rule; header comment line |
| `tests/webui/test_webui_load_error_log.py` | FR-04: docstring paragraph; P1 checks all records for all inputs (the permitted strengthening of an existing assertion) |
| `tests/webui/test_webui_archived_review.py` | New: R1 (with the edge case), R2, R3, R4 |
| `dev/design/design-7d400678-web-gui.md` | FR-05: §9.1 sentence, Status line, Version History 1.22 |
| `dev/reports/report-ed2e387d-archived-review-log-url-residual.md` | New: this report |
| `dev/prompt/prompt-ed2e387d-archived-review-log-url-residual.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (starting commit, before any edit) | 1441 passed, 4 skipped, 0 failed |
| Final (after all source and test commits) | 1450 passed, 4 skipped, 0 failed |

The nine new tests are R1 (two), R2 (four), R3 (two) and R4 (one).

### 3.2 Requirement Tests

| Test | Requirement | Result |
|---|---|---|
| R1 `test_r1_archived_session_refuses_open_review` | FR-01: archived item session of a work item whose change stage needs approval (set up as probe P-B); POST `/api/reviews` gives `409 {"error": "The session is archived; restore it first"}`; the sessions folder is byte-identical; the provider is not called; after Restore the same request gives 201 with an open review | pass |
| R1 edge `test_r1_edge_archived_session_with_open_review` | FR-01: an archived session that already holds an open review gives 409; folder byte-identical; provider not called | pass |
| R2 `test_r2_log_url_last_at_first` | FR-02: `user:pa/ss@…`, `user:pa?ss@…`, `user:pa#ss@…`, `http:/user:s3cret@…` each give `127.0.0.1/v1` | pass |
| R3 `test_r3_live_queries_log_no_credential` | FR-02: both live queries for `user:pa?ss@127.0.0.1/v1` and `http:/user:s3cret@127.0.0.1/v1` at DEBUG; no record holds `pa?ss`, `user:` or `s3cret` | pass |
| R4 `test_r4_composer_disabled_style` | FR-03: the rule is present once, after the focus-visible rule; the header comment names change-ed2e387d | pass |
| R5 `test_p1_warning_without_credentials` | FR-04: all records checked for all four inputs | pass |

### 3.3 Mutations

Each mutation was applied in its own copy of the working tree and the full offline suite was run there. None was committed.

| Mutation | Failing tests | Killed |
|---|---|---|
| M1: the `_check_writable` call removed from `open_review` | R1 and R1 edge (2 failed, 1448 passed) | yes |
| M2: `_log_url` back to the change-dc05ba17 order | R2 (all four) and R3 (both) (6 failed, 1444 passed) | yes |
| M3: the CSS rule removed | R4 (1 failed, 1449 passed) | yes |
| M4: the `SCHEMELESS_USERINFO` branch restored in P1, with `_log_url` mutated as in M2 | R2 (all four) and R3 (both); R5 (P1) passes (6 failed, 1444 passed) | yes, by R3 (and R2), not by R5 |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same four `[yaml]`/`[links]` warnings in design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (R1, test file):** the edge case of the prompt (an archived session with an existing open review) is a second test in `test_webui_archived_review.py`; the prompt lists no test id for it.
- **D-02 (commits):** a fifth implementation commit removes an unneeded `ai/core` link from the R1 fixture, which was found after the test commit; the history is not rewritten. The final suite run follows that commit.

No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: `open_review` keeps its 404 and 400 checks before the 409; a request for an unknown item or a stage that needs no approval on an archived session gives 404 or 400, not 409.
- O-02: `open_item` runs before `_check_writable` and may rewrite an archived session's index entry when the work item's title changed (`SessionStore.create` stores a differing title); it writes no event. R1 does not exercise a title change.
- O-03: M4 shows that under the change-dc05ba17 order P1's input `user:s3cret@127.0.0.1/v1` already yields no credential, so P1 cannot detect M2; R2 and R3 carry that coverage.
- O-04: under M1 the R1 edge test fails with 200 (the unchanged open review is returned), so it also guards the refusal ahead of the open-review lookup.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/stoic-albattani-cguq4d`
- **Starting commit:** `a159634`, equal to `origin/main` after `git fetch` at the start of the session (the commit that adds this prompt)

| Commit | Message |
|---|---|
| `57d0ccb` | fix(webui): refuse open_review for an archived session; composer disabled style |
| `a59cc73` | fix(core): _log_url keeps the text after the last '@' before cutting query and fragment |
| `7c28b58` | test(webui): archived open_review, _log_url residual forms, composer style; P1 checks all records |
| `9cb39d6` | docs(dev): design-7d400678 v1.22, archived-session write refusal and its exceptions |
| `1bf611c` | test(webui): drop the unneeded ai/core link from the R1 fixture |

The commit that adds this report and moves the prompt to `dev/prompt/closed/` follows these commits. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial report: implementation complete; tests, mutations, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
