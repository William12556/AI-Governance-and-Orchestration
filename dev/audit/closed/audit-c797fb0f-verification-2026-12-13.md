# Verification Audit — Web GUI Layout and Display Remediation (change-c797fb0f)

Created: 2026 December 13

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

- **Subject:** change-c797fb0f, the one remediation round (P02.11) of change-9796bd57 (web GUI increment 3, change C). The claims audited are issue-c797fb0f, change-c797fb0f v1.0, prompt-c797fb0f (closed) and report-c797fb0f v1.0.
  - Implementing session (branch `claude/zen-edison-litqus`): `93ccec4` (docs(dev), design v1.13), `69d9c1b` (fix(webui)), `36b8af4` (test(webui)), `4da1ea0` (report v1.0 and the prompt move).
  - Range requested: `b511f74..4da1ea0` on `main`. `b511f74` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). The request added the browser probes, the probe of the Documents rejection and mutations beyond the prompt's own. This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-07 are met as the prompt specifies (§3.1).
  - **Closure of audit-9796bd57 items:** the same probes show each item fixed at `4da1ea0` and reproduce each defect at `b511f74` (§3.4). This covers F-01 (B9), F-02 (B10), F-03 (B14, B15) and O-05 (B19). F-04 was checked with git's real German message catalogue (G1). F-05 is closed by P8 and N19.
  - **Changed existing assertions:** five, on six removed lines, as report §2.0 lists them. All are permitted by the prompt's constraints (§5.2).
  - **Mutations:**
    - The prompt's P1 to P8 each fail their target tests, with the failing sets the report gives.
    - Of thirteen additional mutations, seven are killed and Q3 is an equivalence check that passes as expected.
    - Five runner mutations survive: Q2, Q4, Q5, Q6 and Q7. Direct server checks show that the code handles those cases correctly; the tests do not check them (F-03).
  - **Suite:** `b511f74` 1301 passed, 4 skipped; `4da1ea0` 1307 passed, 4 skipped. `linter.py dev` gives 0 errors and 4 warnings at both commits. `protocol_checker.py dev` gives 0 errors at both (§5.1).
  - **Commit scope:** limited to `deliverable.files`, the report and the prompt move (§5.3).
  - **Findings:**
    - F-01 (low): with the default chat share and divider, the details area is under 160 px on windows up to at least 1512x982 CSS px. There the proposal heading, with Accept, Edit and Reject, now scrolls away. FR-01 specifies this, but no document states that it applies at the default layout.
    - F-02 (info): the 160 px bound applies to the content box. The heading stays static up to a details height of 161.9 px.
    - F-03 (info): five runner mutations survive. The tests of FR-06 do not cover a model or profile in the request body, the order of the 404 and 409 checks before the model check, or `_choice`'s order.
- **Recommendation:** no unmet criterion, no regression, and no introduced defect of medium severity or higher. change-c797fb0f and change-9796bd57 can close after these steps (§9.0):
  - the planner disposes of F-01 (low; the remediation round is used up, so the task register or acceptance);
  - the operator's live check in solax-modbus.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. The audit worked on session branch `claude/wonderful-planck-4wi3oy`, which was at `09c375e` (= `origin/main`) when the audit started. `09c375e` is `4da1ea0` plus the operator's approval of change-c797fb0f (O-02).
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-9796bd57 (§3.4 B9, B10, B13 to B15; §6.3 to §6.5; §7.0 O-05), which this audit follows in its layout.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed. Browser probes: the container's Chromium, headless, driven by the pre-installed Node Playwright.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `b511f74` and `4da1ea0`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff b511f74 4da1ea0` was read line by line against FR-01 to FR-07 of the prompt and change-c797fb0f `rational.requirements`. The call sites it depends on were read with it:
  - `runner.py`: `start`, `regenerate`, `_begin`, `_choice`, `_profile`, `_model`, `_check_choice`, `_check_idle`, `_act`, `_pending`, `reject` and `settings` (the order of its 409 and 400);
  - `chat.js`: the picker handler, `renderView`'s FR-10 clearing, the other resets of `state.modelError` (lines 533, 1007, 1041), and the chat's Send rejection body (`model`, `profile`);
  - `docs/screen.js`: `proposalTools`, `drawProposed`, `revisionPair`, `act`, `resultNote`;
  - `split.js`: `update`;
  - `app.css`: `.fill`, `.fill>.details`, `.fill.split>.details`, `.dhead`, and both `@container` rules;
  - `services/items.py` `run_git`; `services/status.py` `git_info`;
  - `binding.py` `Providers.models` (60 s cache).
- **Mutations:** each of P1 to P8 and Q1 to Q13 was applied by script to its own copy of the `4da1ea0` tree. Each replaced text occurred exactly once. The full offline suite ran on each copy, four in parallel. The copies were removed afterwards (§4.0).
- **Server checks** (a scratch script, not committed): R1 to R13 called `ChatService.reject`, `start` and `regenerate` of both trees on the proposal fixture project. The fixture had a provider `ant` whose factory raises `ConfigError` (§3.4).
- **Probes** (a scratch harness, not committed):
  - **Setup:** the server of the tree under test on 127.0.0.1:8731, on the `tests/webui` git fixture (`build`). A `StubProvider` with a gate answers `stub reply`, with the models `planner-model` and `other-model`. A second provider `ant` raises `ConfigError('no key for ant')`.
  - **Control port 8732:** records an issue proposal (three groups of 30-line texts and 25 components), holds and releases replies, sets the project session's model to `ant/ant-model` or back, renames the session, and lists the session file.
  - **Driving:** Playwright, 1440x900 and Over/under unless stated. Preferences were set through `localStorage` (`aigo.shell`, `aigo.split.docs`, `aigo.split.items`). Request routing was used to refuse requests (400, 422).
  - **Measurement:** visible content was counted with `document.elementFromPoint` along a column 12 px inside the details area: pixels inside `.details` that are not in `.dhead` and are not the details element itself.
  - **Runs:** the same scripts ran against `4da1ea0` and `b511f74`, each on a fresh server (§3.4).
- **Real git (G1):** git 2.43.0 has no translations in the container. The German `git.mo` was taken from Ubuntu's `language-pack-de-base` and a `de_DE.UTF-8` locale was built with `localedef`, both in a scratch directory. `GIT_TEXTDOMAINDIR` and `LOCPATH` point to them. `status.git_info` of both trees then ran outside a repository with `LANG=de_DE.UTF-8 LANGUAGE=de`.
- **Scope limits:**
  - Only Chromium was used, with the container's fonts.
  - No code the change did not alter was probed, except the Documents rejection (B19), which the request names.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `4da1ea0` | Result |
|---|---|---|---|
| FR-01 (F-01) | `.fill.split>.details` gains `container:details / size`; `@container details (max-height:159.98px){.dhead{position:static}}` (or `height < 160px`); no container on `.fill>.details`; check that split.js sets `split` whenever details hold content | Rules as specified, the query after the sticky `.dhead` rule. D3; P1, P2, Q8. B9: static in all 38 cases (areas 23 to 130 px), content visible once scrolled. X2: sticky at 188 px. X4: the unsplit details area is empty, `container-type: normal`. Report §6.0 records the split.js check; `update()` sets the class from `childElementCount` | Met; see F-01, F-02 |
| FR-02 (F-02) | `proposalTools`: head holds `err` and `...resultNote(key)` after the rows (running: notice and notes); body the editor only; `revisionPair` unchanged | `return { head: [bar, ask, err, ...resultNote(key)], body: [editor] }`; running `head: [notice, ...resultNote(key)], body: []`. D4, C5; P3, Q12, Q13. B10 | Met |
| FR-03 (F-03) | In the `catch`: `state.modelError = id` only when `state.view && state.view.reply`, before the reload; `failed` and the later assignment removed; `renderView`, `act`, `sendMessage`, `openSession` unchanged | Handler as specified. The `renderView` rule and the three resets are unchanged. D5, C7; P4, Q9. B13 to B15 | Met |
| FR-04 (F-04) | `run_git(project_root, *args, env=None)`: `{**os.environ, **env}` when given; `git_info` passes `{'LC_ALL': 'C', 'LANGUAGE': 'C'}` to the rev-parse call only | As specified; `GIT_C_LOCALE` is a fixed dict in code. D2; P5, P6, Q10, Q11. G1 | Met |
| FR-05 (F-05) | C4 asserts `--chmin` exactly `52px`, with the reason in a comment | `assert m and m.group(1) == "52"` with the comment (1 + 6 + 44.4 px). P8 | Met |
| FR-06 (O-05) | `reject` resolves and validates the reply's model and profile as `start()` does (one helper for both, `start` unchanged) before `decide`; same 400, nothing appended; 404 and 409 first | `_choice` (profile, then model, as `_begin` did) used by `_begin` and `reject`. `reject` runs `_act(_pending)` (404, 409), then `_choice`, then `_act(_pending; decide)`, then `start`. D1; P7, Q1. R1 to R13; B19 | Met; tests incomplete (F-03) |
| FR-07 (design v1.13) | design_text (a) to (d) exactly, first commit `docs(dev): design-7d400678 v1.13 (layout remediation)` | `93ccec4` changes only `design-7d400678-web-gui.md`; the four edits equal the prompt's text | Met |

- **audit-9796bd57 F-01 (L-13 mechanism):** closed in Chromium (B9). The Safari live check remains (O-07).
- **audit-9796bd57 F-02, F-03, O-05:** closed (B10, B14, B15, B19; R1 to R7).
- **audit-9796bd57 F-04:** closed (G1).
- **audit-9796bd57 F-05:** closed (P8 = N19 is killed by C4).
- **change-9796bd57 M5 (b):** the heading's actions now stay in view only in a details area of at least 160 px. At the default layout of a 1440x900 window the area is 130 px (F-01).

### 3.2 Refactor of start, regenerate and reject (`_choice`)

| Check | Evidence | Result |
|---|---|---|
| `_begin` before and after | `chosen = self._profile(profile, entry)` then `await self._model(model, entry)` became `_choice`, which runs the same two calls in the same order inside the same `try`. A failure still pops `self.running` | Behaviour-preserving |
| Equivalence mutation | Q3 (the inline calls restored in `_begin`): 1307 passed | As expected |
| Messages | R8 to R13 at both commits give identical results: bad profile and model → `profile 'no-such-profile' is not available` (profile first); `model 'ant/ant-model' is not available`; `model 'local/none' is not available`. Regenerate with a bad model or profile gives the same 400 with the session file unchanged; a valid regenerate starts a reply | Unchanged |
| `reject` order | Argument checks (400); `_act(_pending)` (404 session or proposal, 409 running or not pending); entry; `_choice` (400); `_act(_pending; decide)`; `start` | As FR-06 requires |
| Double validation | `start` validates again after `decide`. `Providers.models` is cached 60 s, so the second call is cheap. A cache expiry or a refresh between the two calls could still let `start` fail after the decision (O-06) | Acceptable |

### 3.3 Security and Other Constraints

- **Server:** no new route. `run_git`'s `env` comes only from `GIT_C_LOCALE`, a constant. No text from the browser reaches the environment or a command.
- **NFR-05:** a refused rejection appends nothing (D1; R1, R2, R6; B19).
- **Front end:** the lines added under `ai/webui/` contain no `innerHTML`, no inline style or script, and no external URL. Error texts are set through `el()` and `textContent`.
- **Docstrings and comments:** each changed file's header comment or module docstring names change-c797fb0f. Each changed function, rule and statement names change-c797fb0f and its FR. Both test modules' docstrings name change-c797fb0f.
- **Observations in report §6.0:** one line each, with the live-check items (a) to (f).

### 3.4 Scenarios Examined

**Browser probes**

| Probe | Steps | `4da1ea0` | `b511f74` | Result |
|---|---|---|---|---|
| B9 (F-01) | Chat 0.6 and 0.85; divider 0.45 to 0.85 in 0.05 steps; the proposal (heading 64 px) and the document `Alpha title` (35 px); details scrolled to the end in 20 px steps (36 cases). Work items with the chat at 0.85, divider 0.6 and 0.85 (2 cases) | Every area 23 to 130 px; `.dhead` `static` in all 38. Content visible at every step once the scroll passes the heading: at least 13 px (proposal, chat 0.85, divider 0.85, area 25 px). At the end of every case the content fills the area less 2 px | `sticky` in all 38. ≤ 2 px of content at every step: proposals from divider 0.75 (chat 0.6) and 0.6 (chat 0.85); the document at 0.85 (chat 0.6) and from 0.8 (chat 0.85); the work item at 0.85 | Fixed |
| B10 (F-02) | Divider 0.2: area 188 px, heading sticky; scrolled to the end; Reject (in `.dhead` at both commits); Send rejection with an empty reason. Then Accept refused by routing (422 `refused by the probe`), scrolled to the end | `Give a reason.` in `.dhead` at 242–260 px, inside the area (182–370). The Accept error is in `.dhead` at 240–257, inside | Both written into the card at −3129 px | Fixed |
| B13 (O-06 regression check) | Reply held; message sent; picker changed; reply released | `Model: session project: a reply is running`; empty 2 s after the release | The same | Kept |
| B14 (F-03) | Settings POST routed to 400; picker changed; session renamed through the control port (the new title is drawn); 2.5 s | `Model: refused by the probe` still shown | Cleared after the rename | Fixed |
| B15 (F-03) | As B14 with the mouse button held on the page during the change; released; 1.5 s | Shown while held and after the release | Cleared at the release | Fixed |
| B19 (O-05) | Session model `ant/ant-model`; Documents, divider 0.2; Reject, reason `Not this way.`, Send rejection | `.dhead` shows `model 'ant/ant-model' is not available`. The session file is unchanged (nothing appended) and the proposed row is still listed | `decision rejected` appended; the proposed row leaves the list. No error is drawn anywhere in Documents (O-05 of this audit) | Fixed |

**Additional browser probes** (not in the prompt)

| Probe | Steps | `4da1ea0` | `b511f74` |
|---|---|---|---|
| X1 (threshold) | `--split` from 0.300 to 0.620 in 0.002 steps on the proposal | Sticky from a details height of 162.1 px; static up to 161.7 px (bottom padding 2 px; F-02) | Sticky at every height |
| X2 (≥ 160 px) | Area 188 px, scrolled to 600 | `sticky`, top at the area's top, 124 px of content below it; `container-type: size` | `sticky`; `container-type: normal` |
| X3 (Side by side) | Divider 0.15, 0.45, 0.85 | 635 px and 411 px `sticky` (≥ 325 px of content at every step); 114 px `static` (≥ 50 px) | 114 px `sticky`, 38 px of content at the least |
| X4 (not split) | Documents with nothing selected | `split` absent, no children, `container-type: normal`, height 0 | The same |
| X5 (default layout) | No saved preferences (chat 0.6, divider 0.45), proposal selected; 1280x800, 1440x900, 1512x982, 1728x1117, 1920x1080 | 108, 130, 148 px `static`; 177, 169 px `sticky` | `sticky` at all five |

**Server checks** (`ChatService`, session model and request body as stated)

| Check | Case | `4da1ea0` | `b511f74` |
|---|---|---|---|
| R1 | Body model `ant/ant-model`, session model usable | 400 `model 'ant/ant-model' is not available`; nothing appended | 400; `decision rejected` appended |
| R2 | Body profile `no-such-profile` | 400 `profile 'no-such-profile' is not available`; nothing appended | 400; decision appended |
| R3 | Unknown proposal, session model unusable | 404 | 404 |
| R4 | Reply running, session model unusable | 409 | 409 |
| R5 | Body model `local/planner-model`, session model unusable | 202; decision, user message, reply | The same |
| R6 | Session model unusable, no body model | 400; nothing appended | 400; decision appended |
| R7 | Proposal not pending, session model unusable | 409 | 409 |
| R8 to R13 | `start` and `regenerate` messages and refusals (§3.2) | Identical at both commits | — |

**Real git (G1)**

| Case | `4da1ea0` | `b511f74` |
|---|---|---|
| `git_info` outside a repository, German catalogue and locale | `{repository: False, changed: 0, unpushed: None}`, no error | `error: 'fatal: Kein Git-Repository (oder irgendeines der Elternverzeichnisse): .git'` |
| `run_git(…, 'status')` without `env` | Still German (other calls unchanged, as FR-04 requires) | German |
| A fresh repository | `repository: True` | The same |

- **Console:** at both commits, only the responses the probes provoke: 422 (B10), 409 (B13), and 400 (B14, B15; at `4da1ea0` also B19). No other message.
- **Harness validity:** the `b511f74` column reproduces audit-9796bd57 F-01 to F-04 and O-05. The `4da1ea0` results therefore come from the change, not the harness.
- **Session handling:** the `ant` session model was set through the session store, as the report and D1 did. The settings route refuses an unusable model.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `4da1ea0` tree. The full offline suite ran on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| P1 | the `@container details` rule removed | 1 failed, 1306 passed | D3 | same |
| P2 | `container:details / size` also on `.fill>.details` | 1 failed, 1306 passed | D3 | same |
| P3 | `err` back in the body part (`head: [bar, ask, ...resultNote(key)], body: [editor, err]`) | 2 failed, 1305 passed | D4, C5 | same |
| P4 | `state.modelError = id;` for every refusal | 2 failed, 1305 passed | D5, C7 | same |
| P5 | `env=GIT_C_LOCALE` dropped from the rev-parse call | 1 failed, 1306 passed | `test_d2_git_info_c_locale` | same |
| P6 | `run_git` passes `env=None` always | 1 failed, 1306 passed | `test_d2_run_git_env` | same |
| P7 | `reject` validates after `decide` | 1 failed, 1306 passed | D1 | same |
| P8 | `--chmin:45px` | 1 failed, 1306 passed | C4 (D6) | same |
| Q1 | `reject` without `_choice` | 1 failed, 1306 passed | D1 | — |
| Q2 | `_choice` validates the model before the profile | 1307 passed | none | — |
| Q3 | `_begin` with the inline calls of `b511f74` (equivalence) | 1307 passed | none (expected) | — |
| Q4 | `reject` without the first `_act(_pending)` (model check before 404 and 409) | 1307 passed | none | — |
| Q5 | `reject` validates `_choice(None, None, entry)` (the session's choice, not the body's) | 1307 passed | none | — |
| Q6 | `reject` validates the model only (`_model(model, entry)`) | 1307 passed | none | — |
| Q7 | the second `_pending` in `reject`'s `work` removed | 1307 passed | none | — |
| Q8 | the bound `159.98px` → `99.98px` | 1 failed, 1306 passed | D3 | — |
| Q9 | the FR-03 condition negated (`!state.view.reply`) | 2 failed, 1305 passed | D5, C7 | — |
| Q10 | `run_git` replaces the environment (`env=env`) | 1 failed, 1306 passed | `test_d2_run_git_env` | — |
| Q11 | `GIT_C_LOCALE` without `LANGUAGE` | 1 failed, 1306 passed | `test_d2_git_info_c_locale` | — |
| Q12 | running proposal: notes back in the body | 1 failed, 1306 passed | D4 | — |
| Q13 | result notes in the body, `err` in the head | 2 failed, 1305 passed | D4, C5 | — |

- P1 to P8, the prompt's mutations, each fail their target tests, with the same failing sets as report §3.0.
- Q3 shows that the `_choice` refactor leaves `_begin` unchanged under the suite.
- Q2, Q4, Q5, Q6 and Q7 survive (F-03). R1 to R4 and R6 show that `4da1ea0` handles each of their cases correctly.
- Q7 can matter only in a race between the two `_act` calls. It is listed for completeness, not as a gap that a test should cover.
- The coverage of B9 and the error placement of B10 are layout properties. The static checks D3 and D4 fix the rules that produce them.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `b511f74` (baseline) | 1301 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `4da1ea0` (after) | 1307 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the same as the report. 1307 = 1301 + 6 (D1, two D2 tests, D3, D4, D5).
- **Skips:** the four are the report's: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).
- **Linter warnings:** the same four at both commits.

### 5.2 Changed Existing Assertions

All are in `tests/webui/test_webui_layout_display.py`.

| Line at `4da1ea0` (at `b511f74`) | Test | Change | Permission | Result |
|---|---|---|---|---|
| 70 (65) | `test_c2_git_info_git_cannot_run` | stand-in `lambda root, *args: None` → `lambda root, *args, env=None: None` | Named by the prompt ("C2's run_git patch signature (FR-04)"). Intent kept | Permitted |
| 78 (73) | `test_c2_git_info_other_failure` | the same for `proc` | As above | Permitted |
| 136 (129) | `test_c4_app_css` | `int(m.group(1)) > 0` → `m.group(1) == "52"`, comment at 133–134 | FR-05 requires it | Permitted |
| 150 (143) | `test_c5_docs_js` | the verbatim return of `proposalTools` → `head: [bar, ask, err, ...resultNote(key)], body: [editor]` | Named ("C5's head part check (FR-02)"). Intent kept: the parts are checked verbatim | Permitted |
| 205–207 (197–198) | `test_c7_chat_js` | `if (failed) state.modelError = id;` after the reload → `if (state.view && state.view.reply) state.modelError = id;` before it | Named ("C7's modelError checks (FR-03)"). Intent kept: the marking and its place relative to the reload | Permitted |

- `git diff b511f74 4da1ea0 -- tests/` removes exactly six lines, the `b511f74` side of these five rows. Everything else is added.
- The line numbers and reasons equal report §2.0. No test expected a rejection to be recorded before a model error, so the FR-06 permission was not used. `test_t10_reject_and_refusals` passes unchanged.

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `93ccec4` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `69d9c1b` fix(webui) | `ai/webui/src/chat/runner.py`, `plugins/docs/screen.js`, `services/items.py`, `services/status.py`; `ai/webui/static/app.css`, `chat.js` |
| `36b8af4` test(webui) | `tests/webui/test_webui_layout_display.py`, `test_webui_layout_remediation.py` (new) |
| `4da1ea0` docs(dev) | `dev/reports/report-c797fb0f-webui-layout-display-remediation.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff b511f74 4da1ea0` touches eleven paths. All are in `deliverable.files`, plus the report and the prompt move.
- `split.js` and `items/screen.js` are unchanged, as the report states.
- No other design, governance file, template, checker, README, `dev/task.md` or other document was changed.
- The commit types follow the deliverable. The design commit is first, with the required message.
- The issue (`open`) and change documents were left active.
- `claude/zen-edison-litqus` is on `origin` at `4da1ea0`. `origin/main` is `09c375e`, a fast-forward of `4da1ea0` plus the approval commit. The session did not merge.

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

- **F-01: At the default layout, the proposal's actions scroll away on common window sizes.**
  - **Location:** `ai/webui/static/app.css` `@container details (max-height:159.98px){.dhead{position:static}}`.
  - **Defect:**
    - The bound is a fixed 160 px. With the default chat share (0.6) and divider (0.45), the details area is 108 px at 1280x800, 130 px at 1440x900 and 148 px at 1512x982 (X5). At these sizes the heading is static.
    - The heading holds Accept, Edit and Reject, and now also their errors (FR-02). In such an area all of them scroll out of view with the content, as they did before change-9796bd57.
    - At 1440x900 the 130 px area showed 66 px of content below the sticky 64 px heading at `b511f74` (B9). The heading and the content both fitted there.
  - **Evidence:** X5; B9 (`4da1ea0` static at every default-share case, `b511f74` sticky).
  - **Effect:** in the default layout on a laptop-sized window, M5 (b) of change-9796bd57 no longer holds. The operator must scroll back to the top to decide.
  - **Criterion affected:** none in letter. FR-01 specifies 160 px, and change-c797fb0f `risks` accepts that "in a details area under 160 px, the proposal's actions scroll away". Neither the change, the design v1.13 text nor the report states that this includes the default layout at 1440x900.
  - **Remedy (for the planner):** accept and record the extent, or lower the bound in a later change. For example, a bound tied to the heading (heading height plus about 40 px of content, about 105 px for proposals) keeps the heading sticky at 1440x900 and still removes audit-9796bd57 F-01's zero-content cases (B9 at `b511f74`: every such case was under 63 px). Another option is a larger default divider share for Documents.
  - **Disposition (P02.11):** low. The one remediation round of change-9796bd57 is used, so it goes to the task register as deferred, or the planner accepts it. It does not hold either change open.

### 6.5 Info

- **F-02: The 160 px bound is measured on the content box.**
  - **Location:** `ai/webui/static/app.css` `.fill.split>.details{…padding-bottom:2px;container:details / size}`.
  - **Defect:** size container queries test the content box. The details area's 2 px bottom padding makes the heading static up to a details height of 161.7 px; it is sticky from 162.1 px (X1). FR-01 says "lower than 160 CSS px".
  - **Effect:** none visible; 2 px.
  - **Remedy:** none required. If the bound is revised for F-01, state whether it applies to the area or its content box.
- **F-03: Five runner mutations survive.**
  - **Location:** `tests/webui/test_webui_layout_remediation.py` `test_d1_reject_validates_model_first`.
  - **Defect:** D1 covers only an unusable session model with no model or profile in the body. The following mutations survive:
    - Q2: the model is checked before the profile in `start`, so a request with both invalid gets another message.
    - Q4: the model check runs before the 404 and 409 checks.
    - Q5: the session's choice is validated instead of the body's.
    - Q6: the profile is not validated.
    - Q7: the second `_pending` check is dropped (race only).
  - **Evidence:** §4.0. The chat's Send rejection sends `model` and `profile` in the body (`chat.js` line 708–709), so Q5 and Q6 concern a path the chat uses. R1 to R4 and R6 show that `4da1ea0` is correct in each case.
  - **Remedy (for the planner):** extend D1 with a body model, a body profile, an unknown proposal and a running reply, each with an unusable session model. Add a check that `start` reports the profile first.
  - **Disposition (P02.11):** info (surviving mutation); no work required for closure.

**Considered and not a finding**

- **FR-03 and a stale view:** `state.view.reply` is read when the refusal arrives. The server checks 409 before the model's 400 (`settings`), so a refusal during a reply is a 409. Two races remain:
  - the client's view still shows a reply that has just ended, and a 400 is then marked for clearing;
  - the view has already dropped the reply, and a 409 is then kept until the next action.
  Both need a reply to end within one request's round trip. Their effect is the behaviour before change-9796bd57 or the behaviour of audit-9796bd57 F-03.
- **A static heading's error scrolls with the content:** below 160 px the error is in the static heading, beside the action that caused it. The action itself is then out of view too (F-01).
- **`revisionPair`:** the error and notes now precede the editor in the one block (report §6.0). This is the specified head-before-body order.
- **Other git calls stay localised:** only the rev-parse call runs in the C locale (G1). Its messages, such as dubious ownership, are now in English. FR-04 specifies this.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists its own commit as "(the commit adding this report; …)", not `4da1ea0`. A commit cannot contain its own hash.
- **O-02:** change-c797fb0f was `proposed` at `b511f74` and throughout the implementation. `09c375e` records the operator's approval of 2026-12-12 after the implementation, as its message states. The issue is `open`. The solax-modbus live check is not yet recorded.
- **O-03:** the heading heights, the 160 px threshold cases and X5 were measured with the container's fonts. With macOS fonts the heading and the details area may differ by a few pixels. Live check items (a) and (b) of report §6.0 cover it.
- **O-04:** this audit ran on Linux as root. The four environment skips of the report also occur here.
- **O-05:** at `b511f74`, Documents drew no error at all for a rejection whose reply failed (B19). The note was keyed on the proposal, which had left the pending list. This is pre-existing and now moot.
- **O-06:** `reject` validates the model, appends the decision, and `start` validates again. If the model list's 60 s cache expires or is refreshed between the two and the model disappears, the decision stays without its reply. The report records the comparable 409 window.
- **O-07:** B9 used Chromium only. Whether Safari's L-13 is closed is report §6.0 live check item (a).
- **O-08:** the session's branch `claude/zen-edison-litqus` is still on `origin` at `4da1ea0`.
- **O-09:** P02.10.1 excludes exploratory mutations. Q1 to Q13 and the additional probes were run because the audit request names them.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-c797fb0f"
  title: "Verification audit — change-c797fb0f web GUI layout and display remediation (remediation round of change-9796bd57)"
  date: "2026-12-13"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/static/ (app.css, chat.js), ai/webui/src/plugins/docs/screen.js, ai/webui/src/services/ (items.py, status.py), ai/webui/src/chat/runner.py, tests/webui/ (test_webui_layout_remediation.py and the changed assertions of test_webui_layout_display.py), dev/design/design-7d400678 v1.13 (b511f74..4da1ea0; change-c797fb0f)"
  criteria:
    - "prompt-c797fb0f FR-01 to FR-07, test cases D1 to D7 and success criteria; change-c797fb0f rational.requirements FR-01 to FR-06"
    - "closure of audit-9796bd57 F-01 to F-05 and O-05"
    - "changed existing assertions against the prompt's constraints"
    - "mutations P1 to P8, and Q1 to Q13 (including the _choice refactor of start, regenerate and reject), against the full offline suite"
    - "regressions: full suite at b511f74 and 4da1ea0; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "browser probes repeating audit-9796bd57 B9, B10, B13 to B15 and the Documents rejection with an unusable model, at both commits"
    - "defects introduced on lines changed by b511f74..4da1ea0"
  exclusions:
    - "Probes of code the change did not alter (P02.10.1), except the Documents rejection named by the request"
    - "Pre-existing defects (recorded under observations only)"
    - "Browsers other than Chromium; macOS fonts and native menus (not available headless)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/static/app.css @container details (max-height:159.98px)"
      description: "F-01: with the default chat share and divider the details area is 108 to 148 px on windows from 1280x800 to 1512x982, so the proposal heading and its Accept, Edit and Reject scroll away; M5 (b) of change-9796bd57 no longer holds at the default layout; accepted in kind by change-c797fb0f risks, but its extent is not stated"
  info:
    - location: "ai/webui/static/app.css .fill.split>.details (padding-bottom:2px, container:details / size)"
      description: "F-02: the 160 px bound applies to the content box; the heading is static up to a details height of 161.7 px"
    - location: "tests/webui/test_webui_layout_remediation.py test_d1_reject_validates_model_first"
      description: "F-03: Q2, Q4, Q5, Q6, Q7 survive; no test of a body model or profile in reject, of the 404/409 order before the model check, or of _choice's profile-first order; the code is correct in each case (R1 to R4, R6)"

observations:
  - "O-01: report §7.0 gives its own commit as a placeholder, not 4da1ea0"
  - "O-02: change-c797fb0f was proposed during the implementation; 09c375e records the approval of 2026-12-12 afterwards; the live check is not yet recorded"
  - "O-03: heights and thresholds measured with Linux fonts"
  - "O-04: Linux, run as root: the report's four environment skips also skipped here"
  - "O-05: at b511f74 Documents drew no error for a rejection whose reply failed; now moot"
  - "O-06: a model-list cache expiry or refresh between reject's check and start can still leave a decision without its reply"
  - "O-07: Chromium only; Safari's L-13 is live check item (a)"
  - "O-08: branch claude/zen-edison-litqus (4da1ea0) is on origin; origin/main is 09c375e"
  - "O-09: additional mutations and probes run because the request names them"

metrics:
  items_audited: 13
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 2

recommendations:
  - "F-01 (low): accept with the extent recorded, or enter in the task register a later change that ties the bound to the heading height (about 105 px for proposals) or raises the Documents default divider share"
  - "F-02 (info): none; state the box if the bound is revised"
  - "F-03 (info): extend D1 with a body model, a body profile, an unknown proposal and a running reply under an unusable session model, and check start's profile-first message"
  - "Then close change-c797fb0f and change-9796bd57 with their issues, prompts, reports and audits, after the operator's solax-modbus live check"

traceability:
  design_refs:
    - "design-7d400678 v1.13 §7.3"
  issue_refs:
    - "issue-c797fb0f"
    - "issue-9796bd57"
  related_audits:
    - { audit_ref: "audit-9796bd57", relationship: "F-01 to F-05 and O-05 verified closed in Chromium" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): b511f74 1301 passed, 4 skipped; 4da1ea0 1307 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. P1 to P8 each killed by their target tests; of Q1 to Q13, seven killed, Q3 an equivalence check passing as expected, Q2, Q4 to Q7 surviving (F-03). Browser probes (headless Chromium), each also run at b511f74, which reproduces the audited defects: heading static below 160 px with content visible at every divider position; heading action errors in view; a 400 picker error kept after an unrelated render and after a held pointer; a 409 error cleared after the reply; Documents rejection with an unusable model refused with nothing recorded. git_info outside a repository with git's German catalogue: no error at 4da1ea0, the German message at b511f74."

version_history:
  - version: "1.0"
    date: "2026-12-13"
    changes: ["Initial verification audit of change-c797fb0f"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-c797fb0f:**
  - FR-01 to FR-07 are met. audit-9796bd57 F-01 to F-05 and O-05 are closed in Chromium (§3.1, §3.4).
  - Every success criterion that can be checked offline is met:
    - D1 to D7 pass, and P1 to P8 each fail their test.
    - There is no failure in the suite. The five changed assertions are permitted. Both checkers report 0 errors.
    - No rejection is recorded without a reply that can start, apart from the windows in O-06 and report §6.0.
    - The scope is limited to `deliverable.files` and the prompt move. The branch was pushed, not merged by the session. Report §7.0 lists the branch, the starting commit and every hash but its own (O-01).
  - No unmet criterion, no regression and no introduced defect of medium severity or higher (change stop condition). F-01 is low.
- **P02.11 for change-9796bd57:** its one remediation round is complete. Remaining items (F-01 to F-03 of this audit) go to the task register or are accepted; they do not hold the change open.
- **Planner actions:**
  - Dispose of F-01 (low): accept, recording that the heading scrolls away at the default layout on windows up to about 1512x982, or add a task register row for a later change.
  - Optionally F-03 (info) in the task register.
  - Record the operator's solax-modbus live check. Then close change-c797fb0f and change-9796bd57 with issue-c797fb0f, issue-9796bd57, their prompts and reports, audit-9796bd57 and this audit, and update the `dev/task.md` row for increment 3.
- **Operator check (solax-modbus):** report §6.0 (a) to (f), and in addition:
  - (a) and (b) also at the default layout (no saved divider) on the usual window: note whether the details heading scrolls away (F-01) and whether that is acceptable;
  - (d) also with a model change refused while a reply runs: the `Model: ` error clears when the reply ends.
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-13 | Initial verification audit of change-c797fb0f |

---

Copyright (c) 2026 William Watson. MIT License.
