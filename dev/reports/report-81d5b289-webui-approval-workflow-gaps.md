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

prompt-81d5b289, as amended (amendment 1), is **implemented**. It covers change-81d5b289 and issue-81d5b289 (web GUI increment 3, change 1).

- FR-10 (design v1.10) was applied by the first session (58a2576, merged into main) and is not re-applied.
- FR-01 to FR-09 are implemented in `services/items.py`, `services/approvals.py`, `chat/reviews.py`, `chat/runner.py`, `chat/context.py`, `chat/tools.py`, `static/chat.js` and the one line of `planner-profile.yaml`.
- D-01 (report v1.0) is resolved by amendment 1, option (a). FR-01 stays as written. The assertions at `test_webui_approvals.py` 452 and 532 change as permitted, and T2 keeps the intent of the old 'no longer' case for a prompt.
- T1 to T10 pass (25 tests in `tests/webui/test_webui_approval_gaps.py`). The full suite has no failures: 1276 passed and 4 skipped, against 1251 passed and 4 skipped at baseline.
- Each mutation M1 to M8 fails its target test. All nine browser smoke steps pass. Both checkers report 0 errors.
- The prompt is moved to `dev/prompt/closed/`. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change | Requirements |
|---|---|---|
| `ai/webui/src/services/items.py` | `approval_stages` rule (iii); `_next_action(manifest, item, approvals)`; `engine` field in `_build` | FR-01, FR-02, FR-05 |
| `ai/webui/src/services/approvals.py` | `status_undone` in the result of `approve()` | FR-08 |
| `ai/webui/src/chat/reviews.py` | `binding_of`, `changed`, `supersede`; `state` returns `superseded`; `annotate` adds `superseded` and `approval.status_undone`; `build_review` stores `binding`; `record_approval` stores `status_undone` | FR-03, FR-04, FR-08 |
| `ai/webui/src/chat/runner.py` | superseding in `view` (a), `open_review` (b) and the `check()` of `approve` (c); `start(origin=)`; `edit` and `delete_event` refuse the review request (400); `status_undone` passed to `record_approval` | FR-04, FR-07 (c), FR-08 |
| `ai/webui/src/chat/context.py` | Engine and Approvals pending lines; engine run evidence (`EVIDENCE_CHARS` = 8000); approve.py pointer in the Missing lines; `item_status` adds `evidence` | FR-05, FR-06, FR-07 (a) |
| `ai/webui/src/chat/tools.py` | `work_status` description only | FR-05 |
| `ai/governance/software-engineering/planner-profile.yaml` | the one line, now two lines | FR-07 (b) |
| `ai/webui/static/chat.js` | 'Review request' label with Copy instead of Edit and Delete; conditional failure sentence; superseded card line without Approve | FR-07 (c), FR-08, FR-09 |
| `tests/webui/test_webui_approval_gaps.py` | new: T1 to T10 | all |
| `tests/webui/test_webui_approvals.py` | assertions changed as permitted (below) | amendment 1 (d), (e), (f) |
| `tests/webui/test_webui_services.py` | one assertion changed as permitted (below) | FR-02 |
| `dev/reports/report-81d5b289-webui-approval-workflow-gaps.md` | v1.1 | — |
| `dev/prompt/prompt-81d5b289-webui-approval-workflow-gaps.md` | moved to `dev/prompt/closed/` | — |

`ai/webui/src/server.py` and `ai/webui/static/app.css` are not changed. The existing routes already map `RequestError` 400 and 409. The superseded card uses the existing classes `.msg.prop.superseded` and `.pstate.superseded`, which the card receives through its state class.

Changed existing assertions:

| File:line | Test | Change | Reason |
|---|---|---|---|
| `tests/webui/test_webui_services.py:144` | `test_t5_document_missing_gives_planner` | expects `{who: You, what: approve change}` instead of `{who: Planner, what: write the change document}` | FR-02: the proposed change is listed by FR-01 rule (iii), and approvals come first (next_action wording) |
| `tests/webui/test_webui_approvals.py:456-457` (was 452) | `test_t8_refusals`, case 'no longer' | expects 200 and `status_set.value` approved instead of 409 | amendment 1 (d), FR-01; the 409 path is kept by `test_t2_terminal_approval_of_a_prompt` |
| `tests/webui/test_webui_approvals.py:538` (was 532) | `test_t10_dashboard_entries` | the waiting kinds gain the second `approval` entry (U) | amendment 1 (e), FR-02 |
| `tests/webui/test_webui_approvals.py:539, 541, 543` (were 533, 535, 537) | `test_t10_dashboard_entries` | indexes `waiting[2..4]` become `waiting[3..5]`; the compared values are unchanged | consequence of (e): the added entry shifts the list |
| `tests/webui/test_webui_approvals.py:233-234` | helper `_review` | adds `review["binding"]` from `reviews.binding_of`; no assertion changed | amendment 1 (f) |

No other existing assertion changes. The line 128 next_action assertion, the context block assertion at `test_webui_chat_services.py:203`, and every whole-dict comparison still pass unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

Suite runs (`python3 -m pytest tests/engine tests/webui tests/core -q`):

| Run | Commit | Result |
|---|---|---|
| Baseline, before any edit | `acb6e7c` (origin/main) | 1251 passed, 4 skipped |
| Source changes only, before the test edits | working tree | 3 failed (the three assertions of §2.0), 1248 passed, 4 skipped |
| Final | `59319de` | 1276 passed, 4 skipped |

T1 to T10 (`tests/webui/test_webui_approval_gaps.py`, all pass):

| Test | Function(s) | Verified |
|---|---|---|
| T1 (FR-01) | `test_t1_reapproval_after_status_reset` | GUI approval; a group revision resets the status; `change` listed; the second approval runs the real approve.py; status approved with a version entry; two approvals.yaml entries; the stage advances |
| T2 (FR-01, amendment 1) | `test_t2_not_listed`, `test_t2_terminal_approval_of_a_proposed_change`, `test_t2_terminal_approval_of_a_prompt` | closed item and approved change not listed; a terminal-approved proposed change is listed, Approve returns 200, the status is set and approvals.yaml has a second entry; a terminal-approved prompt is not listed, Approve returns 409 'no longer needs approval' and there is still one entry |
| T3 (FR-02) | `test_t3_next_action`, `test_t3_next_action_after_a_reset`, `test_t3_complete_the_document` | You: approve change (proposed; reset); Planner: write the change document; You: approve accept; Complete; Planner: complete the change document (status draft) |
| T4 (FR-03, FR-04) | `test_t4_view_supersedes_a_changed_review`, `test_t4_open_review_and_approve_of_a_changed_review` | binding of document blob hashes; a view supersedes once with 'changed: <path>'; card state superseded; open_review supersedes and opens a new review (201 with request message and reply); Approve of the first review 409; Approve of a changed open review without a view 409 with the specified message; approve.py spy not called; document and approvals.yaml unchanged |
| T5 (FR-03, FR-04) | `test_t5_accept_review_binding[unchanged, summary, rc, ended]`, `test_t5_changed_reasons` | unchanged evidence: open and approvable (200); rewritten work-summary.txt: 'engine evidence changed'; rc changed: 'engine state changed'; state ended: `changed()` gives 'engine state changed', while the view supersedes with 'the stage no longer needs approval' (O-08); reason formatting |
| T6 (FR-03) | `test_t6_review_without_binding`, `test_t6_approve_refuses_unbound_review_without_view` | superseded on view with 'opened before document binding'; Approve refused (409) with and without a preceding view; approve.py not called |
| T7 (FR-05, FR-06) | `test_t7_engine_and_evidence_in_the_context_block`, `test_t7_evidence_both_files` | Engine and Approvals pending lines after Next action; evidence block with truncation line and 'awaiting-approval.md: absent'; nothing for the other item; work_status engine field; work_status description |
| T8 (FR-07) | `test_t8_approve_py_pointer`, `test_t8_review_request_origin`, `test_t8_planner_profile` | no approve.py command in the block, pointer present (missing and stale approval); origin review; 400 on edit and delete; to_openai unchanged; profile lines; profile loads |
| T9 (FR-08) | `test_t9_status_undone[prompt, change]`, `test_t9_success_and_older_events` | status_undone false (prompt) and true (change, bytes restored) on the result, the event and the card; false on success and for an older event without the key |
| T10 (FR-07 (c), FR-08, FR-09) | `test_t10_static_checks` | review request label with Copy only; superseded line; Approve only on an open card; conditional failure sentence; no innerHTML, inline style, inline script or external URL |

Browser smoke (headless Chromium 1440x900, not committed). The setup was a git fixture project with the stub planner, the real linter and the real approve.py, plus smoke-only GET control routes for the project changes:

| Step | Result |
|---|---|
| 1. Review and approve on a proposed change: the request message shows 'Review request' with Copy and without Edit and Delete | pass |
| 2. Approve | pass (card approved) |
| 3. Group revision through the writer (status reset): Work items offers Review and approve again | pass |
| 4. Review and approve, then Approve: succeeds; approvals.yaml has two change entries | pass |
| 5. Review open, a revision accepted: the card shows 'Superseded: changed: change/change-f0f0f0f1-fix-export-paging.md. Use Review and approve on Work items to open a new review.' without Approve | pass |
| 6. Review and approve opens a new open review | pass |
| 7. Acceptance review after a SHIP shows 'Engine: ship' | pass |
| 8. Acceptance Approve | pass |
| 9. Failing prompt approval (pre-commit hook): 'The approval failed.' only | pass |

Console messages: one, `Failed to load resource: ... 422`, the specified response of the failing approval in step 9.

Mutations (each in its own worktree, full offline suite, not committed):

| Mutation | Failing tests | Target test fails |
|---|---|---|
| M1 rule (iii) removed | T1, T2 terminal change, T3 after a reset, `test_t8_refusals` | yes (T1) |
| M2 `_next_action` ignores approvals | T3 (2), T7, `test_t10_dashboard_entries`, `test_t5_document_missing_gives_planner` | yes (T3) |
| M3 `changed()` always None | T4 (2), T5 summary, rc and ended, T5 reasons, T6 (2) | yes (T4) |
| M4 approve check without binding comparison | T4 open_review and approve, T6 without view | yes (T4) |
| M5 engine evidence files left out of the binding | T5 (4 cases) | yes (T5) |
| M6 review without binding treated as unchanged | T5 reasons, T6 (2) | yes (T6) |
| M7 approve.py hint not replaced | T8 pointer | yes (T8) |
| M8 status_undone always true | T9 prompt, T9 success | yes (T9) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings: the same as baseline (missing `metadata.schema_type` in three designs; one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

**D-01: stop on a test conflict (report v1.0); resolved by amendment 1.** The first session stopped because FR-01 and FR-02 changed two assertions outside the permitted list:

- `test_webui_approvals.py:452` (`test_t8_refusals`, case 'no longer');
- `test_webui_approvals.py:532` (`test_t10_dashboard_entries`).

Amendment 1 chose option (a). FR-01 stays as written, with a note that a terminal approval of a still-proposed change is re-offered. Assertions 452 and 532 may change. The review-recording test helpers may add a binding. T2 gains the terminal-approval cases. This session applied exactly those permissions (§2.0). The 532 permission also covers the shift of the three following `waiting[...]` indexes; their compared values are unchanged.

**D-02: rule (iii) also requires `stage.approval`.** Rule (iii) lists a stage only when the manifest marks it as needing approval, in addition to the FR-01 conditions. A document kind with `approval_status` on a stage without approval would otherwise offer an approval that approve.py does not record. In the SE manifest only `change` has `approval_status`, and its stage needs approval. The condition therefore changes no result there.

No other deviation. No stop condition applied in this session.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: Report v1.0 stopped at D-01; this session (amendment 1) completed the implementation on a new branch from `acb6e7c`.
- O-02: approve.py does not set the document status. Under amendment 1, an approval recorded in a terminal on a still-proposed change is offered again in the GUI. Its Approve sets the status and records a second approvals.yaml entry.
- O-03: `services/status.py` derives the Waiting for you approval entries from `next_action`. FR-02 therefore adds an approval entry for every open item with a proposed change.
- O-04: `approvals.stage_kind` is imported inside `approval_stages`. `services/approvals.py` imports `services/items.py`, so a top-level import would create a cycle.
- O-05: The helper `_review` now records a binding (amendment 1 (f)). The reviews of `test_t3_assess_approval` and `test_t10_*` therefore stay open on a view.
- O-06: The 409 for a stage that no longer needs approval now comes from the binding check. The message is 'review <r-id> is superseded: the stage no longer needs approval; open a new review with Review and approve'. Its last clause does not fit this case, because Review and approve is not offered for the stage.
- O-07: `view` scans the work items and runs `stages.scan` once per view when the session has an open review. `approve` scans the items once more inside `writer.LOCK`. Without open reviews, no extra read is done.
- O-08: When the engine state changes from ship to ended, rule (ii) no longer lists accept. The view's reason is then 'the stage no longer needs approval' and not 'engine state changed'. `reviews.changed()` still returns 'engine state changed' (T5 'ended'). 'engine state changed' appears in a view only while accept stays listed, for example when the rc changes.
- O-09: Only the review request itself is protected. Editing an earlier operator message still removes every later event, including a review request, as before.
- O-10: Operator messages had no Copy action before. The review request now offers Copy, plus Regenerate when it is the last message.
- O-11: The engine run evidence block is placed after the Documents list. FR-06 does not fix its position.
- O-12: In the smoke the stub planner answers with text and calls no `assess_approval`, so the cards show 'Waiting for the planner's assessment'.
- O-13: Live check in solax-modbus (operator):
  1. Approve a change, accept a group revision of it, then Review and approve again.
  2. Open a review, accept a revision before Approve: the card shows Superseded, Approve is gone, and Review and approve opens a new review.
  3. Reviews opened before v1.10 show 'Superseded: opened before document binding' on the first view.
  4. After a SHIP, the planner's accept assessment cites work-summary.txt.
  5. The planner no longer suggests running approve.py.
  6. Waiting for you lists approvals for proposed changes.
  7. A failed prompt approval says only 'The approval failed.'

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

First session (stopped at D-01; both commits merged into main by the operator):

- Branch: `claude/compassionate-thompson-awp23f`
- Starting commit: `bd313bed8dd90b97f53598a79930f2c80753f613` (origin/main)

| Commit | Message |
|---|---|
| `58a2576` | docs(dev): design-7d400678 v1.10 (approval workflow gaps) |
| `e76fc54` | docs(dev): report-81d5b289 (stopped at a test conflict) |

Second session (amendment 1):

- Branch: `claude/amazing-ptolemy-ecjz46`
- Starting commit: `acb6e7c11156e23f0e5c74c2599a11ef90e8e53e` (origin/main, docs(dev): prompt-81d5b289 amendment 1)

| Commit | Message |
|---|---|
| `a1cd7f7` | feat(webui): approval workflow gaps (change-81d5b289) |
| `59319de` | test(webui): approval workflow gaps T1 to T10 (change-81d5b289) |
| this commit | docs(dev): report-81d5b289 v1.1 and close prompt-81d5b289 |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-11 | Initial report (stopped at D-01) |
| 1.1 | 2026-12-11 | Amendment 1: implementation of FR-01 to FR-09, D-01 resolved, D-02, results, both session branches |

---

Copyright (c) 2026 William Watson. MIT License.
