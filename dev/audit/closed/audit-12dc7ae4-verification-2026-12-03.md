# Verification Audit — Web GUI Server Shell (change-12dc7ae4)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Security Middleware against Design §6.0 v1.2](#40-security-middleware-against-design-60-v12)
- [5.0 Mutations](#50-mutations)
- [6.0 Regressions and Commit Scope](#60-regressions-and-commit-scope)
- [7.0 Findings](#70-findings)
- [8.0 Observations](#80-observations)
- [9.0 T08 Record](#90-t08-record)
- [10.0 Closure Recommendation](#100-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-12dc7ae4 (issue-12dc7ae4; prompt-12dc7ae4 with amendment 1, closed; report-12dc7ae4 v1.1).
  - Session 1, branch `claude/adoring-cannon-9xd8wf`: starting commit `c120ac0`; `4cf98a5` (FR-01), `cc85215` (FR-02 to FR-09), `394ba8c` (FR-10), `4718f53` (report v1.0).
  - Session 2: `924a780` (merge of `origin/main` at `cb1590e`, amendment 1); `e961f0e` (amendment 1 test change); `9e8a640` (report v1.1, prompt move).
  - `main` reached `9e8a640` by fast-forward. The planner commit `b709313` that follows changes documents only. Line references below are to `9e8a640`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). `dev/README.md` puts `dev/` in place of `ai/workspace/`. This session did not implement the change. It treated the issue, change, prompt and report as claims, and it changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-10 are implemented. Each of T1 to T16 has a test, and all 42 new test cases pass.
  - The security middleware meets every measure of design §6.0 v1.2 (§4.0).
  - Mutations M1 to M11, re-run against the full offline suite, are all killed by their named tests.
  - Suite: baseline `c120ac0` 920 passed, 4 skipped; `9e8a640` 962 passed, 4 skipped. No regression. The engine-mcp tests are unchanged and pass.
  - Both checkers on `dev/` give identical output at `c120ac0`, `924a780`, `9e8a640` and `b709313`.
  - The implementation commits touch only `deliverable.files`, the amendment 1 test line, the report and the prompt move.
  - Findings: one low and one info. Both are on changed lines. Neither is security-relevant, and neither is an unmet test case or a regression.
    - F-01 (low): an unparsable `plugin.yaml` stops the start with a multi-line message instead of one line.
    - F-02 (info): the declared floor `aiohttp>=3.9` admits aiohttp 3.9.x with current yarl. That combination answers plugin routes and unrouted paths with 500.
- **Recommendation:** close change-12dc7ae4. The P02.11 change stop condition is met. Record F-01 in the task register as a deferred low, and record F-02 as an info item with its recommended action (§10.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read governance P02.10 and P02.11 and the four claim documents: issue-12dc7ae4, change-12dc7ae4 v1.2, prompt-12dc7ae4 (closed, with amendment 1) and report-12dc7ae4 v1.1. Also read design-7d400678 v1.2 §3.0 to §6.0, §9.2 and §11.0.
- Created detached worktrees in the session scratchpad at `c120ac0` (baseline), `924a780` (session 2 baseline) and `9e8a640` (implementation head).
- Installed dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` (Python 3.13.18, aiohttp 3.14.5, Linux, root).
- Ran the following at each worktree, and the checkers also at `b709313`:
  - `python3 -m pytest tests/engine tests/webui [tests/core] -q`
  - `python3 ai/engine/src/linter.py dev`
  - `python3 ai/engine/src/protocol_checker.py dev`
- Read `git diff c120ac0..9e8a640` line by line against FR-01 to FR-10, T1 to T16 and design §6.0 v1.2.
- Applied each of M1 to M11 to its own copy of the `9e8a640` worktree, as an exact text substitution asserted to match once, and ran the full offline suite (`tests/engine tests/webui tests/core`) on each copy.
- Ran targeted probes of changed lines only:
  - A live server in a temporary downstream project (`ai/workspace/`; `ai/governance/`, `ai/webui/`, `ai/core/`, `ai/engine/` linked; `webui.port: 8750`), queried with curl and raw sockets.
  - A headless Chromium check of the shell (Playwright, viewport 1200 × 760).
  - Plugin loader error messages.
  - The new test modules under Python 3.11.18, the stated minimum. These ran with aiohttp 3.14.5, 3.10.0, 3.10.11 and 3.9.5, the declared floor, each with yarl 1.25.1; 3.9.5 also ran with yarl 1.9.11.
- Listed each commit's files with `git show --name-status` and checked the ancestry of `main`.
- No exploratory mutation and no probe of code the change did not alter was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `paths.py`: `state_dir_rel(config_path)` with the exact semantics of `_state_dir_from_config`; `state_dir(project_root)`. engine-mcp delegates, keeps the name and signature, and adds `../../core/src` to `sys.path`; comment | `ai/core/src/paths.py:23-36`. The body of `state_dir_rel` is the former function body (`c120ac0:ai/engine/mcp/server.py:88-95`), with `Path(config_path)` and the constant `DEFAULT_STATE_REL`. `ai/engine/mcp/server.py:31-34` holds the comment, the insertion at `sys.path[1]` as in `orchestrator.py:63` and `import paths`. `:92-97` holds `_state_dir_from_config(config: Path) -> str`, returning `paths.state_dir_rel(config)`. `tests/engine/test_engine_mcp.py` is unchanged and passes (25) | Met |
| FR-02 | Root three levels above `server.py`; refuse with exit 1 and one line: no `ai/workspace/` (CON-03); no governance model (ManifestError text); `webui.port` 1024 to 65535 integer, default 8731; missing config means defaults | `ai/webui/src/server.py:38` (`SRC_DIR.parents[2]`). `check_project` `:86-93`. `read_port` `:96-117`: bool is excluded, and the message prefix is `configuration error (ai/config.yaml): webui.port: `. The further configuration errors are deviation 4, accepted. `main` `:251-253` prints one line and returns 1 | Met |
| FR-03 | `create_app(project_root, token, port)`; `HOST = '127.0.0.1'`; next free port, 20 attempts; printed lines; `--no-browser`; token `secrets.token_urlsafe(32)` in memory; routes; `/api/shell` shape; §5.1 errors | `server.py:62` `HOST`; `choose_port` `:133-140`; `create_app` `:155-225`, whose keyword-only `plugins_dir` is deviation 3, accepted; routes `:208-212`; `/api/shell` `:195-206`; `main` `:235-264`, with token `:249` and the printed lines `:255-257`. Smoke: `302`, then `/api/shell` `200` `{"project": "smoke", "model": {"name": "software-engineering", "version": "12.15"}, "address": "http://127.0.0.1:8750/", "screens": []}`; SIGINT gave exit 0 | Met |
| FR-04 | Security middleware, items (1) to (6) | §4.0 | Met |
| FR-05 | `plugins.py` loader and rules; sub-application at `/api/<id>/`; static `.js`/`.css` directly in the folder; `ctx` services; folder holds only `README.md`; `load_plugins(folder)` | `ai/webui/src/plugins.py:34` `ID_PATTERN`; `load_plugin` `:112-143`; `load_plugins` `:146-159`; `Plugin.static_file` `:52-59`; `PluginContext` `:62-81`. Sub-applications are mounted at `server.py:214-224`. `ai/webui/src/plugins/` holds only `README.md`. The listed rules hold. The one-line rule fails for an unparsable `plugin.yaml`: F-01 | Met, except F-01 |
| FR-06 | `/api/events` SSE; one-second poll of mtime and size over five areas; one sorted `state` event per poll; `publish`; keep-alive 15 s; bounded queue 100; drop full or closed clients; poller stops with the app | `ai/webui/src/events.py:23-25` constants; `_scan_area` `:47-67`; `poll_once` `:128-134` (runs in `to_thread`); `publish` `:99-109`; `handle` `:144-167` (keep-alive `:159`); `install` `:170-185` (`cleanup_ctx`, `on_shutdown`). Areas at `server.py:163-169`, with `engine` from `paths.state_dir(root)`. Smoke: a write to `ai/workspace/` gave `event: state` / `data: {"areas": ["workspace"]}` | Met |
| FR-07 | Shell `index.html`, `app.js`, `app.css`; title bar; sidebar and `render(api)`; `No screens installed.`; two layouts, divider, chat toggle; `localStorage` in try/catch; `light-dark()`; one EventSource; no inline script or style | Source as listed in report §2.0. Headless Chromium at `9e8a640` showed the following: header `AI-G&O · software-engineering 12.15 · project smoke`, then the address and the layout switch furthest right. The context panel read `No screens installed.`. The default split measured 286 px over 428 px (60 % chat). Dragging the divider up 100 px gave a chat height of 527 px. Side by side put the chat at x 850, 350 px wide. Hiding the chat gave 40 px and `Chat ‹`. Layout, hidden state and split survived a reload. There were no console messages and no CSP violation. The `render(api)` path with a plugin was not re-run; report §3.0 records it | Met |
| FR-08 | `ai/webui/start`: bash 3.2, executable; resolves its location; `AIGO_PYTHON`, else awk `webui.python` with quotes removed and `~/` expanded, else `python3`; `exec`; aiohttp message | `ai/webui/start:1-39`, git mode `100755`; `bash -n` ok. Missing-aiohttp message at `server.py:47-50` and `:237-240`. T15 and `test_fr08_aiohttp_missing_message` pass | Met |
| FR-09 | Commented `webui:` block with a §9.2 comment line; `requirements.txt` `aiohttp>=3.9,<4` and `pyyaml` | `ai/engine/config.template.yaml:130-133`; `ai/webui/requirements.txt:1-2`, matching the prompt verbatim. See F-02 on the floor | Met |
| FR-10 | Tests T1 to T16; docstrings name change-12dc7ae4 | §3.2. Every new test module and helper module has a docstring naming change-12dc7ae4. Test functions have no docstrings of their own | Met |

### 3.2 Test Cases

| Test | Scenario (abridged) | Test (file:line) | Result |
|---|---|---|---|
| T1 | Host: foreign, other port, missing → 403; `127.0.0.1:<port>`, `localhost:<port>` → 200 | `tests/webui/test_webui_security.py:22` | Met |
| T2 | `/?t=<token>` → 302, cookie `HttpOnly`, `SameSite=Strict`, `Path=/`; wrong → 401 without cookie | `test_webui_security.py:41`; also asserts no Max-Age or Expires | Met |
| T3 | `/`, `/static/app.js`, `/api/shell` without cookie and with another token → 401; right cookie → 200 | `test_webui_security.py:60`; also JSON for `/api/` | Met |
| T4 | POST to a fixture plugin route: no token, wrong token, foreign Origin, no Origin → 403; valid → 200 | `test_webui_security.py:82` | Met |
| T5 | No `Access-Control-*`; OPTIONS 405; CSP and nosniff on every response | `test_webui_security.py:102`; `_assert_common` is applied in T1 to T5 | Met |
| T6 | `HOST`; probe with 8731 and 8732 taken → 8733; `--no-browser` | `tests/webui/test_webui_server.py:41`, `:45`, `:50`, `:55` | Met |
| T7 | `/api/shell` on a fixture project with plugins of order 20 and 10 | `test_webui_server.py:69`, `:87` | Met |
| T8 | No `ai/workspace/`; no governance model; port 80, `'x'`, 70000 | `test_webui_server.py:106`, `:111`, `:117`, `:122` | Met |
| T9 | Valid plugin with routes under `/api/<id>/` only; five invalid cases name folder and field | `tests/webui/test_webui_plugins.py:17`, `:34`, `:63`, `:83` | Met |
| T10 | `screen.js` 200 JavaScript; `plugin.yaml`, `routes.py`, `..`, `sub/x.js` → 404 | `test_webui_plugins.py:94`; encoded `..` forms are included | Met |
| T11 | `state` events `['workspace']`, `['config']`, `['engine']` within 3 s | `tests/webui/test_webui_events.py:36`, `:62` | Met |
| T12 | `publish` with an open and a closed client; full queue | `test_webui_events.py:70`, `:81` | Met |
| T13 | `state_dir_rel` five cases; `state_dir` for `ai/runtime`; engine-mcp tests unchanged | `tests/core/test_paths.py:25`, `:32`; `test_engine_mcp.py` has no diff and passes | Met |
| T14 | Static checks of `index.html`, `app.js`, `app.css` | `test_webui_server.py:130` | Met |
| T15 | `bash -n`; executable; `AIGO_PYTHON` from another directory; `webui.python` `~/x/python` with `HOME` redirected | `test_webui_server.py:153`, `:158`, `:169` | Met |
| T16 | `paths.py` imports no module of `ai/engine/` or `ai/webui/` | `tests/core/test_paths.py:40`; the import rule of change-3ea20c48 T1 also covers `paths.py` after amendment 1 | Met |

### 3.3 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 to FR-10 implemented; all new tests present and passing | §3.1, §3.2: 42 collected, 42 passed (Python 3.13 and 3.11) | Met |
| M1 to M11 fail their named tests | §5.0 | Met |
| Full suite: no failures beyond the baseline; engine-mcp tests unchanged and passing | §6.1 | Met |
| Both checkers on `dev/` unchanged; `bash -n` passes | §6.1; T15 | Met |
| Manual smoke recorded | Report §3.0. It was reproduced here (§3.1 FR-03, FR-06) | Met |
| `git diff <start>..HEAD` touches only `deliverable.files` and the prompt move | §6.2 | Met |
| Pushed to the session branch, not merged by the session; report §7.0 lists branch, starting commit, hashes | Report §7.0 lists `claude/adoring-cannon-9xd8wf`, `c120ac0`, `924a780` and five commit hashes; `9e8a640` is given by reference. `main` contains `9e8a640` by fast-forward (`b709313` has the single parent `9e8a640`) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Security Middleware against Design §6.0 v1.2

Source: `ai/webui/src/security.py`. `make_middleware` is at `:52-96`, and `add_security_headers` at `:99-106` is registered as `on_response_prepare` at `server.py:171`.

| Design measure | Implementation | Verified by | Result |
|---|---|---|---|
| Bind `127.0.0.1` only (CON-04) | `server.py:62`, `:232` | T6; M7; smoke | Met |
| Host check: `127.0.0.1:<port>` or `localhost:<port>`, else 403 | `:55`, `:59-61`: exact tuple membership; a missing Host gives `""` and 403 | T1; M1; smoke (`Host: evil.example:8750` → 403) | Met |
| Session token: 32 random bytes, in memory, exchanged for an `HttpOnly`, `SameSite=Strict` cookie, redirect to `/` | Token from `secrets.token_urlsafe(32)` (`server.py:249`), held only in the closure. Exchange at `:68-73` compares in constant time (`hmac.compare_digest`, `:38-42`). The cookie has no Max-Age. A wrong token gives 401 without a cookie | T2; M2; smoke `Set-Cookie: aigo_token=…; HttpOnly; Path=/; SameSite=Strict` | Met |
| v1.2: cookie required for every page, static file and GET endpoint, else 401 | `:76-77`; it runs before any handler, so plugin sub-applications and unrouted paths are covered | T3; M3 | Met |
| Request token: every POST carries `X-AIGO-Token` | `:80-82`, applied to every method other than GET and HEAD (deviation 2, accepted) | T4; M4 | Met |
| Origin check; v1.2: a POST without Origin is refused | `:83-84`: `Origin` must equal `"http://" + host`, and absence fails. Smoke: `Origin: null` → 403 | T4; M5 | Met |
| No CORS: no `Access-Control-*` header | `:64-65` OPTIONS → 405; `:101-103` strips any such header in `on_response_prepare`. aiohttp dispatches this signal for every application in the match chain, so sub-application responses are included | T5; T4 (plugin route) | Met |
| v1.2: `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'` and `nosniff` on responses | `:105-106` | T1 to T5; M6; smoke (302 and 405 responses carry it) | Met |
| Restart invalidates the token | A new token is generated per `main()`. Nothing persists it, so an old cookie fails `:76` | Code reading; T3 (another token → 401) | Met |
| Front end: no inline script or style | `index.html` has none, and `app.js` uses CSSOM `style.setProperty` only, which CSP does not restrict | T14; Chromium check with no CSP report | Met |

Order of checks: Host, OPTIONS, token exchange, cookie, then unsafe-method token and Origin. A request therefore cannot reach the cookie exchange or a handler with a foreign Host. OPTIONS is refused before the cookie check, which agrees with FR-04 (5) ("OPTIONS gets 405").

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own copy of the `9e8a640` worktree. The full offline suite was then run with `python3 -m pytest tests/engine tests/webui tests/core -q`. Unmutated: 962 passed, 4 skipped.

| ID | Mutation (as applied) | Named test | Result | Failing tests |
|---|---|---|---|---|
| M1 | `if host not in allowed_hosts:` → `if False:` | T1 | Killed (1 failed) | `test_webui_security.py::test_t1_host_check` |
| M2 | `samesite="Strict"` removed from `set_cookie` | T2 | Killed (1 failed) | `test_t2_token_exchange` |
| M3 | Cookie check skipped when `request.path.startswith("/static/")` | T3 | Killed (1 failed) | `test_t3_cookie_required` |
| M4 | `X-AIGO-Token` check → `if False:` | T4 | Killed (1 failed) | `test_t4_post_token_and_origin` |
| M5 | `request.headers.get("Origin", "http://" + host)`, so a missing Origin passes | T4 | Killed (1 failed) | `test_t4_post_token_and_origin` |
| M6 | `Content-Security-Policy` line removed | T5 | Killed (5 failed) | `test_t1_host_check` first; T1 to T5 |
| M7 | `HOST = "0.0.0.0"` | T6 | Killed (3 failed) | `test_webui_server.py::test_t6_host_constant` first; `test_t6_no_browser`, `test_t7_api_shell` |
| M8 | `ID_PATTERN.match` removed from the id check | T9 | Killed (2 failed) | `test_webui_plugins.py::test_t9_invalid_plugins[bad-id-id]`, `test_t9_invalid_plugin_stops_start` |
| M9 | Suffix check removed from `Plugin.static_file` | T10 | Killed (1 failed) | `test_t10_plugin_static_files` |
| M10 | `"engine"` area removed from the hub | T11 | Killed (1 failed) | `test_webui_events.py::test_t11_state_events` (TimeoutError) |
| M11 | `state_dir_rel` returns a non-string `value` unchanged | T13 | Killed (1 failed) | `tests/core/test_paths.py::test_t13_state_dir_rel[list]` |

- All 11 named mutations are killed by their named tests, and every first failing test agrees with report-12dc7ae4 §3.0.
- The counts for M7 and M8 also agree with the report's notes "(T6, T7)" and `[bad-id-id]`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Regressions and Commit Scope

### 6.1 Regressions

| Check | Baseline `c120ac0` | Session 2 baseline `924a780` | `9e8a640` | `b709313` |
|---|---|---|---|---|
| Suite (`tests/engine tests/webui`, plus `tests/core` where present) | 920 passed, 4 skipped | 961 passed, 4 skipped, 1 failed (`test_core_imports_no_engine_or_webui_module`, the recorded conflict) | 962 passed, 4 skipped | — (documents only) |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | identical output | identical output | identical output |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings |

- 920 + 42 = 962. No pre-existing test fails at `9e8a640`. The 4 skips occur at every commit.
- `tests/engine/test_engine_mcp.py` has no diff and passes (25).
- The amendment 1 change to `tests/engine/test_runtime_hygiene.py:384` is the one permitted line. The import-rule assertion at `:385` is unchanged and covers `paths.py`.
- `ai/engine/mcp/server.py` no longer imports `yaml` directly, and no remaining code in it uses `yaml`.
- On Python 3.11.18 with aiohttp 3.14.5, the 42 new cases pass.

### 6.2 Commit Scope

| Commit | Files |
|---|---|
| `4cf98a5` | `ai/core/src/paths.py` (added), `ai/engine/mcp/server.py` |
| `cc85215` | `ai/engine/config.template.yaml`, `ai/webui/requirements.txt`; added: `ai/webui/src/events.py`, `plugins.py`, `plugins/README.md`, `security.py`, `server.py`, `ai/webui/start`, `ai/webui/static/app.css`, `app.js`, `index.html` |
| `394ba8c` | added: `tests/core/conftest.py`, `tests/core/test_paths.py`, `tests/webui/conftest.py`, `test_webui_events.py`, `test_webui_plugins.py`, `test_webui_security.py`, `test_webui_server.py`, `webui_support.py` |
| `4718f53` | `dev/reports/report-12dc7ae4-webui-server-shell.md` (added) |
| `924a780` | merge; brings the planner's amendment 1 edits to `dev/change/change-12dc7ae4-…` and `dev/prompt/prompt-12dc7ae4-…` |
| `e961f0e` | `tests/engine/test_runtime_hygiene.py` (one line) |
| `9e8a640` | report updated; prompt renamed to `dev/prompt/closed/` (R100) |

- `git diff --stat c120ac0..9e8a640` lists 25 paths. Of these, 22 are implementation paths, all in `deliverable.files` or amendment 1. The other three are the report, the prompt (moved, and carrying the planner's amendment 1 edit) and the change document (amendment 1 edit); report §5.0 item 7 records the two planner edits.
- Commit types follow `deliverable.format_requirements`. `ai/webui/start` is committed with mode `100755`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Findings

### 7.1 Critical

None.

### 7.2 High

None.

### 7.3 Medium

None.

### 7.4 Low

- **F-01 — multi-line start refusal for an unparsable `plugin.yaml`** (`ai/webui/src/plugins.py:117`).
  - FR-05 requires that an invalid plugin stop the start "with exit 1 and one line naming the folder and the field". `load_plugin` embeds the full `yaml.YAMLError` text, which PyYAML renders over several lines with a source excerpt and caret.
  - Reproduced through `ai/webui/start --no-browser` with `plugin.yaml` holding `id: [unclosed`. The process exits 1, as required, but stderr has 8 lines:

    ```text
    plugin …/demo: plugin.yaml: cannot be read: while parsing a flow sequence
      in "<unicode string>", line 1, column 5: …
    ```

  - `read_port` (`server.py:105`) already keeps only the first line of a YAML error, so the convention exists in the same change.
  - This case is not among T9's listed cases, all of which are met. It is therefore classed as a defect introduced on changed lines rather than an unmet test case.
  - It is not security-relevant: the start is still refused.
  - Remediation: use the first line of the error text, as `read_port` does, and add an unparsable-YAML case to `test_t9_invalid_plugins`.

### 7.5 Info

- **F-02 — the declared aiohttp floor admits a failing combination** (`ai/webui/requirements.txt:1`, `aiohttp>=3.9,<4`, as FR-09 specifies).
  - With aiohttp 3.9.5 and current yarl 1.25.1 on Python 3.11, 4 of the 42 new cases fail: `test_t4_post_token_and_origin`, `test_t5_options_refused_and_headers`, `test_t9_valid_plugin_routes_only_under_its_prefix` and `test_t10_plugin_static_files`.
  - In each failure, plugin sub-application routes and unrouted paths answer 500 (`ValueError: Host '127.0.0.1:8731' cannot contain ':'`, raised inside aiohttp). The 500 response also lacks the CSP header.
  - The same tests pass with aiohttp 3.9.5 and yarl 1.9.11, and with aiohttp 3.10.0, 3.10.11 and 3.14.5 with yarl 1.25.1.
  - The failure fails closed, so no request is served without the checks, and no core plugin has routes in 1b. It becomes reachable when a 1c plugin adds routes in an interpreter that already holds aiohttp 3.9.x, because pip leaves a satisfied requirement in place.
  - Recommended action for the planner: raise the floor to `aiohttp>=3.10,<4` in work item 1c, or state the supported yarl range.

Considered and not a finding:

- The `aiohttp` HTTP parser answers a malformed request line with `400 text/plain` and no CSP header. That response is produced before the application and carries no application data; FR-04 (6) concerns application responses.
- `_STATE_REL` in `ai/engine/mcp/server.py:41` is unused after FR-01. It is a dead constant that report §6.0 records, not a behavioural defect.
- The poller (`events.py:136-141`) has no exception guard. `_scan_area` handles vanished files, and `os.walk` ignores errors. A failure would need an unreadable path inside the project's own `ai/` folder, which is outside the stated cases.
- The middleware applies the token and Origin checks to every non-GET/HEAD method; deviation 2 was accepted by the operator.
- The keep-alive comment is sent after 15 s without an event rather than on a fixed 15 s clock. The stream is never idle for longer than 15 s, which is the purpose.
- Test functions carry no docstrings of their own. Each test module docstring names change-12dc7ae4 and the test ids, which meets FR-10 as worded.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report-12dc7ae4 v1.1 §6.0 still presents the six-module conflict under "Conflict, for the planner (stop condition)". Amendment 1 resolved it, as §1.0 and §5.0 item 1 of the same report state.
- **O-02:** report §6.0's open points were confirmed and are not repeated as findings. They are the `engine` area resolved at start, the unreserved plugin ids `shell` and `events`, and `on()` callbacks that cannot be unregistered. Change-12dc7ae4 v1.2 carries the first two to work item 1c.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 T08 Record

```yaml
audit_info:
  id: "audit-12dc7ae4"
  title: "Verification audit — change-12dc7ae4 web GUI server shell"
  date: "2026-12-03"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/core/src/paths.py, ai/engine/mcp/server.py, ai/webui/src/ (server.py, security.py, plugins.py, events.py, plugins/README.md), ai/webui/static/ (index.html, app.js, app.css), ai/webui/start, ai/engine/config.template.yaml, ai/webui/requirements.txt; tests/webui/ (new modules), tests/core/, tests/engine/test_runtime_hygiene.py (amendment 1). Baseline c120ac0; commits 4cf98a5, cc85215, 394ba8c, 4718f53, 924a780 (merge), e961f0e, 9e8a640; main fast-forward to 9e8a640"
  criteria:
    - "prompt-12dc7ae4 (amendment 1) FR-01 to FR-10, test cases T1 to T16 and success criteria"
    - "security middleware against design-7d400678 §6.0 v1.2"
    - "mutations M1 to M11 against the full offline suite"
    - "regressions: full suite at c120ac0, 924a780 and 9e8a640; linter.py dev and protocol_checker.py dev at c120ac0, 924a780, 9e8a640 and b709313; engine-mcp tests unchanged"
    - "commit scope against deliverable.files, amendment 1 and the prompt move"
    - "defects introduced on lines changed by c120ac0..9e8a640"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Planner document updates in b709313, not part of the implementation"
    - "Operator browser check in Safari (recorded in change-12dc7ae4 v1.2); here headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/plugins.py:117"
      description: "F-01: an unparsable plugin.yaml stops the start with exit 1 but an 8-line message (full YAMLError text); FR-05 requires one line naming the folder and the field. Not security-relevant; T9's listed cases are met. Remediation: first line only, as read_port (server.py:105); add the case to test_t9_invalid_plugins"
      issue_ref: ""
  info:
    - location: "ai/webui/requirements.txt:1"
      description: "F-02: aiohttp>=3.9 admits aiohttp 3.9.x with yarl >= 1.10, under which plugin sub-application routes and unrouted paths answer 500 (4 of 42 new cases fail with 3.9.5 + yarl 1.25.1; pass with 3.9.5 + yarl 1.9.11 and with 3.10.0, 3.10.11, 3.14.5). Fails closed; no 1b plugin has routes. Action: raise the floor to aiohttp>=3.10 in work item 1c or state the yarl range"

observations:
  - "O-01: report-12dc7ae4 v1.1 §6.0 still lists the resolved six-module conflict as a stop-condition point for the planner"
  - "O-02: report §6.0 open points (engine area resolved at start; ids shell and events not reserved; on() callbacks not unregistrable) confirmed; first two carried to 1c by change-12dc7ae4 v1.2"

metrics:
  items_audited: 44
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Close change-12dc7ae4 with issue-12dc7ae4 and report-12dc7ae4 (P02.11 change stop condition met)"
  - "Record F-01 in dev/task.md as a deferred low (P02.11 other low); remediate when plugins.py next changes, for example in work item 1c"
  - "Record F-02 in dev/task.md as an info item with its action (raise the aiohttp floor), for work item 1c"

traceability:
  design_refs:
    - "design-7d400678 v1.2 §3.2, §5.1, §5.3, §6.0, §9.2, §11.0, §13.0"
  issue_refs:
    - "issue-12dc7ae4"
  related_audits:
    - { audit_ref: "audit-3ea20c48", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5): c120ac0 920 passed, 4 skipped; 924a780 961 passed, 4 skipped, 1 failed (recorded conflict); 9e8a640 962 passed, 4 skipped. New cases 42/42 also on Python 3.11.18. linter.py dev 0 errors, 4 warnings, output identical at c120ac0, 924a780, 9e8a640, b709313; protocol_checker.py dev 0 errors, 0 warnings throughout. M1 to M11 all killed by their named tests. Items audited: 10 FR, 16 test cases, 11 mutations, 7 success criteria."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial verification audit"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Closure Recommendation

- P02.11 change stop condition:
  - No acceptance criterion is unmet (§3.0, §4.0).
  - There is no regression (§6.1).
  - No introduced defect is of medium severity or higher (§7.0).
  - **change-12dc7ae4 may close.**
- F-01 (low, not security-relevant): record it in `dev/task.md` as deferred, and remediate it when `ai/webui/src/plugins.py` next changes (P02.11 "other low"). It is a one-line fix with one test case.
  - If the planner reads F-01 as an unmet FR-05 criterion instead, the change stays open for the single remediation round that P02.11 allows.
- F-02 (info): record it in `dev/task.md`, because an action is recommended. Raise the aiohttp floor before a plugin with routes ships (work item 1c).
- The observations in §8.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial verification audit of change-12dc7ae4 |

---

Copyright (c) 2026 William Watson. MIT License.
