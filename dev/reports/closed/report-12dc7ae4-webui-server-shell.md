# Implementation Report: Web GUI Server Shell (prompt-12dc7ae4)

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

**Version 1.1 (resumed under prompt amendment 1).** The first session stopped under the first stop condition. FR-01 conflicted with `tests/engine/test_runtime_hygiene.py::test_core_imports_no_engine_or_webui_module` (change-3ea20c48 T1), which asserted exactly six modules in `ai/core/src/`; `paths.py` is a seventh. Amendment 1 (operator approval 2026-12-03) allowed one change to that test: `assert len(names) == 6` is replaced by an assertion that the six modules moved by change-3ea20c48 (`providers.py`, `mcp_client.py`, `manifest.py`, `stages.py`, `parser.py`, `scope.py`) are among the parsed files. The import-rule assertion is unchanged and so covers `paths.py`. The resumed session made only that change, re-ran the full suite and M11, updated this report and closed the prompt.

- FR-01 to FR-10 are implemented as specified, apart from the accepted deviations in §5.0.
- The full suite gives 962 passed and 4 skipped, with no failures. All 42 new test cases pass, and the existing engine-mcp tests pass unchanged.
- Mutations M1 to M11 each fail their named tests (M1 to M10 in v1.0; M11 re-run in v1.1).
- The manual smoke test and a headless Chromium check of the shell pass (v1.0).
- Both checkers report the same results on `dev/` as at the baseline.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Status | Contents |
|---|---|---|
| `ai/core/src/paths.py` | new (FR-01) | `state_dir_rel(config_path) -> str`, `state_dir(project_root) -> Path`; constants `DEFAULT_STATE_REL`, `CONFIG_REL`; imports `os`, `pathlib`, `yaml` only |
| `ai/engine/mcp/server.py` | modified (FR-01) | Adds `ai/core/src` (`../../core/src`) to `sys.path`; `_state_dir_from_config(config)` keeps name and signature and returns `paths.state_dir_rel(config)`; the now unused `import yaml` removed |
| `ai/webui/src/server.py` | new (FR-02, FR-03, FR-08 message) | `HOST`, `DEFAULT_PORT`, `PROJECT_ROOT` (three levels above the file, symlinks not resolved); `StartError`; `check_project(root)`, `read_port(root)`, `port_free(port)`, `choose_port(start, probe, attempts)`, `create_app(project_root, token, port, *, plugins_dir=None)`, `_serve(app, port)`, `main(argv=None, *, port_probe=None)` |
| `ai/webui/src/security.py` | new (FR-04) | `make_middleware(token, port)`, `add_security_headers(request, response)` (on_response_prepare), `tokens_equal()`, `error_response()` |
| `ai/webui/src/plugins.py` | new (FR-05) | `PluginError`, `Plugin` (with `static_file()`), `PluginContext` (`project_root`, `ai_dir`, `state_dir()`, `manifest()`, `write_lock`, `publish()`), `load_plugin()`, `load_plugins(folder)` |
| `ai/webui/src/events.py` | new (FR-06) | `EventHub` (`subscribe`, `unsubscribe`, `publish`, `close`, `snapshot`, `prime`, `poll_once`, `run`, `handle`), `Client`, `format_event()`, `install(app, hub)` (poller in `cleanup_ctx`, streams closed in `on_shutdown`) |
| `ai/webui/src/plugins/README.md` | new (FR-05) | What a plugin is, `plugin.yaml` fields, rules |
| `ai/webui/static/index.html`, `app.js`, `app.css` | new (FR-07) | Shell: title bar, sidebar, context panel, chat region, two layouts, divider, chat toggle, `light-dark()` theme, one `EventSource`, `render(api)` contract |
| `ai/webui/start` | new, mode 100755 (FR-08) | bash 3.2 start command; `AIGO_PYTHON`, else `webui.python` (awk), else `python3` |
| `ai/engine/config.template.yaml` | modified (FR-09) | Commented `webui:` block with one comment line naming design-7d400678 §9.2 |
| `ai/webui/requirements.txt` | modified (FR-09) | `aiohttp>=3.9,<4`, `pyyaml` |
| `tests/webui/conftest.py`, `tests/webui/webui_support.py` | new (FR-10) | Fixtures; helpers, `sys.path` for `ai/core/src` and `ai/webui/src`, server loaded as `webui_server` |
| `tests/webui/test_webui_security.py` | new (FR-10) | `test_t1_host_check`, `test_t2_token_exchange`, `test_t3_cookie_required`, `test_t4_post_token_and_origin`, `test_t5_options_refused_and_headers` |
| `tests/webui/test_webui_server.py` | new (FR-10) | `test_t6_host_constant`, `test_t6_port_selection_skips_taken_ports`, `test_t6_port_selection_gives_up_after_twenty`, `test_t6_no_browser`, `test_t7_api_shell`, `test_t7_index_carries_token`, `test_t8_not_a_downstream_project`, `test_t8_no_governance_model`, `test_t8_invalid_port[80, 'x', 70000]`, `test_t8_missing_config_means_defaults`, `test_t14_static_shell_files`, `test_t15_start_syntax_and_mode`, `test_t15_start_uses_aigo_python`, `test_t15_start_uses_webui_python`, `test_fr08_aiohttp_missing_message` |
| `tests/webui/test_webui_plugins.py` | new (FR-10) | `test_t9_valid_plugin_routes_only_under_its_prefix`, `test_t9_plugin_context`, `test_t9_invalid_plugins[id-differs, bad-id, no-screen, no-register, duplicate]`, `test_t9_invalid_plugin_stops_start`, `test_t10_plugin_static_files` |
| `tests/webui/test_webui_events.py` | new (FR-10) | `test_t11_state_events`, `test_t11_missing_areas_are_skipped`, `test_t12_publish_reaches_open_client`, `test_t12_closed_and_full_clients_dropped` |
| `tests/core/conftest.py`, `tests/core/test_paths.py` | new (FR-10) | `test_t13_state_dir_rel[no-file, set, empty, list, unparsable]`, `test_t13_state_dir`, `test_t16_paths_imports_no_other_component` |
| `dev/reports/report-12dc7ae4-webui-server-shell.md` | new | This report |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

Environment: Linux container, Python 3.13.18, aiohttp 3.14.5.

| Run | Command | Result |
|---|---|---|
| Baseline (`c120ac0`) | `python3 -m pytest tests/engine tests/webui -q` | 920 passed, 4 skipped |
| Final v1.0 | `python3 -m pytest tests/engine tests/webui tests/core -q` | 961 passed, 4 skipped, 1 failed: `tests/engine/test_runtime_hygiene.py::test_core_imports_no_engine_or_webui_module` (`assert 7 == 6`; §1.0) |
| Resume baseline v1.1 (`924a780`) | same | 961 passed, 4 skipped, 1 failed (the same test) |
| Final v1.1 (amendment 1) | same | **962 passed, 4 skipped, 0 failed** |
| New cases | the five new test modules | 42 collected, 42 passed |
| engine-mcp | `tests/engine/test_engine_mcp.py` | 25 passed, unchanged (v1.0 and v1.1) |
| Start command | `bash -n ai/webui/start` | ok (v1.0 and v1.1) |

**Mutations** (not committed). Each was applied to a temporary copy, and the full offline suite was run. In v1.0 every run also showed the conflict failure of §1.0, which is not counted below. In v1.1, M11 was re-run on a temporary worktree of the amended branch: 1 failed (`test_t13_state_dir_rel[list]`), 961 passed, 4 skipped, so the mutation fails only its named test.

| Mutation | Result | First failing test |
|---|---|---|
| M1 Host check removed | fails | `test_webui_security.py::test_t1_host_check` |
| M2 SameSite removed from the cookie | fails | `test_webui_security.py::test_t2_token_exchange` |
| M3 cookie check skipped for `/static/` | fails | `test_webui_security.py::test_t3_cookie_required` |
| M4 X-AIGO-Token check removed | fails | `test_webui_security.py::test_t4_post_token_and_origin` |
| M5 Origin check accepts a missing Origin | fails | `test_webui_security.py::test_t4_post_token_and_origin` |
| M6 CSP header removed | fails (T1 to T5) | `test_webui_security.py::test_t1_host_check` |
| M7 `HOST = '0.0.0.0'` | fails (T6, T7) | `test_webui_server.py::test_t6_host_constant` |
| M8 plugin id pattern check removed | fails | `test_webui_plugins.py::test_t9_invalid_plugins[bad-id-id]` |
| M9 plugin static allows any file type | fails | `test_webui_plugins.py::test_t10_plugin_static_files` |
| M10 state folder not watched | fails | `test_webui_events.py::test_t11_state_events` |
| M11 `state_dir_rel` returns the raw non-string value | fails (v1.0, v1.1) | `tests/core/test_paths.py::test_t13_state_dir_rel[list]` |

**Manual smoke test.** It ran in a temporary downstream project: `ai/workspace/`, and the repository's `ai/governance/`, `ai/webui/`, `ai/core/` and `ai/engine/` linked in (`ai/engine/` see §5.0), with `webui.port: 8740`.

- `ai/webui/start --no-browser` printed `AI-G&O web GUI: http://127.0.0.1:8740/?t=<token>` and `Stop with Ctrl-C`.
- `curl` on the printed address returned `302`, `Location: /` and `Set-Cookie: aigo_token=<token>; HttpOnly; Path=/; SameSite=Strict`, with the CSP header.
- `/api/shell` with the cookie and Host header returned `200`: `{"project": "smoke", "model": {"name": "software-engineering", "version": "12.15"}, "address": "http://127.0.0.1:8740/", "screens": []}`. Without the cookie it returned `401`.
- A second instance chose port 8741.
- An open `/api/events` stream received `event: state` / `data: {"areas": ["workspace"]}` after a file was written to `ai/workspace/`.
- SIGINT ended the server with exit status 0 within 0.1 s, even with that stream open.

**Headless browser check** (Chromium through Playwright; not committed). The `webui/` folder was copied, and a temporary plugin `demo` was added that renders a paragraph and registers `on('state')`.

- The page loaded with the cookie.
- The title bar showed `AI-G&O · software-engineering 12.15 · project smoke`, the address and the layout switch. The sidebar listed `Demo`, and its screen rendered.
- The default over/under split measured 286 px over 428 px (40 % / 60 %).
- A file written to `ai/workspace/` reached the screen's `state` callback.
- Side by side put the chat panel at 350 px to the right. Hiding the chat left a 40 px strip with the button `Chat ‹`.
- After a reload, the layout and the hidden chat were restored.
- The dark scheme gave the dark background.
- No console message appeared, so there was no CSP violation.
- Dragging the divider was not exercised; see §6.0.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline (`c120ac0`) | After the change |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same four: three `metadata.schema_type is missing` in `dev/design/`, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

v1.1: both checkers re-run on `dev/` at `924a780` and after the amendment 1 change give the same results.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from this prompt

Deviations 2 to 6 were accepted by the operator on 2026-12-03 (prompt amendment 1).

1. **Stop condition (conflict), resolved.** In v1.0, FR-01 conflicted with `tests/engine/test_runtime_hygiene.py:384` (`assert len(names) == 6`), outside `deliverable.files`, and the session stopped. Amendment 1 added that test to the scope for one change, made in v1.1. The suite now has no failures and the prompt is closed.
2. **Request token and Origin for all unsafe methods.** FR-04 (4) names POST. The check is applied to every method other than GET and HEAD, and OPTIONS is refused by (5). A plugin route registered for PUT, PATCH or DELETE therefore cannot bypass the check. All POST behaviour is as specified.
3. **Test hooks.** `create_app` has an extra keyword-only parameter `plugins_dir`, needed for fixture plugins (FR-05 asks only for `load_plugins(folder)`). `main` has `port_probe`. The tests patch the module attributes `PROJECT_ROOT`, `PLUGINS_DIR`, `_serve` and `webbrowser.open`.
4. **Configuration errors beyond `webui.port`.** Unreadable YAML, a non-mapping file and a non-mapping `webui:` also stop the start with exit 1, using the same prefix `configuration error (ai/config.yaml): …`. FR-02 specifies only the `webui.port` message.
5. **Smoke project includes `ai/engine/`.** The validation step lists `ai/governance/`, `ai/webui/` and `ai/core/`. `manifest.py` resolves the manifest's recipes in `ai/engine/recipes/` beside `ai/core/`, so the governance model check failed without `ai/engine/` (`run_types.loop.worker: recipe 'loop-work.yaml' not found`). A real downstream project has `ai/engine/`.
6. **Error bodies.** Following design §5.1, `/api/` errors are JSON `{error}`. Errors for other paths are short text, as FR-04 (3) states for `/`. An unhandled exception in a handler gives a 500 through the same function.
7. **Merge of `main` into the session branch (v1.1).** The resume instruction merged `origin/main` into the branch (`924a780`), which brought the amendment 1 edits of `dev/change/change-12dc7ae4-webui-server-shell.md` and of this prompt. `git diff c120ac0..HEAD` therefore also shows those two `dev/` files; this session did not edit them.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

**Conflict, for the planner (stop condition):**

- `tests/engine/test_runtime_hygiene.py:384` asserts six modules in `ai/core/src/`, but `paths.py` (FR-01) is a seventh. There are two resolutions. (a) Amend the prompt so the session may change that assertion to `7`, or to a check that does not count modules. The rest of the test already checks the import rule for every module in `ai/core/src/`. (b) Drop FR-01. FR-05 `ctx.state_dir()` and the FR-06 `engine` area would then need another source for the state folder. Recommendation: (a).

**Pre-existing points noticed in passing (not fixed):**

- `ai/engine/mcp/server.py:41` `_STATE_REL` is now unused in that file; it was kept so that only `_state_dir_from_config` changes.
- `manifest.py` computes `AI_DIR` from its own location. A project therefore needs `ai/engine/recipes/` beside `ai/core/` to pass the GUI's governance model check (§5.0 item 5).
- Overwatch keeps its own copy of the state folder rule (`resolve_paths`); design §13.0 names it as a user of `paths.py`. It was not changed, per the constraints.
- The four linter warnings on `dev/` exist at the baseline.

**Open points:**

- The `engine` area of the poller is computed at start. A change of `loop.state_dir` in `ai/config.yaml` raises a `config` event, but the new state folder is watched only after a restart.
- Plugin ids `shell` and `events` are not reserved. Such a plugin's sub-application would sit at `/api/shell/…` or `/api/events/…`, beside the core routes, which are registered first. A reserved-id rule may be wanted when core plugins arrive.
- The screen's `render(api)` receives the shared context panel element, and the shell clears it on each screen change. A screen cannot unregister its `on()` callbacks; the shell discards them when another screen is selected.

**What the operator should check in the browser (downstream project):**

- Opening `ai/webui/start` shows the shell with the model, version, project and address.
- Over/under is the default, with the chat region at about 60 %.
- Dragging the divider resizes the chat region within 15 % to 85 %, and the position survives a reload.
- The layout switch toggles side by side, and both layouts survive a reload.
- The chat toggle hides and shows the chat region in both layouts (labels `Hide ▾` / `Chat ▴` and `Hide ›` / `Chat ‹`).
- The theme follows the system light and dark setting.
- With no plugins the context panel says `No screens installed.`.
- Safari, Chrome and Firefox show no console errors, in particular no CSP violations.
- After a server restart, the old tab shows the error message, and the new address works.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

| Item | Value |
|---|---|
| Session branch | `claude/adoring-cannon-9xd8wf` |
| Starting commit | `c120ac0adc467b9853ffc1cfd8c83ad0057e1fc2` (`c120ac0`; `main` at `7ca7d7d` plus the triple 12dc7ae4) |
| `4cf98a5` | feat(core): paths.py state folder rule; engine-mcp delegates to it (FR-01) |
| `cc85215` | feat(webui): GUI server, security, plugin loader, SSE, shell and start command (FR-02 to FR-09) |
| `394ba8c` | test: web GUI server shell and paths.py (FR-10, T1 to T16) |
| `4718f53` | docs(dev): report-12dc7ae4 v1.0; stopped on FR-01 conflict |
| Resume (v1.1) branch head before edits | `924a780` (merge of `origin/main` at `cb1590e`, amendment 1) |
| `e961f0e` | test: core module check names the six moved modules (prompt-12dc7ae4 amendment 1) |
| This report v1.1 and prompt close | docs(dev) commit following `e961f0e` |

Not merged into `main`; no pull request.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: FR-01 to FR-10 implemented; stopped on the FR-01 conflict with test_runtime_hygiene.py (six-module count); prompt not closed |
| 1.1 | 2026-12-03 | Amendment 1: test_runtime_hygiene.py module check changed; full suite 962 passed, 4 skipped; M11 re-run; deviations 2 to 6 accepted; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
