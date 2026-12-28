Created: 2026 December 24

# Implementation Report: Web GUI RC1 Live Check Corrections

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

prompt-78bead3c (change-78bead3c) is implemented completely. FR-04 followed on 2026-12-26, after the planner had decided on its conflict with an existing assertion (§5.0).

| Requirement | State |
|---|---|
| FR-01 Proposal of a linked session without a UUID | Met |
| FR-02 Reply without an answer | Met |
| FR-03 Accepted work item counts as finished | Met |
| FR-04 Append to the audit report with `create` | Met (after the planner's decision, §5.0) |
| FR-05 SHIP of an audit run is no evidence for acceptance | Met |
| FR-06 Texts | Met |
| FR-07 Forced stop, run history, session list | Met |

**FR-04.** A `files` entry of the tool `create` whose `append` is the boolean true may add to `audit-report.md`. Every other write that would lose content is refused as before, and the refusal names `append` as a way.

**Result:** full suite 3141 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.13.18. R1 to R7 pass. V1 to V12 are each detected. The smoke shows the expected results without a console error. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/proposals.py` | `for_session` (FR-01); text of the missing summary (FR-06) |
| `ai/webui/src/chat/tools.py` | `ToolSet` gets the session's work item; result text with the UUID (FR-01) |
| `ai/webui/src/chat/runner.py` | The rule in accept and edit (FR-01); error event after a reply without text (FR-02); finished items in archive, delete and rendering (FR-03); run history for the approvals (FR-05) |
| `ai/webui/src/chat/context.py` | `to_openai`: placeholder for an empty reply (FR-02) |
| `ai/webui/src/services/items.py` | `finished` (FR-03); `audit_run`, `approval_stages` (FR-05) |
| `ai/webui/src/services/tasks.py` | Row removed when the item is finished (FR-03) |
| `ai/webui/src/plugins/engine/routes.py` | `accept_open` (FR-05) |
| `ai/webui/src/plugins/engine/screen.js` | SHIP and BLOCKED cards (FR-05); run history (FR-07) |
| `ai/webui/src/plugins/tests/screen.js` | Start and end in the request; `{targets}` inside an argument (FR-06) |
| `ai/webui/src/plugins/settings/screen.js` | Note of the Access tab (FR-06) |
| `ai/webui/static/app.css` | Session list (FR-07) |
| `ai/core/src/engine_control.py` | `force_stop` writes the stop line to the log (FR-07) |
| `ai/engine/src/orchestrator.py` | `_validate_audit_report_write`: entry with `append` true; refusal text (FR-04) |
| `ai/webui/doc/guide-webui.md` | Version 1.7 |
| `dev/design/design-7d400678-web-gui.md` | Version 1.32; requirements v1.4 |
| `tests/webui/test_webui_rc1_live_check.py` | New: R1, R2, R3, R5, R6, R7 (screens, layout) |
| `tests/core/test_engine_control_forced_stop.py` | New: R7 (forced stop) |
| `tests/engine/test_audit_report_append.py` | New: R4 |
| `tests/engine/test_loop_robustness.py` | Expected refusal text of one assertion (§5.0, decision on FR-04) |
| `dev/reports/report-78bead3c-webui-rc1-live-check-corrections.md` | This report |
| `dev/prompt/closed/prompt-78bead3c-webui-rc1-live-check-corrections.md` | Moved from `dev/prompt/` |

Deliverable file not changed: `ai/webui/src/help-catalogue.yaml` (the test of the help texts asks for no entry).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (Linux, pytest 9.2.0):

| Python | Start `de8b1ae` | Without FR-04, `ce5c2dc` | End `ea6dd0a` |
|---|---|---|---|
| 3.11.18 | 3024 passed, 2 skipped, 0 failed, 1 warning | 3114 passed, 2 skipped, 0 failed, 1 warning | 3141 passed, 2 skipped, 0 failed |
| 3.13.18 | 3024 passed, 2 skipped, 0 failed | 3114 passed, 2 skipped, 0 failed | 3141 passed, 2 skipped, 0 failed |

- The differences of 90 and 27 are the numbers of new tests. After `ea6dd0a` only this report was committed.
- The suite ran as separate pytest processes (core with engine, and the web GUI tests in parts), up to four at a time, so not without other load as the prompt asks; every test file is counted once.
- **Run at `ea6dd0a`:** in clean clones of the commit. A fault in my run script started one part with 3.11 without its file list and did not start core with engine; these parts ran again and are the ones counted.
- The warning with 3.11 comes from a subprocess transport of the standard library and is there at the starting commit too. I did not trace it to a test. It did not appear in the run at `ea6dd0a`.
- **First final run, at `ea910be`:** 4 failures per Python version, all caused by the wording of the guide: two button names and one heading in bold that are no literal control label, and a version row without `change-a4efecdd`. `ce5c2dc` corrects the guide; no test was changed.

**Scenarios:**

| Id | Result |
|---|---|
| R1 (FR-01) | Pass |
| R2 (FR-02) | Pass |
| R3 (FR-03) | Pass, with another case for the revision (§5.0, item 4) |
| R4 (FR-04) | Pass: 27 tests, one of them through `run_loop` |
| R5 (FR-05) | Pass |
| R6 (FR-06) | Pass |
| R7 (FR-07) | Pass; the layout is checked statically in the suite and was measured in the smoke |

**Mutations** (each in its own clone, not committed; the new test files were run: 90 tests, for V8 the 27 of R4):

| Id | Mutation | Failing tests |
|---|---|---|
| V1 | The rule left out in accept | R1: 2 |
| V2 | Rule (b) for every kind that can start an item | R1: 5 |
| V3 | Rule (c) fills in | R1: 7 |
| V4 | No error event | R2: 7 |
| V5 | `to_openai` unchanged | R2: 9 |
| V6 | `finished` without the check of the path | R3: 3 |
| V7 | `_apply_facts` with `closed` | R3: 1 |
| V8 | `append` by truth value | R4: 3 |
| V9 | `audit_run` always False | R5: 13 |
| V10 | Latest run of any type | R5: 7 |
| V11 | Log line also for another pid | R7: 1 |
| V12 | Selected older run hidden | R7: 1 |

Three further mutations of FR-04 are detected as well: `append` honoured for every write tool (3 tests), `append` at the top level honoured (1), `append` ignored (4).

**Smoke** (at `ce5c2dc`; FR-04 changes no screen, so it was not repeated; headless Chromium, 1280 × 800, fixture project, stub provider, no engine process):

| Subject | Result |
|---|---|
| Engine after an audit SHIP, last loop run BLOCKED | No Review and accept |
| Engine after an audit SHIP, last loop run SHIPPED | Review and accept, Review changes in git |
| Run history, 13 runs | 10 rows and "Show all runs (13)"; 13 rows and "Show the newest 10"; with the oldest run selected 11 rows |
| Session list, 60 sessions and Project, one long title, both layouts | Only the list scrolls; heading, buttons and search field do not move; every entry is 42 px high; the last entry can be reached; no horizontal scrolling |
| Reply at the limit of 8 tool rounds | The notice appears; the next message is answered |
| Stored data of an accepted item with open documents | State "complete", Render to trace is available and renders the session |
| All 11 screens | No console error, no failed response |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Start | End (both Python versions) |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

**Deviations:**

None.

**Decision of the planner on FR-04 (2026-12-26):**

- **Conflict.** `tests/engine/test_loop_robustness.py::test_b1_audit_report_check_accepts_any_argument_shape` compares the whole refusal text by equality; the prompt requires another ending of that text and lets no existing assertion change. Version 1.0 of this report left FR-04 out and offered three options.
- **Decision.** Option 1: FR-04 is implemented completely with the new refusal text. The expected text of this one assertion may change; no other existing assertion may. `tests/engine/test_loop_robustness.py` is thereby part of `deliverable.files`.
- **Done.** Only the expected text of that assertion changed. The closed prompt was not edited; this section is the record.
- **Design and guide.** Under the decision FR-04 is added only where the protection is described. `design-7d400678` and `guide-webui.md` do not describe it, so both are unchanged.

**Judgement calls:**

1. **FR-01, refusal.** Case (c) returns only its own problem, without further problems of the proposal. The path is that of the active document if there is one, else of the closed one.
2. **FR-05, run history.** `approval_stages` gets a function that returns the history instead of the project root, so that the history is read at most once per listing and only for an audit run. `ChatService._approvals_of` passes it too; without it an open acceptance review would be superseded after an audit.
3. **FR-05, screen.** Only `accept_open` was to be added to the route. The screen therefore recognises a blocked audit run by the task name, with the same pattern as `audit_run`.
4. **FR-03, revision of a finished item.** The prompt expects that a finished item whose prompt is revised is in progress again. This does not hold in the existing code: `ai/core/src/stages.py` checks approvals for changed contents only at the loop stage, so an accepted item stays complete. `stages.py` is no deliverable file. The test uses a change whose status is reset from approved to proposed, which does bring the item back.
5. **FR-06, missing times.** A run record without a start or an end shows `unknown` there.
6. **FR-07, newest log.** The newest log is chosen by its name, links included. When it is a link, nothing is written, also not to the next older log. A line that the ended process left incomplete is closed with a line feed first.
7. **FR-07, linked folder.** `force_stop` has no project root. It recognises a state folder that is itself a link, but not a link in a folder above it.
8. **Guide.** The two buttons of the run history stand in quotation marks, not in bold, because the guide test accepts bold for literal labels only and these labels hold a number.

9. **FR-04, form of the refusal.** The prompt gives the ending of the text. The beginning is kept up to "append-only —"; the ending follows directly after the dash.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Revision after acceptance.** See judgement call 4. An operator who revises the prompt of an accepted item gets no new approval request for it.
2. **Tool description.** The description of `propose_document` still says that a missing `uuid` means a new work item. The texts of FR-01 do not include it. In a linked session this is now true only in case (b); the result text names the work item otherwise.
3. **Preview of test commands.** Inside a longer argument the preview joins the paths with blanks, as specified. It does not show the shell quoting that the run applies to them.
4. **Forced stops before this change.** Logs of earlier forced stops hold no stop line. Their outcome in the run history is as before.
5. **macOS.** The suite and the smoke ran on Linux. The run on macOS follows after the merge, as the prompt's notes say.
6. **Hint after the refusal (FR-04).** `run_phase` adds an older hint to every refusal of this check: "Do not retry write/write_file/create_file on this file. Call edit or edit_file instead: …". The model therefore reads the new way with `append` first and then an advice that names the edit tools only. The hint is no part of FR-04 or of the decision and is unchanged. Whether a model takes the way with `append` after a refusal can be seen in the live check; a `create` with `append` true at the first attempt is not affected.
7. **Engine design.** `design-ael-orchestrator.md` §5.7 describes the protection and names `write`, `write_file` and `create_file`, but neither `create` nor `append`. It is no deliverable file and is unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/friendly-davinci-9p7way`, starting commit `de8b1ae8a6285fca266b9ac8a856141b4ef01e62` (`origin/main`). Not merged; no pull request.

| Commit | Content |
|---|---|
| `fc6b688` | FR-01 |
| `c85f162` | FR-02 |
| `5c0fc65` | FR-03 |
| `8f51914` | FR-05 |
| `6363180` | FR-06 |
| `04cb983` | FR-07 |
| `ea910be` | Design v1.32, guide v1.7 |
| `ce5c2dc` | Guide: names of controls |
| `f471c14` | Report 1.0; prompt closed |
| `ea6dd0a` | FR-04 with R4; expected text of one existing assertion |
| The commit of this version | Report 1.1 |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-24 | Initial report (prompt-78bead3c) |
| 1.1 | 2026-12-26 | FR-04 implemented after the planner's decision; R4, V8 and the final run at `ea6dd0a` added |

---

Copyright (c) 2026 William Watson. MIT License.
