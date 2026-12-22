Created: 2026 December 22

# Implementation Report: RC1 Hardening, Services and Engine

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

prompt-a0ffeb1d (change-a0ffeb1d) is implemented. All eight requirements are done; no finding was left out.

- **Result:** final full suite 2136 passed, 2 skipped, 0 failed. H1 to H21 pass, N1 to N14 each fail their tests, smoke S1 to S4 pass. Both checkers report 0 errors.
- **macOS failures:** the cause is a different one than the issue assumes (§5.0 item 1). The eleven caplog failures were reproduced on Linux with an older pytest, and they are gone with the fixture. A run on macOS itself was not possible here.

**Findings of issue-a0ffeb1d:**

| Finding | Subject | Requirement | State |
|---|---|---|---|
| audit-6a770fc6 F-01 (security) | A readable path that is a link admits its target | FR-01 | Closed |
| audit-6a770fc6 F-02 | Log file replaced between check and open | FR-01 | Closed |
| audit-250201d5 F-02 (security) | A guide replaced by a link is read | FR-01 | Closed |
| audit-4ada53af F-03 | Stop in the first second of a run is discarded | FR-02 | Closed |
| audit-4ada53af F-04 | An ended run blocks Start and Reset | FR-02 | Closed |
| audit-4ada53af F-05 | Commit-first commits the proposed paths | FR-03 | Closed |
| audit-4ada53af F-06 | A failure after the commit loses its record | FR-03 | Closed |
| audit-4ada53af F-07 | History without message and diff | FR-04 | Closed |
| audit-4ada53af F-08 | Differing line numbers of a log | FR-05 | Closed |
| audit-4ada53af F-09 | An ssh question waits for the timeout | FR-04 | Closed |
| audit-4ada53af F-10 | "Push rejected" without a push | FR-04 | Closed (text) |
| audit-4ada53af F-11 | Trailer lines in a planner's message | FR-03 | Closed |
| audit-f7120c1b F-01 | `GIT_LITERAL_PATHSPECS` reaches hooks | FR-04 | Closed |
| audit-f7120c1b F-02 | `_validate_write_scope` without the protected set | FR-08 | Closed |
| audit-c33c9452 F-05 | Offset `²` gives 500 | FR-05 | Closed |
| audit-c33c9452 F-06 | Output held back in a quiet time | FR-05 | Closed |
| audit-c33c9452 F-07 | A failed first record blocks the runner | FR-05 | Closed |
| audit-c33c9452 F-08 | Unbounded buffers | FR-05 | Closed for the runner; the screens belong to prompt-a4efecdd |
| audit-c33c9452 F-11 | Engine start during a test run | FR-02 | Closed |
| audit-c33c9452 O-01 | Node ids refused as targets | FR-05 | Closed |
| audit-af917615 F-03 | A second session relinks a row | FR-06 | Closed |
| audit-af917615 F-04 | Audit start and engine start at once | FR-02 | Closed |
| audit-af917615 F-05 | Partial failure of dispositions and Close | FR-06 | Closed |
| audit-af917615 F-09 | Finding ids outside the pattern | FR-06 | Closed |
| audit-af917615 O-04 | Left-over audit index changes later runs | FR-02 | Closed: announced and confirmed, not refused |
| audit-af917615 O-07 | A row that is gone fails without notice | FR-06 | Closed |
| audit-af917615 D-07 | Private writer function used by the runner | FR-06 | Closed |
| report-6a18c2a1 §6.0 items 1 to 3 | Hidden findings of engine reports | FR-06 | Closed |
| macOS suite 2026-12-20 | Twelve failing tests | FR-07 | Causes removed; to be confirmed on macOS |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/logs.py` | `open_plain`, `plain_folder`; linked roots refused (FR-01) |
| `ai/webui/src/services/help.py`, `ai/webui/src/chat/tools.py` | Guides opened with `open_plain` (FR-01); tool text on trailers (FR-03) |
| `ai/core/src/engine_control.py` | `live_run` (FR-02); `log_lines` (FR-05) |
| `ai/engine/src/orchestrator.py` | STOP after the launch honoured (FR-02); `protected` (FR-08) |
| `ai/webui/src/plugins/engine/routes.py`, `screen.js` | Start under `writer.LOCK`, test run, audit index (FR-02); line numbers (FR-05) |
| `ai/webui/src/services/approvals.py`, `ai/webui/src/chat/runner.py`, `proposals.py` | Commit-first (FR-03); register row and dispositions (FR-06) |
| `ai/webui/src/services/git.py`, `status.py`, `plugins/git/routes.py`, `screen.js` | Pathspecs, ssh, text, history (FR-04) |
| `ai/webui/src/services/tests.py`, `plugins/logs/routes.py` | FR-05; `run_in_progress` (FR-02) |
| `ai/webui/src/services/audits.py`, `tasks.py`, `writer.py`, `plugins/audits/screen.js` | FR-06; start refusal (FR-02); readable paths (FR-01) |
| `ai/webui/src/help-catalogue.yaml`, `ai/webui/static/app.css` | History row (FR-04) |
| `tests/core/conftest.py`, `tests/engine/conftest.py`, `tests/webui/conftest.py` | Fixture `engine_logger_state` (FR-07) |
| `tests/webui/test_webui_layout_remediation.py` | The command of `test_d2_run_git_env` (FR-07) |
| `tests/webui/test_webui_git.py` | The one text named in the prompt (FR-04) |
| `tests/webui/test_webui_hardening_services.py`, `tests/engine/test_hardening_engine.py` | New: H1 to H21 |
| `dev/reports/report-a0ffeb1d-webui-hardening-services.md` | This report |
| `dev/prompt/prompt-a0ffeb1d-webui-hardening-services.md` | Moved to `dev/prompt/closed/` |

`ai/webui/static/chat.js` needed no change: a card already shows the warnings of its decision. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (clean clone, `tests/engine tests/webui tests/core`):

| Run | Commit | Passed | Skipped | Failed |
|---|---|---|---|---|
| Baseline | `b88fc92` | 2013 | 2 | 0 |
| Final | `b989917` | 2136 | 2 | 0 |
| Order webui, engine, core, one process | `8bd00c2` | 2136 | 2 | 0 |
| pytest 9.0.3 | `8bd00c2` | 2136 | 2 | 0 |

The two skips need a case-insensitive file system and a user other than root.

**Runs with a polluted logger** (`engine` left with `propagate` False and a handler):

| Run | Without the fixture | With the fixture |
|---|---|---|
| `tests/webui`, pytest 9.1.1 | 944 passed, 0 failed | not repeated: this version is not affected |
| The files that use caplog, pytest 9.0.3 | 11 failed, 47 passed | 163 passed, 0 failed (with the new test file) |
| `test_stages.py::test_engine_runs_the_bytes_it_checked`, then these files, pytest 9.0.3 | 11 failed, 49 passed | 165 passed, 0 failed (with the new test file) |

The first column was measured before the change. The eleven failures are exactly the eleven caplog failures of the macOS suite.

**Tests of the prompt:** H1 to H21 pass. H4, H5 (engine part) and FR-08 are in `test_hardening_engine.py`, the others in `test_webui_hardening_services.py`.

**Mutations** (each in its own clone, N1 and N2 of `2f322cb`, the others of `8bd00c2`; full suite, not committed):

| Mutation | Failed tests | Which |
|---|---|---|
| N1 lexical comparison of the root removed | 5 | H1 |
| N2 descriptor check removed | 5 | H2, H3 |
| N3 guides opened without the link check | 3 | H3 |
| N4 launch record ignored for STOP | 1 | H4 |
| N5 ended run ignored | 4 | H5 |
| N6 path comparison of commit-first removed | 3 | H8 |
| N7 decision recorded at the end | 2 | H9 |
| N8 paths passed without `:(literal)` | 6 | `test_s1_exclude_magic_path_commits_only_that_file`, `test_s2_glob_paths_are_literal_in_commit_and_diff`, H11 |
| N9 flush timer removed | 1 | H14 |
| N10 `splitlines` in the follower | 1 | H17 |
| N11 `link_locked` without the status check | 1 | H18 |
| N12 logger fixture removed | 4 | H20 |
| N13 last value of a repeated field wins | 2 | H21 |
| N14 a No findings line skips a block with other text | 3 | H21 |

N3 was first run with a blocking open; the test then waited forever on the named pipe, which is the defect itself. The result above is from a non-blocking open.

The two commits after `2f322cb` change only where the Git screen scrolls.

**Smoke** (headless Chromium, 1440 × 1000, stub providers and stub orchestrator; Reset is the real one):

| Step | Observed | Result |
|---|---|---|
| S1 | A history row by mouse and by Enter shows message and diff in the diff card; a file by mouse and by Enter shows its own diff again; the row has a tip | Pass |
| S2 | The note stands beside Start run; Start run asks, and a dismissed question starts nothing; after Reset the note is gone and a run starts without a question; Reset after the ended run is not refused | Pass |
| S3 | `tests/test_a.py::test_slow` runs alone (1 passed); its last line before a pause of 4 s was on the screen after 0.3 s; the engine does not start during the test run | Pass |
| S4 | A proposal with a wrong path is refused on the card with the missing and the excess path; nothing is committed and Accept stays available | Pass |

The console showed only the browser's lines for the expected 409 answers.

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

**Test isolation (FR-07)**

1. The issue assumes that live oMLX tests pollute the logger. No test of the suite needs oMLX. The cause is `test_stages.py::test_engine_runs_the_bytes_it_checked`, which runs the engine in the test process and leaves `propagate` False. pytest before 9.1 then gives an empty caplog; pytest 9.1 does not. The macOS environment therefore probably has an older pytest; `python3 -m pytest --version` there would confirm it.
2. H20 runs each `conftest.py` in a pytest process of its own, because the fixture hides the pollution from tests in the same process.

**Links (FR-01)**

3. A linked state folder, archive folder, readable path or `ai/` is listed as an error with its configuration key. An archive folder that links to a place outside the project now gives the link text instead of "outside the project".
4. A linked readable path is ignored for the items of an audit index too.
5. A file that is replaced by another regular file during the open is refused once; the next read succeeds.
6. A guide that is removed after discovery still gives the existing error 500.

**Engine runs (FR-02, FR-08)**

7. A STOP counts as given after the launch when `mcp-run.json` names the engine's own process, because `engine_control.start` removes older ones before the launch.
8. The refusal during a test run also applies to the start of an ad-hoc audit, which launches the same engine.
9. The note on the audit index is shown only while no run is live. During an audit run the file is in use.

**Commit-first (FR-03)**

10. The path check runs before the check whether the paths are still changed, so that a document committed meanwhile gives the new text. It runs again inside the lock.
11. The trailer rule also applies when the operator edits the planner's message on the card, since the GUI adds its trailer there as well. "Stand-by: mode" is refused, as H10 asks.
12. A timeout of approve.py is a failed approval, not an exception: Accept answers 200 as before, and the failed approval names the commit. An unexpected exception is answered with 500 and names it too.

**Git (FR-04)**

13. The four `GIT_*_PATHSPECS` variables of the operator's shell are not passed on. They would change the meaning of `:(literal)`.
14. A commit is found by its full hash as `/log` lists it; a shortened one gives 404.
15. For a merge git's own combined diff is shown. It is empty for a merge without conflicts, and a note says so.
16. A commit's diff above 200 KB is cut at a line end, with `truncated` and a notice. `diff()` replaces the text by a notice instead; the start of a commit is more useful.
17. The diff card scrolls into view when a commit is selected, because the history lies below it.

**Tests and logs (FR-05)**

18. The counts are updated with every line instead of being read from the kept lines. A summary followed by more than 2000 lines, for example of the collect step, is still found, as before.
19. `run_log` without `tail` returns Windows line ends as line feeds, as before; a lone carriage return now stays.

**Register and audits (FR-06)**

20. The opened sessions are recorded as events of a new type `opened`. A rendered session trace shows them as "Event of type opened", its form for types it does not know.
21. A recorded session that was deleted meanwhile is opened anew. Two Accepts at the same time open nothing twice; the second is answered with 409.
22. When the way back after a failed Close fails too, the message names the file that stayed in `closed/`.
23. For a report that is not valid UTF-8, "Create issue", a task entry with an audit reference and a dispositions proposal are refused as well, before a session is opened.
24. A block with two "- No findings." lines has more than one line and is listed as unknown, as the rule says.
25. The former name `writer._apply_locked` stays as an alias, because `test_webui_documents_proposals.py` wraps it.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Not fixed in this change.

1. The Engine screen's run history (`engine_control._log_files`) still reads logs in linked folders.
2. The Settings screen accepts a readable path that is a link; the Logs screen then reports it.
3. engine-mcp's `stop_engine` has its own check of the launch record and does not use `live_run`.
4. A T08 finding id with a space or more than 64 characters is listed but cannot get a disposition, so that audit cannot be closed in the GUI.
5. A field that a model writes twice within one finding now gives two findings.
6. A register `ai/task.md` that is not valid UTF-8 gives an error 500 instead of a named reason.
7. A selected row of the Git screen loses the keyboard focus, because the screen is rebuilt; this holds for files as before.
8. The placeholder of the Tests screen's targets field does not mention `<path>::<name>`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/pensive-lamport-3uwy7o`; starting commit of this prompt `b88fc92` (merge of `origin/main`).

| Commit | Content |
|---|---|
| `61fe4ec` | FR-07 |
| `b20ae43` | FR-01 |
| `cad833d` | FR-08 |
| `ef88977` | FR-02 |
| `fd852a2` | FR-03 |
| `bb6d362` | FR-04 |
| `9907054` | FR-05 |
| `2f322cb` | FR-06 |
| `8bd00c2`, `b989917` | FR-04: the diff card comes into view |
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
