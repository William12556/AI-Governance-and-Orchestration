# Verification Audit — RC1 Batch C1, Tests and Logs Screens (change-c33c9452)

Created: 2026 December 19

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Assessed Items](#40-assessed-items)
- [5.0 Deviations and Observations of the Report](#50-deviations-and-observations-of-the-report)
- [6.0 Mutations](#60-mutations)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Closure Recommendation](#110-stop-condition-and-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-c33c9452, RC1 batch C1 (design-7d400678 v1.25 §14.1): the test runner service, the log service, and the `tests` and `logs` plugins (FR-01 to FR-07).
  - The audited claims are in change-c33c9452 v1.1, prompt-c33c9452 (closed) and report-c33c9452 v1.0. The code was read and run.
  - **State of the branch:** at audit time the implementation is **not merged into `main`**. `origin/main` is `d55bb18`; the implementation is on `origin/claude/vibrant-cannon-r1d311`, tip `24f5134` (ten commits, `74ba986..24f5134`, starting commit `d55bb18`). This audit covers `24f5134`. A later merge commit that changes none of these files does not affect the results.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The scope is the request's eight items, the full suite, both checkers and M1 to M10. This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Suite:** `24f5134` gives 1498 passed and 4 skipped, the same as report §3.0.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings (pre-existing). `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M10 are all killed, each on its own copy with the full suite. The failing sets match report §3.0, and an unmutated control copy passes (§6.0).
  - **Acceptance:** FR-01, FR-03, FR-05, FR-06 and FR-07 are met. FR-02 and FR-04 are met for every case the prompt specifies, but each has a defect on altered lines (F-01, F-02).
- **Findings:** 1 high, 1 medium, 7 low (2 of them security-relevant) and 3 info (§8.0).
  - **F-01 (high):** an output line over 64 KiB ends the run with status `pass`, no exit code and the process group still running.
  - **F-02 (medium, security-relevant):** a symbolic link inside the project lets the Logs screen read any project file, for example a git-ignored `.env`. This breaks CON-06.
  - **F-03 (low, security-relevant):** a targets entry `@file` passes validation, and pytest then reads its arguments from that file.
- **Stop condition (P02.11):** **not met.** F-01 and F-02 are introduced defects of medium severity or higher. One remediation round (dev/README.md §7.1 rule 3) should cover F-01, F-02 and the security-relevant lows F-03 and F-04 (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - change-c33c9452 v1.1, prompt-c33c9452 (closed), report-c33c9452 v1.0;
  - design-7d400678 v1.25 §6.0, §7.8, §7.10, §7.13, §9.2, §14.1 and §14.2;
  - requirements-7d400678 v1.1 CON-06, FR-15, FR-16 and NFR-01;
  - dev/README.md §7.1;
  - governance P02.10.1 and P02.11;
  - `dev/mockups/webui-prototype.html` `vTests` and `vLogs`.
- **Code read in full at `24f5134`:**
  - `ai/webui/src/services/tests.py` and `ai/webui/src/services/logs.py`;
  - `ai/webui/src/plugins/tests/` and `ai/webui/src/plugins/logs/` (`plugin.yaml`, `routes.py`, `screen.js`);
  - the `/* tests */` and `/* logs */` sections of `ai/webui/static/app.css`;
  - the plugins README rows;
  - the three new test modules and the `test_t10_routes` change.
- **Context read:**
  - `server.py` (sub-application mounting and the shared `PluginContext`);
  - `security.py` (middleware);
  - `atomic.py` (`write_atomic`);
  - `engine_control.engine_state`.
- **Runs:**
  - **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, all offline.
  - **Suite:** `python3 -m pytest tests/engine tests/webui tests/core -q` on a worktree of `24f5134`.
  - **Checkers:** both, run on `dev/`.
- **Mutations:** M1 to M10 as the prompt defines them, plus M0, an unmutated control.
  - Each was applied to its own copy of the tracked files of `24f5134`, and the full suite was run in that copy.
  - The audit formulated each mutation from the prompt's text rather than copying the session's edits (§6.0).
- **Probes:** scratch scripts against the changed functions, not committed. P02.10.1 allows only probes of altered code; every probe calls code that change-c33c9452 added.
  - **P-1 (output line length):** the run command prints a 70,000-byte line, then sleeps 30 s and exits 1.
  - **P-2 (symbolic links inside the project):**
    - `logs/x.log` is a link to `../.env`, a git-ignored file;
    - `ai/state/engine_1.LOG` is a link to `../../.env`;
    - with `readable_paths: [logs/]` and `log_patterns: ['logs/*.log']`.
  - **P-3 (backslash in a pattern):** the pattern `logs\y.txt` with a file of that name at the project root.
  - **P-4 (routes):**
    - the `offset` values `²`, a 30-digit number and `-1`;
    - a targets entry `@args`, with a project file `@args` and no file `args`;
    - `GET /api/tests/runs/{id}` with path-like ids.
  - **P-5 (cleanup):** a 120 s run is started through `create_app`, then the server is stopped. The test is whether the process survives the stop and which status the record gets.
  - **P-6 (publishing):** the run prints two lines within 0.05 s, stays silent for 3 s, then prints a third line. The probe records when each `tests.output` event is published.
- **Cross-batch check (information for the operator's merge):** the two wave-1 branches were merged in a scratch worktree, `origin/claude/exciting-sagan-609v45` then `--no-ff` `origin/claude/vibrant-cannon-r1d311`. The conflicts were resolved by union, and the full suite was run.
- **Not repeated:** smoke S1 to S6 (headless Chromium). The request did not ask for it, and the combined RC1 live check covers the screens.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `targets()` (`tests.py:157–180`): built-in `local` when the key is absent, `[]` or `""`. A configured list replaces it. Errors use the form `<name or index>: <field>: <reason>`, and duplicate names are refused. No SSH key or password is stored. V1 passes; M1 is killed | Met |
| FR-02 | Argument lists without a shell (`create_subprocess_exec`, `tests.py:514–516`). `{python}` and `{targets}` are quoted, then the command is split (`substitute`, `tests.py:190–200`). Commands run in the project root with `start_new_session=True` and stdout and stderr merged. Events are batched at 0.2 s. Order and statuses follow FR-02 (`_run`). Refusals cover an active run, a running engine and an unknown target or level. Cancel uses `killpg`, then `SIGKILL` after 5 s. The record is written atomically and listed as `interrupted` when it never ended. V2 to V9 pass; M2 to M5 and M10 are killed | Met as specified; **defect F-01** (an unspecified case gives a false `pass`) and low F-03, F-06, F-07, F-08 |
| FR-03 | Plugin `tests`, order 60, with the four routes. The five steps follow the prompt's rules. The pickers, the read-only argument lists, the targets field, Run disabled with the reason, Cancel behind `window.confirm`, the next-level hint, the three planner messages with the prompt's texts and the runs table are all present. No "Simulated outcome" control is built. V10, V11 and V16 pass | Met; low F-09 (prototype parity) |
| FR-04 | `listing()` (`logs.py:117–170`) lists engine logs from the state folder and the archive, and pattern files whose fixed part lies below `ai/` or a readable path. A matched git-ignored file is listed. Symbolic links out of the project are skipped. `read()` accepts only listed paths, reads from an offset and resets on truncation. V12 and V13 pass; M6 to M9 are killed | Met as specified; **defect F-02** (CON-06: a link inside the project escapes the allowed roots); info F-10 |
| FR-05 | Plugin `logs`, order 80: `GET /`, `GET /read` and `POST /collect`. Collect goes through the shared runner, so it is refused while a test run or an engine run is active, and it reports the files that are new or changed. Filter, Follow (1 s polling with the offset), the gone-file notice and Ask planner (at most 200 lines, the cut stated) are present. V14 and V16 pass | Met; low F-05 |
| FR-06 | Every route is mounted under `/api/<id>/` on the application that carries the security middleware (`server.py:260–270`). V15 sends four header cases to each of the three POST routes: all are refused and no command runs. `read` accepts only paths of the current list. Targets are validated. No command text comes from the request (§4.1) | Met; security-relevant low F-03 |
| FR-07 | Plugins README §4.0 has the `tests` and `logs` rows (rows only) and Version History 1.3 | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Item | Result |
|---|---|
| V1 to V16 | All pass at `24f5134` |
| M1 to M10 each fail their tests | Yes (§6.0) |
| Full suite has no failures beyond the baseline; both checkers 0 errors | Yes (§7.1) |
| `git diff` against main touches only `deliverable.files` and the prompt move | Also `tests/webui/test_webui_screens.py`, which is D-01 and was approved by the operator (§7.2) |
| Branch pushed, not merged by the session; report §7.0 lists the branch, starting commit and hashes | Yes; the nine listed hashes and the report commit `24f5134` match `git log` |
| Docstrings and comments name change-c33c9452 and the FR id | Yes, in every new Python and JavaScript file, the two `plugin.yaml` files and the CSS sections |
| Edge cases: no open work item; a followed file is deleted | Both handled (`screen.js` `levelsOf`, `drawHead`; `logs/screen.js` `poll`, `load`) |
| Smoke S1 to S6 | Not re-run by this audit (§2.0); report §3.0 states pass |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Assessed Items

### 4.1 Command Execution (Item 1)

- **No shell:** the only process start is `asyncio.create_subprocess_exec(*argv, …)` (`tests.py:514`). `shell=True`, `os.system` and `subprocess` with a string do not occur in the new files.
- **Substitution:**
  - `{python}` is `shlex.quote`d, and the targets are quoted one by one and joined by spaces. The whole text is then `shlex.split`.
  - A target with a space stays one argument (V8; M5 is killed). A target containing `{python}` is not substituted again, because `{targets}` is replaced last.
  - A configured command is taken as the operator wrote it in `ai/config.yaml`. Design §6.0 accepts that source.
- **Argument injection through targets:**
  - The checks refuse an entry with a leading `-`, an absolute path, `~`, a `..` segment, a link that resolves out of the project, and a missing path. V8 and V15 cover them; M10 is killed.
  - A leading `@` is accepted, and pytest ≥ 8.2 reads arguments from the named file. P-4: the target `@args` made pytest look for `args` (F-03).
  - A pytest node id such as `tests/x.py::test_a` is refused as "not found", so targeted runs are limited to whole files or folders. This is a usability limit, not a defect.
- **Process group:** `start_new_session=True` puts each command in its own process group. Cancel and timeout both use `_terminate`, which sends `killpg` `SIGTERM`, waits 5 s, then sends `SIGKILL`. V6 checks a grandchild, and M4 is killed. Exception: an output line over 64 KiB leaves the group running (F-01).
- **Nothing from a model or the browser becomes command text:**
  - The browser sends only `target`, `level`, `targets` and `uuid`. The target name selects a configured entry, and the level must be one of that entry's levels.
  - No model path reaches the runner: the planner tools are not offered the service (module docstring; NFR-06).

### 4.2 CON-06 and the Log Allow-List (Item 2)

- **Allowed patterns:** a pattern is used only below `ai/` or below a readable path. The fixed-part rule takes the segments before the first one with `*`, `?` or `[`. The check refuses `..`, absolute paths and `~`, and it refuses a readable path that lies inside `ai/`. V12 covers this; M6 is killed.
- **Symbolic links:** a link whose real path lies outside the project is skipped (M7 is killed). A link whose real path lies inside the project, but outside `ai/` and outside every readable path, is listed and read. P-2 read a git-ignored `.env` both through `logs/x.log` and through `ai/state/engine_1.LOG` (F-02).
- **Backslashes:** the fixed part is computed by splitting on `\` and `/`, but the glob splits only on `/` on POSIX. P-3 listed a project-root file named `logs\y.txt` under a `logs/` readable root (F-04).
- **Git-ignored files:** a git-ignored file matched by a pattern is listed (V12). This is the operator decision recorded in FR-04 ("unless listed").
- **Reads:** `/read` accepts only paths in the current `files()` list (V15; M9 is killed). The list is computed again on every read, so a file removed from the list is refused at once.
- **Offsets:** an offset beyond the end of the file restarts at 0 with `reset` (V13; M8 is killed). A 30-digit offset gives `reset`. `-1` gives 400. The Unicode digit `²` gives 500 (F-05).
- **Truncation and the 256 KB tail (D-21):** for a file that is truncated on the first read, the screen reads again from `size − 262144` and drops the first, partial line. Following then continues from the returned end offset. This works as stated.

### 4.3 Refusals (Item 3)

- **One test run at a time:** one `Runner` exists per `PluginContext`, and `server.py:260` creates a single context shared by all plugins. The tests and logs routes therefore share one runner. `check()` and the assignment of `self.record` run without an `await` between them, so two concurrent POSTs cannot both start a run.
- **Engine running:** `engine_state(state_dir)` is read at request time (M3 is killed). The race described in O-08 remains in both directions; see F-11.
- **Collect:** collect goes through the same `check()` and is refused while a test run or an engine run is active (V14, including the engine case).
- **Cleanup on GUI stop (D-09):** the sub-application's `on_cleanup` cancels the active run. P-5: after the server stopped, the 120 s process was gone and the record read `cancelled`.

### 4.4 Run Records (Item 4)

- **Atomic writes:** records are written through `atomic.write_atomic` (a temporary file in the same folder, fsync, `os.replace`), once at the start and once at the end.
- **Interrupted runs:** a record with `ended` null that is not the active run is listed as `interrupted` (V9).
- **Engine reset:** `orchestrator.reset_state` keeps `tests/` (V7). Batch A's `engine_control.reset` runs the same `--mode reset`, so the result holds after the wave-1 merge (§2.0).
- **Collect records (D-10):** these have `kind: collect` and null `uuid` and `level`. They appear only in the item-less runs list. Accepted.
- **Output buffer (O-06):** `Runner.output` grows for the whole run, and only the record is capped at 2000 lines. The Tests screen's `st.lines` and its DOM nodes grow the same way, and the Logs screen's `st.lines` grows while following (F-08).
- **Write failure at the start:** a failure of the start write leaves the runner blocked until the GUI restarts (F-07).

### 4.5 Security Middleware, uuid Validation, GET Responses (Item 5)

- **POST routes:** `/api/tests/run`, `/api/tests/cancel` and `/api/logs/collect` are refused without the token, without the cookie, with a foreign Origin and without an Origin (V15).
- **GET routes:** these need the cookie, because the middleware applies to sub-applications.
- **uuid validation (D-16):** `uuid` must be 8 lowercase hex digits in `GET /api/tests/` and `POST /api/tests/run`. Run ids must match `^t-[0-9a-f]{8}$`, and path-like ids give 404 (P-4).
- **Disclosure in GET responses:**
  - `GET /api/tests/` returns the absolute interpreter path (`python`, and `display` per target).
  - A `ManifestError` gives a 500 whose text holds the absolute project path. This follows the existing pattern of the items routes.
  - Both reach only the authenticated same-origin page. No secret is involved (NFR-02), so this is info only (F-12).

### 4.6 Front End (Item 6)

- **Markup:** no `innerHTML`, `insertAdjacentHTML`, `outerHTML`, `eval`, `new Function`, inline `style` or inline handler appears in either `screen.js`. All text goes through `textContent` (the `el()` helper) or `createTextNode`.
- **CSS:** the CSS was added only in the `/* tests */` and `/* logs */` sections, with prefixed classes (D-13).
- **Prototype-only controls:** "Simulated outcome" is absent (V16), and the prototype note about it is dropped.
- **Behaviour against `vTests`:**
  - The following match the prototype: the item picker, the five steps, Write test plan, the Target and Level pickers, Commands, Run disabled while the engine runs, the next-level hint, the run output with its status chip, Propose result, Create issue, Ask planner and the runs table with the same columns.
  - Departures recorded as deviations: D-03, D-14, D-17, D-20 and D-22.
  - Departures not recorded: the test-plan card with its document path, type, status and an **Open** button is not built (only the step chip's tooltip shows the path), and there is no "How testing works" link. The link belongs to C2 (FR-17), so only the card is a gap (F-09).
- **Behaviour against `vLogs`:**
  - The following match the prototype: the file picker, the filter, Follow, one Collect button per target and Ask planner.
  - Additions: the session picker (needed by FR-16-04), sizes and sources in the file list, and the collected-files list (FR-16-03).
- **Output during a quiet period:** the stream holds lines back until the next line arrives (F-06).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Observations of the Report

### 5.1 Deviations D-01 to D-23

| Id | Disposition | Note |
|---|---|---|
| D-01 | Accept | Operator decision 2026-12-19. The wave-1 merge conflicts on the same line; the union of both lists passes (F-12, §2.0) |
| D-02 | Accept | The prompt governs. Planner: align design §5.2's route list at the next design revision |
| D-03 | Accept | Exposes the interpreter path (F-12, info) |
| D-04 | Accept | |
| D-05 | Accept | |
| D-06 | Accept | |
| D-07 | Accept | The start write enables `interrupted`; see F-07 for its failure path |
| D-08 | Accept | |
| D-09 | Accept | Verified by P-5 |
| D-10 | Accept | Together with O-07 |
| D-11 | Accept | |
| D-12 | Accept | Pending C2 (`api.openSession`, report O-02) |
| D-13 | Accept | |
| D-14 | Accept | |
| D-15 | Accept | |
| D-16 | Accept | Verified (§4.5) |
| D-17 | Accept | |
| D-18 | Accept | |
| D-19 | Accept | |
| D-20 | Accept | |
| D-21 | Accept | Verified (§4.2) |
| D-22 | Accept | |
| D-23 | Accept | Confirmed by the M4 and M10 runs (§6.0) |

### 5.2 Observations O-01 to O-10

| Id | Disposition | Note |
|---|---|---|
| O-01 | Accept; confirmed | The trial merge conflicts in `test_webui_screens.py` and `app.css`. Union resolution gives 1573 passed, 4 skipped (F-12) |
| O-02 | Accept | For C2 |
| O-03 | Accept (low) | For hardening |
| O-04 | Accept (low) | For hardening |
| O-05 | Accept (info) | |
| O-06 | **Raised** as F-08 (low) | Extended to the screens' line buffers |
| O-07 | Accept (low) | For hardening |
| O-08 | Accept (low) | The reverse direction is added as F-11 |
| O-09 | Accept (info) | |
| O-10 | Accept (info) | Pre-existing |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Mutations

Each mutation was applied to its own copy of the tracked files of `24f5134`, and the full offline suite was run there. Nothing was committed.

| Id | Mutation (audit's edit) | Failing tests (audit run) | Report §3.0 | Result |
|---|---|---|---|---|
| M0 | None (control copy) | none; 1498 passed, 4 skipped | — | Control passes |
| M1 | `targets()`: built-in only for `[]` or `""`, not for an absent key | `test_v1_builtin_when_absent`, `test_v1_builtin_without_config_file` | Same | Killed |
| M2 | `_run`: `break` after `status = "fail"` | `test_v3_run_fails_collect_still_runs` | Same | Killed |
| M3 | `check()`: engine-running refusal disabled | `test_v5_refusals`, `test_v5_engine_state_running_refuses`, `test_v14_collect_refused_while_engine_runs` | Same | Killed |
| M4 | `_terminate`: `os.kill` instead of `os.killpg` for SIGTERM and SIGKILL | `test_v6_cancel_ends_the_process_group` | Same | Killed |
| M5 | `substitute`: targets joined without `shlex.quote` | `test_v8_targets_with_space_one_argument_each` | Same | Killed |
| M6 | `listing()`: the below-`ai/`-or-readable-path check disabled | `test_v12_files` | Same | Killed |
| M7 | `_inside`: `path.absolute()` instead of `path.resolve()` (links followed) | `test_v12_files`, `test_v15_read_paths_and_targets` | Same | Killed |
| M8 | `read()`: `f.seek(0)` instead of `f.seek(offset)` | `test_v13_read_offsets` | Same | Killed |
| M9 | `read()`: list membership check removed | `test_v13_read_offsets`, `test_v15_read_paths_and_targets` | Same | Killed |
| M10 | `validate_targets`: leading `-` check disabled | `test_v8_targets_validation`, `test_v15_read_paths_and_targets` | Same | Killed |

No other test failed under any mutation.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Run | Result |
|---|---|
| `python3 -m pytest tests/engine tests/webui tests/core -q` at `24f5134` | 1498 passed, 4 skipped |
| Report baseline at `d55bb18` (not re-run) | 1460 passed, 4 skipped; +38 tests, no failure |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings (pre-existing, three design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |
| Trial merge of both wave-1 branches (§2.0) | 1573 passed, 4 skipped |

No regression.

### 7.2 Commit Scope

`git diff --stat d55bb18..24f5134` touches 16 files:

- the 10 new or changed files in `deliverable.files` (the two services, the six plugin files, `README.md` and `app.css`);
- the three new test modules;
- the report;
- the prompt move (`R100`);
- `tests/webui/test_webui_screens.py`, a one-line extension of one assertion (D-01, operator decision 2026-12-19).

The following are unchanged, as the prompt requires: `app.js`, `status.py`, `server.py`, `ai/core/`, `ai/engine/`, `ai/webui/src/chat/`, any manifest, any other plugin's `plugin.yaml`, the design, the requirements and `dev/task.md`.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

All findings are introduced defects on lines change-c33c9452 added. "SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | **High** | — | `tests.py:509–537` (`_command.pump`), `539–583` (`_run`) | **An output line over 64 KiB gives a false `pass` and an orphaned process.** `proc.stdout.readline()` uses asyncio's default stream limit (64 KiB). A longer line raises `ValueError`, which `_command` does not catch, because it catches only `TimeoutError`. `_run`'s `finally` then writes the record with the initial status `pass`, no exit code and no message, and the task ends with an unretrieved exception. The process group is never terminated: P-1's process was still running after the record was written. The runner then reports idle, so a second run may start, and GUI cleanup no longer reaches the orphan. Progress bars that redraw with `\r` and no `\n` reach this limit easily in `prepare` (deploy) and `collect` (pull logs) commands. If `prepare` hits it, the run never executes and is still recorded as `pass`. That result feeds the Outcome step and a T05 proposal. **Remediation:** read in chunks (`proc.stdout.read(n)`) and split lines in the runner, or raise the stream `limit` and cap the line length. Treat any exception in `_command` or `_run` as status `error` with a message, after `_terminate()`. Add a test with a line of more than 64 KiB in `prepare` and in `run` |
| F-02 | **Medium** | SR | `logs.py:99–105` (`_inside`), `127–132` (`add`), `143–147` | **A symbolic link inside the project escapes the allowed roots (CON-06).** `_inside` checks only that the real path lies inside the project. A link below a readable path, below `ai/`, or named `engine_*.LOG` in the state folder, whose target is any other project file, is listed and read. P-2 read a git-ignored `.env` through `logs/x.log → ../.env` and through `ai/state/engine_1.LOG → ../../.env`. The engine worker writes outside `ai/` within its write scope, so a model can plant such a link. "Ask planner about these lines" then sends the content to the planner provider. The prompt specified only "outside the project", so the session followed it, but CON-06 ("outside `ai/` it reads only the paths listed") is normative. **Remediation:** accept a file only when its real path lies below the real path of `ai/` or of the readable root that admitted the pattern. For engine logs, require the real path to lie below the real state or archive folder. Add V12 cases for both links |
| F-03 | Low | SR | `tests.py:208–236` (`validate_targets`) | **A targets entry with a leading `@` is passed to pytest, which reads arguments from a file.** pytest ≥ 8.2 treats `@name` as a file of arguments (argparse `fromfile_prefix_chars`). The prompt's rule refuses a leading `-` but not `@`. P-4: `@args` was accepted, and pytest tried to read `args`. Exploiting it needs the authenticated page and two project files (`@x` and `x`). It nevertheless breaks the intent of FR-06 that the browser supplies paths, not options. Under P02.11, a security-relevant low is treated as medium. **Remediation:** refuse a leading `@` as `-` is refused, and extend V15 and M10 |
| F-04 | Low | SR | `logs.py:47–48` (`_segments`), `85–92` (`fixed_part`) | **The fixed-part rule splits on `\`, the glob does not.** On POSIX, the pattern `logs\y.txt` has the fixed part `logs/y.txt` (below `logs/`), but it matches the project-root file `logs\y.txt` (P-3). Only the author of `ai/config.yaml` can trigger it, and that author can list readable paths anyway, so there is no gain in privilege. It is listed as security-relevant only because it bypasses the CON-06 check. **Remediation:** refuse `\` in patterns and readable paths, or compute the fixed part with `/` only |
| F-05 | Low | — | `plugins/logs/routes.py:186–190` | `offset` passes `str.isdigit()` for Unicode digits such as `²`, then `int()` raises, which gives 500 instead of 400 (P-4). **Remediation:** `raw.isascii() and raw.isdigit()` |
| F-06 | Low | — | `tests.py:496–507` (`_line`, `_flush`) | **Output is held back during a quiet period.** A line that arrives less than 0.2 s after the last publish is published only when a later line arrives or the run ends. P-6: lines printed at 0.03 s were published at 3.07 s. A hanging test, the case in which live output matters most, shows stale output (FR-15-05). **Remediation:** a timer flush of pending lines every `PUBLISH_INTERVAL` |
| F-07 | Low | — | `tests.py:461–465` (`start`) | `self.record` is set before the first `_write_record`. An `OSError` there, for example an unwritable state folder, gives a 500 and leaves a record with `ended` null and no task. Every later run is refused with "a test run is in progress", and Cancel does not clear it, until the GUI restarts. **Remediation:** write the record first, or reset `self.record` when the write fails |
| F-08 | Low | — | `tests.py:412, 497`; `plugins/tests/screen.js:369–372`; `plugins/logs/screen.js:83–87, 217` | **Unbounded output buffers (report O-06, extended).** `Runner.output` keeps every line of a run, and the Tests screen keeps every line as a DOM node. The Logs screen keeps every followed line and rebuilds the whole view on each poll that brings text. A long, verbose run or a followed log grows memory and redraw time without bound. **Remediation:** a bounded `deque(maxlen=OUTPUT_KEEP)` for the record lines (counts from the last lines), and caps on both screens |
| F-09 | Low | — | `plugins/tests/screen.js:192–208` | **Prototype parity (design §7.13, V-10).** `vTests` has a test-plan card with the T04 path, type, status and an **Open** button. The screen shows the plan only as a step chip, with the path as a tooltip. This departure is not recorded as a deviation. **Remediation:** add the card in hardening or C2 parity |
| F-10 | Info | — | `logs.py:191–210` (`read`) | `read()` recomputes the full listing, including recursive `**` globs, on every Follow poll (1 s per open Logs screen). The listed path is then opened by name, so a link swapped after the check is followed (a time-of-check window; F-02's fix narrows it). No action beyond F-02 unless profiling shows a cost |
| F-11 | Info | — | `tests.py:397–399`; batch A `engine_control.start` | **Report O-08 in both directions.** A test run checks the engine only at start. Batch A's engine start (`origin/claude/exciting-sagan-609v45`) does not know about GUI test runs, so an engine run can start during a test run. FR-15-06 requires only the first direction. Record for hardening if mutual exclusion is wanted |
| F-12 | Info | — | `plugins/tests/routes.py:59–72`; `tests/webui/test_webui_screens.py:56–58`; `app.css` | **Interpreter path and merge conflicts.** `GET /api/tests/` exposes the absolute interpreter path (D-03), and a `ManifestError` exposes the project path. Both reach only the authenticated page and no secret is involved, so no action is needed. Wave-1 merge: `test_t10_routes` and the end of `app.css` conflict with batch A. Resolve by keeping both sides (screens in order 10, 20, 30, 50, 60, 80, 90); the trial merge passes (§7.1) |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

These are pre-existing or outside the change's lines (P02.10.1); they are not findings.

- **O-01:** pytest node ids (`file::test`) are refused as missing targets, because `validate_targets` checks that the path exists. A targeted run cannot select a single test. This is a usability point for hardening.
- **O-02:** the Tests screen can miss `tests.output` events that arrive before the `POST /run` response sets the shown run. The full record replaces the lines when the run ends.
- **O-03:** when `cancel()` is called while a command is being started (between `create_subprocess_exec` and the assignment of `_proc`), it waits for that command to finish. The window is the start of a process, so it is a theoretical gap.
- **O-04:** a `ManifestError` text that contains an absolute path in a 500 body is the existing pattern of other plugin routes. It is pre-existing.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-c33c9452"
  title: "Verification audit — change-c33c9452 RC1 batch C1, Tests and Logs screens"
  date: "2026-12-19"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/services/tests.py, ai/webui/src/services/logs.py, ai/webui/src/plugins/tests/, ai/webui/src/plugins/logs/, app.css /* tests */ and /* logs */, tests/webui (d55bb18..24f5134 on origin/claude/vibrant-cannon-r1d311; not merged into main at audit time)"
  criteria:
    - "change-c33c9452 rational.requirements FR-01 to FR-07"
    - "prompt-c33c9452 constraints, V1 to V16, M1 to M10 and success criteria"
    - "design-7d400678 v1.25 §6.0, §7.8, §7.10, §7.13, §14.1, §14.2; requirements-7d400678 v1.1 CON-06, FR-15, FR-16, NFR-01"
    - "dev/README.md §7.1 RC1 rules"
    - "report-c33c9452 deviations D-01 to D-23 and observations O-01 to O-10"
    - "mutations M1 to M10 re-run on the full suite, each in its own copy"
    - "regressions: full suite at 24f5134; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
  exclusions:
    - "Smoke S1 to S6 (headless Chromium), left to the combined RC1 live check"
    - "Batch A (change-4ada53af) except the cross-batch merge and reset checks"

findings:
  critical: []
  high:
    - "F-01: an output line over 64 KiB ends the run with status pass, no exit code and the process group still running (tests.py _command, _run)"
  medium:
    - "F-02 (security-relevant): a symbolic link inside the project escapes the allowed roots; a git-ignored file becomes readable and can be sent to the planner (CON-06; logs.py _inside)"
  low:
    - "F-03 (security-relevant): a targets entry with a leading '@' is passed to pytest, which reads arguments from that file"
    - "F-04 (security-relevant): the fixed-part rule splits on backslash, the glob does not"
    - "F-05: offset with a Unicode digit gives 500 instead of 400"
    - "F-06: output lines are held back during a quiet period until the next line"
    - "F-07: a failed start write leaves the runner blocked until restart"
    - "F-08: unbounded output buffers in the runner and both screens (report O-06 extended)"
    - "F-09: Tests screen lacks the prototype's test-plan card with Open; departure not recorded"
  info:
    - "F-10: read() recomputes the full listing per Follow poll; time-of-check window on the listed path"
    - "F-11: engine start does not refuse during a GUI test run (O-08, reverse direction)"
    - "F-12: interpreter path in GET /api/tests/; wave-1 merge conflicts resolve by union (trial merge 1573 passed)"

observations:
  - "O-01: pytest node ids refused as missing targets"
  - "O-02: early tests.output events can be missed by the screen until the run ends"
  - "O-03: cancel during process start waits for that command"
  - "O-04: absolute path in ManifestError 500 bodies, pre-existing pattern"

metrics:
  items_audited: 8
  findings_total: 12
  findings_by_severity:
    critical: 0
    high: 1
    medium: 1
    low: 7
    info: 3

recommendations:
  - "One remediation round (dev/README.md §7.1 rule 3; P02.11): F-01, F-02, and the security-relevant lows F-03 and F-04"
  - "F-05 to F-09: record in dev/task.md for the hardening batch"
  - "F-11: record for hardening if mutual exclusion of engine and test runs is wanted"
  - "D-02: align design-7d400678 §5.2 route list at the next design revision"
  - "Wave-1 merge: resolve test_t10_routes and app.css by keeping both sides (F-12)"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-c33c9452"
  related_audits: []

notes: "Suite offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1): 24f5134 1498 passed, 4 skipped; trial merge with batch A 1573 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M10 killed with the report's failing sets; control copy passes. Probes P-1 to P-6 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-19"
    changes: ["Initial verification audit of change-c33c9452"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Closure Recommendation

- **Stop condition (P02.11): not met for change-c33c9452.**
  - No acceptance criterion is unmet as specified, and there is no regression.
  - Two introduced defects are of medium severity or higher: F-01 (high) and F-02 (medium, security-relevant).
- **Remediation round:** one is allowed (P02.11; dev/README.md §7.1 rule 3). Its scope is the findings of medium or higher severity and the security-relevant findings:
  - **F-01:** chunked or limit-safe output reading; any exception gives `error` after the process group is terminated; tests for an overlong line in `prepare` and `run`, with a mutation that restores `readline()` with the default limit.
  - **F-02:** real-path containment in `ai/` or the admitting readable root, and in the state or archive folder for engine logs; V12 cases for a link to a git-ignored file below a readable root and below the state folder; a mutation that restores the project-only check.
  - **F-03:** refuse a leading `@` in targets; V15 case; extend M10.
  - **F-04:** refuse `\` in patterns and readable paths, or compute the fixed part with `/` only; V12 case.
- **Merge:** the operator decides whether to merge `origin/claude/vibrant-cannon-r1d311` before or after the remediation. If it is merged first, the remediation branch starts from the new `origin/main`. Merging it as the second branch of wave 1 needs `--no-ff` and the union resolution of F-12.
- **Planner actions:**
  - Record this audit in `dev/task.md` against change-c33c9452: stop condition not met, and one remediation round for F-01 to F-04.
  - Record F-05 to F-09 and F-11 as deferred lows or info for the hardening batch (P02.11; dev/README.md §7.1 rule 4).
  - Revise design §5.2 for D-02 at the next design revision.
- **After remediation:** a verification audit of the remediation change (P02.10.1). The change then closes after the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-19 | Initial verification audit of change-c33c9452 |

---

Copyright (c) 2026 William Watson. MIT License.
