# Implementation Report: Remediation of change-c33c9452, Tests and Logs Services

Created: 2026 December 20

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch, Starting Commit and Commits](#70-session-branch-starting-commit-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-6a770fc6 (change-6a770fc6, issue-6a770fc6) is implemented. It is the remediation round of change-c33c9452 for audit-c33c9452 F-01 to F-04.

- **FR-01 (F-01):** `services/tests.py` reads command output in chunks of 65,536 bytes (`READ_CHUNK`) through an incremental UTF-8 decoder. `LineSplitter` splits the text at `\n`, `\r` and `\r\n` and keeps the pending partial line between chunks. A line longer than 8,192 characters (`MAX_LINE`) is published and recorded cut to 8,192 characters plus ` [line cut]`, and the rest of that line is dropped. The pending text therefore never exceeds `MAX_LINE` plus one chunk. Any exception in `_command` other than `asyncio.CancelledError` ends the current process group (`_terminate()`), records the exit code and is raised to `_run`. `_run` sets status `error` with the message `<step>: <ExceptionType>: <first line>` and writes the record in the existing `finally` path. A run starts with status `running` and becomes `pass` only when every step completed with exit 0. An operator cancel keeps status `cancelled`.
- **FR-02 (F-02, security-relevant):** `services/logs.py` `_scan()` records the admitting root of each listed file. For pattern files this is the real path of `ai/` or of the readable path that admitted the pattern. For engine logs it is the real path of the state folder or of `loop.log_archive_dir`. A file is listed only when its resolved path lies inside the project and at or below its admitting root (`is_relative_to`). `read()` repeats both checks for the file it opens, using the root from the listing, and opens the resolved path. A link to a file below the same root stays allowed.
- **FR-03 (F-03, security-relevant):** `validate_targets` refuses an entry starting with `@` with `targets: <entry>: must not start with @` (400, field `targets`), next to the unchanged leading `-` check.
- **FR-04 (F-04, security-relevant):** a log pattern or readable path that contains `\` is listed in errors as `<key>: <value>: backslash not allowed` and is not used. `_segments` splits on `/` only.
- **Result:** the full suite gives 1598 passed and 4 skipped, with no failures (baseline: 1583 passed, 4 skipped). R1 to R6 pass, N1 to N6 each fail their tests, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/tests.py` | FR-01: `READ_CHUNK`, `MAX_LINE`, `CUT_MARK`, `cut()`, `LineSplitter`, `_problem()`, `Runner._pump()`; exception handling in `_command` and `_run`; initial status `running`; a `finally` guard that a run which did not complete never ends as `running` or `pass`. FR-03: `@` refusal in `validate_targets`. Module docstring gains a change-6a770fc6 paragraph |
| `ai/webui/src/services/logs.py` | FR-02: `_scan()` with admitting roots, `_admitted()`, `_real()`; `listing()` delegates to `_scan()`; `read()` checks the opened file against its admitting root and opens the resolved path. FR-04: backslash refusal in `_relative_problem`; `_segments` splits on `/` only. Module docstring gains a change-6a770fc6 paragraph |
| `tests/webui/test_webui_tests_service.py` | New tests R1 to R3 and R5 (11 cases); no existing assertion changed |
| `tests/webui/test_webui_logs.py` | New tests R4 and R6 (4 cases); no existing assertion changed |
| `dev/reports/report-6a770fc6-webui-tests-logs-remediation.md` | This report |
| `dev/prompt/closed/prompt-6a770fc6-webui-tests-logs-remediation.md` | Moved from `dev/prompt/` (`git mv`) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Environment:** Linux, Python 3.13.18, in a virtual environment with `ai/engine/requirements.txt`, `ai/webui/requirements.txt`, `ai/core/requirements.txt` and pytest installed (mcp 1.30.0, aiohttp 3.14.5, pytest 9.2.0). See O-01.

**Baseline** (`13d8ab3`, before any edit): `python3 -m pytest tests/engine tests/webui tests/core -q` gave 1583 passed, 4 skipped.

**Final** (`45c5b6f`): 1598 passed, 4 skipped, no failures. That is 15 new test cases, and the 1583 baseline tests still pass.

| Case | Test(s) | Result |
|---|---|---|
| R1 | `test_r1_long_output_line[run]`, `test_r1_long_output_line[prepare]`, `test_r1_line_splitter_bounds` | Pass. A 70,000-byte line, then `ok`, then exit 1. In run, the status is `fail` with `{"run": 1}`. In prepare, the status is `error` with `{"prepare": 1}`, the message `prepare: exit status 1`, and run not started. The line is recorded and published cut with ` [line cut]`, and `ok` is recorded. The process group (pid recorded by the command) is gone. The splitter's pending text stays at most `MAX_LINE` plus one chunk for a 655,360-character line |
| R2 | `test_r2_carriage_return_progress`, `test_r2_split_across_chunks_and_utf8`, `test_r2_utf8_across_read_chunks` | Pass. 20,000 `\r` progress updates (about 300 KB, no newline), then `done\r\n`: status `pass`, lines split at `\r`, `\r\n` gives no empty line. A `\r` and `\n` in different chunks count as one line end. A multi-byte character split across reads (`READ_CHUNK` = 1) is decoded whole |
| R3 | `test_r3_exception_during_a_command[error0]` (OSError), `[error1]` (RuntimeError), `test_r3_base_exception_never_ends_with_pass`, `test_r3_exception_before_the_process_starts` | Pass. The process's stdout raises on its second read while a command and its grandchild run. The status is `error` with `run: OSError: [Errno 5] Input/output error` or `run: RuntimeError: boom`, the exit code is recorded, collect is not run, and the process group is gone. The stored record matches, and the runner is idle and then runs again. An escaping `BaseException` gives a stored status `error` with `run: Abort: stop`. A `ValueError` from `create_subprocess_exec` gives `run: ValueError: bad argument` |
| R4 | `test_r4_links_stay_below_their_admitting_root`, `test_r4_read_checks_the_opened_file`, `test_r4_engine_log_in_archive_folder` | Pass. `logs/x.log -> ../.env` (git-ignored) and `ai/state/engine_1.LOG -> ../../.env` are not listed, and `read` refuses them. `ai/state/engine_2.LOG -> ../../logs/real.log` (another allowed root) is refused. `logs/y.log -> real.log` is listed and readable. A link swapped to `.env` after the listing is refused by `read`. A link out of the archive folder is not listed |
| R5 | `test_r5_targets_starting_with_at` | Pass. With the files `@args` and `args` present, `@args` gives 400 with field `targets` and `targets: @args: must not start with @`. `Runner.start` with `["args", "@args"]` starts nothing, and the marker command did not run |
| R6 | `test_r6_backslash_refused` | Pass. Pattern `logs\y.txt` and readable path `logs\` are both in errors, and the project-root file `logs\y.txt` is neither listed nor readable |

**Mutations** (not committed). Each was applied to its own copy of the working tree, then the full offline suite was run:

| Mutation | Failing tests |
|---|---|
| N1 `proc.stdout.readline()` (default limit) instead of the chunked read | `test_r1_long_output_line[run]`, `[prepare]`, `test_r2_carriage_return_progress`, `test_r3_exception_during_a_command[error0]`, `[error1]`, `test_r3_base_exception_never_ends_with_pass` |
| N2 exception handler of `_command` removed | `test_r3_exception_during_a_command[error0]`, `[error1]` |
| N3 initial status `pass` restored | `test_r3_base_exception_never_ends_with_pass`, `test_v3_collect_fails_after_pass` |
| N4 admitting-root check replaced by the project check (`_admitted` returns True) | `test_r4_links_stay_below_their_admitting_root`, `test_r4_read_checks_the_opened_file`, `test_r4_engine_log_in_archive_folder` |
| N5 `@` refusal removed | `test_r5_targets_starting_with_at` |
| N6 `_segments` splits on `\` again and the backslash refusal removed | `test_r6_backslash_refused` |

Under each mutation, only the listed tests failed; all other tests passed. N3 survived R3 in the first run (D-02). N1 and N2 were run again with the final code.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same pre-existing warnings) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

| ID | Deviation or judgement call | Reason |
|---|---|---|
| D-01 | R3's "create_subprocess_exec raising OSError after start is recorded" is implemented as a patched `create_subprocess_exec` that starts the real process and returns it with a stdout whose second read raises `OSError`. An `OSError` raised by `create_subprocess_exec` itself keeps the existing message `<step>: could not start: <reason>` | `test_v3_missing_executable_is_error` asserts `could not start` for that path, and no existing assertion may change. An `OSError` after the process started is the case where a process group can be orphaned |
| D-02 | `_run`'s `finally` guard: a run whose status is still `running` (an escaping `BaseException` that is neither an `Exception` nor a cancel) ends with `error` and `<step>: <Type>: <first line>` taken from `sys.exc_info()`. R3 gained `test_r3_base_exception_never_ends_with_pass` | In the first mutation run, N3 was killed only by `test_v3_collect_fails_after_pass`, not by R3, because every `Exception` path sets `error` explicitly. The guard enforces FR-01's "never ends with the initial status unless every step completed" for the remaining path, and the new case tests it |
| D-03 | An exception in a command ends the run: the remaining steps, collect included, are not run. A timeout or a start failure in run still lets collect run (unchanged) | The prompt names termination, status and record, not continuation. After an internal fault, the runner's state is not trusted to run further commands |
| D-04 | The backslash errors keep the existing key prefix: `webui.log_patterns: <value>: backslash not allowed` and `webui.readable_paths: <value>: backslash not allowed` | They match the existing error format of both lists and contain the specified `<value>: backslash not allowed` |
| D-05 | `_command` re-raises after `_terminate()` and recording the exit code. `_run` sets the status and message. `_command`'s handler catches `Exception` | `_run` knows the step and owns the status, and N2 is then observable (the group survives). A `KeyboardInterrupt` or `SystemExit` is left to the process shutdown, but the record is still not `pass` (D-02) |
| D-06 | For a pattern, the admitting root is the first of `ai`, then `webui.readable_paths` in configured order, whose path holds the pattern's fixed part | "The root that admitted it". With nested readable paths, the first listed one is used |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: The container's system Python had mcp 2.3.0 and no aiohttp, so the suite did not collect (7 collection errors). Baseline and final runs used a virtual environment built from the repository's requirements files. This is not a repository defect.
- O-02: `read()` still recomputes the full listing on every Follow poll (audit F-10). It now resolves the path and opens the resolved file, but a component of that path can still be swapped between the check and `open` (a narrower time-of-check window). `os.open` with `O_NOFOLLOW` on each component would close it.
- O-03: `_relative_problem` still splits on `\` and `/` for its `..` check. Since a backslash is refused first, this is unreachable for backslashes and was left unchanged.
- O-04: `_run`'s new `except Exception` also covers faults in `_line` and the publish callback. For those, the message names the current step, though the fault is the runner's, not the command's.
- O-05: Cut lines drop the rest of the line. A log that matters past 8,192 characters on one line (minified JSON, for example) is not fully recorded. The record and event payload are bounded as intended.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch, Starting Commit and Commits

- **Branch:** `claude/affectionate-volta-dpgriz`
- **Starting commit:** `13d8ab3` (origin/main at the time of the merge into the session branch, fast-forward; it includes the change-6a770fc6 triple)

| Commit | Message |
|---|---|
| `76b1bdc` | fix(webui): chunked test output, admitting-root log containment, '@' targets, backslash patterns (change-6a770fc6) |
| `45c5b6f` | test(webui): R1 to R6 of prompt-6a770fc6 (change-6a770fc6) |
| (this commit) | docs(dev): report-6a770fc6; close prompt-6a770fc6 |

The branch is pushed. It is not merged, and no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial report: implementation complete; tests, mutations, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
