# Implementation Report: Review Cards and Approvals (prompt-6e97d1c0)

Created: 2026 December 8

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branches and Commits](#70-session-branches-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-6e97d1c0 (change-6e97d1c0, issue-6e97d1c0; web GUI work item 2d, the last of increment 2) is **complete** as amended (amendment 1).

- The first session implemented the design v1.9 text (FR-10), FR-02 to FR-04 and FR-07 to FR-09, and stopped at two scope conflicts (v1.0 of this report; §5.0 item 1).
- The second session completed amendment 1 on top of it:
  - **FR-01 (i):** a stage with evidence is listed in a work item's approvals only while the item has an open document of that stage. The prompt stage is no longer offered before a prompt exists.
  - **FR-01 (ii), FR-05:** the acceptance stage is listed while the loop stage is current, the engine state is `ship`, the run names the item and the stage has no committed approval. `stages.py` is unchanged.
  - **FR-06:** `app.js` passes `open` to `initChat`, so the review card's document links open Documents.
  - **FR-07:** the accept row of Work items offers 'Review and approve' through FR-01 (ii); no code change was needed.
  - A fix found in the browser smoke: after a successful approval the route publishes a state event, so cached work items and the dashboard are renewed (§5.0 item 2).

Results:

- T1 to T12 pass, T9 included.
- Mutations M1 to M10 each fail their test.
- Full suite: 1249 passed, 4 skipped (baseline at the base branch head: 1245 passed, 4 skipped). No failures.
- Both checkers report 0 errors on `dev/`.
- Browser smoke: every step passes (§3.3).

The prompt is moved to `dev/prompt/closed/`. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | Design text (a) to (e) applied exactly (FR-10; first session) |
| `ai/webui/src/services/approvals.py` | New: `approve()` holds `writer.LOCK` from the review check through the re-scan, the status completion, `approve.py` (subprocess, timeout 120 s) and the undo; `ApprovalError` (FR-04, FR-05; first session) |
| `ai/webui/src/chat/reviews.py` | New: review, assessment and approval events; `open_review`, `annotate`, `context_line`, `open_all`, `build_review` (documents, commit state, linter findings, engine state), `record_assessment` (FR-02, FR-03, FR-06 data; first session) |
| `ai/webui/src/services/items.py` | `approval_stages()` and the item key `approvals` (FR-01; first session). Amendment 1: rule (i) requires an open document of a stage with evidence; rule (ii) lists the acceptance stage from the engine state; `names_item()`; `items()` reads `engine_control.engine_state` once per call |
| `ai/webui/src/services/status.py` | Review and proposal entries in Waiting for you, after the approval and ready entries and before the blocked entry (FR-08; first session) |
| `ai/webui/src/services/writer.py` | `complete_status_locked()` (status from to to, version entry, linter, undo) and `restore()` (FR-04; first session) |
| `ai/webui/src/chat/tools.py` | GUI tool `assess_approval` before `propose_document`; `ToolSet(assess=...)` (FR-03; first session) |
| `ai/webui/src/chat/runner.py` | `open_review()`, `approve()`, `_assessor()`; the view annotates review events (FR-02, FR-04; first session). Amendment 1: a state event after a successful approval (§5.0 item 2) |
| `ai/webui/src/chat/context.py` | Approval result lines at the start of the next operator message (FR-09; first session) |
| `ai/webui/src/server.py` | `POST /api/reviews`, `POST /api/approvals`; `ApprovalError` handled in `guarded` (first session) |
| `ai/webui/src/plugins/items/screen.js` | 'Review and approve' in the stage rows of the item's approvals (FR-07; first session). Amendment 1: header comment on the accept row |
| `ai/webui/src/plugins/dashboard/screen.js` | A review entry opens the planner session; a proposal entry opens Documents (FR-08; first session) |
| `ai/webui/static/chat.js` | Review card with Approve and document links through `api.open` (FR-06; first session) |
| `ai/webui/static/app.js` | Amendment 1: `open: (id, params) => select(id, params)` passed to `initChat` (FR-06) |
| `ai/webui/static/app.css` | Review card rules (FR-06; first session) |
| `tests/webui/test_webui_approvals.py` | New: T1 to T12. Amendment 1 added `test_t1_stage_without_its_document`, `test_t9_accept_not_listed[other item]`, `[ended]`, `test_t9_acceptance_after_ship` and the `app.js` check in `test_t12_static_checks` |
| `tests/webui/test_webui_chat_routes.py` | Line 141: `assess_approval` added to the sorted tool set (first session) |
| `tests/webui/test_webui_chat_services.py` | `test_t8_offered_tools_and_call_time_refusal`: `assess_approval` added to the sorted tool set (first session) |
| `tests/webui/test_webui_chat_settings.py` | Lines 617 and 618: `("assess_approval", "gui")` added directly before `("propose_document", "gui")` (first session) |
| `dev/reports/report-6e97d1c0-webui-approvals.md` | This report (v1.0 first session, v1.1 second session) |
| `dev/prompt/closed/prompt-6e97d1c0-webui-approvals.md` | Moved from `dev/prompt/` (second session) |

Changed existing assertions:

- The three tool-set assertions named in the prompt changed only by adding `assess_approval`, as constraint (a) permits (first session).
  - In the two sorted lists (`test_webui_chat_routes.py:141`, `test_webui_chat_services.py` `test_t8_offered_tools_and_call_time_refusal`), this position is the first.
  - In the ordered list (`test_webui_chat_settings.py:617-618`), it is directly before `propose_document`.
- Constraint (b) was not used: no whole work-item, dashboard or waiting-list assertion failed. `test_t7_dashboard_waiting_git_pipeline` passes unchanged.
- Constraint (c) was not used: the existing static checks of `app.js` (`test_webui_chat_routes.py:260-261`, `test_webui_screens.py:287`) pass unchanged with the added `open` key.
- No other existing assertion was changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

| Run | Command | Result |
|---|---|---|
| Baseline, first session (`04aea7d`) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1227 passed, 4 skipped |
| Baseline, second session (`b8f0299`, base branch head) | same | 1245 passed, 4 skipped |
| Final (`4b01d1d`) | same | 1249 passed, 4 skipped |

### 3.2 T1 to T12

| Test | Function(s) in `tests/webui/test_webui_approvals.py` | Result |
|---|---|---|
| T1 | `test_t1_approvals_of_work_items`, `test_t1_closed_item_has_none`, `test_t1_stage_without_its_document` (amendment 1) | pass |
| T2 | `test_t2_open_review`, `test_t2_review_findings_from_the_linter`, `test_t2_without_a_planner` | pass |
| T3 | `test_t3_assess_approval` | pass |
| T4 | `test_t4_tool_offer` | pass |
| T5 | `test_t5_approve_a_proposed_change` (real `approve.py`) | pass |
| T6 | `test_t6_failing_approval_is_undone[hook]`, `[timeout]`, `test_t6_linter_error_on_the_status` | pass |
| T7 | `test_t7_prompt_with_an_uncommitted_file` | pass |
| T8 | `test_t8_refusals` | pass |
| T9 | `test_t9_acceptance_after_ship` (real `approve.py`), `test_t9_accept_not_listed[other item]`, `[ended]` (amendment 1) | pass |
| T10 | `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions`, `test_t10_without_sessions_unchanged` | pass |
| T11 | `test_t11_build_after_review_events` | pass |
| T12 | `test_t12_static_checks` (amendment 1 adds the `app.js` check) | pass |

T9 details:

- Fixture item `bbbbbbb2` is at `implement`. `ai/state/run.json` is an ended record whose `task_file` is that item's prompt, and `.complete` is present (engine status `ship`).
- `accept` is in its approvals; item `aaaaaaa1`, not named by the run, keeps `["change"]`.
- The review has no documents, no findings and `engine: {status: ship, rc: 0}`.
- The approval answers 200 with 'approved and committed: bbbbbbb2 accept', no status set; HEAD is 'approve: bbbbbbb2 accept'; the committed entry has no hashes (`{}`).
- Afterwards the item is complete (current stage none, next action 'Complete', approvals empty), also through `cached_items` (§5.0 item 2).
- Not listed: a `ship` run naming `aaaaaaa1`, and an ended run naming `bbbbbbb2` without `.complete`.

### 3.3 Browser Smoke

Setup (second session; scripts in the session scratchpad, not committed):

- Headless Chromium at 1440x900, light and dark.
- A git fixture project (`proposal_support.project` with `ai/core/` linked and a local git identity).
- Proposed changes `f0f0f0f1` (with an uncommitted edit) and `f0f0f0f2`.
- An ended engine run naming `bbbbbbb2` with `.complete` (SHIP), and a pending planner proposal for a new work item.
- The stub planner calls `assess_approval` for the review its request names.

| Step | Result |
|---|---|
| 1. Review and approve on the `f0f0f0f1` change: card 'Review: change of f0f0f0f1', document marked uncommitted, the uncommitted notice, the findings line, the planner's assessment (approve and text) | pass |
| 2. The card's document link opens Documents on the document | pass |
| 3. Approve: 'approved and committed: f0f0f0f1 change ...', 'Status set: change_info.status = approved ...', no Approve on the approved card, status `approved` in the file | pass |
| 4. Work items after the approval: change done (status approved), prompt current, and the prompt row offers no Review and approve before a prompt exists | pass |
| 5. Failing approval on `f0f0f0f2` (a pre-commit hook refuses): the failure and 'hook refused' on the card, the document restored byte for byte, the card still open with Approve | pass |
| 6. Acceptance after SHIP naming `bbbbbbb2`: Review and approve on the accept row, card with 'No documents' and 'Engine: ship · rc 0', Approve, 'all stages complete', Work items shows the item Complete | pass (first run failed: the item stayed at implement; fixed, §5.0 item 2) |
| 7. Waiting for you: 'Review open: change of f0f0f0f2 ...' opens the item's planner session with its card; 'Proposal pending: issue of new work item' opens Documents | pass |
| 8. Dark scheme: card screenshot | taken; layout as in light |
| 9. Console | only the 422 response of the failing approval (step 5) |

### 3.4 Mutations

Each mutation ran in its own git worktree of `2d422b6` with the full offline suite (first session: M1 to M8 on `e40aa29`, all killed).

| Mutation | Failing tests | Result |
|---|---|---|
| M1 approvals ignore stale approvals | `test_t1_approvals_of_work_items` | killed |
| M2 a second review instead of the open one (`reviews.open_review` returns None) | `test_t2_open_review` | killed |
| M3 assess_approval accepts another session's review | `test_t3_assess_approval` | killed |
| M4 no status completion | `test_t5_approve_a_proposed_change`, `test_t6_linter_error_on_the_status` | killed |
| M5 no undo on approve.py failure | `test_t6_failing_approval_is_undone[hook]`, `[timeout]` | killed |
| M6 approval accepted on a closed review | `test_t8_refusals` | killed |
| M7 review entries missing from Waiting for you | `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions` | killed |
| M8 approval results as system messages | `test_t11_build_after_review_events` | killed |
| M9 accept listed without checking that the run names the item | `test_t9_accept_not_listed[other item]` | killed |
| M10 a stage listed without its document | `test_t1_stage_without_its_document` | killed |

M2 note: removing only the first open-review check in `runner.open_review` survived, because the route checks again under the store lock before it records. The mutation that removes reuse at its source, `reviews.open_review`, is killed.

The fix of §5.0 item 2 has its own check: without the state event, `test_t9_acceptance_after_ship` fails at the cached work item.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline (`b8f0299`) | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

1. **Stop of v1.0 and its resolution.**
   - v1.0 stopped on two conflicts:
     - (a) under the unchanged `stages.py`, the accept stage never had a missing operator-approval entry, so FR-01 never listed it;
     - (b) the chat region received no `api.open` from `app.js`, which was outside the scope.
   - Amendment 1 resolved both:
     - (a) is resolved by FR-01 (ii) in `services/items.py`, without a `stages.py` change.
     - (b) is resolved by adding `app.js` to the scope: it now passes `open` to `initChat`.
   - Amendment 1 also adopted the v1.0 observation on the prompt stage as FR-01 (i).
2. **State event after an approval (not specified).**
   - The hub watches `ai/workspace/`, the engine state folder, `ai/task.md`, `ai/config.yaml` and `ai/chat/`, but not `ai/approvals.yaml`.
   - An approval without a status write (prompt, accept) changes nothing the hub sees. `cached_items` and the dashboard therefore kept their result, and smoke step 6 first showed the item still at `implement`.
   - `ChatService.approve` now publishes `state {areas: [workspace]}` on the event loop after a successful approval. This renews the cache (`generation`) and refreshes the open screens.
   - The fix is in `runner.py`, within the scope; `events.py` and the hub's areas in `server.py` are unchanged. `test_t9_acceptance_after_ship` covers it.
3. **Generic acceptance rule.** FR-01 (ii) does not name `accept`. It lists each stage after the loop stage on the item's path that takes an approval and has no evidence (SE: `accept`).
   - The run names the item when `task_ref` or `task_file` contains its UUID.
   - "No committed accept approval" uses the scan's `WorkItem.approvals`.
4. **Additional keys (first session).**
   - The review mapping has `planner` (false when no planner model was configured when the review opened), so the card can say 'No planner model configured' after a reload.
   - `POST /api/reviews` adds `error` when the assessment reply could not start. The review stays open.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- A terminal `approve.py` still leaves the GUI's cached work items and dashboard stale until the next workspace, engine or config event; watching `ai/approvals.yaml` in the hub (`server.py`, `events.GENERATION_AREAS`) would close this.
- The state event after an approval names the area `workspace` although only `ai/approvals.yaml` changed; a dedicated area would need the hub change above.
- Acceptance is offered only while the engine state is `ship` for a run naming the item; after the state folder is reset or another run starts, an open acceptance review answers 409 'no longer needs approval' on Approve.
- The run names the item by a substring match of the UUID in `task_ref` or `task_file`; a task file whose name contains another item's UUID would also match.
- A review stays open when its stage is approved outside the GUI (terminal `approve.py`); Waiting for you keeps listing it, and its Approve answers 409.
- An open review is found again only in the session that `open_item` returns; if a later linked session takes that place, a second review of the same stage can be opened there.
- On a timeout, `approve.py` is killed; if the kill falls between its write of `ai/approvals.yaml` and its git commit, the file may be left modified, because `approve.py` restores it only after a git failure.
- The status completion re-dumps the document's first YAML block (`yaml.safe_dump`), so quoting and formatting in that block change, as for every proposal revision.
- When the linter cannot run, its error message is stored as the review's only finding line.
- The dashboard reads every session file on each request to list open reviews and pending proposals; the cost grows with the number of sessions.
- For an item whose next action is 'approve <stage>', Waiting for you can show both the approval entry and the review entry of the same stage.
- An assessment reply that could not start leaves the card at 'Waiting for the planner’s assessment'; the operator can ask the planner in the chat.
- `items()` now reads the engine state on every uncached call (a few small files); the result stays cached until the next state event.
- Operator live check in GTach: Review and approve a proposed change (card, oMLX assessment, status set, approval committed, stage advanced).
- Operator live check in GTach: the same for a prompt, and no Review and approve on the prompt row before the prompt exists.
- Operator live check in GTach: an acceptance after a real SHIP of the item's prompt; Work items shows the item complete without a reload.
- Operator live check in GTach: a failing approval (status undone), the uncommitted-documents notice, document links on the card, and the Waiting for you entries.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branches and Commits

First session: branch `claude/youthful-dirac-zz5iwr`, starting commit `04aea7d` (main at that session's start).

| Commit | Message |
|---|---|
| `faf112f` | docs(dev): design-7d400678 v1.9 (approvals) |
| `74bf61b` | feat(webui): review cards, assess_approval and approvals through approve.py (change-6e97d1c0) |
| `e40aa29` | test(webui): review cards, assessments and approvals T1 to T8, T10 to T12 (change-6e97d1c0) |
| `14ae956` | docs(dev): report for prompt-6e97d1c0 (stopped at two scope conflicts) |
| `b8f0299` | docs(dev): prompt-6e97d1c0 amendment 1 after the implementing session's stop (planner) |

Second session: branch `claude/webui-approvals-impl-bebsvg`, created from `origin/claude/youthful-dirac-zz5iwr` at starting commit `b8f0299`, keeping the commits above.

| Commit | Message |
|---|---|
| `f2936f8` | feat(webui): acceptance from the engine state, approvals only with documents, chat document links (change-6e97d1c0 amendment 1) |
| `2d422b6` | test(webui): T1 stage without its document, T9 acceptance, T12 app.js open (change-6e97d1c0 amendment 1) |
| `86045c2` | fix(webui): a state event after an approval renews the cached work items (change-6e97d1c0 amendment 1) |
| `4b01d1d` | test(webui): T9 checks the cached work items after the acceptance (change-6e97d1c0 amendment 1) |
| branch head | docs(dev): report v1.1 for prompt-6e97d1c0 and prompt closed (this report and the prompt move) |

Both branches are pushed and not merged. No pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-08 | Initial report (implementation stopped under the prompt's stop condition) |
| 1.1 | 2026-12-08 | Amendment 1 completed: FR-01 (i) and (ii), FR-05, FR-06 links, T1 and T9, M9 and M10, state event after an approval; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
