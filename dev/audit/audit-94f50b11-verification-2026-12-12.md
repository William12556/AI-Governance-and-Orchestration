# Verification Audit — Web GUI Interaction Reliability (change-94f50b11)

Created: 2026 December 12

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

- **Subject:** change-94f50b11 (web GUI increment 3, change 2). The claims audited are issue-94f50b11, change-94f50b11 v1.0, prompt-94f50b11 (closed) and report-94f50b11 v1.0.
  - Implementing session (branch `claude/happy-rubin-p7vzut`): `bbdbf4c` (design v1.11), `65b8854` (feat(webui), server), `484a5f0` (feat(webui), front end), `a032194` (test(webui)), `93615ed` (report v1.0 and the prompt move).
  - Range requested: `4dff129..93615ed` on `main`. `4dff129` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Design v1.11 (FR-10):** `bbdbf4c` applies edits (a) to (f) of `deliverable.design_text` byte for byte. Applying the six edits by script to the `4dff129` design gives a file identical to the `bbdbf4c` design. The design text is identical in the prompt at `4dff129` and `93615ed`, and the design is unchanged after `bbdbf4c` (§3.2).
  - FR-01 to FR-10 are implemented. The 12 added test functions (T1 to T10) are present and pass (§3.1, §3.5).
  - **Changed existing assertions:** nine assertions in three files. Each adds only a key FR-03 or FR-04 permits, or changes a static check where FR-01 or FR-04 requires it, keeping its intent. Two setup lines also change, to capture the ids the new keys carry (§5.2).
  - **Security, NFR-05:** no route was added; the models route reads only `refresh == "1"`; the settings route validates `model` with `binding.find_model` against the current model list and refuses anything else with 400; no browser value reaches a command (`git rev-parse` takes only the project root). The model choice is a settings event appended by `SessionStore.update` (§3.3).
  - **Scenarios examined (browser probes, §3.4):**
    - A picker change **while Send is busy**, or while an earlier picker save is still in flight, is dropped: no request, no message, and the picker then returns to the session's model (F-01).
    - A picker change **while a reply runs** gets 409 `a reply is running`; the error is shown and the picker returns to the session's model.
    - **Regenerate with an unavailable session model** posts that model and gets 400 `model '<key>' is not available`. Nothing is deleted and no other model is chosen.
    - **Redraw deferral:** in headless Chromium, a scrollbar drag, a right click and a click on the model select do not leave `interacting()` true. A held pointer defers the redraw, which happens on release. However, a Dashboard redraw deferred until a busy action ends draws the Dashboard over the screen the operator has since opened (F-02).
  - **Mutations:** M1 to M8 of the prompt each fail their target tests, with the failing sets the report gives. Of nine additional mutations, six are killed. M14, M15 and M17 survive. They alter front-end wiring that the static checks do not reach (§4.0, F-03).
  - **Suite:** `4dff129` 1280 passed; `93615ed` 1292 passed; no skips on macOS (the report's four Linux skips run here). Both checkers report 0 errors at both commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files`, the report and the prompt move (§5.3).
  - **Findings:**
    - F-01 (low): a model picker change is lost while Send's busy state is set.
    - F-02 (low): a deferred Dashboard redraw replaces another screen.
    - F-03 (info): three front-end wirings have no test.
- **Recommendation:** no unmet acceptance criterion and no regression. F-01 and F-02 are low and affect neither data nor security. change-94f50b11 can close after the planner's disposition of F-01 and F-02 and the operator's live check in solax-modbus (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/audit-94f50b11-verification` was created at `93615ed` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-81d5b289 (layout).
- **Environment:** macOS 27.0.1 (Apple Silicon), Python 3.11.14, aiohttp 3.11.18, openai 1.97.1, mcp 1.26.0, PyYAML 6.0.3, pytest 9.0.2. Browser probes: Chrome for Testing 159.0.8154.6, headless, driven by playwright-core 1.57.0 installed in a scratch folder.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `4dff129` and `93615ed`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
  - The suite ran outside the command sandbox, which refuses local port binding. Inside it, 92 and 95 tests failed with `PermissionError`.
- **Design check:**
  - A script parsed `deliverable.design_text` from the prompt's YAML at `4dff129`, with wrapped lines joined by single spaces.
  - It applied edits (a) to (f) to the `4dff129` design. Each replaced string occurred exactly once. Edit (d) went after the `Additions (v1.2):` paragraph, (e) before the `Message actions (v1.7, FR-03-06)` paragraph, and (f) after the 1.10 row.
  - It compared the result with the `bbdbf4c` design byte for byte. The `design_text` was compared at `4dff129` and `93615ed`.
- **Code review:** `git diff 4dff129 93615ed` was read line by line against FR-01 to FR-10 of the prompt and the normative change requirements, together with the call sites it depends on:
  - `binding.find_model`, `split_model_key`, `Providers.invalidate`, `Providers.models`;
  - `sessions.SETTING_KEYS`, `SessionStore.update`;
  - `ChatService._check_idle`, `_model`, `_begin`, `start`, `regenerate`, `reject`;
  - `security.add_security_headers` and the middleware; the event stream's own `Cache-Control`;
  - `server.create_app`, `main`, the route table;
  - `app.js` `select` and the shared `<main>` element that each screen's `api.element` points to.
- **Mutations:** each of M1 to M17 was applied by script (the replaced text occurring exactly once) to its own copy of the `93615ed` tree, and the full offline suite was run on each, six in parallel. The copies were removed afterwards (§4.0).
- **Probes** (a scratch harness, not committed): the `93615ed` server on the `tests/webui` git fixture (`build`, `proposed_change`), a stub planner whose reply can be held at a gate, 30 filler exchanges in the project session, and a control port. Playwright at 1440x900 drove the page; request and response logs, the picker, Send, the composer error, the notices and the session entry were recorded after each step.
  - P1: a picker change 0.3 s after Send, with the messages request delayed 1.5 s.
  - P2: a second picker change 0.3 s after a first, with the settings request delayed 1.5 s.
  - P3: a picker change while a reply is held.
  - P4: the session model saved, then removed from the provider's list and Refresh models; then Regenerate.
  - P5: `interacting()` after a scrollbar drag, a right click in the messages and a mouse click on the model select.
  - P6: a pointer held down while another client posts a message and its reply ends; then released.
  - P7: on the Dashboard, the Documents nav button held down for 2.5 s across a workspace change.
  - P8: on the Dashboard, Refresh models delayed 4 s; a workspace change; a click on Documents during the action.
- **Scope limits (P02.10.1):** the report's nine smoke steps were not repeated. Only Chromium was used. No code the change did not alter was probed. P7 and P8 drive the Dashboard redraw the change altered; the screen switch is existing code.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `93615ed` | Result |
|---|---|---|---|
| FR-01 | `busy.js` `runBusy(button, fn)`: return at once when `dataset.busy` is set; otherwise set busy, disabled, `aria-busy` and label + `…`, await, restore in `finally` if still connected. The listed buttons of `chat.js`, `docs/screen.js`, `items/screen.js` and `dashboard/screen.js` run through it | `runBusy`; `busyButton` in `chat.js` and `docs/screen.js`; Send (`runBusy(send, sendMessage)`), Approve, Accept, Send rejection, Edit, Delete, Regenerate, Refresh models; Documents Accept, both Saves, Send rejection, Send to planner; Review and approve, Planner session; the Dashboard review entry. T7, T8, T9. The proposal entries of the Dashboard only call `api.open` (no post, no session) | Met |
| FR-02 | `interacting()` (pointer pressed or a `runBusy` action under way); `afterInteraction(fn)` (once, when it ends); each view compares the fetched data as JSON text with the data last drawn and defers while interacting | `busy.js` (`pressed`, `actions`, a `Set` queue, flush in a later task); `chat.js` `requestDraw`/`drawKey`; `redraw` in the three screens. T7 to T9, P6. See F-02 | Met |
| FR-03 | `list_proposals` adds `running`; Documents shows the running notice instead of Accept, Edit and Reject | `runner.list_proposals` (`p["session"] in set(self.running)`); `docs/screen.js` `proposalTools` returns the notice first. T1, T8, M1, M16 | Met |
| FR-04 | `review` and `proposal` ids on waiting entries; `openPlannerSession(uuid, focus)`; the focus card centred; proposal entries without a path open Documents with `{proposal}`; a card keeps its place after an action; `scrollEnd` only at the end, after a send or on a first render without focus | `status.session_entries`; `app.js`; `chat.js` `openSession`, `renderView`, `cardOf`, `keepInView`, `atEnd`; the stream deltas follow the same rule; `dashboard/screen.js` `entryAction`; `docs/screen.js` `view.selected`. T2, T7, T9, T10, M2, M10 | Met |
| FR-05 | A `state` event naming `chat` reloads the open session, debounced 300 ms, not while `state.pending` is set | `chat.js` `on('state')` (`STATE_DEBOUNCE`). T7; P6 (the other client's message drawn) | Met |
| FR-06 | `EventHub` area: a Path or a list of Paths; area `git` with `HEAD`, `index`, `packed-refs`, `refs` of `git rev-parse --absolute-git-dir`, run once at start, none when it fails; `git` in `GENERATION_AREAS` | `events._scan_area`/`_scan_path`, `Area`, `GENERATION_AREAS`; `server.git_area` (called once in `create_app`, which `main` calls before `run_app`). T3, T4, M3, M4, M12, M13 | Met |
| FR-07 | (a) a picker change posts `{model}` to the settings route through `runBusy`; the route validates with `find_model` (400 `model: not a usable listed model`) and stores `{provider, model}` through `SessionStore.update`. (b) An unusable session model (or planner binding) stays selected as `<model> (unavailable: <reason>)`, Send disabled, the notice shown; never another option | `chat.js` `modelSel` change handler, `renderPickers` (no `options[0]`), `markUnavailable`, `syncSend`, `renderNotices`; `runner._validate_settings`, `settings`. T5, T7, M5, M6, M11; P3, P4. A change made while Send's busy state is set is dropped (F-01) | Met, see F-01 |
| FR-08 | `Cache-Control: no-store` on `/api/` responses except the event stream; `refresh=1` calls `Providers.invalidate()`; 'Refresh models' in the composer | `security.add_security_headers`; `server` models route; `runner.models(refresh)`; `chat.js` `refreshModels`. T6 (two tests), M7, M8, M9 | Met |
| FR-09 | Both Saves remove the open key only on success; drafts per key while the editor is open; an error keeps the editor open with the text and the error | `docs/screen.js` `act` returns `ok`, `closeEditor` after the successful post, `draftArea`, `drafts`; Cancel clears. T8 | Met |
| FR-10 | Design text (a) to (f) applied exactly in a separate first commit `docs(dev): design-7d400678 v1.11 (interaction reliability)` | `bbdbf4c` (first commit of the range, only the design file); scripted comparison (§3.2) | Met |

### 3.2 Design v1.11 Against `design_text`

| Edit | Location in `bbdbf4c` | Result |
|---|---|---|
| (a) | Status line: `… and 2026-12-11 (v1.10 and v1.11).` | Exact |
| (b) | §3.2 bullet `- File watching is a poll … (v1.2). An area may hold several paths; … refresh the services (v1.11).`, one line | Exact |
| (c) | §5.3 row `state`: `` … `ai/chat/`, the repository's `HEAD`, index and refs (v1.11)); carries the areas to refresh `` | Exact |
| (d) | §6.0: `Addition (v1.11): every response under /api/ …` after the `Additions (v1.2):` paragraph, separated by blank lines | Exact |
| (e) | §8.2: `Model choice (v1.11): …` before `Message actions (v1.7, FR-03-06)`, one line | Exact |
| (f) | Version History row 1.11 after row 1.10 | Exact |

- The script's result equals the `bbdbf4c` design byte for byte. `bbdbf4c` replaces three lines (a, b, c) and adds five: two paragraphs, each with its blank line, and the row. Nothing else in the design changed.
- `deliverable.design_text` is identical in the prompt at `4dff129` and `93615ed`.
- The design at `93615ed` equals the design at `bbdbf4c`.
- The commit message is the one FR-10 specifies, and `bbdbf4c` is the first commit after `4dff129`.

### 3.3 Security, NFR-05 and Other Constraints

- **Security (design §6.0):**
  - **Routes:** `git diff 4dff129 93615ed -- ai/webui/src` adds or removes no `add_get`, `add_post` or router line. Every route still passes the token, host and origin middleware. `Cache-Control` is added in the response hook, after the middleware, so refused responses carry it too (T6: 401 and 404 with `no-store`).
  - **Settings route:**
    - `_validate_settings` still refuses any key outside `custom`, `max_rounds` and `model`.
    - `settings()` refuses a non-string model, or one that `binding.find_model` does not find as a listed model of a usable provider, with 400 `model: not a usable listed model`. T5 covers an unknown model, an unusable provider and a number, and shows no settings event for any of them.
    - The check runs after `_check_idle`, so a running reply gives 409 first (P3).
  - **Commands:** `server.git_area` runs `git -C <project root> rev-parse --absolute-git-dir` with an argument list, a 10 s timeout and no browser input. The model key from the browser is compared with the model list and stored, and reaches only provider API calls, as before. `refresh` is compared with `"1"` only.
- **NFR-05:** `SessionStore.update` appends a `settings` event for a changed `model` and rewrites only `index.json`, as for `custom` and `max_rounds`. A save of the unchanged model appends nothing (P4: the save of the session's own model added no settings event).
- **Blocking work:** `git rev-parse` runs once, in `create_app`, before `web.run_app`. The settings validation awaits `Providers.models`, which `_model` already used. The poll's added list scan runs where `_scan_area` ran before.
- **Front end:** `busy.js`, `chat.js`, `app.js` and the three screens contain no `innerHTML`, `outerHTML`, `insertAdjacentHTML`, inline style or script, and no external URL. Every text is set through `textContent` or `el()`.
- **Docstrings and comments:** each added or changed function, and each changed line of code, names change-94f50b11 and its FR. 111 added lines under `ai/webui/` carry the id.

### 3.4 Scenarios Examined in the Browser

| Probe | Steps | Requests | State afterwards | Result |
|---|---|---|---|---|
| P1 | Send (messages delayed 1.5 s); 0.3 s later the picker set to `other-model` | `POST …/messages` only; **no** `POST …/settings` | During the send: picker `other-model`, Send labelled `Send…` but enabled. After it: picker back to `planner-model`, session `planner-model`, no settings event, no message | Change lost (F-01) |
| P2 | Picker to `other-model` (settings delayed 1.5 s); 0.3 s later to `planner-model` | one `POST …/settings {"model":"local/other-model"}` | Session and picker `other-model`; the second choice was neither sent nor reported | Change lost (F-01) |
| P3 | Reply held; picker to `planner-model` | `POST …/settings` → 409 `session project: a reply is running` | Composer error `Model: session project: a reply is running`. The picker shows the session's `other-model` again and Send stays disabled until the reply ends. The error is still shown after it ends (O-06) | Refused visibly |
| P4 | Session model `other-model`; the provider stops listing it; Refresh models; Regenerate | `POST …/regenerate {"model":"local/other-model", …}` → 400 `model 'local/other-model' is not available` | Option `other-model (unavailable: not listed)` selected, Send disabled, the notice shown. Composer error `Regenerate: model 'local/other-model' is not available`. The last four session events unchanged. No other model selected | As specified |
| P5 | Scrollbar drag; right click in the messages; mouse click on the model select, then Escape | — | `interacting()` false after each | No stuck state in headless Chromium |
| P6 | Pointer held down; another client posts a message and its reply ends; release after 3 s | — | While held, the view is not redrawn: message count 60 → 61 (the streamed reply, drawn outside `requestDraw`). After release the view is drawn: 62 | Deferred, then drawn |
| P7 | Dashboard; Documents nav button held 2.5 s across a workspace change; release | — | Heading `Documents`, nav `Documents` | Correct |
| P8 | Dashboard; Refresh models (4 s); workspace change; click Documents during the action | — | During the action: heading `Documents`. After it: heading **`Dashboard`**, nav **`Documents`** | Wrong screen (F-02) |

- **F-01's cause:** the change handler uses `runBusy(send, …)`. While Send's own action, or an earlier picker save, holds `send.dataset.busy`, `runBusy` returns `undefined` at once and the settings request is not made. `.then(syncSend)` then enables Send while its label still reads `Send…`. A second send is still refused by the busy guard, which P1's request log confirms. The next redraw draws the picker from the session's model, so the operator's choice disappears.
- **P3:** `_check_idle` refuses a settings change while a reply runs, as before the change. The refusal is reported and nothing is replaced silently.
- **P4:** FR-07 (b) disables only Send. Regenerate (and the chat's Send rejection) stay enabled. Regenerate fails before its `prepare`, so nothing is deleted. Send rejection records the rejected decision before its reply is refused (O-09).
- **P5 and P6:** `interacting()` relies on `pointerup`, `pointercancel` or a window `blur` reaching the document, and has no time limit. Headless Chromium has no native context menu or select popup, so whether a macOS native menu (right click, select popup) withholds the release in Safari or Chrome could not be checked here. P6 shows the effect of a withheld release: redraws wait for the next pointer release anywhere. This includes the redraw that ends a reply and re-enables Send. Recorded as O-07 and as a live check item.
- **F-02's cause:** the Dashboard's `redraw` is queued with `afterInteraction` and draws with `root.replaceChildren(...)` on `api.element`, the shared `<main>`. It does not check that its screen is still the active one. The Documents, Work items and chat redraws draw into their own elements and are not affected. P7 does not reproduce it: the release's flush runs before the Documents screen has rendered, so Documents draws last.

### 3.5 Test Cases

| Test | Test function(s) in `tests/webui/test_webui_interaction.py` | Result |
|---|---|---|
| T1 | `test_t1_proposals_running` | Present, pass |
| T2 | `test_t2_waiting_entry_ids` | Present, pass |
| T3 | `test_t3_git_area_events` | Present, pass |
| T4 | `test_t4_git_area_paths` | Present, pass |
| T5 | `test_t5_settings_model` | Present, pass |
| T6 | `test_t6_cache_control`, `test_t6_models_refresh` | Present, pass |
| T7 | `test_t7_busy_js`, `test_t7_chat_js` | Present, pass |
| T8 | `test_t8_docs_js` | Present, pass |
| T9 | `test_t9_items_dashboard_app` | Present, pass |
| T10 | `test_t10_waiting_without_sessions` | Present, pass |

- The 12 functions are all in the new file. This matches 1292 − 1280 (and the report's 1288 − 1276).
- Each test covers its prompt scenario:
  - T3 also asserts that the `state` event names only `git` and that one generation step follows each outside change.
  - T5 adds a non-string model to the two 400 cases of the prompt.
  - T6 checks 200, 201, 404 and 401 responses.
  - T10 compares the full waiting list with the list without session entries, and checks that no entry carries `review` or `proposal`.
- T7 to T9 are static checks of text in the front-end files, as the prompt specifies ("No Node test runner"). They confirm the code is present, not that it is wired (F-03).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `93615ed` tree. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | `list_proposals`: `running` always False | 1 failed, 1291 passed | T1 | same |
| M2 | `session_entries`: `review` id dropped | 3 failed, 1289 passed | T2, `test_t10_dashboard_entries`, `test_t10_cached_dashboard_reads_sessions` | same |
| M3 | `create_app`: no `git` area | 2 failed, 1290 passed | T3, T4 | same |
| M4 | `git` not in `GENERATION_AREAS` | 1 failed, 1291 passed | T3 | same |
| M5 | `_validate_settings`: `model` ignored | 1 failed, 1291 passed | T5 | same |
| M6 | `settings`: the `find_model` check removed | 1 failed, 1291 passed | T5 | same |
| M7 | no `Cache-Control` | 2 failed, 1290 passed | T6 (both) | same |
| M8 | `models(refresh)`: no `invalidate()` | 1 failed, 1291 passed | T6 `models_refresh` | same |
| M9 | `Cache-Control` also on `/api/events` | 1 failed, 1291 passed | T6 `cache_control` | — |
| M10 | `session_entries`: `proposal` id dropped | 2 failed, 1290 passed | T2, `test_t10_dashboard_entries` | — |
| M11 | `settings`: the key string stored instead of `{provider, model}` | 1 failed, 1291 passed | T5 | — |
| M12 | `_scan_area`: only the first path of a list scanned | 1 failed, 1291 passed | T3 | — |
| M13 | `git_area`: only `HEAD` and `index` | 1 failed, 1291 passed | T4 | — |
| M14 | `renderPickers`: `markUnavailable` never called | 1292 passed | none | — |
| M15 | `busy.js`: the `pointerdown` listener sets nothing | 1292 passed | none | — |
| M16 | `proposalTools`: the `running` branch never taken | 1 failed, 1291 passed | T8 | — |
| M17 | picker change: the session not reloaded after the save | 1292 passed | none | — |

- M1 to M8, the prompt's mutations, each fail their target tests, with the same failing sets as report §3.0.
- Of the nine additional mutations, six are killed (M9 to M13, M16). M14, M15 and M17 survive. They remove FR-07 (b)'s unavailable option, FR-02's pointer guard and FR-07 (a)'s redraw after a save. Each leaves the strings T7 checks in place (F-03). The code is correct on all three: P4, P6, P2.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `4dff129` (baseline) | 1280 passed | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `93615ed` (after) | 1292 passed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The report gives 1276 passed, 4 skipped and 1288 passed, 4 skipped (Linux). On macOS the four skipped tests run and pass, so the totals agree (O-04).
- The four linter warnings are identical at both commits (missing `metadata.schema_type` in three designs; one anchor in design-eb782f83).
- The 12 additional passes are the 12 added functions. `ai/core/`, the engine, `binding.py`, `app.css` and the checkers are unchanged.

### 5.2 Changed Existing Assertions

| File:line at `93615ed` | Test | Change | Permission | Result |
|---|---|---|---|---|
| `tests/webui/test_webui_approvals.py:540` | `test_t10_dashboard_entries` | review entry gains `"review": rid` | FR-04 key | Permitted |
| `tests/webui/test_webui_approvals.py:542` | `test_t10_dashboard_entries` | change proposal entry gains `"proposal": pids[1]` | FR-04 key | Permitted |
| `tests/webui/test_webui_approvals.py:544` | `test_t10_dashboard_entries` | new-item proposal entry gains `"proposal": pids[0]` | FR-04 key | Permitted |
| `tests/webui/test_webui_approvals.py:559` | `test_t10_cached_dashboard_reads_sessions` | review entry gains `"review": rid_a` | FR-04 key | Permitted |
| `tests/webui/test_webui_documents_proposals.py:208` | `test_t2_pending_listing` | key set gains `running` | FR-03 key | Permitted |
| `tests/webui/test_webui_approvals.py:613` | `test_t12_static_checks` | `approve.disabled = true;` → `const approve = busyButton('Approve',` | FR-01; intent (Approve disabled while it runs) kept by `runBusy` | Permitted |
| `tests/webui/test_webui_approvals.py:622` | `test_t12_static_checks` | `openPlannerSession(entry.uuid)` → `…, { review: entry.review })` | FR-04 | Permitted |
| `tests/webui/test_webui_approvals.py:623` | `test_t12_static_checks` | proposal entry without a path → `{ proposal: entry.proposal }` | FR-04 | Permitted |
| `tests/webui/test_webui_screens.py:287` | `test_b6e_t11_planner_session_control` | regex with `(uuid, focus)` on both calls | FR-04 | Permitted |

- `git diff 4dff129 93615ed` removes 11 lines from the three files. Nine are the assertions above. The other two are setup lines (`test_webui_approvals.py:531` `proposals.record` → `pids.append(proposals.record(…))`; `:556` `_review(…)` → `rid_a = _review(…)`). They capture the ids the FR-04 keys hold and assert nothing.
- The line numbers equal those of report §2.0, which names every change and its reason.
- No whole-dict comparison of a hub area dict or of a full header set needed a change.

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `bbdbf4c` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `65b8854` feat(webui) | `ai/webui/src/chat/runner.py`, `events.py`, `security.py`, `server.py`, `services/status.py` |
| `484a5f0` feat(webui) | `ai/webui/static/busy.js` (new), `chat.js`, `app.js`, `ai/webui/src/plugins/dashboard/screen.js`, `docs/screen.js`, `items/screen.js` |
| `a032194` test(webui) | `tests/webui/test_webui_interaction.py` (new), `test_webui_approvals.py`, `test_webui_documents_proposals.py`, `test_webui_screens.py` |
| `93615ed` docs(dev) | `dev/reports/report-94f50b11-webui-interaction-reliability.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 4dff129 93615ed` touches 18 paths, all in `deliverable.files`, the report and the prompt move. `app.css` and `binding.py` ("only if needed") are unchanged.
- No forbidden file was touched: `ai/core/`, the engine, the checkers, `governance.md`, `primer.md`, the manifest, the templates, `planner-profile.yaml`, Overwatch, READMEs, `dev/requirements/` and `dev/task.md`. In `dev/design/` only design-7d400678 changed, only by the design text.
- The commit types follow the deliverable: docs(dev) for the design, the report and the prompt move, feat(webui) for code, test(webui) for tests.
- The issue and change documents were left active, as the deliverable requires.
- `claude/happy-rubin-p7vzut` is on `origin` at `93615ed`, which is `origin/main` (fast-forward). The session did not merge it.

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

- **F-01: A model picker change made while Send is busy is lost.**
  - **Location:** `ai/webui/static/chat.js`, the `modelSel` change handler (`runBusy(send, …).then(syncSend)`).
  - **Defect:** the handler marks Send busy for the settings request. While `send.dataset.busy` is already set, `runBusy` returns at once and no settings request is made. This happens while a message is being sent, or while an earlier picker save is under way. No message is shown. The next redraw sets the picker from the session's model, so the choice disappears. `syncSend` meanwhile enables Send while its label reads `Send…`.
  - **Evidence:** P1: no `POST …/settings`; the session and picker stay at `planner-model` after the send. P2: of two changes 0.3 s apart, only the first is sent and kept. M17 shows the reload after a save is also untested (F-03).
  - **Effect:** the operator's model choice is dropped without notice. The picker shows the model the next message uses, so no model is used that the picker does not show. No file or session event is affected beyond the missing settings event.
  - **Criterion affected:** FR-07 (a) "posts … on every picker change"; met when Send is idle (T5, P3, P4).
  - **Remedy (for the planner):** run the save under its own busy key (the picker, or a flag) rather than Send's. Alternatively, queue the latest change until Send's action ends, and disable Send through `syncSend` while a save is pending.
  - **Disposition (P02.11):** low; the planner decides between a remediation round and recording it for the next change of the chat composer.
- **F-02: A deferred Dashboard redraw replaces the screen the operator opened.**
  - **Location:** `ai/webui/src/plugins/dashboard/screen.js` `redraw` and `draw` (`root.replaceChildren`), with `busy.js` `afterInteraction`.
  - **Defect:** a Dashboard refresh that arrives while `interacting()` is true queues `redraw`. If the operator switches screens before the interaction ends, the queued redraw still runs. It draws the Dashboard into `<main>`, the element every screen shares. `app.js` drops the old screen's `state` handlers on a switch but cannot drop the queued function.
  - **Evidence:** P8: after a 4 s busy action (Refresh models) and a click on Documents during it, `<main>` shows the Dashboard and the nav shows Documents as active. The old Dashboard's links then do nothing, because its `api.open` checks a stale generation.
  - **Reachability:** any `runBusy` action that spans a workspace or git change and a screen switch. An Approve from the chat qualifies: `approve.py` commits during the action, giving `git` and `workspace` events, and the operator may switch screens while it runs. Before the change, the same overwrite could happen only within one Dashboard fetch.
  - **Effect:** a wrong screen under the active nav button until the operator selects a screen again. No data or request is affected.
  - **Criterion affected:** FR-02 in intent (a redraw that waits for the interaction, not one that outlives its screen).
  - **Remedy (for the planner):** draw only while the screen is active. For example, the Dashboard checks that `root` still holds its own content, or `app.js` exposes the generation check (`api.active()`) for queued redraws.
  - **Disposition (P02.11):** low; as F-01.

### 6.5 Info

- **F-03: Three front-end wirings have no test.**
  - **Location:** `ai/webui/static/chat.js` (`renderPickers` → `markUnavailable`; the picker change's reload), `ai/webui/static/busy.js` (the `pointerdown` listener); `tests/webui/test_webui_interaction.py` T7.
  - **Defect:** M14 (the unavailable option never added), M15 (the pointer never counted as pressed) and M17 (no reload after a save) survive the full suite. T7 checks that the strings exist, not that the code runs.
  - **Effect:** none at `93615ed` (P4, P6, P2). A later change could break FR-07 (b) or FR-02 unnoticed. FR-07 (b) is the safeguard against a model chosen without the operator.
  - **Criterion affected:** none. The prompt specifies static checks for the front end and its mutation list covers no front-end line.
  - **Remedy (for the planner):** a committed headless-browser smoke for the unavailable model and the pointer guard, or a static check that `markUnavailable(` is called in `renderPickers`.
  - **Disposition (P02.11):** info (surviving mutation); no work required for closure.

**Considered and not a finding**

- **P3 (a picker change during a reply):** refused with 409 and reported; the picker returns to the session's model. The settings route's idle check predates the change.
- **P4 (Regenerate with an unavailable model):** 400, nothing deleted, no other model chosen. FR-07 (b) requires only Send to be disabled.
- **P5 to P7:** no stuck pointer state in headless Chromium; a held pointer defers and then draws (O-07 covers what could not be checked).
- **A long `runBusy` action defers every view's redraw:** this is FR-02 as specified ("or any runBusy action is under way"); O-08.
- **The picker's busy state covers the settings request and the session reload,** slightly longer than "the request" of FR-07 (a); the difference is one view request.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists its own commit as "(the commit adding this report)", not `93615ed`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-94f50b11 is v1.0 with status `approved`, and issue-94f50b11 is `open`, as the deliverable requires. The solax-modbus live check is not yet recorded.
- **O-03:** `claude/happy-rubin-p7vzut` is still on `origin` at `93615ed`, which is `origin/main`.
- **O-04:** on macOS the suite runs the four tests the Linux session skipped. The totals (1280, 1292) equal the report's passed plus skipped.
- **O-05:** each page load logs a 404 for `/favicon.ico`. This is pre-existing (no favicon route) and not among the console lines the report's smoke records.
- **O-06:** after P3's refused picker change, the composer error `Model: … a reply is running` stays after the reply ends, until the next action clears it.
- **O-07:** `interacting()` has no time limit. A pointer release that never reaches the document defers every redraw until the next pointer release anywhere, including the redraw that ends a reply and re-enables Send (P6). Such a release could be withheld by a native macOS context menu or select popup. Headless Chromium could not show whether this happens.
- **O-08:** during any `runBusy` action (for example an Approve whose `approve.py` hooks take seconds), no view is redrawn; stream deltas still show.
- **O-09:** with an unavailable session model, the chat's Send rejection records the rejected decision, then its reply is refused with 400. The decision-then-reply order predates the change. Before the change, the picker would have sent another model.
- **O-10:** in a linked worktree the `git` area does not watch the common git dir's `refs/` and `packed-refs` (report §6.0).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-94f50b11"
  title: "Verification audit — change-94f50b11 web GUI interaction reliability (web GUI increment 3, change 2)"
  date: "2026-12-12"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/static/ (busy.js, chat.js, app.js), ai/webui/src/plugins/ (docs, items, dashboard screen.js), ai/webui/src/ (events.py, server.py, security.py, services/status.py, chat/runner.py), tests/webui/test_webui_interaction.py and the changed assertions of test_webui_approvals.py, test_webui_documents_proposals.py and test_webui_screens.py; dev/design/design-7d400678-web-gui.md v1.11 against deliverable.design_text (4dff129..93615ed; change-94f50b11)"
  criteria:
    - "prompt-94f50b11 FR-01 to FR-10, test cases T1 to T10 and success criteria; change-94f50b11 FR-01 to FR-09"
    - "FR-10: design_text edits (a) to (f) applied exactly, in a separate first commit"
    - "changed existing assertions against the prompt's constraints"
    - "security: no route bypasses the checks; the settings route validates model; no browser value reaches a command"
    - "NFR-05: the model choice as an appended settings event"
    - "scenarios: a picker change while Send is busy or a reply runs; Regenerate with an unavailable session model; the redraw deferral for a stuck pointer state"
    - "mutations M1 to M8, and M9 to M17, against the full offline suite"
    - "regressions: full suite at 4dff129 and 93615ed; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "defects introduced on lines changed by 4dff129..93615ed"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Repetition of the report's nine smoke steps; browsers other than Chromium; native macOS menus (not available headless)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/static/chat.js modelSel change handler"
      description: "F-01: the picker save runs through runBusy on Send; while Send's busy state is set (a send, or an earlier picker save, under way) the change is dropped without a request or message, and the next redraw returns the picker to the session's model"
    - location: "ai/webui/src/plugins/dashboard/screen.js redraw/draw with busy.js afterInteraction"
      description: "F-02: a Dashboard redraw queued while interacting runs after a screen switch and draws the Dashboard into the shared <main> under another screen's nav button"
  info:
    - location: "ai/webui/static/chat.js renderPickers and picker change; ai/webui/static/busy.js pointerdown; tests/webui/test_webui_interaction.py T7"
      description: "F-03: M14 (markUnavailable not called), M15 (pointer never pressed) and M17 (no reload after a save) survive; the static checks test text, not wiring"

observations:
  - "O-01: report §7.0 gives its own commit as '(the commit adding this report)', not 93615ed"
  - "O-02: change-94f50b11 v1.0 approved and issue open as the deliverable requires; the solax-modbus live check is not yet recorded"
  - "O-03: branch claude/happy-rubin-p7vzut (93615ed) is on origin; 93615ed is origin/main"
  - "O-04: macOS runs the four tests skipped on Linux; 1280 and 1292 equal the report's passed plus skipped"
  - "O-05: /favicon.ico 404 on each page load; pre-existing"
  - "O-06: the composer error of a refused picker change stays after the reply ends"
  - "O-07: interacting() has no time limit; a withheld pointer release defers every redraw until the next release; native macOS menus not checkable headless"
  - "O-08: a long runBusy action defers every view's redraw (FR-02 as specified)"
  - "O-09: Send rejection with an unavailable model records the decision, then the reply is refused with 400"
  - "O-10: in a linked worktree the git area does not watch the common dir's refs (report §6.0)"

metrics:
  items_audited: 16
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 2
    info: 1

recommendations:
  - "Close change-94f50b11 with issue-94f50b11, prompt-94f50b11 (already closed), report-94f50b11 and this audit once F-01 and F-02 have a disposition and the operator's solax-modbus live check is recorded: every acceptance criterion is met, the design v1.11 text matches design_text exactly, M1 to M8 are killed, no regression"
  - "F-01 (low): give the picker save its own busy state, or queue it until Send's action ends"
  - "F-02 (low): let a queued screen redraw draw only while its screen is active"
  - "F-03 (info): a test that reaches markUnavailable, the pointer guard and the reload after a save"

traceability:
  design_refs:
    - "design-7d400678 v1.11 status line, §3.2, §5.3, §6.0, §8.2"
    - "requirements-7d400678 (web GUI); design §6.0 security"
  issue_refs:
    - "issue-94f50b11"
  related_audits:
    - { audit_ref: "audit-81d5b289", relationship: "related" }

notes: "Suite offline on macOS (Python 3.11.14, aiohttp 3.11.18, openai 1.97.1, mcp 1.26.0): 4dff129 1280 passed, 93615ed 1292 passed, no skips. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at both. Design v1.11: design_text applied by script to the 4dff129 design equals bbdbf4c byte for byte. M1 to M8 each killed by their target tests; of M9 to M17, six killed, M14, M15 and M17 survive (F-03). Browser probes (Chrome for Testing 159, headless): a picker change while Send is busy is dropped (F-01); a picker change during a reply gets 409, shown; Regenerate with an unavailable model gets 400, nothing deleted; no stuck pointer state from a scrollbar drag, right click or select click; a held pointer defers, then draws; a Dashboard redraw deferred over a busy action draws over Documents (F-02)."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial verification audit of change-94f50b11"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-94f50b11:**
  - Every acceptance criterion (FR-01 to FR-10) is met. FR-10's design text matches `deliverable.design_text` exactly. FR-07 (a) is met when Send is idle; F-01 covers the busy case.
  - Every success criterion that can be checked offline is met:
    - T1 to T10 pass, and M1 to M8 fail their tests.
    - There is no failure beyond the baseline. The existing assertions changed only as the constraints permit. Both checkers report 0 errors.
    - No model is chosen for a session without the operator: P4 and FR-07 (b). F-01 loses a choice; it does not substitute one. No new route bypasses the security checks.
    - The scope is limited to `deliverable.files`, the report and the prompt move. The session pushed its branch without merging (the operator merged fast-forward). Report §7.0 lists the branch, the starting commit and every hash but its own (O-01).
  - There is no regression.
  - F-01 and F-02 are low. Each costs the operator a repeated action (choose the model again, select the screen again) and affects no data. F-03 is info.
- **Planner actions:**
  - Dispose of F-01 and F-02: a remediation round (P02.11, at most one), or a task register entry for the next change of the chat composer and the screens.
  - Optionally add the F-03 test with the remediation.
  - Record the operator's solax-modbus live check in change-94f50b11 and update its status (O-02).
  - Then close change-94f50b11 with issue-94f50b11, report-94f50b11 and this audit, and update the `dev/task.md` row for increment 3.
- **Operator check (solax-modbus):** the points of report §6.0, and in addition:
  - change the model while a message is being sent: whether the choice is kept (F-01);
  - on the Dashboard, start an Approve from the chat and open Documents or Work items before it ends: whether that screen stays (F-02);
  - in Safari and Chrome, right-click Copy in the chat, or open the model picker and close it with Escape, then wait for a reply to end without clicking: whether the reply is drawn and Send is enabled (O-07).
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial verification audit of change-94f50b11 |

---

Copyright (c) 2026 William Watson. MIT License.
