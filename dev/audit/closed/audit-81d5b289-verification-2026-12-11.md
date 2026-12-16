# Verification Audit — Approval Workflow Gaps (change-81d5b289)

Created: 2026 December 11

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

- **Subject:** change-81d5b289 (web GUI increment 3, change 1). The claims audited are issue-81d5b289 v1.0, change-81d5b289 v1.0, prompt-81d5b289 (closed, with amendment 1) and report-81d5b289 v1.1.
  - First session (branch `claude/compassionate-thompson-awp23f`): `58a2576` (design v1.10), `e76fc54` (report v1.0, stopped at D-01). The planner's amendment 1 is `acb6e7c`.
  - Second session (branch `claude/amazing-ptolemy-ecjz46`): `a1cd7f7` (feat(webui)), `59319de` (test(webui)). The report v1.1 and the prompt move are in `a4a7dc0`.
  - Range requested: `bd313be..a4a7dc0` on `main`. `bd313be` is the first session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Design v1.10 (FR-10):** `58a2576` applies edits (a) to (g) of `deliverable.design_text` byte for byte. Applying the seven edits by script to the `bd313be` design gives a file identical to the `58a2576` design. The design text is identical in the prompt at `bd313be`, `acb6e7c` and `a4a7dc0`, and the design is unchanged after `58a2576` (§3.2).
  - FR-01 to FR-09 are implemented. The 25 added test cases (T1 to T10) are present and pass (§3.1, §3.7).
  - **Deviations:** D-01 (the stop of v1.0) is resolved by amendment 1. D-02 (rule (iii) also requires `stage.approval`) changes no result for the SE manifest and keeps rule (iii) within what `approve.py` accepts (§3.5).
  - **Changed existing assertions:** five places in two files. Each falls under the base constraint (FR-02 next action wording) or amendment 1 (d), (e) and (f). The index shift in `test_t10_dashboard_entries` is the mechanical consequence of (e) (§5.2).
  - **CON-08, CON-09, NFR-05, NFR-06:** the binding check runs inside `writer.LOCK` through `check()`; `approve.py` is not run for a superseded or changed review; superseding is an appended event; every new blocking call runs in `asyncio.to_thread`. Largest event-loop gap with a 1 s `stages.scan` and a 1 s `approve.py`: 0.017 s (§3.3, §3.4).
  - **Concurrency (§3.6):** a view built while an approval completes may append a supersede event, but approved wins in both windows probed, and the card shows approved. A view built while a **failing** approval holds its status write supersedes the review permanently, with the reason `changed: <path>`, although the document is restored byte for byte (F-01).
  - **Mutations:** M1 to M8 of the prompt are each killed by their target test, with the failing sets the report gives. Of thirteen additional mutations, eight are killed and two are equivalent for the SE manifest (M19, the D-02 condition; M21). M10, M11 and M18 survive (§4.0, F-02).
  - **Suite:** `bd313be` 1251 passed; `acb6e7c` 1251 passed; `a4a7dc0` 1276 passed; 4 skipped each. Both checkers report 0 errors at all three commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files`, the first session's report and the prompt move (§5.3).
  - **Findings:** F-01 (low): superseding on a view runs outside `writer.LOCK` and treats an in-flight approval's status write as a content change. F-02 (info): two specified conditions have no test: approved wins over superseded (FR-04) and the open-document condition of rule (iii) (FR-01).
- **Recommendation:** no unmet acceptance criterion and no regression. F-01 is low and does not affect the safety property (no approval of changed content). change-81d5b289 can close after the planner's disposition of F-01 and the operator's live check in solax-modbus (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/eager-curie-pgdtx1` was at `a4a7dc0` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents, and report v1.0 at `e76fc54`;
  - the prompt diff `bd313be..acb6e7c` (amendment 1);
  - audit-6e97d1c0 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` in detached worktrees at `bd313be`, `acb6e7c` and `a4a7dc0`. `linter.py dev` and `protocol_checker.py dev` were run at all three.
- **Design check:** a script parsed `deliverable.design_text` from the prompt's YAML at `bd313be`, applied edits (a) to (g) to the `bd313be` design (each replaced or anchoring string occurring exactly once; the bullet after the `An item is closed …` bullet of §7.1; the paragraph after the `Review cards (v1.9, FR-07-01)` paragraph; the paragraph after numbered item 3 of §8.2 and before `Message actions (v1.7, FR-03-06)`; the `work_status` row; the §9.1 row; the row after 1.9) and compared the result with the `58a2576` design byte for byte. The `design_text` of the prompt was compared at `bd313be`, `acb6e7c` and `a4a7dc0`.
- **Code review:** `git diff acb6e7c a4a7dc0` was read line by line against FR-01 to FR-09 of the amended prompt and the normative change requirements, together with the call sites it depends on:
  - `stages.scan`, `stage_blobs`, `blob_hash`, `approval_mismatch`, the missing entries of `_missing_for` and `_task_content_mismatch`;
  - `engine_control.engine_state`, `paths.state_dir`;
  - `approve.py` (stage without approval, an unchanged committed approval);
  - `writer.LOCK`, `apply`, `complete_status_locked`, `restore`;
  - `ChatService.view`, `open_review`, `approve`, `_open_review_of`, `_act`, `start`, `edit`, `delete_event`, `accept`;
  - `context.item_status`, `context_block`, `to_openai`; `tools._work_status`;
  - `server.one_session`; `events.POLL_INTERVAL`; `chat.js` `reviewCard`, `renderEvents`, the `state` handler.
- **Mutations:** each of M1 to M21 was applied by script (the replaced text occurring exactly once) to its own detached worktree at `a4a7dc0`, and the full offline suite was run on each, six worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in the scratch worktree at `a4a7dc0`, not committed). All of them exercise lines the change altered:
  - P1: event-loop lag on `GET /api/chat/sessions/{id}` with an open review, `POST /api/reviews` and `POST /api/approvals`, with `stages.scan` and `approvals.run_approve` each blocking 1 s before the real call.
  - P2: a view of the item session 0.4 s after `POST /api/approvals` of a proposed change started, with `approve.py` delayed 1 s (a) before it runs and (b) after it has committed and before the approval event is recorded.
  - P3: the same view during an approval that fails (pre-commit hook), `approve.py` delayed 1 s before it runs.
  - P4: the number of `stages.scan` calls of a view of a session without an open review, at `acb6e7c` and `a4a7dc0`.
- **Scope limits (P02.10.1):** no browser check was made (the report records nine smoke steps; the request named none). No code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `a4a7dc0` | Result |
|---|---|---|---|
| FR-01 | `approval_stages` rule (iii): a stage with evidence whose document kind has `approval_status`, while an open document of the stage has the status `approval_status.from`; rules (i), (ii) kept; none for a closed item; manifest order, no duplicates; amendment 1: includes a terminal approval of a still-proposed change; local import of `stage_kind` | `items.approval_stages` (rule (iii) after (ii), `wanted` set, result in `manifest.stages` order; `if closed: return []` first; local import). T1, T2 (three tests), M1, M18. D-02 adds `st.approval` (§3.5) | Met |
| FR-02 | `_next_action(manifest, item, approvals)`: no current stage → Complete; approvals → `You: approve <approvals[0]>`; a missing `document` entry with an open document of that stage → `complete the <stage> document (status <status>)`; other rules unchanged; `_build` passes approvals | `items._next_action`, `_build` (`approvals` computed once and passed). T3 (three tests), M2, M15 | Met |
| FR-03 | `binding_of`: `{documents: stage_blobs}` for a stage with evidence; `{engine: {status, rc}, files: {work-summary.txt, awaiting-approval.md: blob hash or None}}` otherwise; stored as `review.binding`; `changed()` reasons; no binding → `opened before document binding` | `reviews.binding_of`, `_file_hash`, `changed`, `build_review`. Keys of `stage_blobs` are relative to `ai/workspace/`. T4 (binding asserted), T5 (binding asserted, four cases), T5 reasons, T6, M3, M5, M6 | Met |
| FR-04 | `supersede` event `{type, id, review, reason, time}`; `state` → superseded, approved wins; `open_review`/`open_all` only open; `annotate` adds `superseded`; checks (a) view with fresh items, (b) `open_review` supersedes and opens a new review (201), (c) inside `check()`: 409 with the specified text, `approve.py` not run, nothing written; item gone or stage not needed → `the stage no longer needs approval` | `reviews.supersede`, `state`, `annotate`; `runner._stale_reason`, `_supersede` (state re-read under the store lock), `_supersede_changed` (fresh `items_service.items`), `open_review`, `approve.check`. `time` is added by `store.append` (T4 asserts it). T4, T5, T6, M3, M4, M9, M12, M20. See F-01 and F-02 | Met |
| FR-05 | `_build` adds `engine: {status, rc}` when the run names the item, else None; context block `Engine: … run of this work item` and `Approvals pending: …` after Next action; `work_status` description as specified | `items._build`; `context.context_block`; `tools._gui_tools` (text equal to the prompt's); `_work_status` returns the item dicts with the field. T7, M17 | Met |
| FR-06 | ship and a stage without evidence in approvals: blank line, `Engine run evidence (state folder):`, each file's first 8000 characters and the truncation line, or `<name>: absent`; `item_status` passes it; `errors='replace'` | `context.EVIDENCE_CHARS`, `_evidence`, `item_status`, `context_block`. T7 (two tests), M16, M21. The block follows the Documents list (report O-11) | Met |
| FR-07 | (a) both approve.py patterns replaced, the re-approve pattern first; (b) the profile line as two lines; (c) `start(origin=)`, `open_review` passes `review`; edit and delete refused 400; `Review request` label without Edit and Delete, Copy stays; `to_openai` unchanged | `context._APPROVE_HINTS` (order as specified), `_missing_line`; `planner-profile.yaml` (only that line); `runner.start`, `_check_not_review_request` in `edit` and `delete_event`; `chat.js` `isReviewRequest`. The pattern also covers stages.py's task-content mismatch entry, which ends in the same command. T8 (three tests), T10, M7, M13, M14 | Met |
| FR-08 | `approve()` returns `status_undone` (True only after a restored status write; False on success); stored on the approval event; an older event counts as false; conditional sentence in `chat.js` | `approvals.approve` (both returns), `reviews.record_approval`, `annotate` (`bool(...)`), `runner.approve`, `chat.js` `reviewCard`. T9 (three cases), T10, M8 | Met |
| FR-09 | superseded card: header, documents and assessment as before, the specified line, no Approve; `app.css` only if needed | `chat.js` `reviewCard` (`st === 'superseded'` line; Approve only when `st === 'open'`); `app.css` unchanged, the existing `.superseded` state classes are used. T10 | Met |
| FR-10 | Design text (a) to (g) applied exactly in a separate first commit `docs(dev): design-7d400678 v1.10 (approval workflow gaps)` | `58a2576` (first commit of the range, only the design file); scripted comparison (§3.2) | Met |

### 3.2 Design v1.10 Against `design_text`

| Edit | Location in `58a2576` | Result |
|---|---|---|
| (a) | Status line: `… and 2026-12-08 (v1.9) and 2026-12-11 (v1.10).` | Exact |
| (b) | §7.1: the bullet `- Amendment v1.10 (operator decisions 2026-12-11, increment 3 change 1): …` after `  - An item is closed when all its documents are in \`closed/\` folders.` | Exact |
| (c) | §7.4: the `Review binding (v1.10, operator decisions 2026-12-11): …` paragraph after the `Review cards (v1.9, FR-07-01)` paragraph, separated by blank lines | Exact |
| (d) | §8.2: the `Context block additions (v1.10): …` paragraph after item 3 and before `Message actions (v1.7, FR-03-06)` | Exact |
| (e) | §8.3 row `work_status`: `Stage report, next actions, stages that need approval and the engine result (v1.10)` | Exact |
| (f) | §9.1 row `ai/chat/sessions/<id>.jsonl`: `` `review`, `assessment`, `approval`, `supersede`, `card` `` | Exact |
| (g) | Version History row 1.10 after row 1.9 | Exact |

- The script's result equals the `58a2576` design byte for byte. `58a2576` replaces three lines (a, e, f) and adds six (the bullet, two paragraphs with their blank lines, the row); nothing else in the design changed.
- `deliverable.design_text` is identical in the prompt at `bd313be`, `acb6e7c` and `a4a7dc0`; amendment 1 did not alter the text the commit was made against.
- The design at `a4a7dc0` equals the design at `58a2576`.
- The commit message is the one FR-10 specifies, and `58a2576` is the first commit after `bd313be`.

### 3.3 CON-08, CON-09, NFR-05, NFR-06

- **CON-08:**
  - No tool was added. The only tool change is the `work_status` description; the tool list assertions of change-6e97d1c0 pass unchanged.
  - `run_approve` is still called only from `approvals.approve`. `approvals.approve` calls `check()` first inside `with writer.LOCK`; `ChatService.approve`'s `check()` re-reads the review (open, uuid, stage), computes `_stale_reason` with fresh items and the current binding, and raises 409 before the re-scan, the status write and `approve.py`.
  - A review already superseded is refused earlier, by `_open_review_of` before the lock (409 `review <r-id> is superseded, not open`), and again inside `check()`.
  - T4 and T6 patch `run_approve` with a spy and show it uncalled, the document and `approvals.yaml` unchanged and no approval event. M4 removes the binding comparison from `check()` and is killed.
  - No module of `ai/webui/` writes `ai/approvals.yaml`.
- **CON-09:** the added writes are `store.append` calls (supersede events, the `origin` key, `status_undone`). No project file is written outside the existing approval and writer paths.
- **NFR-05:** `reviews.supersede` appends `{type: supersede, id, review, reason}`; `store.append` adds `time`. The review event is never edited: `annotate` builds the superseded state on the returned copy. `_supersede` re-reads the state under the store lock and appends only for an open review, so a view and an Approve do not both append for one review (T4: one supersede after two views).
- **NFR-06:** no context, binding or next action calls a model. The new blocking work runs off the event loop:
  - `view` (with `_supersede_changed`) through `asyncio.to_thread` in `server.one_session`, and inside `_act` work for edit, delete, accept and approve;
  - `open_review`'s `_stale_reason`, `_supersede` and `build_review` inside its `work`, run by `asyncio.to_thread`;
  - `approve`'s `check()` inside `_act` work;
  - `context.item_status` (`_evidence`) from `_build`, run by `asyncio.to_thread`; `work_status` by `asyncio.to_thread` from `dispatch`.
- **NFR-02:** the added code contains no `log` call and no `print`. The added response texts carry review ids, uuids, stage names and workspace paths only.

### 3.4 Blocking Work off the Event Loop

| Route (P1, `stages.scan` and `approve.py` each blocking 1 s) | Status | Duration | Largest loop gap |
|---|---|---|---|
| `GET /api/chat/sessions/{id}`, one open review | 200 | 3.18 s | 0.014 s |
| `POST /api/reviews`, the open review unchanged | 200 | 3.25 s | 0.017 s |
| `POST /api/approvals` | 200 | 6.64 s | 0.016 s |

- The durations count the scans the routes now make: a view with an open review scans three times (`items`, `stages.scan` in `_supersede_changed`, and the view's existing status scan). P4 shows that a view without an open review scans once, as at `acb6e7c` (report O-07).

### 3.5 Amendment 1 and D-02

- **FR-01 note:** a change approved with `approve.py` in a terminal while still `proposed` is listed by rule (iii). `test_t2_terminal_approval_of_a_proposed_change` approves it through the GUI: 200, status `approved`, two `approvals.yaml` entries. `approve.py` accepts the second entry because the status write changes the document's blob hash (`approval_mismatch`).
- **The 409 path:** `test_t2_terminal_approval_of_a_prompt` keeps `no longer needs approval` for a prompt approved in a terminal; the 409 now comes from `check()`, with the superseded wording (report O-06).
- **Constraint (f):** the helper `_review` adds `binding` from `reviews.binding_of`; it changes no assertion.
- **D-02:** rule (iii) requires `st.approval` in addition to the prompt's conditions. `approve.py` refuses a stage without approval (`stage '<id>' takes no approval`), so without the condition such a stage would be offered with an Approve that always fails. In the SE manifest only `change` has `approval_status.from`, and its stage has `approval: true`; M19 (the condition dropped) survives, confirming it is equivalent there. D-02 narrows FR-01 only where FR-01 would offer an impossible approval. Accepted as a deviation within scope.

### 3.6 Concurrency: a View While an Approval Completes

| Probe | View 0.4 s into the approval | Approve | Card afterwards | Session events of the review |
|---|---|---|---|---|
| P2 (a): `approve.py` delayed before it runs | `superseded`, `changed: change/change-f0f0f0f1-fix-export-paging.md` | 200 | `approved`, `superseded` None | review, supersede, approval |
| P2 (b): after its commit, before the event | `superseded`, `the stage no longer needs approval` | 200 | `approved`, `superseded` None | review, supersede, approval |
| P3: failing `approve.py` (hook) | `superseded`, `changed: change/…` | 422 | `superseded`, `changed: change/…` | review, supersede, approval (failed) |

- **Approved wins:** in both windows of P2 the approval completes, the approve response's view and every later view show `approved`, and `annotate` gives `superseded: None`. `reviews.state` returns approved when an approved approval event exists, whatever the order of the events. The requirement holds.
- **Why the view supersedes:** `_supersede_changed` does not take `writer.LOCK`. During an approval of a `proposed` change, the status write (`complete_status_locked`) changes the document's blob hash before `approve.py` runs; after `approve.py` commits, the stage leaves the approvals. A view in either window sees a changed or no longer needed review.
- **P3:** the failing approval restores the document byte for byte, but the supersede appended by the concurrent view stays, so the review cannot be approved again and its card names a change that no longer exists (F-01).
- **Reachability in the GUI:** the hub polls the workspace every second (`events.POLL_INTERVAL`) and publishes a `workspace` state event on a change; `chat.js` then reloads the open session view (`state` handler; `state.pending` is set only for replies). An approval whose `approve.py` run (git commit with its hooks) spans a poll can therefore trigger the view itself, without any operator action.

### 3.7 Test Cases

| Test | Test function(s) in `tests/webui/test_webui_approval_gaps.py` | Result |
|---|---|---|
| T1 | `test_t1_reapproval_after_status_reset` | Present, pass |
| T2 | `test_t2_not_listed`, `test_t2_terminal_approval_of_a_proposed_change`, `test_t2_terminal_approval_of_a_prompt` | Present, pass |
| T3 | `test_t3_next_action`, `test_t3_next_action_after_a_reset`, `test_t3_complete_the_document` | Present, pass |
| T4 | `test_t4_view_supersedes_a_changed_review`, `test_t4_open_review_and_approve_of_a_changed_review` | Present, pass |
| T5 | `test_t5_accept_review_binding[unchanged, summary, rc, ended]`, `test_t5_changed_reasons` | Present, pass |
| T6 | `test_t6_review_without_binding`, `test_t6_approve_refuses_unbound_review_without_view` | Present, pass |
| T7 | `test_t7_engine_and_evidence_in_the_context_block`, `test_t7_evidence_both_files` | Present, pass |
| T8 | `test_t8_approve_py_pointer`, `test_t8_review_request_origin`, `test_t8_planner_profile` | Present, pass |
| T9 | `test_t9_status_undone[prompt, change]`, `test_t9_success_and_older_events` | Present, pass |
| T10 | `test_t10_static_checks` | Present, pass |

- The 25 cases are all in the new file. This matches 1276 − 1251.
- Each test covers its prompt scenario. T3 adds `complete the change document (status draft)`. T4 adds an Approve of a changed open review without a preceding view. T5 `ended` expects `the stage no longer needs approval` on the view, not the prompt's `engine state changed`: when the run is no longer the shipped one, rule (ii) no longer lists accept and FR-04's "no longer needs the stage" applies first; `changed()` itself still returns `engine state changed` (report O-08). This follows FR-04 and is not a deviation.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `a4a7dc0`. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | rule (iii): the listing statement removed | 4 failed, 1272 passed | T1, T2 terminal change, T3 after a reset, `test_t8_refusals` | same |
| M2 | `_next_action`: the approvals rule removed | 5 failed, 1271 passed | T3 (two), T7 context block, `test_t10_dashboard_entries`, `test_t5_document_missing_gives_planner` | same |
| M3 | `changed()` returns None first | 8 failed, 1268 passed | T4 (two), T5 `summary`, `rc`, `ended`, T5 reasons, T6 (two) | same |
| M4 | `approve`'s `check()`: `reason = None` (no binding comparison) | 2 failed, 1274 passed | T4 open_review and approve, T6 without view | same |
| M5 | `binding_of`: `files: {}` | 4 failed, 1272 passed | T5 (four cases) | same |
| M6 | `changed()`: no binding → None | 3 failed, 1273 passed | T5 reasons, T6 (two) | same |
| M7 | `_missing_line`: no replacement | 1 failed, 1275 passed | T8 pointer | same |
| M8 | `approve()`: `status_undone` True on failure and on success | 2 failed, 1274 passed | T9 `prompt`, T9 success and older events | same |
| M9 | `view`: `_supersede_changed` not called (FR-04 (a)) | 5 failed, 1271 passed | T4 view, T5 `summary`, `rc`, `ended`, T6 view | — |
| M10 | `state`: a supersede event returns superseded as soon as it is met | 1276 passed | none | — |
| M11 | `state`: superseded wins over approved | 1276 passed | none | — |
| M12 | `open_review`: an existing review never checked (FR-04 (b)) | 1 failed, 1275 passed | T4 open_review and approve | — |
| M13 | `_check_not_review_request`: never refuses | 1 failed, 1275 passed | T8 origin | — |
| M14 | `open_review`: `origin=None` | 1 failed, 1275 passed | T8 origin | — |
| M15 | `_next_action`: the `complete the <stage> document` rule removed | 1 failed, 1275 passed | T3 complete the document | — |
| M16 | `context_block`: no truncation at `EVIDENCE_CHARS` | 1 failed, 1275 passed | T7 context block | — |
| M17 | `_build`: `engine` set without `names_item` | 1 failed, 1275 passed | T7 context block | — |
| M18 | rule (iii): `not d.closed` dropped | 1276 passed | none | — |
| M19 | rule (iii): `not st.approval` dropped (D-02) | 1276 passed | none (equivalent for the SE manifest) | — |
| M20 | `_stale_reason`: the `stage not in approvals` condition dropped | 1 failed, 1275 passed | T5 `ended` | — |
| M21 | `_evidence`: the `ship` condition dropped | 1276 passed | none (equivalent: accept is listed only by rule (ii), which requires `ship`) | — |

- M1 to M8, the prompt's mutations, are each killed by their target test, with the same failing sets as report §3.0. A first M8 run that changed only the failure return was killed by T9 `prompt` alone; the table gives the prompt's "always true".
- Of the thirteen additional mutations, eight are killed (M9, M12 to M17, M20). M19 and M21 are equivalent for the SE manifest. M10, M11 and M18 survive: the precedence of approved over superseded (FR-04) and the open-document condition of rule (iii) (FR-01) have no test (F-02). The code is correct on both (§3.6; rule (iii) source).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `bd313be` (baseline, first session) | 1251 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `acb6e7c` (baseline, second session) | 1251 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `a4a7dc0` (after) | 1276 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.0 and §4.0.
- The four linter warnings are identical at all three commits (missing `metadata.schema_type` in three designs; one anchor in design-eb782f83).
- The 25 additional passes are the 25 added cases. `ai/core/`, the engine (`approve.py`, `orchestrator.py`), `stages.py` and the checkers are unchanged.

### 5.2 Changed Existing Assertions

| File:line at `a4a7dc0` | Test | Change | Permission | Result |
|---|---|---|---|---|
| `tests/webui/test_webui_services.py:144` | `test_t5_document_missing_gives_planner` | `Planner: write the change document` → `You: approve change` | base constraint: next_action wording (FR-02); the prompt names `:143` | Permitted |
| `tests/webui/test_webui_approvals.py:456–457` (was 452) | `test_t8_refusals`, `no longer` | 409 → 200 and `status_set.value == "approved"` | (d), exactly as worded | Permitted |
| `tests/webui/test_webui_approvals.py:538` (was 532) | `test_t10_dashboard_entries` | the kinds gain a second `approval` | (e), exactly as worded | Permitted |
| `tests/webui/test_webui_approvals.py:539, 541, 543` | `test_t10_dashboard_entries` | `waiting[2..4]` → `waiting[3..5]`; compared values unchanged | consequence of (e): the added entry precedes them | Permitted (consequence) |
| `tests/webui/test_webui_approvals.py:233–234` | helper `_review` | adds `binding`; no assertion | (f) | Permitted |

- `git diff acb6e7c a4a7dc0 -- tests/webui/test_webui_approvals.py tests/webui/test_webui_services.py` removes exactly the seven lines listed above (one in `test_webui_services.py`, one in `test_t8_refusals`, five in `test_t10_dashboard_entries` including a comment); every other change is an addition.
- The assertions the prompt named as possibly affected at `test_webui_services.py:128` and `test_webui_chat_services.py:203` are unchanged and pass. No whole-dict comparison needed a change.
- The report names every change, its line and reason (report §2.0); the index shift is named there as a consequence of (e).

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `58a2576` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `e76fc54` docs(dev) | `dev/reports/report-81d5b289-webui-approval-workflow-gaps.md` (new, v1.0) |
| `acb6e7c` docs(dev), planner | `dev/prompt/prompt-81d5b289-webui-approval-workflow-gaps.md` (amendment 1) |
| `a1cd7f7` feat(webui) | `ai/governance/software-engineering/planner-profile.yaml`, `ai/webui/src/chat/context.py`, `reviews.py`, `runner.py`, `tools.py`, `ai/webui/src/services/approvals.py`, `items.py`, `ai/webui/static/chat.js` |
| `59319de` test(webui) | `tests/webui/test_webui_approval_gaps.py` (new), `test_webui_approvals.py`, `test_webui_services.py` |
| `a4a7dc0` docs(dev) | `dev/reports/report-81d5b289-webui-approval-workflow-gaps.md` (v1.1); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff bd313be a4a7dc0` touches 14 paths, all in `deliverable.files`, the report and the prompt (amendment 1 and its move). `server.py` and `app.css` ("only if needed") are unchanged.
- `planner-profile.yaml`: only the one line of FR-07 (b) changed, into the two specified lines.
- No forbidden file was touched: `ai/core/`, the engine, the checkers, `governance.md`, `primer.md`, the manifest, the templates, the Documents plugin, Overwatch, READMEs, `dev/requirements/` and `dev/task.md`. In `dev/design/` only design-7d400678 changed, only by the design text.
- The commit types follow the deliverable: docs(dev) for the design, the reports and the prompt move, feat(webui) for code, test(webui) for tests. No fix(webui) commit was needed.
- The issue and change documents were left active, as the deliverable requires.
- Both session branches are on `origin` and were not merged by the sessions; `main` is at `a4a7dc0` (fast-forward).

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

- **F-01: A view during an approval supersedes the review on the approval's own status write.**
  - **Location:** `ai/webui/src/chat/runner.py` `ChatService._supersede_changed` (called first in `view`), with `_stale_reason`; the same applies to the `_stale_reason` check in `open_review`.
  - **Defect:** FR-04 (a) and (b) run outside `writer.LOCK`. While `approvals.approve` holds the lock, the document carries the approval's own status write (`proposed` → `approved`) until `approve.py` succeeds or the write is restored. A view in that window computes a changed binding and appends a supersede event. When the approval then fails, the document is restored byte for byte, but the supersede stays.
  - **Evidence:** P3 (§3.6): after a failing approval with a concurrent view, the review is `superseded` with the reason `changed: change/change-f0f0f0f1-fix-export-paging.md`; the document equals its bytes before the approval. P2: in the successful case the approval wins, but the session keeps a supersede event for the approved review and a view during the approval shows the card as Superseded without Approve.
  - **Reachability:** the hub's one-second workspace poll and `chat.js`'s reload of the session view on a `workspace` state event can trigger the view without operator action (§3.6). The window is the length of `approve.py`'s run, which includes the project's git hooks.
  - **Effect:** after a failed approval of a proposed change, the card says the document changed when it did not, Approve is gone, and the operator must open a new review and wait for a new assessment. No approval is recorded on changed content, and no file is affected: the safety property of FR-04 holds.
  - **Criterion affected:** FR-04 in intent ("a changed open review is superseded"; the content did not change). The design v1.10 §7.4 says "When that content changes, the review is superseded."
  - **Remedy (for the planner):** skip the view and `open_review` checks while `writer.LOCK` is held (a non-blocking acquire, keeping NFR-06), or run them under the lock; the `approve` check is already there.
  - **Disposition (P02.11):** low; the planner decides between a remediation round and recording it for the next change of the approval flow.

### 6.5 Info

- **F-02: Two specified conditions have no test.**
  - **Location:** `ai/webui/src/chat/reviews.py` `state`; `ai/webui/src/services/items.py` `approval_stages` rule (iii); `tests/webui/test_webui_approval_gaps.py`.
  - **Defect:** FR-04 requires `reviews.state` to return approved when both an approved approval and a supersede event name a review; M10 and M11, which reverse the precedence, survive the full suite. FR-01 requires rule (iii) to count only an open (not closed) document; M18, which drops `not d.closed`, survives. T2's closed case is a closed item, which returns before rule (iii).
  - **Effect:** none at `a4a7dc0`: the code is correct on both (P2; source review). A later change could reverse either unnoticed: an approved review shown as superseded after the case of P2, or a closed `proposed` change of an open item offered for approval.
  - **Criterion affected:** none. The prompt's mutation list covers neither condition.
  - **Remedy (for the planner):** a test with a review, a supersede and an approved approval event in both orders; a test with an open item whose only change document is closed with status `proposed`.
  - **Disposition (P02.11):** info; no work required for closure.

**Considered and not a finding**

- **D-02:** narrows FR-01 only where an approval could not be recorded; equivalent for the SE manifest (§3.5, M19).
- **T5 `ended` reason:** follows FR-04's "no longer needs the stage" (§3.7; report O-08).
- **The 409 text for a stage that no longer needs approval** ends with "open a new review with Review and approve", which is not offered for that stage (report O-06). The text is the one FR-04 (c) specifies for every superseded review.
- **Copy on the review request:** FR-07 (c) says "Copy stays", but operator messages had no Copy action; the implementation adds one for the review request only (report O-10). Within the requirement's intent.
- **A view during a successful approval** appends a supersede event to a review that ends approved; `annotate` hides it and the state is approved. Recorded with F-01, not separately.
- **`item_status` with the hub** reads `engine` and `approvals` from the cached work items, as before the change for `approvals`; FR-05 and FR-06 do not require fresh items for the context block (FR-04 (a) requires them for superseding, and `_supersede_changed` uses fresh items).
- **Rule (iii) iterates all manifest stages,** not only the item's path. In the SE manifest every path that holds a change document includes the change stage.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "this commit", not `a4a7dc0`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-81d5b289 is v1.0 with status `approved`, and issue-81d5b289 is `open`, although the change is implemented and merged. The solax-modbus live check named in the change's deployment notes is not yet recorded.
- **O-03:** both session branches are still on `origin`: `claude/compassionate-thompson-awp23f` at `e76fc54` and `claude/amazing-ptolemy-ecjz46` at `a4a7dc0`. `a4a7dc0` is `origin/main` (fast-forward).
- **O-04:** a view of a session with an open review now runs `stages.scan` three times (§3.4); P1 shows the scans stay off the event loop. Report O-07 records the extra reads.
- **O-05:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-81d5b289"
  title: "Verification audit — change-81d5b289 approval workflow gaps (web GUI increment 3, change 1)"
  date: "2026-12-11"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing sessions)"

scope:
  target: "ai/webui/src/services/ (items.py, approvals.py), ai/webui/src/chat/ (reviews.py, runner.py, context.py, tools.py), ai/webui/static/chat.js, ai/governance/software-engineering/planner-profile.yaml (one line), tests/webui/test_webui_approval_gaps.py and the changed assertions of test_webui_approvals.py and test_webui_services.py; dev/design/design-7d400678-web-gui.md v1.10 against deliverable.design_text (bd313be..a4a7dc0; change-81d5b289)"
  criteria:
    - "prompt-81d5b289 (amendment 1) FR-01 to FR-10, test cases T1 to T10 and success criteria; change-81d5b289 FR-01 to FR-08"
    - "FR-10: design_text edits (a) to (g) applied exactly, in a separate first commit"
    - "D-02: rule (iii) also requires stage.approval"
    - "changed existing assertions against constraint (a) to (f) of the amended prompt"
    - "CON-08: approve check inside writer.LOCK, no approve.py run for a superseded review; CON-09; NFR-05: supersede as an appended event; NFR-06: no model call, blocking work off the event loop"
    - "concurrency: a view superseding a review while an approval completes (approved must win)"
    - "mutations M1 to M8, and M9 to M21, against the full offline suite"
    - "regressions: full suite at bd313be, acb6e7c and a4a7dc0; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "defects introduced on lines changed by bd313be..a4a7dc0"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "stages.py, approve.py and the engine; the reviewer's SHIP message (option 2b); the deliverable diff for the planner"
    - "Browser check (recorded by the report, not repeated); operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/runner.py ChatService._supersede_changed and the open_review check"
      description: "F-01: superseding on a view (and in open_review) runs outside writer.LOCK and treats an in-flight approval's status write as a content change; after a failing approval the review stays superseded with a false 'changed: <path>' reason although the document was restored"
  info:
    - location: "ai/webui/src/chat/reviews.py state; ai/webui/src/services/items.py approval_stages rule (iii); tests/webui/test_webui_approval_gaps.py"
      description: "F-02: no test for approved winning over superseded (FR-04; M10, M11 survive) or for the open-document condition of rule (iii) (FR-01; M18 survives)"

observations:
  - "O-01: report §7.0 gives its own commit as 'this commit', not a4a7dc0"
  - "O-02: change-81d5b289 v1.0 approved and issue open although merged; the solax-modbus live check is not yet recorded"
  - "O-03: branches claude/compassionate-thompson-awp23f (e76fc54) and claude/amazing-ptolemy-ecjz46 (a4a7dc0) are on origin; a4a7dc0 is origin/main"
  - "O-04: a view with an open review scans three times; off the event loop"
  - "O-05: tests not run under Python 3.11"

metrics:
  items_audited: 16
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Close change-81d5b289 with issue-81d5b289, prompt-81d5b289 (already closed), report-81d5b289 and this audit once F-01 has a disposition and the operator's solax-modbus live check is recorded: every acceptance criterion is met, the design v1.10 text matches design_text exactly, M1 to M8 are killed, no regression"
  - "F-01 (low): skip or serialize the view and open_review supersede checks while writer.LOCK is held"
  - "F-02 (info): add tests for approved winning over superseded in both event orders and for a closed proposed change of an open item"

traceability:
  design_refs:
    - "design-7d400678 v1.10 status line, §7.1, §7.4, §8.2, §8.3, §9.1"
    - "requirements-7d400678 FR-07, CON-08, CON-09, NFR-05, NFR-06"
  issue_refs:
    - "issue-81d5b289"
  related_audits:
    - { audit_ref: "audit-6e97d1c0", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0): bd313be 1251 passed, acb6e7c 1251 passed, a4a7dc0 1276 passed, 4 skipped each. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at all three. Design v1.10: design_text applied by script to the bd313be design equals 58a2576 byte for byte. M1 to M8 each killed by their target tests; of M9 to M21, eight killed, M19 and M21 equivalent, M10, M11 and M18 survive (F-02). Probes: loop gap at most 0.017 s with a 1 s stages.scan and a 1 s approve.py; a view during a successful approval appends a supersede but approved wins; a view during a failing approval leaves the review superseded although the document is restored (F-01)."

version_history:
  - version: "1.0"
    date: "2026-12-11"
    changes: ["Initial verification audit of change-81d5b289"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-81d5b289:**
  - Every acceptance criterion (FR-01 to FR-10) is met. FR-10's design text matches `deliverable.design_text` exactly.
  - Every success criterion is met:
    - T1 to T10 pass, and M1 to M8 fail their tests.
    - There is no failure beyond either baseline. The existing assertions changed only as constraints (a), (d), (e) and (f) permit. Both checkers report 0 errors.
    - `approvals.yaml` is written only by `approve.py`; no approval runs for a superseded or changed review; the planner has no path to an approval; `stages.py` and the engine are unchanged.
    - The scope is limited to `deliverable.files`, the report and the prompt move. Both sessions pushed their branches without merging (the operator merged fast-forward), and report §7.0 lists both branches, both starting commits and every hash but its own (O-01).
  - There is no regression.
  - F-01 is low: it costs the operator a new review after a failed approval and shows a false reason, and does not weaken the binding of approvals to reviewed content. F-02 is info.
- **Planner actions:**
  - Accept, or reject, D-02 as a deviation (§3.5).
  - Dispose of F-01: a remediation round (P02.11, at most one), or a record for the next change of the approval flow (commit-first, increment 3).
  - Optionally add the F-02 tests with F-01's remediation.
  - Record the operator's solax-modbus live check in change-81d5b289 and update its status (O-02).
  - Then close change-81d5b289 with issue-81d5b289, report-81d5b289 and this audit, and update the `dev/task.md` row for increment 3.
- **Operator check (solax-modbus):** the points of report §6.0 O-13, and in addition:
  - a failing approval of a proposed change (for example a refusing pre-commit hook) with the item session open: whether the card stays open after the failure, or shows `Superseded: changed: …` (F-01).
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-11 | Initial verification audit of change-81d5b289 |

---

Copyright (c) 2026 William Watson. MIT License.
