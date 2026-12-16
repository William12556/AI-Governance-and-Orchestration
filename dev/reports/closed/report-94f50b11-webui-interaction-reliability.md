# Implementation Report: Web GUI Interaction Reliability (prompt-94f50b11)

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

prompt-94f50b11 (change-94f50b11, issue-94f50b11; web GUI increment 3, change 2) is implemented: FR-01 to FR-10.

- Design v1.11 text applied exactly, in a separate first commit (FR-10).
- `static/busy.js` exports `runBusy`, `interacting` and `afterInteraction`. Every listed action button runs through `runBusy`: it is disabled, `aria-busy` and labelled with '…' at once, and a second click is ignored (FR-01).
- The chat view and the Documents, Work items and Dashboard screens compare the fetched data as JSON text with the data last drawn and skip an equal redraw. While a pointer is pressed or an action runs, the redraw waits for `afterInteraction` (FR-02).
- `GET /api/proposals` entries carry `running`. The Documents screen shows the running notice instead of Accept, Edit and Reject (FR-03).
- Waiting entries carry `review` or `proposal` ids. `api.openPlannerSession(uuid, focus)` centres the card. A card action keeps its card in view. The chat scrolls to its end only after a send, on a session's first render without focus, or when it was already at its end (FR-04).
- A state event naming `chat` reloads the open session, debounced 300 ms (FR-05).
- `EventHub` areas accept a list of paths. The `git` area watches `HEAD`, `index`, `packed-refs` and `refs/` of the repository's git dir and is in `GENERATION_AREAS` (FR-06).
- A model picker change is saved through the settings route, which validates it against the model list. An unusable session model stays selected, marked unavailable, with Send disabled and a notice (FR-07).
- `/api/` responses carry `Cache-Control: no-store`; the event stream keeps `no-cache`. `GET /api/chat/models?refresh=1` invalidates the providers. The composer has 'Refresh models' (FR-08).
- Save of Edit directly and of the proposal Edit closes its editor only on success; a drafts map keeps the text (FR-09).

Results: T1 to T10 pass (12 test functions). The full suite has no failure (baseline 1276 passed, 4 skipped; final 1288 passed, 4 skipped). Mutations M1 to M8 each fail their test. All nine browser smoke steps pass. Both checkers report 0 errors on `dev/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | Design text (a) to (f) of the prompt, verbatim (FR-10) |
| `ai/webui/static/busy.js` | New: `runBusy`, `interacting`, `afterInteraction`, pointer tracking (FR-01, FR-02) |
| `ai/webui/static/chat.js` | `busyButton` and `runBusy` on Send, Approve, Accept, Send rejection, Edit, Delete, Regenerate and Refresh models; `requestDraw` with `drawKey`; focus, keep-in-view and conditional `scrollEnd`; `chat` area reload; picker change saved, `markUnavailable`, `syncSend`; Refresh models (FR-01, FR-02, FR-04, FR-05, FR-07, FR-08) |
| `ai/webui/static/app.js` | `openPlannerSession(uuid, focus)` (FR-04) |
| `ai/webui/src/plugins/docs/screen.js` | `runBusy` on Accept, both Saves, Send rejection and Send to planner; `redraw` with `drawKey`; running notice; `{proposal}` param; drafts map, `draftArea`, `closeEditor` (FR-01 to FR-04, FR-09) |
| `ai/webui/src/plugins/items/screen.js` | `runBusy` on Review and approve and Planner session; focus `{review}` after Review and approve; `redraw` (FR-01, FR-02, FR-04) |
| `ai/webui/src/plugins/dashboard/screen.js` | Review entries through `runBusy` with focus `{review}`; proposal entries without path open Documents with `{proposal}`; `redraw` (FR-01, FR-02, FR-04) |
| `ai/webui/src/events.py` | `Area` = Path or list of Paths; `_scan_area` scans each path; `git` in `GENERATION_AREAS` (FR-06) |
| `ai/webui/src/server.py` | `git_area()` (`git rev-parse --absolute-git-dir`, once in `create_app`); `git` area when inside git; `refresh=1` on the models route; route docstring (FR-03, FR-06, FR-07, FR-08) |
| `ai/webui/src/security.py` | `Cache-Control: no-store` for `/api/` except `/api/events` (FR-08) |
| `ai/webui/src/services/status.py` | `review` and `proposal` ids on waiting entries (FR-04) |
| `ai/webui/src/chat/runner.py` | `list_proposals` adds `running`; `settings` accepts and validates `model`; `models(refresh)` (FR-03, FR-07, FR-08) |
| `tests/webui/test_webui_interaction.py` | New: T1 to T10 |
| `tests/webui/test_webui_approvals.py` | Changed assertions, below |
| `tests/webui/test_webui_documents_proposals.py` | Changed assertion, below |
| `tests/webui/test_webui_screens.py` | Changed assertion, below |
| `dev/reports/report-94f50b11-webui-interaction-reliability.md` | This report |
| `dev/prompt/prompt-94f50b11-webui-interaction-reliability.md` | Moved to `dev/prompt/closed/` |

`ai/webui/static/app.css` and `ai/webui/src/chat/binding.py` are unchanged; neither FR needed them.

Changed existing assertions (line numbers after the change):

| File:line | Test | Change | Reason |
|---|---|---|---|
| `tests/webui/test_webui_approvals.py:540` | `test_t10_dashboard_entries` | review entry dict gains `"review": rid` | FR-04 key |
| `tests/webui/test_webui_approvals.py:542` | `test_t10_dashboard_entries` | change proposal entry dict gains `"proposal": pids[1]` | FR-04 key; `pids` (lines 526, 531) holds the ids `proposals.record` returns |
| `tests/webui/test_webui_approvals.py:544` | `test_t10_dashboard_entries` | new-item proposal entry dict gains `"proposal": pids[0]` | FR-04 key |
| `tests/webui/test_webui_approvals.py:559` | `test_t10_cached_dashboard_reads_sessions` | review entry dict gains `"review": rid_a` | FR-04 key; `rid_a` (line 556) is `_review`'s return value |
| `tests/webui/test_webui_documents_proposals.py:208` | `test_t2_pending_listing` | key set gains `running` | FR-03 key |
| `tests/webui/test_webui_approvals.py:613` | `test_t12_static_checks` | `"approve.disabled = true;"` → `"const approve = busyButton('Approve',"` | FR-01: Approve is disabled through `runBusy`; intent (Approve disabled while it runs) kept |
| `tests/webui/test_webui_approvals.py:622` | `test_t12_static_checks` | `api.openPlannerSession(entry.uuid)` → `api.openPlannerSession(entry.uuid, { review: entry.review })` | FR-04 focus |
| `tests/webui/test_webui_approvals.py:623` | `test_t12_static_checks` | proposal entry without path → `{ proposal: entry.proposal }` | FR-04 |
| `tests/webui/test_webui_screens.py:287` | `test_b6e_t11_planner_session_control` | regex `openPlannerSession(uuid) … chat.openItem(uuid)` → `openPlannerSession(uuid, focus) … chat.openItem(uuid, focus)` | FR-04 |

No other existing assertion changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (starting commit, before any edit): `python3 -m pytest tests/engine tests/webui tests/core -q`: 1276 passed, 4 skipped. `linter.py dev`: 0 errors, 4 warnings. `protocol_checker.py dev`: 0 errors, 0 warnings.

**Final:** 1288 passed, 4 skipped; no failure. Linter 0 errors, 4 warnings (the same four as the baseline); protocol checker 0 errors, 0 warnings.

**T1 to T10** (`tests/webui/test_webui_interaction.py`), all pass:

| Test | Function(s) | Result |
|---|---|---|
| T1 (FR-03) | `test_t1_proposals_running` | running true for the held session's proposal and false for another session's; both false after the reply |
| T2 (FR-04) | `test_t2_waiting_entry_ids` | review entry carries the r-id, proposal entry the p-id; other keys unchanged |
| T3 (FR-06) | `test_t3_git_area_events` | an outside commit and an `approve.py` subprocess each give a state event naming only `git` and one generation step; cached work items show the approval |
| T4 (FR-06) | `test_t4_git_area_paths` | no `git` area outside git; a project in a repository subfolder watches the repository's git dir |
| T5 (FR-07 (a)) | `test_t5_settings_model` | 200 and a settings event for a listed usable model, kept on reload; 400 for an unknown model, a model of an unusable provider and a non-string; no event for the 400s |
| T6 (FR-08) | `test_t6_cache_control`, `test_t6_models_refresh` | `no-store` on `/api/` responses (200, 201, 404, 401), none on a static file, `no-cache` on the event stream; refresh calls `invalidate` and builds the remembered failed provider again |
| T7 | `test_t7_busy_js`, `test_t7_chat_js` | static checks as listed in the prompt |
| T8 | `test_t8_docs_js` | static checks as listed in the prompt |
| T9 | `test_t9_items_dashboard_app` | static checks as listed in the prompt |
| T10 (FR-04) | `test_t10_waiting_without_sessions` | waiting list equals the cached part's list; no entry has a `review` or `proposal` key |

**Browser smoke** (headless Chromium, 1440x900, not committed). The harness built the git fixture of `tests/webui` with a stub planner. It added two open reviews (items f0f0f0f1 and aaaaaaa1, between 30 filler messages each) and two proposals in the project session. A control port held replies, added proposals, committed and broke the provider.

| Step | Result | Record |
|---|---|---|
| 1 double click Approve | Pass | one `POST /api/approvals`; the first label change was 'Approve…'; card approved |
| 2 state event between pointerdown and pointerup on Accept | Pass | a new proposal and its state event arrived during the press; the button stayed connected; release sent `POST …/accept`; the deferred redraw then showed the new proposal |
| 3 Dashboard focus | Pass | 'Review open' centred the review card (card centre 633 px, list centre 632 px); 'Proposal pending: issue of new work item' selected the row `proposal:<p-id>` in Documents |
| 4 Approve keeps its card in view | Pass | list scrolled up 60 px before Approve; after it the card was visible, scrollTop 2598 → 2644 (nearest), not at the end |
| 5 Documents decision updates the open chat card | Pass | accepting the revision in Documents turned the chat card to accepted without a page reload |
| 6 outside commit updates the Git tile | Pass | '6 changed' → '0 changed' in 1092 ms |
| 7 model choice | Pass | after reload the picker kept `local/other-model`; after the provider was made unusable and Refresh models, it showed 'other-model (unavailable: smoke: provider made unusable)', Send disabled, the notice shown, no other model selected |
| 8 Edit directly with invalid YAML | Pass | the editor stayed open with 'title: [unclosed' and the error 'value: the YAML does not parse: …' below it |
| 9 reply running | Pass | Documents showed the running notice and no Accept; Accept returned when the reply ended |

Console: one line, `Failed to load resource: the server responded with a status of 400 (Bad Request)`, the specified 400 of step 8.

**Mutations** (each in its own worktree, full offline suite, not committed):

| Mutation | Failed tests |
|---|---|
| M1 running always false | T1 (`test_t1_proposals_running`) |
| M2 review id dropped from the waiting entry | T2; also `test_t10_dashboard_entries` and `test_t10_cached_dashboard_reads_sessions` |
| M3 no git area | T3, T4 |
| M4 `git` not in `GENERATION_AREAS` | T3 |
| M5 settings route ignores model | T5 |
| M6 model validation removed | T5 |
| M7 no Cache-Control | T6 (both functions) |
| M8 refresh without invalidate | T6 (`test_t6_models_refresh`) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Result |
|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings (unchanged: missing `metadata.schema_type` in three designs, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |
| Files outside `deliverable.files` | None; `git diff` against the starting commit touches only listed files and the prompt move |
| Security (design §6.0) | No new route; the models route only reads `refresh`; the settings route validates every key and accepts only a usable listed model; no browser value reaches a command |
| NFR-05 | The model choice is a settings event appended by `SessionStore.update`; no session file is rewritten |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None from the specification. No stop condition was met. Interpretations are recorded in §6.0.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-07 (a): the picker change runs through `runBusy(send, …)`; Send reads 'Send…' and is disabled only while the settings request runs.
- FR-07 (b): with no session model and no planner binding, the picker selects no option rather than the first.
- FR-07 (a): the unknown-key and empty-body messages of the settings route now name `model`; no assertion checks their text.
- FR-02: `afterInteraction` runs its queue in a later task, after the click that follows the pointer release; smoke step 2 depends on this.
- FR-02: a card action's own view update is drawn when the action ends, because `runBusy` counts as interacting.
- FR-04: streaming deltas follow the same at-the-end rule as `renderView`.
- FR-02: the Documents screen draws its rows after the selected view is loaded, not before.
- FR-06: `git rev-parse` runs in `create_app`, which `main` calls before the event loop starts (timeout 10 s).
- FR-06: in a linked worktree, `refs/` and `packed-refs` live in the common git dir, which the area does not watch.
- T4 sets `GIT_CEILING_DIRECTORIES` so that a temporary folder inside an enclosing repository is not taken as inside git.
- FR-08: `Cache-Control: no-store` also applies to the plugin routes under `/api/<id>/`.
- The smoke ran in Chromium only. Safari display of a selected option inside a disabled optgroup was not checked.
- Live check in solax-modbus: double click Approve and Accept, and click during a running engine poll (M4).
- Live check in solax-modbus: Dashboard 'Review open' and 'Proposal pending' focus, and a card action in a long chat (L-04).
- Live check in solax-modbus: a commit and an `approve.py` run from the terminal update the Dashboard and Work items within about a second (L-03).
- Live check in solax-modbus: a model picker change survives a reload and another browser (L-06).
- Live check in solax-modbus: with oMLX stopped, the session model shows '(unavailable: …)' and Send is disabled; after starting oMLX, Refresh models restores it (L-06, L-10).
- Live check in solax-modbus: a decision in Documents updates the open chat card, and the running notice appears while the planner replies (L-02, L-05).
- Live check in solax-modbus: Edit directly with invalid YAML keeps the text and shows the error (L-11).
- Live check in solax-modbus: Safari shows the unavailable option selected and Send disabled.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/happy-rubin-p7vzut` (pushed; not merged, no pull request)

**Starting commit:** `4dff129a3204cd4eecaedfad17f6301027f3e61b` (origin/main `4dff129`, docs(dev): approve change-94f50b11; contains `c084619`, which adds this prompt)

| Commit | Message |
|---|---|
| `bbdbf4c` | docs(dev): design-7d400678 v1.11 (interaction reliability) |
| `65b8854` | feat(webui): git area, running proposals, model setting, no-store API responses |
| `484a5f0` | feat(webui): busy actions, stable redraws, card focus, model choice kept |
| `a032194` | test(webui): interaction reliability T1 to T10 |
| (the commit adding this report) | docs(dev): implementation report for prompt-94f50b11; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-11 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
