# Implementation Report: Web GUI Layout and Display (prompt-9796bd57)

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

prompt-9796bd57 (change-9796bd57, issue-9796bd57; web GUI increment 3, change C) is implemented: FR-01 to FR-04 and FR-06 to FR-11. FR-05 (L-13) did not reproduce in headless Chromium; no change was made for it (§5.0 D-03, §6.0).

- FR-01 (M5 a): `.mact button.b.p` (accent background, accent-fg colour, accent border, opacity 1) replaces `.msg.prop .mact button.p`; `.mact button.b.p:disabled` keeps opacity .5 (§5.0 D-01).
- FR-02 (M5 b, c): `proposalTools(p)` returns `{head, body}`. `drawProposed` appends `head` (the action row and the rejection reason row, or the running notice) to `.dhead` after the h2, and `body` (editor, error, result notes) to the card. `revisionPair` appends both to one block, as before. `.details .yedit>.mact` is sticky at bottom 0 with the page background, a top border, padding and z-index 1 (`.dhead` has 2); it covers proposal Edit and Edit directly.
- FR-03 (L-09): `status.git_info` returns `error: 'git could not be run'` when `run_git` returns None; for a non-zero exit status, no error when `not a git repository` occurs in stderr (case ignored), else the first non-empty stderr line (at most 200 characters) or `git failed with exit status <rc>`. The Git card shows `Git unavailable: <error>` with an error and `Not a git repository` without.
- FR-04 (L-12): `writer.slug` cuts a slug longer than 40 characters after its last whole word; a first word longer than 40 is cut at 40.
- FR-06 (L-14): the Path cell of a proposed row is `cell('—', 'small muted')`.
- FR-07 (audit-866fc4ca F-01): `body.stack aside` height is `max(var(--chmin),min(…))` with `--chmin:52px` (§2.0, §5.0 D-02).
- FR-08 (audit-347c1afe F-01, F-02): the picker handler reads `hadFocus` before `syncSend` and calls `modelSel.focus()` after `syncSend` in `finally`; R1 checks the picker statement verbatim.
- FR-09 (audit-94f50b11 P4, O-09; audit-347c1afe O-05): Regenerate and Send rejection are drawn disabled with the title `The session's model is unavailable: <reason>` while `state.unavailable` is set; Enter in the reason field does nothing while Send rejection is disabled. `renderView` draws the pickers before the events, so a view drawn after a usable model is chosen draws both enabled. The Dashboard `refresh` error branch returns when `api.active && !api.active()`.
- FR-10 (audit-94f50b11 O-06): `state.modelError` holds the session id of a `Model: ` picker error; `renderView` of that session without a running reply clears it. Every statement that clears `composerErr` also resets `state.modelError`.
- FR-11: design-7d400678 v1.12 applied as the first commit.

Results: full suite 1301 passed, 4 skipped, no failure (baseline 1291 passed, 4 skipped). C1 to C9 pass. N1 to N10 each fail their test. All ten smoke steps pass. Both checkers report 0 errors on `dev/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | FR-11: design_text (a) to (e), v1.12 |
| `ai/webui/static/app.css` | FR-01 `.mact button.b.p` and its `:disabled` rule; FR-02 sticky `.details .yedit>.mact`; FR-07 `--chmin` and the `body.stack aside` lower bound; header comment |
| `ai/webui/static/chat.js` | FR-08 focus restore; FR-09 disabled Regenerate and Send rejection, pickers drawn before the events; FR-10 `state.modelError`; header comment |
| `ai/webui/src/plugins/docs/screen.js` | FR-02 `proposalTools` parts, `drawProposed`, `revisionPair`; FR-06 Path cell; header comment |
| `ai/webui/src/plugins/dashboard/screen.js` | FR-03 `gitCard`; FR-09 active check in the `refresh` error branch; header comment |
| `ai/webui/src/services/status.py` | FR-03 `git_info`; module docstring |
| `ai/webui/src/services/writer.py` | FR-04 `slug`; module docstring |
| `tests/webui/test_webui_layout_display.py` | new: C1 to C7 |
| `tests/webui/test_webui_interaction.py` | three assertions changed (below) |
| `tests/webui/test_webui_screens.py` | one assertion changed (below) |
| `dev/reports/report-9796bd57-webui-layout-display.md` | this report |
| `dev/prompt/prompt-9796bd57-webui-layout-display.md` | moved to `dev/prompt/closed/` |

`ai/webui/static/split.js` and `ai/webui/src/plugins/items/screen.js` are unchanged (FR-05 made no change).

**Changed existing assertions** (lines at `9ad6a95` → now):

| File | Line | Before | After | Reason |
|---|---|---|---|---|
| `tests/webui/test_webui_interaction.py` (`test_t8_docs_js`) | 347 → 348 | `if \(p\.running\) \{[^}]*RUNNING_NOTICE[^}]*return box;` | `if \(p\.running\) \{[^}]*return \{ head: \[[^\]]*RUNNING_NOTICE[^\]]*\], body:` | FR-02: `proposalTools` returns `{head, body}`, no `box`. Intent kept: a running proposal shows the notice instead of the actions. |
| `tests/webui/test_webui_interaction.py` (`test_r1_chat_js_bodies`) | 437–438 → 439–440 | two operand checks of the picker statement | `_statement(sync, "modelSel.disabled =") == "modelSel.disabled = Boolean(state.saving) \|\| Boolean(send.dataset.busy);"` | FR-08 (audit-347c1afe F-02): replaced by the verbatim check, as the prompt requires. |
| `tests/webui/test_webui_interaction.py` (`test_r1_chat_js_bodies`) | 450 → 453–454 | `\} finally \{\s*state\.saving = false;\s*syncSend\(\);\s*\}` | the same, then `if \(hadFocus && !modelSel\.disabled\) modelSel\.focus\(\);` (an optional line comment), then `\}` | FR-08 adds the focus restore after `syncSend` in `finally`; this is also the required check that `modelSel.focus()` follows `syncSend();` there. Intent kept: `state.saving` is cleared and `syncSend` runs in `finally`. |
| `tests/webui/test_webui_screens.py` (`test_866_t1_context_panel_minimum`) | 304 → 305 | `height.startswith("max(0px,min(")` | `height.startswith("max(var(--chmin),min(")` | FR-07 replaces the 0px lower bound by `--chmin`. Intent kept: the share and the `--ctxmin` bound are still checked by the following assertions. |

No other existing assertion changed.

**`--chmin` value: 52px.** Measured in headless Chromium (Over/under, 1440x900 and 1280x250): `.chead` 44.39 px including its 1 px bottom border; the stacked `aside` adds its 1 px top border and the 6 px `#split` divider above `.chead`. 1 + 6 + 44.39 = 51.39, rounded up to 52. At 1280x250 and 1280x200 the region is 52 px and `#chatToggle` lies at 215–238.4 px and 165–188.4 px, inside the viewport. See §5.0 D-02.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (starting commit `9ad6a95`, before any edit, after `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`):

- `python3 -m pytest tests/engine tests/webui tests/core -q`: 1291 passed, 4 skipped, no failure.
- `linter.py dev`: 0 errors, 4 warnings. `protocol_checker.py dev`: 0 errors, 0 warnings.

**Final** (all code and test commits, prompt moved to `closed/`): 1301 passed, 4 skipped, no failure. The four skips are the baseline's: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).

**C1 to C9:**

| Test | Function | Result |
|---|---|---|
| C1 (FR-04) | `test_c1_slug_whole_words` | Pass. `''` → kind; only separators → kind; 39 characters unchanged; 41st character a separator → the first 40; `Update the configuration section in the readme file` → `update-the-configuration-section-in-the`; `Update configuration section in the readme file` → `update-configuration-section-in-the` (added, §6.0); 50 letters → the first 40. |
| C2 (FR-03) | `test_c2_git_info_*` (4) | Pass. Outside git: no error key. `run_git` → None: `git could not be run`. rc 128 with `fatal: detected dubious ownership …`: that line; empty stderr: `git failed with exit status 128`; 300 characters: 200; `Not A Git Repository`: no error. Git fixture: repository true, no error. |
| C3 (FR-03) | `test_c3_dashboard_git_error` | Pass. `GET /api/dashboard/` 200; `git` equals the patched dict with `error`; the other keys unchanged. |
| C4 (FR-01, FR-02, FR-07) | `test_c4_app_css` | Pass. |
| C5 (FR-02, FR-06) | `test_c5_docs_js` | Pass. |
| C6 (FR-03, FR-09) | `test_c6_dashboard_js` | Pass. |
| C7 (FR-08 to FR-10) | `test_c7_chat_js` | Pass. |
| C8 | `test_r1_chat_js_bodies` as changed | Pass. |
| C9 | full suite | 1301 passed, 4 skipped; no failure beyond the baseline. |

**Browser smoke** (headless Chromium from the container's Playwright; not committed). The harness ran the `tests/webui` git fixture (`build`, `make_app`) with a stub planner answering `stub reply` (models `planner-model`, `other-model`) on 127.0.0.1:8731, a second configured provider `ant` whose construction raises `ConfigError('no key for ant')`, and a control port that recorded an issue proposal (three groups of 30-line texts and 25 components) in the project session, held and released replies, set the project session's model to `ant/ant-model`, and replaced `status.git_info` by one returning an error. 1440x900, Over/under, chat share 0.6 unless stated.

| Step | Result | Record |
|---|---|---|
| 1 Accept filled; actions in view at the end | Pass | Accept `rgb(10, 100, 216)`, opacity 1. Details scrolled to 3484 + 130 = 3614: Accept, Edit and Reject inside the details area. |
| 2 proposal Edit, Save and Cancel in view | Pass | 4 text areas, editor 1018 px in a 130 px details area; scrolled in 10 px steps: 104 positions checked, none with Save or Cancel outside the area below `.dhead`; 6 positions skipped where less of the editor than the action row's height was visible (§6.0). Save: the selection moved to the new proposal `p-18d3f1c4`, no error. |
| 3 Edit directly, the same | Pass | Accept first wrote `ai/workspace/issues/issue-a940a93a-export-fails.md`; Edit directly on its fields with the text area at 30 rows (editor 532 px): 55 positions checked, none outside; 8 skipped (as step 2). Save: `Edited directly: ai/workspace/issues/issue-a940a93a-export-fails.md`, no error. |
| 4 Path cell of the proposed row | Pass | `—` |
| 5 FR-05 geometry | Pass | Chat at its maximum (share 0.85, context panel at --ctxmin): Documents list 221/221, details 1345/1345; Work items list 154/154, details 356/356 (scrollTop + clientHeight / scrollHeight). The wider sweep is in §6.0. |
| 6 Over/under at 1280x250 | Pass | `Hide ▾` at 215–238.4 px of 250. |
| 7 picker changed with the keyboard | Pass | Focus on the picker, type-ahead `o`: `local/planner-model` → `local/other-model`; after the save the picker is focused and enabled. |
| 8 unusable session model | Pass | Picker `ant/ant-model` (unavailable): Regenerate and Send rejection disabled, title `The session's model is unavailable: no key for ant`; Enter in the reason field left the card pending. `local/planner-model` chosen: both enabled, no title. |
| 9 picker change during a running reply | Pass | During the reply: `Model: session project: a reply is running`; after release and the reply's end: empty. |
| 10 git_info with an error | Pass | Git card: `Git unavailable: fatal: detected dubious ownership in repository at '/x'`. Run first, before the Dashboard's cached result exists. |

Console: one message, `Failed to load resource: the server responded with a status of 409 (Conflict)`, the refused picker change of step 9. An earlier run of step 3 on a fixture document gave a 422 (§6.0); the recorded run used the accepted document instead.

**Mutations** (each applied by script, its replaced text occurring exactly once, to its own `git worktree` of HEAD; full offline suite; worktrees removed; not committed):

| Mutation | Change | Failed tests | Result |
|---|---|---|---|
| N1 | `slug` back to `text[:SLUG_CHARS]` | C1 | killed (second run, §6.0) |
| N2 | `git_info` without the `not a git repository` test | C2 (outside git, other failure), `test_t7_not_a_git_repository` | killed |
| N3 | `git_info` returns no error for other failures | C2 (other failure) | killed |
| N4 | `.msg.prop .mact button.p` in place of `.mact button.b.p` | C4 | killed |
| N5 | the sticky editor rule removed | C4 | killed |
| N6 | the Path cell shows `p.summary` again | C5 | killed |
| N7 | the picker focus restore removed | R1, C7 | killed |
| N8 | the picker statement with `&&` | R1 (C8) | killed |
| N9 | Regenerate not disabled for an unavailable model | C7 | killed |
| N10 | the Dashboard error branch without the active check | C6 | killed |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same: three `metadata.schema_type` warnings in design documents, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (FR-01, disabled state):** `.mact button.b.p` (specificity 0,3,1) outranks `button.b:disabled` (0,2,1), so with opacity 1 alone a disabled primary button (for example during `runBusy`) would be drawn at full opacity. To keep the `button.b:disabled` opacity as the prompt requires, a second rule `.mact button.b.p:disabled{opacity:.5}` was added. The prompt names one rule.
- **D-02 (FR-07, `--chmin`):** the prompt defines `--chmin` as the height of `.chead` including its border (44.39 px, 45 rounded). In the stacked layout the `aside` also has a 1 px top border and the 6 px divider above `.chead`; with 45 px the Hide/Chat button would be in view but the lower 7 px of the head, its bottom border included, would be cut. `--chmin` is 52 px, so the whole head is in view. The value is stated in §2.0.
- **D-03 (FR-05):** L-13 did not reproduce (§6.0). As the prompt specifies, no change was made for FR-05; `split.js` and `items/screen.js` are unchanged.
- **D-04 (FR-10, when `state.modelError` is set):** the handler sets `state.modelError = id` after its own `loadSession()`, not in the `catch`. Set in the `catch`, the render of that reload would clear a `Model: ` error at once whenever no reply runs (for example a 400), so the error would not be seen. The error is now cleared at the next render of that session without a running reply, as FR-10 states for the 409 case.
- **D-05 (FR-09, drawing order):** to draw Regenerate and Send rejection enabled in the first view after a usable model is chosen, `renderView` calls `renderPickers()` (which sets `state.unavailable`) before `renderEvents`, not after the running-reply element. `renderPickers` does not depend on the messages.

No conflict with existing code or tests outside the permissions arose. No file outside the scope was needed. The stop conditions did not apply.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-05 geometry: Over/under, chat share 0.85 (context panel 260 px: `main` 46–306, fill 64–288), viewports 1440x900 and 1280x720, Documents (a proposal: details scrollHeight 3614) and Work items (details 378), split 0.15, 0.45 and 0.85: list and details each reached scrollTop + clientHeight = scrollHeight (gap 0) and ended 18 px above `main`'s bottom (its padding).
- FR-05 sweep: 144 further cases (1440x900, 1280x720, 1280x777, 1440x613; Over/under at chat shares 0.15, 0.6, 0.85 and Side by side; Documents with a proposal, Documents with a document with all sections open, Work items; split 0.15, 0.45, 0.85): no case with a scroll gap, a descendant below the scroll area's inner bottom, or a scroll area ending below `main`. Cause not established: the defect is not in the layout as Chromium computes it.
- FR-05 for the live check: the operator's report may come from Safari (macOS overlay scrollbars, rounding of fractional flex heights) or from a state not reached here (a font with other metrics, browser zoom). Check in solax-modbus whether it remains and in which browser.
- The sticky editor row is confined to its editor: when less of the editor than the row's height shows at the top or bottom edge of the details, the row is partly out of view. Smoke steps 2 and 3 skipped these positions (6 and 8 of the 10 px steps).
- The `.dhead` with the action row is taller (h2 plus the button row). In a short context panel it takes a larger share of the details area.
- C1's prompt example has a hyphen as its 40th character, so a plain cut gives the same slug: N1 survived the first mutation run (1301 passed). A title whose cut falls inside a word was added to C1 (commit `9ee202c`); N1 then failed C1.
- The fixture documents of `tests/webui` have no Version History section; a direct edit of one is refused by the linter (422). Smoke step 3 used a document written by Accept.
- `test_866_t1_context_panel_minimum`'s docstring still says 'never below 0'; only its assertion was in scope.
- The type-ahead key `o` was used for step 7; ArrowDown on a focused closed select did not change it in headless Chromium on Linux.
- The smoke ran in Chromium only; the four skipped tests are environment skips (root, case-sensitive file system).
- **Live check in solax-modbus** (Change C steps of the increment 3 checklist): (a) Documents, a pending proposal of a new document: Accept is filled; Accept, Edit and Reject stay in view while the details scroll. (b) Edit on it and Edit directly on a group: Save and Cancel stay at the bottom of the details while the editor is in view; Save works. (c) Accept a proposal whose title is longer than 40 characters: the file name ends in a whole word. (d) the proposed row's Path reads `—`. (e) Over/under with the chat at its maximum, Documents and Work items, divider at both ends, in Safari and Chrome: list and details scroll to their last line (L-13). (f) a window lower than 306 px in Over/under: the chat head with Hide/Chat stays in view. (g) change the model picker with the keyboard: focus stays on it. (h) a session whose model is unusable: Regenerate and Send rejection are disabled with the reason; choosing a usable model enables them. (i) change the model during a reply: the `Model: ` error goes when the reply ends. (j) a git failure other than a missing repository (for example `safe.directory`): the Git card reads `Git unavailable: …`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/relaxed-pascal-rlzjuw` (pushed; not merged, no pull request)

**Starting commit:** `9ad6a959e13ee9f314bc34b721c7ee21b44f49d5` (origin/main `9ad6a95`, docs(dev): approve change-9796bd57; contains `647c4d0`, which adds this prompt). The session branch pointed at it before any edit.

| Commit | Message |
|---|---|
| `2df4752` | docs(dev): design-7d400678 v1.12 (layout and display) |
| `831b7a9` | fix(webui): layout and display (change-9796bd57) |
| `95897a4` | test(webui): layout and display checks (change-9796bd57) |
| `9ee202c` | test(webui): C1 with a slug cut inside a word (change-9796bd57) |
| (the commit adding this report) | docs(dev): implementation report for prompt-9796bd57; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
