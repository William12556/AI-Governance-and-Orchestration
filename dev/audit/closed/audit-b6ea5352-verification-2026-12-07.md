# Verification Audit — Chat Settings Drawer, Project Profiles, oMLX Load and Unload (change-b6ea5352)

Created: 2026 December 7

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

- **Subject:** change-b6ea5352 (web GUI work item 2b2a). The claims audited are issue-b6ea5352 v1.0, change-b6ea5352 v1.0, prompt-b6ea5352 (closed) and report-b6ea5352 v1.0.
  - Implementation commits: `8b527ee` (feat(webui)), `ceabb56` (fix(webui)) and `91758ba` (test(webui)). The report and the prompt move are in `c18e536` and `49d0e78`.
  - Range requested: `4d1b7ef..49d0e78`. `4d1b7ef` is the planner's triple commit and the starting commit named in report §7.0.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-11 are implemented. The 56 added test cases (T1 to T12) are present and pass (§3.0).
  - **CON-09:** `tools.py` is unchanged and no tool is added to the planner's offer. The new routes act on the GUI's own files and on oMLX, never on behalf of the model (§3.2).
  - **NFR-02:** a probe drove every new route with the real `OpenAICompatProvider`, a key from `api_key_env`, and a stub oMLX that echoed the key in its error details. The key appeared in no response, log record (DEBUG) or project file. `key_source` names the source only (§3.3).
  - **NFR-05:** `ai/chat/profiles.yaml` and `index.json` are written only through `write_atomic`. Session files keep their single append path. 20 concurrent adds and 20 concurrent renames left a valid file with all 40 operations applied (§3.4).
  - **Off the loop:** with a 2 s synchronous provider construction (Keychain stand-in), the largest event-loop gap on each of the seven new or changed routes was at most 0.062 s (§3.5).
  - **Mutations:** M1 to M10 were re-run against the full offline suite. Each was killed by its named test, with the same failure counts as report §3.0 (§4.0).
  - **Suite:** `4d1b7ef` 1130 passed, 1 failed, 4 skipped; `49d0e78` 1187 passed, 4 skipped. The baseline failure is the linter's error on the open prompt's own `task_type` value, which the prompt move removes. `protocol_checker.py dev` is unchanged: 0 errors, 0 warnings (§5.0).
  - **Commit scope:** the paths changed are limited to `deliverable.files` and the prompt move (§5.2).
  - **Browser check:** 49 steps in headless Chromium, light and dark, both layouts and three divider positions. All pass, and the only console message is the network log of the deliberately refused unload (§3.6).
  - **Findings:** one info finding, F-01. A file-system `PermissionError` while writing `ai/chat/profiles.yaml` is reported as 400 with field `name`, the status for a read-only profile. The operator still sees the `Permission denied` text, so no action is recommended (§6.5).
- **Recommendation:** no unmet acceptance criterion, no regression and no introduced defect of low severity or higher. change-b6ea5352 can close after the operator's live check in GTach (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/focused-mayer-63h3vu` was at `49d0e78` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - the `dev/task.md` row `7d400678` (the 2b1 live-check points taken into 2b2a);
  - audit-e534ddb0 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `49d0e78` (the checkout) and in a detached worktree at `4d1b7ef`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Code review:** `git diff 4d1b7ef 49d0e78` was read line by line against FR-01 to FR-11, together with the call sites it depends on: `providers._resolve_api_key`, `build_role_bindings`, `OpenAICompatProvider.__init__` and `redact`, `MCPTools.ensure`, `SessionStore._write_index` and `_put`, `engine_control.engine_state`, the security middleware and `app.js` `request`.
- **Mutations:** each of M1 to M10 was applied to its own detached worktree at `49d0e78`, and the full offline suite was run on each, five worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in the session scratchpad, not committed). All of them exercise lines the change altered:
  - P1: every new route with the real `OpenAICompatProvider`, the key in `api_key_env`, and a stub oMLX whose load and unload errors contain the key; log capture at DEBUG; every file under `ai/` searched.
  - P1b: `GET /api/chat/model` when the oMLX model list fails with the key in its detail.
  - P2: event-loop lag on the seven new or changed routes, with a provider factory that blocks its thread for 2 s.
  - P3: 20 concurrent `add` and then 20 concurrent `rename` requests on `POST /api/chat/profiles`.
  - P4: the legacy `omlx:` block with `default_model` and `reviewer_model`, an engine run record marked running, and unload of a bound and an unbound model.
  - P5: rename and delete of a project profile used by a session; a rename of Custom Parameters.
  - P6: a `PermissionError` raised by `write_atomic` during `add`.
- **Browser check:** headless Chromium (Playwright 1.63.0, driven from Node; the server ran in a separate Python process), 1440 × 900. The server came from `server.create_app` on a fixture project, with the 2b1 stub provider, one project profile `Reviewer`, and provider `local` (kind omlx) pointed at a stub oMLX admin server and bound as planner and engine worker.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `49d0e78` | Result |
|---|---|---|---|
| FR-01 | Project profiles from `ai/chat/profiles.yaml` after the planner profile; validation naming file and field; invalid file leaves the others; add, save, rename, delete through `POST /api/chat/profiles`; only project profiles changed; `write_atomic` with header, under a lock; rename and delete update the index | `profiles.py` `validate_name`, `validate_prompt`, `validate_sampling`, `load_project_profiles`, `change_project_profiles` (module lock `_write_lock`), `write_project_profiles`; `runner.py` `profiles`, `change_profile`; `sessions.py` `replace_profile`. Ranges match the prompt, `top_p` exclusive at 0. T1, T2, M1, M2, P3, P5 | Met |
| FR-02 | `ACCEPTED_SAMPLING` per kind; `accepted` per configured provider in `GET /api/chat/profiles`; drawer shows only accepted fields and keeps the others | `binding.py` `ACCEPTED_SAMPLING`, `accepted_sampling`; `runner.py` `profile_listing`; `chat-settings.js` `samplingInputs`, `samplingValue` keeps fields not shown. T3 | Met |
| FR-03 | `custom` and `max_rounds` (1 to 32) per session; `POST …/settings` with 400, 404, 409; Custom Parameters in the picker; runner limit and note use the entry's value | `runner.py` `_validate_settings`, `settings`, `max_rounds`, `_profile` (`custom_profile`), `_run` (`limit`, `ROUND_LIMIT_NOTE.format(n=limit)`); `sessions.py` `update`. T4, M6 | Met |
| FR-04 | `GET /api/chat/model`: provider, kind, endpoint without query or key, key source named, window and its source, context use, engine roles, oMLX load state | `binding.py` `endpoint`, `key_source` (order of `_resolve_api_key`), `engine_roles`, `roles_of` (resolved as `build_role_bindings`, no provider built); `context.py` `context_window_source` (`context_window` returns its first element); `runner.py` `model_info`, `load_state`. T5, P1, P4 | Met |
| FR-05 | `omlx_admin.py` with urllib in a thread, quoted id, Bearer only with a key, 10/600/60 s timeouts; key of the built provider, built off the loop; 400 for non-omlx; unload 409 while a running engine uses the model; 4xx kept, else 502, redacted; 202 → `unloading` | `omlx_admin.py`; `runner.py` `_omlx_key` (`asyncio.to_thread(self.providers.provider, …)`), `load_model`. The client is created in `OpenAICompatProvider.__init__`, inside that thread. T6, T7, T12, M3, M4, M5, M10, P1, P2, P4 | Met |
| FR-06 | `GET /api/chat/tools`: offered tools with source, MCP notice, round limit; offered schemas kept | `runner.py` `tool_list` (connects through `MCPTools.ensure`, reads `failure` without consuming the pending notice), `_offered`. T8 | Met |
| FR-07 | Settings drawer: three tabs, Escape and close button, read-only profiles disabled, Save only with an edit, Model tab with Load/Unload, Chat tab with tools and round limit, pickers and indicator refreshed, drawer within the chat region | `static/chat-settings.js`, `chat.js` (Settings button, `changed` → `loadProfiles`, `loadSession`), `app.css` (`.cbody{position:relative}`, `.cdrawer` absolute, `.cdbody` scrolls). T11. Browser check §3.6 | Met |
| FR-08 | `openPlannerSession(uuid)` in the screen api; `initChat` returns `openItem`; Planner session button in Work items details | `app.js` `openPlannerSession`, `showChat`; `chat.js` `openItem`; `items/screen.js`. T11. Browser check | Met |
| FR-09 | New session title `New session <YYYY-MM-DD HH:MM>`; first user message gives the title, at most 60 characters with `…`; project and item titles unchanged | `sessions.py` `new_title`, `title_from_message`, `create`, `append`. T9, M8. Browser check | Met |
| FR-10 | `chat` reserved; tokens/s only with text and at least 16 generated tokens | `plugins.py` `RESERVED_IDS`; `chat.js` `statsLine(stats, hasText)`, `MIN_RATE_TOKENS = 16`. T10, T11, M9 | Met |
| FR-11 | Tool schema estimate added to the reduction and the returned estimate; runner passes the round's schemas; `context_use` passes the kept schemas, else the GUI tools' | `context.py` `estimate_tool_tokens`, `build(…, tools)`; `runner.py` `_run` (`offer` before `_build`), `context_use`, `_build(…, gui_default)`. T8, M7 | Met |

### 3.2 CON-09: No Tool Added, Nothing Written for the Model

- `ai/webui/src/chat/tools.py` is unchanged in `4d1b7ef..49d0e78`. `ToolSet.offered`, `ToolSet.dispatch` and the call-time refusal of audit-e534ddb0 §3.2 apply as before.
- `tool_list` builds a `ToolSet` only to list it. It executes no tool.
- Profiles, Custom Parameters and the round limit change only the system prompt, the sampling values and the number of rounds with tools. The round limit is capped at 32 (`MAX_ROUNDS_LIMIT`); when it is reached, the request carries no tools, as in 2b1.
- The new writes (`profiles.yaml`, `index.json`) and the oMLX requests are made by route handlers on the operator's requests. No model output reaches them.
- `chat/` still imports no `subprocess` and runs no command.

### 3.3 NFR-02: No Key in Responses, Events, Files or Logs

- `key_source` returns `environment variable <NAME>`, `Keychain service <SERVICE>`, `literal value in ai/config.yaml` or `none`. It reads the configuration only and never resolves a key. Its order follows `_resolve_api_key`: an `api_key_env` that is set, then `api_key_keychain`, then an unset `api_key_env`, then a literal `api_key`.
- `endpoint` rebuilds the URL from scheme, host, port and path, so a query, a fragment or user credentials in `base_url` are dropped.
- oMLX errors pass through `provider.redact()` in `load_model` and `load_state` (M5 is killed by T6). `OMLXAdminError` is raised with `from None`, and `omlx_admin` logs nothing.
- **P1:** the key came from `api_key_env` and was used as the Bearer token on every oMLX request. The stub's load error (500) and unload error (403) both contained the key. The responses read `oMLX: 500 bad key API-KEY-REDACTED` and `oMLX: 403 refused Bearer API-KEY-REDACTED`. The key was absent from:
  - the nine response bodies of the probe;
  - every log record captured at DEBUG;
  - every file under the project's `ai/` folder, including `profiles.yaml` and the session index.
- **P1b:** a failing model list with the key in its detail gives `load: {state: unknown, error: "… API-KEY-REDACTED"}`.
- `ConfigError` text, now returned by `guarded` as `500 Configuration: …`, comes from `read_config` (first line of the YAML error) and `make_provider`. None of those messages include a key value.
- A literal `api_key` is not a secret for `redact()`, by the design of change-5e8aea4f. It is accepted only for kind omlx or a local `base_url`, so no remote key can be echoed unredacted.

### 3.4 NFR-05: Atomic Writes and Append-Only Sessions

- The only write of `ai/chat/profiles.yaml` is `write_project_profiles`, through `write_atomic`, called inside `change_project_profiles` under `_write_lock`. The read, the change and the write happen under that lock.
- `SessionStore.update` and `replace_profile` write the index through `_put` or `_write_index`, both `write_atomic`, under the store's `RLock`.
- The only `open(` calls in `chat/` are the existing session append (mode `ab`), its last-byte read and the two profile reads (grep).
- **P3:** 20 concurrent `add` requests, then 20 concurrent `rename` requests, all answered 200. The file then held exactly the 20 renamed profiles and parsed, and no temporary file was left in `ai/chat/`.
- **P5:** a rename moved the index entry of a session using the profile to the new name. A delete moved it to the planner profile, the default. A session on Custom Parameters was untouched by both, and a rename of Custom Parameters answered 400.

### 3.5 Blocking Work off the Event Loop

The prompt's constraint requires every blocking call to run off the loop: file writes, oMLX HTTP, provider construction and the MCP connection.

| Route (P2, factory blocking 2 s) | Status | Largest loop gap |
|---|---|---|
| `GET /api/chat/model?model=om/m1&session=project` | 200 | 0.062 s |
| `POST /api/chat/model/load` | 200 | 0.012 s |
| `POST /api/chat/model/unload` | 200 | 0.011 s |
| `GET /api/chat/tools?session=project` | 200 | 0.018 s |
| `GET /api/chat/profiles` | 200 | 0.020 s |
| `POST /api/chat/profiles` (add) | 200 | 0.012 s |
| `POST /api/chat/sessions/project/settings` | 200 | 0.012 s |

- `model_info`, `load_model` and `load_state` build the provider with `asyncio.to_thread(self.providers.provider, …)`. `_omlx_key` then reads `provider.client.api_key`; the client already exists, because `OpenAICompatProvider.__init__` creates it inside that thread.
- `engine_state`, the configuration, the manifest and the `ToolSet` are read in threads. The MCP connection goes through the existing `MCPTools.ensure`, which runs the servers in their own task.
- T12 (load with a 0.5 s stub delay) is killed by M10.

### 3.6 Browser Check (FR-07, FR-08, FR-09, FR-10)

Drawer geometry: the drawer was opened on each tab in four layouts and both appearances, 24 measurements in all.

| Layout | Chat region (y, height) | Drawer (width × height) | Result, light and dark |
|---|---|---|---|
| Over/under, divider 0.15 | 772, 128 | 440 × 77 | within the region; body `overflow-y: auto` |
| Over/under, divider 0.6 | 388, 512 | 440 × 461 | within the region |
| Over/under, divider 0.85 | 174, 726 | 440 × 675 | within the region |
| Side by side, 0.6 | 46, 854 | 440 × 810 | within the region |

- Escape closed the drawer in all eight runs. Body background: `rgb(255, 255, 255)` light, `rgb(22, 22, 24)` dark.

Functional sequence (light, Over/under, divider 0.6):

| Step | Observed |
|---|---|
| Save without edits | Disabled for project profile `Reviewer` |
| Planner profile | Every field disabled |
| Add `Audit` | File written; first line `# Chat profiles of this project, written by the AI-G&O web GUI (change-b6ea5352)` |
| Edit and save | Save enabled after the edit; disabled again after saving; prompt in the file |
| Rename to `Audit 2` | Both chat pickers list `System Default, software-engineering planner, Reviewer, Audit 2, Custom Parameters` |
| Delete | Confirmation accepted; profile removed from the file |
| Custom Parameters | `{"prompt": null, "sampling": {"temperature": 0.9}}` stored in the project session's index entry |
| Model tab | Provider `local (omlx)`; endpoint; key source `none`; model `planner-model`; window `32,768 tokens (default)`; context use `848 / 32,768 tokens`; engine roles `worker`; load state `loaded` |
| Unload, then Load | The button changed from Unload to Load and back; both POSTs reached the stub |
| Engine running | `Unload refused: a running engine uses planner-model as worker` in the tab; no POST reached the stub |
| Chat tab | Tools `work_status`, `read_template`, `read_guide`; round limit Save disabled before an edit; saved as 4 in the index |
| Planner session button | With the chat region hidden first: the region was shown and the item session selected |
| New session | `New session 2026-12-07 10:45`, then `Which item needs me first?` after the first message |
| Statistics | `50 prompt tokens · 42 generated · 42 tokens/s · 1 s` |
| Console | One message: `Failed to load resource: … 409 (Conflict)`, the network log of the deliberately refused unload. No page error |

- The window source here is `default`, because the stub admin server does not answer the context-window query. The `oMLX` source is covered by T5 and by report §3.0.
- tokens/s below 16 generated tokens was not exercised in the browser; T11 checks the rule statically.

### 3.7 Test Cases

| Test | Test functions | Result |
|---|---|---|
| T1 | `test_t1_project_profiles_listed_after_planner`, `_missing_file_means_no_project_profiles`, `test_t1_invalid_project_profiles` (24 cases), `test_t1_boundaries_accepted` | Present, pass |
| T2 | `test_t2_profile_operations`, `test_t2_invalid_file_refuses_changes` | Present, pass |
| T3 | `test_t3_accepted_fields` | Present, pass |
| T4 | `test_t4_session_settings`, `test_t4_custom_without_values`, `test_t4_max_rounds_limits_tool_rounds` | Present, pass |
| T5 | `test_t5_model_information`, `test_t5_key_source_order_and_legacy_roles` | Present, pass |
| T6 | `test_t6_load_and_unload`, `test_t6_bearer_only_with_a_key_and_unreachable` | Present, pass |
| T7 | `test_t7_unload_and_engine_state[bound-running, not-bound, engine-idle]` | Present, pass |
| T8 | `test_t8_tool_list`, `test_t8_default_round_limit`, `test_t8_estimate_counts_tool_schemas`, `test_t8_runner_passes_offered_schemas` | Present, pass |
| T9 | `test_t9_new_session_titles`, `test_t9_new_session_route_title` | Present, pass |
| T10 | `test_t11_reserved_ids_refused[chat]` | Present, pass |
| T11 | `test_t13_static_checks[static/chat-settings.js]`, `test_b6e_t11_no_inline_style_or_script` (4 files), `test_b6e_t11_settings_drawer`, `_tokens_per_second_rule`, `_planner_session_control` | Present, pass |
| T12 | `test_t12_load_off_loop` | Present, pass |

- The 56 cases are 47 in `test_webui_chat_settings.py`, 1 in `test_webui_plugins.py` and 8 in `test_webui_screens.py`. This matches 1187 − 1131.
- Existing tests changed only by extending two parametrisations (`RESERVED_IDS` cases and `test_t13_static_checks`). No existing assertion was changed.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `49d0e78`. The full offline suite was run on each, five worktrees in parallel.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | `profiles.py` `validate_name` `if value in taken:` → `if False:` | 3 failed, 1184 passed | `test_t1_invalid_project_profiles[duplicate]`, `test_t2_profile_operations`, `test_t2_invalid_file_refuses_changes` | same |
| M2 | `runner.py` `change_profile` calls `replace_profile` only for a delete | 1 failed, 1186 passed | `test_t2_profile_operations` | same |
| M3 | `runner.py` `load_model` `if state.get("status") == "running":` → `if False:` | 1 failed, 1186 passed | `test_t7_unload_and_engine_state[bound-running]` | same |
| M4 | `omlx_admin.py` `_request` `if key:` → `if True:` | 1 failed, 1186 passed | `test_t6_bearer_only_with_a_key_and_unreachable` | same |
| M5 | `runner.py` `load_model` `provider.redact(str(e))` → `str(e)` | 1 failed, 1186 passed | `test_t6_load_and_unload` | same |
| M6 | `runner.py` `_run` `limit = self.max_rounds(entry)` → `limit = tools.MAX_ROUNDS` | 2 failed, 1185 passed | `test_t4_max_rounds_limits_tool_rounds`, `test_t8_runner_passes_offered_schemas` | same |
| M7 | `context.py` `build` `tool_tokens = estimate_tool_tokens(tools)` → `tool_tokens = 0` | 1 failed, 1186 passed | `test_t8_estimate_counts_tool_schemas` | same |
| M8 | `sessions.py` `append`: the first-message title assignment → `pass` | 2 failed, 1185 passed | `test_t9_new_session_titles`, `test_t9_new_session_route_title` | same |
| M9 | `plugins.py` `RESERVED_IDS` without `chat` | 1 failed, 1186 passed | `test_t11_reserved_ids_refused[chat]` | same |
| M10 | `runner.py` `load_model` calls `omlx_admin.load`/`unload` directly on the loop | 1 failed, 1186 passed | `test_t12_load_off_loop` | same |

All ten mutations are killed by their named tests. No mutation survives. The mutated lines were chosen here; report §3.0 does not record its exact edits, so only the failing tests and counts are compared.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `4d1b7ef` (baseline) | 1130 passed, 1 failed, 4 skipped | 1 error, 4 warnings | 0 errors, 0 warnings |
| `49d0e78` (after) | 1187 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The baseline failure is `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[linter.py]`. It is caused by the linter error `dev/prompt/prompt-b6ea5352-webui-chat-settings-drawer.md: 'prompt_info.task_type' value 'feature' not in ['code_generation', 'debug', 'optimization', 'refactor']`. The prompt is from the triple commit `4d1b7ef`, not from the implementation. The required move to `dev/prompt/closed/` removes the error, and the test passes. This agrees with report §3.0 and §4.0.
- The four linter warnings are the baseline's: the YAML `schema_type` warnings on design-14e05e35, design-7d400678 and design-eb782f83, and one anchor in design-eb782f83.
- The 57 additional passes are the 56 added cases and the linter test.
- `ai/core/`, the engine and `tools.py` are unchanged. The engine and core suites pass unchanged.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `8b527ee` feat(webui) | `ai/webui/src/chat/` (`binding.py`, `context.py`, `profiles.py`, `runner.py`, `sessions.py`; `omlx_admin.py` new), `ai/webui/src/plugins.py`, `ai/webui/src/plugins/items/screen.js`, `ai/webui/src/server.py`, `ai/webui/static/app.css`, `app.js`, `chat.js`, `chat-settings.js` (new) |
| `ceabb56` fix(webui) | `ai/webui/src/chat/omlx_admin.py` (`admin_root` drops query and fragment) |
| `91758ba` test(webui) | `tests/webui/chat_support.py` (`StubAdmin`), `test_webui_chat_settings.py` (new), `test_webui_plugins.py`, `test_webui_screens.py` |
| `c18e536` docs(dev) | `dev/reports/report-b6ea5352-webui-chat-settings-drawer.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |
| `49d0e78` docs(dev) | the report (mutation results, final counts) |

- `git diff 4d1b7ef 49d0e78` touches 19 paths, all in `deliverable.files` or the prompt move. `tools.py` ("modified only if needed") and `index.html` (not listed) are unchanged.
- No forbidden file was touched: `ai/core/`, the engine, `approve.py`, the checkers, governance documents, the manifest, `planner-profile.yaml`, the Dashboard and Documents plugins, Overwatch, READMEs, `dev/design/`, `dev/requirements/` and `dev/task.md`.
- The commit types depart from `deliverable.format_requirements` in two minor ways. `ceabb56` is `fix(webui)`, a deviation that report §5.0 records. The test commit is `test(webui)`, not `test`. Neither affects the content.
- The issue and change documents were left active, as the deliverable requires.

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

- **F-01: A file-system permission error while writing `ai/chat/profiles.yaml` is answered as a read-only profile (400, field `name`).**
  - **Location:** `ai/webui/src/chat/runner.py` `ChatService.change_profile`, `except PermissionError as e: raise RequestError(400, str(e), "name")`.
  - **Defect:** `change_project_profiles` raises `PermissionError` for a read-only profile name. `PermissionError` is also the `OSError` subclass for `EACCES` and `EPERM`. `write_project_profiles` (`mkdir`, `write_atomic`) runs inside the same `try`, so a write refused by the file system takes the read-only branch.
  - **Reproduction (P6):** `write_atomic` patched to raise `PermissionError(13, …)`. `POST /api/chat/profiles {action: add, name: A}` answered `400 {"error": "[Errno 13] Permission denied: '…/ai/chat/profiles.yaml'", "field": "name"}`.
  - **Effect:** the status and the field are wrong, and the drawer places the error as if the name were at fault. The text still names the cause and the file, and nothing is written. Other `OSError`s from the write reach the existing middleware as `500 {"error": "internal server error"}`.
  - **Criterion affected:** none. FR-01 specifies 400 only for changes to a non-project profile and does not specify the answer to a failed write.
  - **Remedy (optional, for the planner):** raise a dedicated exception for the read-only case, or catch `PermissionError` only around the name check.
  - **Disposition (P02.11):** info; no action recommended, so it is not recorded in the task register.

**Considered and not a finding**

- **Settings race:** `settings()` checks `self.running` and then writes in a thread. A reply started in between is not refused (report §6.0 item 2). Both writes go through the store's lock, so the index stays consistent; the reply runs with either the old or the new settings. No data is lost.
- **Unload decision by role binding only:** a model given with `--model` on the command line is not seen as in use. This is the documented rule (change-b6ea5352 risks, issue technical notes). The engine's run record holds no model names.
- **Key source `none` for kind omlx without `api_key`:** the provider then sends the default key `local`. `none` is accurate for "no key configured", and report §5.0 records the choice.
- **`endpoint()` with an invalid port** in `base_url` raises `ValueError`, which reaches the middleware as a §5.1-shaped 500. A provider with such a `base_url` cannot be built either.
- **Drawer height at divider 0.15** is 77 px (§3.6). It stays within the region and scrolls, as FR-07 asks.
- **Model tab shows the composer's selected model,** which may differ from the session's stored model before the next message (report §6.0 item 6). FR-07 does not specify which. The picker's model is the one the next request uses.
- **`max_tokens` given as an integral float** (`2048.0`) is accepted and stored as an integer. The rule is "an integer"; the stored value is one.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** prompt-b6ea5352 carries `prompt_info.task_type: "feature"`, which T03 does not allow. While the prompt was open, the linter failed on it, and with it the baseline suite. The value remains in the closed prompt, which the linter does not check for that field.
- **O-02:** change-b6ea5352 is still at v1.0, status `proposed` ("awaits operator approval"). Its implementation approach names an operator live check in GTach before the merge. Neither the approval nor the live check is recorded in the change document, unlike change-e534ddb0 v1.2.
- **O-03:** report §7.0 names the session branch `claude/exciting-ramanujan-0mc9jh`, which is still on `origin`. `49d0e78` is an ancestor of `origin/main` (fast-forward).
- **O-04:** `SessionStore.rebuild_index()` does not restore `custom`, `max_rounds` or the first-message title (report §6.0 item 1). After a lost index, those settings and titles are lost.
- **O-05:** the browser check used a stub provider and a stub oMLX admin server, without the live context-window query. Report §6.0 lists the live checks for GTach.
- **O-06:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-b6ea5352"
  title: "Verification audit — change-b6ea5352 chat settings drawer, project profiles, oMLX load and unload (web GUI work item 2b2a)"
  date: "2026-12-07"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/ (binding.py, context.py, profiles.py, runner.py, sessions.py, omlx_admin.py), ai/webui/src/server.py, ai/webui/src/plugins.py, ai/webui/src/plugins/items/screen.js, ai/webui/static/chat.js, chat-settings.js, app.js, app.css, tests/webui/chat_support.py, test_webui_chat_settings.py, test_webui_plugins.py, test_webui_screens.py (4d1b7ef..49d0e78; change-b6ea5352)"
  criteria:
    - "prompt-b6ea5352 FR-01 to FR-11, test cases T1 to T12 and success criteria"
    - "CON-09: no tool added to the planner's offer; nothing written on behalf of the model"
    - "NFR-02: no key value in responses, events, files or logs; oMLX error text redacted"
    - "NFR-05: profiles.yaml and index.json written only through write_atomic; session files append-only"
    - "blocking calls off the event loop (provider construction, oMLX HTTP, file writes, MCP connection)"
    - "mutations M1 to M10 against the full offline suite"
    - "regressions: full suite at 4d1b7ef and 49d0e78; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by 4d1b7ef..49d0e78"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Work item 2b2b (message actions), the reasoning level, session archive and the Settings screen (out of scope of the change)"
    - "Operator live check with oMLX in GTach; here stub providers, a stub oMLX admin server and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/webui/src/chat/runner.py ChatService.change_profile (except PermissionError)"
      description: "F-01: an OS PermissionError from writing ai/chat/profiles.yaml takes the read-only-profile branch and is answered 400 with field 'name'; the text still names the cause and nothing is written. No action recommended"

observations:
  - "O-01: prompt-b6ea5352 task_type 'feature' is not a T03 value; the open prompt failed the linter and the baseline suite"
  - "O-02: change-b6ea5352 is v1.0, status proposed; operator approval and the GTach live check are not recorded"
  - "O-03: report branch claude/exciting-ramanujan-0mc9jh is on origin; 49d0e78 is an ancestor of origin/main"
  - "O-04: rebuild_index does not restore custom, max_rounds or first-message titles"
  - "O-05: browser check with stub provider and stub oMLX admin, no live window query"
  - "O-06: tests not run under Python 3.11"

metrics:
  items_audited: 19
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 1

recommendations:
  - "Close change-b6ea5352 with issue-b6ea5352, prompt-b6ea5352 (already closed), report-b6ea5352 and this audit once the operator's GTach live check is recorded: every acceptance criterion is met, all mutations are killed, no regression"
  - "F-01 needs no action; optional remedy: a dedicated exception for read-only profile names"

traceability:
  design_refs:
    - "design-7d400678 v1.6 §5.2, §8.1, §8.2, §8.3, §9.1, §14.0"
    - "requirements-7d400678 FR-03-07 to FR-03-10, FR-03-12, CON-08, CON-09, NFR-02, NFR-05"
  issue_refs:
    - "issue-b6ea5352"
  related_audits:
    - { audit_ref: "audit-e534ddb0", relationship: "related" }
    - { audit_ref: "audit-6f872f37", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0): 4d1b7ef 1130 passed, 1 failed (linter on the open prompt's task_type), 4 skipped; 49d0e78 1187 passed, 4 skipped. linter.py dev 1 error, 4 warnings -> 0 errors, 4 warnings; protocol_checker.py dev 0 errors, 0 warnings at both. M1 to M10 each killed by its named test with the report's counts. Probes: key absent from responses, DEBUG logs and project files with the real OpenAICompatProvider and an oMLX echoing the key; loop gap at most 0.062 s on seven routes with a 2 s provider construction; 40 concurrent profile operations applied with a valid file; legacy omlx: roles refuse unload while running. Browser check (Chromium, Playwright 1.63.0, light and dark, both layouts, dividers 0.15, 0.6, 0.85): 49 steps pass; one console line, the network log of the refused unload."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial verification audit of change-b6ea5352"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-b6ea5352:**
  - Every acceptance criterion (FR-01 to FR-11) is met.
  - Every success criterion is met: T1 to T12 pass, M1 to M10 fail their tests, no failure beyond the baseline, both checkers report 0 errors, the scope is limited to `deliverable.files`, and the session pushed its branch without merging (the operator merged it fast-forward).
  - There is no regression.
  - The only finding is F-01, info, with no action recommended.
- **Planner actions:**
  - Record the operator's approval and the GTach live check in change-b6ea5352 (O-02).
  - Then close change-b6ea5352 with issue-b6ea5352, report-b6ea5352 and this audit.
  - Update the `dev/task.md` row `7d400678`: 2b2a done; the five 2b1 live-check points are delivered.
- **Operator check (GTach):** the seven points of report §6.0, in particular:
  - Load and Unload against the real oMLX, with and without key verification;
  - the unload refusal during an engine run;
  - the window source `oMLX`.
- **Observations:** the observations in §7.0 create no work. O-01 and O-02 are planner document matters.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial verification audit of change-b6ea5352 |

---

Copyright (c) 2026 William Watson. MIT License.
