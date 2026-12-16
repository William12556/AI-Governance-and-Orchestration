# Verification Audit — Web GUI Interaction Remediation (change-347c1afe)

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

- **Subject:** change-347c1afe, the one remediation round (P02.11) of change-94f50b11. The claims audited are issue-347c1afe, change-347c1afe v1.0, prompt-347c1afe (closed) and report-347c1afe v1.0.
  - Implementing session (branch `claude/happy-keller-lvhk2s`): `8968d9d` (fix(webui), front end), `99f8b45` (test(webui)), `071bc0c` (report v1.0 and the prompt move).
  - Range requested: `bd49888..071bc0c` on `main`. `bd49888` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **audit-94f50b11 items:** F-01, F-02, F-03 and O-07 are closed as FR-01 to FR-04 specify (§3.1). The browser probes show the closure. At `071bc0c` the picker is disabled during a send and during a save, and the save is kept. A Documents screen opened during a busy action stays. A press whose release is lost ends on `pointermove` with `buttons` 0, `contextmenu`, `visibilitychange` to hidden, or after 10 s. The same probes at `bd49888` reproduce each defect (§3.4).
  - **Deviations:** D-01 to D-03 are justified and keep the requirements' intent. D-02 follows from `runBusy` setting `dataset.busy` synchronously. D-03 moves two GET requests that read the picker's value, not the saved session (§3.2).
  - **Changed existing assertions:** two, both in `test_t7_chat_js`. Each changes only text that FR-01 changes and keeps its intent (§5.2).
  - **Mutations:** N1 to N8 each fail their target tests, with the failing sets the report gives. Of eight additional mutations, seven are killed. N15 survives: it changes the picker's disabled condition from `||` to `&&` (§4.0, F-02).
  - **Suite:** `bd49888` 1 failed, 1287 passed, 4 skipped (the baseline checker failure); `071bc0c` 1291 passed, 4 skipped. `linter.py dev` gives 0 errors at both commits. `protocol_checker.py dev` gives 1 error at `bd49888` (the expected `prompt_self_contained` error of the open prompt) and 0 at `071bc0c` (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files`, the report and the prompt move (§5.3).
  - **Findings:**
    - F-01 (low): a keyboard change of the model picker moves focus out of the picker. Disabling the focused select during the save blurs it. This is a regression against `bd49888`.
    - F-02 (info): mutation N15 survives.
- **Recommendation:** no unmet acceptance criterion and no regression in the suite. F-01 is low and affects neither data nor security. change-347c1afe and change-94f50b11 can close after the planner's disposition of F-01 and the operator's live check in solax-modbus (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. The audit worked on session branch `claude/laughing-brown-6kwxpq`, at `071bc0c` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-94f50b11 (layout, and F-01, F-02, F-03, O-07 with their probes and mutations M14, M15, M17).
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed. Browser probes: the container's Chromium, headless, driven by the pre-installed Node Playwright.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `bd49888` and `071bc0c`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff bd49888 071bc0c` was read line by line against FR-01 to FR-04 of the prompt and of change-347c1afe `rational.requirements`, together with the call sites it depends on:
  - `busy.js` `runBusy`, `schedule`, `flush`, `afterInteraction`;
  - `chat.js` `renderView`, `renderPickers`, `markUnavailable`, `loadSession`, `refreshContext`, `sendMessage`, and the settings drawer's `refresh` in `chat-settings.js`;
  - `app.js` `select` and the screen `api`;
  - the `refresh`/`redraw`/`draw` of the three screens.
- **Mutations:** each of N1 to N16 was applied by script to its own copy of the `071bc0c` tree. Each replaced text occurred exactly once; N4 restored the `bd49888` picker handler verbatim. The full offline suite ran on each copy, four in parallel. The copies were removed afterwards (§4.0).
- **Probes** (a scratch harness, not committed):
  - **Setup:** the server of the tree under test, on the `tests/webui` git fixture (`build`), with a `StubProvider` answering `stub reply`, and the models `planner-model` and `other-model`. A control port creates an issue document, which is a workspace change.
  - **Driving:** Playwright at 1440x900, with request routing to delay or refuse requests.
  - **Pointer events:** in A6 to A10 they were dispatched on `document`.
  - **Runs:** the same script ran against `071bc0c` and `bd49888` (§3.4).
- **Scope limits (P02.10.1):**
  - The report's six smoke steps were covered by A1, A2, A5, A6, A7 and A9; they were not repeated separately.
  - Only Chromium was used.
  - No code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `071bc0c` | Result |
|---|---|---|---|
| FR-01 (audit F-01) | `state.saving`; the picker handler without `runBusy(send, …)`: nothing for an empty key; otherwise set `state.saving`, `syncSend`, post `{model}`, on error `Model: <message>` and `state.drawn = null`, reload when still current, `finally` clear and `syncSend`. `syncSend`: Send disabled for a reply, an unavailable model or a save; picker disabled for a save or Send busy. `sendClicked` calls `syncSend` around its `runBusy`. No enabled `Send…` | `chat.js` `state.saving`; the handler (`state.saving = key; syncSend(); … try { … await post(…settings…) … catch … if (id === state.current) await loadSession(); } finally { state.saving = false; syncSend(); }`); `syncSend` (Send also disabled while `send.dataset.busy`, D-01); `sendClicked` (`const done = runBusy(…); syncSend(); done.then(syncSend);`, D-02). R1, T7; N1, N3, N4, N5; A1 to A3 | Met; see F-01 |
| FR-02 (audit F-02) | `api.active()` in `app.js`, true while the screen's generation is current; the queued redraw of the Dashboard, Documents and Work items returns when `api.active()` is false; draws as before when `api.active` is absent | `app.js` `active() { return mine === generation; }` beside `open`, which checks the same condition; `if (api.active && !api.active()) return;` first in each `redraw`, so also when `afterInteraction` runs it. R3; N6, N9, N10, N11; A5 | Met |
| FR-03 (audit O-07) | `PRESS_LIMIT = 10000`; `release()` also on document `pointermove`/`pointerover` with `buttons` 0 while pressed, `contextmenu`, `visibilitychange` to hidden, and a timer started at each `pointerdown`, cleared on release; `release()` keeps `pressed = false` then `schedule()` | `busy.js` `PRESS_LIMIT`, `pressTimer`, `releaseIfUp`, the five listeners; `release` clears the timer first. R2; N2, N7, N8, N12, N13, N14, N16; A6 to A10 | Met |
| FR-04 (audit F-03) | Tests that extract function bodies (balanced braces) and check calls: (a) to (g) | `_body` (skips strings, template literals and comments) and `_statement`; `test_r1_chat_js_bodies` (a, c, d, and `sendClicked`), `test_r2_busy_js_bodies` (b, f), `test_r3_screen_active` (e, g). Audit M14, M15 and M17 (N1, N2, N3) are now killed. See F-02 | Met |

- **F-01 (audit):** closed. A1: the picker is disabled during the send, and `selectOption` is refused; after the send, Send reads `Send` and is enabled. A2: a second change during a save is refused; the first is saved, with exactly one settings post. Neither now loses a choice without a request or a message. A change while a reply runs, with Send not busy, is still refused with 409 and shown (audit P3; report §6.0).
- **F-02 (audit):** closed. A5: Documents stays, with nav and heading both `Documents`, after the busy action ends.
- **F-03 (audit):** closed for M14, M15 and M17 (§4.0).
- **O-07 (audit):** closed in Chromium for each end FR-03 lists (A6 to A9). Native macOS menus remain a live check item.

### 3.2 Deviations

| Deviation | Claim | Check | Result |
|---|---|---|---|
| D-01 | `syncSend` also disables Send while `send.dataset.busy` is set; otherwise the `renderView` inside Send's own action (`sendMessage` → `loadSession` → `requestDraw` → `renderView` → `syncSend`) would enable a button labelled `Send…` | `runBusy` sets `disabled = true` and the `…` label, then awaits `fn`; `renderView` calls `syncSend` unconditionally. Without the busy operand, a render during the send would set `send.disabled` false while the label reads `Send…`. `runBusy`'s `finally` restores the saved `disabled`, then `done.then(syncSend)` recomputes it. A1: during the send `Send…`, disabled; after it `Send`, enabled | Justified; adds a condition the prompt's own "no enabled `Send…`" requires; no requirement weakened |
| D-02 | `syncSend` is called right after `runBusy` starts, not before it | `runBusy` is `async`, but its body up to `await fn()` runs synchronously: `dataset.busy` is set before `runBusy` returns its promise. A call before `runBusy` would read no busy state and leave the picker enabled. A1 shows the picker disabled 0.3 s into the send | Justified; meets the stated purpose ("so the picker is disabled for the send") |
| D-03 | `refreshContext()` and `settings.refresh()` now run before the settings post | Both read `modelKey()`, the picker's value, not the saved session: `refreshContext` fetches `/api/chat/context?…&model=<picker>`, and the drawer's `refresh` renders only when it is open, with `ctx.modelKey()`. At `bd49888` they ran concurrently with the post, not after it (the post was started synchronously inside `runBusy`, then both were called). The final view comes from `loadSession` after the post, which calls `refreshContext` again | Justified; no dependence on the save's result |

### 3.3 Security and Other Constraints

- **Server:** the range changes no server file, no route and no Python under `ai/webui/src/`.
- **Front end:**
  - The lines added under `ai/webui/` contain no `innerHTML`, no inline style or script, and no external URL.
  - No text is set other than as before. `release` and `releaseIfUp` read only `event.buttons` and `document.visibilityState`.
- **Docstrings and comments:** each changed function and listener in the six front-end files names change-347c1afe and its FR, and so does each file's header comment. In the test file, the module docstring, `_body` and the section comment name change-347c1afe. `_statement` and the three test docstrings name only the R and FR ids (O-06).
- **Observations in report §6.0:** one line each, as required. The operator check items (a) to (d) cover F-01, F-02 and O-07.

### 3.4 Scenarios Examined in the Browser

| Probe | Steps | `071bc0c` | `bd49888` | Result |
|---|---|---|---|---|
| A1 (audit P1) | Send, messages request delayed 1.5 s; 0.3 s later try picker `other-model` | During: picker **disabled**, Send `Send…` disabled; selection refused. After: Send `Send`, enabled; picker enabled; one `POST …/messages` | Picker enabled; selection taken; after the send the picker and session are back at `planner-model` with no settings post (lost) | Fixed |
| A2 (audit P2) | Picker `other-model`, settings delayed 1.5 s; 0.3 s later try `planner-model` | During: picker and Send disabled; second selection refused. After: session and picker `other-model`; exactly one settings post | Second selection taken, neither sent nor kept | Fixed |
| A3 | Picker `planner-model`; settings refused with 400 | Composer error `Model: model: not a usable listed model`; picker back to the session's `other-model`; picker and Send enabled | Same | As specified |
| A4 | Picker focused; one arrow key (a change), then two more | Focus moves to `BODY` during the save and stays there; the later keys change nothing | Focus stays on the picker; the later keys change the value | Regression (F-01) |
| A5 (audit P8) | Dashboard; Refresh models delayed 4 s; workspace change; Documents clicked during the action | During and after: heading `Documents`, nav `Documents` | After: heading **`Dashboard`**, nav `Documents` | Fixed |
| A6 | `pointerdown` without release; workspace change; after 2.5 s `pointermove` with `buttons` 0 | Unchanged while pressed; redrawn 2,623 ms after the `pointerdown`, at once after the move | Not redrawn within 3 s | Fixed |
| A7 | As A6, ended by `contextmenu` | Unchanged while pressed; redrawn 2,648 ms after the `pointerdown` | Not redrawn | Fixed |
| A8 | As A6, ended by `visibilitychange` to hidden | Unchanged while pressed; redrawn 2,686 ms after the `pointerdown` | Not redrawn | Fixed |
| A9 | `pointerdown` with no later event | Unchanged at 2.5 s; redrawn 10,029 ms after the `pointerdown` | Not redrawn within 12 s | Fixed |
| A10 | `pointerdown`; workspace change; `pointermove` with `buttons` 1; then `pointerup` | Not redrawn after the move; redrawn after the `pointerup` | Same | A held button still defers |

- **Console:** one line in each run, the 400 that A3 provokes. No other message.
- **Harness validity:** the `bd49888` column reproduces audit-94f50b11 F-01 (A1, A2), F-02 (A5) and O-07 (A6 to A9). The `071bc0c` results therefore come from the change, not the harness.
- **A4's cause:** `syncSend` sets `modelSel.disabled = true` at the start of the save. Chromium's focus fixup then moves focus off a disabled focused element. The `finally` re-enables the picker but does not restore focus.
  - With the mouse the effect is small: the popup has closed, and the next click focuses the picker again.
  - On macOS a keyboard user opens the popup and chooses with Enter. The `change` then disables the focused picker, so the same loss is expected (inference).
  - This was not checked in Safari (F-01).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `071bc0c` tree (prompt closed, so no baseline failure). The full offline suite ran on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| N1 (audit M14) | `else if (wanted) markUnavailable(wanted, groups);` → `else if (wanted) { }` | 1 failed, 1290 passed | R1 | same |
| N2 (audit M15) | the `pointerdown` listener's body emptied | 1 failed, 1290 passed | R2 | same |
| N3 (audit M17) | `if (id === state.current) await loadSession();` removed from the handler | 1 failed, 1290 passed | R1 | same |
| N4 | the picker handler of `bd49888` (`runBusy(send, async () => {…}).then(syncSend)`) restored | 2 failed, 1289 passed | R1, T7 | same |
| N5 | `syncSend` without `state.saving`, for Send and the picker | 2 failed, 1289 passed | R1, T7 | same |
| N6 | the Dashboard's active check removed | 1 failed, 1290 passed | R3 | same |
| N7 | `if (pressed && event.buttons === 0) release();` removed | 1 failed, 1290 passed | R2 | same |
| N8 | `pressTimer = setTimeout(release, PRESS_LIMIT);` removed | 1 failed, 1290 passed | R2 | same |
| N9 | `active() { return true; }` | 1 failed, 1290 passed | R3 | — |
| N10 | the Documents active check removed | 1 failed, 1290 passed | R3 | — |
| N11 | the Work items active check removed | 1 failed, 1290 passed | R3 | — |
| N12 | the `contextmenu` listener removed | 1 failed, 1290 passed | R2 | — |
| N13 | the `visibilitychange` listener removed | 1 failed, 1290 passed | R2 | — |
| N14 | the `pointerover` listener removed | 1 failed, 1290 passed | R2 | — |
| N15 | `modelSel.disabled = Boolean(state.saving) \|\| Boolean(send.dataset.busy);` → `… && …` | 1291 passed | none | — |
| N16 | `release()` no longer clears `pressTimer` | 1 failed, 1290 passed | R2 | — |

- N1 to N8, the prompt's mutations, each fail their target tests, with the same failing sets as report §3.0. The report ran them on `99f8b45` with the prompt open and left the baseline failure out; here they ran on `071bc0c`, which has no baseline failure.
- Of the eight additional mutations, seven are killed.
- N15 survives (F-02): R1 checks that both operands occur in the picker's statement, not how they are combined. With N15 the picker stays enabled during a send, which reopens audit F-01's path. The Send statement has no such gap, because T7 checks it verbatim.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `bd49888` (baseline) | 1 failed, 1287 passed, 4 skipped | 0 errors, 4 warnings | 1 error, 0 warnings |
| `071bc0c` (after) | 1291 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Baseline failure:** `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[protocol_checker.py]`. Its cause is the checker error `[prompt_self_contained] dev/prompt/prompt-347c1afe-webui-interaction-remediation.md: design.components is empty`, expected while the prompt was open. The prompt move to `closed/` in `071bc0c` ends both. The prompt text is unchanged (100 % similarity).
- **Counts:** the same as the report. The four skips are the report's: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).
- **Additional passes:** 1291 = 1287 + 1 (the baseline failure, now passing) + 3 (R1 to R3).
- **Linter warnings:** the four are identical at both commits (missing `metadata.schema_type` in three designs; one anchor in design-eb782f83).

### 5.2 Changed Existing Assertions

| File:line at `071bc0c` (at `bd49888`) | Test | Change | Permission | Result |
|---|---|---|---|---|
| `tests/webui/test_webui_interaction.py:325` (320) | `test_t7_chat_js` | `"runBusy(send, async () => {" in chat` → `"state.saving = key;" in chat`; the settings post check kept | FR-01 removes `runBusy(send, …)` from the picker. Intent kept: the choice is posted at once. R1 checks the handler's order in full | Permitted |
| `tests/webui/test_webui_interaction.py:331–332` (325) | `test_t7_chat_js` | Send statement gains `Boolean(send.dataset.busy) \|\|` and `\|\| Boolean(state.saving)` | FR-01 adds `state.saving`; D-01 adds the busy operand. Intent kept: the reply and unavailable conditions are still asserted | Permitted |

- `git diff bd49888 071bc0c -- tests/` removes exactly these two assertion lines. Everything else in the file is added: the module docstring lines, two comments, the helpers and R1 to R3.
- No assertion in any other test file changed.
- The line numbers and reasons equal report §2.0. T7's `"runBusy(send, sendMessage)"` still holds.

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `8968d9d` fix(webui) | `ai/webui/static/chat.js`, `busy.js`, `app.js`; `ai/webui/src/plugins/dashboard/screen.js`, `docs/screen.js`, `items/screen.js` |
| `99f8b45` test(webui) | `tests/webui/test_webui_interaction.py` |
| `071bc0c` docs(dev) | `dev/reports/report-347c1afe-webui-interaction-remediation.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff bd49888 071bc0c` touches nine paths. All are in `deliverable.files`, plus the prompt move.
- No server code, design, governance file, template, checker, README, `dev/task.md` or other document was changed.
- The commit types follow the deliverable.
- The issue (`open`) and change (`approved`) documents were left active, as the deliverable requires.
- `claude/happy-keller-lvhk2s` is on `origin` at `071bc0c`, which is `origin/main` (fast-forward). The session did not merge it.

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

- **F-01: A keyboard change of the model picker moves focus out of the picker.**
  - **Location:** `ai/webui/static/chat.js`, the `modelSel` change handler and `syncSend` (`modelSel.disabled = Boolean(state.saving) || …`).
  - **Defect:** the handler disables the picker while it has focus. Chromium moves focus off a disabled element, and the `finally` re-enables the picker without restoring focus.
  - **Evidence:** A4. At `071bc0c`, `document.activeElement` is `BODY` during and after the save, and further arrow keys do nothing. At `bd49888` focus stays on the picker.
  - **Effect:**
    - A keyboard operator must move focus back to the picker after each model change.
    - Assistive technology announces a focus loss.
    - No request, model choice or session event is affected.
    - The disabling itself is what FR-01 requires. The focus loss is its side effect, which neither the change nor the prompt addresses.
  - **Criterion affected:** none of FR-01 to FR-04 in letter. It is a regression in keyboard operation of a control the range changed.
  - **Remedy (for the planner):** in the handler, note whether the picker had focus before `syncSend`, and call `modelSel.focus()` in the `finally` after `syncSend`.
  - **Disposition (P02.11):** low. change-94f50b11 has used its one remediation round, so record it in the task register for the next change of the chat composer, or fix it under the trivial change exemption if the planner judges it qualifies (P04.12).

### 6.5 Info

- **F-02: The picker's disabled condition is checked by its operands only.**
  - **Location:** `tests/webui/test_webui_interaction.py` `test_r1_chat_js_bodies` (`picker_disabled` substring checks); `ai/webui/static/chat.js` `syncSend`.
  - **Defect:** N15 (`||` → `&&`) passes the full suite. With it the picker is disabled only while a save and a send overlap, so audit F-01's path (A1) is open again.
  - **Effect:** none at `071bc0c` (A1, A2).
  - **Criterion affected:** none. FR-04 (d) asks that `syncSend` "reads state.saving and sets modelSel.disabled", which R1 checks.
  - **Remedy (for the planner):** check the picker statement verbatim, as T7 checks the Send statement.
  - **Disposition (P02.11):** info (surviving mutation); no work required for closure.

**Considered and not a finding**

- **A picker change while a reply runs and Send is not busy:** still enabled, refused with 409 and shown (audit P3; report §6.0). FR-01 disables the picker only for Send's action and a save. No change is dropped without a message.
- **Concurrent picker change on another chat session:** the handler reloads only when `id === state.current`, and `state.saving` keeps the picker disabled until the save ends, also after a session switch. This is as specified.
- **`sendMessage` rejecting would leave the picker disabled:** `sendMessage` catches its post error, and `loadSession` catches its own. No path rejects `done`.
- **`pointerover` with `buttons` 0 on every hover:** `releaseIfUp` acts only while `pressed`, and A10 shows a move with a button held does not end the press.
- **`contextmenu` or `visibilitychange` while not pressed:** `release` then only clears an absent timer and calls `schedule`, which does nothing with an empty queue or while an action runs.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists its own commit as "(the commit adding this report)", not `071bc0c`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-347c1afe is v1.0 with status `approved`, and issue-347c1afe is `open`, as the deliverable requires. change-94f50b11 is still open. The solax-modbus live check of both is not yet recorded.
- **O-03:** `claude/happy-keller-lvhk2s` is still on `origin` at `071bc0c`, which is `origin/main`.
- **O-04:** this audit ran on Linux as root. The four environment skips of the report also occur here, so the tests they cover were not run in this audit; audit-94f50b11 ran them on macOS.
- **O-05:** the Dashboard's `refresh` error branch still writes into the shared `<main>` without the active check (report §6.0). It predates the range and is outside FR-02, which covers the queued redraw.
- **O-06:** `_statement` and the docstrings of `test_r1_chat_js_bodies`, `test_r2_busy_js_bodies` and `test_r3_screen_active` name the R and FR ids but not change-347c1afe. The module docstring and the section comment above them do.
- **O-07:** the approved prompt failed its own protocol check (`design.components` empty), which made the baseline suite fail while it was open. The implementing session recorded this and did not edit the prompt.
- **O-08:** A6 to A9 used synthetic events, and only Chromium was used. Whether a native macOS context menu or select popup in Safari or Chrome produces one of FR-03's ends is a live check item. PRESS_LIMIT bounds the case where none arrives.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-347c1afe"
  title: "Verification audit — change-347c1afe web GUI interaction remediation (remediation round of change-94f50b11)"
  date: "2026-12-12"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/static/ (busy.js, chat.js, app.js), ai/webui/src/plugins/ (dashboard, docs, items screen.js), tests/webui/test_webui_interaction.py (R1 to R3 and the changed T7 assertions) (bd49888..071bc0c; change-347c1afe)"
  criteria:
    - "prompt-347c1afe FR-01 to FR-04, test cases R1 to R5 and success criteria; change-347c1afe rational.requirements FR-01 to FR-04"
    - "closure of audit-94f50b11 F-01, F-02, F-03 and O-07"
    - "deviations D-01 to D-03 of report-347c1afe"
    - "changed existing assertions against the prompt's constraints"
    - "mutations N1 to N8, and N9 to N16, against the full offline suite"
    - "regressions: full suite at bd49888 and 071bc0c; linter.py dev and protocol_checker.py dev (baseline checker error of the open prompt expected)"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "defects introduced on lines changed by bd49888..071bc0c"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Browsers other than Chromium; native macOS menus (not available headless)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/static/chat.js modelSel change handler and syncSend"
      description: "F-01: disabling the focused model picker during its save moves keyboard focus to the document body, and it is not restored; further keys do nothing (regression against bd49888)"
  info:
    - location: "tests/webui/test_webui_interaction.py test_r1_chat_js_bodies; ai/webui/static/chat.js syncSend"
      description: "F-02: N15 (the picker's disabled condition || changed to &&) survives; R1 checks the operands, not their combination"

observations:
  - "O-01: report §7.0 gives its own commit as '(the commit adding this report)', not 071bc0c"
  - "O-02: change-347c1afe v1.0 approved and issue open as the deliverable requires; change-94f50b11 open; the solax-modbus live check is not yet recorded"
  - "O-03: branch claude/happy-keller-lvhk2s (071bc0c) is on origin; 071bc0c is origin/main"
  - "O-04: Linux, run as root: the report's four environment skips also skipped here"
  - "O-05: the Dashboard refresh error branch writes into the shared <main> without the active check; pre-existing, outside FR-02"
  - "O-06: _statement and the R1 to R3 docstrings do not name change-347c1afe; the module docstring and section comment do"
  - "O-07: the approved prompt failed protocol_checker (design.components empty) while open, failing the baseline suite"
  - "O-08: FR-03 probes used synthetic events in Chromium; native macOS menus remain a live check item"

metrics:
  items_audited: 14
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Close change-347c1afe with issue-347c1afe, prompt-347c1afe (already closed), report-347c1afe and this audit, and then change-94f50b11 with its documents and audit-94f50b11, once F-01 has a disposition and the operator's solax-modbus live check is recorded: FR-01 to FR-04 are met, audit-94f50b11 F-01, F-02, F-03 and O-07 are closed, N1 to N8 are killed, no regression"
  - "F-01 (low): restore focus to the model picker after its save when it had focus"
  - "F-02 (info): check the picker's disabled statement verbatim"

traceability:
  design_refs:
    - "design-7d400678 v1.11 §8.2 (model choice); requirements-7d400678 (web GUI)"
  issue_refs:
    - "issue-347c1afe"
    - "issue-94f50b11"
  related_audits:
    - { audit_ref: "audit-94f50b11", relationship: "remediation verified" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): bd49888 1 failed (the protocol_checker corpus test, from the open prompt's checker error), 1287 passed, 4 skipped; 071bc0c 1291 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 1 error at bd49888 (expected), 0 at 071bc0c. N1 to N8 each killed by their target tests; of N9 to N16, seven killed, N15 survives (F-02). Browser probes (headless Chromium), each also run at bd49888, which reproduces the audited defects: the picker is disabled during a send and a save and no change is lost; a Documents screen opened during a busy action stays; a lost release ends on pointermove with buttons 0, contextmenu, visibilitychange hidden and after 10 s; a keyboard change of the picker loses focus (F-01)."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial verification audit of change-347c1afe"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-347c1afe:**
  - FR-01 to FR-04 are met, and audit-94f50b11 F-01, F-02, F-03 and O-07 are closed (§3.1, §3.4).
  - Every success criterion that can be checked offline is met:
    - R1 to R5 pass, and N1 to N8 each fail their test.
    - There is no failure beyond the baseline, and the baseline failure is gone. The two changed assertions are permitted. Both checkers report 0 errors at `071bc0c`.
    - No picker change is dropped without a request or a message (A1 to A3).
    - The scope is limited to `deliverable.files` and the prompt move. The branch was pushed, not merged by the session. Report §7.0 lists the branch, the starting commit and every hash but its own (O-01).
  - D-01 to D-03 are justified (§3.2).
  - F-01 is low and costs a keyboard operator one focus move per model change. F-02 is info.
- **Planner actions:**
  - Dispose of F-01. The P02.11 remediation round of change-94f50b11 is used, so either record F-01 in the task register for the next change of the chat composer, or apply the one-line focus restore under P04.12 if it qualifies.
  - Optionally tighten R1 for F-02 at the same time.
  - Record the operator's solax-modbus live check in change-347c1afe and change-94f50b11, and update their status.
  - Then close change-347c1afe with issue-347c1afe, report-347c1afe and this audit, and change-94f50b11 with its documents and audit-94f50b11. Update the `dev/task.md` row for increment 3.
- **Operator check (solax-modbus):** report §6.0 (a) to (d), and in addition: change the model with the keyboard (Safari and Chrome), and note whether focus stays on the picker afterwards (F-01).
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial verification audit of change-347c1afe |

---

Copyright (c) 2026 William Watson. MIT License.
