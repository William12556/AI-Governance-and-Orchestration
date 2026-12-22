Created: 2026 December 22

# Implementation Report: RC1 Hardening, Screens and Documents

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

prompt-a4efecdd (change-a4efecdd) is implemented, with the extension of 2026-12-22 (FR-09, and the changed loop of `test_h8`). All nine requirements are done; no finding was left out. One part of a finding had been fixed before (§5.0 item 18).

- **Result:** final full suite 2204 passed, 2 skipped, 0 failed. P1 to P13 pass, Q1 to Q9 each fail their tests, smoke S1 to S4 pass. Both checkers report 0 errors.

**Findings:**

| Finding | Subject | Requirement | State |
|---|---|---|---|
| LC6-01 | The open Settings drawer covers Send | FR-01 | Closed |
| audit-9d647a8e F-03 | Version-history rows reworded | FR-07 | Closed: eleven rows restored |
| audit-9d647a8e F-04 | Chips without tips | FR-03 | Closed |
| audit-9d647a8e F-05 | Links do not select the run | FR-02 | Closed |
| audit-9d647a8e F-06 | `.gitignore` names the former monitor's files | FR-07 | Closed |
| audit-9d647a8e F-08 | UUID matched as a substring | FR-06 | Closed |
| audit-9d647a8e O-03 | No note on downstream leftovers | FR-07 | Closed |
| audit-9d647a8e O-04 | Versions created by a merge are unknown to `propagate.sh` | FR-08 | Closed |
| audit-9d647a8e O-07 | Omissions in guide-webui.md | FR-07 | Closed (§13.0 already by change-3da86f31) |
| audit-250201d5 F-01 | An older test line replaces a newer one | FR-05 | Closed |
| audit-250201d5 F-04 | An unknown session resolves as success | FR-05 | Closed |
| audit-c33c9452 F-08 | Unbounded buffers, screens | FR-04 | Closed |
| audit-c33c9452 F-09 | Test plan card missing | FR-04 | Closed |
| audit-c33c9452 O-02 | Output before the start answer is lost | FR-04 | Closed |
| audit-af917615 O-01 | Guide and links name undelivered screens | FR-02, FR-07 | Closed |
| audit-af917615 O-02 | Generic card text of three proposal kinds | FR-05 | Closed |
| audit-4ada53af O-01 | Reset list of the engine guide is wrong | FR-07 | Closed |
| audit-4ada53af O-02 | `engine_control` functions not described | FR-07 | Closed |
| report-6a18c2a1 §6.0 item 6 | The auditor model is hidden on the card | FR-05 | Closed |
| report-3da86f31 §6.0 items 1 and 2 | Unchanged roles, planner and framework path stop a save | FR-09 | Closed; an unset worker or reviewer still stops it (§5.0 item 14) |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/static/chat.js`, `app.css` | Message area with the drawer (FR-01); sequence number, `openSession`, card titles (FR-05) |
| `ai/webui/src/plugins/engine/screen.js`, `tests/screen.js`, `audits/screen.js` | Selection by link (FR-02); tips (FR-03); Tests: plan card, early output, line limit (FR-04) |
| `ai/webui/src/plugins/dashboard/screen.js`, `docs/screen.js`, `tasks/screen.js` | Tips (FR-03) |
| `ai/webui/src/plugins/items/screen.js` | Links (FR-02); tips (FR-03) |
| `ai/webui/src/plugins/logs/screen.js` | Line limit (FR-04) |
| `ai/webui/src/plugins/tests/routes.py` | `plan` with path, type and status (FR-04) |
| `ai/webui/src/help-catalogue.yaml` | Texts (FR-02 to FR-04) |
| `ai/webui/src/services/items.py` | `names_uuid` (FR-06) |
| `ai/webui/src/services/settings.py`, `chat/runner.py`, `plugins/settings/screen.js` | Notes in place of errors (FR-09) |
| `bin/propagate.sh` | Versions created by a merge (FR-08) |
| `.gitignore` | Two entries and their comment removed (FR-07) |
| `ai/webui/doc/guide-webui.md`, `ai/engine/doc/guide-engine-operations.md`, `ai/core/README.md`, `ai/webui/src/plugins/README.md`, `docs/guide-install.md` | FR-07, each with a version row |
| `tests/webui/test_webui_hardening_screens.py`, `tests/engine/test_propagate_merge_blobs.py` | New: P1 to P9 and P11 to P13; P10 |
| `tests/webui/test_webui_settings.py`, `tests/webui/test_webui_help.py`, `tests/engine/test_overwatch_removed.py` | The three exceptions the prompt names |

**Restored version-history rows** (text of `56a3fe5^`, the parent of the first commit of change-9d647a8e, word for word):

| File | Rows |
|---|---|
| `ai/governance/software-engineering/governance.md` | 11.0, 12.5 |
| `ai/governance/software-engineering/primer.md` | 0.15, 0.20 |
| `docs/claude/primer.md` | 0.15, 0.20 |
| `docs/guide-orchestration.md` | 1.1, 1.4, 1.6 |
| `CLAUDE.md` | 0.9 |
| `README.md` | 4.1 |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (clean clone, `tests/engine tests/webui tests/core`):

| Run | Commit | Passed | Skipped | Failed |
|---|---|---|---|---|
| Baseline | `e457242` | 2136 | 2 | 0 |
| Final | `55cb2f8` | 2204 | 2 | 0 |

The two skips need a case-insensitive file system and a user other than root.

**Tests of the prompt:** P1 to P13 pass. In the suite P1 checks the layout rules only; its positions are measured in S1.

**Mutations** (each in its own clone, full suite, not committed):

| Mutation | Failed tests | Which |
|---|---|---|
| Q1 drawer positioned over the whole chat body | 1 | P1 |
| Q2 `params.run` ignored on Engine | 3 | P2 |
| Q3 parameter applied on every redraw | 3 | P2 |
| Q4 sequence number removed | 1 | P7 |
| Q5 substring matching | 2 | P9 |
| Q6 merges left out in `propagate.sh` | 2 | P10 |
| Q7 line limit removed | 2 | P6 |
| Q8 unchanged roles checked as errors | 6 | P13, `test_t9_roles` |
| Q9 changed roles not checked | 9 | P13, `test_t7_every_error_is_listed`, `test_t8_framework_path`, `test_t9_roles`, `test_t11_invalid` |

Q1 was also run in the headless browser: the drawer then covers Send in all eight measured combinations.

**Smoke** (headless Chromium, stub providers and stub orchestrator):

| Step | Observed | Result |
|---|---|---|
| S1 | 1280 × 700 and 900 × 600; Over/under at 15 % and 85 %, and Side by side; six lines in the composer: the drawer lies inside the message area, ends at the composer's upper edge, and the point in the middle of Send belongs to Send. Screenshots were taken for every combination and two were viewed in full | Pass |
| S2 | From the work item details, a run opens with its own log, a test run with its own output, an audit report in Audits, an audit index in Documents. After "Back to current run" a state event does not select the linked run again | Pass |
| S3 | Eleven screens: no console error, every visible control of the screen as it opens has a tip, the help button of the ten screens that have one opens the guide at the screen's own section | Pass |
| S4 | A message is sent and answered while the drawer is open | Pass |
| Edge cases | A second link while Engine, Tests or Audits is already shown selects the new target; a run whose log was deleted gives "Run … is no longer available" | Pass |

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

1. **FR-01:** the drawer covers messages only. An open drawer raises the minimum height of a low stacked chat region to 320 px, as far as the context panel's own minimum allows; the stored divider position does not change.
2. **FR-01:** in a narrow side layout the drawer is only as wide as the message area. Its head then wraps to two lines (`55cb2f8`, found in the smoke).
3. **FR-02:** a finished test run chosen by link or in the list stays shown while another run is active. A run of a work item that is not open is shown with a line that says so.
4. **FR-03:** the catalogue ids are `register.*` and `audit.*`, not `tasks.*` and `audits.*`, because an existing test fixes the exact set of the latter.
5. **FR-03:** texts for audit, register, item and closed-document states were added as well. A gate result (such as PASS in the gate table) is not read as an engine state and has no tip.
6. **FR-04:** at the end of a test run the longer of the view and the stored record is kept, because the record holds 2000 lines only. In Logs an unfinished last line counts within the 10000.
7. **FR-04:** `plugins/tests/routes.py` delivers the plan's path, type and status.
8. **FR-05:** `openSession` rejects with the server's text. A session that is listed but cannot be loaded is still opened, and a message is still sent to it.
9. **FR-05:** the second line of the three new card kinds shows only the proposal id; the target stands in the title.
10. **FR-08:** `--diff-merges=separate` is used, with `-m` as the fallback for a git that does not know it.
11. **FR-07:** `docs/guide-install.md` describes the monitor's leftovers without its name ("named after the monitor"), because the name check still covers the text outside version histories.
12. **FR-07:** the restored rows are compared with text in the test file, not with git, because a clone may lack the history.
13. **FR-07:** rows of `plugins/README.md` that were outdated beyond the routes (`items`, `docs`, `git`) were corrected too.
14. **FR-09:** an unset worker or reviewer stays an error although unchanged. The requirement does not list it, and an existing test (`test_t10_values_of_a_wrong_type_are_locked`) requires the error.
15. **FR-09:** the notes stay through the reload that follows the save itself. They end with the next edit, a changed file or opening the screen again. The answer has `notes` also when nothing had to be saved.
16. **Commit `b71d794`** (FR-03) contained two failing existing tests; `8430aca` fixed it. Only both together were pushed.
17. **Order:** the prompt was extended while FR-04 was done; `origin/main` was merged once, in `389ae44`.
18. **audit-9d647a8e O-07:** its §13.0 part was already done by change-3da86f31: the table there says that tips apply at once and that Release compares with the clone at the framework path. Only the sentence of FR-09 was added.
19. **Files:** `chat-settings.js` needed no change, although the prompt lists it.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Not fixed in this change.

1. With the drawer closed, a stacked chat region at 15 % is too low for its composer, which is then cut off at the bottom (as before).
2. In a window of 900 × 600, Over/under, the open drawer is 66 px high and must be scrolled.
3. The number of lines that the server left out of a stored test record (above 2000) is not shown.
4. Output that arrives between the overview answer and its display, when the Tests screen is opened during a run, can still be missed until the run ends.
5. The provider status chip in Settings and the gate results on Engine have no tip.
6. When the Web GUI guide is missing in a project, the help button opens another guide.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/pensive-lamport-3uwy7o`; starting commit of this prompt `e457242`.

| Commit | Content |
|---|---|
| `2bd32a5` | FR-01 |
| `8234935` | FR-02 |
| `b71d794`, `8430aca` | FR-03 |
| `54e31d0` | FR-04 |
| `389ae44` | Merge of `origin/main` (`bda812c`, extension of the prompt) |
| `57b9f9f` | FR-05 |
| `c9f56a8` | FR-06 |
| `2d3437c` | FR-08 |
| `8452e95` | FR-09 |
| `f46affe` | FR-07 |
| `55cb2f8` | FR-01: the drawer's head wraps |
| Closing commit | This report and the prompt move |

The branch is pushed. It is not merged into `main`, and no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
