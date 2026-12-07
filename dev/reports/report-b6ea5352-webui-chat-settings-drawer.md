# Implementation Report: Chat Settings Drawer, Project Profiles, oMLX Load and Unload (prompt-b6ea5352)

Created: 2026 December 7

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations from This Prompt](#50-deviations-from-this-prompt)
- [6.0 Observations and Open Points](#60-observations-and-open-points)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-b6ea5352 (change-b6ea5352, issue-b6ea5352; web GUI work item 2b2a) is implemented: FR-01 to FR-11.

- Project profiles are read from `ai/chat/profiles.yaml`, validated, and listed after the planner profile. `POST /api/chat/profiles` adds, saves, renames and deletes them. The whole file is written with `write_atomic` under a lock. Rename and delete update the session index.
- `GET /api/chat/profiles` adds `accepted`, the sampling fields per configured provider, and `custom`, the Custom Parameters entry of the picker.
- `POST /api/chat/sessions/{id}/settings` stores Custom Parameters and the tool round limit (1 to 32) in the session's index entry. The runner uses the entry's limit.
- `GET /api/chat/model` returns provider, kind, endpoint, key source, model, window and its source, context use, engine roles and, for oMLX, the load state. No key value is returned.
- The new `chat/omlx_admin.py` is the oMLX admin client. `POST /api/chat/model/load` and `/unload` use it in a worker thread. Unload is refused with 409 while a running engine uses the model by its role binding.
- `GET /api/chat/tools` lists the offered tools, the MCP notice and the session's round limit. The offered tool schemas count in the context estimate.
- The front end gains the settings drawer (`chat-settings.js`) with Profile, Model and Chat tabs. Work items gains a Planner session button. New sessions get distinct titles. The plugin id `chat` is reserved. tokens/s is shown only when meaningful.

Results: the full suite has no failure (baseline 1 failed, 1130 passed; final 1187 passed). The baseline failure was caused by the open prompt (see §3.0). T1 to T12 pass. Mutations M1 to M10 each fail their named test. Both checkers report 0 errors on `dev/`. The browser smoke passed every step.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change | Functions and contents |
|---|---|---|
| `ai/webui/src/chat/profiles.py` | modified (FR-01, FR-03) | `CUSTOM`, `PROJECT_FILE_REL`, `PROJECT_FILE_HEADER`, `SAMPLING_RANGES`, `FieldError`, `validate_sampling()`, `validate_prompt()`, `validate_name()`, `reserved_names()`, `load_project_profiles()`, `write_project_profiles()`, `change_project_profiles()`, `custom_profile()` |
| `ai/webui/src/chat/binding.py` | modified (FR-02, FR-04) | `ACCEPTED_SAMPLING`, `accepted_sampling()`, `key_source()`, `endpoint()`, `engine_roles()`, `roles_of()` |
| `ai/webui/src/chat/runner.py` | modified (FR-01 to FR-06, FR-11) | `ChatService.profiles` (project profiles), `profile_listing`, `change_profile`, `max_rounds`, `settings`, `model_info`, `load_state`, `load_model`, `tool_list`; `_profile` (Custom Parameters); `_build` and `context_use` (tool schemas); `_run` (round limit, schemas, kept `_offered`) |
| `ai/webui/src/chat/sessions.py` | modified (FR-03, FR-09) | `new_title()`, `title_from_message()`, `SessionStore.update()`, `SessionStore.replace_profile()`; `create` and `append` (titles) |
| `ai/webui/src/chat/context.py` | modified (FR-04, FR-11) | `context_window_source()`, `estimate_tool_tokens()`; `build(..., tools)` |
| `ai/webui/src/chat/tools.py` | unchanged | Not needed: the tool list reads `MCPTools.failure` |
| `ai/webui/src/chat/omlx_admin.py` | new (FR-05) | `OMLXAdminError`, `admin_root()`, `models()`, `load()`, `unload()`, `load_state()` |
| `ai/webui/src/server.py` | modified (routes) | Six routes in `_add_chat_routes()`; `guarded` answers `ConfigError` with 500 |
| `ai/webui/src/plugins.py` | modified (FR-10) | `RESERVED_IDS` gains `chat` |
| `ai/webui/static/chat-settings.js` | new (FR-07) | `createSettings(ctx)`: drawer, three tabs |
| `ai/webui/static/chat.js` | modified (FR-07, FR-08, FR-10) | Settings button, Custom Parameters in the picker, `statsLine` rule, `openItem`, `loadProfiles` |
| `ai/webui/static/app.js` | modified (FR-08) | `openPlannerSession` in the screen api; `showChat()`; keeps the object `initChat` returns |
| `ai/webui/static/app.css` | modified (drawer) | Drawer rules |
| `ai/webui/src/plugins/items/screen.js` | modified (FR-08) | Planner session button in the details area |
| `tests/webui/chat_support.py` | added helper | `StubAdmin`: oMLX admin stub, aiohttp on a free port in its own thread |
| `tests/webui/test_webui_chat_settings.py` | new | T1 to T9, T12 |
| `tests/webui/test_webui_plugins.py` | added case | `chat` in `test_t11_reserved_ids_refused` (T10) |
| `tests/webui/test_webui_screens.py` | added cases | `chat-settings.js` in `test_t13_static_checks`; `test_b6e_t11_*` (T11) |
| `dev/reports/report-b6ea5352-webui-chat-settings-drawer.md` | new | This report |
| `dev/prompt/closed/prompt-b6ea5352-webui-chat-settings-drawer.md` | moved | Prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Passed | Failed | Skipped |
|---|---|---|---|
| Baseline (`4d1b7ef`, before any edit) | 1130 | 1 | 4 |
| After the code and tests, prompt still open | 1186 | 1 | 4 |
| Final (prompt moved to `dev/prompt/closed/`) | 1187 | 0 | 4 |

The baseline failure is `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[linter.py]`. The linter reported one error in the open prompt itself: `prompt_info.task_type` `'feature'` is not one of the allowed values. This work did not edit the prompt. Moving it to `dev/prompt/closed/`, as the deliverable requires, removes the error, because the linter does not check that field in closed prompts. The test then passes, which accounts for the 1187th pass. 56 tests were added and no existing assertion was changed.

**Unit tests**

| Test | Scenario | Result |
|---|---|---|
| T1 | `test_t1_project_profiles_listed_after_planner`, `_missing_file_`, `test_t1_invalid_project_profiles` (24 cases, one per rule), `test_t1_boundaries_accepted` | pass |
| T2 | `test_t2_profile_operations` (add, save, rename, delete, read-only 400, 403 without token, header line, five `write_atomic` writes, index renamed or reset), `test_t2_invalid_file_refuses_changes` | pass |
| T3 | `test_t3_accepted_fields` (omlx, mistral, anthropic, unknown kind `groq`) | pass |
| T4 | `test_t4_session_settings` (stored, eight invalid values with field, empty body, 404, 403, 409 while running, Custom Parameters in the next request, cleared with null), `test_t4_custom_without_values`, `test_t4_max_rounds_limits_tool_rounds` (limit 2: three calls) | pass |
| T5 | `test_t5_model_information` (omlx literal key, mistral `api_key_env`, mistral `api_key_keychain`; window from config, oMLX and default; endpoint without query or credentials; no key value in any body), `test_t5_key_source_order_and_legacy_roles` | pass |
| T6 | `test_t6_load_and_unload` (load 200, unload 200, unload 202, 400, 404, 409, 500 to 502 with the secret redacted, non-omlx 400, quoted model id, Bearer with key), `test_t6_bearer_only_with_a_key_and_unreachable` | pass |
| T7 | `test_t7_unload_and_engine_state` (bound and running: 409, oMLX not asked; not bound: 200; engine ended: 200); real `run.json` with the test's own pid | pass |
| T8 | `test_t8_tool_list` (stub MCP client: `fs_read` from MCP, three GUI tools, notice for `git`), `test_t8_default_round_limit`, `test_t8_estimate_counts_tool_schemas`, `test_t8_runner_passes_offered_schemas` | pass |
| T9 | `test_t9_new_session_titles` (date title, long first line cut to 60 with `…`, empty first lines skipped, later messages ignored, item and project titles unchanged), `test_t9_new_session_route_title` | pass |
| T10 | `test_t11_reserved_ids_refused[chat]` | pass |
| T11 | `test_t13_static_checks[static/chat-settings.js]`, `test_b6e_t11_no_inline_style_or_script` (4 files), `test_b6e_t11_settings_drawer`, `test_b6e_t11_tokens_per_second_rule`, `test_b6e_t11_planner_session_control` | pass |
| T12 | `test_t12_load_off_loop` (stub admin delays 0.5 s; largest loop gap below 0.2 s) | pass |

**Mutation checks** (not committed). Each mutation was applied in its own git worktree, and the full offline suite was run there.

| Mutation | Suite result | Failing tests (new) |
|---|---|---|
| M1 no name uniqueness check | 3 failed | `test_t1_invalid_project_profiles[duplicate]`, `test_t2_profile_operations`, `test_t2_invalid_file_refuses_changes` |
| M2 rename leaves index entries | 1 failed | `test_t2_profile_operations` |
| M3 unload ignores the engine state | 1 failed | `test_t7_unload_and_engine_state[bound-running]` |
| M4 Bearer header always sent | 1 failed | `test_t6_bearer_only_with_a_key_and_unreachable` |
| M5 oMLX error text not redacted | 1 failed | `test_t6_load_and_unload` |
| M6 runner ignores max_rounds | 2 failed | `test_t4_max_rounds_limits_tool_rounds`, `test_t8_runner_passes_offered_schemas` |
| M7 build ignores tool schemas | 1 failed | `test_t8_estimate_counts_tool_schemas` |
| M8 first-message title not set | 2 failed | `test_t9_new_session_titles`, `test_t9_new_session_route_title` |
| M9 'chat' not reserved | 1 failed | `test_t11_reserved_ids_refused[chat]` |
| M10 load called on the loop | 1 failed | `test_t12_load_off_loop` |

The worktrees of M1 to M3 were made before the prompt was moved to `dev/prompt/closed/`. Their runs therefore also show the baseline linter failure, which is not counted in the table. The worktrees of M4 to M10 were made after the move and show no other failure.

**Browser smoke** (headless Chromium through Playwright; script not committed). Setup:

- A fixture project was built with `tests/webui/fixture_project.py`.
- One local aiohttp stub served an OpenAI-compatible endpoint, reached through the real `OpenAICompatProvider`, and the oMLX admin API on the same port.
- The configuration had provider `local` (kind omlx) bound as planner and engine worker, and one project profile `Reviewer`.
- The viewport was 1440x900.

Observed:

| Step | Result |
|---|---|
| Drawer within the chat region, Over/under, divider at 0.15, 0.6 and 0.85, light and dark | pass (body scrolls: `overflow-y: auto`) |
| Drawer within the chat region, Side by side, light and dark | pass |
| Escape closes the drawer | pass |
| Save disabled without edits (project profile `Reviewer`) | pass |
| Planner profile read-only: fields disabled | pass |
| Add profile `Smoke` (file written) | pass |
| Save enabled after an edit; saved; disabled again | pass |
| Rename to `Smoke 2`; chat profile picker refreshed, lists Custom Parameters | pass |
| Delete with confirmation | pass |
| Custom Parameters saved for the session (`temperature 0.9` in the index entry) | pass |
| Model tab: provider, endpoint, key source `none`, window `65,536 tokens (oMLX)`, context use, roles `worker` | pass |
| Unload, then Load (buttons follow the state) | pass |
| Unload refused with a running engine state fixture: `Unload refused: a running engine uses planner-model as worker` shown in the tab | pass |
| Chat tab: tool list `work_status`, `read_template`, `read_guide`; round limit Save disabled without edit; saved as 4 | pass |
| Planner session button (chat hidden first): chat shown, item session `aaaaaaa1 Alpha title` selected | pass |
| New session title `New session 2026-12-07 HH:MM`, then `Which item needs me first?` after the first message | pass |
| tokens/s shown for a text reply with 42 generated tokens | pass |
| Console messages | none, except one line in the light Over/under run: Chromium's network log `Failed to load resource: ... 409 (Conflict)` for the deliberate refused unload. It is not a script error. |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 1 error (open prompt `task_type`), 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings are those of the baseline (design-14e05e35, design-7d400678, design-eb782f83). None concerns b6ea5352.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from This Prompt

1. One code fix after the first code commit was committed as `fix(webui)`, not `feat(webui)`. It makes `omlx_admin.admin_root()` drop a query string before it strips `/v1`. T5 found the problem with a base_url that carries a query.

No stop condition was reached. Interpretations where the prompt left a choice:

- Custom Parameters is not an element of `profiles` in `GET /api/chat/profiles`. The existing assertion of `test_t9_message_reply_with_tool_round` requires that list to stay `[System Default, planner]`. The response instead carries `custom: {name, kind, read_only}`, and the picker appends it.
- A new session's title is at most 60 characters in total: 59 characters and `…` when the line is cut.
- An unknown profile name answers 404. A change while `ai/chat/profiles.yaml` is invalid answers 409 with field `file`, so the GUI never rewrites a file it could not read. Read-only names (System Default, the planner profile, Custom Parameters) answer 400.
- In session settings, `null` removes a setting, so the session returns to no custom values or to `tools.MAX_ROUNDS`. An empty body answers 400.
- `key_source` for the legacy `omlx:` block without `api_key` is `none`, because the provider then uses the default key `local`. `endpoint` also removes user credentials from the URL.
- Several engine roles bound to one model are joined with "and" in the refusal message.
- Load and unload answer the state that follows from oMLX's status (load 200: `loaded`; unload 200: `unloaded`; 202: `unloading`) without a second model-list request. An unreachable oMLX answers 502 `oMLX: not reachable: ...`.
- `GET /api/chat/model` without `session` returns `context: null`.
- A `ConfigError` in a chat route answers 500 `Configuration: ...`, where it was previously unhandled.
- The tool list reports `MCPTools.failure` without consuming the notice that the next reply appends to the session.
- The Settings button is inserted into the chat region's title row (`.chead`) by `chat.js`, because `index.html` is not in the deliverable files.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations and Open Points

**Observations.** These were noticed in passing and were not fixed.

1. `SessionStore.rebuild_index()` does not recover `custom`, `max_rounds` or the first-message title of a new session. After a missing or corrupt index, those settings are lost and new sessions are titled "New session" again.
2. A reply started between the settings route's check for a running reply and its index write is not refused. The window is a few milliseconds.
3. If the planner profile file is invalid, its name is unknown, so a project profile may take that name.
4. After a profile is deleted, the session files still name it in earlier events. The index entry moves to the default profile.
5. In Side by side layout the drawer covers the session list and part of the conversation. It stays within the chat region.
6. The Model tab shows the model selected in the composer's picker, which may differ from the session's stored model before the next message.
7. Message actions, the reasoning level, session archive and the Settings screen were not implemented (out of scope).

**For the operator's live check in GTach**

1. Load and Unload against the real oMLX, with and without key verification. The Bearer key is the built provider's key. Check that a 202 shows `unloading` and that the model list then shows the model as unloaded.
2. Start an engine run and check that Unload of the worker or reviewer model is refused. A model given on the command line (`--model`) is not seen as in use (change-b6ea5352 risks).
3. In the Model tab, check the key source, the endpoint, and the window source `oMLX` for a model without a `context.model_context_windows` entry.
4. Check the profile file `ai/chat/profiles.yaml` after add, rename and delete: one header line and the profiles. Per design §9.1 it is committed.
5. For a Mistral provider, check that all five sampling fields are accepted by the endpoint.
6. Check the Chat tab with the project's `mcp_servers`: MCP tools listed with their descriptions. Lower the round limit and check that a reply stops after it.
7. Check the Planner session button on Work items, and the context indicator with tool schemas counted.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/exciting-ramanujan-0mc9jh` (pushed; not merged, no pull request)

**Starting commit:** `4d1b7ef3c030449a6a873ab769b92bd281cf4d61` (main `7020df5` plus the triple commit)

| Commit | Message |
|---|---|
| `8b527ee` | feat(webui): chat settings drawer, project profiles, oMLX load and unload (change-b6ea5352) |
| `ceabb56` | fix(webui): oMLX admin root ignores a base_url query (change-b6ea5352) |
| `91758ba` | test(webui): chat settings drawer, profiles, oMLX load and unload (change-b6ea5352) |
| `c18e536` | docs(dev): implementation report for prompt-b6ea5352 (draft); close the prompt |
| (the commit completing this report) | docs(dev): complete the report of prompt-b6ea5352 (mutation results, final counts) |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
