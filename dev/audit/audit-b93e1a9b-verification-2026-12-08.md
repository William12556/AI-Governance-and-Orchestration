# Verification Audit — Documents Proposals, Writer Lock and 2c Fixes (change-b93e1a9b)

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

- **Subject:** change-b93e1a9b (web GUI work item 2c2). The claims audited are issue-b93e1a9b v1.0, change-b93e1a9b v1.0, prompt-b93e1a9b (closed, with amendment 1) and report-b93e1a9b v1.1.
  - Commits: `ff9092f` (design v1.8), `756259e` (feat(webui)), `608cf68` (test(webui)), `11ca499` (report v1.0), `03b2698` (feat(webui)) and `ef4ad57` (test(webui)). The report v1.1 and the prompt move are in `1fe9f08`.
  - Range requested: `8f53f54..1fe9f08`. `8f53f54` is the planner's amendment 1 commit and the starting commit of the second implementing session (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-14 are implemented. The 16 added test functions (T1 to T14) are present and pass (§3.0).
  - **Design v1.8 (FR-14):** `ff9092f` changes only `dev/design/design-7d400678-web-gui.md`. Applying the prompt's `design_text` (a) to (d) by script to the file at `8f53f54` gives a byte-identical result (§3.2).
  - **CON-08, CON-09, NFR-05:** `approvals.yaml` is never named in a write. The planner's tool set is unchanged. Every project file write goes through `writer.apply` under `writer.LOCK`, with `write_atomic`, the linter and the undo (§3.3).
  - **Off the loop:** with the linter blocking 1 s and an accept waiting for the lock behind a direct edit, the largest event-loop gap was 0.015 s (§3.4).
  - **Mutations:** M1 to M9 were re-run against the full offline suite. Each was killed by the tests the report names. A literal variant of M3 (M3a) survives (§4.0, I-01).
  - **Suite:** `8f53f54` 1211 passed, 4 skipped; `1fe9f08` 1227 passed, 4 skipped. Both checkers report 0 errors at both commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files` and the prompt move. The changed existing assertions are those constraints (a) and (d) permit (§5.2).
  - **Browser check:** 16 steps in headless Chromium, the visual ones in light and dark. All pass. Layout matrix: 140 of 144 cells hold with no tolerance; 4 overrun by at most 0.41 px in a details area 1 px high (§3.5, O-04).
  - **Findings:** one low finding, F-01. FR-05 moved decision lines into operator messages. When the context limit makes `build` summarise an operator message that carries decision lines, those lines are lost. The baseline kept them as summary lines. Design §8.2 states that decisions are never dropped (§6.4).
  - **audit-22173e83 F-01** is remediated by FR-01: T1 reproduces its P2 sequence and passes, and M1 fails it.
- **Recommendation:** no unmet acceptance criterion, no regression of the suite and no introduced defect of medium severity or higher. change-b93e1a9b can close after the operator's live check in GTach. F-01 is recorded in the task register as deferred (P02.11) (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/charming-lamport-r8kqxz` was at `1fe9f08` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - design-7d400678 §8.2 (the context assembly rule F-01 refers to);
  - audit-22173e83 (layout and F-01).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `1fe9f08` (the checkout) and in a detached worktree at `8f53f54`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Branch history:** the four commits of the first session's branch `claude/happy-tesla-jkwk0z` (`6978f07`, `6759502`, `3868942`, `e3f447c`) were compared with their cherry-picks (`ff9092f`, `756259e`, `608cf68`, `11ca499`). Each pair has the same patch, apart from blob index lines. The tree at `11ca499` differs from `origin/claude/happy-tesla-jkwk0z` only in the prompt file (amendment 1).
- **Code review:** `git diff 8f53f54 1fe9f08` was read line by line against FR-01 to FR-14, together with the call sites it depends on:
  - `writer._apply_locked`, `_revise`, `_undo`, `run_linter`, `findings_on`;
  - `proposals.validate`, `record`, `decide`, `decisions`, `active_document`, `is_closed`;
  - `SessionStore.update`, `delete`, `visible`, `rebuild_index` and `_lock` (an `RLock`);
  - `ChatService._act`, `_pending`, `_begin`, `_run` (the order of the assistant message, the tool dispatch and the tool result), `reject` and `regenerate`;
  - `context.build`, `assemble`, `summary_line`, `_paired`;
  - `docs/screen.js`, `items/screen.js` and the `app.css` rules they use.
- **Mutations:** each of M1 to M9, and the variant M3a, was applied by script to its own detached worktree at `1fe9f08`, and the full offline suite was run on each, four worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in the session scratchpad, not committed). All of them exercise lines the change altered:
  - P1: `context.build` of a history whose operator message carries a decision line, with a window small enough that the message is summarised; the same history at `8f53f54`.
  - P2: an operator edit of an op group proposal that names another group (the case only the `supersedes` argument of `record` covers), at `1fe9f08` and under M3a.
  - P3: direct edits with an empty value of a required group, a list for a mapping group, a generated root field and a generated group.
  - P4: event-loop gap of a direct edit (linter blocking 1 s) with an accept of the same issue started 0.1 s later.
- **Commits that fail on their own (report §5.0 item 3):** `tests/webui/test_webui_proposals.py` and `test_webui_screens.py` were run at `756259e` and at `03b2698`.
- **Browser check:** headless Chromium 158.0.8127.88 (Playwright 1.63.0, driven from Node; the server ran in a separate Python process).
  - The server came from `server.create_app` on `proposal_support.project`, with `StubProvider` (text replies) and the real linter.
  - The fixture added 30 filler issues, issues `e0e0e0e1` to `e0e0e0e3`, the change of `e0e0e0e2` set to `approved`, and an issue file without a YAML block.
  - Seeded pending proposals: a new issue in the project session; a `behavior` revision of `e0e0e0e1` in its item session; a `scope` revision of the approved change in the project session.
  - A middleware delayed one view response of `e0e0e0e1` by 1.5 s on request.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed. M3a is a literal reading of the prompt's M3, not an exploratory mutation.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `1fe9f08` | Result |
|---|---|---|---|
| FR-01 | One process-wide `threading.Lock` from the validation of an accept or direct edit through writes, linter and undo; the accept's second validation inside it; a second accept or edit waits | `writer.LOCK`, `apply(validate=)`, `_apply_locked`; `runner.accept` passes `validate`; `edit_direct` passes `validate`. T1 (two functions), M1. P4. No lock-order inversion: `writer.LOCK` is taken before the store's `RLock` inside `validate`, and no path holding the store lock calls the writer | Met |
| FR-02 | `GET /api/proposals?state=pending[&uuid][&path]` across sessions, newest first, pending only, with session, group, path, origin, time; off the loop | `proposals.pending_all`, `origin_of`, `group_of`; `runner.list_proposals`; `server.list_proposals` (`asyncio.to_thread`). T2, T10, M2 | Met |
| FR-03 | `POST /api/proposals/{id}/edit`: 404/409; values replace fields and groups; validated (400 with every problem); new proposal, origin operator, summary prefixed, supersedes the original; amendment 1: `format: yaml` | `runner.edit_proposal`, `_from_yaml`; `proposals.record(origin=, supersedes=)`, `edited_summary`. T3, M3. P2: an edit naming another group is accepted and the original superseded | Met (I-01) |
| FR-04 | A new-work-item accept links only a session of kind `new`; the response names the linked session | `runner.accept` (`entry.get("kind") == "new"`, `linked_session`). T4, T14, M4 | Met |
| FR-05 | No system message for decisions; lines between operator messages at the start of the next one, in order, then a blank line; the late rule; superseded not sent; the rejection line not repeated | `context.decision_prefixes`, `build.message`, `to_openai` (None for decisions). T5, T14, the two amended tests, M5. P1: lines are lost once their message is summarised | Met (F-01) |
| FR-06 | Delete, edit and regenerate supersede the pending proposals of the removed reply group with `Its reply was removed.`; decided ones unchanged | `proposals.supersede_removed`; calls in `delete`, `edit`, `regenerate`. The window starts at the first hidden event; `_run` appends the assistant message before dispatching its tool calls, so a proposal recorded by a hidden call lies inside it. T6, M6 | Met |
| FR-07 | Regenerate with another model or profile updates the entry and appends a settings event; `SETTING_KEYS` gains model; rebuild applies it | `regenerate.prepare`; `sessions.SETTING_KEYS` (model and profile); `rebuild_index` applies every settings key. T7, M7 | Met (O-05, O-06) |
| FR-08 | Documents list: 'Proposed' rows above the documents; the proposed document in the structured form, highlighted; revisions next to the current group; Accept, Edit (YAML areas, Save → FR-03), Reject with a reason; refreshed on state and after each action | `docs/screen.js` `drawRows`, `drawProposed`, `revisionPair`, `proposalTools`, `refreshProposals`, `refresh`; `app.css` `.prow`, `.card.proposed`, `.revpair`, `.yamltext`. T11. Browser check | Met |
| FR-09 | Ask planner to revise (note → item session via `openPlannerSession` and the messages route) and Edit directly (YAML area, Save → `POST /api/docs/{uuid}/{kind}`: 400 parse, 400 problems, writer under the lock, version entry, status reset, 422 undone); amendment 1: replace, generated root fields kept; no session event; closed read-only | `groupTools`; `writer.edit_direct`, `parse_value`, `replaced_root`, `_revise(note, replace)`; `proposals.validate(replace=)`; `server.edit_document` (thread). T8 (two functions), T10, T11, M8. P3. Browser check | Met |
| FR-10 | `docs.parse`; `documents._parse` calls it unchanged; no block: notice, error null, text read-only; a broken block stays an error | `docs.parse`, `NO_BLOCK`; `documents._parse`, `view` (`notice`, `text`). T9, M9. Browser check | Met |
| FR-11 | Documents ignores a view response not for the selected row; amendment 1: Work items applies a list response only for the latest request | `loadView` (`viewToken`, selected path), `refresh` (`listToken`) in both screens. T12. Browser check (delayed response) | Met |
| FR-12 | Sticky details heading; selected row centred when the details open or the selection changes; header opaque and above the rows | `.dhead` (sticky, `z-index:2`, background); `centre()` in both screens; `.tscroll table{border-collapse:separate}`, `thead th{z-index:2}`. T13. Browser check | Met |
| FR-13 | Windows down to 600 px: every part at or above the panel bottom; last row and last card scrollable fully into view | `.fill{container-type:size}`, `@container (max-height:90px)`. T13. Layout matrix §3.5 | Met (O-04) |
| FR-14 | Design v1.8 text applied exactly, in a separate first commit | `ff9092f` (§3.2) | Met |

### 3.2 Design v1.8 (FR-14)

- `ff9092f` is the first commit of the range after `8f53f54`, with the message the prompt names. It changes only `dev/design/design-7d400678-web-gui.md` (4 insertions, 3 deletions).
- A script applied edits (a) to (d) of `deliverable.design_text` to the file at `8f53f54`: each search string occurs once, (c) is appended to the end of the paragraph beginning `Message actions (v1.7, FR-03-06):`, and (d) follows the 1.7 row. The result equals the file at `ff9092f` byte for byte.
- No later commit of the range changes `dev/design/`.
- `ff9092f` has the same patch as `6978f07` on `claude/happy-tesla-jkwk0z`.

### 3.3 CON-08, CON-09, NFR-05, NFR-02, P00.14

- **CON-08:** no added line names `approvals.yaml`. T8 compares its bytes before and after a status reset.
- **CON-09:** `tools.py` is unchanged; no tool was added. The only project file writes are `writer.apply`, called from `runner.accept` and `writer.edit_direct`.
- **NFR-05:**
  - Session writes are `store.append` (proposal and decision events), `store.delete` and `store.update` (the FR-07 settings event).
  - A direct edit appends no session event (T8).
  - Project file writes are `write_atomic` in `_apply_locked` and `_undo`, under `LOCK`. T8 `test_t8_linter_error_undone` and P3 show every byte unchanged after a refused edit.
- **NFR-02:** the added code contains no log call. The one `subprocess` call is the existing linter run. Responses carry linter lines and document views; neither holds a key value.
- **P00.14:** `edit_direct` refuses a closed document (409), checked inside the lock against the current list. The screen offers no Ask planner to revise or Edit directly for a closed document, a parse error or a document without a block, and lists no revision of a closed document.
- **Front end:** no added `innerHTML`, `insertAdjacentHTML` or `style=`; all text goes through `textContent` or text nodes (T11, T13).

### 3.4 Blocking Work off the Event Loop

| Route (P4, linter blocking 1 s) | Status | Largest loop gap |
|---|---|---|
| `POST /api/docs/{uuid}/issue` (direct edit), then `POST /api/proposals/{id}/accept` of the same issue 0.1 s later | 200, 200 | 0.015 s |

- The accept waited for the edit and was written after it: the issue ends at version 1.2 with both changes.
- `list_proposals` and `edit_document` run in `asyncio.to_thread`; `edit_proposal` and `accept` run through `_act`, also in a thread.

### 3.5 Browser Check (FR-08 to FR-13)

| Step | Light | Dark |
|---|---|---|
| A proposed new issue listed as a 'Proposed' row (`new work item`, title) | pass | — |
| Opened: structured view with `.card.proposed` and the 'Proposed' heading | pass | — |
| Edit: title changed in the `fields` area, Save: the selection follows the new proposal, 'edited by the operator' | pass | — |
| Accept: `Written: ai/workspace/issues/issue-<uuid>-export-fails-on-page-three.md`; after the state event the document is a row and the Proposed row is gone | pass | — |
| `behavior` revision of `e0e0e0e1` shown as Current and Proposed side by side | pass | — |
| `scope` revision of the approved change accepted: `Status reset: change_info.status approved → proposed; the approval of this stage is stale.` | pass | — |
| Reject with an empty reason: `Give a reason.`; with a reason: the revision is gone | pass | — |
| Edit directly, valid (`source` of `e0e0e0e3`): 'Edited directly' and the new value shown | pass | — |
| Edit directly with YAML that does not parse: `value: the YAML does not parse: …` under the group | pass | — |
| Document without a YAML block: notice and text, no parse error, no Edit directly | pass | — |
| Ask planner to revise (`behavior` of `e0e0e0e2`): the chat shows `Please revise the behavior group of ai/workspace/issues/issue-e0e0e0e2-export-fails.md: State the row count.` and the planner's reply | pass | — |
| Late view response (issue view delayed 1.5 s, change selected after 0.1 s): the change stays in the details | pass | — |
| Details scrolled to the end (3509 px): `.dhead` top equals the details' top (0 px) | pass | pass |
| Row 'Filler 15' selected: row centre 178.40 px, centre of the list area below the header 178.74 px | pass | pass |
| List scrolled 200 px: hit test of every pixel row of the header box at three x positions finds no `tbody` element (93 points) | pass | pass |
| Console | one line: the 400 of the broken-YAML step | none |

- The light run consumed the seeded proposals, so the dark run repeats only the layout steps. Ask planner to revise ran in a separate light page.
- The console line is Chromium's report of the specified 400 response. It is not a script error.
- No direct edit with a linter ERROR was run in the browser: the proposal validation refuses the invalid values a GUI edit can produce. T8 `test_t8_linter_error_undone` covers the 422 and the undo; the card display of linter findings is the 2c1 path.

**Layout matrix** (change-ea3a0388 method, as report §3.3 describes it): windows 1440 × 900 and 1280 × 600 × over/under and side by side × chat 0.15, 0.45, 0.85 × list share 0.15, 0.45, 0.85 × Documents and Work items × with and without a selection (the fourth row) = 144 cells.

- Parts: every visible child of `.fill` ends at or above the panel content bottom in all 144 cells (largest overrun 0.00 px).
- Last row: fully scrollable into view in all 144 cells (smallest margin 1.98 px).
- Last details card: 4 cells fail with no tolerance, by −0.09 to −0.41 px: 1280 × 600, over/under, chat 0.85, with a selection (Documents at list share 0.15, 0.45 and 0.85; Work items at 0.15). The panel is 83 px high there and the details area 1 px high, so its scroll range is whole pixels. See O-04.

### 3.6 Test Cases

| Test | Test function | Result |
|---|---|---|
| T1 | `test_t1_lock_keeps_the_waiting_accept`, `test_t1_accept_and_direct_edit_at_once` | Present, pass |
| T2 | `test_t2_pending_listing` | Present, pass |
| T3 | `test_t3_edit_then_accept` | Present, pass |
| T4 | `test_t4_only_a_new_session_is_linked` | Present, pass |
| T5 | `test_t5_decision_lines` | Present, pass |
| T6 | `test_t6_message_actions_supersede` | Present, pass |
| T7 | `test_t7_regenerate_records_model_and_profile` | Present, pass |
| T8 | `test_t8_direct_edits`, `test_t8_linter_error_undone` | Present, pass |
| T9 | `test_t9_parse_and_view_without_block` | Present, pass |
| T10 | `test_t10_routes_refuse` | Present, pass |
| T11 | `test_t11_docs_screen_static` | Present, pass |
| T12 | `test_t12_late_responses_static` | Present, pass |
| T13 | `test_t13_layout_static` | Present, pass |
| T14 | `test_t14_rejection_request` | Present, pass |

- The 16 functions are all in the new file `tests/webui/test_webui_documents_proposals.py`. This matches 1227 − 1211.
- Each test covers its prompt scenario. T1 is the audit-22173e83 P2 sequence. T6 builds its reply groups with the event order `_run` produces.
- T5 asserts the FR-05 rule with whole histories but no history long enough to be summarised (F-01).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `1fe9f08`. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.4 |
|---|---|---|---|---|
| M1 | `apply`: `with LOCK:` → `if True:` | 2 failed, 1225 passed | T1 (both) | same |
| M2 | `pending_all`: decided and superseded proposals not skipped | 1 failed, 1226 passed | T2 | same |
| M3 | `record`: `for old in earlier:` → nothing superseded when `origin == "operator"` (the report's form) | 1 failed, 1226 passed | T3 | same |
| M3a | `record`: the `supersedes` condition → `False` (same-key supersede kept) | 1227 passed | none | not run |
| M4 | `accept`: `kind == "new"` → `kind != "item"` (the project session linked) | 1 failed, 1226 passed | T4 | same |
| M5 | `to_openai`: the 2c1 decision branch restored (system messages) | 4 failed, 1223 passed | T5, T14, `test_t10_reject_and_refusals`, `test_t11_build_after_proposal_and_decision` | same |
| M6 | `supersede_removed`: the supersede condition → `if False:` | 1 failed, 1226 passed | T6 | same |
| M7 | `regenerate`: `if changes:` → `if False:` | 1 failed, 1226 passed | T7 | same |
| M8 | `_apply_locked`: no undo when `note == DIRECT_NOTE` | 1 failed, 1226 passed | `test_t8_linter_error_undone` | same |
| M9 | `view`: `if error == docs.NO_BLOCK:` → `if False:` | 1 failed, 1226 passed | T9 | same |

- M1 to M9 are each killed by the tests the report names, with the same counts.
- M3a survives. An operator edit keeps the proposal's op, uuid and doc, so it supersedes the original through the same-key rule whenever the group is unchanged. The `supersedes` argument matters only when an edit of an op group proposal names another group. P2 shows that case: at `1fe9f08` the original is `superseded`; under M3a it stays `pending`. No test edits the group name. See I-01.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `8f53f54` (baseline) | 1211 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `1fe9f08` (after) | 1227 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.1 and §4.0.
- The four linter warnings are the baseline's.
- The 16 additional passes are the 16 added functions. The engine, `approve.py`, the checkers and `tools.py` are unchanged.
- **Commits that fail on their own (report §5.0 item 3):** at `756259e`, `test_t10_reject_and_refusals` and `test_t11_build_after_proposal_and_decision` fail; at `03b2698`, `test_b82_t9_docs_screen` fails. Each is restored by the next test commit (`608cf68`, `ef4ad57`). This is as the report states.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `ff9092f` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `756259e` feat(webui) | `ai/core/src/docs.py`, `ai/webui/src/chat/context.py`, `proposals.py`, `runner.py`, `sessions.py`, `ai/webui/src/server.py`, `ai/webui/src/services/documents.py`, `writer.py` |
| `608cf68` test(webui) | `tests/webui/test_webui_proposals.py` |
| `11ca499` docs(dev) | `dev/reports/report-b93e1a9b-webui-documents-proposals.md` (new) |
| `03b2698` feat(webui) | `ai/webui/src/chat/proposals.py`, `ai/webui/src/plugins/docs/screen.js`, `items/screen.js`, `ai/webui/src/services/writer.py`, `ai/webui/static/app.css` |
| `ef4ad57` test(webui) | `tests/webui/test_webui_documents_proposals.py` (new), `test_webui_screens.py` |
| `1fe9f08` docs(dev) | the report (v1.1); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 8f53f54 1fe9f08` touches 17 paths, all in `deliverable.files` or the prompt move. `chat.js`, `app.js` and `split.js` are unchanged, as report §2.0 states.
- **Existing assertions:**
  - Constraint (a), `test_webui_proposals.py`: `test_t10_reject_and_refusals` (one line: no system message names the proposal) and `test_t11_build_after_proposal_and_decision` (the decision waits for the next operator message; `to_openai(rejected)` is None). Both describe the FR-05 form.
  - Constraint (d), `test_webui_screens.py`: in `test_b82_t9_docs_screen`, `"api.post" not in text` becomes a check that every `api.post` targets `/api/proposals/…`, `/api/docs/<uuid>/<kind>` or the chat messages route with `openPlannerSession`, and that the matched count equals the `api.post(` count. The other assertions of the test are unchanged.
  - No other existing line in `tests/` changed. Constraints (b) and (c) were not used.
- No forbidden file was touched: the engine, `approve.py`, the checkers, governance documents, the manifest, the templates, `planner-profile.yaml`, the Dashboard plugin, Overwatch, READMEs, `dev/requirements/` and `dev/task.md`. In `ai/core/` only `docs.py` changed.
- The issue and change documents were left active, as the deliverable requires.
- **Session branch base (report §5.0 item 2):** amendment 1 names `origin/claude/happy-tesla-jkwk0z` as the base; the second session started from `main` at `8f53f54` and cherry-picked the four commits. The patches are identical and the tree at `11ca499` equals the first branch's head apart from the amended prompt (§2.0). The deviation has no effect on content.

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

- **F-01: decision lines are lost when the operator message that carries them is summarised.**
  - **Location:** `ai/webui/src/chat/context.py` `build` (the `message` prefixing and `assemble`) and `summary_line` (the decision branch removed); `to_openai` (None for decisions).
  - **Defect:**
    - FR-05 puts the decision lines at the start of the next operator message's request content. The prefix is applied to the OpenAI message only; the event's `content` is unchanged.
    - When the estimate exceeds the window limit, `assemble` replaces the oldest messages by `summary_line(event)`, which reads the event's own content (role, time, first sentence).
    - A decision line attached to a summarised operator message therefore reaches the model in no form.
    - Before the change, a decision was its own history entry, and its summary line was `system <time>: Proposal p-… accepted: <path>`.
  - **Reproduction (P1):**
    - History: user `one`; a long assistant reply; decision `p-0000aaaa accepted: a.md`; user `two. <long text>`; a long assistant reply; user `three`.
    - With a window of 1 000 000 tokens, the request holds the line at the start of `two`.
    - With a window of 1200, `build` summarises three messages and no message of the request contains `p-0000aaaa`.
    - The same history at `8f53f54` summarises four entries and keeps the line.
  - **Effect:**
    - In a session long enough to be summarised, the planner loses the record that a proposal was accepted (and where it was written) or rejected (and why). It may propose the same document or revision again.
    - The session file keeps the decision events; the Documents screen and the cards are unaffected. No key is exposed, and no document is written.
  - **Criterion affected:** none of FR-01 to FR-14 literally; FR-05 says nothing on summaries. Design-7d400678 §8.2 item 3 states that, when messages are summarised, "proposals and decisions are never dropped". The defect lies on lines this change altered.
  - **Remedy (for the planner):** carry the decision lines into the summary of a summarised operator message (for example, `summary_line` given the prefix lines, one summary line each), and add a T5 case with a window small enough to summarise.
  - **Disposition (P02.11):** low, not security-relevant.
    - It needs a session past the context limit, with decisions before the messages that are summarised.
    - Recorded in the task register as deferred; remediated when `context.py` changes for another reason, or in a release batch.
    - It does not hold the change open.

### 6.5 Info

- **I-01: the `supersedes` argument of `proposals.record` is not tested on its own (M3a survives).**
  - An operator edit that names another group in an op group proposal is superseded only through `supersedes` (P2).
  - T3 edits without changing the group, so the same-key rule supersedes the original whether `supersedes` works or not.
  - Recommended action: add a T3 case that edits the group name, when the proposal tests change next. The Documents screen's Edit cannot change the group name; the route can.

**Considered and not a finding**

- **audit-22173e83 F-01:** T1 runs its P2 sequence through the routes: A answers 422 and is undone, B waits for A's end and its revision is kept. M1 fails T1.
- **The FR-05 late rule:** a decision after the last operator message goes into it only when its time is earlier. Accepts are refused while a reply runs (`_act`), and reject appends its decision before its own operator message, so the case is rare; T5 asserts it as written. Report §6.0 records that the line can move to a later message in the next request.
- **The rejection line:** `decision_prefixes` leaves out a line the operator message already starts with. Reject's message is `Proposal <id> rejected: <reason>` with the stripped reason, the same text as `context_line`. T14 shows one occurrence.
- **Edit outside the lock:** `edit_proposal` validates outside `writer.LOCK`, but it only records a proposal; the accept validates again inside the lock.
- **FR-06 window:** `supersede_removed` covers from the first hidden event to the next visible operator message. `_run` appends the assistant message with its tool calls before dispatching them, so a proposal recorded by a hidden call follows the first hidden event.
- **Direct edit values (P3):** an empty value or a list for `behavior`, an `id` in `fields` and a `version_history` group are each refused with 400 and the problem; the file is unchanged.
- **FR-12 header:** the hit test found no row element inside the header box with the list scrolled 200 px, in light and dark. Report §5.0 item 4 and §6.0 record that the rows-through-the-header report could not be reproduced in Chromium; Safari remains for the live check.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "(the commit adding this revision)", not `1fe9f08`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-b93e1a9b is v1.0, status `proposed` ("awaits operator approval"), and issue-b93e1a9b is `open`, although the change is implemented and merged. The GTach live check named in the change's deployment notes is not yet recorded.
- **O-03:** report §7.0 names both session branches; `claude/happy-tesla-jkwk0z` (`e3f447c`) and `claude/elegant-cerf-jki2yt` (`1fe9f08` = `origin/main`, fast-forward) are still on `origin`.
- **O-04:** the FR-13 container query sets the details' bottom padding to 0, while the list keeps 2 px because its scroll range is rounded (the rule's comment). In the four cells of §3.5 the details area is 1 px high and the last card stays up to 0.41 px below its scroll box. Report §3.3 states 144 of 144 cells with a smallest card margin of 0.14 px; the difference is the selected row and sub-pixel layout. No part leaves the panel.
- **O-05:** FR-07 names `model`; `SETTING_KEYS` also gains `profile` (report §2.0). The only `update` call that passes a profile is regenerate's; `replace_profile` writes its own settings event, so no event is doubled.
- **O-06:** regenerate records the model and profile in `prepare`, before the reply runs. A reply that then fails leaves the entry naming the new model and profile.
- **O-07:** a direct edit does not pass through `_act`, so it is not refused while a reply runs in the item session; FR-09 does not require it, and the writer lock serializes the write.
- **O-08:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-b93e1a9b"
  title: "Verification audit — change-b93e1a9b Documents proposals, writer lock and 2c fixes (web GUI work item 2c2)"
  date: "2026-12-08"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/services/ (writer.py, documents.py), ai/webui/src/chat/ (proposals.py, runner.py, sessions.py, context.py), ai/webui/src/server.py, ai/core/src/docs.py, ai/webui/src/plugins/docs/screen.js, items/screen.js, ai/webui/static/app.css, tests/webui/test_webui_documents_proposals.py and the permitted assertion changes, dev/design/design-7d400678-web-gui.md v1.8 (8f53f54..1fe9f08; change-b93e1a9b)"
  criteria:
    - "prompt-b93e1a9b (amendment 1) FR-01 to FR-14, test cases T1 to T14 and success criteria"
    - "FR-14: design_text (a) to (d) applied exactly in a separate first commit"
    - "CON-08: approvals.yaml never written; CON-09: planner tools unchanged, every project write an operator action"
    - "NFR-05: session files append-only; every project write through the writer (write_atomic, linter, undo)"
    - "NFR-02 unchanged; P00.14 closed documents read-only"
    - "blocking calls off the event loop on the new routes"
    - "mutations M1 to M9 against the full offline suite"
    - "regressions: full suite at 8f53f54 and 1fe9f08; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the prompt move and the assertion changes of constraints (a) and (d)"
    - "defects introduced on lines changed by 8f53f54..1fe9f08"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Approvals (2d); git actions (increment 3); task register and audits (increment 4)"
    - "Operator live check with oMLX in GTach and in Safari; here a stub provider and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/context.py build/assemble, summary_line, to_openai"
      description: "F-01: decision lines put at the start of an operator message (FR-05) are lost when that message is summarised; the baseline kept them as summary lines; design-7d400678 §8.2 states that decisions are never dropped. Deferred to the task register"
  info:
    - location: "ai/webui/src/chat/proposals.py record (supersedes); tests/webui/test_webui_documents_proposals.py T3"
      description: "I-01: surviving mutation M3a; no test edits a proposal's group name, the only case the supersedes argument covers"

observations:
  - "O-01: report §7.0 gives its own commit as text, not 1fe9f08"
  - "O-02: change-b93e1a9b v1.0 proposed and issue open although merged; the GTach live check is not yet recorded"
  - "O-03: branches claude/happy-tesla-jkwk0z and claude/elegant-cerf-jki2yt are on origin; 1fe9f08 is origin/main"
  - "O-04: FR-13 container query sets the details' bottom padding to 0; 4 of 144 cells leave the last card up to 0.41 px below a 1 px details area"
  - "O-05: SETTING_KEYS also gains profile; no settings event is doubled"
  - "O-06: regenerate records model and profile before the reply runs"
  - "O-07: a direct edit is not refused while a reply runs in the item session"
  - "O-08: tests not run under Python 3.11"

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
  - "Close change-b93e1a9b with issue-b93e1a9b, prompt-b93e1a9b (already closed), report-b93e1a9b and this audit once the operator's GTach live check is recorded: every acceptance criterion is met, M1 to M9 are killed, no regression"
  - "Record F-01 in the task register as deferred (low): keep decision lines in the summary of a summarised operator message, with a T5 case that summarises"
  - "Record I-01 with F-01: a T3 case that edits a proposal's group name"

traceability:
  design_refs:
    - "design-7d400678 v1.8 §5.2, §7.2, §7.3, §8.2"
    - "requirements-7d400678 FR-04-02, FR-05-02 to FR-05-05, CON-08, CON-09, NFR-02, NFR-05"
  issue_refs:
    - "issue-b93e1a9b"
  related_audits:
    - { audit_ref: "audit-22173e83", relationship: "related" }
    - { audit_ref: "audit-fba779c0", relationship: "related" }
    - { audit_ref: "audit-b82c3087", relationship: "related" }
    - { audit_ref: "audit-ea3a0388", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0): 8f53f54 1211 passed, 4 skipped; 1fe9f08 1227 passed, 4 skipped. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at both. Design v1.8 byte-identical to design_text applied by script. M1 to M9 each killed by the tests the report names; M3a survives (I-01). Probes: decision lines lost under summarisation (F-01); loop gap 0.015 s with a 1 s linter and an accept waiting for the lock; invalid direct edits refused with the file unchanged. Browser check (Chromium 158, Playwright 1.63.0, light and dark): 16 steps pass; layout matrix 140 of 144 cells hold with no tolerance, 4 off by at most 0.41 px in a 1 px details area."

version_history:
  - version: "1.0"
    date: "2026-12-08"
    changes: ["Initial verification audit of change-b93e1a9b"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-b93e1a9b:**
  - Every acceptance criterion (FR-01 to FR-14) is met.
  - Every success criterion is met, with the sub-pixel qualification of O-04 on the layout matrix:
    - T1 to T14 pass, and M1 to M9 fail their tests.
    - There is no failure beyond the baseline. Only the assertions of constraints (a) and (d) changed. Both checkers report 0 errors.
    - No project file is written outside an accept or a direct edit, and `approvals.yaml` is never written.
    - The scope is limited to `deliverable.files` and the prompt move. Both branches were pushed without merging (the operator merged fast-forward).
  - There is no regression of the suite. F-01 is a behaviour lost on altered lines, low.
  - The findings are F-01 (low) and I-01 (info). Under the change stop condition they do not hold the change open.
- **Planner actions:**
  - Record F-01 in the task register as deferred (low), with I-01.
  - Record the operator's GTach live check in change-b93e1a9b and update its status and the issue's (O-02).
  - Then close change-b93e1a9b with issue-b93e1a9b, report-b93e1a9b and this audit.
  - Update the `dev/task.md` row `7d400678`: 2c done (2c1 and 2c2); 2d approvals next.
- **Operator check (GTach):** the points of report §6.0, in particular:
  - a planner proposal in Documents: Proposed row, Edit, Accept;
  - a revision with a status reset on an approved document; Reject with a reason;
  - Ask planner to revise; Edit directly with a key removed, a linter ERROR and a valid save; a closed document read-only;
  - in Safari, the table header while rows scroll under it, and container query support;
  - a short window with the chat divider high;
  - that the project session is no longer linked on an accept, and that decision lines start the next operator message.
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-08 | Initial verification audit of change-b93e1a9b |

---

Copyright (c) 2026 William Watson. MIT License.
