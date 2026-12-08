# Implementation Report: Documents Proposals, Writer Lock and 2c Fixes (prompt-b93e1a9b)

Created: 2026 December 7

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

prompt-b93e1a9b (change-b93e1a9b, issue-b93e1a9b; web GUI work item 2c2) is **implemented** under amendment 1. FR-01 to FR-14 are met. T1 to T14 pass. The full suite has no failure beyond the baseline, and both checkers report 0 errors on `dev/`. The prompt is moved to `dev/prompt/closed/`; the issue and change documents stay active.

Work was done in two sessions:

- The first session (report v1.0) implemented FR-01 to FR-07, the server side of FR-09, FR-10 and FR-14. It then stopped on `test_b82_t9_docs_screen` (§5.0 item 1).
- The second session (this revision) started from `main`, cherry-picked the first session's four commits, and completed the work as amendment 1 states:
  - FR-09 amendment: a direct edit replaces the group. For `fields`, the generated root fields are kept.
  - FR-08 and the front end of FR-09 in the Documents screen.
  - FR-11 to FR-13 in both list screens and `app.css`.
  - T1 to T14, the browser smoke, the layout matrix, and mutations M1 to M9.

Requirements and where they are met:

- **FR-01:** `writer.LOCK`. The second validation of an accept, and the validation of a direct edit, run inside the lock. A second accept or edit waits for the lock and is never refused for it (T1).
- **FR-02:** `GET /api/proposals?state=pending[&uuid=][&path=]` (`proposals.pending_all`). Within one session, proposals recorded in the same second are listed newest first (T2).
- **FR-03:** `POST /api/proposals/{id}/edit`, with objects or with `format: yaml` (T3).
- **FR-04:** only a session of kind `new` is linked. The accept response gives `linked_session` (T4, T14).
- **FR-05:** decision lines go at the start of the next operator message, never in a system message (T5, T14).
- **FR-06:** delete, edit and regenerate supersede the pending proposals of the reply group they remove (T6).
- **FR-07:** regenerate records the model and profile in the entry and in a `settings` event (T7).
- **FR-08:** the Documents screen shows:
  - 'Proposed' rows, and the structured view of a proposed document.
  - Each revision next to the current group.
  - Accept, Edit (YAML text areas) and Reject with a reason, for each proposal.
- **FR-09:** Ask planner to revise and Edit directly, on each group and on `fields` of an open document. Closed documents stay read-only. A direct edit replaces the group (T8).
- **FR-10:** `docs.parse`. A document without a YAML block is shown as text with its notice (T9).
- **FR-11:**
  - Documents: a view response is applied only when it belongs to the selected row and the latest view request.
  - Both screens: a list response is applied only when it belongs to the latest list request (T12).
- **FR-12:**
  - A sticky details heading (`.dhead`).
  - The selected row is centred in the list when the details open or the selection changes.
  - Table borders are separate, so the header's bottom border moves with the sticky header (T13).
- **FR-13:** a fill screen under 90 px high reduces its fixed margins and paddings (container query). The layout matrix holds in all 144 cells (§3.3).
- **FR-14:** design-7d400678 v1.8 (commit `ff9092f`).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | FR-14: design_text (a) to (d), applied exactly (first session) |
| `ai/core/src/docs.py` | FR-10: `parse(text)`, `NO_BLOCK` (first session) |
| `ai/webui/src/services/documents.py` | FR-10: `_parse` calls `docs.parse`; the view gains `notice` and `text`; `NO_BLOCK_NOTICE` (first session) |
| `ai/webui/src/services/writer.py` | FR-01: `LOCK`; `apply(..., validate=, note=)`; `_apply_locked`. FR-09: `EditError`, `parse_value`, `edit_direct`, `DIRECT_NOTE`; `_revise` takes the version note (first session). Amendment 1: `apply`, `_apply_locked` and `_revise` take `replace`; `replaced_root`; `edit_direct` replaces the group |
| `ai/webui/src/chat/proposals.py` | FR-02: `pending_all`, `origin_of`, `group_of`. FR-03: `record(origin=, supersedes=)`, `edited_summary`. FR-06: `supersede_removed`, `REMOVED_REASON` (first session). Amendment 1: `validate(..., replace=)` checks the enum rules on the replaced value; `pending_all` orders proposals of the same second within a session newest first |
| `ai/webui/src/chat/runner.py` | FR-01, FR-02, FR-03 (`edit_proposal`, `_from_yaml`), FR-04, FR-06, FR-07 (first session) |
| `ai/webui/src/chat/sessions.py` | FR-07: `SETTING_KEYS` gains `model` and `profile` (first session) |
| `ai/webui/src/chat/context.py` | FR-05: `decision_prefixes`; `to_openai` returns None for decisions; `build` prefixes operator messages (first session) |
| `ai/webui/src/server.py` | Routes `GET /api/proposals`, `POST /api/proposals/{id}/edit`, `POST /api/docs/{uuid:[0-9a-f]{8}}/{kind}`; `EditError` in `guarded` (first session) |
| `ai/webui/src/plugins/docs/screen.js` | FR-08 to FR-12: Proposed rows; the proposed document view; revisions next to the current group; Accept, Edit, Reject; Ask planner to revise; Edit directly; the no-block text view; view and list request tokens; the sticky heading; row centring; a YAML text writer for the edit areas |
| `ai/webui/src/plugins/items/screen.js` | FR-11: list request token. FR-12: sticky heading class, row centring |
| `ai/webui/static/app.css` | FR-08: proposed rows, cards and revision pairs; YAML text areas. FR-12: `.dhead`; `.tscroll table{border-collapse:separate;border-spacing:0}`; header `z-index:2`. FR-13: `.fill{container-type:size}` and `@container (max-height:90px)` |
| `tests/webui/test_webui_proposals.py` | Existing assertions changed under constraint (a) (first session), listed below |
| `tests/webui/test_webui_screens.py` | One existing assertion changed under constraint (d), listed below |
| `tests/webui/test_webui_documents_proposals.py` | New: T1 to T14 (16 test functions) |
| `dev/reports/report-b93e1a9b-webui-documents-proposals.md` | This report (v1.0, then v1.1) |
| `dev/prompt/closed/prompt-b93e1a9b-webui-documents-proposals.md` | Moved from `dev/prompt/` (git mv; content unchanged) |

`chat.js`, `app.js` and `split.js` were not changed: the Documents screen uses `api.post`, `api.get` and `api.openPlannerSession` as they are.

Changed existing assertions:

- **Constraint (a)** (the decision on a proposal was sent as a system message; first session):
  - `test_t10_reject_and_refusals`:
    - Before: `{"role": "system", "content": "Proposal <pid> rejected: Use severity high."} in sent`.
    - After: no system message names the proposal.
    - `sent[-1] == {"role": "user", ...}` is unchanged.
  - `test_t11_build_after_proposal_and_decision`:
    - `roles[-5:] == [..., "system"]` and the assertion on the system message's content become `roles[-4:] == ["user", "assistant", "tool", "assistant"]`, with no decision line in the request.
    - The test then appends an operator message and asserts that the decision line starts it.
    - The tool-call indices shift by one.
    - `context.to_openai(rejected)` now returns None.
- **Constraint (d)** (amendment 1; this session):
  - `test_b82_t9_docs_screen`: `assert "api.post" not in text` becomes a check of every `` api.post(`...` `` of `docs/screen.js`. Each call must target:
    - `/api/proposals/${encodeURIComponent(p.id)}/…`;
    - `/api/docs/${encodeURIComponent(uuid)}/${encodeURIComponent(doc.kind)}`;
    - or `/api/chat/sessions/${encodeURIComponent(session.id)}/messages`, with `const session = await api.openPlannerSession(` present.
  - The number of matched calls must equal the number of `api.post(` occurrences.
  - Reason: FR-08 and FR-09 require the screen to post.
  - The other assertions of the test are unchanged: render, the `/api/docs/` reads, `params.path`, the state refresh, and the labels.

No other existing assertion was changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

Command: `python3 -m pytest tests/engine tests/webui tests/core -q` (Python 3.13.18, Linux).

| Run | Commit | Result |
|---|---|---|
| Baseline (first session) | `6142c7e` | 1211 passed, 4 skipped |
| Baseline (this session, base branch head as cherry-picked) | `11ca499` | 1211 passed, 4 skipped |
| Final | `ef4ad57` | 1227 passed, 4 skipped |

The 16 new test functions in `test_webui_documents_proposals.py` all pass:

| Test | Scenario | Result |
|---|---|---|
| T1 `test_t1_lock_keeps_the_waiting_accept` | audit-22173e83 P2. Accept A's linter returns an ERROR after 1 s; accept B of the same issue starts 0.3 s later in another session | A 422 and undone; B 200; B's revision kept; B started after A ended |
| T1 `test_t1_accept_and_direct_edit_at_once` | An accept and a direct edit of one issue at once (linter 0.4 s each) | Both 200, one after the other; both changes and both version entries in the file |
| T2 `test_t2_pending_listing` | Pending proposals in three sessions, one superseded, one rejected; filters | Only pending, newest first, with session, group and path; uuid and path filters; 400 for a bad uuid and for state other than pending |
| T3 `test_t3_edit_then_accept` | Edit with objects, then with YAML text; an invalid edit; a broken YAML part; a second edit of the superseded original; accept | origin operator, summary prefixed, original superseded; 400 listing both problems; 400 `groups.behavior`; 409; written with the edited values |
| T4 `test_t4_only_a_new_session_is_linked` | New-work-item accepts from the project session, an item session and a new session | Only the new session linked (`linked_session`); `open_item` creates `item-<uuid>` for the other two |
| T5 `test_t5_decision_lines` | Decisions before, between and after operator messages; superseded; a rejection | No system decision line; lines at the start of the next operator message in order; a later decision waits; the rejection line not repeated |
| T6 `test_t6_message_actions_supersede` | Delete, edit and regenerate of reply groups, each holding a pending and an accepted proposal | Pending superseded with `Its reply was removed.`; accepted unchanged |
| T7 `test_t7_regenerate_records_model_and_profile` | Regenerate with another model and profile; `index.json` deleted | Entry, settings event and rebuilt entry name the new model and profile |
| T8 `test_t8_direct_edits` | Valid edit; key removed; `fields` edit; YAML that does not parse; unknown group; unknown key; closed document; approved change | Written with version entry; keys removed; generated fields kept; 400; 400; 400; 409; status reset; approvals.yaml unchanged; no session event |
| T8 `test_t8_linter_error_undone` | Linter ERROR on a direct edit | 422 with findings; every byte unchanged |
| T9 `test_t9_parse_and_view_without_block` | `docs.parse` on valid, missing, broken and non-mapping blocks; views | Same results as `documents._parse`; notice, error null and text for a missing block; a broken block stays an error |
| T10 `test_t10_routes_refuse` | Posts without the token; bad bodies; a list request without the cookie | 403; 400 with field (fields, format, path, group, value); 404 for an unknown kind or another uuid; 401 |
| T11 `test_t11_docs_screen_static` | `docs/screen.js` | Labels and routes present; five posts, all to permitted routes; no inline style or script, no HTML strings |
| T12 `test_t12_late_responses_static` | `docs/screen.js`, `items/screen.js` | View token and selected-path check; list token applied before the list data |
| T13 `test_t13_layout_static` | `app.css` and both screens | Sticky `.dhead`; separate borders; header above rows; row centring; FR-13 container query rules |
| T14 `test_t14_rejection_request` | The rejection reply's request | No system decision line; the rejection line appears once, as the last operator message |

The first session's uncommitted backend smoke is described in report v1.0. The routes it exercised are now covered by T2, T3, T8 and T10.

### 3.2 Browser smoke

The smoke used headless Chromium (Playwright) and was not committed. The fixture project was `proposal_support.project` with the real linter and the stub planner of `chat_support` (`StubProvider`, text replies). It had:

- 30 filler issues, so the list scrolls.
- Seeded pending proposals: a new issue in the project session; a revision of issue `e0e0e0e1` behavior in its item session; a revision of the approved change `e0e0e0e2` scope.
- Change `e0e0e0e3`, whose `iteration` was set to 2 on disk, so any write of it gives a linter ERROR (§6.0).
- A document without a YAML block.
- A route that delays one view response by 1.5 s.

Window 1440 × 900. Each step passed:

| Step | Result |
|---|---|
| Proposed new document listed as a 'Proposed' row and opened | Structured view with the proposed fields and groups, highlighted |
| Edited: title changed in the `fields` text area, Save | New proposal 'edited by the operator'; the selection follows it |
| Accepted | 'Written: ai/workspace/issues/issue-<uuid>-export-fails-on-page-two.md'; the row moves from Proposed to the documents |
| Revision of the approved change shown next to the current `scope` | Current and Proposed side by side |
| Revision accepted | 'Status reset: change_info.status approved → proposed; the approval of this stage is stale.' |
| Reject with a reason (issue revision) | Revision gone; the rejection goes to the proposal's item session, not the open project session |
| Ask planner to revise (`source` of issue `e0e0e0e1`) | The chat region shows the item session with 'Please revise the source group of ai/workspace/issues/issue-e0e0e0e1-….md: Name the export job.' and the planner's reply |
| Edit directly with a linter ERROR (change `e0e0e0e3` `scope`) | 'Linter: ERROR [coupling] …: iteration mismatch: own=2, coupled_docs=1' shown under the group; the document is unchanged |
| Edit directly, valid (`behavior`) | 'Edited directly: <path>'; the new content shown, and still shown after the state event's refresh |
| Document without a YAML block | 'No YAML block: shown as text.' and the text; no parse error; no Edit directly |
| Late view response (issue view delayed 1.5 s, change selected after 0.1 s) | The change stays in the details |
| Details heading while the details scroll to the end (light, dark) | `.dhead` top equals the details' top (difference 0 px) |
| Selected row centred (Documents row 15 of 40; Work items row 'Filler 15') (light, dark) | Row centre equals the centre of the list area below the header (0 px) |
| No row above or through the header (list scrolled 200 px; hit test of every pixel row from the list's top to the header's bottom at three x positions) (light, dark) | No `tbody` element hit; a 4× crop shows the header opaque with its bottom border |
| Console (light, dark) | One message: the specified 422 of the linter ERROR step |

### 3.3 Layout matrix

The matrix used the change-ea3a0388 method:

- Shell and list shares were set through `localStorage['aigo.shell']` and `localStorage['aigo.split.<key>']`, followed by a reload.
- Panel content bottom = bottom of `main` minus its bottom padding.
- FR-13 (parts): every visible child of `.fill` ends at or above the panel content bottom.
- FR-13 (scrolling): the list and the details area are scrolled to `scrollHeight`. The last row's bottom, and the last card's bottom, must be at or above the scroll area's padding-box bottom, limited by the panel content bottom. No tolerance.

Cells: windows 1440 × 900 and 1280 × 600 × layouts over/under and side by side × chat 0.15, 0.45, 0.85 × list share 0.15, 0.45, 0.85 × Documents and Work items × with and without a selection = **144 cells; 144 hold**.

- Largest part overrun: 0.00 px (parts end exactly at the content bottom when the panel is shortest).
- Smallest last-row margin: 1.98 px.
- Smallest last-card margin: 0.14 px.

Before the FR-13 rule, 6 cells failed: 1280 × 600, over/under, chat 0.85, with a selection, both screens, at every list share. The context panel there is 83 px high, and the screen's fixed margins and paddings overran it by 8.4 px (Documents) and 16.4 px (Work items) against the panel bottom. In those cells the list shrinks to 2 to 5 px, and the details area shrinks too. The rule changes nothing at or above 90 px.

In 39 cells the list is lower than its sticky header plus one row, so the last row's bottom reaches the list's visible bottom but its top stays under the header. These cells are at the smallest list share or the largest chat share; see §6.0.

### 3.4 Mutations

Each mutation was applied in its own detached worktree of `ef4ad57` and run against the full offline suite. None was committed.

| Mutation | Change | Failing tests | Suite |
|---|---|---|---|
| M1 | `writer.apply` without `LOCK` | T1 (both functions) | 2 failed, 1225 passed |
| M2 | `pending_all` lists superseded proposals | T2 | 1 failed, 1226 passed |
| M3 | `record` supersedes nothing for an operator's edit (an edit alone keeps the original pending, because the edit has the same op, uuid, doc and group key and would otherwise supersede it anyway) | T3 | 1 failed, 1226 passed |
| M4 | the project session is linked on a new-work-item accept | T4 | 1 failed, 1226 passed |
| M5 | `to_openai` sends decisions as system messages | T5, T14, and the first session's changed `test_t10_reject_and_refusals` and `test_t11_build_after_proposal_and_decision` | 4 failed, 1223 passed |
| M6 | `supersede_removed` supersedes nothing | T6 | 1 failed, 1226 passed |
| M7 | regenerate records no model or profile | T7 | 1 failed, 1226 passed |
| M8 | no undo on a linter ERROR of a direct edit | T8 `test_t8_linter_error_undone` | 1 failed, 1226 passed |
| M9 | a missing YAML block stays an error in the view | T9 | 1 failed, 1226 passed |

Each mutation fails its named test; no other test outside those listed fails.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same: three `metadata.schema_type is missing` and one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final checks were run with this report and the prompt move in place.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

1. **Stop of v1.0 and its resolution.**
   - The first session stopped on `tests/webui/test_webui_screens.py::test_b82_t9_docs_screen`. The test asserts `"api.post" not in` the Documents screen, which conflicts with FR-08 and FR-09, and no constraint permitted changing it.
   - Amendment 1 added constraint (d), which permits that change. It also set out the direct-edit replacement, the Work items list token and YAML text in proposal edits.
   - This session changed the assertion as (d) states (§2.0) and completed the work item.
2. **Session branch base.** Amendment 1 says to create the session branch from `origin/claude/happy-tesla-jkwk0z`. On the operator's instruction for this session, the branch `claude/elegant-cerf-jki2yt` was created from `main` (`8f53f54`, which includes amendment 1). The base branch's four commits were then cherry-picked in order (§7.0). The resulting tree equals the base branch head plus this session's work; the hashes differ.
3. **Commits that fail on their own.** Commits `756259e` (cherry-pick of `6759502`) and `03b2698` each fail on their own: the first fails `test_t10_reject_and_refusals` and `test_t11_build_after_proposal_and_decision`; the second fails `test_b82_t9_docs_screen`. The required commit types (`feat(webui)`, then `test(webui)`) separate the code from the permitted assertion changes. The following test commits, `608cf68` and `ef4ad57`, restore a passing suite.
4. **FR-12 header.** In this measurement, no row showed above or through the header with either border model (§6.0). The change to separate borders is kept as the rule that moves the header's bottom border with the header.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-08: a proposed new document is shown with its proposed fields and groups only. Template defaults and generated fields (id, date, version history) are filled in at accept, and the view says so. The FR-02 listing carries no template-merged form.
- FR-08: a revision shows the proposed value as given, labelled 'keys not given stay as they are', because accepting merges key by key. A revision of a group the document lacks is shown in a section of its own.
- FR-08, FR-09: the server caches the document list and views until its next state event (at most one poll interval, 1 s). After a write, the screen therefore reloads only the pending proposals at once and leaves the rest to the state event. A direct edit shows the view its response carries. An accepted new document is named 'Written: <path>' until its row appears.
- FR-08: only listed paths are fetched for a view. An `api.params.path` that is not listed now shows '<path> is not in the document list.' instead of the 404 message.
- FR-09: Ask planner to revise calls `api.openPlannerSession` a second time after the post. That is how the chat region shows the sent message and the running reply, because `chat.js` loads a session's view when it opens it. If a reply is already running in that session, the messages route answers 409 and the screen shows the error under the group.
- FR-09: the proposal validation mirrors the linter's enum and required checks, so a direct edit made in the GUI rarely reaches a linter ERROR. The smoke used a document with an existing iteration mismatch (§3.2).
- FR-09: the edit areas are filled by a small YAML writer in the screen. Plain scalars stay plain; other strings are JSON-quoted; multi-line text becomes a literal block; ISO dates stay plain, so they remain dates. Test values covering those cases round-tripped through `yaml.safe_load` unchanged (scratch check, not committed).
- FR-05: a decision recorded after the last operator message, with a time before that message, is put in that message for the current request. Once a later operator message exists, the same line moves to the later message, because it then lies between two operator messages. So the history the model sees differs between the two requests (T5 asserts the rule as written).
- FR-02: stored event times have whole seconds. Within one session, a later proposal of the same second is now listed first. Across sessions, the order of proposals with equal times is not defined.
- FR-12: the hit test found no row element inside the header box, with separate or collapsed borders. With collapsed borders the header cell is 0.5 px shorter and its bottom border lies outside its box. The original report of rows showing through could not be reproduced in Chromium here; check it in Safari.
- FR-13: the rule needs CSS container queries (Safari 16, Chrome 105, Firefox 110 or later). In a context panel lower than the list header plus one row (39 of 144 cells: small list share or large chat share), no row can be fully visible; the last row's bottom edge still reaches the list's visible bottom.
- Operator live check in GTach:
  - A planner proposal in Documents: Proposed row, Edit, Accept.
  - A revision with a status reset on an approved document.
  - Reject with a reason (the reply in the proposal's session).
  - Ask planner to revise.
  - Edit directly: a key removed, a linter ERROR, a valid save.
  - A closed document (read-only).
  - In Safari: the table header while rows scroll under it.
  - In a short window with the chat divider high, the screen staying inside the panel.
  - That the project session is no longer linked on an accept, and that decision lines start the next operator message.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branches and Commits

First session: branch `claude/happy-tesla-jkwk0z`, starting commit `6142c7e` (main at its start).

| Commit | Message |
|---|---|
| `6978f07` | docs(dev): design-7d400678 v1.8 (proposal decisions) |
| `6759502` | feat(webui): writer lock, proposal listing and edit, direct edits, decision lines (change-b93e1a9b) |
| `3868942` | test(webui): decision lines in the next operator message (change-b93e1a9b FR-05) |
| `e3f447c` | docs(dev): report for prompt-b93e1a9b (stopped at a test conflict) |

Second session: branch `claude/elegant-cerf-jki2yt`, starting commit `8f53f54` (main, with amendment 1). It contains the first session's commits, cherry-picked in order, and this session's commits:

| Commit | Message |
|---|---|
| `ff9092f` | docs(dev): design-7d400678 v1.8 (proposal decisions) (cherry-pick of `6978f07`) |
| `756259e` | feat(webui): writer lock, proposal listing and edit, direct edits, decision lines (change-b93e1a9b) (cherry-pick of `6759502`) |
| `608cf68` | test(webui): decision lines in the next operator message (change-b93e1a9b FR-05) (cherry-pick of `3868942`) |
| `11ca499` | docs(dev): report for prompt-b93e1a9b (stopped at a test conflict) (cherry-pick of `e3f447c`) |
| `03b2698` | feat(webui): Documents proposals and direct edits; list fixes (change-b93e1a9b) |
| `ef4ad57` | test(webui): Documents proposals, writer lock and 2c fixes T1 to T14 (change-b93e1a9b) |
| (the commit adding this revision) | docs(dev): report v1.1 for prompt-b93e1a9b; close the prompt |

Both branches are pushed and not merged. No pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report (implementation stopped under the prompt's stop condition) |
| 1.1 | 2026-12-08 | Amendment 1: implementation completed (FR-08, FR-09 front end and replacement, FR-11 to FR-13, T1 to T14, smoke, layout matrix, M1 to M9); prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
