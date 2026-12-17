# Web GUI Model Tab Roles: Implementation Report

Created: 2026 December 16

**Prompt:** `prompt-b5ecda1f` (iteration 1)
**Change:** `change-b5ecda1f`; issue `issue-b5ecda1f`
**Outcome:** complete. FR-01 to FR-09 are met, G1 to G12 pass, M1 to M7 each fail their tests, all seven smoke steps pass, and the prompt is closed.

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session branch and commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

- **FR-09:** design-7d400678 edits (a) to (e) are applied exactly to v1.15, in a separate first commit.
- **FR-01:** the new module `ai/webui/src/services/config_writer.py` provides the pure functions `edit_role`, `edit_planner`, `edit_window` and `edit_text`, with the line model of the prompt.
  - It edits the one-line flow form and the block form, and replaces, inserts or removes `model_context_windows` entries with quoted or unquoted keys.
  - It appends an absent `roles:`, `webui:` or `context:` block, and inserts an absent `planner:` or `model_context_windows:` as the first child of its parent.
  - It refuses multi-line flow mappings, anchors, aliases and merge keys, a parent written as `null` or `{}`, tabs in indentation and duplicate keys. Each refusal is a `ConfigWriteError(message, key, status, field)` whose message starts with the key.
  - Values are written with `json.dumps`. Line endings and the final newline state are kept.
- **FR-02:** `apply(project_root, change, check=None)` works under `writer.LOCK`:
  - It reads the bytes and parses them with `binding.parse_config`, which holds `read_config`'s rules.
  - It builds the intended configuration as a deep copy with exactly the change applied. For a legacy project, that is both roles resolved through `binding.engine_roles` with the changed role replaced.
  - It checks the role provider against `binding.providers_config`, computes and parses the new text, and requires equality with the intended configuration.
  - It runs `check` and re-reads the file to detect a concurrent edit, then writes with `atomic.write_atomic`.
- **FR-03 to FR-05:** `ChatService.roles()`, `set_role(role, key)`, `set_planner_default(key)` and `set_context_window(key, window)` serve the routes `GET`/`POST /api/chat/roles`, `POST /api/chat/planner-default` and `POST /api/chat/context-window`.
  - The engine-running check runs before the write and again under the writer lock.
  - The writes call `providers.invalidate()` and clear the window cache, as specified.
  - `model_info` adds `window_entry`, the configured fallback, which the Model tab needs (FR-06).
- **FR-06:** the Model tab has three sections: Planner (this session), Worker (engine) and Reviewer (engine).
  - Each section shows the model's details, oMLX load controls, a context-window field with Save and Clear, a provider line with Refresh, and its own error line.
  - Worker and Reviewer have a picker grouped by provider and a Save button. Save is disabled while an engine run is in progress, with the note shown, and a legacy project gets the legacy note.
  - The new actions run through `runBusy`. A state event of area `config` re-renders an open Model tab through `configChanged`.
- **FR-07:** each provider entry of the model list carries `checked`, the ISO 8601 local time with offset of that provider's check.
- **FR-08:** each chat picker option carries its full id as `title`. `.ctool select` drops `max-width:240px` and uses `min-width:0;max-width:100%`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | v1.15 per deliverable.design_text (a) to (e) (FR-09) |
| `ai/webui/src/services/config_writer.py` | New: line-preserving writer and `apply` (FR-01, FR-02) |
| `ai/webui/src/chat/binding.py` | `parse_config` split from `read_config` (FR-02); `checked` per provider entry (FR-07); docstring names change-b5ecda1f |
| `ai/webui/src/chat/runner.py` | `roles`, `set_role`, `set_planner_default`, `set_context_window`, `engine_running`, `_window_entry`; `window_entry` in `model_info` (FR-03 to FR-06) |
| `ai/webui/src/server.py` | Routes `GET`/`POST /api/chat/roles`, `POST /api/chat/planner-default`, `POST /api/chat/context-window` (FR-03 to FR-05) |
| `ai/webui/static/chat-settings.js` | Model tab rebuilt in three sections; `configChanged` (FR-06, FR-07) |
| `ai/webui/static/chat.js` | Option `title`; state event `config` calls `settings.configChanged()` (FR-06, FR-08) |
| `ai/webui/static/app.css` | `.ctool select` width rule; `.csec` section styles (FR-06, FR-08) |
| `tests/webui/test_webui_model_tab_roles.py` | New: G1 to G11 (26 tests) |
| `dev/reports/report-b5ecda1f-webui-model-tab-roles.md` | This report |
| `dev/prompt/closed/prompt-b5ecda1f-webui-model-tab-roles.md` | Prompt moved by `git mv` |

**Changed existing assertions:** none. The static checks of the Model tab in `tests/webui/test_webui_screens.py` (`test_b6e_t11_settings_drawer`, which checks the routes `/api/chat/model?` and `/api/chat/model/${action}`) still pass unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Result |
|---|---|
| Baseline (03a188d, before any edit) | 1358 passed, 4 skipped |
| Final | 1384 passed, 4 skipped (26 new tests) |

| Test | Requirement | Result |
|---|---|---|
| G1 `test_g1_flow_role_changes_one_line` | FR-01 | pass: one line differs; trailing comment and alignment kept |
| G2 `test_g2_block_role_changes_two_values` | FR-01 | pass: only the two value lines change; comments kept |
| G3 `test_g3_legacy_gets_a_roles_block`, `test_g3_legacy_unresolved_refused` | FR-01, FR-02 | pass: block appended with both roles; `omlx:` unchanged; unresolved refused |
| G4 `test_g4_planner_forms` | FR-01 | pass: appended, inserted first child, flow and block replaced |
| G5 `test_g5_windows`, `test_g5_parents_absent`, `test_g5_null_or_empty_refused` (2) | FR-01 | pass |
| G6 `test_g6_refused_layouts` (7: multi-line flow, anchor, tab, duplicate child, duplicate top-level, null, `{}`) | FR-01 | pass: message names the key; bytes and mtime unchanged |
| G7 `test_g7_semantic_check` | FR-02 | pass: refused "the edit would change other values; not written"; file unchanged |
| G8 `test_g8_line_endings_and_ids` | FR-01 | pass: CRLF and no final newline kept; ids with `/`, quotes, unicode, `#` and `:` round-trip |
| G9 `test_g9_get_roles`, `test_g9_post_roles` | FR-03 | pass: roles, legacy, none; 200 with one changed line; 400 unlisted; 400 unknown role; 403 without token; 409 running with file unchanged |
| G10 `test_g10_planner_default_and_windows`, `test_g10_window_cache_cleared`, `test_g10_models_carry_checked` | FR-04, FR-05, FR-07 | pass: `webui.planner` written; sessions keep their model; window 0, -1, true, "8", 1.5 give 400; window set during a run, for an unlisted model, then removed |
| G11 `test_g11_settings_model_tab`, `test_g11_chat_picker_and_css`, `test_g11_new_routes_need_token` | FR-06 to FR-08 | pass |
| G12 full suite | all | pass: no failure (baseline had none) |

**Browser smoke** (headless Chromium at 1440x900, not committed): git fixture project with a solax-modbus-like `ai/config.yaml` (20 comment lines, flow roles with aligned spacing and a trailing comment), stub providers `omlx` (with a stub oMLX admin API) and `mistral`.

| Step | Result |
|---|---|
| 1 | pass: three sections with the specified headings; Planner shows the session's model (6Bit); Worker and Reviewer preselect their 8Bit roles |
| 2 | pass: Save disabled until the selection changed; after Save, `git diff` shows exactly one changed line (`reviewer: { provider: "omlx", model: "…-6Bit" }`); the section shows the new model |
| 3 | pass: with `engine_state` stubbed running, role Save disabled and the note shown; a forced POST returned 409 `Role change refused: an engine run is in progress`; file unchanged |
| 4 | pass: window 131072 saved, the Context window row showed `131,072 tokens (ai/config.yaml)` and the field showed the entry; Clear removed the entry line. The `model_context_windows:` header inserted by the first write stays (§6.0) |
| 5 | pass: `webui.planner` written; the button then disabled; another session kept 8Bit; a new session started with 6Bit; the open session kept its model |
| 6 | pass: with the omlx stub failing, Refresh showed `Provider omlx: ConnectionError: Connection refused (stub), checked 14:58:53`; after the stub recovered, Refresh showed `Provider omlx: reachable, checked 14:58:54` |
| 7 | pass: the chat picker is 377 px wide for a 328 px longest option text (full 6Bit and 8Bit ids shown); `max-width` is 100%; every option's title is its full id |

Console: one message, `Failed to load resource: … 409 (Conflict)`, from the forced POST of step 3; no other message.

**Mutations.** Each ran the full offline suite in its own git worktree (not committed):

| Mutation | Failing tests |
|---|---|
| M1 semantic comparison removed | `test_g7_semantic_check` |
| M2 trailing text after `}` dropped in the flow form | `test_g1_flow_role_changes_one_line`, `test_g4_planner_forms` |
| M3 running check removed | `test_g9_post_roles` |
| M4 legacy block written with the changed role only | `test_g3_legacy_gets_a_roles_block` |
| M5 window positive-int checks removed (runner and writer) | `test_g10_planner_default_and_windows` |
| M6 final newline state not kept | `test_g8_line_endings_and_ids` |
| M7 option title removed in chat.js | `test_g11_chat_picker_and_css` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same four: missing `metadata.schema_type` in three designs, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- None from the prompt's requirements. No stop condition was reached.
- Interpretations, each within the prompt's text:
  - **Flow form:** the padding inside the braces is kept, and only the text between the padding is replaced.
  - **Role ids:** `set_role`, `set_planner_default` and `set_context_window` take the arguments named in the prompt; the routes read them from the body.
  - **Responses:** POST `/api/chat/planner-default` returns the `roles()` payload, and POST `/api/chat/context-window` returns `{model, window_entry}`.
- M5 removes both positive-int checks, in `ChatService.set_context_window` and in `config_writer.apply`, because each alone gives the same 400.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Provider names are written as JSON strings (FR-01), so an edited role line reads `provider: "omlx"` where the hand-written line read `provider: omlx`. The parsed value is unchanged.
- Removing the last `model_context_windows` entry leaves a bare `model_context_windows:` header, which YAML reads as null. The engine (`_validate_context_windows`) and the GUI (`context_window_source`) treat null as empty.
- An absent role child under an existing `roles:` block (for example only `worker:` present) is refused with a message naming `roles.<role>`, not inserted; the prompt lists only parents as insertable.
- A flow mapping with keys other than `provider` and `model` is refused by the FR-02 check, because rewriting the braces would drop those keys. A block mapping keeps its extra children.
- Tabs in indentation make the whole file unparseable for PyYAML, so the writer checks for them in the edited block before parsing, and the refusal names the key, not the file.
- A top-level comment line between two top-level keys belongs to the preceding block under the prompt's line model; edits are unaffected.
- `ai/config.yaml` as a symlink: `write_atomic` replaces the link with a regular file and leaves the link target unchanged (verified in a scratch folder).
- After a write, the file is read again under the lock. If its bytes differ from the base, the write is refused with 409 `ai/config.yaml changed while it was edited; not written`, so a hand edit is never reverted.
- The drawer's Refresh renews the server's model list, but the chat picker's copy is refreshed only by its own Refresh models button or a reload.
- The config state event of the GUI's own write re-renders the open Model tab a second time; the re-render is skipped while a field of the drawer has focus.
- Operator checks live in solax-modbus:
  - Change the reviewer and change it back; `git diff ai/config.yaml` should show only the reviewer line, with `provider: "omlx"` quoted.
  - Set and clear a context window; after Clear, a `model_context_windows:` header may remain if the first write created it.
  - Set the default planner, and confirm a new session uses it while open sessions keep theirs.
  - With an engine run in progress, confirm that role Save is disabled with the note.
  - Check the provider line against a stopped oMLX.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch and commits

**Branch:** `claude/amazing-hamilton-uu4wzr` (pushed, not merged)
**Starting commit:** `03a188d6ef25ad1830cc881a265f53afe8f18f4b` (origin/main)

| Commit | Message |
|---|---|
| `7191e5c` | docs(dev): design-7d400678 v1.15 (Model tab, configuration writer) |
| `0ff345e` | feat(webui): Model tab with Planner, Worker and Reviewer; model settings written to ai/config.yaml |
| `f310bf9` | test(webui): configuration writer, model setting routes and Model tab checks |
| (this commit) | docs(dev): report-b5ecda1f; close prompt-b5ecda1f |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial report: FR-01 to FR-09 implemented; G1 to G12, smoke steps 1 to 7 and M1 to M7 recorded; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
