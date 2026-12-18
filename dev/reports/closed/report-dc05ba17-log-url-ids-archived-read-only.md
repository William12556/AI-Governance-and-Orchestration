# Implementation Report: Log URL for Every base_url Form, Strict Id Patterns, Archived Sessions Read-Only

Created: 2026 December 18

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

prompt-dc05ba17 (change-dc05ba17; audit-e7d4d183 O-01, audit-d94195f2 O-02 and O-03; operator decisions 2026-12-17) is implemented.

- **FR-01:** `_log_url` keeps the netloc branch. When `urlsplit` gives no netloc, the query and fragment are removed and only the text after the last `@` before the first `/` is kept, as specified. A URL with a scheme but no `//` takes the same branch on the whole string. `'<url>'` is still returned on any exception.
- **FR-02:** `ID_PATTERN` and `UUID_PATTERN` end with `\Z` instead of `$`. Their callers are unchanged.
- **FR-03:** `ChatService._check_writable(entry)` raises `RequestError(409, 'The session is archived; restore it first')` when `entry.get('archived') is True`. It is called after `_check_idle` in `_begin`, in `_act` and in `settings`. `archive()` and `remove()` do not call it.
- **FR-03, public methods covered:** through `_begin`, `start` (POST messages) and `regenerate`. Through `_act`, `delete_event`, `edit`, `accept`, `edit_proposal`, `reject` and `approve`. `reject` calls `_act` before its decision and `start` after it. The reply of `open_review` goes through `start`, so it is refused and reported in the response's `error`; see O-01. `settings` calls the helper directly.
- **FR-04:** `chat.js` has `isArchived()`. While the open session is archived:
  - `syncSend` disables Send, the text area and the model and profile pickers.
  - `renderNotices` shows 'This session is archived. Restore it to continue.' first.
  - `renderEvents` draws no Edit, Delete or Regenerate, and the proposal and review cards get no actions, as while a reply runs. Copy stays.
  - Restore reloads the session, and the drawn-data comparison (`drawKey`) holds the session view with its `archived` flag, so the view is redrawn with everything enabled.
- **FR-05:** design-7d400678 v1.21: the §8.0 and §9.1 sentences, the Status line (`v1.16 to v1.21`) and Version History row 1.21, as specified.
- **Result:** the full suite has 1441 passed and 4 skipped, with no failures (baseline: 1431 passed, 4 skipped). Q1 to Q6 pass, M1 to M8 each fail their tests, smoke S1 and S2 pass, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | FR-01: no-netloc branch of `_log_url`; docstring and module docstring paragraph |
| `ai/webui/src/chat/sessions.py` | FR-02: `\Z` in `ID_PATTERN` and `UUID_PATTERN`; comment and module docstring paragraph |
| `ai/webui/src/chat/runner.py` | FR-03: `_check_writable` and its three calls (`_begin`, `_act`, `settings`); module docstring paragraph |
| `ai/webui/static/chat.js` | FR-04: `isArchived`, `syncSend`, `renderNotices`, `renderEvents`; header comment paragraph |
| `dev/design/design-7d400678-web-gui.md` | FR-05: §8.0, §9.1, Status line, Version History 1.21 |
| `tests/webui/test_webui_hardening_archived.py` | New: Q1 to Q6 |
| `dev/reports/report-dc05ba17-log-url-ids-archived-read-only.md` | New: this report |
| `dev/prompt/prompt-dc05ba17-log-url-ids-archived-read-only.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (`88ce779`, before any edit) | 1431 passed, 4 skipped |
| Final | 1441 passed, 4 skipped |

### 3.2 New Tests (`tests/webui/test_webui_hardening_archived.py`)

| Test | Scenario | Result |
|---|---|---|
| Q1 | `_log_url` for the four specified URLs gives `127.0.0.1/v1/models/m1`, `omlx.local/v1`, `omlx.local/admin/api/models`, `http://127.0.0.1:9/v1` | Pass |
| Q2 | Both live queries with base_url `user:s3cret@127.0.0.1/v1` and `omlx.local/v1?token=s3cret`, DEBUG capture of all loggers. Both `querying ...` lines are present, and no record holds `s3cret`, `token=` or `user:` | Pass |
| Q3 | `valid_id` and `UUID_PATTERN`: `project\n`, `new-0000abcd\n`, `item-0000abcd\n`, `0000abcd\n` are rejected, and the ids without the newline are accepted | Pass |
| Q4 | Archived session with a pending proposal and an open review. Through the routes: POST messages, regenerate, delete, edit, settings, proposal accept, reject and edit, and approvals each give `409 {"error": "The session is archived; restore it first"}`. The session folder is byte-identical, and the provider is not called. A unit check covers `_check_writable`, and `remove()` of an archived session still works | Pass |
| Q5 | After Restore (route), POST messages gives 202 and the stub reply `answer` is appended after `q2` | Pass |
| Q6 | Static check of `chat.js`: `isArchived`; the four `syncSend` statements; the notice first in `renderNotices`; `running \|\| archived` for both cards; no Delete, Edit or Regenerate while archived; `drawKey` holds `state.view`; no `innerHTML`, inline style or script | Pass |

### 3.3 Mutations

Each mutation ran on its own copy of the working tree with the full offline suite. None was committed.

| Mutation | Failing tests | Result |
|---|---|---|
| M1: the no-netloc branch of `_log_url` removed | Q1 (2 cases), Q2 (`user:s3cret@127.0.0.1/v1`) | Killed |
| M2: the `@` cut removed (`head + sep + tail`) | Q1 (2 cases), Q2 (`user:s3cret@127.0.0.1/v1`) | Killed |
| M3: `ID_PATTERN` back to `$` | Q3 | Killed |
| M4: `UUID_PATTERN` back to `$` | Q3 | Killed |
| M5: `_check_writable` not called in `_begin` | Q4 | Killed |
| M6: not called in `_act` | Q4 | Killed |
| M7: not called in `settings` | Q4 | Killed |
| M8: the archived statements removed from `syncSend` | Q6 | Killed |

In each mutated run, every other test passed (1438 or 1440 passed, 4 skipped).

### 3.4 Smoke (Headless Chromium 1440x900, Node Playwright)

The GUI ran on the `fixture_project.py` project with the `chat_support.CONFIG` configuration and a `StubProvider` text reply (`Stub answer`), at `127.0.0.1:8731`. Every dialog was accepted.

| Step | Result |
|---|---|
| Setup | New session, message `Smoke read-only one`, answered. Text area, pickers and Send enabled; message actions Edit, Delete, Copy, Delete, Regenerate; header Archive |
| S1 | Archive (dialog accepted), `Archived` toggle, the session opened from the archived list. The text area, model picker, profile picker and Send are disabled, and the notice `This session is archived. Restore it to continue.` is shown. Message actions: Copy only, as FR-04 keeps it. Header: Restore, Delete permanently. Pass |
| S2 | Restore in the header, without reopening the session. All four controls are enabled, the notice is gone, the message actions are as in the setup, and the header shows Archive. Message `Smoke after restore` is sent and answered (`Stub answer`). Pass |

- **Console:** no message, no page error and no response with status 400 or above. The only dialog was the Archive confirmation.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same four `[yaml]`/`[links]` warnings in design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (FR-04, `syncSend`):** the existing `send.disabled = …` and `modelSel.disabled = …` statements are not extended. Instead, `send.disabled ||= archived;` and `modelSel.disabled ||= archived;` follow them. The effect is the same. The reason is that `test_webui_interaction.py` (T7 and R1) asserts both statements verbatim, and existing assertions may not change.
- **D-02 (FR-04, `renderEvents`):** `renderEvents` reads `isArchived()` itself; it does not take a third parameter. The cause is that `test_webui_layout_display.py` asserts the call `renderEvents(v.events, Boolean(v.reply));` verbatim. The archived condition extends the existing `running` condition for the proposal and review cards (`running || archived`). For message actions, the archived condition is added beside it, so Copy stays.
- **D-03 (FR-04, user message actions):** `test_webui_approval_gaps.py` T10 asserts the user-message `const buttons = …` line verbatim. While archived, a user message other than the review request therefore returns before that line, and no Edit, Delete or Regenerate is built.
- **D-04 (FR-04, drawn-data comparison):** `drawKey` is unchanged. It already holds the whole `state.view` with `session.archived`, so a Restore, which reloads the session, gives a new key and a redraw (smoke S2). Q6 checks this.
- **D-05 (Q4, scope):** Q4 also covers proposal edit and approvals, which are listed in change-dc05ba17 FR-03 but not in the Q4 scenario. A unit check of `_check_writable` and of `remove()` on an archived session is added.

No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: `open_review` appends its review event in a worker thread without `_act`, so `_check_writable` does not cover that append. Only the reply that follows is refused, and the refusal is returned in `error`. This needs an archived session linked to a work item whose stage needs approval again, for example a reopened item. This was not tested.
- O-02: the Settings drawer (Custom Parameters, tool round limit) stays usable while the session is archived. Its saves go through POST settings, which now gives 409. That error path was not exercised in the smoke.
- O-03: in the smoke screenshot, a disabled text area and disabled pickers look nearly the same as enabled ones. `app.css` has no `:disabled` style for the composer's text area or selects (its `:disabled` rules cover buttons, `.cprompt` and the settings drawer's inputs); only Send is dimmed (`button.b:disabled`).
- O-04: the module docstring of `tests/webui/test_webui_load_error_log.py` (P1 deviation) still says that the DEBUG line holds the userinfo for `user:s3cret@127.0.0.1/v1`. That is no longer so. The test is unchanged and passes, because it checks only the WARNING records for that input.
- O-05: `||=` (ES2021) is new in `chat.js`. Every browser that supports ES modules with the other syntax already in the file supports it.
- O-06: the Refresh models button stays enabled while the session is archived. It writes nothing to the session.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/nice-hopper-frt5lk`
- **Starting commit:** `88ce779`, equal to `origin/main` after `git fetch` at the start of the session (the commit that adds this prompt)

| Commit | Message |
|---|---|
| `986d139` | fix(core): _log_url strips credentials from a base_url without '//' |
| `87f21e5` | fix(webui): strict id patterns; archived sessions read-only |
| `3a8bd22` | test(webui): change-dc05ba17 Q1 to Q6 |
| `ff3fa0e` | docs(dev): design-7d400678 v1.21, archived sessions read-only |

The commit that adds this report and moves the prompt to `dev/prompt/closed/` follows these commits. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
