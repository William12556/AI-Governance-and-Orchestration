# Verification Audit — Review Cards, Planner Assessment and Approvals (change-6e97d1c0)

Created: 2026 December 8

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-6e97d1c0 (web GUI work item 2d, the last of increment 2). The claims audited are issue-6e97d1c0 v1.0, change-6e97d1c0 v1.0, prompt-6e97d1c0 (closed, with amendment 1) and report-6e97d1c0 v1.1.
  - First session (branch `claude/youthful-dirac-zz5iwr`): `faf112f` (design v1.9), `74bf61b` (feat(webui)), `e40aa29` (test(webui)), `14ae956` (report v1.0, stopped). The planner's amendment 1 is `b8f0299`.
  - Second session (branch `claude/webui-approvals-impl-bebsvg`): `f2936f8` (feat(webui)), `2d422b6` (test(webui)), `86045c2` (fix(webui)), `4b01d1d` (test(webui)). The report v1.1 and the prompt move are in `0a8cc42`.
  - Range requested: `04aea7d..0a8cc42` on `main`. `04aea7d` is the first session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Design v1.9 (FR-10):** `faf112f` applies edits (a) to (e) of `deliverable.design_text` byte for byte. Applying the five edits by script to the `04aea7d` design gives a file identical to the `faf112f` design. The design text is identical in the prompt before and after amendment 1, and the design is unchanged after `faf112f` (§3.2).
  - FR-01 to FR-09 are implemented. The 22 added test cases (T1 to T12) are present and pass (§3.1, §3.7).
  - **Deviations:** report §5.0 records four. Item 1 is the stop of v1.0, resolved by amendment 1. Items 2 to 4 (a state event after an approval, a generic acceptance rule, two additional keys) stay within the requirements' intent and the file scope (§6.5).
  - **CON-08, CON-09, NFR-05:** only `POST /api/approvals` reaches `approve.py`; `assess_approval` appends an assessment event only; the status completion goes through `write_atomic`, the linter and the undo, all under `writer.LOCK` (§3.3).
  - **Off the loop:** with the linter and `approve.py` each delayed 1 s, the largest event-loop gap was 0.014 s on `POST /api/reviews` and 0.011 s on `POST /api/approvals` (§3.4).
  - **Mutations:** M1 to M10, and M11 for the state event fix, were run against the full offline suite. Each was killed (§4.0).
  - **Suite:** `04aea7d` 1227 passed; `b8f0299` 1245 passed; `0a8cc42` 1249 passed; 4 skipped each. Both checkers report 0 errors at all three commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files` and the prompt move. The three changed tool-set assertions are the three constraint (a) permits (§5.2).
  - **Browser check:** 7 steps in headless Chromium, light and dark. All pass. The only console line is Chromium's resource error for the failing approval's specified 422 response (§3.6).
  - **Findings:** one info finding, F-01. A failed approval card always says that the status change was undone, also for a stage without a status change (§6.5).
- **Recommendation:** no unmet acceptance criterion, no regression and no introduced defect of low severity or higher. change-6e97d1c0 can close after the operator's live check in GTach (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/amazing-goldberg-yr2u0s` was at `0a8cc42` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents, and report v1.0 at `14ae956`;
  - the prompt diff `04aea7d..0a8cc42` (amendment 1);
  - audit-22173e83 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` in detached worktrees at `04aea7d`, `b8f0299` and `0a8cc42`. `linter.py dev` and `protocol_checker.py dev` were run at all three.
- **Design check:** a script applied edits (a) to (e) of `deliverable.design_text` to the `04aea7d` design (each replaced string occurring exactly once; the paragraph after item 4 of §7.4; the row after 1.8) and compared the result with the `faf112f` design byte for byte.
- **Code review:** `git diff 04aea7d 0a8cc42` was read line by line against FR-01 to FR-09, together with the call sites it depends on:
  - `stages.scan`, `_evaluate`, `_missing_for`, `Document`, `WorkItem.approvals`, `committed_approvals`;
  - `engine_control.engine_state`;
  - `writer.LOCK`, `_revise_text`, `_undo`, `run_linter`, `findings_on`, `proposals.active_document`;
  - `ChatService._act`, `_check_idle`, `_session_of`, `open_item`, `start`, `view`;
  - `context.to_openai`, `decision_prefixes`, `build`;
  - `app.js` `select` and the screen `api`.
- **Mutations:** each of M1 to M11 was applied by script to its own detached worktree at `0a8cc42`, and the full offline suite was run on each, four worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in a scratch worktree, not committed). All of them exercise lines the change altered:
  - P1: event-loop lag on `POST /api/reviews` and `POST /api/approvals`, with `writer.run_linter` and `approvals.run_approve` each blocking 1 s before the real call.
  - P2: an approval of a proposed change that fails (pre-commit hook) after 1 s, while the project session accepts a group revision of the same change 0.4 s after the approval started.
  - P3: two open reviews of the same stage in two sessions (item session and project session), approved concurrently, with `approve.py` delayed 0.5 s.
- **Browser check:** headless Chromium 158.0.8127.88 (Playwright 1.63.0, driven from Node; the server ran in a separate Python process), 1440 × 900, light and dark (`colorScheme`), each on a fresh fixture.
  - The fixture came from `test_webui_approvals.build` (the 2c1 fixture with `ai/core/` linked and a local git identity): proposed changes `f0f0f0f1` (with an uncommitted edit) and `f0f0f0f2`, an ended run naming `bbbbbbb2` with `.complete`, and a pending issue proposal for a new work item in the project session.
  - A stub planner called `assess_approval` for the review its request names, then answered in text.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `0a8cc42` | Result |
|---|---|---|---|
| FR-01 | Work item key `approvals`, in stage order: (i) a stage with evidence whose missing entry is an operator or stale approval, while an open document of that stage exists; (ii) accept while the loop stage is current, the engine state is `ship`, the run names the uuid and no accept approval is committed; none for a closed item | `items.APPROVAL_ENTRIES`, `names_item`, `approval_stages`, `_build`, `items` (`engine_state` once per call). T1 (three tests), T9, M1, M9, M10. Report §5.0 item 3: rule (ii) is generic over stages after the loop stage with an approval and no evidence | Met |
| FR-02 | `POST /api/reviews`: 400 when not in approvals, 404 unknown item; the item's planner session as `open_item`; the open review of that stage returned (200); otherwise a review event with documents, committed flags, linter findings on them, the engine state for a stage without evidence; a reply with the specified request message when a planner model is configured and no reply runs; 201 | `runner.open_review`; `reviews.build_review`, `record_review`, `open_review`, `request_message`; `server.open_review`. T2 (three tests), M2. Report §5.0 item 4 adds `planner` and `error` | Met |
| FR-03 | GUI tool `assess_approval` {review, recommendation approve or revise, assessment at most 4000 characters}; description says it never approves; only for an open review of the calling session; assessment event; later replaces earlier on the card; specified result text | `tools.GUI_TOOL_NAMES`, `_gui_tools`, `dispatch`, `_assess`; `ToolSet(assess=…)`; `runner._assessor`; `reviews.record_assessment` (under the store's `RLock`), `annotate`. T3, T4, M3 | Met |
| FR-04 | `POST /api/approvals`: review open in that session and of that uuid and stage (404, 409); 409 while a reply runs; under `writer.LOCK`: re-scan (409), status from → to through the revision path with the version entry, linter ERROR 422 with nothing else done; `approve.py` subprocess, 120 s; exit 0: approval event approved, review closed, 200; otherwise undo, approval event failed, review open, 422 `{error, message}` | `approvals.approve`, `run_approve`, `stage_kind`, `ApprovalError`; `writer.complete_status_locked`, `restore`, `STATUS_NOTE`; `runner.approve`, `_open_review_of` (checked before the lock and again under it); `server.guarded` (`ApprovalError`). T5 (real `approve.py`), T6 (three tests), T7, T8, M4, M5, M6. P2, P3 | Met |
| FR-05 | Accept through the same path, offered by FR-01 (ii); card without documents, with the engine state; recorded without hashes; the item complete afterwards | `build_review` (`engine` for a stage without evidence); `stage_kind` None → no status write. T9 (real `approve.py`): committed entry `{}`, current stage None, next action `Complete`, also through `cached_items`. M11. Browser check | Met |
| FR-06 | Review card: title, document links through `api.open('docs', {path})` marked committed or uncommitted, the uncommitted notice, findings or `No linter findings`, latest assessment or the waiting or no-planner text, state; Approve on an open card, disabled while it runs; result or failure on the card; no action while a reply runs; `app.js` passes `open` to `initChat` | `chat.js` `reviewCard`, `docPath`, `UNCOMMITTED_NOTICE`, `state.reviewNotes`, `renderEvents`; `app.js` `initChat({… open: (id, params) => select(id, params)})`; `app.css` review rules. T12, browser check. See F-01 for the failure text | Met |
| FR-07 | Work items: `Review and approve` in the row of each stage in approvals, none for closed items; posts `/api/reviews`, then opens the planner session | `items/screen.js` `reviewButton`, stage table (`!item.closed && (item.approvals || []).includes(c.stage)`). T12, browser check (change rows, accept row, no button on the prompt row before a prompt exists) | Met |
| FR-08 | Waiting for you: review entries and proposal entries after the approval and ready entries and before the blocked entry, in the specified form; the dashboard opens the planner session or Documents; unchanged without sessions | `status.session_entries`, `with_session_entries`, `_dashboard`, `cached_dashboard` (session entries read on each call); `dashboard/screen.js` `entryAction`. T10 (three tests), M7; `test_t7_dashboard_waiting_git_pipeline` unchanged. Browser check | Met |
| FR-09 | Review, assessment and approval events not sent as system messages; an approval result is one line at the start of the next operator message; the review event adds no line | `context.decision_prefixes` (approval events placed like decisions), `reviews.context_line`, `reviews_by_id`; `to_openai` returns None for non-message events. T11, M8 | Met |
| FR-10 | Design text (a) to (e) applied exactly in a separate first commit `docs(dev): design-7d400678 v1.9 (approvals)` | `faf112f` (first commit of the range, only the design file); scripted comparison (§3.2) | Met |

### 3.2 Design v1.9 Against `design_text`

| Edit | Location in `faf112f` | Result |
|---|---|---|
| (a) | Status line: `… and 2026-12-07 (v1.7 and v1.8) and 2026-12-08 (v1.9).` | Exact |
| (b) | §7.4 item 3: `Run \`approve.py <uuid> <stage>\` as a subprocess from the project root (v1.9; the GUI imports no engine code, operator decision 2026-12-04); it records …` | Exact |
| (c) | §7.4: the `Review cards (v1.9, FR-07-01): …` paragraph after item 4, separated by blank lines | Exact |
| (d) | §9.1 row `ai/chat/sessions/<id>.jsonl`: `` `proposal`, `decision`, `review`, `assessment`, `approval`, `card` `` | Exact |
| (e) | Version History row 1.9 after row 1.8 | Exact |

- The script's result equals the `faf112f` design byte for byte. `faf112f` replaces three lines (a, b, d) and adds three (the paragraph, its blank line and the row); nothing else in the design changed.
- `deliverable.design_text` is identical in the prompt at `04aea7d` and at `0a8cc42`; amendment 1 did not alter the text the commit was made against.
- The design at `0a8cc42` equals the design at `faf112f`.
- The commit message is the one FR-10 specifies, and `faf112f` is the first commit after `04aea7d`.

### 3.3 CON-08, CON-09, NFR-05, NFR-02

- **CON-08:**
  - `run_approve` is called only from `approvals.approve`, which is called only from `ChatService.approve`, the handler of `POST /api/approvals`. It needs an open review of that uuid and stage in that session.
  - `assess_approval` calls `reviews.record_assessment`, which appends an assessment event and returns text. No GUI tool reaches `approvals.py`.
  - No module of `ai/webui/` writes `ai/approvals.yaml`; it is named only in docstrings and comments.
- **CON-09:** `assess_approval` is the only tool added (T4; the three amended assertions). T3 compares snapshots of the project before and after its calls.
- **NFR-05:**
  - Session writes are `store.append` calls: review, assessment and approval events.
  - The status completion writes through `write_atomic` in `complete_status_locked`, undone by `_undo` on a linter ERROR or any exception, and by `restore` (`write_atomic`) when `approve.py` fails, times out or raises.
  - T6 shows the document restored byte for byte, `approvals.yaml` and `HEAD` unchanged, after a hook failure and after a timeout.
- **Lock:** `approvals.approve` holds `writer.LOCK` from `check()` through the re-scan, the status write, `approve.py` and the undo. Accepts and direct edits take the same lock (`writer._apply_locked`, `LOCK` at line 86).
  - P2: the accept in the project session waited for the failing approval. The approval answered 422 and restored the change; the accept then answered 200, and the revision is in the file. No write was lost. This is the serialization audit-22173e83 F-01 asked for, now also covering approvals.
  - P3: of two concurrent approvals of one stage in two sessions, one answered 200 and the other 409 `the stage no longer needs approval`; `approve.py` ran once.
- **NFR-02:** the added code contains no `log` call. Responses carry `approve.py` output, linter lines on workspace documents and the session view; none holds a key value. The added `subprocess` call is the specified `approve.py` run.

### 3.4 Blocking Work off the Event Loop

| Route (P1, linter and `approve.py` each blocking 1 s) | Status | Largest loop gap |
|---|---|---|
| `POST /api/reviews` | 201 | 0.014 s |
| `POST /api/approvals` | 200 | 0.011 s |

- `open_review` runs its scan, `open_item`, `build_review` (git status and the linter) and the record in `asyncio.to_thread`; the reply starts on the loop afterwards.
- `approve` runs its `work` through `_act` (`asyncio.to_thread`). The state event after a successful approval is published on the loop.
- `assess_approval` runs `_assess` in `asyncio.to_thread` from `dispatch`.

### 3.5 Amendment 1

- **FR-01 (i):** `approval_stages` lists a stage with evidence only when `item.documents` holds a document of that stage that is not closed. `test_t1_stage_without_its_document` approves A's change with the real `approve.py` and shows the prompt stage with the missing entry `prompt: operator approval …` but no approvals. Browser step 4 shows no button on the prompt row.
- **FR-01 (ii):** requires `current_stage` equal to `manifest.loop_stage().id`, `status == "ship"`, `names_item` on `task_ref` or `task_file`, and the stage absent from `WorkItem.approvals` (committed approvals). `stages.py` is unchanged.
- **FR-05:** T9 and browser step 6 show the item complete after the acceptance.
- **FR-06:** `app.js` passes `open: (id, params) => select(id, params)`. `select` is the shell's screen opener, the same function the screen `api.open` calls. Browser step 2 opens Documents from the card.
- **Existing static checks of `app.js`** (`test_webui_chat_routes.py`, `test_webui_screens.py`) pass unchanged; constraint (c) was not needed.

### 3.6 Browser Check (FR-04 to FR-08)

| Step | Light | Dark |
|---|---|---|
| 1. Work items, `f0f0f0f1`, `Review and approve` on the change row: card `Review: change of f0f0f0f1`, `open`, the document `uncommitted`, the uncommitted notice, the findings block, `Planner’s assessment: approve` with the stub's text | pass | pass |
| 2. The card's document link: Documents active, the change document shown | pass | pass |
| 3. Approve: `approved and committed: f0f0f0f1 change`, `Status set: change_info.status = approved …`, no Approve left; the file holds `status: approved` | pass | pass |
| 4. Work items, `f0f0f0f1`: change row `approved` `done`; the prompt row has no `Review and approve` | pass | pass |
| 5. A pre-commit hook refusing; `f0f0f0f2` reviewed and approved: card shows `The approval failed …` and `hook refused`, Approve still offered; the change file byte-identical to before | pass | pass |
| 6. `bbbbbbb2`, `Review and approve` on the accept row: card with `No documents …` and `Engine: ship · rc 0`; Approve: `approved and committed: bbbbbbb2 accept`; Work items row shows all four stages ✓ and `Complete` | pass | pass |
| 7. Dashboard: `Review open: change of f0f0f0f2 …` opens the item's session with its card; `Proposal pending: issue of new work item` opens Documents | pass | pass |
| Console | one line: `Failed to load resource: … 422` | the same |

- The console line is Chromium's report of the specified 422 response of step 5. It is not a script error.
- Step 6 confirms the fix of report §5.0 item 2 in the browser: the item showed `Complete` without a reload.

### 3.7 Test Cases

| Test | Test function(s) in `tests/webui/test_webui_approvals.py` | Result |
|---|---|---|
| T1 | `test_t1_approvals_of_work_items`, `test_t1_closed_item_has_none`, `test_t1_stage_without_its_document` | Present, pass |
| T2 | `test_t2_open_review`, `test_t2_review_findings_from_the_linter`, `test_t2_without_a_planner` | Present, pass |
| T3 | `test_t3_assess_approval` | Present, pass |
| T4 | `test_t4_tool_offer` | Present, pass |
| T5 | `test_t5_approve_a_proposed_change` | Present, pass |
| T6 | `test_t6_failing_approval_is_undone[hook]`, `[timeout]`, `test_t6_linter_error_on_the_status` | Present, pass |
| T7 | `test_t7_prompt_with_an_uncommitted_file` | Present, pass |
| T8 | `test_t8_refusals` | Present, pass |
| T9 | `test_t9_acceptance_after_ship`, `test_t9_accept_not_listed[other item]`, `[ended]` | Present, pass |
| T10 | `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions`, `test_t10_without_sessions_unchanged` | Present, pass |
| T11 | `test_t11_build_after_review_events` | Present, pass |
| T12 | `test_t12_static_checks` | Present, pass |

- The 22 cases are all in the new file. This matches 1249 − 1227. The second session added four (T1 stage without its document and the three T9 cases), matching 1249 − 1245.
- Each test covers its prompt scenario. T2 adds a malformed uuid, a missing token and the linter findings filter. T3 adds an empty and an over-long assessment and a ToolSet without a session. T6 adds the linter ERROR on the status. T8 approves in a terminal between the review and Approve.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `0a8cc42`. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.4 |
|---|---|---|---|---|
| M1 | `APPROVAL_ENTRIES = ("operator approval",)` (stale approvals ignored) | 1 failed, 1248 passed | T1 (`approvals_of_work_items`) | same |
| M2 | `runner.open_review`: both `existing = reviews.open_review(…)` → `existing = None` | 1 failed, 1248 passed | T2 (`open_review`) | same |
| M3 | `record_assessment`: the `find(events, rid) is None` check removed | 1 failed, 1248 passed | T3 | same |
| M4 | `approvals.approve`: `completed = None` (no status completion) | 2 failed, 1247 passed | T5, T6 (linter error) | same |
| M5 | `approvals.approve`: no `restore` after a failed `approve.py` | 2 failed, 1247 passed | T6 (`hook`, `timeout`) | same |
| M6 | `_open_review_of`: the `current != OPEN` refusal → `if False:` | 1 failed, 1248 passed | T8 | same |
| M7 | `session_entries`: `for r in []:` (no review entries) | 2 failed, 1247 passed | T10 (entries, cached) | same |
| M8 | `to_openai` returns a system message for an approval event, and `decision_prefixes` skips approval events | 1 failed, 1248 passed | T11 | same |
| M9 | `approval_stages`: `names_item` dropped from rule (ii) | 1 failed, 1248 passed | T9 (`other item`) | same |
| M10 | `approval_stages`: the open-document condition dropped from rule (i) | 1 failed, 1248 passed | T1 (`stage_without_its_document`) | same |
| M11 | `runner.approve`: the state event after an approval removed | 1 failed, 1248 passed | T9 (`acceptance_after_ship`) | same (§3.4 last line) |

- All eleven mutations are killed by their named tests. No mutation survives.
- The mutated lines were chosen here; report §3.4 names its M2 edit (`reviews.open_review` returns None) and notes that removing only the first check in `runner.open_review` survives, because the second check under the store lock still reuses the review. M2 here removes both runner checks and is killed. M6 is killed by the `approved, not open` message: without the review-state check, the re-scan still answers 409, with a different message.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `04aea7d` (baseline, first session) | 1227 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `b8f0299` (baseline, second session) | 1245 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `0a8cc42` (after) | 1249 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.1 and §4.0.
- The four linter warnings are the baseline's.
- The 22 additional passes are the 22 added cases. `ai/core/`, the engine, `approve.py`, `stages.py` and the checkers are unchanged.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `faf112f` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `74bf61b` feat(webui) | `ai/webui/src/chat/context.py`, `reviews.py` (new), `runner.py`, `tools.py`, `ai/webui/src/plugins/dashboard/screen.js`, `items/screen.js`, `ai/webui/src/server.py`, `ai/webui/src/services/approvals.py` (new), `items.py`, `status.py`, `writer.py`, `ai/webui/static/app.css`, `chat.js` |
| `e40aa29` test(webui) | `tests/webui/test_webui_approvals.py` (new), `test_webui_chat_routes.py`, `test_webui_chat_services.py`, `test_webui_chat_settings.py` |
| `14ae956` docs(dev) | `dev/reports/report-6e97d1c0-webui-approvals.md` (new, v1.0) |
| `b8f0299` docs(dev), planner | `dev/prompt/prompt-6e97d1c0-webui-approvals.md` (amendment 1) |
| `f2936f8` feat(webui) | `ai/webui/src/plugins/items/screen.js` (header comment), `ai/webui/src/services/items.py`, `ai/webui/static/app.js` |
| `2d422b6` test(webui) | `tests/webui/test_webui_approvals.py` |
| `86045c2` fix(webui) | `ai/webui/src/chat/runner.py` |
| `4b01d1d` test(webui) | `tests/webui/test_webui_approvals.py` |
| `0a8cc42` docs(dev) | `dev/reports/report-6e97d1c0-webui-approvals.md` (v1.1); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 04aea7d 0a8cc42` touches 21 paths, all in `deliverable.files` or the prompt move. `chat/proposals.py` and `writer.py` were permitted "only if needed"; `proposals.py` is unchanged, and `writer.py` gained the status completion FR-04 needs.
- **Existing assertions (constraint (a)):** exactly three changed, each by adding `assess_approval` only:
  - `test_webui_chat_routes.py:141` (sorted list, first position);
  - `test_webui_chat_services.py:289`, now two lines (sorted list, first position);
  - `test_webui_chat_settings.py:617–618`, where `("assess_approval", "gui")` is added directly before `("propose_document", "gui")`.
  - Constraints (b) and (c) were not used. No other existing line in `tests/` changed.
- No forbidden file was touched: `ai/core/`, the engine (`approve.py` included), the checkers, governance documents, the manifest, the templates, `planner-profile.yaml`, the Documents plugin, Overwatch, READMEs, `dev/requirements/` and `dev/task.md`. In `dev/design/` only design-7d400678 changed, only by the design text.
- The commit types follow the deliverable: docs(dev) for the design, feat(webui) and fix(webui) for code, test(webui) for tests, docs(dev) for the reports and the prompt move.
- The issue and change documents were left active, as the deliverable requires.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

None.

### 6.5 Info

- **F-01: A failed approval card says that the status change was undone, also when there was none.**
  - **Location:** `ai/webui/static/chat.js` `reviewCard`, the failed branch: `el('div', 'err small', 'The approval failed; the status change was undone.')`.
  - **Defect:** the text is unconditional. A status change is made only for a stage whose document kind has `approval_status` and whose status equals `approval_from`: in the software-engineering manifest, a change at `proposed`. For a prompt, an acceptance, or a change whose status is already `approved` (a stale approval), `approve.py` can fail with no status write, and the card still states that one was undone.
  - **Effect:** a misleading sentence on the card. The `approve.py` message below it is correct, and no file is affected.
  - **Criterion affected:** none. FR-06 requires that the failure be shown, without a text.
  - **Remedy (for the planner):** show the sentence only when the review's stage has a status to complete, or say "any status change was undone".
  - **Disposition (P02.11):** info; no work required for closure.

**Considered and not a finding**

- **State event after an approval (report §5.0 item 2):** not specified, but needed for FR-05's "the item is complete" to reach the open screens, because the hub does not watch `ai/approvals.yaml`. It publishes `state {areas: [workspace]}`, which renews the cached items and dashboard. It is within `runner.py` and covered by T9 (M11). Accepted as a deviation within scope.
- **Generic acceptance rule (report §5.0 item 3):** for the SE manifest, the stages after `implement` with an approval and no evidence are exactly `accept`, so the result equals the literal FR-01 (ii).
- **Additional keys (report §5.0 item 4):** `planner` in the review mapping, so a reloaded card can say `No planner model configured`; `error` when the assessment reply could not start. FR-02 does not forbid either.
- **Next action and Waiting for you for a proposed change:** in the browser fixture, `f0f0f0f1` with a `proposed` change showed the next action `Planner: write the change document` and no `Approve` entry, while `Review and approve` was offered. `_next_action` and the approval entries are unchanged by this range; see O-04.
- **Review of a stage whose approval was recorded in a terminal:** Approve answers 409 `no longer needs approval` (T8), and the review stays open and listed. Report §6.0 records this; FR-04 specifies the 409.
- **Timeout kill of `approve.py`:** a kill between its write of `ai/approvals.yaml` and its commit leaves the file modified. `stages.scan` reads committed approvals only and warns about the uncommitted change, so no approval is counted. Report §6.0 records this. `approve.py` is outside the scope.
- **Run naming by substring (report §6.0):** `names_item` matches the uuid anywhere in `task_ref` or `task_file`. Work item uuids are 8 hex digits; a false match needs another item's uuid inside the task file name.
- **The audit-22173e83 F-01 window:** P2 shows accepts and approvals serialized by `writer.LOCK`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "branch head", not `0a8cc42`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-6e97d1c0 is v1.0, status `proposed` ("awaits operator approval"), and issue-6e97d1c0 is `open`, although the change is implemented and merged. The GTach live check named in the change's deployment notes is not yet recorded.
- **O-03:** both session branches are still on `origin`: `claude/youthful-dirac-zz5iwr` at `b8f0299` and `claude/webui-approvals-impl-bebsvg` at `0a8cc42`. `0a8cc42` is `origin/main` (fast-forward).
- **O-04:** for a work item whose change is `proposed`, the first missing entry is the change document's incomplete status, so `_next_action` reads `Planner: write the change document` and Waiting for you has no approval entry, although the operator can now complete the status through Review and approve. `_next_action` is unchanged by this range.
- **O-05:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-6e97d1c0"
  title: "Verification audit — change-6e97d1c0 review cards, planner assessment and approvals (web GUI work item 2d)"
  date: "2026-12-08"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing sessions)"

scope:
  target: "ai/webui/src/chat/ (reviews.py, tools.py, runner.py, context.py), ai/webui/src/services/ (approvals.py, items.py, status.py, writer.py), ai/webui/src/server.py, ai/webui/src/plugins/items/screen.js, dashboard/screen.js, ai/webui/static/chat.js, app.js, app.css, tests/webui/test_webui_approvals.py and three amended tool-set assertions; dev/design/design-7d400678-web-gui.md v1.9 against deliverable.design_text (04aea7d..0a8cc42; change-6e97d1c0)"
  criteria:
    - "prompt-6e97d1c0 (amendment 1) FR-01 to FR-10, test cases T1 to T12 and success criteria"
    - "FR-10: design_text edits (a) to (e) applied exactly, in a separate first commit"
    - "CON-08: only the operator's approval route runs approve.py; approvals.yaml written only by approve.py; CON-09: assess_approval writes only session events"
    - "NFR-05: session files append-only; status completion through write_atomic, linter and undo under writer.LOCK"
    - "NFR-02 unchanged"
    - "blocking calls off the event loop on the review and approval routes"
    - "mutations M1 to M10, and M11 for the state event fix, against the full offline suite"
    - "regressions: full suite at 04aea7d, b8f0299 and 0a8cc42; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the prompt move and the three permitted assertion changes"
    - "defects introduced on lines changed by 04aea7d..0a8cc42"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "approve.py and stages.py themselves; commit-first (FR-07-03, increment 3); the test result on the acceptance card (increment 5)"
    - "Operator live check with oMLX in GTach; here a stub provider and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/webui/static/chat.js reviewCard (failed approval branch)"
      description: "F-01: a failed approval card always says 'the status change was undone', also for a prompt, an acceptance or an already approved change, where no status change was made"

observations:
  - "O-01: report §7.0 gives its own commit as 'branch head', not 0a8cc42"
  - "O-02: change-6e97d1c0 v1.0 proposed and issue open although merged; the GTach live check is not yet recorded"
  - "O-03: branches claude/youthful-dirac-zz5iwr (b8f0299) and claude/webui-approvals-impl-bebsvg (0a8cc42) are on origin; 0a8cc42 is origin/main"
  - "O-04: a proposed change shows the planner's next action ('write the change document') and no approval entry although Review and approve is offered (pre-existing next-action rule)"
  - "O-05: tests not run under Python 3.11"

metrics:
  items_audited: 15
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 1

recommendations:
  - "Close change-6e97d1c0 with issue-6e97d1c0, prompt-6e97d1c0 (already closed), report-6e97d1c0 and this audit once the operator's GTach live check is recorded: every acceptance criterion is met, the design v1.9 text matches design_text exactly, all mutations are killed, no regression"
  - "F-01 (info): word the failed approval text on the card conditionally when the card is next changed; no work required for closure"

traceability:
  design_refs:
    - "design-7d400678 v1.9 status line, §5.2, §7.4, §8.3, §9.1"
    - "requirements-7d400678 FR-07-01, FR-07-02, FR-07-04, FR-07-05, FR-08-02, CON-08, CON-09, NFR-02, NFR-05"
  issue_refs:
    - "issue-6e97d1c0"
  related_audits:
    - { audit_ref: "audit-22173e83", relationship: "related" }
    - { audit_ref: "audit-b93e1a9b", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0): 04aea7d 1227 passed, b8f0299 1245 passed, 0a8cc42 1249 passed, 4 skipped each. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at all three. Design v1.9: design_text applied by script to the 04aea7d design equals faf112f byte for byte. M1 to M11 each killed. Probes: loop gap at most 0.014 s with a 1 s linter and a 1 s approve.py; an accept in another session waits for a failing approval and its revision is kept; two concurrent approvals of one stage give 200 and 409 with one approve.py run. Browser check (Chromium 158, Playwright 1.63.0, light and dark): 7 steps pass; the only console line is the specified 422."

version_history:
  - version: "1.0"
    date: "2026-12-08"
    changes: ["Initial verification audit of change-6e97d1c0"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-6e97d1c0:**
  - Every acceptance criterion (FR-01 to FR-10) is met. FR-10's design text matches `deliverable.design_text` exactly.
  - Every success criterion is met:
    - T1 to T12 pass, and M1 to M10 fail their tests.
    - There is no failure beyond either baseline. Only the three permitted assertions changed. Both checkers report 0 errors.
    - `approvals.yaml` is written only by `approve.py`; no approval runs without an open review; the planner has no path to an approval.
    - The scope is limited to `deliverable.files` and the prompt move. Both sessions pushed their branches without merging (the operator merged fast-forward), and report §7.0 lists both branches, both starting commits and every hash but its own (O-01).
  - There is no regression.
  - The only finding is F-01, info. It does not hold the change open.
- **Planner actions:**
  - Accept, or reject, report §5.0 items 2 to 4 as deviations (§6.5). A rejection becomes a remediation round (P02.11, at most one).
  - Record the operator's GTach live check in change-6e97d1c0 and update its status (O-02).
  - Then close change-6e97d1c0 with issue-6e97d1c0, report-6e97d1c0 and this audit.
  - Update the `dev/task.md` row `7d400678`: 2d done, increment 2 complete.
  - Optionally note F-01 and O-04 for increment 3, which changes the approval flow (commit-first).
- **Operator check (GTach):** the points of report §6.0, in particular:
  - Review and approve a proposed change with the oMLX planner: the assessment through `assess_approval`, the status set, the approval committed, the stage advanced;
  - the same for a prompt, and no Review and approve on the prompt row before a prompt exists;
  - an acceptance after a real SHIP of the item's prompt, with Work items showing the item complete without a reload;
  - a failing approval (status undone), the uncommitted-documents notice, the document links and the Waiting for you entries;
  - whether the oMLX chat template accepts the approval result line at the start of the next operator message.
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-08 | Initial verification audit of change-6e97d1c0 |

---

Copyright (c) 2026 William Watson. MIT License.
