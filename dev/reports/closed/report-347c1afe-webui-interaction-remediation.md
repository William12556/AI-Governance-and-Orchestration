# Implementation Report: Web GUI Interaction Remediation (prompt-347c1afe)

Created: 2026 December 12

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

prompt-347c1afe (change-347c1afe, issue-347c1afe) is implemented: FR-01 to FR-04. This is the one remediation round of change-94f50b11 (audit-94f50b11-verification-2026-12-12 F-01, F-02, F-03, O-07).

- FR-01 (F-01): `chat.js` keeps `state.saving` (false, or the key being saved). The model picker's change handler no longer uses `runBusy(send, …)`. It sets `state.saving`, calls `syncSend`, posts `{model}` to the settings route, shows `Model: <message>` on an error, reloads the session when it is still the current one, and clears `state.saving` and calls `syncSend` in a `finally` block. `syncSend` disables Send while a reply runs, the model is unavailable, a save runs, or Send is busy. It disables the picker while a save runs or Send is busy. `sendClicked` calls `syncSend` once `runBusy` has marked Send busy, and again when the action ends.
- FR-02 (F-02): the screen `api` from `app.js` has `active()`, true while `mine === generation`. The `redraw` of the Dashboard, Documents and Work items screens returns at once when `api.active` exists and returns false.
- FR-03 (O-07): `busy.js` has `PRESS_LIMIT = 10000`. `release()` also runs on a `pointermove` or `pointerover` with `buttons === 0` while pressed, on `contextmenu`, on `visibilitychange` to hidden, and from a timer that each `pointerdown` starts and each release clears.
- FR-04 (F-03): tests R1 to R3 in `tests/webui/test_webui_interaction.py` extract function bodies with balanced braces (skipping strings, template literals and comments) and check the calls and their order inside them.

Results: the full suite passes with no failure (1291 passed, 4 skipped). R1 to R3 pass. N1 to N8 each fail their target test. All six browser smoke steps pass, with no console message. Both checkers report 0 errors on `dev/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/static/chat.js` | FR-01: `state.saving`; the picker change handler without `runBusy`; `syncSend` disables Send and the picker; `sendClicked` calls `syncSend` during and after its action; header comment |
| `ai/webui/static/busy.js` | FR-03: `PRESS_LIMIT`, `pressTimer`, `releaseIfUp`; listeners for `pointermove`, `pointerover`, `contextmenu` and `visibilitychange`; the timer in the `pointerdown` listener; `release()` clears the timer; header comment |
| `ai/webui/static/app.js` | FR-02: `active()` on the screen api; header comment |
| `ai/webui/src/plugins/dashboard/screen.js` | FR-02: active check at the start of `redraw`; header comment |
| `ai/webui/src/plugins/docs/screen.js` | FR-02: as the Dashboard |
| `ai/webui/src/plugins/items/screen.js` | FR-02: as the Dashboard |
| `tests/webui/test_webui_interaction.py` | FR-04: helpers `_body` and `_statement`; `test_r1_chat_js_bodies`, `test_r2_busy_js_bodies`, `test_r3_screen_active`; module docstring; two T7 assertions changed (below) |
| `dev/reports/report-347c1afe-webui-interaction-remediation.md` | this report |
| `dev/prompt/prompt-347c1afe-webui-interaction-remediation.md` | moved to `dev/prompt/closed/` |

**Changed existing assertions** (both in `test_t7_chat_js`, `tests/webui/test_webui_interaction.py`; the constraint's permission for FR-01):

| Line at `bd49888` | Line now | Before | After | Reason |
|---|---|---|---|---|
| 320 | 325 | `"/settings`, { model: key });" in chat and "runBusy(send, async () => {" in chat` | `"/settings`, { model: key });" in chat and "state.saving = key;" in chat` | FR-01 removes `runBusy(send, …)` from the picker save. The intent, that the choice is saved to the session at once, is kept. The new form checks the settings post and the save state. R1 checks the handler's body in full. |
| 325 | 331–332 | `"send.disabled = Boolean(state.view && state.view.reply) \|\| Boolean(state.unavailable);" in chat` | `"send.disabled = Boolean(send.dataset.busy) \|\| Boolean(state.view && state.view.reply)\n      \|\| Boolean(state.unavailable) \|\| Boolean(state.saving);" in chat` | FR-01 adds the save state, and the busy state for a consistent label (§5.0 D-01), to Send's condition. The intent is kept: disabled while a reply runs or the model is unavailable. |

No other existing assertion changed. T7's `"runBusy(send, sendMessage)"` still holds.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (starting commit `bd49888`, before any edit, after `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`):

- `python3 -m pytest tests/engine tests/webui tests/core -q`: 1 failed, 1287 passed, 4 skipped. The failure is `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[protocol_checker.py]`, caused by the protocol checker error below.
- `linter.py dev`: 0 errors, 4 warnings.
- `protocol_checker.py dev`: 1 error, `[prompt_self_contained] dev/prompt/prompt-347c1afe-webui-interaction-remediation.md: design.components is empty`.

A first baseline run before the dependency install ended with 4 collection errors (no `aiohttp`). It was not counted.

**Final** (the code and test commits, with the prompt moved to `closed/`): 1291 passed, 4 skipped, no failure. The four skips are the same as at baseline: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root). Before the prompt move the suite gave 1 failed, 1290 passed, 4 skipped: the baseline failure. The move ends it (§4.0).

**R1 to R5:**

| Test | Function | Result |
|---|---|---|
| R1 (FR-04 (a), (c), (d); FR-01) | `test_r1_chat_js_bodies` | Pass. `renderPickers`: `if (match) …; else if (wanted) markUnavailable(wanted, groups);` and no `options[0]` or `selectedIndex = 0`. `markUnavailable` selects the wanted key and sets `state.unavailable`. `syncSend`: the Send statement reads `state.saving`, `send.dataset.busy`, `state.unavailable` and the reply; the picker statement reads `state.saving` and `send.dataset.busy`. The change handler has no `runBusy(`. In order: `state.saving = key`, `syncSend()`, the settings post, `loadSession()`, then `finally { state.saving = false; syncSend(); }`. `sendClicked`: `runBusy(send, sendMessage)`, `syncSend()`, `done.then(syncSend)`. |
| R2 (FR-04 (b), (f); FR-03) | `test_r2_busy_js_bodies` | Pass. The `pointerdown` body sets `pressed = true` and `pressTimer = setTimeout(release, PRESS_LIMIT)`. `release` clears the timer, then `pressed = false` before `schedule()`. `releaseIfUp` calls `release()` when `pressed && event.buttons === 0`, for `pointermove` and `pointerover`. The `contextmenu`, `pointerup` and `pointercancel` listeners call `release`. The `visibilitychange` body releases on `hidden`. |
| R3 (FR-04 (e), (g); FR-02) | `test_r3_screen_active` | Pass. `select` defines `active() { return mine === generation; }`. In each of the three `redraw` bodies the active check comes before the `afterInteraction` line. |
| R4 | T7 to T9 | Pass; changed only as listed in §2.0 |
| R5 | full suite | 1291 passed, 4 skipped; no failure beyond the baseline (the baseline failure is gone) |

**Browser smoke** (headless Chromium from the container's Playwright, 1440x900, not committed). The harness ran the `tests/webui` git fixture (`build`, `make_app`) with a stub planner answering `stub reply` and the models `planner-model` and `other-model`. It served the app on 127.0.0.1:8731, plus a control port that created an issue document (a workspace change). Playwright request routing delayed the requests. Pointer events in steps 4 to 6 were dispatched on `document`. A step passed if the Dashboard's `#main` text stayed unchanged while pressed and changed after the end of the press.

| Step | Result | Record |
|---|---|---|
| 1 audit P1: Send with the messages request delayed 1.5 s | Pass | 0.3 s after the click: picker disabled, Send `Send…` and disabled. Selecting `other-model` was refused (picker disabled). After the send: Send `Send`, enabled; picker enabled. |
| 2 audit P2: picker to `other-model` with the settings request delayed 1.5 s; 0.3 s later `planner-model` | Pass | During the save: picker and Send disabled; the second selection was refused. After it: picker `local/other-model`, session model `local/other-model`, exactly one `POST …/settings`, Send enabled. |
| 3 audit P8: Dashboard; Refresh models delayed 4 s; workspace change; Documents clicked during the action | Pass | One `/api/dashboard/` fetch during the action (the queued redraw). Heading `Documents` during the action and after its end; nav `Documents`. |
| 4 pointerdown, no pointerup; workspace change; pointermove with `buttons` 0 after 2.5 s | Pass | Dashboard unchanged while pressed; redrawn 5 ms after the pointermove |
| 5 pointerdown with no later pointer event; workspace change | Pass | Unchanged at 3 s; redrawn 10,018 ms after the pointerdown |
| 6 pointerdown; workspace change; contextmenu after 2.5 s | Pass | Unchanged while pressed; redrawn 5 ms after the contextmenu |

Console: no message in the whole run.

Harness check: the same script run against the front end of `bd49888` (the six files stashed, same server) failed all six steps. Step 1: picker enabled during the send. Step 2: the second selection taken, the picker back at `planner-model`, Send `Send…` and enabled. Step 3: heading `Dashboard`, nav `Documents`. Steps 4 and 6: not redrawn within 2 s. Step 5: not redrawn within 14 s.

**Mutations** (each applied by script, its replaced text occurring exactly once, to its own `git worktree` of `99f8b45`; full offline suite; worktrees removed; not committed). These runs had the prompt still open, so each also shows the baseline failure `test_checkers_complete_on_dev_corpus[protocol_checker.py]`. It is left out below.

| Mutation | Change | Failed tests | Result |
|---|---|---|---|
| N1 (audit M14) | `else if (wanted) markUnavailable(wanted, groups);` → `else if (wanted) { }` | R1 | killed |
| N2 (audit M15) | the `pointerdown` listener body emptied | R2 | killed |
| N3 (audit M17) | `if (id === state.current) await loadSession();` removed from the handler | R1 | killed |
| N4 | the picker handler back to `runBusy(send, async () => { … }).then(syncSend)` | R1, T7 | killed |
| N5 | `syncSend` without `state.saving` (Send and picker) | R1, T7 | killed |
| N6 | the Dashboard's active check removed | R3 | killed |
| N7 | `if (pressed && event.buttons === 0) release();` removed | R2 | killed |
| N8 | `pressTimer = setTimeout(release, PRESS_LIMIT);` removed | R2 | killed |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same four: three `metadata.schema_type` warnings in design documents, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 1 error (`prompt_self_contained`, prompt-347c1afe: `design.components` is empty) | 0 errors, 0 warnings |

The checker's rule does not apply to closed prompts. The error came from the prompt document as approved, not from this implementation, and the prompt was not edited (§6.0).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (FR-01, `syncSend`):** the prompt lists three conditions for a disabled Send: a reply, an unavailable model, `state.saving`. `syncSend` also disables Send while `send.dataset.busy` is set. Without this, a render during Send's own action (the `loadSession` after the post) runs `syncSend` and enables a button labelled `Send…`. That breaks the prompt's 'no enabled Send…'. `runBusy` restores the state it saved at the start, and `sendClicked`'s later `syncSend` sets the final state.
- **D-02 (FR-01, `sendClicked`):** the prompt says `sendClicked` calls `syncSend` 'before and after its runBusy'. `runBusy` sets `send.dataset.busy` synchronously, so a call before `runBusy` would not see the busy state and would not disable the picker. `sendClicked` therefore calls `syncSend` right after `runBusy` has started (busy already set) and again in `.then` when it ends. This meets the stated purpose: the picker is disabled for the send.
- **D-03 (FR-01, the change handler):** `refreshContext()` and `settings.refresh()` now run before the settings post, not after the first `await`. Both are GET requests that run alongside the save, as before. Neither depends on the save's result.

No conflict with existing code or tests outside the permissions arose. No file outside the scope was needed. The stop conditions did not apply.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- The baseline protocol checker error (`design.components is empty` in prompt-347c1afe) and the failing `test_checkers_complete_on_dev_corpus[protocol_checker.py]` came from the prompt as committed in `04d6067`/`bd49888`. Moving the prompt to `closed/` ends both. A later prompt with an empty `design.components` would fail the suite while it is open.
- The Dashboard's `refresh` error branch still writes into the shared `<main>` (`root.replaceChildren(…)`) without the active check. A `/api/dashboard/` request that fails after another screen is shown would draw the error over that screen. This is outside FR-02, which covers the queued redraw only, and is not observed.
- A picker change while a reply runs, but Send is not busy, is still refused by the server with 409 and shown as `Model: …` (audit P3; unchanged). The picker is disabled only while Send's request or a save runs.
- `pointerover` with `buttons` 0 also fires when a pointer enters an element with no button down. It calls `release()` only while `pressed` is set, so redraws are not scheduled on every hover.
- PRESS_LIMIT ends a press held longer than 10 s, such as a slow divider drag. The divider keeps its own listeners and state (accepted risk in change-347c1afe).
- The smoke dispatched synthetic events on `document`. Native macOS context menus and select popups could not be produced headless.
- The smoke ran in Chromium only. The four skipped tests are environment skips (root, case-sensitive file system); the audit's macOS run had none.
- **Live check in solax-modbus** (change-347c1afe deployment notes: steps B9 to B11 of the increment 3 checklist): (a) start a send and try the model picker during it: the picker is disabled, and after it Send reads `Send` and is enabled. (b) change the model twice quickly: the picker is disabled during the first save; the choice shown afterwards is the saved one, and the Model tab agrees. (c) Dashboard: Refresh models, then click Documents while it runs, with the engine or an outside commit changing the workspace: Documents stays. (d) in Safari and Chrome, right-click Copy in the chat, or open the model picker and close it with Escape, then wait for a reply to end without clicking: the reply is drawn and Send is enabled (at most about 10 s later).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/happy-keller-lvhk2s` (pushed; not merged, no pull request)

**Starting commit:** `bd4988804cbe64216a6a0231d6d3901f4aa2840a` (origin/main `bd49888`, docs(dev): approve change-347c1afe; contains `04d6067`, which adds this prompt). The session branch was rebased onto it before any edit. It had no commits of its own.

| Commit | Message |
|---|---|
| `8968d9d` | fix(webui): picker save state, active screen check, pointer release ends |
| `99f8b45` | test(webui): structural checks R1 to R3 of change-347c1afe |
| (the commit adding this report) | docs(dev): implementation report for prompt-347c1afe; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
