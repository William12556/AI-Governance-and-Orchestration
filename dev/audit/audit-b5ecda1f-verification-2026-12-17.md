# Verification Audit — Web GUI Model Tab Roles (change-b5ecda1f)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Probes](#50-probes)
- [6.0 Regressions and Commit Scope](#60-regressions-and-commit-scope)
- [7.0 Findings](#70-findings)
- [8.0 Observations](#80-observations)
- [9.0 T08 Record](#90-t08-record)
- [10.0 Closure Recommendation](#100-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-b5ecda1f (web GUI change D). The Model tab gets Planner, Worker and Reviewer sections, and the engine roles, `webui.planner` and `context.model_context_windows` entries are written to `ai/config.yaml`. The claims audited are issue-b5ecda1f, change-b5ecda1f v1.1, prompt-b5ecda1f (closed) and report-b5ecda1f v1.0.
  - Implementing session (branch `claude/amazing-hamilton-uu4wzr`): four commits, `7191e5c` to `e4e784c` (§6.3).
  - Range requested: `03a188d..e4e784c` on `main`. `03a188d` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added these probes:
  - the configuration writer on varied `ai/config.yaml` layouts;
  - the semantic check;
  - the engine-running check under the lock;
  - the security middleware on the three new POST routes;
  - the Model tab in a headless browser.

  This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-09 are met as the prompt specifies (§3.1). Two writer defects at the edges of FR-01 and of the prompt's concurrency edge case are recorded as low findings (§7.0).
  - **Mutations:** M1 to M7 each fail their tests, with the report's failing sets. Of twelve additional mutations, four are killed and eight survive (§4.0, F-03).
  - **Suite:** `03a188d` gives 1358 passed, 4 skipped; `e4e784c` gives 1384 passed, 4 skipped. Both checkers give 0 errors at both commits (§6.1).
  - **Browser:** the seven smoke steps of the prompt pass in headless Chromium. So do two added checks: the Planner section follows the chat picker, and the picker fits a 560 px viewport (§5.3).
  - **Security:** all three new POST routes refuse every request that lacks a token, cookie, Origin or Host. None writes the file in that case (§5.2).
  - **Findings:**
    - F-01 (low): a duplicate top-level key is written when the existing parent key is quoted or follows a BOM.
    - F-02 (low): a hand edit that lands while `write_atomic` runs is reverted.
    - F-03 (info): eight added mutations survive.
- **Recommendation:** change-b5ecda1f meets the change stop condition (P02.11): it has no unmet acceptance criterion, no regression and no introduced defect of medium or higher severity. It can close after the operator's live check in solax-modbus. Record F-01 and F-02 in the task register as deferred lows, and F-03 as an info with a recommended action (§10.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** the audit worked on session branch `claude/determined-volta-jkvvl2`, reset to `origin/main` (`47c2ca9`) at the start. `47c2ca9` is `e4e784c` plus four commits that do not touch the audited files: a `dev/task.md` row, a markdown review report, a merge and a `CLAUDE.md` edit.
- **Documents read:**
  - governance P02.10 and P02.11;
  - change-b5ecda1f, issue-b5ecda1f and prompt-b5ecda1f (closed: precisions, constraints, G1 to G12, M1 to M7, smoke steps, success criteria);
  - report-b5ecda1f v1.0 and report-7d400678-model-connections-review;
  - audit-8e6618ed-verification-2026-12-16, whose layout this audit follows.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed; Chromium through the preinstalled Playwright.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `03a188d` and `e4e784c`;
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff 03a188d e4e784c` was read line by line against FR-01 to FR-09 and the prompt's precisions. The call sites it depends on were read with it:
  - `binding.py`: `providers_config`, `engine_roles`, `planner_binding`, `find_model` and `Providers._list`;
  - `providers.py`: `build_role_bindings`;
  - `atomic.py`: `write_atomic`;
  - `engine_control.py`: `engine_state`;
  - `security.py`: the middleware;
  - `server.py`: `guarded` and `json_body`.
- **Mutations:** M1 to M7 and A1 to A12 were applied by script to copies of the `e4e784c` tree. Each replaced text occurred exactly once, and each changed Python file compiled. The full offline suite ran on each copy, six at a time (§4.0).
- **Probes** were one scratch test module, run in the `e4e784c` extract and not committed (§5.0):
  - W1 to W10 test the writer on the framework template, a solax-like mixed layout and twenty edge layouts. They also cover a symlink and file mode, and concurrent hand edits.
  - R1 to R4 test the routes on the real app (`server.create_app`) with stub providers.
- **Browser smoke:** a scratch server (`create_app` on 127.0.0.1:8731) served a git fixture project. The project held a solax-like `ai/config.yaml` with 20 comment lines and flow roles with aligned spacing and trailing comments. Providers were stubs: `omlx`, and `mistral` as `openai_compatible`. A flag file failed the `omlx` listing, and another stubbed `engine_state` as running. Headless Chromium ran at 1440x900 and drove the drawer through Playwright (§5.3).
- **Scope limits:**
  - No live endpoint was reached (oMLX, Mistral API).
  - The oMLX admin API was not stubbed, so the load controls show "not reachable"; Load and Unload were not exercised.
  - Behaviour on lines this change did not alter is recorded under observations only (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `e4e784c` | Result |
|---|---|---|---|
| FR-01 | Line-preserving edits of `roles.<role>`, `webui.planner`, `model_context_windows` entries; unsupported layouts refused naming the key; JSON-string values; line endings and final newline kept | `config_writer.py` `edit_role`, `edit_planner`, `edit_window` follow the prompt's line model. G1, G2, G4, G5, G6 and G8 pass. The probes show minimal diffs on the template and on a mixed layout (W1 to W3); flow and block forms, quoted and unquoted keys, and column-0 comments inside blocks are all kept. Twenty edge layouts are either refused with the file unchanged or written correctly, except F-01 (W4). CRLF and mixed endings are kept; CR-only is not (O-05) | Met (F-01) |
| FR-02 | Parse and compare with the intended change; provider defined; positive-int window; atomic write under `writer.LOCK`; legacy project gets a `roles:` block | `apply` (lines 566–625) holds `writer.LOCK`, parses with `binding.parse_config`, builds the intended mapping by deep copy, checks the provider, compares and writes with `write_atomic`. G3 and G7 pass. The legacy template gains a block with both roles as `engine_roles` resolves them, and `build_role_bindings` resolves the result (W1). The re-read before the write catches an edit made before it (W6), but not one made during `write_atomic` (F-02) | Met (F-02) |
| FR-03 | `GET /api/chat/roles` with `roles`, `source`, `planner_default` and `engine_running`; `POST /api/chat/roles`: 409 while running, 400 for an unusable or unlisted model | `runner.py:556` `roles()` and `:597` `set_role`. Routes at `server.py:594–595`. G9 passes. R2: `engine_state` turning to running between the pre-check and the write gives 409 with the file unchanged (the check runs twice). R3: wrong types and a missing role give 400, and the file is unchanged | Met |
| FR-04 | `POST /api/chat/planner-default`: a usable listed model only; sessions keep their model | `runner.py:614`; G10. Smoke step 5: `webui.planner` changes on one line, a new session starts with it, and other sessions keep theirs | Met |
| FR-05 | `POST /api/chat/context-window`: positive int or null; defined provider, model need not be listed; allowed during a run | `runner.py:625`; G10 (0, -1, true, "8", 1.5 give 400; allowed while running; unlisted model). R3: `1e3` gives 400; `2**70` is accepted (O-06); a model id holding a newline is written escaped and round-trips | Met |
| FR-06 | Three sections, details, load controls, role picker with Save (disabled while running, with the note), legacy note, window field with Save and Clear, per-section errors; independent of the chat picker for the roles | `chat-settings.js:256–546`. G11 is static. Smoke steps 1 to 5 exercise it: the headings, the Save enabling, the note and the disabled picker while running, the window Save and Clear, and the default button. Step 1b: the Planner section follows the chat picker while Worker stays on its role | Met |
| FR-07 | `checked` per provider entry; section line "reachable" or the error, with the time; Refresh | `binding.py:338`; `providerLine` (`chat-settings.js:442`). G10 `checked` format. Smoke step 6: `Provider omlx: ConnectionError: Connection refused (stub), checked 06:02:59`, then `reachable, checked 06:03:01` after Refresh. No timeout changed in the diff | Met |
| FR-08 | Picker as wide as the longest option within the row; option titles | `app.css` `.ctool select{…min-width:0;max-width:100%}`; `chat.js` `o.title`. Smoke step 7: the picker is 377 px for a 328 px longest text at 1440 px and 900 px. At 560 px it is 316 px = the row, with no overflow. Every option has its full id as title | Met |
| FR-09 | design-7d400678 v1.15 exactly per `design_text`, separate first commit | `7191e5c` touches only the design. Edits (a) to (e) are present word for word, and the replaced texts are gone (scripted comparison) | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| G1 to G12 pass | 26 new tests pass at `e4e784c`; full suite 1384 passed (§6.1) | Met |
| M1 to M7 each fail their test | §4.0, with the report's failing sets | Met |
| Seven smoke steps pass | §5.3 (re-run independently) | Met |
| No write changes a line outside the intended value | Holds for every probe layout except F-01 (an added duplicate block) and F-02 (a concurrent edit reverted) | Met with F-01, F-02 |
| Full suite: no failure beyond the baseline | 0 failures at both commits | Met |
| Both checkers 0 errors on `dev/` | §6.1 | Met |
| Existing assertions unchanged except as permitted | `git diff 03a188d e4e784c -- tests/` removes no line; report §2.0 says none | Met |
| `git diff` against main touches only `deliverable.files` and the prompt move | §6.3 | Met |
| Docstrings and comments name change-b5ecda1f and the FR; each changed file's header names the change | Module docstrings or header comments of `config_writer.py`, `binding.py`, `runner.py`, `server.py`, `chat-settings.js`, `chat.js` and `app.css` name change-b5ecda1f; new functions name the FR | Met |
| Front-end constraints: no inline style, inline script, external library or `innerHTML`; `runBusy` for actions | The added lines hold no `.style`, `innerHTML`, `<script` or external URL. The six new actions use `runBusy` | Met |
| Security: every new POST under the middleware; values from the body, validated; no key in responses; only `ai/config.yaml` of the project root written | R1 (§5.2). The writer's path is `project_root / "ai/config.yaml"` and no request value reaches it. Responses hold provider names and model ids only | Met |
| No new dependency | No requirements file changed; `json`, `copy` and `re` are stdlib | Met |
| Commits typed as specified; report in the README layout with §7.0 branch, start and hashes | `docs(dev)`, `feat(webui)`, `test(webui)`, `docs(dev)`. Report sections 1.0 to 7.0 are present; the last commit is described, not hashed | Met |
| Prompt closed by `git mv`; issue and change left active | `R100` rename; issue `open`, change `approved` | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `e4e784c` tree. The full offline suite (1384 tests) ran on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | Semantic comparison removed (`if new != intended` → `if False`) | 1 failed | G7 | same |
| M2 | Text after `}` dropped in the flow form | 2 failed | G1, G4 | same |
| M3 | `_refuse_running` never refuses | 1 failed | G9 `test_g9_post_roles` | same |
| M4 | Legacy block written with the changed role only | 1 failed | G3 `test_g3_legacy_gets_a_roles_block` | same |
| M5 | Window positive-int checks removed (runner and writer) | 1 failed | G10 `test_g10_planner_default_and_windows` | same |
| M6 | Final newline state not kept (`_append_block`, entry removal) | 1 failed | G8 | same |
| M7 | Option `title` removed in `chat.js` | 1 failed | G11 `test_g11_chat_picker_and_css` | same |
| A1 | Re-read before the write removed (concurrent-edit check) | **survives** | — | — |
| A2 | Engine check under the lock not passed to `apply` | **survives** | — | — |
| A3 | `_precheck_tabs` removed | 1 failed | G6 `[tab]` | — |
| A4 | Anchor, alias and merge-key check removed | **survives** | — | — |
| A5 | `providers.invalidate()` removed from `set_role` | **survives** | — | — |
| A6 | Window cache not cleared in `set_context_window` | 1 failed | G10 `test_g10_window_cache_cleared` | — |
| A7 | Duplicate top-level key check removed | 1 failed | G6 `[duplicate-top]` | — |
| A8 | Provider-defined check in `apply` removed | **survives** | — | — |
| A9 | Role Save not disabled while an engine run is in progress (`chat-settings.js`) | **survives** | — | — |
| A10 | `checked` renamed in `Providers._list` | 1 failed | G10 `test_g10_models_carry_checked` | — |
| A11 | `check()` not called in `apply` | **survives** | — | — |
| A12 | `providers.invalidate()` removed from `set_planner_default` | **survives** | — | — |

- M1 to M7 match report §3.0 in count and failing set.
- A1 to A12 were added at the request ("add your own where coverage looks thin"). The survivors are recorded as F-03 and analysed there:
  - A1, A2 and A11 remove the two guards that the report's §1.0 and §6.0 describe and that no test exercises.
  - A4, A5, A8 and A12 leave a guard to another layer: the route, the line model, or a configuration read that is not cached.
  - A9 is caught only by smoke step 3, and the server's 409 remains.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Probes

### 5.1 Configuration Writer

| Probe | Layout and change | Result |
|---|---|---|
| W1 | `ai/engine/config.template.yaml` (legacy `omlx:` with `reviewer_model`, commented `# roles:` and `# webui:`); set reviewer | Only appended lines: a blank line, `roles:`, worker `…8Bit` (from `default_model`) and reviewer `…6Bit`. `build_role_bindings` on the result: worker `omlx`/`…8Bit`, reviewer `omlx`/`…6Bit` |
| W2 | Template: set a quoted entry with a long trailing comment; remove another entry; add one; set the planner (webui absent) | One line replaced with its comment kept; one line removed; one line added after the last entry; `webui:` block appended. No other byte changed |
| W3 | Mixed solax-like layout: column-0 comment inside `roles:`, indented comment and blank line between roles, reviewer in block form with a leading comment and single-quoted model, planner in block form unquoted, entries unquoted, single-quoted and double-quoted; eight successive changes, including a provider change to `mistral` | Each step changes only its value lines (at most two lines); every comment is kept. The final parse is as intended |
| W4 | Twenty edge layouts (below) | 15 refused with the file unchanged; 5 written correctly; 2 written with a duplicate key (F-01) |
| W5 | `ai/config.yaml` a symlink; a regular file with mode 0640 | The link is replaced by a regular file and the target is unchanged (O-02). Mode 0640 is kept |
| W6 | A hand edit made inside `check` (after the first read, before the re-read) | 409 `ai/config.yaml changed while it was edited; not written`; the hand edit is kept |
| W7, W10 | A thread appends numbered comment lines while `apply` runs repeatedly (every 0.5 ms, 50 ms and 200 ms) | Hand lines lost in every run (for example 17 of 30 at 200 ms); refusals are rare. See F-02 |
| W8 | Template with `--model cli-model` before and after the GUI writes `roles:` | Before: worker `cli-model`, reviewer `Magistral-Small-2509-MLX-8bit` (`omlx.reviewer_model` wins over `--model`). After: both `cli-model` (O-01) |
| W9 | A hand edit made inside `write_atomic` (after the re-read) | The writer's change is written and the hand edit is lost (F-02) |

**W4 layouts:**

| Layout | Change | Outcome |
|---|---|---|
| `"roles":` quoted top-level key | worker | Refused 409, but with the misleading message `roles cannot be resolved from the legacy omlx: block` (F-01) |
| `"webui":` quoted, holding only `planner:` | planner | **Written**: a second `webui:` block appended; the file has a duplicate top-level key (F-01) |
| `"webui":` quoted with `port:` and `planner:` | planner | Refused: `the edit would change other values` |
| `"planner":` quoted child | planner | Refused: `the edit would change other values` |
| `"worker":` quoted child | worker | Refused: `roles.worker: not found under roles:` |
| BOM, then `webui:` holding only `planner:` | planner | **Written**: duplicate `webui:` (F-01) |
| `"context":` quoted with one entry | window | Refused: `the edit would change other values` |
| `...` document end marker | planner | Refused: `cannot be read` (the appended block forms a second document) |
| `roles: {worker: …, reviewer: …}` whole flow | worker | Refused naming `roles` |
| Flow role with an extra key (`temperature`) | worker | Refused: `the edit would change other values` |
| Block role with an extra key | worker | Written; extra key kept |
| `roles: null`; bare `roles:` header | worker | Refused `roles: must be a mapping` (O-03) |
| `model_context_windows: {a: 1}` | window | Refused naming the key |
| Unquoted `model: a&b`, quoted `"*b"` | worker | Written; not mistaken for an anchor or alias |
| U+2028 inside a comment | worker | Refused: PyYAML cannot read the file (unchanged) |
| CR-only line endings | window | Written; the new line ends in LF (O-05) |
| Mixed CRLF and LF | window | Written with CRLF |
| Entry key `123` (int) or `yes` (bool) unquoted | window `"123"`, `"yes"` | Written as a new string-key entry; the int and bool keys are untouched, which is correct (different YAML keys) |

### 5.2 Routes and Security Middleware

| Probe | Case | Result |
|---|---|---|
| R1 | Each of `/api/chat/roles`, `/api/chat/planner-default`, `/api/chat/context-window` with: no token, wrong token, no Origin, foreign Origin, `Origin: null`, no cookie, foreign Host, OPTIONS, a body that is not JSON, a JSON array | 403 for token, Origin and Host; 401 without the cookie; 405 for OPTIONS; 400 for the body. The file was unchanged after every request. `GET /api/chat/roles` without the cookie: 401 |
| R2 | `engine_state` idle at the pre-check and running at the check under the lock | 409 `Role change refused: an engine run is in progress`; `engine_state` called twice; file unchanged |
| R3 | `model` null or int; `role` a list or absent; `model` `omlx/` or absent; window `2**70`, `1e3`, absent; model id with `\n`; model id of 5,000 characters | 400 with the right `field` for the malformed values. `2**70` written (O-06). `1e3` gives 400. An absent `window` removes the entry (O-06). The newline id is written escaped and round-trips. The 5,000-character id is refused 409 by PyYAML's 1,024-character key limit, with the file unchanged (O-07) |
| R4 | Set reviewer through the route, then resolve with `build_role_bindings` | 200; one line changed; the engine resolves the new reviewer |

### 5.3 Browser Smoke (Headless Chromium, 1440x900)

| Step | Result |
|---|---|
| 1 | Headings `Planner (this session)`, `Worker (engine)`, `Reviewer (engine)`. Planner shows the session's model with details and Load; Worker and Reviewer preselect `omlx/…8Bit` with details, load state, window field and provider line |
| 1b (added) | The chat picker changed to 6Bit: the Planner section shows 6Bit; the Worker picker stays on 8Bit (L-15, FR-06) |
| 2 | Reviewer Save is disabled until the selection changes. After Save, `git diff -U0` shows exactly one changed line, `reviewer: { provider: "omlx", model: "…6Bit" }   # reviewer`, and the section shows 6Bit |
| 3 | Engine running: Worker Save and picker disabled, note shown. A forced `fetch` POST returns 409 with the specified text; the file is unchanged |
| 4 | Worker window 131072 saved: one added entry line; the row reads `131,072 tokens (ai/config.yaml)` and the field holds the entry. Clear removes the line |
| 5 | `Use as default for new sessions`: `webui.planner` changes on one line; the button is then disabled; a new session starts with 6Bit |
| 6 | omlx stub failing, Refresh: `Provider omlx: ConnectionError: Connection refused (stub), checked 06:02:59`; recovered, Refresh: `Provider omlx: reachable, checked 06:03:01` |
| 7 | The picker is 377 px for a 328 px longest option, `max-width` 100 %, and every option has its full id as title. At a 900 px viewport it is still 377 px, with no overflow. At 560 px it is 316 px, the row width, with no overflow (added) |

- **Console:** one message, `Failed to load resource: … 409 (Conflict)`, from the forced POST of step 3. There was no other console message and no page error.
- **oMLX admin API:** not stubbed. Each section's error line shows `oMLX: not reachable: URLError … Connection refused` from the load state, as specified for an unreachable admin API.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Regressions and Commit Scope

### 6.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `03a188d` (baseline) | 1358 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `e4e784c` (after) | 1384 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the same as the report. 1384 = 1358 + 26 new tests.
- **Skips:** the same four at both commits (case-sensitive file system; run as root), as recorded in audit-8e6618ed §5.1.
- **Linter warnings:** the same four at both commits: designs 14e05e35, 7d400678 and eb782f83 lack `metadata.schema_type`, and design-eb782f83 has one anchor that is not found.

### 6.2 Changed Existing Assertions

None. `git diff 03a188d e4e784c -- tests/` adds one file and removes no line. `test_b6e_t11_settings_drawer` still passes unchanged, as report §2.0 states.

### 6.3 Commit Scope

| Commit | Paths |
|---|---|
| `7191e5c` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `0ff345e` feat(webui) | `ai/webui/src/chat/binding.py`, `ai/webui/src/chat/runner.py`, `ai/webui/src/server.py`, `ai/webui/src/services/config_writer.py` (new), `ai/webui/static/app.css`, `ai/webui/static/chat-settings.js`, `ai/webui/static/chat.js` |
| `f310bf9` test(webui) | `tests/webui/test_webui_model_tab_roles.py` (new) |
| `e4e784c` docs(dev) | `dev/reports/report-b5ecda1f-webui-model-tab-roles.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff -M 03a188d e4e784c` touches eleven paths: the files in `deliverable.files`, the report and the prompt move.
- No governance file, template, checker, README, requirements file or other document was changed.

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

**F-01 (low): a duplicate top-level key is written when the existing parent key is not matched by the line model.**

- **Location:** `ai/webui/src/services/config_writer.py`:
  - `_key_line` (lines 166–168) and `_top_level` (176–189) match only an unquoted key at column 0;
  - `edit_planner` (366–380), `edit_role` (337–363) and `edit_window` (394–447) append a new parent when none is found.
- **Defect:** a top-level key written quoted (`"webui":`), or the first key of a file that starts with a UTF-8 BOM, is not found. The writer then appends a second `webui:`, `roles:` or `context:` block.
  - PyYAML accepts duplicate keys, and the last one wins. The semantic check therefore passes when the appended block alone equals the intended parent: a `webui:` holding only `planner:` (tested), or by inference a `context:` holding only an empty `model_context_windows` (not tested).
  - The file is then written with a duplicate top-level key (W4: quoted `"webui":` and BOM cases).
  - In the other cases the semantic check refuses. For a quoted `"roles":` the message is the misleading `roles cannot be resolved from the legacy omlx: block`.
- **Requirement:** FR-01 lists "a duplicate key" among the layouts to refuse, and requires that a layout the writer cannot edit is refused naming the key.
- **Effect:**
  - The engine and the GUI read the intended value, because PyYAML takes the last key.
  - The stale first block remains in the file and misleads a reader.
  - Strict YAML loaders reject the file; for example, ruamel.yaml raises a duplicate-key error by default.
  - The layouts are unusual: quoted top-level keys, or a BOM. None occurs in the template or in the projects the prompt describes.
- **Remedy:** before appending a parent, check the parsed old configuration. If it already holds the key, refuse naming it. Alternatively, run the duplicate-key check on the new text with a loader that rejects duplicates.

**F-02 (low): a hand edit that lands while `write_atomic` runs is reverted.**

- **Location:** `config_writer.apply`, lines 622–624. The re-read `if path.read_bytes() != raw` precedes `write_atomic(path, …)`. `write_atomic` creates a temporary file, writes it, calls fsync and chmod, and then calls `os.replace`.
- **Defect:** an edit saved after the re-read and before `os.replace` is overwritten.
  - W9 demonstrates this deterministically.
  - In W10, at a 200 ms editor cadence against a writer looping every 10 ms, 17 of 30 hand edits were lost, with no refusal. The window is the duration of `write_atomic`: median 0.6 ms and p90 4 ms in this container.
- **Requirement:** the prompt's edge case says "a write never reverts a line it did not change". The change's risk statement says "a concurrent edit is either kept or the write is refused". Report §6.0 states that "a hand edit is never reverted". These claims hold for an edit made before the re-read (W6) but not for one made during the write.
- **Effect:** the loss is silent and needs an editor save within about a millisecond of a GUI write. Nothing is corrupted, and the writer's own change is intact. The issue is not security-relevant.
- **Remedy:**
  - Narrow the window: write the temporary file first, then compare the target's bytes immediately before `os.replace`. This needs a local variant of `write_atomic`, because the shared helper has no hook.
  - Or correct the claim in the design or report to "an edit saved before the GUI's write starts". A rename-based write cannot exclude an editor that holds no lock.

### 7.5 Info

**F-03 (info): eight added mutations survive (test gaps).**

| Mutation | Guard without a test | Other protection |
|---|---|---|
| A1 | Concurrent-edit re-read (FR-02, report §6.0) | None; W6 shows it works |
| A2, A11 | Engine-running check under the lock (report §1.0) | The pre-check in `set_role`; R2 shows the guard works |
| A4 | Anchor, alias and merge-key refusal | The flow or block form check, a YAML parse error on a removed anchor, and the semantic check |
| A5, A12 | `providers.invalidate()` after a role or planner write | `Providers.config()` re-reads the file, so G9 and G10 see the new values |
| A8 | Provider-defined check in `apply` | The route accepts usable listed models only (`_listed`) |
| A9 | Role Save disabled while an engine run is in progress (front end) | The server's 409 (M3 is killed); smoke step 3 |

- Disposition: P02.11 classifies a surviving mutation as info. An action is recommended for A1 and A2 or A11: two route tests in the style of W6 and R2. They guard the two properties the report states and the request named.

**Considered and not a finding**

- **`"123"` and `"yes"` keys (W4):** the writer adds a string key beside an int or bool key. These are different YAML keys, and the engine looks up the model id as a string, so the new entry is the one that applies.
- **Model id in the file as `\u` escapes:** `json.dumps` escapes non-ASCII characters. The prompt specifies JSON strings, and the round trip is exact (G8; O-04).
- **Response bodies:** the new routes return provider names, model ids and integers; no endpoint or key fields are added.
- **`write_atomic` and permissions:** an existing regular file keeps its mode (W5).
- **Engine start from a terminal during a GUI role write:** the lock does not serialise with an engine started outside the GUI. The engine reads the file once at start, and the write is atomic, so the run sees either the old or the new roles. The prompt asks for the running check only (O-08).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Observations

These are not findings and create no work (P02.10.1), except where §10.0 recommends a task register entry.

- **O-01:** writing a `roles:` block into a legacy project changes the precedence of the engine's `--model` option for the role the operator did not change.
  - Legacy: `omlx.<role>_model` wins over `--model`. With `roles:`, `--model` wins over the role's model (W8; `providers.build_role_bindings`).
  - FR-02 and the prompt specify resolution through `binding.engine_roles`, which has no CLI, so the implementation follows the specification.
  - The operator should know this before using the Worker or Reviewer Save on a legacy project.
- **O-02:** a symlinked `ai/config.yaml` is replaced by a regular file, and the link target stays unchanged (W5). This matches report §6.0 and `write_atomic`'s documented behaviour; the GUI shows no notice.
- **O-03:** `roles: null`, or a bare `roles:` header, reads as legacy everywhere:
  - `GET /api/chat/roles` gives `source: legacy`;
  - the engine resolves from `omlx:`;
  - the drawer shows "Saving writes a roles: block".

  The writer, however, refuses with `roles: must be a mapping`. The prompt lists a parent written as `null` among the refused layouts, so this conforms; the drawer's note is then inaccurate.
- **O-04:** non-ASCII model ids are written as `\uXXXX` escapes (`json.dumps` default). The value is exact; the file is less readable.
- **O-05:** in a CR-only file, an inserted line ends in LF (`_eol` knows CRLF and LF only). CR-only text files do not occur on macOS 14.
- **O-06:** the context window has no upper bound (`2**70` is accepted and written). A request without a `window` field removes the entry, as `null` does.
- **O-07:** a model id longer than 1,024 characters cannot be a YAML simple key. The window write is refused with a 409 and a PyYAML message, and the file is unchanged.
- **O-08:** the engine-running check is not atomic with an engine start outside the GUI (§7.5). The check under the lock narrows the window and works as intended (R2).
- **O-09:** the configuration state event from the GUI's own write re-renders the open Model tab a second time (report §6.0); not re-tested here.
- **O-10:** the operator asked for the probes and the A1 to A12 mutations, which P02.10.1 otherwise excludes as exploratory.
- **O-11:** branch `claude/amazing-hamilton-uu4wzr` is no longer on `origin`; its commits are on `main` (CLAUDE.md §4.0).
- **O-12:** this audit ran on Linux as root. The report's four environment skips also occur here. Load and Unload were not exercised (no oMLX admin stub).

[Return to Table of Contents](#table-of-contents)

---

## 9.0 T08 Record

```yaml
audit_info:
  id: "audit-b5ecda1f"
  title: "Verification audit — change-b5ecda1f web GUI Model tab roles"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/services/config_writer.py, ai/webui/src/chat/runner.py, ai/webui/src/chat/binding.py, ai/webui/src/server.py, ai/webui/static/chat-settings.js, chat.js, app.css, tests/webui/test_webui_model_tab_roles.py, design-7d400678 v1.15 (03a188d..e4e784c; change-b5ecda1f)"
  criteria:
    - "change-b5ecda1f rational.requirements FR-01 to FR-09; prompt-b5ecda1f precisions, constraints, G1 to G12, smoke steps and success criteria"
    - "mutations M1 to M7 against the full offline suite; added mutations A1 to A12 (requested)"
    - "configuration writer on real and edge ai/config.yaml layouts; semantic check; concurrent hand edits; symlink"
    - "engine-running check under the lock; security middleware on the three new POST routes"
    - "Model tab in headless Chromium"
    - "regressions: full suite at 03a188d and e4e784c; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
  exclusions:
    - "Live endpoints (oMLX, Mistral API) and the oMLX admin API (Load, Unload)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: quoted or BOM-prefixed top-level parent not found; a duplicate webui:/context: block can be written (FR-01 requires refusal); quoted roles: refused with a misleading message"
    - "F-02: a hand edit saved during write_atomic (after the re-read) is reverted; contradicts the prompt edge case and report §6.0"
  info:
    - "F-03: added mutations A1, A2, A4, A5, A8, A9, A11, A12 survive; A1 and A2/A11 guard properties the report states and no test exercises"

observations:
  - "O-01: a roles: block written into a legacy project changes --model precedence for the unchanged role (as specified)"
  - "O-02: a symlinked ai/config.yaml becomes a regular file; target unchanged; no notice"
  - "O-03: roles: null reads as legacy, the drawer offers to write a roles: block, the writer refuses (as specified)"
  - "O-04: non-ASCII ids written as \\u escapes"
  - "O-05: CR-only file gets an LF line"
  - "O-06: no upper bound on the window; absent window field removes the entry"
  - "O-07: model id over 1,024 characters refused by PyYAML; file unchanged"
  - "O-08: engine-running check not atomic with an engine start outside the GUI"
  - "O-09: own config event re-renders the Model tab twice (report §6.0)"
  - "O-10: probes and A1 to A12 run at the operator's request"
  - "O-11: implementing branch deleted from origin after the merge"
  - "O-12: Linux, run as root; Load and Unload not exercised"

metrics:
  items_audited: 30
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 2
    info: 1

recommendations:
  - "Close change-b5ecda1f with issue-b5ecda1f after the operator's live check in solax-modbus (P02.11 stop condition met)"
  - "Record F-01 and F-02 in the task register as deferred lows; remediate when config_writer.py next changes (increment 4 Settings screen)"
  - "Record F-03 with the action: tests for the concurrent-edit re-read (A1) and the engine check under the lock (A2, A11)"
  - "Tell the operator O-01 before roles are saved in a legacy project"

traceability:
  design_refs:
    - "design-7d400678 v1.15 §7.11, §8.1, §16.0 DP-02"
  issue_refs:
    - "issue-b5ecda1f"
  related_audits:
    - { audit_ref: "audit-8e6618ed", relationship: "format model" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 03a188d 1358 passed, 4 skipped; e4e784c 1384 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. M1 to M7 killed with the report's failing sets; A3, A6, A7, A10 killed; A1, A2, A4, A5, A8, A9, A11, A12 survive. Smoke steps 1 to 7 pass in headless Chromium."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-b5ecda1f"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Closure Recommendation

- **P02.11 for change-b5ecda1f:**
  - FR-01 to FR-09 are met (§3.1). G1 to G12 pass, M1 to M7 each fail their tests, and the seven smoke steps pass (§3.2, §4.0, §5.3).
  - There is no failure in the suite and no changed assertion, both checkers report 0 errors, and the scope is limited to the deliverable (§6.0).
  - The two introduced defects are low and not security-relevant (F-01, F-02). The change stop condition is met: change-b5ecda1f can close with issue-b5ecda1f after the operator's live check in solax-modbus, which the change record names.
- **Planner actions:**
  - Enter F-01 and F-02 in `dev/task.md` as deferred lows (P02.11, other low), to be remediated when `config_writer.py` next changes, at the latest with the increment 4 Settings screen. That screen extends the same writer to other keys (DP-02).
  - Enter F-03 with its recommended action: one test for the concurrent-edit re-read and one for the engine check under the lock.
  - Close the prompt, report and this audit with the change.
- **Operator check (solax-modbus):** as report §6.0, and in addition:
  - `git diff ai/config.yaml` after each GUI write shows only the intended lines and no second `roles:`, `webui:` or `context:` key (F-01);
  - do not save `ai/config.yaml` in an editor at the moment of a GUI write (F-02);
  - if a project still has no `roles:` block and runs the engine with `--model`, note O-01 before saving a role.
- **Observations:** apart from O-01, which the operator should know, the observations in §8.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-b5ecda1f |

---

Copyright (c) 2026 William Watson. MIT License.
