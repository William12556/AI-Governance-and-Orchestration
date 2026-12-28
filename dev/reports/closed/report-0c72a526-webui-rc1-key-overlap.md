Created: 2026 December 23

# Implementation Report: Web GUI RC1 Key Overlap and Linked Audit Index

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-0c72a526 (change-0c72a526) is implemented completely.

| Requirement | State |
|---|---|
| FR-01 No piece of a key or of an address part in a provider's error text, also when occurrences overlap | Met |
| FR-02 No SHIP while `audit-index.md` exists but is not read | Met; for an index without read permission see §5.0, 1 |

**Result:** full suite 3024 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.14.6. L1 to L3 pass. Each mutation U1 to U6 is detected. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | `_redacted` finds every occurrence, joins those that share a character and replaces each joined range once (FR-01) |
| `ai/engine/src/orchestrator.py` | `_check_audit_scope` refuses an index that exists but is not read, with the text `_INDEX_NOT_READ`; two console lines and one log line in `run_loop` (FR-02) |
| `ai/engine/doc/guide-engine-operations.md` | Version 1.43: §2.4 |
| `tests/engine/test_rc1_state_reads.py` | L1 to L3 added; `test_j6_the_audit_index` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Python 3.11.18 | Python 3.14.6 |
|---|---|---|
| Baseline (`0f61281`) | 2969 passed, 2 skipped | 2969 passed, 2 skipped |
| Final (`c2fbdd8`) | 3024 passed, 2 skipped | 3024 passed, 2 skipped |

The runs were made in clean clones, one after the other, without other load. Both skips are the same in all runs: a case-sensitive file system, and root as the user. The new cases are 55. After `c2fbdd8` only this report and the move of the prompt were committed. Both runs with 3.11 ended with the same warning (a subprocess transport of the standard library closed after its event loop, `test_r3_exception_before_the_process_starts`).

| Id | Covered |
|---|---|
| L1 | 17 texts for both provider classes, with the part in the configured address and in the address of the SDK client: the rows of audit-9981cccd §5.2, the text that J2 missed, a part over the end of the key, two parts that overlap, a form that overlaps itself, matches that only touch, a second pass |
| L1, random | 5000 texts for each class over the alphabet `abc`, seed 20261223, against a check that marks each character. It compares the uncovered characters and also the complete text, so the number of replacements is checked too |
| L2 | `main_async`, three provider kinds, HTTP 401 while waiting for the provider and during the call; log, `BLOCKED.md`, console and blocked detail |
| L3 | A link to an index with open items, to one with all items checked and to a text without items, and a folder with this name, from the start; the link made during the work and during the review, in an audit run and in a loop run; the four unchanged states; the return to a regular file |

**Mutations** (each in its own clone of `c2fbdd8`, not committed, Python 3.14.6, `test_rc1_state_reads.py`; the unmutated clone: 132 passed):

| Id | Failed cases |
|---|---|
| U1 The former `re.sub`, longest first | L1 (22), L2 (6) |
| U2 Search goes on after the end of a match | L1 (6) |
| U3 Ranges that touch are joined | L1 (8) |
| U4 New check removed | L3 (9), J6 (1) |
| U5 Check after `if original_count is None` | L3 (7), J6 (1) |
| U6 `lexists` instead of `exists` | L3 (1, the dangling link) |

**Duration of `_redacted`:** 0.6 s for 1 MB of one repeated character that a part and the key also consist of.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Start | End |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four warnings concern documents this change does not touch.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

1. **FR-02, index without read permission (deviation in part).** The change names "unreadable" among the states that are not read. For a regular file without read permission the reader raises `PermissionError`, and the run ends with it, as before: no SHIP, no `.complete`, `run.json` holds the error's name. The file is named on stderr only, not in the feedback or the log. The exception already occurs in `_snapshot_audit_index`, before the changed check; a text for it needs a change of the common reader `_state_bytes`, which is outside the two functions. Confirmed with a simulated error at `0f61281` and `a402f66`, at the start and during the work.
2. **FR-02, constant.** The error text is the module constant `_INDEX_NOT_READ`, so that `run_loop` can tell this case from a changed item count.
3. **FR-02, SHIP gate.** Its console line did not say "item count changed" but "scope violation". In the new case this line and its log line now say "audit-index.md is not read". All texts of a real scope violation are unchanged.
4. **Existing test.** `test_j6_the_audit_index` now expects exit code 1 and an empty archive. No other existing assertion or fixture was changed.
5. **Newest Python.** 3.14.6 is the newest stable release that uv offers; 3.15 is a beta.
6. **Session branch.** The branch that the cloud environment assigned was used. It stood at `origin/main`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Second pass.** A second pass can change a text when the characters before a replacement and the beginning of `API-KEY-REDACTED` together form an address part (part `x-API`, text `x-` and the key). It then removes these characters too; nothing becomes visible.
2. **Index replaced during a run.** When a run starts with a linked index and the index becomes a regular file later, the coverage check works, but the scope lock has no item count to compare with.
3. **macOS.** The suite ran on Linux. The run on macOS follows after the merge, as the prompt's notes say.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/lucid-cerf-fqmb7f`; starting commit `0f6128174c5e65290466fa5d28d791f57203bd41`. Not merged; no pull request.

| Commit | Content |
|---|---|
| `b98c06240943a6c5f3c115833a65a50792edd28e` | FR-01; L1, L2 |
| `a402f66367f2bf2bbdb9af3ae0f7ef00a154bcd4` | FR-02; L3 |
| `c2fbdd8d72a706abd44f9f6c48d5701a46aeaf86` | Guide |
| The commit of this report | Report 1.0; prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial report (prompt-0c72a526) |

---

Copyright (c) 2026 William Watson. MIT License.
