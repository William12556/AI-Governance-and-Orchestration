# Implementation Report: _log_url with '@' in a No-Netloc Query or Fragment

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

prompt-ad2cccfe (change-ad2cccfe; audit-ed2e387d F-01) is implemented.

- **FR-01:** `_log_url`'s no-netloc branch first computes `at = url.rfind('@')` and `cuts = [i for i in (url.find('?'), url.find('#')) if i != -1]`; if `at != -1 and cuts and min(cuts) < at`, it returns `'<url>'`. The change-ed2e387d body follows unchanged. The netloc branch and the exception fallback are unchanged.
- All outputs listed in change-ad2cccfe `technical_details.proposed_behavior` hold (T1, T2, T4).
- **Result:** full suite 1460 passed, 4 skipped, no failures (baseline: 1450 passed, 4 skipped). T1 to T4 pass, M1 to M3 each fail their tests, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | FR-01: guard in the no-netloc branch of `_log_url`; function docstring paragraph, code comment and module docstring paragraph naming change-ad2cccfe FR-01 |
| `tests/webui/test_webui_archived_review.py` | Module docstring paragraph; R2 parametrized with expected values, where `'user:pa?ss@127.0.0.1/v1'` and `'user:pa#ss@127.0.0.1/v1'` now expect `'<url>'` (the permitted change); T1, T2, T3 added |
| `dev/reports/report-ad2cccfe-log-url-at-in-query.md` | New: this report |
| `dev/prompt/prompt-ad2cccfe-log-url-at-in-query.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (starting commit, before any edit) | 1450 passed, 4 skipped, 0 failed |
| Final (after the source and test commits) | 1460 passed, 4 skipped, 0 failed |

The ten new test cases are T1 (4), T2 (5) and T3 (1).

### 3.2 Prompt Tests

| Test | Scenario | Result |
|---|---|---|
| T1 | `_log_url` of the four '@'-in-query or fragment forms gives `'<url>'` | Pass |
| T2 | The four listed forms keep `127.0.0.1/v1/models/m1`, `127.0.0.1/v1`, `127.0.0.1/v1`, `omlx.local/v1`; edge case `omlx.local/v@1` gives `1` | Pass |
| T3 | Both live queries with base_url `omlx.local/v1?u=a@b&token=s3cret`, DEBUG capture of all loggers: no record holds `s3cret` or `token=` | Pass |
| T4 | R2 with the two permitted expectation changes; R3, and Q1, Q2 of `test_webui_hardening_archived.py`, unchanged | Pass |

### 3.3 Mutations

Each mutation was applied to a separate copy of the tree (not committed) and the full suite run there.

| Mutation | Result | Failing tests |
|---|---|---|
| M1: guard removed | 7 failed, 1453 passed, 4 skipped | T1 (all four), T3, R2 `pa?ss` and `pa#ss` |
| M2: `url.find('@')` instead of `url.rfind('@')` | 1 failed, 1459 passed, 4 skipped | T1 `user:s3cret@omlx.local/v1?u=a@b&token=s3cret` |
| M3: only `'?'` considered | 2 failed, 1458 passed, 4 skipped | T1 `omlx.local/v1#a@b&token=s3cret`, R2 `pa#ss` |

Each mutation fails the tests the prompt names.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final counts were taken with this report and the prompt move in the working tree.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- The first baseline run failed at collection (6 errors) because the engine and web GUI requirements were not installed; after `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` the baseline was 1450 passed, 4 skipped.
- R2 was converted from a single expected value to `(url, expected)` parameters to carry the two permitted `'<url>'` expectations; the other two R2 cases keep `127.0.0.1/v1`.
- T2 adds the prompt's edge case (`'@'` only in the path, no `'?'` or `'#'`) as a fifth parameter; it pins the existing body's output `1` for `omlx.local/v@1`.
- In M1 the failing T3 run logged the text after the last '@' at DEBUG (e.g. `b&token=s3cret/admin/api/models`), which holds the credential; the WARNING lines carried only the exception type `ValueError`, as change-e7d4d183 requires.
- The linter's 4 warnings are pre-existing and unrelated to this change.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Session branch:** `claude/compassionate-ritchie-x2l5xe`
- **Starting commit:** `5b8edf0`, equal to `origin/main` after `git fetch` at the start of the session (the commit that adds this prompt)

| Commit | Message |
|---|---|
| `951fd1b` | fix(core): _log_url gives '<url>' for '@' in a no-netloc query or fragment |
| `a07def0` | test(webui): change-ad2cccfe T1 to T4 for _log_url |

The commit that adds this report and moves the prompt to `dev/prompt/closed/` follows these commits. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial report: implementation complete; tests, mutations, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
