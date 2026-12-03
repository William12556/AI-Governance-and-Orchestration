# Implementation Report: Closed Items on the Dashboard (prompt-b572aa29)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session branch, starting commit and commit hashes](#70-session-branch-starting-commit-and-commit-hashes)
- [Version History](#version-history)

---

## 1.0 Summary

- Stopped before implementation under the stop condition "on a conflict with existing code or tests". FR-02 conflicts with an existing assertion of `test_t8_notices` (§5.0).
- No source or test file was changed. The prompt is not closed and stays in `dev/prompt/`.
- FR-01 alone has no conflict found, but it was not implemented separately: the prompt treats FR-01 and FR-02 as one change with shared tests (T1 covers both).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `dev/reports/report-b572aa29-closed-items-dashboard.md` | New (this report) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

### 3.1 Baseline

`python3 -m pytest tests/engine tests/webui tests/core -q` at 4da4ff6: 1033 passed, 4 skipped, 0 failed.

### 3.2 Conflict confirmation (not committed)

- Probe: the fixture of `test_t8_notices` (fixture project plus `ai/workspace/issues/closed/issue-ddddddd4-delta.md`, status `draft`) gives item `ddddddd4` with `closed` true and the anomaly `ai/workspace/issues/closed/issue-ddddddd4-delta.md: closed with status 'draft'`.
- Temporary edit of `status.py` (anomaly notices only for items with `closed` false), then `pytest tests/webui/test_webui_services.py -k t8`: `test_t8_notices` fails at `assert "ai/workspace/issues/closed/issue-ddddddd4-delta.md: closed with status 'draft'" in notices`. The edit was reverted with `git checkout`.

### 3.3 Final run, new tests, M1 to M3

Not run: no implementation (§1.0).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | unchanged (no governed document edited besides this new report) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | unchanged |

The final figures are recorded after the report commit in §7.0.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **Stop: FR-02 conflicts with `test_t8_notices`.** `tests/webui/test_webui_services.py::test_t8_notices` (change-1577d969 T8) creates item `ddddddd4` whose only document is `issues/closed/issue-ddddddd4-delta.md` with status `draft`, and asserts that its anomaly `closed with status 'draft'` is among the notices and that there are exactly 4 notices. That item is closed under the rule of `items.py:178` (every document in `closed/`). FR-02 requires item anomaly notices only for items that are not closed, and the prompt's own T1 requires that a closed item's "document closed with a non-complete status" anomaly produce no notice. The two cannot both hold, and the prompt's constraints keep existing assertions unchanged. The planner must decide one of:
  1. Amend T8 (e.g. give `ddddddd4` a second, active document, so the item is open and its anomaly is still shown), and authorise that edit to the existing test; or
  2. Keep anomaly notices for closed items (FR-02 limited to waiting entries and inactive notices), and drop the anomaly part of the prompt's T1 and M3.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-02 vs T8: conflict as in §5.0; the anomaly that T8 checks ("closed with status") can, by its nature, arise on a fully closed item, so option 2 of §5.0 would keep the only notice that flags a mis-closed record.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

- Session branch: `claude/determined-galileo-2v1ar2`
- Starting commit: `4da4ff6f45f0f5ce9ac109d4e4c25f0ba45d131a`
- Commits: this report only (`docs(dev)`); its hash is the branch head after push.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: stopped on the FR-02 conflict with test_t8_notices; no source change; prompt left active |

---

Copyright (c) 2026 William Watson. MIT License.
