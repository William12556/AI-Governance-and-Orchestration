Created: 2026 December 22

# Implementation Report: RC1 Batch B2, Settings

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-3da86f31 (change-3da86f31) is implemented. All seven requirements are done, each with its own commit.

- **FR-01:** `config_writer.apply_many` places several changes in `ai/config.yaml` and writes once, or refuses with every reason and writes nothing. `apply` is `apply_many` with one change.
- **FR-02:** `services/settings.py` gives the view, validates the whole draft and names only the differing values as changes. The rules of readable paths, log patterns and test targets are shared with the Logs and Tests services.
- **FR-03:** `GET` and `POST /api/settings/`; a role change is refused while an engine run is in progress.
- **FR-04:** the Settings screen has ten tabs and one draft that survives a change of tab and screen and is rebased when the file changes.
- **FR-05:** a planner session of a closed work item can be rendered to `ai/workspace/trace/session-<uuid>.md`. The original is removed only after the file was read back and compared.
- **FR-06:** the release check compares the installed version with a local framework clone and shows the quoted command.
- **FR-07:** help texts for every control, guide §13.0, the new keys in `config.template.yaml`, and the plugins table.
- **Result:** final full suite 2013 passed, 2 skipped, 0 failed. T1 to T16 pass, M1 to M11 each fail their tests, smoke S1 to S6 pass. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/config_writer.py` | `apply_many`, kinds `value` and `list`, `revision_of` (FR-01) |
| `ai/webui/src/services/settings.py` | New: view, validation, changes (FR-02) |
| `ai/webui/src/services/logs.py`, `tests.py` | Rules as public functions (FR-02) |
| `ai/webui/src/services/trace.py` | New: rendering, header, `uuid_of` (FR-05) |
| `ai/webui/src/services/release.py` | New: release check (FR-06) |
| `ai/webui/src/chat/runner.py` | `save_settings` (FR-03); `render_sessions`, `stored_data` (FR-05) |
| `ai/webui/src/chat/sessions.py` | `render_out` (FR-05) |
| `ai/webui/src/plugins/settings/` | New: `plugin.yaml`, `routes.py`, `screen.js` (FR-03 to FR-06) |
| `ai/webui/src/plugins/audits/routes.py` | Resolver falls back to the trace (FR-05) |
| `ai/webui/static/chat.js` | A rendered session that is shown gives way to the Project session (FR-05) |
| `ai/webui/static/app.css` | Section `/* settings */` (FR-04) |
| `ai/webui/src/help-catalogue.yaml`, `ai/webui/doc/guide-webui.md`, `ai/webui/src/plugins/README.md`, `ai/engine/config.template.yaml` | FR-07 |
| `tests/webui/test_webui_config_writer_settings.py` | New: T1 to T6 |
| `tests/webui/test_webui_settings.py` | New: T7 to T11, T15 (release), T16 |
| `tests/webui/test_webui_trace.py` | New: T12 to T14, T15 (disposition) |
| `tests/webui/test_webui_screens.py` | Expected screen list extended by Settings |
| `dev/reports/report-3da86f31-webui-settings.md` | This report |
| `dev/prompt/prompt-3da86f31-webui-settings.md` | Moved to `dev/prompt/closed/` |

The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (`python3 -m pytest tests/engine tests/webui tests/core -q`):

| Run | Commit | Passed | Skipped | Failed |
|---|---|---|---|---|
| Baseline | `ee892d1`, clean clone | 1780 | 2 | 0 |
| Final | `74ab645`, clean clone | 2013 | 2 | 0 |

**Tests of the prompt:**

| Test | File | Result |
|---|---|---|
| T1 to T6 | `test_webui_config_writer_settings.py` | Pass |
| T7 to T11 | `test_webui_settings.py`; the routes of FR-05 in `test_webui_trace.py` | Pass |
| T12 to T14 | `test_webui_trace.py` | Pass |
| T15 | `test_webui_trace.py` (disposition), `test_webui_settings.py` (release) | Pass |
| T16 | `test_webui_settings.py` | Pass |

**Mutations** (each in its own clone of `74ab645`, full suite, not committed):

| Mutation | Failed tests | Which |
|---|---|---|
| M1 comparison with the intended configuration removed | 2 | T4, and G7 of an earlier change; not T1 to T3 (§5.0 item 3) |
| M2 `apply_many` stops at the first refusal | 2 | T4 (and T11) |
| M3 revision check removed | 1 | T5 |
| M4 comments inside a list dropped silently | 7 | T3 (and T4, T11) |
| M5 `validate` returns the first error only | 3 | T7 (and T10, T11) |
| M6 engine-run check of role changes removed | 2 | T11 |
| M7 reasoning rendered | 1 | T12 |
| M8 session removed before the comparison | 4 | T14 (and T13) |
| M9 session of an open item accepted | 2 | T13 (and the test of `GET /data`) |
| M10 fence fixed at three backticks | 4 | T12 |
| M11 command built without quoting | 2 | T15 |

**Smoke** (headless Chromium, 1440 × 1000, stub providers and stub orchestrator, server on 127.0.0.1):

| Step | Observed | Result |
|---|---|---|
| S1 | A loop value, a gate and a readable path changed in three tabs; the draft is kept after a visit to the Dashboard; one write; only the three values differ, comments intact | Pass |
| S2 | Two invalid values are listed with their tabs; the file is unchanged; Discard restores the values | Pass |
| S3 | An outside change appears, the draft's change is kept with the notice; nothing is redrawn while a field has the focus; a Save at that moment is refused (stale revision) and keeps the draft, the Save after it writes both | Pass |
| S4 | A target added, renamed and removed; the Tests screen offers it each time as saved | Pass |
| S5 | One session, then all, rendered after a confirmation; three files; the sessions are gone from the chat list; the open one gave way to the Project session | Pass |
| S6 | Release without and with a framework path in a folder with a space; Copy gives the quoted command; tips off and on, with the same state on the Help screen | Pass |

Every control of the ten tabs had a tip. The console showed only the browser's lines for the expected 400, 404 and 409 answers.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

No requirement was left out.

**Process**

1. Commit `7d54872` (FR-04) was pushed with one failing test, `test_h5_every_data_tip_id_is_in_the_catalogue`. The help texts were still missing. `74ab645` (FR-07) mends it. All other commits were pushed with a passing suite.

**Conflict with an existing test**

2. `test_h8_web_gui_guide_sections_and_examples` requires the words "as designed" and "batch B" in guide §13.0, while FR-07 asks for the delivered screen. The test is unchanged. The section says that the screen was delivered with batch B2, as designed.

**Writer and validation (FR-01 to FR-03)**

3. Mutation M1 is found by T4, not by T1 to T3 as the prompt expects. The placing rules already refuse every layout of T3, so the comparison is a second barrier; T4 has the case that only the comparison refuses.
4. A combined refusal has status 400 only when all its reasons are 400, else 409.
5. `changed: true` is also given when the file changes during the write, not only for a stale revision.
6. Quoted child keys are refused like quoted parents. Comments and anchors elsewhere under the same parent are no reason to refuse. Flow lists over several lines are supported.
7. The loop defaults are texts: "required" for `max_iterations`, "same as max_iterations" for `phase_max_iterations`, "no limit" for `phase_duration_minutes`.
8. The rule on control characters applies to changed texts only. An existing command written as a block scalar would otherwise block every save.
9. A changed locked field is an error; an unchanged one is not checked.
10. A role or the planner without a model is an error. Readable paths are compared for duplicates after the trailing slash is normalised.
11. Removals come last in the change list, so that no parent is emptied while something is still added to it.
12. A null value in the file counts as absent.

**Rendering (FR-05)**

13. An index entry whose session file is gone is refused as "not found", so that a finished rendering is not replaced by an empty one.
14. Unreadable lines of a session file are not rendered; the document names their number.
15. A session with an event of an unexpected shape is refused and kept.
16. An approval shows the output of `approve.py`, because the chat stores no commit hash with it. The hash is shown for accepted commit proposals.
17. Proposals edited by the operator and review cards have the speaker Operator; errors have the speaker Planner.
18. Rendering the Project session is refused with the existing text "The Project session cannot be archived or deleted".
19. `chat.js` was changed: without it, the chat showed an error for a session rendered while open.

**Screen (FR-04, FR-06, FR-07)**

20. Save uses `fetch` in the screen itself, because `api.post` passes on the error text only and `app.js` is not in the file list.
21. Number fields are text fields. A browser's number field reports an invalid entry as empty, which would hide the error.
22. While a field has the focus, an outside change is neither loaded nor drawn; both follow when the field is left.
23. A list with an entry that contains a comma is shown but not editable, because the field separates entries by commas.
24. `timeout_seconds` of a test target is kept but not shown, as in the prototype.
25. The home folder `~` in the framework path is expanded in the command, since it has no meaning inside quotes.
26. The help entry `settings.locked` covers all locked fields.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Not fixed in this change.

1. A project whose worker or reviewer uses a provider of kind `anthropic` cannot save any setting on this screen, although the engine accepts that kind; T9 specifies the error.
2. The same holds for a project without a planner, and for a framework path on a volume that is not mounted.
3. `webui:` without a value makes a planner change fail with "has no value".
4. The planner's model is always in the model list, even when its provider does not offer it, so validation accepts it.
5. A provider name that contains "/" cannot be selected.
6. A rendered session contains what the operator typed; a key typed into a message is not recognised or removed.
7. After an index rebuild a session's created time can differ slightly, so an interrupted rendering may leave a second, numbered file.
8. `guide-webui.md` §7.0 and §10.0 still say that Task register and Audits come with batch B1; an existing test requires these words.
9. When the file changes while a field has the focus, the first Save is refused and a second one is needed (seen in S3).
10. `app.js` does not pass the `errors` list of a refused request to the screens.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/pensive-lamport-3uwy7o`; starting commit of this prompt `ee892d1` (merge of `origin/main`).

| Commit | Content |
|---|---|
| `233f723` | FR-01 |
| `932abc0` | FR-02 |
| `a12cb11` | FR-03 |
| `5556596` | FR-05 |
| `e5b8485` | FR-06 |
| `7d54872` | FR-04 |
| `74ab645` | FR-07 |
| Closing commit | This report and the prompt move |

The branch is pushed. It is not merged, and no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
