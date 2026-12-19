# Implementation Report: RC1 Batch C1, Tests and Logs Screens

Created: 2026 December 19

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

prompt-c33c9452 (change-c33c9452, issue-c33c9452; RC1 batch C1) is implemented.

- **FR-01:** `services/tests.py` `targets()` reads `webui.test_targets`. Invalid entries are listed in errors as `<name or index>: <field>: <reason>`. When the key is absent or empty, the built-in `local` target applies.
- **FR-02:** `Runner.start/run/cancel` runs prepare, run and collect as argument lists without a shell. Each command runs in the project root in its own process group, with a timeout per command. `{python}` and `{targets}` are substituted with `shlex.quote`, then the command is split with `shlex.split`. Output is published as `tests.output` events at most every 0.2 s. A run is refused while another test run or an engine run is in progress. Each run has a record in `<state_dir>/tests/t-<8 hex>.json`, and an unfinished record that is not the active run is listed as `interrupted`. Targets are prefilled per level from the active prompt's `tests/` paths.
- **FR-03:** plugin `tests` (order 60) with the four routes. The screen follows the prototype's `vTests` and has the five steps, the planner actions, Run, Cancel, streamed output, the next-level hint and the runs table.
- **FR-04:** `services/logs.py` `listing()`, `files()` and `read()`. Engine logs come from the state folder and the log archive. Pattern files must lie below `ai/` or the readable paths. Symlinks out of the project are skipped. `read()` reads from an offset and resets on truncation.
- **FR-05:** plugin `logs` (order 80): `GET /`, `GET /read`, `POST /collect`. The screen follows the prototype's `vLogs` and has the filter, Follow, Collect and Ask planner.
- **FR-06:** every new route sits under the existing middleware. Browser paths are allowed only from the file list (logs) or as validated targets (tests). V15 covers this.
- **FR-07:** the plugins README gains rows for `tests` and `logs` (v1.3).
- **Result:** full suite 1498 passed, 4 skipped, no failures (baseline 1460 passed, 4 skipped). V1 to V16 pass, M1 to M10 each fail their tests, smoke steps S1 to S6 pass, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/tests.py` | New: test targets, the runner, records, steps and prefilled targets (FR-01 to FR-03) |
| `ai/webui/src/services/logs.py` | New: log file listing and reads (FR-04) |
| `ai/webui/src/plugins/tests/plugin.yaml`, `routes.py`, `screen.js` | New: Tests plugin (FR-03) |
| `ai/webui/src/plugins/logs/plugin.yaml`, `routes.py`, `screen.js` | New: Logs plugin (FR-05) |
| `ai/webui/src/plugins/README.md` | §4.0 rows `tests` and `logs`; Version History 1.3 (FR-07) |
| `ai/webui/static/app.css` | Sections `/* tests */` and `/* logs */` appended; no existing rule changed |
| `tests/webui/test_webui_tests_service.py` | New: V1 to V9 |
| `tests/webui/test_webui_tests_screen.py` | New: V10, V11, V16 (Tests) |
| `tests/webui/test_webui_logs.py` | New: V12 to V15, V16 (Logs) |
| `tests/webui/test_webui_screens.py` | `test_t10_routes`: the expected screen list gains `tests` and `logs` (D-01, operator decision 2026-12-19) |
| `dev/reports/report-c33c9452-webui-tests-logs.md` | This report |
| `dev/prompt/prompt-c33c9452-webui-tests-logs.md` | Moved to `dev/prompt/closed/` |

The session did not change `app.js`, `status.py`, `server.py`, `ai/core/`, `ai/engine/`, `ai/webui/src/chat/`, any manifest, any other plugin's `plugin.yaml`, the design, the requirements or `dev/task.md`.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (`d55bb18`, before any edit): `python3 -m pytest tests/engine tests/webui tests/core -q` gave 1460 passed, 4 skipped. Linter: 0 errors, 4 warnings. Protocol checker: 0 errors, 0 warnings.

**Final** (`a1482c2`): 1498 passed, 4 skipped, no failures. The checkers give the same results as the baseline.

| Case | Test(s) | Result |
|---|---|---|
| V1 | `test_v1_*` (5) | Pass. Built-in target when the key is absent, the file is missing or the list is empty. A configured list replaces it. Errors name the field; duplicate names and a bad timeout are also refused |
| V2 | `test_v2_pass_runs_all_steps_in_order`, `test_v2_output_events_are_batched` | Pass. Status pass, lines in order, record with exit codes and argument lists; fewer events than lines |
| V3 | `test_v3_*` (5) | Pass. fail with collect run; error without run; error after a pass; fail kept when collect fails after a fail; error for a missing executable |
| V4 | `test_v4_summary_parsing`, `test_v4_counts_in_record` | Pass |
| V5 | `test_v5_refusals`, `test_v5_engine_state_running_refuses` | Pass; nothing started |
| V6 | `test_v6_cancel_ends_the_process_group`, `test_v6_timeout` | Pass. Cancelled, and the grandchild in the group is gone. A 1 s timeout gives error with `timeout` |
| V7 | `test_v7_engine_reset_keeps_test_records` | Pass (`orchestrator.reset_state`) |
| V8 | `test_v8_*` (3) | Pass. One argument per target, also with a space. `webui.python`, `~/` expanded, else `sys.executable`. Target validation |
| V9 | `test_v9_record_without_ended_is_interrupted` | Pass |
| V10 | `test_v10_routes_and_events`, `test_v10_refusals_and_cancel` | Pass (real plugin folder, events from the hub) |
| V11 | `test_v11_steps`, `test_v11_prefill_per_level` | Pass |
| V12 | `test_v12_files`, `test_v12_pattern_below_ai_and_defaults`, `test_v12_fixed_part` | Pass |
| V13 | `test_v13_read_offsets` | Pass |
| V14 | `test_v14_collect`, `test_v14_collect_refused_while_engine_runs` | Pass |
| V15 | `test_v15_post_routes_refused_without_token_cookie_or_origin`, `test_v15_read_paths_and_targets` | Pass; a marker command never ran |
| V16 | `test_v16_tests_screen_static`, `test_v16_logs_screen_static` | Pass |

**Mutations** (not committed). Each was applied to its own copy of the working tree, then the full offline suite was run:

| Mutation | Failing tests |
|---|---|
| M1 built-in target not used when the key is absent | `test_v1_builtin_when_absent`, `test_v1_builtin_without_config_file` |
| M2 collect skipped after a failing run | `test_v3_run_fails_collect_still_runs` |
| M3 engine-running refusal removed | `test_v5_refusals`, `test_v5_engine_state_running_refuses`, `test_v14_collect_refused_while_engine_runs` |
| M4 cancel signals only the child (SIGTERM and SIGKILL) | `test_v6_cancel_ends_the_process_group` |
| M5 targets joined without quoting | `test_v8_targets_with_space_one_argument_each` |
| M6 readable_paths rule removed | `test_v12_files` |
| M7 symlinks followed | `test_v12_files`, `test_v15_read_paths_and_targets` |
| M8 read ignores the offset | `test_v13_read_offsets` |
| M9 `read` accepts a path not in the list | `test_v13_read_offsets`, `test_v15_read_paths_and_targets` |
| M10 a targets entry starting with '-' accepted | `test_v8_targets_validation`, `test_v15_read_paths_and_targets` |

No other test failed under any mutation (each run: the listed failures, all others passed). M4 and M10 were checked before the run and strengthened (D-23).

**Smoke** (headless Chromium 1440x900, Node Playwright, `create_app` on 127.0.0.1:8731). The project was a temporary git repository with one work item `aaaaaaa1` (change and prompt). The prompt's deliverables were `tests/test_ok.py` (passing) and `tests/check_bad.py` (failing, so not collected by a whole-suite run). The project also held an engine log, `logs/app.log`, the built-in test target and a stub planner provider.

| Step | Result |
|---|---|
| S1 | Pass. Item preselected, target `local`. Level full suite: empty targets, command `["…/python3","-m","pytest","-q"]` shown. Run: output streamed, status pass. No hint after the full suite (the last level, D-14). A targeted run of `tests/test_ok.py` passed and showed `Next level: integration` |
| S2 | Pass. Targeted prefilled `tests/test_ok.py` and `tests/check_bad.py` from the prompt. Run: fail. `Propose result document (T05)`, `Create issue with planner` and `Ask planner about the failures` shown |
| S3 | Pass. The runs table lists the three runs newest first (fail, pass, pass). The first smoke run listed two runs of the same second in the wrong order; fixed in `a1482c2` (D-19) |
| S4 | Pass. The list holds `logs/app.log` (pattern) and `ai/state/engine_20261219_100000.LOG` (engine). The filter `error` narrows the engine log to `ERROR gate failed` |
| S5 | Pass. With Follow on, a line appended to `logs/app.log` appears within a second |
| S6 | Pass. With the filter `ERROR` and the session Project, the project session's last user message is `Explain these log lines.`, then `File: logs/app.log, filter "ERROR"` and the one matching line |

Console: no message and no page error in the passing run.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same pre-existing warnings in three design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

| ID | Deviation or judgement call | Reason |
|---|---|---|
| D-01 | `tests/webui/test_webui_screens.py::test_t10_routes`: the expected screen list gains `("tests", "Tests", 60)` and `("logs", "Logs", 80)`. The file is not in `deliverable.files`, and an existing assertion changed | The assertion lists the real plugin folder exactly, so any new plugin breaks it. The session stopped and asked; the operator chose to extend the assertion (2026-12-19). Batch A changes the same line (O-01) |
| D-02 | Design §5.2 lists `GET /api/tests/{uuid}` and `GET /api/logs/{file}?tail=n`; the prompt's routes are built (`GET /api/tests/?uuid=`, `GET /api/logs/read?path=&offset=`) | The prompt governs where it is more specific |
| D-03 | `GET /api/tests/` also returns `prefill` (targets per target and level), `python` and `engine_running`. Each target carries `display`, its argument lists with `{python}` substituted and the argument `{targets}` kept; the screen replaces that argument with the targets field | Needed to show the substituted argument lists read-only without a further route. A `{targets}` inside a longer token is shown unsubstituted |
| D-04 | `GET /api/logs/` also returns `targets` (targets with a collect command) and `items` (open work items for the session picker) | The Logs screen needs both. Reading them from other plugins' routes would couple the plugins |
| D-05 | The runs list (`runs` in `GET /api/tests/`) leaves out each record's output; `GET /api/tests/runs/{id}` returns it | A record holds up to 2000 lines |
| D-06 | The last `tests.output` event of a run also carries `ended: true` and `status` | The screen learns of the end without waiting for the poll's state event |
| D-07 | The record is written at the start (ended null) and at the end. It also holds `message` (the reason for an error) and, for a Logs collect, `kind: collect` | The start write makes `interrupted` detectable. `message` carries the `timeout` text of V6 |
| D-08 | A command that times out or cannot start gives error. After run, collect still runs | The prompt is silent. Collected logs help most after a failed or hung run |
| D-09 | On application cleanup an active run is cancelled (status cancelled); only a hard kill of the GUI leaves `interrupted` | No test process outlives a GUI that stops normally |
| D-10 | A Logs collect is recorded in `<state_dir>/tests/` (uuid and level null, `kind: collect`). It appears in the Tests runs list only when no work item is selected | It runs through the tests runner, as specified; the record keeps its output and exit code |
| D-11 | Deliverable `files` entries holding several comma-separated paths are split; each part under `tests/` counts | Prompts such as prompt-c33c9452 itself write `"a.py, b.py"` in one entry |
| D-12 | "Create issue with planner" creates a new session and sends the message, but the session is not opened in the chat region. The same holds for messages to the Project session from Logs. The screen names the session that received the message | The plugin API opens only work item sessions (`api.openPlannerSession`), and `app.js` is not changed in this batch (§14.2) |
| D-13 | CSS classes are prefixed (`tests-wf`, `tests-step`, `tests-kv`, `tests-log`, `logs-view`, …) instead of the prototype's `.wf`, `.kv`, `.log` | Avoids clashes with batch A's sections in the same file |
| D-14 | S1: the full suite is the last built-in level, so no hint follows it. The hint was checked after a targeted pass. The hint is a link that selects the suggested level | The built-in levels end with the full suite |
| D-15 | The test code step is done when the targeted paths are non-empty and all exist | An item without targeted paths has no test code to show |
| D-16 | `uuid` in `GET /api/tests/` and `POST /api/tests/run` must be 8 hex digits (400, field `uuid`) | Input validation of a browser value |
| D-17 | With no open work item, the level picker offers only `full suite` when the target has it | The edge case asks for the full-suite run without an item |
| D-18 | `webui.readable_paths` entries under `ai/` are listed as errors. `loop.log_archive_dir` may be absolute when it lies inside the project | `ai/` is readable anyway. The engine accepts an absolute archive folder |
| D-19 | Run timestamps carry milliseconds | Smoke S3 found that runs started in the same second were listed in random order |
| D-20 | Propose result (T05) is offered for finished runs with a work item and status pass, fail or error. Ask planner about the failures needs a work item. Create issue is offered for fail and error | Cancelled and interrupted runs have no result to report. Without an item there is no item session |
| D-21 | The Logs screen shows the last 256 KB of a larger file (a second read from `size − 256 KB`; the first, partial line is dropped) | The read limit of the service. A log's end is what matters |
| D-22 | The step chip "Run" shows the latest status in brackets | It shows the run state at a glance; the prototype has only the tick |
| D-23 | V6 (grandchild with detached output, 600 s) and V8/V15 (an existing file named `-k`) were made stricter before the mutation run | Without the change M4 (the grandchild exits on its own) and M10 (`-k` refused as missing) would survive |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: `test_t10_routes` lists the real plugin folder exactly. Every plugin batch edits the same line: batch A (engine 50, git 90) will conflict with D-01 at the second merge of wave 1.
- O-02: The plugin API cannot open a Project or new session in the chat region (D-12). An `api.openSession(id)` in `app.js` (batch C2) would close this gap.
- O-03: Run records live in the state folder, so each record write raises a `state` event for the area `engine` and invalidates the cached service results (small extra work per run).
- O-04: `POST /api/logs/collect` keeps the request open until the collect ends (up to the target's timeout, default 3600 s). The Logs screen shows no progress meanwhile.
- O-05: Reads split at a byte offset can cut a UTF-8 character; it is shown with a replacement character.
- O-06: The runner's in-memory output buffer grows for the whole run; only the record is capped at 2000 lines.
- O-07: With no work item selected, the Tests runs list shows all runs, those of other items included.
- O-08: The engine-running refusal reads `run.json` at request time; an engine started immediately afterwards can overlap a test run (inherent in the read-only check).
- O-09: Python Playwright is not installed in the cloud container; the smoke used the preinstalled Node Playwright.
- O-10: The linter's 4 warnings (three design documents) are pre-existing.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/vibrant-cannon-r1d311`
- **Starting commit:** `d55bb18` (origin/main at the session start)

| Commit | Message |
|---|---|
| `74ba986` | feat(webui): test targets and test runner service (change-c33c9452 FR-01, FR-02) |
| `820dbfb` | test(webui): V1 to V9 for the test runner service (change-c33c9452) |
| `c782213` | feat(webui): Tests screen (change-c33c9452 FR-03) |
| `053cfa1` | test(webui): V10, V11 and the Tests part of V16 (change-c33c9452) |
| `cec5e77` | feat(webui): log service and Logs screen (change-c33c9452 FR-04, FR-05) |
| `ac4676e` | test(webui): V12 to V15 and the Logs part of V16 (change-c33c9452) |
| `2272fb3` | docs(webui): plugins README rows for tests and logs (change-c33c9452 FR-07) |
| `7a8093f` | test(webui): V6 and V15 kill the process-group and leading-dash mutations (change-c33c9452) |
| `a1482c2` | fix(webui): run records carry milliseconds, so runs of one second list in order (change-c33c9452 FR-02) |
| (this commit) | docs(dev): report-c33c9452; close prompt-c33c9452 |

The branch is pushed. It is not merged, and no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-19 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
