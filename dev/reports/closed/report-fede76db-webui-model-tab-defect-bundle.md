# Implementation Report: Web GUI Model Tab Defect Bundle

Created: 2026 December 17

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

prompt-fede76db (change-fede76db; LC4-01, O-LC5-1, O-LC4-2, audit-b5ecda1f F-01 to F-03, audit-0ba10345 F-05, audit-8e6618ed O-01, audit-c618f79d F-01 and O-02) is implemented.

- **FR-01:** in `chat.js`, the `state` handler keeps `if (areas.includes('config')) settings.configChanged();` and adds `if (areas.includes('engine') && !areas.includes('config')) settings.configChanged();`. `onMessage` calls `settings.configChanged()` after `loadSession()` when `data.session === state.current`. `configChanged` and its guards are unchanged.
- **FR-02:** in `drawLoad`, `load.disabled` is also true for state `unknown`, and Load then has the title `oMLX is not reachable or does not list this model`. Unload is unchanged.
- **FR-03:** `config_writer.apply` calls `_refuse_unfound_parent(text, old, kind)` after the kind checks and before `_intended`. When `PARENTS[kind]` is in the parsed configuration but `_top_level` finds no line for it, the call raises `ConfigWriteError` with status 409 and the message `<key>: written in a form the GUI cannot edit (a quoted key or a byte order mark); edit ai/config.yaml by hand`.
- **FR-04:** `atomic.write_atomic(path, data, check=None)` calls `check()` after `os.chmod` and before `os.replace`, inside the existing `try`. `apply` keeps its re-read and passes a check that raises `CONCURRENT` when the file no longer holds the bytes read. No other caller changed.
- **FR-05:** `providers._log_url` returns `scheme://host[:port]/path`. It removes userinfo, query and fragment, writes IPv6 hosts in brackets and returns `<url>` on a parsing error. Both DEBUG lines use it, and the request URL is unchanged.
- **FR-06:** K1 to K11 are in the new `tests/webui/test_webui_defect_bundle.py`. K12 is the exact comparison in `test_t7_context_for_item_session`.
- **FR-07:** design-7d400678 has the two specified sentences in §7.11 and §8.1. The status line now reads `2026-12-17 (v1.16 to v1.18)`, and Version History row 1.18 is added.
- **Result:** the full suite has 1415 passed and 4 skipped, with no failures (baseline: 1401 passed, 4 skipped). K1 to K12 pass, N1 to N13 each fail their tests, smoke S1 to S3 pass, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/atomic.py` | FR-04: `check` keyword argument of `write_atomic`; module docstring paragraph |
| `ai/core/src/providers.py` | FR-05: `_log_url`; both DEBUG lines; module docstring paragraph |
| `ai/webui/src/services/config_writer.py` | FR-03: `_refuse_unfound_parent` and its call; FR-04: the `unchanged` check passed to `write_atomic`; module and `apply` docstring paragraphs |
| `ai/webui/static/chat.js` | FR-01: `engine` area line in the `state` handler; `configChanged` in `onMessage`; header paragraph |
| `ai/webui/static/chat-settings.js` | FR-02: `drawLoad` disabled condition and title; header paragraph |
| `dev/design/design-7d400678-web-gui.md` | FR-07: §7.11 and §8.1 sentences, status line, Version History 1.18 |
| `tests/webui/test_webui_defect_bundle.py` | New: K1 to K11 |
| `tests/webui/test_webui_chat_services.py` | K12: exact summary comparison (below); module docstring paragraph |
| `dev/prompt/prompt-fede76db-webui-model-tab-defect-bundle.md` → `dev/prompt/closed/` | Prompt closed (`git mv`) |
| `dev/reports/report-fede76db-webui-model-tab-defect-bundle.md` | New (this report) |

**Changed existing assertion (permitted by the prompt's constraints: FR-06, O-02):**

- `tests/webui/test_webui_chat_services.py`, `test_t7_context_for_item_session`. The lines were 220 to 225 and are now 225 to 230.
  - Old: `summary == [<four lines>][:len(summary)]` and `assert built["summarised"] == len(summary) >= 1`.
  - New: `summary == [<the same four lines>]` and `assert built["summarised"] == len(summary) == 4`.
  - Reason: the prefix slice also accepted the 3 lines of the change-16b7d8f8 cut (O-02). The exact form fails under N11.

No other existing assertion changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Passed | Failed | Skipped |
|---|---|---|---|
| Baseline (`153cb99`, after `pip install`) | 1401 | 0 | 4 |
| Final (`a18d6a7`, prompt moved to `closed/`) | 1415 | 0 | 4 |

The 14 added tests are K1 to K11, with K3 as four parameter cases.

| Test | Scenario | Result |
|---|---|---|
| K1 `test_k1_chat_redraws_model_tab` | The `state` handler holds the `config` and `engine` calls; in `onMessage`, `configChanged` follows `loadSession()` inside the open-session branch; the `configChanged` guards are present | pass |
| K2 `test_k2_load_disabled_while_unknown` | `drawLoad` disables Load for `unknown`, with the title; Unload is unchanged; no `innerHTML` | pass |
| K3 `test_k3_unfound_parent_refused[…]` | (a) quoted `"webui":`, (b) BOM before `webui:`, (c) quoted `"roles":`, (d) quoted `"context":` | pass: 409, FR-03 message naming the key, bytes and mtime unchanged, no `legacy` in the message |
| K4 `test_k4_check_raises_target_unchanged` | A check that asserts the temporary file holds the new data, then raises | pass: the exception propagates, the target is unchanged and no `.file.txt.*.tmp` remains; a passing check writes |
| K5 `test_k5_hand_edit_in_the_check_window` | `cw.write_atomic` patched to write a hand edit and then call the original with the same check | pass: 409 `CONCURRENT`, the hand edit kept, no temporary file left |
| K6 `test_k6_query_logs_without_credentials` | DEBUG capture; both queries with `http://user:pw@127.0.0.1:<port>/v1?token=abc#f` and a local stub server | pass: the DEBUG lines are `http://127.0.0.1:<port>/v1`, and no record at any level holds `user`, `pw`, `token`, `abc` or `#f` (§6.0) |
| K7 `test_k7_hand_edit_before_the_reread` | Hand edit inside apply's `check` argument | pass: 409 `CONCURRENT`, the hand edit kept, `write_atomic` not called (§5.0) |
| K8 `test_k8_engine_started_before_the_lock` | POST `/api/chat/roles`, `engine_state` idle and then running | pass: 409 with `Role change refused: an engine run is in progress`; `engine_state` called twice; file unchanged |
| K9 `test_k9_window_cache` | `window` twice for omlx, once for mistral (same model), once at `WINDOW_TTL - 1` and once after the TTL (patched `time.monotonic`) | pass: live queries omlx, mistral, omlx |
| K10 `test_k10_window_off_the_event_loop` | `context.context_window` and `context_window_source` record their thread | pass: both differ from the event loop's thread |
| K11 `test_k11_cut_after_leading_assistant_message` | Assistant (2,000 characters), `Q.`, `Answer.`, `Next.` at window 600 | pass: `summarised == 1`; the counted messages are `Q.`, `Answer.`, `Next.` |
| K12 `test_t7_context_for_item_session` | Exact summary comparison | pass |

**Mutations:** each mutation was applied by script to its own copy of the working tree at `a18d6a7`, and the full offline suite was run on each copy. None was committed.

| Mutation | Change | Failed | Required |
|---|---|---|---|
| N1 | `engine` not handled in the `state` handler | K1 | K1: met |
| N2 | `onMessage` without `configChanged` | K1 | K1: met |
| N3 | Load not disabled for `unknown` | K2 | K2: met |
| N4 | FR-03 refusal removed | K3 (all four cases) | K3: met |
| N5 | `check` ignored by `write_atomic` | K4, K5 | K4, K5: met |
| N6 | the raw URL logged (both lines) | K6 | K6: met |
| N7 | the re-read before the write removed (audit A1) | K7 | K7: met (§5.0 D-01) |
| N8 | `set_role` passes no check to `apply` (audit A2) | K8 | K8: met |
| N9 | window cache never read (C1) | K9 | K9: met |
| N10 | cache key `(model,)` without the provider (C2) | K9 | K9: met |
| N11 | change-16b7d8f8 inner cut loop restored | T7 (`test_t7_context_for_item_session`), R1, R2, R3, R4, R7 | K12: met |
| N12 | first cut step of 2 (audit B10) | K11 | K11: met |
| N13 | `window()` calls `context.context_window` on the event loop thread (C4) | K10 | K10: met |

In each mutant run every other test passed (1415 tests, 4 skipped).

**Smoke (headless Chromium 1440x900, Node Playwright):** the GUI ran on a fixture project with the SOLAX configuration of `test_webui_model_tab_roles.py`, a stub provider (`omlx/…6Bit`, `omlx/…8Bit`; a long text reply) and `omlx_admin.models` stubbed (a listing, or `OMLXAdminError` while a flag file exists).

| Step | Result |
|---|---|
| S1 | Model tab open. Writing `ai/state/run.json` (this pid, `ended` null) redrew the tab without reopening it: the note `An engine run is in progress; roles cannot be changed.` went from 0 to 2 occurrences (Worker, Reviewer). After `run.json` was removed, it went back to 0. **Pass** |
| S2 | Model tab open. A message was sent in the open session; after the reply, the Planner section's context use changed from `1,456 / 32,768 tokens` to `2,216 / 32,768 tokens` without reopening. **Pass** |
| S3 | oMLX admin stub failing, Model tab drawn again: all three sections read load state `unknown`, and every Load button is disabled with the title `oMLX is not reachable or does not list this model`. **Pass** |

- **Console:** no error and no page error in the passing run. A first run raised the stub's `OMLXAdminError` with a wrong signature, which caused three 500 responses in S3. The stub was corrected and the full run repeated (§6.0).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (K7):** FR-04 adds a second comparison inside `write_atomic`, so a hand edit made before the re-read is also refused with `CONCURRENT` without the re-read. As specified (409, hand edit kept), K7 would therefore survive N7. K7 also asserts that `write_atomic` is not called. Only the re-read guarantees this, because it refuses before a temporary file exists. With that assertion, N7 fails K7. This is an addition to K7's expected result; the prompt's assertions are unchanged.
- **D-02 (FR-01, form):** the specification reads "call settings.configChanged() when areas includes 'config' or 'engine'". G11 (`test_g11_chat_picker_and_css`) asserts the exact existing line `if (areas.includes('config')) settings.configChanged();`, and existing assertions may not change. The existing line is kept. A second line handles `engine` without `config`, so a state event that names both areas calls `configChanged` once.

No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- K6: urllib cannot send a request whose host carries userinfo; both queries fail before the stub server is reached. The Models API query logs `URLError` at WARNING. The oMLX query logs the exception text (`<urlopen error [Errno -2] Name or service not known>`) at WARNING. Neither holds a credential. The oMLX WARNING line still logs `str(exc)`, which FR-05 does not cover.
- `run()` in `chat-settings.js` re-enables the Load and Unload buttons after a failed action. Load can therefore become enabled for state `unknown` until the next redraw. FR-02 names only `drawLoad`.
- FR-04 leaves a window between the check and `os.replace`, in which an editor save can still be lost. design §7.11 now states this.
- Both front-end hooks call `configChanged`, so the Model tab re-requests the model details on every reply of the open session and on every engine state change (change risk, accepted).
- The local `origin/main` was `153cb99` at the start, equal to the session branch.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/blissful-babbage-ubrqbl`
- **Starting commit:** `153cb99`, equal to `origin/main` after `git fetch` at the start of the session

| Commit | Message |
|---|---|
| `519373f` | fix(core): write_atomic check before the rename; query log lines without credentials |
| `368a84f` | fix(webui): config writer refusals; Model tab redraws and Load while unknown |
| `b42558b` | test(webui): change-fede76db K1 to K12 |
| `d47ab4a` | docs(dev): design-7d400678 v1.18, writer refusals and Model tab redraws |
| `a18d6a7` | test(webui): K7 requires the refusal before write_atomic |

These commits are followed by the commit that adds this report and moves the prompt to `dev/prompt/closed/`. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
