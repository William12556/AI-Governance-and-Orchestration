# Verification Audit — Remediation of change-c33c9452, Tests and Logs Services (change-6a770fc6)

Created: 2026 December 20

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Status of audit-c33c9452 F-01 to F-04](#30-status-of-audit-c33c9452-f-01-to-f-04)
- [4.0 Acceptance Criteria](#40-acceptance-criteria)
- [5.0 Assessed Items](#50-assessed-items)
- [6.0 Deviations and Observations of the Report](#60-deviations-and-observations-of-the-report)
- [7.0 Mutations](#70-mutations)
- [8.0 Regressions and Commit Scope](#80-regressions-and-commit-scope)
- [9.0 Findings](#90-findings)
- [10.0 Observations](#100-observations)
- [11.0 T08 Record](#110-t08-record)
- [12.0 Stop Condition](#120-stop-condition)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-6a770fc6, the remediation round of change-c33c9452 (audit-c33c9452 F-01 to F-04). FR-01 to FR-04 of change-6a770fc6 are normative.
  - **Audited claims:** prompt-6a770fc6 (closed) and report-6a770fc6 v1.0.
  - **Code:** `76b1bdc` and `45c5b6f` on `main`, merged fast-forward; the audit ran at `main` `200ad39`. Files: `ai/webui/src/services/tests.py`, `ai/webui/src/services/logs.py`, `tests/webui/test_webui_tests_service.py`, `tests/webui/test_webui_logs.py`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Suite:** 1598 passed, 4 skipped, the same as report §3.0.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings (pre-existing). `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** N1 to N6 are all killed, each in its own copy with the full suite. The failing sets match report §3.0, and an unmutated control copy passes (§7.0).
  - **Acceptance:** FR-01 to FR-04 are met. V1 to V16 of change-c33c9452 and R1 to R6 pass.
  - **audit-c33c9452:** F-01, F-02, F-03 and F-04 are **closed**. Probes P-1 to P-3 and the `@args` case of P-4 now give the intended results (§3.0).
- **Findings:** 0 critical, 0 high, 0 medium, 1 low (security-relevant) and 1 info (security-relevant) (§9.0).
  - **F-01 (low, security-relevant):** a readable path or `loop.log_archive_dir` that is itself a symbolic link moves its admitting root to the link's target.
  - **F-02 (info, security-relevant):** a time-of-check window remains in `read()` (report O-02).
- **Stop condition (P02.11):** **met** for change-c33c9452 and for change-6a770fc6. Both close after the combined RC1 live check (dev/README.md §7.1 rule 5). F-01 goes to the task register for the hardening batch and is remediated before the RC1 release (§12.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - change-6a770fc6 v1.1, prompt-6a770fc6 (closed), report-6a770fc6 v1.0;
  - audit-c33c9452-verification-2026-12-19 (F-01 to F-12, probes P-1 to P-6);
  - requirements-7d400678 v1.1 CON-06;
  - governance P02.10.1 and P02.11;
  - dev/README.md §7.1.
- **Code read in full at `200ad39`:** `services/tests.py` and `services/logs.py`. The diff `13d8ab3..45c5b6f` of both services and both test modules was also read.
- **Context read:** the `cancel` and cleanup paths of `plugins/tests/routes.py`, and the collect path of `plugins/logs/routes.py`.
- **Runs:**
  - **Environment:** Linux, Python 3.13.18, all offline. A virtual environment was built from `ai/engine/requirements.txt` and `ai/webui/requirements.txt`, with mcp 1.30.0, aiohttp 3.14.5 and pytest 9.2.0. The container's system Python lacks aiohttp and has mcp 2.3.0, as report O-01 states.
  - **Suite:** `python3 -m pytest tests/engine tests/webui tests/core -q`.
  - **Checkers:** `python3 ai/engine/src/linter.py dev` and `python3 ai/engine/src/protocol_checker.py dev`.
- **Mutations:** N1 to N6 as prompt-6a770fc6 defines them, plus N0, an unmutated control.
  - Each was applied to its own copy of the tracked files of `200ad39` (`git archive`), and the full suite was run in that copy.
  - The audit wrote each mutation from the prompt's text rather than copying the session's edits (§7.0).
- **Probes:** scratch scripts against the changed functions, not committed. Every probe calls code that change-6a770fc6 altered.
  - **P-1 (output lines):**
    - P-1 as in audit-c33c9452: the run command prints a 70,000-byte line, sleeps 30 s and exits 1.
    - The same in `prepare`, with a 3 s sleep.
    - Supporting cases:
      - 100,000 `\r` progress updates (about 1 MB) and a last line without a line end;
      - a 65,536-character line and then 2 MB with no line end;
      - 60,000 lines that each hold a 3-byte and a 4-byte UTF-8 character, so that characters fall across read boundaries;
      - a measurement of the pending text;
      - an operator cancel during long-line output;
      - a publish callback that raises during a run that has a collect command;
      - `task.cancel()` of the run task.
  - **P-2 (links):**
    - `logs/x.log → ../.env` (git-ignored) with `readable_paths: [logs/]` and `log_patterns: ['logs/*.log']`;
    - `ai/state/engine_1.LOG → ../../.env`;
    - links between two allowed roots, in both directions;
    - nested readable paths in both orders (D-06);
    - a readable path that is itself a link;
    - a `log_archive_dir` that is a link;
    - a link swapped after the listing.
  - **P-3 (backslash):** the pattern `logs\y.txt` and the readable path `logs\`, with a project-root file named `logs\y.txt`.
  - **P-4 (`@` targets):** `@args`, ` @args`, `["args", "@args"]` and `./@args`, with project files `@args` and `args`. Then `Runner.start` with `["args", "@args"]` and a marker command.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Status of audit-c33c9452 F-01 to F-04

| Id | Probe at `200ad39` | Result before (audit-c33c9452) | Result now | Status |
|---|---|---|---|---|
| F-01 (high) | P-1, run step: a 70,000-byte line, a 30 s sleep, then exit 1 | Status `pass`, no exit code, process group still running | Status `fail`, stored `fail`, `exit_codes {"run": 1}`. The run took 30.0 s, so the runner waited for the command. The long line is recorded at 8,203 characters (8,192 plus ` [line cut]`), and `ok` is recorded. The group is gone, and the runner is idle | **Closed** |
| F-01 | P-1, prepare step: the same with a 3 s sleep | Status `pass`, and run never executed | Status `error`, `exit_codes {"prepare": 1}`, `prepare: exit status 1`. Run is not started, and the group is gone | **Closed** |
| F-02 (medium, SR) | P-2: `logs/x.log → ../.env`, `ai/state/engine_1.LOG → ../../.env` | Both listed; `.env` read through both | Neither is listed, and `read` refuses both. `logs/y.log → real.log` is listed and readable | **Closed**; residual variant raised as F-01 (§9.0) |
| F-03 (low, SR) | P-4: target `@args` with the files `@args` and `args` | Accepted; pytest read arguments from `args` | 400, field `targets`, `targets: @args: must not start with @`. With `["args", "@args"]`, `Runner.start` refuses before any command, and the marker is not written | **Closed** |
| F-04 (low, SR) | P-3: pattern `logs\y.txt`, with a project-root file `logs\y.txt` | Listed under the `logs/` root | Both `logs\` (readable path) and `logs\y.txt` (pattern) are listed in errors. The file is neither listed nor readable | **Closed** |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Acceptance Criteria

### 4.1 Functional Requirements

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `_pump` (`tests.py:585–598`): `proc.stdout.read(READ_CHUNK)`, an incremental UTF-8 decoder, and `LineSplitter` (`tests.py:266–308`) splitting at `\r\n`, `\r` and `\n`. `cut()` gives 8,192 characters plus ` [line cut]`. `_command` (`600–631`) ends the group on any `Exception`. `_run` (`633–698`) gives `error` with `<step>: <Type>: <first line>`. The run starts as `running`, and a `finally` guard covers the rest. P-1 and §5.1 | Met |
| FR-02 | `_scan` (`logs.py:152–215`) records a real admitting root per file. `add` lists a file only when `_inside` the project and `_admitted` (`is_relative_to`) below its root. `read` (`236–264`) repeats both checks on the resolved path and opens that path. P-2 and §5.2 | Met as specified; **F-01** (the admitting root itself may be a link), **F-02** (info) |
| FR-03 | `validate_targets` (`tests.py:244–245`): `targets: <entry>: must not start with @`, 400, field `targets`, after the unchanged `-` check. P-4 | Met |
| FR-04 | `_relative_problem` (`logs.py:67–68`) refuses `\` for patterns and readable paths. `_segments` (`58–60`) splits on `/` only. P-3 | Met (message form: D-04) |

### 4.2 Prompt Test Cases and Success Criteria

| Item | Result |
|---|---|
| R1 to R6 | All pass at `200ad39` (15 cases) |
| N1 to N6 each fail their tests | Yes (§7.0) |
| Full suite has no failures beyond the baseline; both checkers 0 errors | Yes (§8.1) |
| `git diff` against the base touches only `deliverable.files` and the prompt move | Yes (§8.2) |
| Existing tests: no assertion changed | Yes; `git diff 13d8ab3 45c5b6f -- tests` has no removed lines |
| Docstrings and comments name change-6a770fc6 and the FR id; module docstrings gain a change-6a770fc6 paragraph | Yes, in both services |
| Edge case: a multi-byte character across a chunk boundary | Decoded whole (R2 with `READ_CHUNK = 1`; probe with 60,000 lines, no replacement character) |
| Branch pushed, not merged by the session; report §7.0 lists the branch, starting commit and hashes | Yes; `76b1bdc` and `45c5b6f` match `git log`, and `9162abc` is the report commit |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Assessed Items

### 5.1 FR-01: Output Reading and Error Handling (Item 2)

- **Chunked reader:** `read(65536)` does not depend on the StreamReader's 64 KiB line limit. N1 restores `readline()` and is killed by R1, R2 and R3.
- **UTF-8:** `codecs.getincrementaldecoder("utf-8")(errors="replace")`, with `final=True` on the empty read at end of stream.
  - A character split across reads is kept whole. The probe with 60,000 lines of `ab€😀` gave 60,000 equal lines and no replacement character.
  - Invalid bytes give U+FFFD and no exception.
- **Line ends:** `\r\n`, `\r` and `\n` each end a line.
  - A `\r` at the end of one feed followed by `\n` at the start of the next counts as one line end (`_cr`).
  - An empty decode between them (a partial character) returns before `_cr` is reset, so the pairing survives.
  - The 1 MB `\r` probe gave 100,002 lines, no empty line, status `pass`, and the last line `tail-no-eol` without a line end.
- **MAX_LINE cut:** when the pending text exceeds 8,192 characters, it is given out cut, and `_dropping` discards the rest of the line up to its next line end. `end()` gives nothing while dropping, so the tail of a cut line is never given out as a separate line.
  - The 2 MB probe gave two lines of 8,203 characters: the 65,536-character line, and the 2 MB line without a line end.
- **Pending bound:** after each feed, the pending text is at most `MAX_LINE`. During a feed it is at most `MAX_LINE` plus one decoded chunk. The instrumented probe measured a maximum of 65,536 characters for pending plus input, under the limit of 73,728.
- **Exception paths:**
  - **In `_command`**, after the process started (OSError or RuntimeError from the reader, R3; a fault in the publish callback, probe): `_terminate()` runs on `self._proc` before the `finally` clears it. The exit code is recorded, and the exception is raised again.
  - **In `_run`:**
    - `except Exception` calls `_terminate()` again; this does nothing, because `_proc` is already cleared.
    - The status becomes `error`, or `cancelled` if the operator had cancelled.
    - The message is `<current step>: <Type>: <first line>`. The probe gave `run: RuntimeError: publish broke` for a two-line message.
  - **Before the process starts:** a `ValueError` from `create_subprocess_exec` gives `run: ValueError: …` (R3). An `OSError` keeps the existing `could not start` message (D-01).
- **`finally` guard (D-02):** if the status is still `running` when `finally` runs, the run did not complete. The guard sets `error` and takes the message from `sys.exc_info()`, or uses `<step>: ended without a result`. An escaping `BaseException` gives `run: Abort: stop` (R3). N3 is killed by this case and by `test_v3_collect_fails_after_pass`.
- **No `running` or false `pass`:**
  - `pass` is set only after the loop completes, with the status still `running` and no cancel.
  - Every other exit either sets a status or passes the guard. The start record keeps `running` with `ended` null, so a GUI crash still lists the run as `interrupted`.
- **Cancel:** `cancel()` sets `_cancelled` and ends the group. `_pump` reaches end of stream, `_command` returns, and `_run` sees `_cancelled` and gives `cancelled`. The probe during 100 KB writes gave `cancelled`, the group gone and the runner idle. V6 passes.
- **D-03:** after an internal fault, the loop is left at once and collect does not run. In the publish-fault probe, the collect marker was absent and the group was gone. This is consistent with FR-01, which requires termination, status and record, not continuation.
- **Outside FR-01 (pre-existing):** `task.cancel()` of the run task leaves the group running (O-01, §10.0).

### 5.2 FR-02 and FR-04: Admitting Roots and Backslashes (Items 3 and 4)

- **Admitting roots:**
  - For a pattern, the root is the first of `ai`, then `webui.readable_paths` in configured order, whose path holds the pattern's fixed part (D-06). Its real path is `_real(root / admitter)`.
  - For engine logs, the root is the real path of the state folder or of `loop.log_archive_dir`. The folder is still required to lie inside the project.
- **Nested readable paths (D-06):**
  - With `[logs, logs/sub]` and the pattern `logs/sub/*.log`, the root is `logs`. The link `logs/sub/up.log → ../other.log` is listed. This is correct, because `logs/` is readable.
  - With `[logs/sub, logs]`, the root is `logs/sub` and the same link is refused. This is stricter than CON-06 requires, but safe. Accepted (O-03).
- **`read()`:**
  - The path must be in the current `_scan` result, which gives its admitting root.
  - `read()` resolves the path, checks it again against the project and the root, and opens the resolved path.
  - The probe that swapped a link to `.env` after the listing was refused, and R4 tests the same with a frozen listing.
- **Links between two allowed roots:**
  - `ai/state/engine_2.LOG → ../../logs/real.log` is refused.
  - `logs/to_ai.log → ../ai/logs/a.log` is refused (P-2b).
  - This is the risk the change accepts.
- **Time-of-check window (report O-02):** between `_real()` and `open()`, a component of the resolved path can still be replaced by a link. The window is narrower than in F-10, but it remains. It is recorded as F-02 (info).
- **The admitting root itself:** the root is the real path of the configured readable path or archive folder. When that path is itself a link, the root moves to the link's target. Files below the target that the pattern matches are then listed and readable (F-01).
- **FR-04:** a backslash in a pattern or a readable path is listed in errors as `webui.<key>: <value>: backslash not allowed` and the entry is not used. `_segments` splits on `/` only. `_relative_problem` still splits on `\` for its `..` check (report O-03); this code cannot be reached for a backslash.
- **D-04 message form:** the specified `<value>: backslash not allowed` is kept, after the key prefix that every other entry of both lists uses. Accepted.

### 5.3 FR-03 (Item 4)

- The `@` check follows the `-` check, after `strip()`, so ` @args` is also refused.
- `./@args` is accepted as a path. argparse checks only the first character of an argument for `fromfile_prefix_chars`, so pytest treats it as a path, not as an argument file.
- The message `targets: <entry>: must not start with @` matches the prompt.

### 5.4 Regressions in Tests and Logs Behaviour (Item 5)

- V1 to V16 of change-c33c9452 all pass. The four modules `test_webui_tests_service.py`, `test_webui_logs.py`, `test_webui_tests_screen.py` and `test_webui_screens.py` give 83 passed.
- **Unchanged behaviour:** batching of `tests.output` (V2), step order and statuses (V3), timeouts with collect still run after run (V6, V16), `interrupted` records (V9), offsets and reset (V13), and the security middleware on the three POST routes (V15).
- `'\r'` is now a line end, so a progress bar gives one line per update. The record is still capped at `OUTPUT_KEEP` lines. The runner's in-memory output and the Tests screen were already unbounded (audit-c33c9452 F-08, deferred), and progress bars make them grow faster (O-04).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Deviations and Observations of the Report

### 6.1 Deviations D-01 to D-06

| Id | Disposition | Note |
|---|---|---|
| D-01 | Accept | The prompt forbids changing existing assertions. An `OSError` before start orphans no process. R3's start-path case uses `ValueError` |
| D-02 | Accept | Verified (§5.1). It is what kills N3 through R3 |
| D-03 | Accept | Verified by the publish-fault probe. FR-01 does not ask for continuation |
| D-04 | Accept | The message contains the specified form, and the prefix matches the existing errors |
| D-05 | Accept | The status is owned by `_run`. N2 is observable because the group would survive without the handler |
| D-06 | Accept | Safe in both orders; O-03 |

### 6.2 Observations O-01 to O-05

| Id | Disposition | Note |
|---|---|---|
| O-01 | Accept; confirmed | Same container condition |
| O-02 | Accept; recorded as F-02 (info) | For hardening, together with audit-c33c9452 F-10 |
| O-03 | Accept | Unreachable for `\` |
| O-04 | Accept | The message names the step that was running. Verified (`run: RuntimeError: publish broke`) |
| O-05 | Accept | Specified by FR-01 |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations

Each mutation was applied to its own copy of the tracked files of `200ad39`, and the full offline suite was run there. Nothing was committed.

| Id | Mutation (audit's edit) | Failing tests (audit run) | Report §3.0 | Result |
|---|---|---|---|---|
| N0 | None (control copy) | none; 1598 passed, 4 skipped | — | Control passes |
| N1 | `_pump`: `await proc.stdout.readline()` (default limit) instead of `read(READ_CHUNK)` | `test_r1_long_output_line[run]`, `[prepare]`, `test_r2_carriage_return_progress`, `test_r3_exception_during_a_command[error0]`, `[error1]`, `test_r3_base_exception_never_ends_with_pass` | Same | Killed |
| N2 | `_command`: the `except Exception` handler removed | `test_r3_exception_during_a_command[error0]`, `[error1]` | Same | Killed |
| N3 | `_run`: initial `status = "pass"` | `test_v3_collect_fails_after_pass`, `test_r3_base_exception_never_ends_with_pass` | Same | Killed |
| N4 | `_admitted` reduced to a check that always holds, so only the project check (`_inside`) remains in `add` and `read` | `test_r4_links_stay_below_their_admitting_root`, `test_r4_read_checks_the_opened_file`, `test_r4_engine_log_in_archive_folder` | Same | Killed |
| N5 | `validate_targets`: the `@` refusal removed | `test_r5_targets_starting_with_at` | Same | Killed |
| N6 | `_segments` splits on `[\\/]` again, and the backslash refusal is removed | `test_r6_backslash_refused` | Same | Killed |

No other test failed under any mutation.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Regressions and Commit Scope

### 8.1 Suite and Checkers

| Run | Result |
|---|---|
| `python3 -m pytest tests/engine tests/webui tests/core -q` at `200ad39` | 1598 passed, 4 skipped |
| Report baseline at `13d8ab3` (not re-run) | 1583 passed, 4 skipped; +15 tests, no failure |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings (pre-existing, three design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |

No regression. The 12 macOS failures in `dev/task.md` are in modules that this change did not touch. This audit ran on Linux and did not see them.

### 8.2 Commit Scope

- `git diff --stat 13d8ab3 9162abc` touches six paths: the two services, the two test modules, the report and the prompt move (`R100`).
- Both implementation commits are on `main` by fast-forward (`76b1bdc`, then `45c5b6f`, then `9162abc`).
- The later `200ad39` changes only `dev/task.md`.
- The screen code (`plugins/tests/`, `plugins/logs/`) is unchanged, as `out_of_scope` requires.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Findings

Both findings are introduced on lines that change-6a770fc6 altered. "SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | Yes | `logs.py:187` (`admit = _real(folder)`), `logs.py:208` (`admit = _real(root / admitter)`) | **An admitting root that is itself a link moves to the link's target.** The admitting root is the real path of the configured readable path, or of the archive folder. When that entry is a link, every file below its target that the pattern matches is listed and readable. Probes: (1) `logs → private/` with `logs/*.log` listed and read `private/keys.log`; (2) `logs → .` with the pattern `logs/.env` read `.env`; (3) `log_archive_dir: arch` with `arch → private/` read `private/engine_9.LOG`. CON-06 lets the GUI read only "the paths listed"; the operator listed `logs/`, not its target. Two things make this narrower than audit-c33c9452 F-02: (1) the entry must be the link, so the folder must be missing or replaceable within the worker's write scope; (2) the target files must match the pattern, and glob wildcards skip dot files such as `.env`. FR-02 specifies "the real path of … the readable path", so the code follows FR-02 to the letter. **Remediation:** accept an admitting root only when its real path equals the lexical path below the real project root (`real_root / rel`), so that no component of a readable path or of the archive folder is a link. Otherwise list it in errors. Add a case to R4 |
| F-02 | Info | Yes | `logs.py:250–255` (`read`) | **Time-of-check window (report O-02; residual of audit-c33c9452 F-10).** `read()` checks the resolved path and then opens it by name. A process that replaces a component of that path with a link between the two steps can still redirect the open. To exploit this, the attacker would have to win the race against a Follow poll. **Remediation (hardening):** open component by component with `O_NOFOLLOW` (`dir_fd`), or compare `os.fstat` of the opened descriptor with the checked file |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Observations

These are pre-existing or outside the change's lines (P02.10.1); they are not findings.

- **O-01:** `task.cancel()` of the run task (an asyncio cancel, not `Runner.cancel()`) leaves the process group running. `_command`'s `finally` clears `_proc` before `_run`'s `CancelledError` handler calls `_terminate()`. The ordering is the same at `13d8ab3`. No route cancels the task, and GUI cleanup uses `Runner.cancel()` (`plugins/tests/routes.py:117`), so this cannot currently be reached.
- **O-02:** `test_r4_read_checks_the_opened_file` freezes `_scan` to model the time between listing and reading. The test is adequate, but it does not exercise the window between `_real()` and `open()` (F-02).
- **O-03:** with nested readable paths, the first configured entry admits (D-06). The order `[logs/sub, logs]` refuses a link from `logs/sub/` into `logs/`, although both are readable. This is safe, and the cause is not obvious to the operator. Settings help could state it.
- **O-04:** because `\r` is a line end (FR-01), a progress bar gives one output line and one published line per update. Together with audit-c33c9452 F-08 (unbounded buffers, deferred), this makes the runner's memory and the Tests screen grow faster.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 T08 Record

```yaml
audit_info:
  id: "audit-6a770fc6"
  title: "Verification audit — change-6a770fc6, remediation of change-c33c9452 (Tests and Logs services)"
  date: "2026-12-20"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/services/tests.py, ai/webui/src/services/logs.py, tests/webui/test_webui_tests_service.py, tests/webui/test_webui_logs.py (13d8ab3..45c5b6f, merged fast-forward into main; audited at 200ad39)"
  criteria:
    - "change-6a770fc6 rational.requirements FR-01 to FR-04"
    - "prompt-6a770fc6 constraints, R1 to R6, N1 to N6 and success criteria"
    - "audit-c33c9452 F-01 to F-04 with probes P-1 to P-3 and the '@args' case of P-4"
    - "requirements-7d400678 v1.1 CON-06"
    - "report-6a770fc6 deviations D-01 to D-06 and observations O-01 to O-05"
    - "regressions: V1 to V16 of change-c33c9452; full suite; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
  exclusions:
    - "Screen code (plugins/tests/, plugins/logs/), out of scope of the change"
    - "audit-c33c9452 F-05 to F-09 and F-11 (hardening batch)"
    - "Smoke checks in a browser, left to the combined RC1 live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01 (security-relevant): an admitting root that is itself a symbolic link (readable path or loop.log_archive_dir) moves to the link's target; matching files below the target become readable (logs.py _scan)"
  info:
    - "F-02 (security-relevant): time-of-check window between _real() and open() in read() (report O-02; residual of audit-c33c9452 F-10)"

observations:
  - "O-01: task.cancel() of the run task leaves the process group running (pre-existing; not reachable from the routes)"
  - "O-02: R4's swapped-link test freezes the listing; the window of F-02 is not exercised"
  - "O-03: nested readable paths: the first configured entry admits (D-06); safe but not obvious"
  - "O-04: '\\r' as a line end increases line counts; compounds deferred audit-c33c9452 F-08"

metrics:
  items_audited: 6
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Close audit-c33c9452 F-01, F-02, F-03 and F-04"
  - "F-01: record in dev/task.md for the hardening batch; security-relevant low, treated as medium (P02.11): remediate before the RC1 release"
  - "F-02: record in dev/task.md for the hardening batch together with audit-c33c9452 F-10"
  - "change-c33c9452 and change-6a770fc6: stop condition met; close after the combined RC1 live check (dev/README.md §7.1 rule 5)"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-6a770fc6"
    - "issue-c33c9452"
  related_audits:
    - "audit-c33c9452"

notes: "Suite offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.2.0, mcp 1.30.0): 200ad39 1598 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. N1 to N6 killed with the report's failing sets; control copy passes. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial verification audit of change-6a770fc6"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Stop Condition

- **change-6a770fc6: met (P02.11).**
  - No acceptance criterion is unmet, there is no regression, and there is no introduced defect of medium severity or higher.
  - F-01 is a security-relevant low. P02.11 disposes of it as medium: it is remediated before the next release, here the RC1 release, in the hardening batch.
  - Batch C1 has had its one remediation round (dev/README.md §7.1 rule 3; P02.11 "at most one remediation round per change"). A finding that remains after that round is recorded in the task register and does not hold the change open. The result is the same if F-01 is read as medium for the stop condition.
- **change-c33c9452: met (P02.11).**
  - Its remediation round, change-6a770fc6, closes F-01 to F-04 (§3.0).
  - The findings that remain are the deferred lows and infos of audit-c33c9452: F-05 to F-09, F-11, and F-10, which is now F-02 here. They are in the task register or go there, and they do not hold the change open.
- **Closure:** both changes close after the combined RC1 live check (dev/README.md §7.1 rule 5).
- **Planner actions:**
  - Record this audit in `dev/task.md` against change-c33c9452 and change-6a770fc6.
  - Add F-01 (security-relevant low, to be remediated before the RC1 release) and F-02 (info) to the hardening batch.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial verification audit of change-6a770fc6 |

---

Copyright (c) 2026 William Watson. MIT License.
