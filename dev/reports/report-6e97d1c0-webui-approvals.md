# Implementation Report: Review Cards and Approvals (prompt-6e97d1c0)

Created: 2026 December 8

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

prompt-6e97d1c0 (change-6e97d1c0, issue-6e97d1c0; web GUI work item 2d) is **stopped** under the prompt's stop condition. Two requirements conflict with existing code outside the permitted files (§5.0 items 1 and 2):

- **FR-05 (acceptance):** under the unchanged `ai/core/src/stages.py`, the accept stage never has a missing operator-approval entry, so FR-01 never lists it and no acceptance review can be opened.
- **FR-06 (document links on the card):** the chat region's `initChat(api)` receives no `api.open` from `ai/webui/static/app.js`, which is outside the scope.

Everything else is implemented and committed:

- The design v1.9 text (FR-10) as the first commit.
- FR-01 to FR-04 and FR-07 to FR-09.
- FR-06 apart from the links: where no `open` is given, the card shows each path as code.
- The approval path of FR-05 in `services/approvals.py`: a stage without evidence runs no status completion, and the review records the engine state.

Test and check results:

- T1 to T8 and T10 to T12 pass. T9 is not written, because its precondition cannot occur (§5.0 item 1).
- Mutations M1 to M8 each fail their test.
- The full suite has no failure beyond the baseline (1245 passed, 4 skipped; baseline 1227 passed, 4 skipped).
- Both checkers report 0 errors on `dev/`.

The prompt stays in `dev/prompt/` and is not moved to `closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | Design text (a) to (e) applied exactly (FR-10) |
| `ai/webui/src/services/approvals.py` | New: `approve()` holds `writer.LOCK` from the review check through the re-scan, the status completion, `approve.py` (subprocess, timeout 120 s) and the undo; `ApprovalError` (FR-04, FR-05) |
| `ai/webui/src/chat/reviews.py` | New: review, assessment and approval events; `open_review`, `annotate`, `context_line`, `open_all`, `build_review` (documents, commit state, linter findings, engine state), `record_assessment` (FR-02, FR-03, FR-06 data) |
| `ai/webui/src/services/items.py` | `approval_stages()` and the item key `approvals` (FR-01) |
| `ai/webui/src/services/status.py` | Review and proposal entries in Waiting for you, after the approval and ready entries and before the blocked entry. They are read from the session files on each call; the work-item part stays cached (FR-08) |
| `ai/webui/src/services/writer.py` | `complete_status_locked()` (status from to to, version entry, linter, undo) and `restore()` (FR-04) |
| `ai/webui/src/chat/tools.py` | GUI tool `assess_approval` before `propose_document`; `ToolSet(assess=...)` (FR-03) |
| `ai/webui/src/chat/runner.py` | `open_review()`, `approve()`, `_assessor()`; the view annotates review events (FR-02, FR-04) |
| `ai/webui/src/chat/context.py` | Approval result lines at the start of the next operator message (FR-09) |
| `ai/webui/src/server.py` | `POST /api/reviews`, `POST /api/approvals`; `ApprovalError` handled in `guarded` |
| `ai/webui/src/plugins/items/screen.js` | 'Review and approve' in the stage rows of the item's approvals (FR-07) |
| `ai/webui/src/plugins/dashboard/screen.js` | A review entry opens the planner session; a proposal entry opens Documents (FR-08) |
| `ai/webui/static/chat.js` | Review card with Approve (FR-06) |
| `ai/webui/static/app.css` | Review card rules (FR-06) |
| `tests/webui/test_webui_approvals.py` | New: T1 to T8 and T10 to T12 |
| `tests/webui/test_webui_chat_routes.py` | Line 141: `assess_approval` added to the sorted tool set |
| `tests/webui/test_webui_chat_services.py` | `test_t8_offered_tools_and_call_time_refusal`: `assess_approval` added to the sorted tool set |
| `tests/webui/test_webui_chat_settings.py` | Lines 617 and 618: `("assess_approval", "gui")` added directly before `("propose_document", "gui")` |
| `dev/reports/report-6e97d1c0-webui-approvals.md` | This report |

Changed existing assertions:

- The three tool-set assertions named in the prompt changed only by adding `assess_approval`, as constraint (a) permits.
  - In the two sorted lists, this position is the first.
  - In the ordered list, it is directly before `propose_document`.
- No other existing assertion was changed. No whole work-item, dashboard or waiting-list assertion failed, so constraint (b) was not used. `test_t7_dashboard_waiting_git_pipeline` passes unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

| Run | Command | Result |
|---|---|---|
| Baseline (`04aea7d`) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1227 passed, 4 skipped |
| Final (`e40aa29`) | same | 1245 passed, 4 skipped |

### 3.2 T1 to T12

| Test | Function(s) in `tests/webui/test_webui_approvals.py` | Result |
|---|---|---|
| T1 | `test_t1_approvals_of_work_items`, `test_t1_closed_item_has_none` | pass |
| T2 | `test_t2_open_review`, `test_t2_review_findings_from_the_linter`, `test_t2_without_a_planner` | pass |
| T3 | `test_t3_assess_approval` | pass |
| T4 | `test_t4_tool_offer` | pass |
| T5 | `test_t5_approve_a_proposed_change` (real `approve.py`) | pass |
| T6 | `test_t6_failing_approval_is_undone[hook]`, `[timeout]`, `test_t6_linter_error_on_the_status` | pass |
| T7 | `test_t7_prompt_with_an_uncommitted_file` | pass |
| T8 | `test_t8_refusals` | pass |
| T9 | not written: the accept stage is never in a work item's approvals (§5.0 item 1) | not run |
| T10 | `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions`, `test_t10_without_sessions_unchanged` | pass |
| T11 | `test_t11_build_after_review_events` | pass |
| T12 | `test_t12_static_checks` | pass |

### 3.3 Browser Smoke

Setup:

- Headless Chromium at 1440x900, light and dark.
- A git fixture project (`proposal_support.project` with `ai/core/` linked and a local git identity).
- Two proposed changes, `f0f0f0f1` and `f0f0f0f2`, the first with an uncommitted edit.
- An engine `.complete` marker, and a pending planner proposal for a new work item.
- The stub planner calls `assess_approval` for the review its request names.
- Scripts in the session scratchpad; not committed.

| Step | Result |
|---|---|
| Review and approve on `f0f0f0f1` change: card 'Review: change of f0f0f0f1', document marked uncommitted, the uncommitted notice, findings line, the planner's assessment (approve and text) | pass |
| The card's documents as links to Documents | **fail**: shown as code, no link (§5.0 item 2) |
| Approve: 'approved and committed: f0f0f0f1 change ...', 'Status set: change_info.status = approved ...', no Approve on the approved card, status `approved` in the file | pass |
| Work items after the approval: change done (status approved), prompt current | pass (the prompt row now offers Review and approve without a prompt document, §6.0) |
| Failing approval on `f0f0f0f2` (a pre-commit hook refuses): the failure and 'hook refused' on the card, the document restored byte for byte, the card still open with Approve | pass |
| Acceptance review after SHIP (`bbbbbbb2`, `.complete` present) | **fail**: `POST /api/reviews {stage: accept}` answers 400 '... stages that do: none' (§5.0 item 1) |
| Waiting for you: 'Review open: change of f0f0f0f2 ...' opens the item's planner session; 'Proposal pending: issue of new work item' opens Documents | pass |
| Dark scheme: card screenshot | taken; layout as in light |
| Console | only the 422 (failing approval) and 400 (acceptance attempt) responses of the steps above |

### 3.4 Mutations

Each mutation ran in its own git worktree of `e40aa29` with the full offline suite.

| Mutation | Failing tests | Result |
|---|---|---|
| M1 approvals ignore stale approvals | `test_t1_approvals_of_work_items` | killed |
| M2 a second review instead of the open one | `test_t2_open_review` | killed |
| M3 assess_approval accepts another session's review | `test_t3_assess_approval` | killed |
| M4 no status completion | `test_t5_approve_a_proposed_change`, `test_t6_linter_error_on_the_status` | killed |
| M5 no undo on approve.py failure | `test_t6_failing_approval_is_undone[hook]`, `[timeout]` | killed |
| M6 approval accepted on a closed review | `test_t8_refusals` | killed |
| M7 review entries missing from Waiting for you | `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions` | killed |
| M8 approval results as system messages | `test_t11_build_after_review_events` | killed |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

1. **Stop: the accept stage is never in a work item's approvals (FR-05, T9).**
   - `stages._evaluate` marks the loop stage (`implement`, no evidence and no approval) complete only when a later stage is complete. `accept` is the only later stage, so `accept` never becomes the current stage before its own approval.
   - Missing entries are computed only for the current stage, so 'accept: operator approval' never appears.
   - The engine state (SHIP) is not read by `stages.py`.
   - Evidence: with `.complete` in the state folder (`engine_state` status `ship`), fixture item `bbbbbbb2` is at `implement`, next action 'Engine: run the loop', and has approvals `[]` (scratch check). In the browser smoke, `POST /api/reviews {uuid: bbbbbbb2, stage: accept}` answers 400.
   - FR-01 lists only stages with such an entry, and `ai/core/` may not change.
   - Implemented: the approval path itself handles a stage without evidence. The review records `engine: {status, rc}` and no documents, `services/approvals.py` runs no status completion, and `approve.py` records the entry without hashes.
   - Options for the planner:
     - (a) In `services/items.py`, list `accept` when the current stage is the loop stage, the engine status is `ship` and the run names the item (`task_ref` containing its uuid).
     - (b) A change to `stages.py`.
2. **Stop: no `api.open` in the chat region (FR-06 links).**
   - `app.js` calls `initChat({ element, region, get, post, on: onShell, show: showChat })`, without `open`. Only screen modules receive `api.open`, bound to their screen generation.
   - `app.js` is not in `deliverable.files`.
   - `chat.js` uses `api.open('docs', {path})` when it is passed, and otherwise shows the path as code.
   - Resolution needing permission: one change in `app.js`, passing `open: (id, params) => select(id, params)` to `initChat`.
3. **Prompt not closed.** Because of items 1 and 2, `dev/prompt/prompt-6e97d1c0-webui-approvals.md` was not moved to `dev/prompt/closed/`.
4. **Additional keys.**
   - The review mapping has `planner` (false when no planner model was configured when the review opened), so the card can say 'No planner model configured' after a reload. FR-02's field list does not name it.
   - `POST /api/reviews` adds `error` when the assessment reply could not start (for example, the model is not available). The review stays open.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-01 as written lists a stage whose missing entries include an operator approval even when its document does not exist. After a change is approved, the prompt stage shows 'Review and approve' before any prompt exists, and Approve then fails in `approve.py` ('no prompt document to approve'). The change stage needs the current rule, because its document entry is the incomplete status.
- A review stays open when its stage is approved outside the GUI (terminal `approve.py`). Waiting for you keeps listing it, and its Approve answers 409 'the stage no longer needs approval'.
- An open review is found again only in the session that `open_item` returns. If a later linked session takes that place, a second review of the same stage can be opened there.
- On a timeout, `approve.py` is killed. If the kill falls between its write of `ai/approvals.yaml` and its git commit, the file may be left modified, because `approve.py` restores it only after a git failure. The GUI undoes only its status write.
- The status completion uses the writer's revision path. It re-dumps the document's first YAML block (`yaml.safe_dump`), so quoting and formatting in that block change, as for every proposal revision.
- When the linter cannot run, its error message is stored as the review's only finding line.
- The dashboard reads every session file on each request to list open reviews and pending proposals. The cost grows with the number of sessions. If `index.json` is missing, `SessionStore.entries()` rebuilds it during that read.
- For an item whose next action is 'approve <stage>', Waiting for you can show both the approval entry and the review entry of the same stage.
- An assessment reply that could not start leaves the card at 'Waiting for the planner’s assessment'. The operator can ask the planner in the chat.
- Operator live check in GTach (after the planner resolves §5.0):
  - Review and approve a proposed change: card, assessment with the oMLX model, status set, approval committed, stage advanced.
  - The same for a prompt.
  - An acceptance after SHIP.
  - A failing approval (status undone).
  - Waiting for you entries.
  - The uncommitted-documents notice.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/youthful-dirac-zz5iwr`, starting commit `04aea7d` (main at the session start; it includes `70e7de3`).

| Commit | Message |
|---|---|
| `faf112f` | docs(dev): design-7d400678 v1.9 (approvals) |
| `74bf61b` | feat(webui): review cards, assess_approval and approvals through approve.py (change-6e97d1c0) |
| `e40aa29` | test(webui): review cards, assessments and approvals T1 to T8, T10 to T12 (change-6e97d1c0) |
| (the commit adding this report) | docs(dev): report for prompt-6e97d1c0 (stopped at two scope conflicts) |

The branch is pushed and not merged. No pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-08 | Initial report (implementation stopped under the prompt's stop condition) |

---

Copyright (c) 2026 William Watson. MIT License.
