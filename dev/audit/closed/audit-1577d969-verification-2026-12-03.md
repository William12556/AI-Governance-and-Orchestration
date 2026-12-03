# Verification Audit — Web GUI Dashboard and Work Items (change-1577d969, change-b572aa29)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** two changes, audited together as change-b572aa29 v1.0 states.
  - **change-1577d969** (issue-1577d969; prompt-1577d969, closed; report-1577d969 v1.0). Starting commit `629f296`, which is `main` `4559a4c` plus the planner's triple documents. Commits: `79e9bed` (FR-01, FR-02), `4f82787` (FR-01, engine-mcp), `5545f75` (FR-09: plugin loader and aiohttp floor), `a5acda2` (FR-03 to FR-09), `abdc7f8` (FR-10) and `de7a797` (report, prompt move).
  - **change-b572aa29** (issue-b572aa29; prompt-b572aa29 with amendment 1, closed; report-b572aa29 v1.1). Session 1 at `4da4ff6` made `ac300dd` (stop report v1.0). Session 2 made `ad10d8a` (merge of `origin/main` at `ad24c70`, amendment 1), `a32971c` (FR-01, FR-02), `48459e8` (tests) and `0a5632f` (report v1.1, prompt move).
  - `0a5632f` is an ancestor of `main`. The planner commit `34fb18f` that follows changes documents only. Line references below are to `0a5632f`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). `dev/README.md` puts `dev/` in place of `ai/workspace/`. This session did not implement either change. It treated the issue, change, prompt and report documents as claims, and it changed no source, test or governance file.
- **Verdict:**
  - prompt-1577d969 FR-01 to FR-10 and prompt-b572aa29 FR-01 and FR-02 are implemented. Each test case (T1 to T15 of prompt-1577d969; T1 and T2 of prompt-b572aa29) has a test, and all of them pass.
  - All 14 mutations were re-run against the full offline suite, and each is killed by its named test. This covers M1 to M11 of prompt-1577d969 at `de7a797` and at `0a5632f`, and M1 to M3 of prompt-b572aa29 at `0a5632f`.
  - Suite results:
    - `4559a4c`: 962 passed, 4 skipped.
    - `de7a797`: 1033 passed, 4 skipped.
    - `ad10d8a`: 1033 passed, 4 skipped.
    - `0a5632f`: 1035 passed, 4 skipped.
    - No regression. The engine-mcp tests are unchanged and pass.
  - Both checkers on `dev/` give identical output at `4559a4c`, `629f296`, `de7a797`, `ad10d8a`, `0a5632f` and `34fb18f`.
  - engine-mcp `engine_status` returns byte-identical JSON at `4559a4c` and `0a5632f` on the same state folder.
  - The implementation commits touch only `deliverable.files` of each prompt, the amendment 1 test edit, the reports and the prompt moves.
  - Findings: none. The Work items table header overlap is already recorded in `dev/task.md` and is not raised again.
- **Recommendation:** close change-1577d969 and change-b572aa29 with their issues and reports. The P02.11 change stop condition is met for both (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read governance P02.10 and P02.11 and the claim documents:
  - issue-1577d969, change-1577d969 v1.1, prompt-1577d969 (closed) and report-1577d969 v1.0.
  - issue-b572aa29, change-b572aa29 v1.2, prompt-b572aa29 (closed, amendment 1) and report-b572aa29 v1.1.
  - `dev/task.md` row `7d400678`.
- Created detached worktrees in the session scratchpad at `4559a4c`, `629f296`, `de7a797`, `ad10d8a` and `0a5632f`.
- Installed dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` (Python 3.13.18, aiohttp 3.14.5, yarl 1.25.1, Linux, root).
- Ran the following at each worktree; the checkers were also run at `629f296` and `34fb18f`:
  - `python3 -m pytest tests/engine tests/webui tests/core -q`
  - `python3 ai/engine/src/linter.py dev`
  - `python3 ai/engine/src/protocol_checker.py dev`
- Read `git diff 4559a4c..0a5632f` for `ai/` and `tests/` line by line against both prompts. `engine_control.engine_state` and `read_budget` were compared statement by statement with Overwatch's `_read_engine_state` and `_read_budget` at `4559a4c`.
- Applied each mutation to its own copy of a worktree, as an exact text substitution asserted to match the stated number of times, and ran the full offline suite on each copy:
  - prompt-1577d969 M1 to M11 at `de7a797` (the head that report-1577d969 measured) and at `0a5632f`.
  - prompt-b572aa29 M1 to M3 at `0a5632f`.
- Ran probes of changed lines only:
  - engine-mcp `engine_status` from `4559a4c` and from `0a5632f` on one state folder: `BLOCKED.md`, a symlinked `.complete`, state files and `mcp-run.json`, then a regular `.complete` without `BLOCKED.md`.
  - A live server on a fixture project built with `tests/webui/fixture_project.py`, plus the following:
    - an ended `run.json` with a current `BLOCKED.md`;
    - a context budget of 85 %;
    - a closed item `eeeeeee5` at the change stage with no approval, committed 10 days ago, with a closed `proposed` change document.
  - A headless Chromium check of both screens on that server (Playwright, viewport 1300 × 900).
  - Last activity for a project nested in a subdirectory, with a space in its name, of a larger repository.
  - `docs.first_yaml_block` and `docs.title` on deep nesting, invalid UTF-8, a directory, a tab in YAML, a recursive alias and a non-string `*_info` title.
  - The new test modules and `tests/engine/test_engine_mcp.py` under Python 3.11.18, the stated minimum. They ran with aiohttp 3.14.5 and with 3.10.0, the new floor, each with yarl 1.25.1.
- Listed each commit's files with `git show --name-status` and checked the ancestry of `main`.
- No exploratory mutation and no probe of code the changes did not alter was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 prompt-1577d969 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `ai/core/src/engine_control.py` provides the following: `STATE_FILES`, `present_state_files`, `shipped` (regular file, not a symlink), `blocked`, `pid_alive`, `engine_state` (Overwatch's rules; injectable `pid_alive`) and `read_budget`. engine-mcp uses the first three, keeps its own `_pid_alive` and its `mcp-run.json` handling, and removes `_STATE_REL`. Comments are required | `engine_control.py:24-37` is the former engine-mcp list, with `_RUN_RECORD` (`"mcp-run.json"`) written out. Helpers are at `:43-79`. `engine_state` (`:105-183`) and `read_budget` (`:196-223`) match Overwatch `4559a4c:ai/webui/src/overwatch.py:539-694` statement by statement: record validity, liveness, the stale-marker rule, precedence, field derivation, `blocked_detail` only when blocked, and the budget regexes and `>=` comparisons. `ai/engine/mcp/server.py:35` imports `engine_control`, and `:262-266` call the helpers. `_STATE_REL` and `_STATE_FILES` are absent, and `_pid_alive` is unchanged. The byte-identical JSON probe is in §2.0. The module imports only `datetime`, `json`, `os`, `re`, `pathlib` and `typing` | Met |
| FR-02 | `docs.first_yaml_block(path)`: the first fenced `yaml` block, parsed with `safe_load`. It returns None for no block, an unreadable file, any parse error including RecursionError, or a non-mapping top level. `docs.title(path)`: the first string `title` of a top-level `*_info` mapping, in file order; else a top-level `title`; else None | `ai/core/src/docs.py:22-77`. Reads catch `OSError` and `ValueError`; parsing catches `Exception`, which includes RecursionError. Non-dicts give None. `title` iterates `data.items()` in file order. The probes returned None without raising for deep nesting, invalid UTF-8, a directory and a tab error. They returned `Top` when the `*_info` title is not a string | Met |
| FR-03 | `items()` and `item()` return the fields as specified: title rule, chips, `next_action` by kind of first missing entry, documents, anomalies, `closed` (all documents in `closed/`), `last_activity`, and `inactive` (> 7 days, `current_stage` not None). Last activity comes from one `git log --format=%x00%ct --name-only -- ai/workspace` pass. A dirty, untracked or out-of-git document counts by its file time. Warnings are returned with the list | `ai/webui/src/services/items.py`: `_title` `:147-161`, `_chips` `:164-170`, `_next_action` `:173-190` (fourth kind, stale approval: deviation 3), `_build` `:193-221`, `commit_times` `:95-110` (the single `git log` pass), `dirty_paths` `:113-131` (`git status --porcelain -z`), `items` and `item` `:226-241`. Root-relative git paths are made project-relative with `rev-parse --show-prefix`. The nested-project probe gave the commit time and `inactive` true, then false after an edit. The return shape `{items, warnings}` is deviation 2 | Met |
| FR-04 | `dashboard()` returns engine, budget, git (`repository`, `changed`, `unpushed` or null) and the waiting kinds in the specified order and texts. The pipeline holds one count per manifest stage plus `complete` for open items. Notices are budget ≥ 80 %, inactive items, item anomalies and report warnings | `ai/webui/src/services/status.py:29-41` (`git_info`) and `:52-105`. The waiting order is approval, ready, blocked, uncommitted, unpushed. Without a record, the blocked text is `Engine run BLOCKED` (deviation 4). The pipeline is `:88-91`; notices are `:93-102`. Smoke: the waiting list, pipeline and notices are as specified, and the closed item `eeeeeee5` does not appear in any of them | Met |
| FR-05 | Services cache per project and recompute only after a state event for workspace, engine or config. The hub exposes a generation counter | `services/__init__.py:17-38`: `Cache.get` keys on the project, the hub's identity and the hub's `generation`, which is read before computing. `events.py:34` defines `GENERATION_AREAS`; `:111-116` increments `generation` in `publish` for `state` events naming those areas. `cached_items` and `cached_dashboard` use the cache | Met |
| FR-06 | The core plugins `dashboard` (order 10) and `items` (order 20). `GET /api/dashboard/`, `GET /api/items/` and `GET /api/items/{uuid}` return 404 `{error}` for an unknown UUID. Services run under `asyncio.to_thread` | `plugins/dashboard/plugin.yaml`, `routes.py:22-29`; `plugins/items/plugin.yaml`, `routes.py:26-50`. All service calls use `asyncio.to_thread`. The added `stages` key is deviation 1 | Met |
| FR-07 | Dashboard: the Engine, budget and Git cards; Waiting for you, with UUID entries opening item details; Pipeline counts opening filtered Work items; Notices as information; re-fetch on state events; nothing else | `plugins/dashboard/screen.js:23-130`. Smoke: the cards read `BLOCKED` with `prompt-bbbbbbb2-beta.md`, `85 %` with `warn`, and `4 changed` with `no upstream`. Selecting the pipeline count `change` opened Work items with filter `change` and one row. The first waiting entry opened `Details: aaaaaaa1 Alpha title`. There is no other card or button | Met |
| FR-08 | Work items: the specified columns, search, stage filter, Show closed (off by default) and sort. The table fills the panel and scrolls while the details panel stays visible. Details show each path stage with its evidence path, status and state, then documents and anomalies. There are no action buttons, and a re-fetch keeps the view state | `plugins/items/screen.js:58-235`: `visible()` `:114-124`, details `:164-214`, `refresh` keeps `view` `:221-231`, layout `app.css` `.fill`, `.tscroll`, `.details`. Smoke: with Show closed off, the list showed `aaaaaaa1`, `bbbbbbb2`. With it on, the list was `aaaaaaa1`, `eeeeeee5`, `bbbbbbb2`, `ccccccc3` (change, change, implement, complete; newest first within a stage). The details panel was visible below the table | Met |
| FR-09 | `api.open` and `api.params`. A `plugin.yaml` read or parse error gives one line with the error's first line. The ids `shell` and `events` are reserved. The engine area is re-resolved after a `config` poll. `aiohttp>=3.10,<4`. The README is updated | `static/app.js:95-126`. `plugins.py:120-125` (one line), `:37` and `:132-133` (reserved ids). `events.py:144-164` (`reresolve` and `poll_once`); `server.py:169` (resolver). `requirements.txt:1`. `plugins/README.md` v1.1 | Met |
| FR-10 | The listed tests; docstrings name change-1577d969 | 71 new cases in `tests/core/test_engine_control.py`, `test_docs.py`, `tests/webui/test_webui_services.py`, `test_webui_screens.py` and `test_webui_plugins.py` (added cases only). Each module docstring names change-1577d969 | Met |

### 3.2 prompt-1577d969 Test Cases

| Test | Test functions | Result |
|---|---|---|
| T1 | `test_t1_engine_state_precedence` (9), `test_t1_missing_folder_is_idle`, `test_t1_stale_marker_rule` (5), `test_t1_fields`; comparison with Overwatch: `test_t1_engine_state_matches_overwatch` (12) | Present, pass |
| T2 | `test_t2_read_budget` (7, adding an 80 % boundary case: deviation 5) | Present, pass |
| T3 | `test_t3_engine_status_unchanged`, `test_t3_helpers`; `tests/engine/test_engine_mcp.py` unchanged (no diff) | Present, pass |
| T4 | `test_t4_first_yaml_block_and_title` (12), `test_t4_unreadable` | Present, pass |
| T5 | `test_t5_items_titles_chips_next_actions_closed`, `test_t5_document_missing_gives_planner`, `test_t5_closed_needs_every_document_closed` | Present, pass |
| T6 | `test_t6_last_activity_commit_time_then_file_time` | Present, pass |
| T7 | `test_t7_dashboard_waiting_git_pipeline` (local bare repository as upstream), `test_t7_not_a_git_repository` | Present, pass |
| T8 | `test_t8_notices` (amended by prompt-b572aa29 amendment 1; §3.4) | Present, pass |
| T9 | `test_t9_cache_follows_state_events` | Present, pass |
| T10 | `test_t10_routes` | Present, pass |
| T11 | `test_t9_invalid_plugins[invalid-yaml]` with a one-line assertion on every case; `test_t11_reserved_ids_refused` (2) | Present, pass |
| T12 | `test_t12_engine_area_follows_config`, `test_t12_generation_counts_state_events` | Present, pass |
| T13 | `test_t13_static_checks` (3), `test_t13_shell_api_open` | Present, pass |
| T14 | `test_t14_aiohttp_floor` | Present, pass |
| T15 | `test_t15_no_import_of_other_components` (2) | Present, pass |

### 3.3 prompt-b572aa29 Functional Requirements and Test Cases

| Item | Requirement or scenario (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `_build`: `inactive` is false when the item is closed, by the same closed rule; comment | `items.py:204-207`: `closed` is computed once and used both for `inactive` and for the `closed` field (`:218`). Comment present | Met |
| FR-02 | `dashboard`: approval and ready entries, inactive notices and item anomaly notices consider only open items. Engine, git, pipeline and report warnings are unchanged; comment | `status.py:65-66` defines `open_items` before the waiting list. `:69` and `:75` drive the waiting loops, and `:97` and `:100` the notices. The blocked, uncommitted and unpushed entries, the pipeline (`:88-91`, already over open items) and `notices.extend(work["warnings"])` (`:102`) are unchanged. Comment present | Met |
| T1 | A closed item at an approval stage, committed more than 7 days ago, with an anomaly. Expected: `closed` true, `inactive` false, and no waiting entry or notice naming it | `test_b572aa29_t1_closed_item_no_waiting_no_notice`. The anomaly is a closed change document with status `proposed`, which is a document closed with a non-complete status as the scenario states (report §3.4 explains the choice) | Present, pass |
| T2 | The same item with one document moved back to the active folder. Expected: open, with its approval entry and notices as before | `test_b572aa29_t2_reopened_item_waiting_and_notices` | Present, pass |
| Amendment 1 | `test_t8_notices` may give `ddddddd4` one active document; no other existing assertion changes | `48459e8` adds one `fx.write` of an active `change-ddddddd4-delta.md` (`proposed`) and two comment lines; every assertion is unchanged, and the notice count stays 4 | Met |

### 3.4 Success Criteria

| Prompt | Criterion | Evidence | Result |
|---|---|---|---|
| 1577d969 | FR-01 to FR-10 implemented; all new tests present and passing | §3.1, §3.2 | Met |
| 1577d969 | M1 to M11 fail their named tests | §4.0 | Met |
| 1577d969 | No failures beyond the baseline; engine-mcp tests pass unchanged | §5.1 | Met |
| 1577d969 | Both checkers on `dev/` unchanged from the baseline | §5.1 | Met |
| 1577d969 | Browser smoke recorded | report-1577d969 §3.5. It was also reproduced here (§3.1 FR-07, FR-08) with no console message and no page error | Met |
| 1577d969 | `git diff <start>..HEAD` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| 1577d969 | Commits pushed to the session branch, not merged; report §7.0 lists branch, start and hashes | report-1577d969 §7.0 lists them, and the hashes match `git log`. The operator merged by fast-forward afterwards (`de7a797` is an ancestor of `main`). The session branch is no longer on `origin` (CLAUDE.md §4.0: deleted after merge) | Met |
| b572aa29 | FR-01 and FR-02 implemented; T1 and T2 pass; M1 to M3 fail T1 | §3.3, §4.0 | Met |
| b572aa29 | Full suite: no failures beyond the baseline; both checkers unchanged | §5.1 | Met |
| b572aa29 | `git diff` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| b572aa29 | Commits pushed to the session branch, not merged; report §7.0 lists branch and hashes | report-b572aa29 §7.0, consistent with `git log`. `0a5632f` is on `main` by fast-forward | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to its own copy of the worktree. The full offline suite then ran with `python3 -m pytest tests/engine tests/webui tests/core -q`. Unmutated: `de7a797` 1033 passed, 4 skipped; `0a5632f` 1035 passed, 4 skipped.

| ID | Mutation (as applied) | Named test | `de7a797`: failed | `0a5632f`: failed | First failing named test |
|---|---|---|---|---|---|
| 1577d969 M1 | `current()`: `if started_ts is None:` → `if True:` | T1 | 5 | 5 | `test_t1_engine_state_matches_overwatch[stale-blocked-ended]`; also `test_t1_stale_marker_rule` (2), `test_t1_fields` |
| 1577d969 M2 | `initial >= warn` → `initial > warn` | T2 | 1 | 1 | `test_t2_read_budget[…80%…-warn-80.0]` |
| 1577d969 M3 | `shipped`: `marker.is_file()` only | T3 | 3 | 3 | `test_engine_mcp.py::test_non_regular_complete_is_not_shipped[symlink]`; `test_t3_engine_status_unchanged`, `test_t3_helpers` |
| 1577d969 M4 | `title`: the `*_info` test → `if False:` | T4 | 7 | 8 | `test_t5_items_titles_chips_next_actions_closed` first; `test_t4_first_yaml_block_and_title` (4) |
| 1577d969 M5 | approval next action `who` → `Planner` | T5 | 2 | 4 | `test_t5_items_titles_chips_next_actions_closed` |
| 1577d969 M6 | `closed` uses `any` instead of `all` | T5 | 1 | 3 | `test_t5_closed_needs_every_document_closed` |
| 1577d969 M7 | `rel not in dirty` removed (uncommitted documents use the commit time) | T6 | 1 | 1 | `test_t6_last_activity_commit_time_then_file_time` |
| 1577d969 M8 | `complete` count over `all_items` | T7 | 1 | 1 | `test_t7_dashboard_waiting_git_pipeline` |
| 1577d969 M9 | `Cache.get` ignores `generation` | T9 | 1 | 1 | `test_t9_cache_follows_state_events` |
| 1577d969 M10 | reserved-id check → `if False:` | T11 | 2 | 2 | `test_t11_reserved_ids_refused[shell]`, `[events]` |
| 1577d969 M11 | `poll_once`: re-resolution → `if False:` | T12 | 1 | 1 | `test_t12_engine_area_follows_config` |
| b572aa29 M1 | `inactive` ignores `closed` | T1 | — | 1 | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |
| b572aa29 M2 | both waiting loops over `all_items` | T1 | — | 1 | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |
| b572aa29 M3 | anomaly notices over `all_items` | T1 | — | 1 | `test_b572aa29_t1_closed_item_no_waiting_no_notice` |

- All 14 mutations are killed by their named tests.
- At `de7a797`, every count and first failing test agrees with report-1577d969 §3.3. The report gives M1's first failure as `[stale-blocked-ended]` and M3's as the engine-mcp symlink case, and both agree here.
- The higher counts for M4, M5 and M6 at `0a5632f` come from the b572aa29 tests T1 and T2 and the amended T8, which also kill them.
- The prompt-b572aa29 M1 to M3 results agree with report-b572aa29 §3.5.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | `4559a4c` | `629f296` | `de7a797` | `ad10d8a` | `0a5632f` | `34fb18f` |
|---|---|---|---|---|---|---|
| Suite (`tests/engine tests/webui tests/core`) | 962 passed, 4 skipped | — (documents only) | 1033 passed, 4 skipped | 1033 passed, 4 skipped | 1035 passed, 4 skipped | — (documents only) |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | identical output | identical output | identical output | identical output | identical output |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | identical output | identical output | identical output | identical output | identical output |

- The counts add up: 962 + 71 = 1033 and 1033 + 2 = 1035. No pre-existing test fails at any commit, and the 4 skips occur at every commit.
- `tests/engine/test_engine_mcp.py` has no diff in `4559a4c..0a5632f` and passes.
- Under Python 3.11.18, the new modules and the engine-mcp tests give 107 passed with aiohttp 3.14.5 and 107 passed with aiohttp 3.10.0.
- The 4 linter warnings are the pre-existing `design-14e05e35`, `design-7d400678` and `design-eb782f83` warnings that report-1577d969 §4.0 names.

### 5.2 Commit Scope

| Commit | Files |
|---|---|
| `79e9bed` | added: `ai/core/src/docs.py`, `ai/core/src/engine_control.py` |
| `4f82787` | `ai/engine/mcp/server.py` |
| `5545f75` | `ai/webui/requirements.txt`, `ai/webui/src/plugins.py` |
| `a5acda2` | `ai/webui/src/events.py`, `plugins/README.md`, `server.py`, `ai/webui/static/app.css`, `app.js`; added: `plugins/dashboard/` (3 files), `plugins/items/` (3 files), `services/__init__.py`, `items.py`, `status.py` |
| `abdc7f8` | added: `tests/core/test_docs.py`, `test_engine_control.py`, `tests/webui/fixture_project.py`, `test_webui_screens.py`, `test_webui_services.py`; modified: `tests/webui/test_webui_plugins.py` (cases added only) |
| `de7a797` | report-1577d969 added; prompt-1577d969 renamed to `dev/prompt/closed/` (R100) |
| `ac300dd` | report-b572aa29 v1.0 added |
| `ad10d8a` | merge; brings the planner's amendment 1 edits to change-b572aa29 and prompt-b572aa29 |
| `a32971c` | `ai/webui/src/services/items.py`, `status.py` |
| `48459e8` | `tests/webui/test_webui_services.py` |
| `0a5632f` | report-b572aa29 updated; prompt-b572aa29 renamed to `dev/prompt/closed/` (R100) |

- Every implementation path is in its prompt's `deliverable.files`. `tests/webui/fixture_project.py` is unchanged by change-b572aa29, as report-b572aa29 §2.0 states.
- The remaining `dev/` paths in `4559a4c..0a5632f` come from the planner commits `629f296`, `4da4ff6` and `ad24c70`, not from an implementing session.
- Commit types follow each prompt's `deliverable.format_requirements`. The feat/fix grouping of `events.py` and `server.py` is report-1577d969 deviation 7.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

None.

### 6.5 Info

None.

Considered and not a finding:

- Work items table: scrolled rows show above the sticky header. This is already recorded in `dev/task.md` row `7d400678` and change-b572aa29 v1.2, and is excluded by the audit request.
- The services cache keeps git counts and engine liveness until the next state event for workspace, engine or config. This is FR-05 as specified; it is recorded in report-1577d969 §6.0, change-1577d969 v1.1 and `dev/task.md` (increment 3).
- `git_info` counts `git status --porcelain` entries of the whole repository. This is FR-04 as written, and report-1577d969 §6.0 records it.
- `docs._first_yaml_text` closes a block only on a line that is exactly three backticks, so a block opened with a longer fence would close early. No FR or test case concerns longer fences, and the governance templates use three-backtick fences.
- `plugins.load_plugin` now catches `Exception` rather than `(OSError, yaml.YAMLError)`. A `UnicodeDecodeError` therefore also gives the one-line refusal instead of a traceback. This is within FR-09 and an improvement.
- report-1577d969 deviations 1 to 7 were each checked against the FR text and the code, and none contradicts a requirement.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report-b572aa29 v1.1 §5.0 gives "v1.1: none" as its deviations, but §3.4 and §6.0 record a design choice for the T1 fixture: the anomaly is on a second closed change document rather than a closed issue. The scenario as worded is met (§3.3).
- **O-02:** the session branches `claude/eager-knuth-z1ajhn` and `claude/determined-galileo-2v1ar2` are no longer on `origin`. The "pushed, not merged" criteria are therefore evidenced by the reports and the fast-forward ancestry of `main`, not by the branches themselves.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-1577d969"
  title: "Verification audit — change-1577d969 web GUI Dashboard and Work items, with remediation change-b572aa29"
  date: "2026-12-03"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/core/src/engine_control.py, ai/core/src/docs.py, ai/engine/mcp/server.py, ai/webui/src/ (services/, plugins/dashboard/, plugins/items/, plugins.py, events.py, server.py, plugins/README.md), ai/webui/static/ (app.js, app.css), ai/webui/requirements.txt; tests/core/ (test_engine_control.py, test_docs.py), tests/webui/ (fixture_project.py, test_webui_services.py, test_webui_screens.py, test_webui_plugins.py). Commits 4559a4c..0a5632f: change-1577d969 79e9bed, 4f82787, 5545f75, a5acda2, abdc7f8, de7a797; change-b572aa29 ac300dd, ad10d8a (merge), a32971c, 48459e8, 0a5632f; main fast-forward to 0a5632f"
  criteria:
    - "prompt-1577d969 FR-01 to FR-10, test cases T1 to T15 and success criteria"
    - "prompt-b572aa29 (amendment 1) FR-01, FR-02, test cases T1, T2 and success criteria"
    - "mutations M1 to M11 of prompt-1577d969 (at de7a797 and 0a5632f) and M1 to M3 of prompt-b572aa29 (at 0a5632f) against the full offline suite"
    - "regressions: full suite at 4559a4c, de7a797, ad10d8a and 0a5632f; linter.py dev and protocol_checker.py dev at 4559a4c, 629f296, de7a797, ad10d8a, 0a5632f and 34fb18f; engine-mcp tests unchanged; engine-mcp engine_status output identical"
    - "commit scope against each prompt's deliverable.files, amendment 1 and the prompt moves"
    - "defects introduced on lines changed by 4559a4c..0a5632f"
  exclusions:
    - "Exploratory mutations; probes of code the changes did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Work items table header overlap (already recorded in dev/task.md)"
    - "Planner document commits 629f296, 4da4ff6, ad24c70 and 34fb18f, not part of the implementation"
    - "Operator browser check in GTach (recorded in change-1577d969 v1.1 and change-b572aa29 v1.2); here headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: report-b572aa29 v1.1 §5.0 states no v1.1 deviation while §3.4 and §6.0 record the T1 fixture choice (anomaly on a second closed change document); the T1 scenario as worded is met"
  - "O-02: session branches claude/eager-knuth-z1ajhn and claude/determined-galileo-2v1ar2 are no longer on origin; 'pushed, not merged' evidenced by the reports and main's fast-forward ancestry"

metrics:
  items_audited: 54
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-1577d969 with issue-1577d969 and report-1577d969 (P02.11 change stop condition met)"
  - "Close change-b572aa29 with issue-b572aa29 and report-b572aa29 (P02.11 change stop condition met)"

traceability:
  design_refs:
    - "design-7d400678 v1.3 §5.2, §7.1, §11.0, §13.0, §14.0"
  issue_refs:
    - "issue-1577d969"
    - "issue-b572aa29"
  related_audits:
    - { audit_ref: "audit-12dc7ae4", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, yarl 1.25.1): 4559a4c 962 passed, 4 skipped; de7a797 1033 passed, 4 skipped; ad10d8a 1033 passed, 4 skipped; 0a5632f 1035 passed, 4 skipped. New modules and engine-mcp tests 107/107 on Python 3.11.18 with aiohttp 3.14.5 and 3.10.0. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings, output identical at 4559a4c, 629f296, de7a797, ad10d8a, 0a5632f, 34fb18f. All 14 mutations killed by their named tests. audit-12dc7ae4 F-01 and F-02 are remediated by FR-09 of change-1577d969. Items audited: 12 FR, 17 test cases, 14 mutations, 11 success criteria."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial verification audit of change-1577d969 and change-b572aa29"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- P02.11 change stop condition for change-1577d969: no acceptance criterion is unmet (§3.1, §3.2, §3.4), there is no regression (§5.1), and there is no introduced defect (§6.0). **change-1577d969 may close.**
- P02.11 change stop condition for change-b572aa29: no acceptance criterion is unmet (§3.3, §3.4), there is no regression (§5.1), and there is no introduced defect (§6.0). **change-b572aa29 may close.**
- audit-12dc7ae4 F-01 (one-line `plugin.yaml` error) and F-02 (aiohttp floor) are remediated by change-1577d969 FR-09 (`plugins.py:120-125`, `requirements.txt:1`, `test_t9_invalid_plugins[invalid-yaml]`, `test_t14_aiohttp_floor`). Their references in `dev/task.md` row `7d400678` can be removed when the row is updated.
- The observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial verification audit of change-1577d969 and change-b572aa29 |

---

Copyright (c) 2026 William Watson. MIT License.
