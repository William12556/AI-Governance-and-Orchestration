Created: 2026 December 22

# Implementation Report: Remediation of RC1 Batch B1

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

prompt-6a18c2a1 (change-6a18c2a1) is implemented. All six requirements are done, each with its own commit.

- **FR-01:** the help catalogue has entries for Task register and Audits, in navigation order, with a text for every control of the two screens.
- **FR-02:** only a disposition block below the marker `<!-- aigo-gui: recorded dispositions -->` counts. The engine removes the marker from an auditor's report when it archives it. An unmarked block is ignored, reported as a warning above the findings, and left in the file.
- **FR-03:** every finding heading of an engine report is listed. A block is skipped only when it says "No findings" and has no field. Missing severity gives `unknown`, a missing location `(no location)`.
- **FR-04:** an audit run whose task is no T03 prompt writes in the state folder only.
- **FR-05:** the model chosen in Start audit is recorded in the session and replaces the model of the planner's audit index proposal. Accept clears the request.
- **FR-06:** without `task_register` rules, `GET /api/tasks/` writes nothing.
- **Result:** final full suite 1780 passed, 2 skipped, 0 failed. A1 to A10 pass, K1 to K8 each fail their tests and no others, smoke S1 to S3 pass. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/help-catalogue.yaml` | Screens `tasks` and `audits`, 13 and 9 control texts (FR-01) |
| `ai/core/src/scope.py` | Constant `DISPOSITIONS_MARKER` (FR-02) |
| `ai/engine/src/orchestrator.py` | `_archive_report` removes the marker (FR-02); write scope of audit runs (FR-04) |
| `ai/webui/src/services/audits.py` | Marker rule, warnings (FR-02); finding parser (FR-03) |
| `ai/webui/src/plugins/audits/screen.js` | Warnings above the findings (FR-02) |
| `ai/webui/src/chat/runner.py`, `sessions.py` | `audit_request`: record, apply, clear (FR-05) |
| `ai/webui/src/services/tasks.py` | Facts applied only with rules (FR-06) |
| `tests/webui/test_webui_b1_remediation.py` | New: A1, A4 to A10 |
| `tests/engine/test_audit_run_scope.py` | New: A2, A3, the archive part of A5 |
| `dev/reports/report-6a18c2a1-webui-b1-remediation.md` | This report |
| `dev/prompt/prompt-6a18c2a1-webui-b1-remediation.md` | Moved to `dev/prompt/closed/` |

No existing test was changed. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (`python3 -m pytest tests/engine tests/webui tests/core -q`):

| Run | Commit | Passed | Skipped | Failed |
|---|---|---|---|---|
| Baseline | `a7ef449` | 1712 | 2 | 1 (`test_h5_every_screen_has_a_catalogue_entry`, the defect of FR-01) |
| Final | `6e75d6a`, clean clone | 1780 | 2 | 0 |

**Tests of the prompt:**

| Test | File | Result |
|---|---|---|
| A1 | `test_webui_b1_remediation.py`, `test_webui_help.py` | Pass |
| A2, A3 | `test_audit_run_scope.py` | Pass |
| A4 | `test_webui_b1_remediation.py` | Pass |
| A5 | `test_audit_run_scope.py` (archive), `test_webui_b1_remediation.py` (archive, then GUI) | Pass |
| A6 to A10 | `test_webui_b1_remediation.py` | Pass |

**Mutations** (each in its own clone of `6e75d6a`, full suite, not committed):

| Mutation | Failed tests | Expected test fails | Other tests fail |
|---|---|---|---|
| K1 catalogue entry of Audits removed | 2 | A1 | No |
| K2 audit scope rule removed | 3 | A2 (and A3, inline text) | No |
| K3 marker not required | 9 | A4 (and A5) | No |
| K4 marker not removed from the archive | 6 | A5 | No |
| K5 "No findings" always skips the block | 7 | A7 | No |
| K6 the planner's model wins | 5 | A8 | No |
| K7 facts written without rules | 1 | A9 | No |
| K8 symlink check of `report_path` removed | 2 | A10 | No |

**Smoke** (headless Chromium, 1440 × 900, stub planner and stub orchestrator, server on 127.0.0.1):

| Step | Observed | Result |
|---|---|---|
| S1 | Help buttons open `#g-70-task-register` and `#g-100-audits`; Close audit shows its tip | Pass |
| S2 | The warning stands above the findings; Close audit is disabled with F-1 and F-2 open and enabled after both dispositions; the closed report has one marker and keeps the unmarked block | Pass |
| S3 | The stub planner omits the model; the card shows `model: big-model`; the run log shows worker and reviewer `local:big-model` and recipe set `audit` | Pass |

The browser console showed no errors.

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

1. **Marked block that is not last (FR-02).** It is not read, gives no warning and stays in place. The next disposition appends a new block at the end, so the file then holds two markers; only the last counts.
2. **Search for blocks (FR-02).** Every YAML fence is tried as a start, so that an unclosed fence earlier in the auditor's text cannot hide the recorded block.
3. **Location outside a block (FR-03).** A field line after a heading without `::` that has a Location field gives `(no location), <location>`. This follows the existing concatenation rule.
4. **Clearing the request (FR-05).** Accept clears `audit_request` only when the accepted index has the same target.
5. **No model chosen (FR-05).** The planner's model is dropped and the proposal carries none.
6. **Recording (FR-05).** `audit_request` is written in the prepare step of `start()`, directly before the message, so that a refused request records nothing.
7. **Control ids (FR-01).** The reason field of a finding has the id `audits.text`, because the derived id would depend on the finding. The register's reason field has three ids, one per action.
8. **`scope.py` docstring.** Its sentence on free-text tasks does not name the audit exception of FR-04, since the prompt allows only the constant in that file.
9. **Test layout.** A5 is split over both new test files. The new tests import helpers from `test_webui_audits.py` and `test_webui_c2_remediation.py`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Not fixed in this change.

1. Security relevant: when a finding block repeats its field keys, the last values win, so a second finding under one heading hides the first (tested: high, then low, lists only the low one).
2. The counts column of the report table shows the five known severities only; a report with only `unknown` findings shows "none".
3. An archived report that is not valid UTF-8 is not listed in the GUI.
4. A loop run with a free-text task and without audit recipes keeps project-root containment, so its worker can still write archived reports, marker included.
5. Dispositions that the GUI recorded before this change have no marker and must be recorded again.
6. The chat card shows the model only inside the collapsed "Proposed fields and groups".
7. The test `rules is not None` inside `_apply_facts` of `services/tasks.py` is now redundant.
8. `guide-webui.md` §7.0 and §10.0 still say that the two screens come with batch B1.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/pensive-lamport-3uwy7o`; starting commit `a7ef449`.

| Commit | Content |
|---|---|
| `6b7fb7b` | FR-01 |
| `d337264` | FR-04 |
| `9dfb93c` | FR-02 |
| `2a71de5` | FR-03 |
| `0213cf6` | FR-05 |
| `6e75d6a` | FR-06, test A10 |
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
