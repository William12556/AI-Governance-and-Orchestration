# Implementation Report: Planner Chat Core and Chat Region (prompt-e534ddb0)

Created: 2026 December 4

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

prompt-e534ddb0 (change-e534ddb0, issue-e534ddb0; web GUI work item 2b1) is implemented: FR-01 to FR-12.

- `providers.py` gains `StreamEvent` and `OpenAICompatProvider.stream()`; `complete()` and `normalise()` are unchanged. `AnthropicProvider.stream()` raises `ProviderError`.
- `ai/core/src/atomic.py` provides `write_atomic()`, used by the session index.
- The package `ai/webui/src/chat/` holds profiles, the planner binding and model list, sessions, the context builder, the read-only tools and the reply runner.
- `server.py` serves `/api/chat/` as part of the shell; `chat.delta` and `chat.message` go through the existing event hub.
- `static/chat.js` fills the shell's chat region.
- `config.template.yaml` carries the commented `webui.planner` line.

The planner is offered only read-only tools. The dispatcher refuses at call time any tool name outside the offered set. No command is run on behalf of the model. Provider error text is redacted before it reaches a session file, a response, an event or a log record.

Results: the full suite passes with no failure (baseline 1087 passed; final 1125 passed). Mutations M1 to M10 each fail their named test. Both checkers are unchanged on `dev/`. The browser smoke passed with no console message.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change | Functions and contents |
|---|---|---|
| `ai/core/src/providers.py` | modified (FR-01) | `SAMPLING_KEYS`, `STREAM_KINDS`, `StreamEvent`, `stream_stats()`, `OpenAICompatProvider.stream()`, `AnthropicProvider.stream()` |
| `ai/core/src/atomic.py` | new (FR-04) | `write_atomic()`, `_target_mode()` |
| `ai/webui/src/chat/__init__.py` | new | Package docstring |
| `ai/webui/src/chat/profiles.py` | new (FR-02) | `Profile`, `ProfileError`, `system_default()`, `load_profile()`, `planner_profile()`, `profiles()`, `default_profile()` |
| `ai/webui/src/chat/binding.py` | new (FR-03) | `read_config()`, `providers_config()`, `planner_binding()`, `model_key()`, `split_model_key()`, `Providers` (`planner`, `provider`, `models` cached for 60 s, with a 10 s bound per model list request), `find_model()`, `NO_PLANNER` |
| `ai/webui/src/chat/sessions.py` | new (FR-05) | `SessionStore` (`read_events`, `append`, `create`, `entries`, `rebuild_index`, `list`, `project_placeholder`), id helpers |
| `ai/webui/src/chat/context.py` | new (FR-06) | `context_window()`, `estimate_tokens()`, `item_status()`, `context_block()`, `to_openai()`, `summary_line()`, `build()` |
| `ai/webui/src/chat/tools.py` | new (FR-07) | `MCPTools` (owner task: connect, wait, close), `ToolSet` (`offered`, `dispatch`, `work_status`, `read_template`, `read_guide`), `substitute_project_root()`, `guide_files()`, `truncate()` |
| `ai/webui/src/chat/runner.py` | new (FR-08) | `ChatService` (`start`, `_run`, `_stream`, `view`, `open_item`, `open_new`, `list_sessions`, `context_use`, `models`, `profiles`, `close`), `RequestError` |
| `ai/webui/src/server.py` | modified (FR-09) | `CHAT_KEY`, `_error()`, `_add_chat_routes()`; `create_app()` calls it |
| `ai/webui/static/chat.js` | new (FR-10) | `initChat(api)`, `renderText()` |
| `ai/webui/static/app.js` | modified (FR-10) | Imports `initChat`; `shellHandlers` and `onShell()` keep the chat's event callbacks whichever screen is active |
| `ai/webui/static/app.css` | modified (FR-10) | Chat region rules |
| `ai/webui/static/index.html` | modified (FR-10) | `#chatBody` in the chat region |
| `ai/engine/config.template.yaml` | modified (FR-11) | Commented `planner:` line under `webui:` |
| `tests/core/test_stream_atomic.py` | new (FR-12) | T1, T2, T5 |
| `tests/webui/chat_support.py` | new (FR-12) | Stub provider and configuration |
| `tests/webui/test_webui_chat_services.py` | new (FR-12) | T3, T4, T6, T7, T8 |
| `tests/webui/test_webui_chat_routes.py` | new (FR-12) | T9 to T13 |
| `tests/webui/test_webui_screens.py` | added case | `chat.js` added to `test_t13_static_checks` |
| `dev/reports/report-e534ddb0-webui-planner-chat.md` | new | This report |
| `dev/prompt/closed/prompt-e534ddb0-webui-planner-chat.md` | moved | Prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Result |
|---|---|
| Baseline (39ac027, before any edit) | 1087 passed, 4 skipped, 0 failed |
| Final | 1125 passed, 4 skipped, 0 failed |

The 38 added cases are 37 new tests plus the `chat.js` case of `test_t13_static_checks`. `test_t10_routes`, `test_t13_static_checks` (existing cases) and server T14 pass unchanged.

**New tests**

- T1: `test_t1_stream_events_in_order`, `test_t1_tool_call_without_id_gets_generated_id_and_finish_defaults`, `test_t1_text_only_stream_finishes_stop_and_complete_unchanged`
- T2: `test_t2_stream_error_is_redacted[create]`, `test_t2_stream_error_is_redacted[iteration]`, `test_t2_anthropic_stream_not_supported`
- T3: `test_t3_repository_planner_profile`, `test_t3_invalid_profiles[no-name, no-prompt, prompt-file-outside, sampling-key, sampling-value]`, `test_t3_prompt_file_inside_and_missing_profile`
- T4: `test_t4_bindings`, `test_t4_no_planner_message_and_error_in_chat`, `test_t4_models`
- T5: `test_t5_write_atomic_new_file`, `test_t5_write_atomic_keeps_mode`, `test_t5_write_atomic_failure_leaves_no_temporary_file`
- T6: `test_t6_append_read_and_truncated_line`, `test_t6_index_rebuilt[missing, corrupt]`, `test_t6_ids_and_create`
- T7: `test_t7_context_for_item_session`, `test_t7_window_sources`, `test_t7_tool_results_replaced_with_their_call`
- T8: `test_t8_offered_tools_and_call_time_refusal`, `test_t8_truncation_and_substitution`, `test_t8_mcp_failure_offers_gui_tools_and_reports_once`, `test_t8_round_limit`
- T9: `test_t9_message_reply_with_tool_round`, `test_t9_provider_error_ends_reply`, `test_t9_no_planner_configured`
- T10: `test_t10_item_sessions`
- T11: `test_t11_key_never_leaves_the_provider`
- T12: `test_t12_chat_front_end_static_checks`; `test_t13_static_checks[static/chat.js]`
- T13: `test_t13_config_template_planner_line`

**Mutation check.** Each mutation was applied to a temporary copy of the repository, and the full offline suite was run on that copy.

| Mutation | Result | First failing test |
|---|---|---|
| M1 tool-call arguments not assembled across chunks | 1 failed | `test_t1_stream_events_in_order` |
| M2 `redact()` skipped in stream errors | 2 failed | `test_t2_stream_error_is_redacted[create]` |
| M3 sampling key validation removed | 1 failed | `test_t3_invalid_profiles[sampling-key]` |
| M4 `write_atomic` without cleanup | 1 failed | `test_t5_write_atomic_failure_leaves_no_temporary_file` |
| M5 truncated line not skipped | 1 failed | `test_t6_append_read_and_truncated_line` |
| M6 last user message summarised | 1 failed | `test_t7_context_for_item_session` |
| M7 call-time tool check removed | 1 failed | `test_t8_offered_tools_and_call_time_refusal` |
| M8 round limit removed | 1 failed | `test_t8_round_limit` |
| M9 concurrent replies allowed | 1 failed | `test_t9_message_reply_with_tool_round` |
| M10 session error text not redacted | 1 failed | `test_t11_key_never_leaves_the_provider` |

**Browser smoke (headless Chromium; script not committed).** Setup:

- A fixture project used a local aiohttp stub of an OpenAI-compatible endpoint, reached through the real `OpenAICompatProvider`.
- The stub streamed reasoning, one `work_status` tool call split over two chunks, a Markdown reply and usage.
- One item session was created before the browser opened.

Observed:

- The session list showed Project first, then `aaaaaaa1 Alpha title`.
- The model picker listed the provider's two models. The profile picker showed System Default and the planner profile (read-only).
- The context indicator showed `599 / 32,768 tokens` before the message and `867 / 32,768 tokens` after it.
- Shift+Enter inserted a line break; Enter sent the message. The streamed reply appeared in place.
- Reasoning and the tool call were collapsed. The tool call showed its arguments and result.
- The final reply rendered bold, inline code, a two-item list and a fenced code block.
- Each assistant message had a statistics line, for example `900 prompt tokens · 42 generated · 92.67 tokens/s · 0.457 s`.
- Opening the item session from the list showed the status line `· stage change · next: You: approve change`.
- Layouts:
  - Over/under: the chat was 512 px high.
  - Side by side: the chat was 540 px wide with the session list and 350 px without it.
  - With the chat hidden, the chat strip was 40 px wide.
- Dark appearance: the body background was rgb(22, 22, 24).
- No console message or page error appeared in either appearance.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final runs include this report and the prompt move to `dev/prompt/closed/`; the four linter warnings are the baseline's (design-eb782f83 and others), none concerns e534ddb0.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from This Prompt

None. Interpretations where the prompt left a choice:

- Session ids in routes and the model as `<provider>/<model>`: the model string splits at the first `/`, so a model id may itself contain `/`.
- The project session is listed before its first use from a placeholder entry. Its file and index entry are written with its first message, as "created on first use" states.
- `POST /api/chat/sessions` answers 201 when it creates a session and 200 when it returns an existing one. `GET /api/chat/sessions/{id}` also returns `reply`, the id of a reply still running, so the browser can show it.
- When the context is reduced, the summary lines are placed in one system message after the context block. Placing them there keeps assistant tool calls and their tool results paired.
- The round-limit request is the request made without tools after eight rounds. It appends a note to the content of the last tool message in that request only, rather than adding a message of another role.
- The `{PROJECT_ROOT}` substitution also covers `env` values, as the engine's rule does.
- The MCP client is owned by a dedicated task, because `MCPClient.connect()` and `close()` must run in one task. That task connects on first use and closes the client at application cleanup.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations and Open Points

**Observations.** These were noticed in passing and were not fixed.

1. `MCPClient` reports a server that failed to connect only in its printed output and has no public list of connected servers. `chat/tools.py` therefore reads `_sessions` to name the failed servers (`mcp_client.py` is out of scope).
2. `plugins.RESERVED_IDS` reserves `shell` and `events` but not `chat`. A plugin with the id `chat` would be mounted at `/api/chat/` beside the chat routes (`plugins.py` is out of scope).
3. Design §5.2 names `POST /api/chat/{session}/messages`; the prompt's FR-09, which this work follows, names `/api/chat/sessions/{id}/messages`. The design table may need the prompt's form.
4. Design §14.0 v1.4 places `atomic.py` in work item 2c; the prompt delivers it in 2b1. As the prompt's notes say, the planner updates `ai/core/README.md` after review.
5. If a crash happens between a session line and the index write, the index message count is one short. The index is rebuilt only when it is missing or invalid; the session file itself is complete.
6. The framework's own `.gitignore` does not list `ai/chat/sessions/`. Downstream projects add it (change-e534ddb0 deployment notes).

**Open points for the planner**

1. Item sessions can be created through `POST /api/chat/sessions {kind: item}`, but no control in the GUI creates one. FR-10 lists none, and the Work items screen has no link to the chat. Without such a control, the operator can open only item sessions that already exist. This is a candidate for 2b2.
2. Each "New session" has the title "New session"; only last use and message count tell them apart.
3. The context estimate counts message content and tool calls, not the tool schemas sent with the request.
4. The GUI's window resolution follows FR-06 (per-model entry, live oMLX query, 32768). It does not use the engine's explicit `context.context_window` override.

**For the operator's live check with oMLX (GTach, `webui.planner` set, `ai/chat/sessions/` in `.gitignore`)**

1. A request carries two leading system messages, the profile prompt and the context block, as FR-06 specifies. Some chat templates, including some Mistral templates, accept only one system message. Check that the planner model accepts the request, and also after a long session has produced a third system message with summary lines.
2. Native tool calls: `stream()` assembles `delta.tool_calls` only. It does not parse plain-text tool calls, as `complete()` does for Mistral and Cohere output. Check that the oMLX model's tool calls arrive as native calls.
3. Reasoning appears only when the server sends `delta.reasoning_content`.
4. Check that the usage chunk arrives with `stream_options.include_usage`, so the statistics line shows token counts and tokens per second.
5. The model list comes from `GET /v1/models`; check that it lists the expected models. Also check the context window shown for the planner model, which comes from the per-model entry or the oMLX admin query.
6. Check the MCP read-only tools with the project's `mcp_servers`. On the first reply, the filesystem server is started with `{PROJECT_ROOT}` substituted.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/bold-einstein-g9thf4` (pushed; not merged, no pull request)

**Starting commit:** `39ac02799940a779c069470c118ad011b35e5298`

| Commit | Message |
|---|---|
| `3e34301` | feat(core): streamed completions and atomic file replacement |
| `197d72a` | feat(webui): planner chat core and chat region |
| `d39e28b` | test: planner chat, streaming and atomic write |
| (the commit adding this report) | docs(dev): implementation report for prompt-e534ddb0; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
