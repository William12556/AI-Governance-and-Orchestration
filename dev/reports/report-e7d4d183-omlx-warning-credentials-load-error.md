# Implementation Report: oMLX WARNING Without Exception Text; Load Error Kept Across Redraws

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

prompt-e7d4d183 (change-e7d4d183; audit-fede76db O-02, F-01, O-01) is implemented.

- **FR-01:** the `except` branch of `query_omlx_context_window` computes `status = f" (HTTP {exc.code})" if isinstance(exc, urllib.error.HTTPError) else ""` and logs `log.warning("oMLX admin query failed for '%s': %s%s", model_name, type(exc).__name__, status)`. Nothing else in the function changed; the DEBUG line and the return value (`None`) are unchanged.
- **FR-02:** in `chat-settings.js`, `view` is created with `loadErrors: {}`. `drawLoad` creates Load and Unload as `button(..., () => runBusy(<button>, () => run(<action>)))`. `run(action)` deletes `view.loadErrors[key]` and clears the error line first, then disables the buttons and appends the progress text as before. On success it is unchanged. On failure it sets `view.loadErrors[key] = e.message` and calls `render()` when the Model tab is open and the drawer visible; otherwise it writes `e.message` into the error line and removes the progress text. The captured buttons are not re-enabled. `show(m)` writes `view.loadErrors[key] || m.load.error` into the error line after the load state row, only when one of them is set.
- **FR-03:** P1 to P3 are in the new `tests/webui/test_webui_load_error_log.py`; M1 to M5 and smoke S1 to S3 were run (§3.0).
- **Result:** the full suite has 1421 passed and 4 skipped, with no failures (baseline: 1415 passed, 4 skipped). P1 to P3 pass, M1 to M5 each fail their tests, smoke S1 to S3 pass, and both checkers report 0 errors. P1 is narrowed for one input by operator decision (§5.0 D-01).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | FR-01: WARNING line of `query_omlx_context_window`; function docstring and module docstring paragraphs |
| `ai/webui/static/chat-settings.js` | FR-02: `view.loadErrors`; `drawLoad`, `run` and `show`; header comment paragraph |
| `tests/webui/test_webui_load_error_log.py` | New: P1 (four parameter cases), P2, P3 |
| `dev/reports/report-e7d4d183-omlx-warning-credentials-load-error.md` | New: this report |
| `dev/prompt/prompt-e7d4d183-omlx-warning-credentials-load-error.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Passed | Failed | Skipped |
|---|---|---|---|
| Baseline (`0944679`, clean worktree, after `pip install`) | 1415 | 0 | 4 |
| Final (working tree of `cf7ba9d`) | 1421 | 0 | 4 |

The 6 added tests are P1 (four parameter cases), P2 and P3.

| Test | Scenario | Result |
|---|---|---|
| P1 `test_p1_warning_without_credentials[http://user:s3cret@omlx.local/v1]` | DEBUG capture | pass: `None`; one WARNING `oMLX admin query failed for 'm1': InvalidURL`; no record holds `s3cret`, `token` or `user:` |
| P1 `[omlx.local/v1?token=s3cret]` | DEBUG capture | pass: `None`; one WARNING ending `ValueError`; no record holds the three strings |
| P1 `[user:s3cret@127.0.0.1/v1]` | DEBUG capture | pass: `None`; one WARNING ending `URLError` without the three strings; DEBUG records not checked (§5.0 D-01) |
| P1 `[http://user:s3cret@127.0.0.1:9/v1]` | DEBUG capture | pass: `None`; one WARNING ending `URLError`; no record holds the three strings |
| P2 `test_p2_warning_http_status` | Local stub server answering 500 | pass: the WARNING is `oMLX admin query failed for 'm1': HTTPError (HTTP 500)` |
| P3 `test_p3_load_unload_under_runbusy_with_kept_error` | Static check of `chat-settings.js` | pass: header names change-e7d4d183; `view` created with `loadErrors: {}`; Load and Unload call `runBusy` around `run`; `run` deletes `view.loadErrors[key]` before the request; the failure path sets it, then calls `render()`, and holds no `disabled = false`; `show` reads `view.loadErrors[key]` before `m.load.error`; no `innerHTML` |

**Mutations:** each mutation was applied by script to its own worktree at `0944679` with the three changed files copied in, and the full offline suite was run on each copy. None was committed.

| Mutation | Change | Failed | Required |
|---|---|---|---|
| M1 | the WARNING logs `exc` again | P1 (all four cases), P2 | P1: met |
| M2 | the HTTP status dropped | P2 | P2: met |
| M3 | `runBusy` removed around `run('load')` | P3 | P3: met |
| M4 | the failure path writes the error, removes the progress text and re-enables the captured buttons instead of `render()` | P3 | P3: met |
| M5 | `show` ignores `view.loadErrors` | P3 | P3: met |

In each mutant run every other test passed (1421 tests, 4 skipped).

**Smoke (headless Chromium 1440x900, Node Playwright):** the GUI ran on port 8799 on a fixture project with the SOLAX configuration of `test_webui_model_tab_roles.py` (all three sections on `omlx/…8Bit`), a stub provider, `omlx_admin.models` stubbed (`…8Bit` unloaded, or loaded after a successful load) and `omlx_admin.load` stubbed (2 s delay, then `OMLXAdminError(500, 'stub load failure: out of memory')`, or success while a flag file exists). The harness was kept in the session scratchpad and not committed.

| Step | Result |
|---|---|
| S1 | Model tab open; Worker's Load clicked. During the request the button read `Load…` (disabled). 0.5 s after the click, `ai/state/run.json` was written (this pid, `ended` null). After the failure the Worker section showed `oMLX: 500 stub load failure: out of memory`, load state `unloaded`, an enabled `Load`, and the note `An engine run is in progress; roles cannot be changed.`, so the deferred redraw of the engine state event ran after the action and the kept error survived it. **Pass** |
| S2 | Drawer closed with Escape and reopened: the Worker section still showed `oMLX: 500 stub load failure: out of memory`. **Pass** |
| S3 | Flag file set, `run.json` removed, Load clicked again: all three sections showed load state `loaded`, `Unload`, and an empty error line. **Pass** |

- **Console:** one entry, `Failed to load resource: the server responded with a status of 502 (Bad Gateway)`, the expected answer of the stubbed failing load in S1. No page error.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline (`0944679`) | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings are unchanged and outside this change: missing `metadata.schema_type` in design-14e05e35, design-7d400678 and design-eb782f83, and an anchor `#1.10 p09 prompt` not found in design-eb782f83.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (P1, operator decision 2026-12-17):** for base_url `user:s3cret@127.0.0.1/v1`, `urllib.parse.urlsplit` reads `user` as the scheme and `s3cret@127.0.0.1/admin/api/models` as the path, so the existing DEBUG line (`_log_url`, change-fede76db FR-05) logs `user:s3cret@127.0.0.1/admin/api/models`. P1 as written requires that no record at any level hold `s3cret` or `user:`; the prompt allows no change beyond the WARNING line. The stop condition was reached and reported to the operator, who chose to proceed with P1 narrowed: for that input only WARNING records are checked; the other three inputs are checked at every level. The WARNING line of every input meets FR-01.

No other stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `_log_url` does not remove userinfo from a base_url without `//` (D-01); a scheme-less base_url with userinfo reaches the oMLX admin DEBUG line and the Models API DEBUG line (checked: `querying Models API: user:s3cret@127.0.0.1/v1/models/m1`). This is a new finding for the planner.
- The first baseline run started after the FR-01 edit, because the dependency installation took longer than the edit; it was discarded and the baseline repeated on a clean worktree at `0944679`.
- M1 also fails P2: with the exception text logged, the WARNING reads `HTTP Error 500: …` instead of `HTTPError (HTTP 500)`.
- The kept error is keyed by model key, so in S1 the Planner and Reviewer sections, bound to the same model, also showed it (accepted edge case of the prompt).
- A failed action with the drawer closed was not exercised in the smoke; in that path `runBusy` restores the still-connected Load button, and the next open redraws the tab with the kept error.
- The local `origin/main` was `0944679` at the start, equal to the session branch.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/tender-tesla-0uwsjp`
- **Starting commit:** `0944679`, equal to `origin/main` after `git fetch` at the start of the session

| Commit | Message |
|---|---|
| `41ab663` | fix(core): oMLX admin query WARNING without exception text |
| `a63d011` | fix(webui): Model tab Load and Unload under runBusy with a kept error |
| `cf7ba9d` | test(webui): change-e7d4d183 P1 to P3 |

These commits are followed by the commit that adds this report and moves the prompt to `dev/prompt/closed/`. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
