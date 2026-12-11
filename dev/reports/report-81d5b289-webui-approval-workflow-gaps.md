# Implementation Report: Web GUI Approval Workflow Gaps (prompt-81d5b289)

Created: 2026 December 11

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

prompt-81d5b289 (change-81d5b289, issue-81d5b289; web GUI increment 3, change 1) is **stopped**. The stop condition for a conflict with existing tests not covered by the permissions applies.

- The design v1.10 text (FR-10) is applied exactly, in a separate first commit.
- FR-01 (rule (iii)) and FR-02 (next action) were implemented in `ai/webui/src/services/items.py` and the full suite was run. Two existing assertions outside the permitted list then fail (§5.0). A third fails as the prompt permits.
- The `items.py` edit is not committed: it was reverted after the run. FR-03 to FR-09 were not started. No test was added and the prompt stays in `dev/prompt/`.

The planner must decide how the two conflicting assertions are handled before the implementation continues (§5.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change | Contents |
|---|---|---|
| `dev/design/design-7d400678-web-gui.md` | modified (FR-10) | design_text (a) to (g) only |
| `dev/reports/report-81d5b289-webui-approval-workflow-gaps.md` | new | this report |

No source or test file is changed on the branch, so no existing assertion was changed.

The experimental `items.py` edit, reverted after the run, did the following:
- It added rule (iii) to `approval_stages`, with the document kind from `approvals.stage_kind` and the kind's `approval_from` and `approval_to`.
- It made `_next_action` take the item's approvals, as FR-02 orders.
- It added the `engine` field in `_build`.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Command | Result |
|---|---|---|
| Baseline (bd313be, before any edit) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1251 passed, 4 skipped |
| With FR-01, FR-02 and FR-05 (engine field) in `items.py` only | same | 3 failed, 1248 passed, 4 skipped |

The three failures with the experimental edit:

| Test | File:line | Cause | Covered by the permissions |
|---|---|---|---|
| `test_t5_document_missing_gives_planner` | `tests/webui/test_webui_services.py:143` | The change of A is written with status proposed, so rule (iii) lists `change`. The next action is now `You: approve change` instead of `Planner: write the change document` (FR-02, the approvals first). | Yes: next_action (FR-02); the prompt names this line |
| `test_t8_refusals` | `tests/webui/test_webui_approvals.py:452` | approve.py run in a terminal records the approval but does not set the status. The change document stays proposed, so rule (iii) still lists `change`. The Approve of the open review returns 200 instead of 409 "no longer needs approval" (FR-01). | No |
| `test_t10_dashboard_entries` | `tests/webui/test_webui_approvals.py:532` | U has a complete, proposed change. Before, its next action was `Planner: write the change document`: the first missing entry is the document entry, whose status proposed is not in [approved, implemented, verified]. Now it is `You: approve change` (FR-02). `services/status.py` derives the Waiting for you approval entries from `next_action`, so a second `approval` entry appears and the kinds list differs (FR-02). | No: the assertion is on the dashboard's waiting kinds, not on next_action |

T1 to T10, the browser smoke and the mutations M1 to M8 were not run: the work stopped before they were written.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | After the design commit |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same warnings: missing `metadata.schema_type` in three designs, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | Not re-run; the design commit changes no protocol input |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

**D-01: stop on a test conflict (stop condition 1).** The constraints let an existing assertion change only in the cases listed: next_action wording (FR-02), context block lines, the added keys, and the FR-08 message text. Two assertions change for other reasons.

1. `tests/webui/test_webui_approvals.py:452` (`test_t8_refusals`, case "no longer"): FR-01 as written lists a stage whose open document has `approval_status.from`, even when a committed approval already matches its documents. After approve.py run in a terminal, the status stays proposed, so the GUI offers the approval again and Approve succeeds (200).
2. `tests/webui/test_webui_approvals.py:532` (`test_t10_dashboard_entries`): the FR-02 next action of a work item with a proposed change becomes `You: approve change`. The dashboard derives its approval entries from that next action, so the expected waiting kinds change.

Options for the planner:

- **(a)** Permit both assertions to change: 452 to expect 200 (re-approval offered while the status is proposed), and 532 to expect the additional `approval` entry. FR-01 and FR-02 stay as written.
- **(b)** Narrow rule (iii) to a stage whose committed approval does not match its current documents (`stages.approval_mismatch`), or which has no committed approval. After a status reset by a group revision, the document changes, so T1 is still met. A terminal approval of unchanged documents is no longer re-offered, so 452 is kept. Assertion 532 still needs permission (FR-02).
- **(c)** Narrow FR-02 so that the approvals come first only when the stage's document entry is not missing. This keeps 532 and 143 but contradicts the T3 expectation for "a proposed change and no approval".

Recommendation: (b) for FR-01 and permission for 532. Under (b) an approval is re-offered only when the content changed. That follows the blob-hash rule that M2 adopts. The dashboard entry for a complete proposed change is the intended effect of L-01.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: Stopped at D-01 after the baseline and the design commit; no code, test or prompt move is committed.
- O-02: approve.py does not set the document status. An approval recorded outside the GUI leaves a proposed change proposed, and FR-01 as written treats that as a pending approval.
- O-03: `services/status.py` builds the Waiting for you approval entries from `next_action`, so every FR-02 change of the next action also changes the dashboard.
- O-04: FR-01 needs `approvals.stage_kind` in `items.py`. `services/approvals.py` imports `services/items.py`, so the import must be local to the function to avoid an import cycle.
- O-05: Three existing tests open reviews without a binding through `reviews.record_review` (`test_t3_assess_approval`, `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions`). Under FR-04 (a), a view supersedes them. Their current assertions do not depend on the state after a view, but this should be re-checked when FR-04 is implemented.
- O-06: Live check in solax-modbus: not applicable until the change is implemented.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- Branch: `claude/compassionate-thompson-awp23f`
- Starting commit: `bd313bed8dd90b97f53598a79930f2c80753f613` (origin/main)

| Commit | Message |
|---|---|
| `58a2576` | docs(dev): design-7d400678 v1.10 (approval workflow gaps) |
| this commit | docs(dev): report-81d5b289 (stopped at a test conflict) |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-11 | Initial report (stopped at D-01) |

---

Copyright (c) 2026 William Watson. MIT License.
