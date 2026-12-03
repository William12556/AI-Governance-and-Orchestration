# Implementation Report: Web GUI Dashboard and Work Items (prompt-1577d969)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations from this prompt](#50-deviations-from-this-prompt)
- [6.0 Observations](#60-observations)
- [7.0 Session branch, starting commit and commit hashes](#70-session-branch-starting-commit-and-commit-hashes)
- [Version History](#version-history)

---

## 1.0 Summary

- FR-01 to FR-10 are implemented. No stop condition was met: no FR conflicted with existing code, tests or the design, the baseline suite had no failures, and both checkers report the same results on `dev/` as at the baseline.
- The full suite gives 1033 passed and 4 skipped (baseline: 962 passed, 4 skipped). The 71 new test cases pass. The existing engine-mcp tests pass unchanged.
- Mutations M1 to M11 each fail their named tests (§3.3).
- The headless Chromium smoke test passes, with no console message (§3.5).
- The interpretations that go beyond the prompt's text are listed in §5.0. The open points for the planner and the operator's browser check are in §6.0.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Status | Contents |
|---|---|---|
| `ai/core/src/engine_control.py` | new (FR-01) | `STATE_FILES`, `RUN_RECORD`, `BUDGET_FILE`; `present_state_files(state_dir)`, `shipped(state_dir)`, `blocked(state_dir)`, `pid_alive(pid)`, `engine_state(state_dir, pid_alive=pid_alive)`, `read_budget(state_dir)`; private `_read_text`, `_valid_record`, `_percent`. Imports `datetime`, `json`, `os`, `re`, `pathlib`, `typing` only |
| `ai/core/src/docs.py` | new (FR-02) | `first_yaml_block(path)`, `title(path)`; private `_first_yaml_text(text)` (line scanner of fenced blocks; a ```` ```yaml ```` line inside another block does not open one). Imports `os`, `typing`, `yaml` only |
| `ai/engine/mcp/server.py` | modified (FR-01) | `import engine_control`; `engine_status` uses `engine_control.present_state_files`, `shipped`, `blocked`; `_STATE_REL` and the local `_STATE_FILES` removed; `_pid_alive` and the `mcp-run.json` handling unchanged |
| `ai/webui/src/services/__init__.py` | new (FR-05) | `Cache.get(project_root, hub, compute)`: the last result per project, valid while the same hub reports the same `generation`; `Cache.clear()`; one lock per cache |
| `ai/webui/src/services/items.py` | new (FR-03, FR-05) | `items(project_root, manifest) -> {items, warnings}`, `item(project_root, manifest, uuid)`, `find(result, uuid)`, `cached_items(project_root, hub, manifest_fn)`, `run_git(project_root, *args)`, `commit_times(project_root, prefix)` (one `git log --format=%x00%ct --name-only -- ai/workspace` pass), `dirty_paths(project_root, prefix)` (`git status --porcelain -z --untracked-files=all -- ai/workspace`); private `_git_prefix` (`git rev-parse --show-prefix`), `_title`, `_chips`, `_next_action`, `_build` |
| `ai/webui/src/services/status.py` | new (FR-04, FR-05) | `dashboard(project_root, manifest, work=None, now=None)`, `cached_dashboard(project_root, hub, manifest_fn)` (shares the cached items), `git_info(project_root)` (`git rev-parse`, `git status --porcelain`, `git rev-list --count @{upstream}..HEAD`) |
| `ai/webui/src/plugins/dashboard/plugin.yaml`, `routes.py`, `screen.js` | new (FR-06, FR-07) | id `dashboard`, label Dashboard, order 10; `GET /api/dashboard/` via `asyncio.to_thread`; screen with the Engine, Engine context budget and Git cards, Waiting for you (entries with a UUID open Work items details), Pipeline (a count opens Work items filtered to its stage), Notices |
| `ai/webui/src/plugins/items/plugin.yaml`, `routes.py`, `screen.js` | new (FR-06, FR-08) | id `items`, label Work items, order 20; `GET /api/items/`, `GET /api/items/{uuid}` (404 `{error}`) via `asyncio.to_thread`; screen with search, stage filter, Show closed, sorted table and details panel |
| `ai/webui/src/plugins.py` | modified (FR-05, FR-09) | `RESERVED_IDS = ("shell", "events")`; a `plugin.yaml` that cannot be read or parsed gives one line with the first line of the error; `PluginContext(project_root, publish, hub=None)` with `hub` |
| `ai/webui/src/events.py` | modified (FR-05, FR-09) | `GENERATION_AREAS`; `EventHub(..., resolvers=None)` with `generation` (incremented by `publish` for a `state` event naming workspace, engine or config) and `reresolve(new)`; `poll_once` re-resolves the areas with a resolver after a poll that reports `config` |
| `ai/webui/src/server.py` | modified (FR-05, FR-09) | The hub gets `resolvers={"engine": lambda: paths.state_dir(root)}`; `PluginContext` receives the hub |
| `ai/webui/src/plugins/README.md` | modified (FR-09) | v1.1: `api.open`, `api.params`, `ctx.hub`; reserved ids; §4.0 Core Plugins |
| `ai/webui/static/app.js` | modified (FR-09) | `select(id, params)`; `api.params`; `api.open(screenId, params)` (ignored once the screen is no longer active) |
| `ai/webui/static/app.css` | modified (FR-07, FR-08) | `--ok`, `--warn`; card, grid, table, chip, pipeline, alert, UUID, link-button and fill-layout rules from the mockup (FR-01-08: `.fill`, `.tscroll`, `.details`) |
| `ai/webui/requirements.txt` | modified (FR-09) | `aiohttp>=3.10,<4` |
| `tests/core/test_engine_control.py` | new (FR-10) | T1, T2, T3, T15 (names in §3.2) |
| `tests/core/test_docs.py` | new (FR-10) | T4 |
| `tests/webui/fixture_project.py` | new (FR-10) | Git fixture project with three work items (`build`, `git`, `write`, `doc`, `blobs`, `approvals_yaml`) |
| `tests/webui/test_webui_services.py` | new (FR-10) | T1 comparison with Overwatch, T5 to T9 |
| `tests/webui/test_webui_screens.py` | new (FR-10) | T10, T12, T13, T14 |
| `tests/webui/test_webui_plugins.py` | modified, cases added (FR-10) | T11: case `invalid-yaml` in `test_t9_invalid_plugins` with a one-line assertion for every case; `test_t11_reserved_ids_refused` |
| `dev/reports/report-1577d969-webui-dashboard-items.md` | new | This report |
| `dev/prompt/prompt-1577d969-webui-dashboard-items.md` | moved to `dev/prompt/closed/` | Prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

### 3.1 Counts

| Run | Command | Result |
|---|---|---|
| Baseline (629f296, before any edit) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 962 passed, 4 skipped |
| Final (abdc7f8) | same | 1033 passed, 4 skipped |

Environment: Linux container, Python 3.13.18, aiohttp 3.14.5, yarl 1.25.1 (`pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`).

### 3.2 New tests (71 cases)

| Test | Module | Cases |
|---|---|---|
| T1 | `tests/core/test_engine_control.py` | `test_t1_engine_state_precedence` (9: live record with BLOCKED.md, BLOCKED.md with .complete, .complete, ended record, record with a dead pid, invalid record, unparsable record, task.md only, empty), `test_t1_missing_folder_is_idle`, `test_t1_stale_marker_rule` (5), `test_t1_fields` |
| T1 | `tests/webui/test_webui_services.py` | `test_t1_engine_state_matches_overwatch` (12 states; status and every field equal Overwatch's `_read_engine_state` with the same injected liveness) |
| T2 | `tests/core/test_engine_control.py` | `test_t2_read_budget` (7: no file, static report, 50 %, 80 %, 85 %, 95 %, 96 %) |
| T3 | `tests/core/test_engine_control.py` | `test_t3_engine_status_unchanged` (engine-mcp output equals the main 4559a4c logic on a state folder with BLOCKED.md, a `.complete` symlink and state files, then with a regular `.complete`; `_STATE_REL` absent), `test_t3_helpers` |
| T4 | `tests/core/test_docs.py` | `test_t4_first_yaml_block_and_title` (12), `test_t4_unreadable` |
| T5 | `tests/webui/test_webui_services.py` | `test_t5_items_titles_chips_next_actions_closed`, `test_t5_document_missing_gives_planner`, `test_t5_closed_needs_every_document_closed` |
| T6 | `tests/webui/test_webui_services.py` | `test_t6_last_activity_commit_time_then_file_time` |
| T7 | `tests/webui/test_webui_services.py` | `test_t7_dashboard_waiting_git_pipeline` (local bare repository as upstream), `test_t7_not_a_git_repository` |
| T8 | `tests/webui/test_webui_services.py` | `test_t8_notices` |
| T9 | `tests/webui/test_webui_services.py` | `test_t9_cache_follows_state_events` |
| T10 | `tests/webui/test_webui_screens.py` | `test_t10_routes` |
| T11 | `tests/webui/test_webui_plugins.py` | `test_t9_invalid_plugins[invalid-yaml]`, `test_t11_reserved_ids_refused` (2) |
| T12 | `tests/webui/test_webui_screens.py` | `test_t12_engine_area_follows_config`, `test_t12_generation_counts_state_events` |
| T13 | `tests/webui/test_webui_screens.py` | `test_t13_static_checks` (3: both screens, `app.js`), `test_t13_shell_api_open` |
| T14 | `tests/webui/test_webui_screens.py` | `test_t14_aiohttp_floor` |
| T15 | `tests/core/test_engine_control.py` | `test_t15_no_import_of_other_components` (2) |

### 3.3 Mutations

Each mutation was applied to a temporary copy of the working tree; the full offline suite ran on the copy. The first failing test is the first in pytest's summary (order: `tests/engine`, `tests/webui`, `tests/core`).

| Mutation | Failed | First failing test | Named test fails |
|---|---|---|---|
| M1 stale-marker rule removed in `engine_state` | 5 | `test_webui_services.py::test_t1_engine_state_matches_overwatch[stale-blocked-ended]` | T1 yes (also `test_t1_stale_marker_rule`, `test_t1_fields`) |
| M2 budget warn compared with `>` | 1 | `test_engine_control.py::test_t2_read_budget[... 80% ...-warn-80.0]` | T2 yes |
| M3 `shipped` counts a symlink | 3 | `tests/engine/test_engine_mcp.py::test_non_regular_complete_is_not_shipped[symlink]` | T3 yes (`test_t3_engine_status_unchanged`, `test_t3_helpers`) |
| M4 `title` ignores `*_info` keys | 7 | `test_webui_services.py::test_t5_items_titles_chips_next_actions_closed` | T4 yes (4 cases) |
| M5 approval next action mapped to Planner | 2 | `test_webui_services.py::test_t5_items_titles_chips_next_actions_closed` | T5 yes |
| M6 closed true when any document is closed | 1 | `test_webui_services.py::test_t5_closed_needs_every_document_closed` | T5 yes |
| M7 uncommitted documents use the commit time | 1 | `test_webui_services.py::test_t6_last_activity_commit_time_then_file_time` | T6 yes |
| M8 closed items counted in the complete entry | 1 | `test_webui_services.py::test_t7_dashboard_waiting_git_pipeline` | T7 yes |
| M9 cache ignores the generation | 1 | `test_webui_services.py::test_t9_cache_follows_state_events` | T9 yes |
| M10 reserved ids accepted | 2 | `test_webui_plugins.py::test_t11_reserved_ids_refused[shell]` | T11 yes |
| M11 engine area not re-resolved | 1 | `test_webui_screens.py::test_t12_engine_area_follows_config` | T12 yes |

### 3.4 Service timing

Fixture of 300 documents (100 work items with issue, change and prompt documents, one commit), three calls each, uncached:

| Call | Seconds |
|---|---|
| `items.items` | 0.119, 0.107, 0.072 |
| `status.dashboard` (includes `items.items`) | 0.093, 0.089, 0.111 |

### 3.5 Browser smoke (headless Chromium, not committed)

Fixture project from `tests/webui/fixture_project.py` with `ai/webui`, `ai/core` and `ai/engine` linked in, an ended `run.json`, a current `BLOCKED.md` and a context budget of 85 %; served by `ai/webui/src/server.py --no-browser`.

- Dashboard: Engine card `BLOCKED` with `prompt-bbbbbbb2-beta.md`; budget `85 %`, `warn`; Git `4 changed`, `no upstream`. Waiting for you (4): `Approve change of aaaaaaa1 Alpha title`, `Ready to run: bbbbbbb2 Beta title`, `Engine run BLOCKED: prompt-bbbbbbb2-beta.md`, `4 uncommitted changes`. Pipeline: issue 0, change 1, prompt 0, implement 1, accept 0, complete 0. Notice: `Engine context budget at 85 %`.
- Pipeline count `change` opened Work items with the filter `change` and one row (aaaaaaa1); the sidebar marked Work items active.
- Filter all with Show closed listed aaaaaaa1, bbbbbbb2, ccccccc3 in that order (change, implement, complete).
- Selecting bbbbbbb2 showed `Details: bbbbbbb2 Beta title · path change_sourced` with change, prompt (done, with evidence paths), implement (current), accept (pending); the table and the details panel were both visible, the details panel directly below the table.
- The Waiting for you entry for aaaaaaa1 opened Work items with its details panel.
- Console and page errors: none.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline (629f296) | After the change |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings, identical to the baseline (missing `metadata.schema_type` in `design-14e05e35`, `design-7d400678` and `design-eb782f83`; one anchor not found in `design-eb782f83`); checked after the prompt move |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from this prompt

No FR conflicted with existing code, tests or the design. The following points go beyond, or interpret, the prompt's text:

1. `GET /api/items/` returns `stages` (the manifest's stage ids in order) besides `items` and `warnings`. FR-08's stage filter ("each manifest stage") and sort ("current stage in manifest order") need the stage list, which the work items alone do not give when a stage has no item. T10 checks the added key.
2. `items.items()` returns `{items, warnings}` rather than a bare list, as FR-03 asks for the warnings to be returned with the list.
3. FR-03 names three kinds of missing entry. `stages.scan` produces a fourth at the loop stage: `<stage>: the approval does not match the current documents (...)` (`_flag_stale_approvals`). It is mapped to `{You, 'approve <stage>'}` with the stage of the entry, since it asks the operator to re-approve. The Dashboard then lists it under Waiting for you as an approval.
4. Without a valid run record, `engine_state` gives `task_ref` null (Overwatch's rule). The Waiting for you text is then `Engine run BLOCKED` without `: <task_ref>`, instead of `Engine run BLOCKED: None`.
5. T2 adds an 80 % case. With only the listed inputs (50, 85, 96 % against warn 80), M2 (`>` instead of `>=`) would not fail T2.
6. T3 is in `tests/core/` although it imports engine-mcp's `server.py`; the T1 comparison with Overwatch is in `tests/webui/`. `deliverable.files` names only `tests/core/` and `tests/webui/`; design §13.0 v1.1 reserves `tests/core/` for tests of `ai/core/` alone.
7. Commit grouping: `events.py` and `server.py` carry both FR-05 (generation) and the 1b item of FR-09 (re-resolved engine area), so they are in the `feat(webui)` commit; the `fix(webui)` commit holds `plugins.py` and `requirements.txt`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Pre-existing, noticed in passing, not fixed:

- `stages.scan` leaves `current_stage` null for an item whose documents select no path (anomaly "no document selects a stage path"); by FR-03 and FR-04 such an item shows Complete and counts as complete. With the software-engineering manifest it cannot occur, since every evidence stage is a `detect` stage.
- The stage-level anomaly `<stage>: documents in both the active and the closed folder` names no work item; shown "as reported" (FR-04), the notice does not say which item it concerns.
- Overwatch's `_read_engine_state` and `_read_budget` now duplicate `engine_control.py` until Overwatch is removed (design §7.1 v1.3, intended).

Open points for the planner:

- Caching (FR-05) keeps git counts and engine liveness until the next state event for workspace, engine or config. A commit, a push or a change to files outside the watched areas, or an engine process that ends without writing `run.json`, is shown only after such an event.
- `git status --porcelain` counts entries of the whole repository; for a project nested in a larger repository this includes changes outside the project (FR-04 as written).
- `ai/core/README.md` needs `engine_control.py` and `docs.py` added (notes of the prompt).

What the operator should check in the browser (GTach):

- Dashboard: the three cards, Waiting for you with links to the item details, pipeline counts opening filtered Work items, notices; the screen updates when a document or the state folder changes.
- Work items: search, stage filter, Show closed, sort order, inactive highlight; in the over/under layout with the default chat height (60 %), the context panel is short: the table shrinks to about 90 px and scrolls while the details panel stays below it. Check this at the usual window size and in side-by-side layout.
- Light and dark appearance of the new chips, alerts and link buttons.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

| Item | Value |
|---|---|
| Session branch | `claude/eager-knuth-z1ajhn` |
| Starting commit | `629f2967b0f59acbbbd1b7e2c150b4a2ce577bd1` (main 4559a4c plus the triple documents of change-1577d969) |

| Commit | Message |
|---|---|
| `79e9bed` | feat(core): engine_control and docs modules (change-1577d969) |
| `4f82787` | refactor(engine): engine-mcp engine_status uses engine_control (change-1577d969) |
| `5545f75` | fix(webui): one-line plugin.yaml error, reserved ids, aiohttp floor (change-1577d969) |
| `a5acda2` | feat(webui): read-only Dashboard and Work items (change-1577d969) |
| `abdc7f8` | test: Dashboard, Work items, engine_control and docs (change-1577d969) |
| following `abdc7f8` | docs(dev): report-1577d969; close prompt-1577d969 (this report; its own hash cannot be stated here) |

The branch is pushed; it is not merged and no pull request is opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: FR-01 to FR-10 implemented; full suite 1033 passed, 4 skipped; M1 to M11 fail their named tests; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
