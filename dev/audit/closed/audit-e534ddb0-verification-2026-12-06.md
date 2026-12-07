# Verification Audit — Planner Chat Core, Planner Profile and Chat Region (change-e534ddb0)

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

- **Subject:** change-e534ddb0 (web GUI work item 2b1). The claims audited are issue-e534ddb0 v1.1, change-e534ddb0 v1.2, prompt-e534ddb0 (closed) and report-e534ddb0 v1.0.
  - Implementation commits: `3e34301` (feat(core)), `197d72a` (feat(webui)) and `d39e28b` (test). The report and prompt move are in `4280595`.
  - Range requested: `274c84d..4280595`. Within it, `560103b` and `39ac027` belong to change-7517d2b2 and change-ea3a0388. The starting commit of this change is `39ac027`, as report §7.0 states.
  - Planner commit `14d4fc4` (governance 12.17, manifest, `ai/core/README.md`, document statuses) was checked for the version match only.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-12 are implemented. The 37 new tests and the `chat.js` case of `test_t13_static_checks` are present and pass (§3.0).
  - **CON-09:** only `get_openai_tools(readonly=True)` and the three GUI tools are offered. `ToolSet.dispatch` refuses at call time any name outside the offered set. A probe had a model call `write_file` in every round: all eight calls were refused, the ninth request carried no tools, and its tool call was not executed. No command is run on behalf of the model (§3.2).
  - **NFR-02:** provider error text is redacted in `stream()` and again in the runner. The error is raised unchained. A probe drove the real `OpenAICompatProvider.stream()` through the routes with a stub client whose error contained the key. The key appeared in no session file, response, event or log record (§3.3).
  - **Append-only sessions:** `<id>.jsonl` is opened only in mode `ab` and fsynced after each line. `index.json` is the only file replaced, and it is replaced with `write_atomic` (§3.4).
  - **Mutations:** M1 to M10 were re-run against the full offline suite. Each was killed by its named test, with the same failure counts as report §3.0 (§4.0).
  - **Suite:** `39ac027` 1087 passed, 4 skipped; `14d4fc4` 1125 passed, 4 skipped. Both checkers on `dev/` are unchanged: 0 errors, the same 4 linter warnings (§5.0).
  - **Commit scope:** the implementation paths are limited to `deliverable.files` and the prompt move (§5.2).
  - **Governance:** governance.md 12.17 and manifest `model.version` "12.17" match (§3.5).
  - **Findings:** one low finding, F-01. Synchronous provider construction runs on the event loop in `Providers.models()` and in the reply runner. With a Keychain-backed provider, the `security` lookup (bounded at 10 s) blocks every route, the SSE stream and the poller while it runs. This partly misses FR-09's "Services run in threads or as tasks so the poller is not blocked" (§6.4).
- **Recommendation:** F-01 is an other low (P02.11). Record it in `dev/task.md` as deferred with the 2b2 points. It does not hold the change open, so change-e534ddb0 can close (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/fervent-einstein-tcl3r3` was at `14d4fc4` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - requirements-7d400678 (CON-08, CON-09, NFR-02, NFR-05, FR-03-02, FR-03-04, FR-03-10);
  - design-7d400678 §5.1 and §5.2;
  - the `dev/task.md` row `7d400678` (the known 2b2 points);
  - T08 and audit-ea3a0388 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `14d4fc4` (the checkout) and in a detached worktree at `39ac027`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Code review:** `git diff 39ac027 4280595` was read line by line against FR-01 to FR-12, together with the call sites it depends on: `MCPClient`, `scope.is_readonly_tool`, `make_provider` and `_resolve_api_key`, the security middleware and `services/items`.
- **Mutations:** each of M1 to M10 was applied to its own detached worktree at `4280595`, and the full offline suite was run on each. The worktrees were then removed (§4.0).
- **Probes** (pytest modules and scripts in the session scratchpad, not committed). All of them exercise lines the change altered:
  - P1: `MCPTools` with an `mcp_servers` entry whose `env` holds a token and an invalid value. Checks whether the failure notice carries the token.
  - P2: `GET /api/chat/context`, `/models`, `/sessions`, `/sessions/project` and a `POST` message with an unparsable `ai/config.yaml`.
  - P3: the real `OpenAICompatProvider.stream()` with a stub client that streams one delta and then raises an error containing the key, run through the routes, with log capture at DEBUG.
  - P4: a stub model that calls `write_file` in every round.
  - P5: event-loop lag while `GET /api/chat/models` builds a provider through a factory that takes 2 s synchronously (standing in for the Keychain lookup).
- **Browser check:** headless Chromium (Playwright 1.63.0), 1440 × 900, light and dark. The server came from `server.create_app` on a fixture project, using the test stub provider (one tool round, then reasoning and a Markdown reply) and one item session.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `4280595` | Result |
|---|---|---|---|
| FR-01 | `StreamEvent`; `OpenAICompatProvider.stream()` with `stream=True` and usage; text, reasoning, assembled tool calls (ids as `complete()`), done with stats; sampling keys filtered; redacted `ProviderError`; `AnthropicProvider.stream` raises | `providers.py` `SAMPLING_KEYS`, `StreamEvent`, `stream_stats`, `stream()`, `AnthropicProvider.stream`. Tool calls are assembled by index, with ids from `tc.id or new_tool_call_id()`, as `normalise()` does. `complete()` and `normalise()` are unchanged: the diff only adds lines and the `AsyncIterator` import. T1, T2, M1, M2, P3 | Met |
| FR-02 | `planner_profile`, `profiles`, validation errors naming file and field, `prompt_file` inside the model folder, default profile | `chat/profiles.py`. `_inside()` uses `realpath` and `commonpath`; absolute paths are refused. The planner profile is the default. T3, M3 | Met |
| FR-03 | `webui.planner` resolved like `build_role_bindings`, legacy `omlx:` fallback, `NO_PLANNER` message; `models()` per provider with redacted errors; anthropic not usable; 60 s cache; configuration errors in the chat | `chat/binding.py`. T4. P2: with an unparsable configuration, `/models` returns the error as `notice` and the server keeps serving | Met |
| FR-04 | `write_atomic`: `mkstemp` in the target directory, mode kept or `0o666 & ~umask`, `os.replace`, cleanup on any exception | `ai/core/src/atomic.py` (cleanup on `BaseException`). T5, M4 | Met |
| FR-05 | Sessions: append with fsync, never rewritten; `index.json` via `write_atomic`; ids; entry and event fields; truncated line skipped with one warning; index rebuilt | `chat/sessions.py`; §3.4. T6, M5 | Met |
| FR-06 | Two system messages; context block from files only; window resolution; 80 % reduction, oldest first, never the last user message; estimate and window returned | `chat/context.py`. The loop condition `cut < last_user` keeps the last user message and everything after it. T7, M6 | Met |
| FR-07 | One `MCPClient` per process, `{PROJECT_ROOT}` substituted, lazy connect, closed at cleanup; read-only MCP tools plus `work_status`, `read_template`, `read_guide`; call-time refusal; truncation to 20000 characters; 8 rounds; failure shown once | `chat/tools.py`; §3.2. T8, M7, M8, P1, P4 | Met |
| FR-08 | Runner: user message, streamed rounds with `chat.delta`, tool execution, final message with reasoning and stats, `chat.message`; error event with redacted text; one reply per session | `chat/runner.py`. `self.running` is set before the first `await` of `start()`. T9, T11, M9, M10, P3 | Met |
| FR-09 | Routes under `/api/chat/`, statuses 201/200/202/400/404/409, errors per design §5.1, services in threads or tasks so the poller is not blocked | `server.py` `_add_chat_routes`. T9, T10. P2: an unexpected exception reaches the existing middleware and returns a §5.1-shaped 500. The poller part is partly missed: F-01 | Met, except F-01 |
| FR-10 | Chat region: session list with search, project session first, 'New session'; title and status line; renderer; collapsed reasoning and tool calls; statistics; error notices; Enter / Shift+Enter; model picker grouped by provider; profile picker; context indicator; deltas in place; layouts unchanged | `static/chat.js`, `app.js` (`onShell`), `app.css`, `index.html`. T12. Browser check §3.6 | Met |
| FR-11 | Commented `planner:` line under `webui:` in `config.template.yaml` | Present, verbatim. T13 | Met |
| FR-12 | Tests T1 to T13; docstrings name change-e534ddb0 | §3.7 | Met |

### 3.2 CON-09: Read-Only Tools and the Call-Time Refusal

- **Offered set** (`ToolSet.__init__`): MCP tools come only from `mcp_client.get_openai_tools(readonly=True)`, which applies the fail-closed `scope.is_readonly_tool` (unchanged code). MCP tools named like a GUI tool are dropped, and the three GUI tools are appended. `names` is the frozen set of offered names.
- **Call time** (`ToolSet.dispatch`, `tools.py:219`): any name not in `names` returns `Error: tool '<name>' is not offered …` before any dispatch. MCP calls reach `MCPClient.call_tool` only after this check. T8 asserts that `write_file` is refused and that the stub session receives no call. M7 removes the check and is killed.
- **Round limit** (`runner.py:270`, `:280`): when `rounds` reaches `MAX_ROUNDS`, the request carries `tools=None`. Tool calls returned anyway are not executed, because the guard is `calls and offer`. P4 had a stub model call `write_file` on every request:
  - 9 requests were made;
  - the 8 tool results all start with the refusal text;
  - no file was created;
  - the ninth reply's tool call was not executed.
- **GUI tools read only:**
  - `read_guide` builds no path from its argument; it looks the name up in a listing of two folders.
  - `read_template` reads only `manifest.documents[kind].template`.
  - `work_status` reads the stage report.
- **No command:** `chat/` imports no `subprocess` and runs no command. The MCP servers are started from `ai/config.yaml` on first use, not from model output.

### 3.3 NFR-02: No Secret in Sessions, Responses, Events or Logs

- `stream()` (`providers.py`) catches every `Exception`, passes `"<type>: <message>"` through `redact()` and raises `ProviderError` outside the `except` block, so neither `__cause__` nor `__context__` carries the original. M2 is killed by both T2 cases.
- `ChatService._run` (`runner.py:295-303`) passes the text through `provider.redact()` before the log record and the error event. M10 is killed by T11, and the mutated run's captured log shows the key, which confirms the channel.
- `Providers._list` redacts a provider's model-list error. T4 asserts that the key is absent and `REDACTED` is present.
- P3 used the real `OpenAICompatProvider` with `secret=` set. The stored error event reads `ProviderError: RuntimeError: Error code: 401 - invalid api key API-KEY-REDACTED`. The key was absent from:
  - the session files;
  - five response bodies;
  - all published events;
  - all log records at DEBUG.
- P1: an invalid `mcp_servers.<name>.env` value produces a pydantic message that names only the offending field and value. The token in another `env` entry was not in the notice.
- Keys reach a provider only through `api_key_env` or `api_key_keychain`. A literal `api_key` is accepted only for kind omlx or a local `base_url` (`_resolve_api_key`, unchanged), so no remote key is stored where an unredacted error could carry it.

### 3.4 Append-Only Session Files

- The only write to a `.jsonl` file is `SessionStore._append_line`. It opens the file in mode `ab`, writes one line, then flushes and fsyncs. If a crash left the file without a final newline, it prepends a line end to its own line, so the earlier fragment stays a separate, skipped line. Nothing in `chat/` truncates, renames or rewrites a session file; the only other write is `create()`'s `touch(exist_ok=True)`. Grep: the only `open(` calls in `chat/` are this append, a read of the last byte, and two profile reads.
- `index.json` is replaced only through `write_atomic`, under the store's `RLock`. `append`, `create` and `entries` (which may rebuild the index) hold the same lock.
- Session ids from URLs are checked against `^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})$` before any path is built (`SessionStore.path`), so a route cannot name a file outside `ai/chat/sessions/`.
- T6 covers append, read-back, a truncated last line (skipped with exactly one warning, followed by a readable append) and a missing or corrupt index. M5 is killed.

### 3.5 Governance Version

- governance.md Version History ends with row 12.17, dated 2026-12-06 (P10.6 layout names `planner-profile.yaml`). `manifest.yaml` has `model.version: "12.17"   # tracks governance.md`.
- No other `12.16` reference to the model version remains under `ai/`; the one hit is the P12.16 protocol number. The test suite passes at `14d4fc4`.
- `planner-profile.yaml` is unchanged in `39ac027..14d4fc4`.

### 3.6 Browser Check (FR-10)

| Check | Observed |
|---|---|
| Session list | Project first ("not used yet · 0 messages"), then `bbbbbbb2 Beta title` |
| Model picker | `local/other-model`, `local/planner-model`, grouped under `local` |
| Profile picker | System Default; software-engineering planner (read-only) |
| Context indicator | `599 / 32,768 tokens` before the message, `846 / 32,768 tokens` after |
| Composer | Shift+Enter inserted a line break (`"Where\nis B?"`); Enter sent the message |
| Reply | Reasoning and the `work_status({"uuid":"bbbbbbb2"})` tool call collapsed. The reply rendered 1 bold run, inline and fenced code, 2 list items and 1 `pre` block. Statistics: `10 prompt tokens · 5 generated · 10 tokens/s · 0.5 s` |
| Item session | Title `bbbbbbb2 Beta title`; status line `· stage implement · next: Engine: run the loop` |
| Appearance | Body background `rgb(255, 255, 255)` light, `rgb(22, 22, 24)` dark |
| Console | No message or page error in either appearance |

This check used the test stub provider, not an HTTP endpoint. Report §3.0 records the implementing session's smoke through the real provider and an aiohttp stub. change-e534ddb0 v1.2 records the operator's live check with Magistral on oMLX.

### 3.7 Test Cases

| Test | Test functions | Result |
|---|---|---|
| T1 | `test_t1_stream_events_in_order`, `test_t1_tool_call_without_id_gets_generated_id_and_finish_defaults`, `test_t1_text_only_stream_finishes_stop_and_complete_unchanged` | Present, pass |
| T2 | `test_t2_stream_error_is_redacted[create]`, `[iteration]`, `test_t2_anthropic_stream_not_supported` | Present, pass |
| T3 | `test_t3_repository_planner_profile`, `test_t3_invalid_profiles[5 cases]`, `test_t3_prompt_file_inside_and_missing_profile` | Present, pass |
| T4 | `test_t4_bindings`, `test_t4_no_planner_message_and_error_in_chat`, `test_t4_models` | Present, pass |
| T5 | `test_t5_write_atomic_new_file`, `_keeps_mode` (0640), `_failure_leaves_no_temporary_file` | Present, pass |
| T6 | `test_t6_append_read_and_truncated_line`, `test_t6_index_rebuilt[missing, corrupt]`, `test_t6_ids_and_create` | Present, pass |
| T7 | `test_t7_context_for_item_session`, `test_t7_window_sources`, `test_t7_tool_results_replaced_with_their_call` | Present, pass |
| T8 | `test_t8_offered_tools_and_call_time_refusal`, `_truncation_and_substitution`, `_mcp_failure_offers_gui_tools_and_reports_once`, `_round_limit` | Present, pass |
| T9 | `test_t9_message_reply_with_tool_round` (202, 409, 400, unknown model, 403 without token), `test_t9_provider_error_ends_reply`, `test_t9_no_planner_configured` | Present, pass |
| T10 | `test_t10_item_sessions` | Present, pass |
| T11 | `test_t11_key_never_leaves_the_provider` | Present, pass |
| T12 | `test_t12_chat_front_end_static_checks`; `test_t13_static_checks[static/chat.js]` | Present, pass |
| T13 | `test_t13_config_template_planner_line` | Present, pass |

- The only existing test module changed is `test_webui_screens.py`: it gains `CHAT_JS` and adds it to the `test_t13_static_checks` parametrisation, as T12 asks. `test_t10_routes` and server T14 are unchanged and pass.
- The T8 prompt text asks for "a model call of write_file". T8 checks the refusal at the dispatcher. P4 confirms the same refusal through the runner.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `4280595`. The full offline suite was run on each, three worktrees in parallel.

| Mutation | Change applied | Result | First failing test | Report §3.0 |
|---|---|---|---|---|
| M1 | `providers.py` `entry["arguments"] += fn.arguments` → `=` | 1 failed, 1124 passed | `test_t1_stream_events_in_order` | same |
| M2 | `stream()` error text not passed through `redact()` | 2 failed, 1123 passed | `test_t2_stream_error_is_redacted[create]` | same |
| M3 | `profiles.py` `if key not in SAMPLING_KEYS:` → `if False:` | 1 failed, 1124 passed | `test_t3_invalid_profiles[sampling-key]` | same |
| M4 | `atomic.py` `os.remove(tmp_path)` → `pass` | 1 failed, 1124 passed | `test_t5_write_atomic_failure_leaves_no_temporary_file` | same |
| M5 | `sessions.py` `json.JSONDecodeError` removed from the skipped exceptions | 1 failed, 1124 passed | `test_t6_append_read_and_truncated_line` | same |
| M6 | `context.py` `cut < last_user` → `cut <= last_user` | 1 failed, 1124 passed | `test_t7_context_for_item_session` | same |
| M7 | `tools.py` `if name not in self.names:` → `if False:` | 1 failed, 1124 passed | `test_t8_offered_tools_and_call_time_refusal` | same |
| M8 | `runner.py` `offer = toolset.offered` in every round | 1 failed, 1124 passed | `test_t8_round_limit` | same |
| M9 | `runner.py` `if session_id in self.running:` → `if False:` | 1 failed, 1124 passed | `test_t9_message_reply_with_tool_round` | same |
| M10 | `runner.py` `provider.redact(text)` → `text` | 1 failed, 1124 passed | `test_t11_key_never_leaves_the_provider` | same |

All ten mutations are killed by their named tests. No mutation survives.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `39ac027` (baseline) | 1087 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `14d4fc4` (after) | 1125 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The 38 added cases match report §3.0. The four linter warnings are the baseline's: the YAML `schema_type` warnings on design-14e05e35, design-7d400678 and design-eb782f83, and one anchor in design-eb782f83.
- `providers.py`: `complete()`, `normalise()` and every existing function are unchanged, and the engine suite passes unchanged.
- `ai/core/` imports no other component. `chat/` imports only `ai/core/src` modules (`providers`, `manifest`, `stages`, `atomic`, `mcp_client`) and `services`, and never `ai/engine/`.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `3e34301` feat(core) | `ai/core/src/atomic.py` (new), `ai/core/src/providers.py` |
| `197d72a` feat(webui) | `ai/webui/src/chat/` (7 new files), `ai/webui/src/server.py`, `ai/webui/static/chat.js` (new), `app.js`, `app.css`, `index.html`, `ai/engine/config.template.yaml` |
| `d39e28b` test | `tests/core/test_stream_atomic.py`, `tests/webui/chat_support.py`, `test_webui_chat_services.py`, `test_webui_chat_routes.py` (new), `test_webui_screens.py` (one added case) |
| `4280595` docs(dev) | `dev/reports/report-e534ddb0-webui-planner-chat.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 39ac027 4280595` touches 22 paths, all in `deliverable.files` or the prompt move.
- The commit types follow `deliverable.format_requirements`.
- No forbidden file was touched: `planner-profile.yaml`, governance, manifest, orchestrator, `approve.py`, the checkers, `stages.py`, `manifest.py`, `mcp_client.py`, the screen plugins, Overwatch, READMEs, `dev/design/`, `dev/requirements/` and `dev/task.md`.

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

- **F-01: Provider construction runs synchronously on the event loop, so a Keychain lookup blocks the whole GUI while it runs.**
  - **Location:**
    - `ai/webui/src/chat/binding.py:193` (`provider = self.provider(name, config)` in `Providers._list`, reached from `GET /api/chat/models` and from `ChatService._model` in `POST …/messages`);
    - `ai/webui/src/chat/runner.py:257` (`provider = self.providers.provider(provider_name, config)` in `ChatService._run`).
    - Both call `Providers.provider()` (`binding.py:140-152`), which calls `make_provider` on the event loop thread.
  - **Defect:** `make_provider` resolves the key synchronously. For `api_key_keychain`, it runs `/usr/bin/security find-generic-password` through `subprocess.run`, with a 10 s timeout (`_KEYCHAIN_TIMEOUT`). The first construction also imports `openai` and builds the client (0.36 s measured here). The rest of the change keeps blocking work off the loop with `asyncio.to_thread`: sessions, views, the context build, the window query and tools. These two calls do not.
  - **Effect:** for the duration of the lookup, no other request is served and the SSE stream and the state poller stop. A provider whose lookup fails (locked Keychain, access dialog unanswered) raises `ConfigError` and is not cached, so every later `models()` recomputation and every reply repeats the block. A successful construction is cached while the provider's configuration is unchanged.
  - **Reproduction (P5):** a factory taking 2 s synchronously, fixture project, `GET /api/chat/models`. The maximum event-loop lag was 0.001 s before the request and 1.95 s during it, in two runs.
  - **Criterion affected:** FR-09, "Services run in threads or as tasks so the poller is not blocked". The handlers are tasks, but this call blocks the loop they run on.
  - **Exposure:** macOS with a Keychain-backed provider (the documented way to configure the Mistral API, change-7d953510). A lookup on an unlocked Keychain is normally brief. The 10 s case needs a locked Keychain or an access dialog left open. Environment-variable keys and oMLX are affected only by the one-time client construction.
  - **Remedy (suggested, for the planner):** build the provider with `await asyncio.to_thread(self.provider, name, config)` at both call sites, or make `Providers.provider` async with the factory call in a thread.
  - **Disposition (P02.11):** other low: recorded in `dev/task.md` as deferred; does not hold the change open.

### 6.5 Info

None.

**Considered and not a finding**

- **Synchronous file reads on the loop:** `ChatService.entry()`, `_profile()` and `defaults()` read `ai/config.yaml`, the manifest and the session index on the event loop in `start()` and `context_use()`. These are local reads of a few milliseconds; only the Keychain path of F-01 has a material duration.
- **Unparsable `ai/config.yaml`:** `GET /api/chat/context?model=…` raises `ConfigError` outside `guarded()`. The existing middleware turns it into `500 {"error": "internal server error"}`, which is §5.1-shaped (P2). `/models` reports the configuration error as `notice`, so the chat still shows it, as FR-03 asks.
- **`write_atomic` sets the umask briefly** (`os.umask(0)` and back) to read it, in a threaded process. This is FR-04's rule, copied from the engine helper. Every chat file creation and index write runs under the store's lock, and no other GUI code writes files in 2b1.
- **MCP read-only tools can read any file inside the MCP server's allowed folders,** and the result is stored in the session file. This is FR-07 as specified. Keys are not kept in project files: they come from `api_key_env` or the Keychain, and a literal `api_key` is accepted only for local providers.
- **Partial streamed text is not stored when a stream fails mid-reply** (P3: the delta "Hi" was shown, then an error event was written). FR-08 asks for an error event only.
- **Already known and excluded by the audit request** (`dev/task.md` row `7d400678`, work item 2b2): a control to open a work item's session; distinct titles for new sessions; reserving the plugin id `chat`; tokens/s on short tool-call messages; and the context estimate without tool schemas.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 names the session branch `claude/bold-einstein-g9thf4`, which is no longer on `origin`. The "pushed, not merged" criterion is evidenced by the report and by `4280595` being an ancestor of `origin/main` (fast-forward).
- **O-02:** a rebuilt index gives an item session the title `<uuid>` and drops the work item title, which only `create()` sets (`sessions.py:172`). The title is not restored later, because `create()` returns an existing entry unchanged. Cosmetic.
- **O-03:** if the process stops between appending an assistant message with tool calls and appending its tool results, the next request carries a tool call without its result, which some servers reject. Report §6.0 item 5 records the related index-count case.
- **O-04:** the browser check here used the test stub provider at 1440 × 900 in the default layout only. The over/under and hidden-chat layouts were measured by the implementing session (report §3.0) and are not repeated here.
- **O-05:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-e534ddb0"
  title: "Verification audit — change-e534ddb0 planner chat core, planner profile and chat region (web GUI work item 2b1)"
  date: "2026-12-07"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py, ai/core/src/atomic.py, ai/webui/src/chat/, ai/webui/src/server.py, ai/webui/static/chat.js, app.js, app.css, index.html, ai/engine/config.template.yaml, tests/core/test_stream_atomic.py, tests/webui/chat_support.py, test_webui_chat_services.py, test_webui_chat_routes.py, test_webui_screens.py (39ac027..4280595; change-e534ddb0)"
  criteria:
    - "prompt-e534ddb0 FR-01 to FR-12, test cases T1 to T13 and success criteria"
    - "CON-09: only read-only tools offered; call-time refusal; round limit without tools"
    - "NFR-02: no secret in session files, responses, events or logs"
    - "FR-05, NFR-05: session files append-only; index replaced atomically"
    - "mutations M1 to M10 against the full offline suite"
    - "regressions: full suite at 39ac027 and 14d4fc4; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files and the prompt move"
    - "governance.md 12.17 and manifest model.version 12.17 match"
    - "defects introduced on lines changed by 39ac027..4280595"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Work item 2b2 points already in dev/task.md: session control, titles, plugin id chat, tokens/s, context estimate"
    - "Commits 560103b and 39ac027 (change-7517d2b2, change-ea3a0388); planner commit 14d4fc4 except the version match"
    - "Operator live check with oMLX in GTach; here a stub provider and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/binding.py:193 (Providers._list) and ai/webui/src/chat/runner.py:257 (ChatService._run), via Providers.provider (binding.py:140-152)"
      description: "F-01: make_provider runs on the event loop; for api_key_keychain it runs /usr/bin/security synchronously (up to 10 s), blocking every route, the SSE stream and the poller; a failed lookup is not cached and repeats. Probe: 2 s synchronous factory gave 1.95 s loop lag during GET /api/chat/models. Partly misses FR-09 'services run in threads or as tasks so the poller is not blocked'"
  info: []

observations:
  - "O-01: session branch claude/bold-einstein-g9thf4 no longer on origin; 'pushed, not merged' evidenced by report §7.0 and 4280595 being an ancestor of origin/main"
  - "O-02: a rebuilt index titles an item session with its uuid only; the work item title is not restored, because create() returns the existing entry"
  - "O-03: a stop between an assistant tool-call message and its tool results leaves an unpaired tool call in the next request"
  - "O-04: browser check here with the stub provider, default layout, 1440x900 only; other layouts per report §3.0"
  - "O-05: tests not run under Python 3.11"

metrics:
  items_audited: 22
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Record F-01 in dev/task.md as a deferred low with the work item 2b2 points (provider construction in a thread at binding.py:193 and runner.py:257)"
  - "Close change-e534ddb0 with issue-e534ddb0, prompt-e534ddb0 (already closed), report-e534ddb0 and this audit: every acceptance criterion except the F-01 part of FR-09 is met, all mutations are killed, no regression"

traceability:
  design_refs:
    - "design-7d400678 v1.6 §5.1, §5.2, §8.0, §9.1, §9.2"
    - "requirements-7d400678 FR-03, CON-08, CON-09, NFR-02, NFR-05"
  issue_refs:
    - "issue-e534ddb0"
  related_audits:
    - { audit_ref: "audit-ea3a0388", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0): 39ac027 1087 passed, 4 skipped; 14d4fc4 1125 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors, 0 warnings, both unchanged. M1 to M10 each killed by its named test (M2: 2 failed; others: 1 failed). Probes: call-time refusal through the runner (8 refused, 9th request without tools); key absent from files, responses, events and DEBUG logs with the real OpenAICompatProvider; MCP env token absent from the failure notice. Browser check (Chromium, Playwright 1.63.0, light and dark): FR-10 elements present, no console message."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial verification audit of change-e534ddb0"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-e534ddb0:**
  - Every acceptance criterion is met, except the part of FR-09 that F-01 records.
  - Every success criterion is met.
  - M1 to M10 are killed, and there is no regression.
  - The only introduced defect is F-01, an other low. It is recorded in the task register and does not hold the change open.
- **Planner actions:**
  - Record F-01 in `dev/task.md` as a deferred low, with the 2b2 points of row `7d400678`.
  - Close change-e534ddb0 with issue-e534ddb0, report-e534ddb0 and this audit.
- **Operator check:** none beyond the live check already recorded in change-e534ddb0 v1.2. If F-01 is remediated, check the first model list with a Keychain-backed provider and a locked Keychain.
- **Observations:** the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial verification audit of change-e534ddb0 |

---

Copyright (c) 2026 William Watson. MIT License.
