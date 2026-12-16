# Implementation Report: Web GUI Layout and Display Remediation (prompt-c797fb0f)

Created: 2026 December 13

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-c797fb0f (change-c797fb0f, issue-c797fb0f) is implemented: FR-01 to FR-07. This is the one remediation round of change-9796bd57 (P02.11). It addresses audit-9796bd57 F-01 to F-05 and O-05.

- FR-01 (F-01): `.fill.split>.details` declares `container:details / size`. The rule `@container details (max-height:159.98px){.dhead{position:static}}` follows the sticky `.dhead` rule. In a split details area lower than 160 px, the heading scrolls with the content; at 160 px and above it stays sticky. `.fill>.details` without split declares no container.
- FR-02 (F-02): `proposalTools` returns `head: [bar, ask, err, ...resultNote(key)]` and `body: [editor]`. For a running proposal it returns `head: [notice, ...resultNote(key)]` and `body: []`. `drawProposed` and `revisionPair` are unchanged; `revisionPair` still appends head and body together. No new style.
- FR-03 (F-03): in the picker handler's `catch`, `if (state.view && state.view.reply) state.modelError = id;` runs before the reload. `failed` and the later assignment are removed. `renderView`, `act`, `sendMessage` and `openSession` are unchanged.
- FR-04 (F-04): `items.run_git(project_root, *args, env=None)` runs the subprocess with `{**os.environ, **env}` when `env` is given. Without `env`, it runs as before (`env=None`). `status.git_info` passes `GIT_C_LOCALE = {"LC_ALL": "C", "LANGUAGE": "C"}`, a fixed dict in code, to its `rev-parse` call only.
- FR-05 (F-05): C4 asserts that `--chmin` is exactly `52px`. A comment names the aside's top border (1 px), the divider (6 px) and `.chead` with its bottom border (44.4 px measured).
- FR-06 (O-05): the new helper `ChatService._choice(model, profile, entry)` resolves the profile and then the model. It is used by `_begin` (and so by `start` and `regenerate`) and by `reject`. `start`'s behaviour and messages are unchanged. `reject` keeps its 400, 404 and 409 checks in their existing order:
  - argument checks;
  - `_act` with `_pending`, giving 404 for an unknown session or proposal and 409 for a running reply or a proposal that is not pending;
  - `_choice`, giving `start()`'s 400;
  - `_act` with `_pending` again and `proposals.decide`;
  - `start`.
  When `_choice` refuses, nothing is appended.
- FR-07: design-7d400678 v1.13 is applied exactly as the first commit.

Results:
- **Suite:** 1307 passed, 4 skipped, no failure. The baseline was 1301 passed, 4 skipped.
- **Tests:** D1 to D7 pass.
- **Mutations:** P1 to P8 each fail their test.
- **Browser smoke:** all eight steps pass.
- **Checkers:** both report 0 errors on `dev/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | FR-07: design_text (a) to (d), v1.13 |
| `ai/webui/static/app.css` | FR-01: the details container on `.fill.split>.details` and the `@container details` rule; header comment |
| `ai/webui/src/plugins/docs/screen.js` | FR-02: `proposalTools` head and body parts; header comment |
| `ai/webui/static/chat.js` | FR-03: the picker handler's `catch`; header comment |
| `ai/webui/src/services/items.py` | FR-04: `run_git` `env`; module docstring |
| `ai/webui/src/services/status.py` | FR-04: `GIT_C_LOCALE`, `git_info` rev-parse call; module docstring |
| `ai/webui/src/chat/runner.py` | FR-06: `_choice` (used by `_begin` and `reject`), `reject`; module docstring |
| `tests/webui/test_webui_layout_remediation.py` | new: D1 to D5 |
| `tests/webui/test_webui_layout_display.py` | the changed assertions listed below; module docstring |
| `dev/reports/report-c797fb0f-webui-layout-display-remediation.md` | this report |
| `dev/prompt/prompt-c797fb0f-webui-layout-display-remediation.md` | moved to `dev/prompt/closed/` |

`ai/webui/static/split.js` and `ai/webui/src/plugins/items/screen.js` are unchanged. The Work items heading gets FR-01 through the shared `.dhead` class.

**Changed existing assertions.** All are in `tests/webui/test_webui_layout_display.py`. Line numbers are given at `b511f74` and now.

| Test | Line | Before | After | Reason |
|---|---|---|---|---|
| C2 `test_c2_git_info_git_cannot_run` | 65 → 70 | `lambda root, *args: None` | `lambda root, *args, env=None: None` | FR-04: the stand-in for `run_git` must accept the new `env` keyword that `git_info` passes. Intent kept: a `run_git` that returns None gives `git could not be run`. |
| C2 `test_c2_git_info_other_failure` | 73 → 78 | `lambda root, *args: proc` | `lambda root, *args, env=None: proc` | FR-04, as above. Intent kept: git's first error line, the exit status, the 200-character limit, and a missing repository with no error. |
| C4 `test_c4_app_css` | 129 → 136 (comment 133–134) | `assert m and int(m.group(1)) > 0` | `assert m and m.group(1) == "52"`, with a comment giving the reason (1 + 6 + 44.4 px) | FR-05 (F-05): the value itself is asserted, so N19/P8 (`45px`) fails. |
| C5 `test_c5_docs_js` | 143 → 150 | `return { head: [bar, ask], body: [editor, err, ...resultNote(key)] };` | `return { head: [bar, ask, err, ...resultNote(key)], body: [editor] };` | FR-02 moves the error and the notes to the head part. Intent kept: the returned parts are checked verbatim. |
| C7 `test_c7_chat_js` | 197–198 → 205–207 | `if (failed) state.modelError = id;` in the handler, after the reload | `if (state.view && state.view.reply) state.modelError = id;` in the handler, before the reload | FR-03 changes where and when `state.modelError` is set. Intent kept: the handler marks a `Model: ` error for clearing, and that marking is checked against the reload. |

No other existing assertion changed. No test expected a rejection to be recorded before a model error, so none changed for FR-06. `test_t10_reject_and_refusals` and `test_t8_docs_js` (`test_webui_interaction.py:348`) pass unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline.** Taken at the starting commit `b511f74` (= `origin/main`), before any edit, after `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`:

- `python3 -m pytest tests/engine tests/webui tests/core -q`: 1301 passed, 4 skipped, no failure.
- `linter.py dev`: 0 errors, 4 warnings.
- `protocol_checker.py dev`: 0 errors, 0 warnings.

**Final.** Taken after the code and test commits:
- **Suite:** 1307 passed, 4 skipped, no failure. 1307 = 1301 + 6 new tests: D1, two D2 tests, D3, D4 and D5.
- **Skips:** the four skips are the baseline's (case-sensitive file system; run as root).
- **Rerun:** the prompt move and the report change no test input, and the suite was not rerun after that commit.

**D1 to D7:**

| Test | Function | Result |
|---|---|---|
| D1 (FR-06) | `test_d1_reject_validates_model_first` | Pass. The fixture adds a provider `ant` whose factory raises `ConfigError`, and the project session's model is set to `ant/ant-model`. `start()` gives 400 `model 'ant/ant-model' is not available`. `POST /api/proposals/{id}/reject` gives 400 with the same message. The session file is unchanged: same events, no decision, the proposal still pending. With `local/planner-model`, the call gives 202 with a reply id, a `rejected` decision with the reason, the user message `Proposal <id> rejected: <reason>`, and the stub's reply. |
| D2 (FR-04) | `test_d2_git_info_c_locale`, `test_d2_run_git_env` | Pass. With `run_git` patched, the calls are `rev-parse` with env `{'LC_ALL': 'C', 'LANGUAGE': 'C'}`, then `status` and `rev-list` with none. Real `run_git` with a git shell alias that runs `printenv AIGO_PROBE LC_ALL LANGUAGE`: without env, `kept` only; with env, `kept`, `C`, `C`. The environment is merged, not replaced. |
| D3 (FR-01) | `test_d3_app_css` | Pass. `container:details / size` is in `.fill.split>.details`, and there is no `container` in `.fill>.details`. `@container details (max-height:159.98px){.dhead{position:static}}` comes after `.dhead{position:sticky`. The header names change-c797fb0f. |
| D4 (FR-02) | `test_d4_docs_js` | Pass. There are two returns in `proposalTools`. Running: the head holds `RUNNING_NOTICE` and `...resultNote(key)`, and the body is empty. Otherwise: the head holds `err` (after `ask`) and `...resultNote(key)`, and the body is `editor` only. |
| D5 (FR-03) | `test_d5_chat_js` | Pass. The handler's `catch (err)` body holds `if (state.view && state.view.reply) state.modelError = id;`. It is the only `state.modelError = id` in the handler. Nothing after `await loadSession();` refers to `state.modelError`, and `failed` is gone. |
| D6 (FR-05) | `test_c4_app_css` as changed | Pass: `--chmin` is `52`. |
| D7 | full suite | 1307 passed, 4 skipped; no failure beyond the baseline. |

**Browser smoke** (not committed):
- **Browser:** headless Chromium driven by the container's Node Playwright.
- **Server:** the `tests/webui` git fixture (`build`) on 127.0.0.1:8731, with a stub planner (gate for holding replies; models `planner-model`, `other-model`) and a second configured provider `ant` whose factory raises `ConfigError('no key for ant')`.
- **Control port 8732:** records an issue proposal in the project session (three groups of 30-line texts and 25 components), holds and releases replies, sets the session model to `ant/ant-model` or back to `local/planner-model`, renames the session, and lists the session file.
- **Defaults:** 1440x900 and Over/under unless stated.

| Step | Result | Record |
|---|---|---|
| 1 audit B9 repeated | Pass | Chat 0.6 and 0.85, divider 0.45 to 0.85 in steps of 0.05, a proposal (heading 64 px) and the document `aaaaaaa1` issue (heading 35 px): 36 cases. The details are scrolled in 20 px steps to the end; content is the area not covered by `.dhead`. Every case has a details area under 160 px (130 px down to 25 px), and the heading is `static` in all of them. At every step where the scroll position has passed the heading, all of the area shows content. **The smallest visible content height is 25 px** (chat 0.85, divider 0.85: the whole area). At `b511f74` the audit measured ≤ 2 px at every step for proposals from divider 0.6 with the chat at 0.85. |
| 2 details at 200 px | Pass | `--split` set so the area is 199 px; scrolled to 600: `.dhead` `sticky`, its top at the top of the area, 135.2 px of content below it. |
| 3 audit B10 repeated | Pass | Divider 0.2, details 188 px (sticky), scrolled to the end. Reject, then Send rejection with an empty reason: `Give a reason.` is in `.dhead`, at 242–260 px, inside the area (182–370). Accept refused (routed 422 `refused by the smoke test`), details scrolled to the end again: the message is in `.dhead` at 240–257, inside the area. |
| 4 audit B14 repeated | Pass | Settings POST routed to 400; picker changed to `local/other-model`: `Model: refused by the smoke test`. The session was renamed through the control port, and the aside then showed the new title (a render happened). 2.5 s later the error is still shown. |
| 5 audit B15 repeated | Pass | Mouse button held on the page during the same refused change: the error is shown while held, and still shown 1.5 s after the release. |
| 6 audit B13 repeated | Pass | Reply held after Send; picker changed: `Model: session project: a reply is running` (409). Reply released: the error is gone 2 s later. |
| 7 Documents, model `ant/ant-model` | Pass | Reject, reason `Not this way.`, Send rejection: `.dhead` shows `model 'ant/ant-model' is not available`. Nothing was appended to the session file (0 lines, no decision), and the proposed row is still listed. |
| 8 Side by side, Documents with a proposal | Pass | Divider 0.15: details 635 px, `sticky`, at least 571.2 px of content at every step. Divider 0.45: 411 px, `sticky`, at least 347.2 px. Divider 0.85: 114 px, `static` (below 160 px, as FR-01 specifies). |

Console: only the provoked responses, as specified. They are three 400s: the routed settings refusals of steps 4 and 5, and the refused rejection of step 7. There is also one 422 (the routed Accept of step 3) and one 409 (step 6). No other message.

**Mutations.** Each mutation was applied by script to its own `git worktree` of HEAD (`36b8af4`), and its replaced text occurred exactly once. The full offline suite ran on each. The worktrees were removed and nothing was committed.

| Mutation | Change | Failed tests | Result |
|---|---|---|---|
| P1 | the `@container details` rule removed | D3 | killed (1 failed, 1306 passed) |
| P2 | `container:details / size` also on `.fill>.details` | D3 | killed (1 failed) |
| P3 | `err` moved back to the body part | D4, C5 | killed (2 failed) |
| P4 | `state.modelError = id;` for every refusal | D5, C7 | killed (2 failed) |
| P5 | `env=GIT_C_LOCALE` dropped from the rev-parse call | D2 (`test_d2_git_info_c_locale`) | killed (1 failed) |
| P6 | `run_git` ignores `env` (`env=None`) | D2 (`test_d2_run_git_env`) | killed (1 failed) |
| P7 | `reject` validates after `decide` | D1 | killed (1 failed) |
| P8 | `--chmin:45px` | C4 (D6) | killed (1 failed) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline (`b511f74`) | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings predate this change and are unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None.
- No conflict with existing code or tests arose beyond the permitted assertion changes in §2.0.
- No file outside `deliverable.files` was needed.
- The baseline had no failures.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- FR-01 split.js check: `splitPane` sets the `split` class from `details.childElementCount > 0` through a MutationObserver on `details` (`childList`). Documents (`docs/screen.js:258`) and Work items (`items/screen.js:168`) both use it. Every path that shows a `.dhead` fills `details` with `replaceChildren` and element children, so the class is set whenever the details hold content. The observer runs as a microtask before rendering. No details area with a heading that is not split while details are shown was found.
- FR-01: the container query uses `max-height:159.98px`, the form the prompt names first. The existing unnamed `@container (max-height:90px)` rules of change-b93e1a9b still query `.fill`, because no rule they style is inside `.details`.
- FR-02: in `revisionPair` the error and the notes now precede the editor in the one block, where they followed it before; the order follows from head before body, as the prompt specifies.
- FR-03: a refusal without a running reply keeps its `Model: ` error until the next action that clears the composer error (smoke steps 4 and 5). This is as at `9ad6a95`.
- FR-06: `reject` runs `_pending` twice: once before the model check, for the 404/409 order, and again inside the `_act` that appends the decision, so a concurrent change between the two is still refused.
- FR-06: `start()` after the decision can still fail for a reason other than the model or profile. An example is a reply started in the short window between the two `_act` calls (409). This window predates the change.
- FR-06: the chat's Send rejection uses the same route, so the server check covers the chat and Documents; the chat's disabled state (change-9796bd57 FR-09) is unchanged.
- D1 uses `svc.store.update` to set the `ant` model, as the audit did. The settings route refuses an unusable model.
- The smoke ran Chromium only, with the container's Linux fonts. The probes were not repeated at `b511f74`; for the defects at that commit, audit-9796bd57 §3.4 records them.
- Operator live check in solax-modbus (Safari and Chrome, macOS fonts), with the other increment 3 checks:
  - (a) Over/under, chat at its maximum, divider towards the list, a proposal and a document: the details heading scrolls away and the content becomes readable (L-13 / F-01).
  - (b) Details area made higher than about 160 px: the heading stays at the top while scrolling.
  - (c) A proposal's details scrolled down: Send rejection with an empty reason shows `Give a reason.` in the heading, and a refused Accept shows its error there (F-02).
  - (d) A model change refused without a running reply, for example a model removed from the configuration before it is chosen: the `Model: ` error stays until you act (F-03).
  - (e) In Documents, a proposal whose session's model is unusable: Send rejection shows the 400 message in the heading, and the proposal stays pending (O-05).
  - (f) A project outside a git repository with a non-English locale: the Dashboard shows `Not a git repository`, not a translated error (F-04).
- The branch `claude/zen-edison-litqus` started at `b511f74`, which was `origin/main` at the start of the session.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/zen-edison-litqus` (pushed; not merged)
- **Starting commit:** `b511f74` (`origin/main`, docs(dev): T-Doc triple c797fb0f)

| Commit | Message |
|---|---|
| `93ccec4` | docs(dev): design-7d400678 v1.13 (layout remediation) |
| `69d9c1b` | fix(webui): layout and display remediation (change-c797fb0f) |
| `36b8af4` | test(webui): layout and display remediation checks (change-c797fb0f) |
| (the commit adding this report; a commit cannot contain its own hash) | docs(dev): implementation report for prompt-c797fb0f; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-13 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
