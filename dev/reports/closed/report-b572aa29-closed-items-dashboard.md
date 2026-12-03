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

- v1.0 (first session) stopped on the conflict between FR-02 and `test_t8_notices` (§5.0). The operator decided amendment 1 (2026-12-03): a closed item adds no notice of any kind; T8 may give item `ddddddd4` one active document.
- v1.1 (resumed session): FR-01 and FR-02 implemented; T8 changed as amendment 1 permits; T1 and T2 added. All tests pass; M1 to M3 each fail T1; both checkers unchanged.
- The prompt is closed (`dev/prompt/closed/`); the issue and change documents remain active.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `ai/webui/src/services/items.py` | FR-01: `_build` computes `closed` once; `inactive` is false when the item is closed |
| `ai/webui/src/services/status.py` | FR-02: `open_items` defined before the waiting list; approval and ready entries, inactive notices and item anomaly notices iterate over `open_items` (the pipeline already did) |
| `tests/webui/test_webui_services.py` | T1, T2 and fixture `closed_item` added; `test_t8_notices` adds `ai/workspace/change/change-ddddddd4-delta.md` (status `proposed`) per amendment 1 |
| `dev/reports/report-b572aa29-closed-items-dashboard.md` | v1.0 stop report; v1.1 this update |
| `dev/prompt/closed/prompt-b572aa29-closed-items-dashboard.md` | Moved from `dev/prompt/` |

`tests/webui/fixture_project.py` was not changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

### 3.1 Baseline

- v1.0 at 4da4ff6: 1033 passed, 4 skipped, 0 failed.
- v1.1 at ad10d8a (after merging origin/main), before any edit: 1033 passed, 4 skipped, 0 failed (`python3 -m pytest tests/engine tests/webui tests/core -q`). The first attempt had 3 collection errors because the container lacked the dependencies; resolved by the prompt's setup command, not by a code change.

### 3.2 Conflict confirmation (v1.0, not committed)

- Probe: the fixture of `test_t8_notices` (fixture project plus `ai/workspace/issues/closed/issue-ddddddd4-delta.md`, status `draft`) gives item `ddddddd4` with `closed` true and the anomaly `ai/workspace/issues/closed/issue-ddddddd4-delta.md: closed with status 'draft'`.
- Temporary edit of `status.py` (anomaly notices only for items with `closed` false): `test_t8_notices` fails at the anomaly assertion. Reverted.

### 3.3 Final run

Same command after the change: 1035 passed, 4 skipped, 0 failed (baseline plus T1 and T2). `tests/webui/test_webui_services.py`: 22 passed.

### 3.4 New tests

| Test | Fixture | Result |
|---|---|---|
| `test_b572aa29_t1_closed_item_no_waiting_no_notice` | Item `eeeeeee5`: `issues/closed/issue-…-epsilon.md` (status `open`), `change/closed/change-…-epsilon.md` (`approved`), `change/closed/change-…-epsilon-draft.md` (`proposed`), committed 10 days ago; next action `You approve change`; anomaly `…-epsilon-draft.md: closed with status 'proposed'` | Pass: `closed` true, `inactive` false; no waiting entry and no notice names the UUID |
| `test_b572aa29_t2_reopened_item_waiting_and_notices` | Same, then `git mv` of the approved change document to `change/` committed 10 days ago | Pass: `closed` false, `inactive` true; approval entry, inactive notice and every anomaly of the item among the notices |

The prompt's T1 suggested "a document closed with a non-complete status" as the anomaly. A closed issue with a non-complete status keeps the item at the issue stage (next action Planner), not at an approval stage; the anomaly is therefore placed on a second change document, so the stage's evidence stays complete through the approved one (§6.0).

### 3.5 Mutations (not committed; full offline suite each)

| Mutation | Result | First failing test |
|---|---|---|
| M1: `inactive` ignores `closed` | 1 failed, 1034 passed, 4 skipped | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |
| M2: both waiting loops over `all_items` | 1 failed, 1034 passed, 4 skipped | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |
| M3: anomaly notices over `all_items` | 1 failed, 1034 passed, 4 skipped | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |

Sources were restored after each mutation; the committed diff was checked against the intended one.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final figures were taken after the source and test commits; they are re-run after the report commit and prompt move (§7.0).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- v1.0: stop under "conflict with existing code or tests". `test_t8_notices` asserted an anomaly notice for item `ddddddd4`, whose only document was closed; FR-02 forbids it. Options offered: (1) amend T8 so the item is open; (2) keep anomaly notices for closed items. The operator chose option 1 (amendment 1, 2026-12-03).
- v1.1: none. The T8 edit is the one amendment 1 permits; the notice count stays 4.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- With FR-02, a document closed with a non-complete status on a fully closed item is no longer shown anywhere on the Dashboard; it remains in the item's `anomalies` (details panel) and in `stages.py` output.
- The T1 anomaly could not be a closed issue with a non-complete status: that leaves the item at the issue stage (Planner), not at an approval stage (§3.4).
- The first test run in a fresh container fails at collection until the engine and webui requirements are installed.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

- Session branch: `claude/determined-galileo-2v1ar2`
- v1.0 starting commit: `4da4ff6f45f0f5ce9ac109d4e4c25f0ba45d131a`; v1.0 commit `ac300dd` (this report).
- v1.1 starting commit: `ad10d8a06cd0faf873b19e7736faa747cdc71166` (merge of origin/main at `ad24c70`, amendment 1).
- `a32971c` fix(webui): closed work items add no waiting entry and no notice
- `48459e8` test(webui): closed items on the dashboard (change-b572aa29 T1, T2)
- docs(dev) commit with this report v1.1 and the prompt move: the branch head after push.
- Not merged into `main`; no pull request.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: stopped on the FR-02 conflict with test_t8_notices; no source change; prompt left active |
| 1.1 | 2026-12-03 | Resumed under amendment 1: FR-01, FR-02, T8 change, T1, T2, M1 to M3; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
