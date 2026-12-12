# Verification Audit — Web GUI Layout and Display (change-9796bd57)

Created: 2026 December 12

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

- **Subject:** change-9796bd57 (web GUI increment 3, change C). The claims audited are issue-9796bd57, change-9796bd57 v1.0, prompt-9796bd57 (closed) and report-9796bd57 v1.0.
  - Implementing session (branch `claude/relaxed-pascal-rlzjuw`): `2df4752` (docs(dev), design v1.12), `831b7a9` (fix(webui)), `95897a4` and `9ee202c` (test(webui)), `6088b71` (report v1.0 and the prompt move).
  - Range requested: `9ad6a95..6088b71` on `main`. `9ad6a95` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-04 and FR-06 to FR-11 are met as the prompt specifies (§3.1). The browser probes show each item fixed at `6088b71` and the same probes reproduce each defect at `9ad6a95` (§3.4): M5 (a) to (c), L-09, L-12, L-14, audit-866fc4ca F-01, audit-347c1afe F-01 and O-05, audit-94f50b11 P4, O-06 and O-09.
  - **FR-05 (L-13):** recorded as not reproducible, which the prompt allows. That record does not hold. The scroll ranges reach their end, as the report says. But with the chat at its maximum, the sticky details heading can be as high as the whole details area. Scrolling then changes nothing the operator sees. This is a likely cause of L-13 (inference). FR-02 makes the proposal heading higher and extends the effect (F-01).
  - **Deviations:** D-01, D-02, D-03 and D-05 are justified (§3.2). D-03 rests on an incomplete cause analysis (F-01). D-04 keeps a refused change's error visible at first, but the error is cleared by the next render of the session, which need not follow a reply (F-03).
  - **Planner note on D-04:** correct, and incomplete in one respect. A `Model: ` error of a refused change without a running reply is cleared at the next render of that session. That render happens only when the drawn data change, for example an unrelated title change or event. Also, when the reload's own render was deferred by an interaction (a held pointer or a running busy action), that deferred render clears the error as soon as the interaction ends (§3.4 B14, B15; F-03).
  - **Changed existing assertions:** four, as report §2.0 lists them. All are permitted (§5.2).
  - **Mutations:** N1 to N10 each fail their target tests, with the failing sets the report gives. Of twelve additional mutations, eleven are killed. N19 (`--chmin:45px`) survives (F-05).
  - **Suite:** `9ad6a95` 1291 passed, 4 skipped; `6088b71` 1301 passed, 4 skipped. `linter.py dev` gives 0 errors and 4 warnings at both commits. `protocol_checker.py dev` gives 0 errors at both (§5.1).
  - **Commit scope:** limited to `deliverable.files`, the report and the prompt move (§5.3).
  - **Findings:**
    - F-01 (medium): the sticky details heading can cover the whole details area. FR-02 extends this for proposals, and it is the likely cause of L-13.
    - F-02 (low): the error of an action in the heading is written into the card, out of view.
    - F-03 (low): a `Model: ` error with no reply running is cleared by an unrelated render, at once if the reload's render was deferred.
    - F-04 (info): FR-03's test is in English and depends on the locale.
    - F-05 (info): mutation N19 survives.
- **Recommendation:** dispose of F-01 before closure. The other items can close after the planner's disposition of F-02 and F-03 and the operator's live check in solax-modbus (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. The audit worked on session branch `claude/intelligent-wozniak-kl7zg8`, at `6088b71` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-347c1afe (layout; F-01, F-02, O-05), audit-94f50b11 (P4, O-06, O-09), report-7d400678 live check §5 (M5, L-09, L-12 to L-14).
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed. Browser probes: the container's Chromium, headless, driven by the pre-installed Node Playwright.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `9ad6a95` and `6088b71`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff 9ad6a95 6088b71` was read line by line against FR-01 to FR-11 of the prompt and change-9796bd57 `rational.requirements`, together with the call sites it depends on:
  - `chat.js` `requestDraw`, `drawKey`, `renderView`, `renderPickers`, `markUnavailable`, `syncSend`, `loadSession`, `openSession`, `act`, `sendMessage`, the `state` and `chat.message` listeners;
  - `busy.js` `interacting`, `afterInteraction`, the press listeners;
  - `docs/screen.js` `proposalTools`, `drawProposed`, `revisionPair`, `groupTools`, `act`, `resultNote`;
  - `services/items.py` `run_git`; the `.fill`, `.details`, `.dhead` and container-query rules of `app.css`.
- **Mutations:** each of N1 to N22 was applied by script to its own copy of the `6088b71` tree. Each replaced text occurred exactly once. The full offline suite ran on each copy, four in parallel. The copies were removed afterwards (§4.0).
- **Probes** (a scratch harness, not committed):
  - **Setup:** the server of the tree under test on 127.0.0.1:8731, on the `tests/webui` git fixture (`build`), with a `StubProvider` answering `stub reply`, and the models `planner-model` and `other-model`. A second provider `ant` raises `ConfigError('no key for ant')`. A control port records an issue proposal through the chat (three groups of 30-line texts and 25 components), holds and releases replies, sets the project session's model to `ant/ant-model`, renames the session, and, with `GITERR=1`, replaces `status.git_info` by one returning an error.
  - **Driving:** Playwright, 1440x900 and Over/under unless stated, with request routing to delay or refuse requests. Wheel scrolling used `page.mouse.wheel`. Coverage used `document.elementFromPoint`.
  - **Runs:** the same scripts ran against `6088b71` and `9ad6a95` (§3.4).
  - **Real git:** `status.git_info` of both trees on a directory outside git, on a repository owned by `nobody` (git's dubious ownership check), and with `PATH` without git.
- **Scope limits (P02.10.1):**
  - Only Chromium was used.
  - No code the change did not alter was probed, except the Documents rejection with an unusable model (O-05).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `6088b71` | Result |
|---|---|---|---|
| FR-01 (M5 a) | `.mact button.b.p` (accent fill, opacity 1) replaces `.msg.prop .mact button.p`; disabled keeps the `button.b:disabled` opacity | `app.css` rule and `.mact button.b.p:disabled{opacity:.5}` (D-01). C4; N4, N22; B1 | Met |
| FR-02 (M5 b, c) | `proposalTools` returns parts; action and reason rows (or the running notice) in `.dhead`, editor, error and notes in the card; `revisionPair` one block; `.details .yedit>.mact` sticky bottom, background, top border, padding, z-index below `.dhead` | `{head, body}`; `dhead.append(h2, ...tools.head)`; `card.append(...tools.body)`; `revisionPair` box; sticky rule with z-index 1 (`.dhead` 2). C5, C4, T8; N5, N11; B2 to B4 | Met as specified; see F-01, F-02 |
| FR-03 (L-09) | `git_info`: None → `git could not be run`; rc ≠ 0: `not a git repository` (case ignored) → no error, else first non-empty stderr line ≤ 200 or `git failed with exit status <rc>`; stdout not `true` → no error. Card: `Git unavailable: <error>` / `Not a git repository` | `status.py` and `gitCard` as specified; card text through `el()` (textContent). C2, C3, C6; N2, N3, N18, N21; B17, B18 | Met; see F-04 |
| FR-04 (L-12) | Cut at 40; keep when `text[40]` is `-`; else up to the last `-` in the cut; else the cut; strip; kind when empty | `writer.slug` as specified. C1; N1, N20; B6 | Met |
| FR-05 (L-13) | Reproduce; record geometry and cause; fix, or record the attempts and make no change | No change; report §6.0 gives geometry and "cause not established". The scroll ranges reach their end (B8). The heading covers the details in reachable positions (B9) | Recorded as allowed; the record is incomplete (F-01) |
| FR-06 (L-14) | Path cell of a proposed row `cell('—', 'small muted')`; title and search unchanged | `drawRows`. C5; N6; B5 | Met |
| FR-07 (866 F-01) | `body.stack aside` lower bound `var(--chmin)`, a measured px value stated in report §2.0; collapsed rules unchanged | `--chmin:52px` (D-02); `max(var(--chmin),min(…))`. C4, 866_t1; B7 | Met; see F-05 |
| FR-08 (347c1afe F-01, F-02) | `hadFocus` before `syncSend`; focus after `syncSend` in `finally` when enabled; picker statement checked verbatim; focus call checked | Handler and R1 as specified. N7, N8; B11 | Met |
| FR-09 (94f50b11 P4, O-09; 347c1afe O-05) | Regenerate and Send rejection disabled with the reason as title while `state.unavailable`; enabled in a view drawn after a usable model; Enter does nothing while disabled; Dashboard error branch returns when not active | `regenerateAction`, `proposalActions`, `renderPickers` before `renderEvents` (D-05); `refresh` error branch. C6, C7; N9, N10, N12, N13, N14; B12, B16 | Met |
| FR-10 (94f50b11 O-06) | `state.modelError` holds the session id of a picker `Model: ` error; `renderView` of that session without a running reply clears it; every clear of `composerErr` resets it | As specified, with `modelError` set after the reload (D-04). C7; N15, N16, N17; B13 to B15 | Met for the 409 case; see F-03 |
| FR-11 (design v1.12) | design_text (a) to (e) exactly, first commit `docs(dev): design-7d400678 v1.12 (layout and display)` | `2df4752` changes only `design-7d400678-web-gui.md`; the five edits equal the prompt's text | Met |

- **M5:** closed. Accept is filled, the heading's Accept, Edit and Reject stay in view at every scroll position, and Save and Cancel stay at the bottom of the details while their editor is in view (B1 to B4).
- **L-09, L-12, L-14, audit-866fc4ca F-01, audit-347c1afe F-01, F-02 and O-05, audit-94f50b11 P4 and O-09 (chat):** closed (B5 to B7, B11, B12, B16 to B18; N8).
- **audit-94f50b11 O-06:** closed for the 409 case (B13). F-03 describes the 400 case.
- **L-13:** not closed. F-01 gives a likely mechanism.

### 3.2 Deviations

| Deviation | Claim | Check | Result |
|---|---|---|---|
| D-01 | A second rule `.mact button.b.p:disabled{opacity:.5}`, because `.mact button.b.p` (0,3,1) outranks `button.b:disabled` (0,2,1) | Specificities as stated. Without the rule a disabled primary button would be drawn at opacity 1 against the prompt's "keeps the existing `button.b:disabled` opacity". N22 is killed by C4 | Justified; meets the prompt's stated intent |
| D-02 | `--chmin` 52 px (aside top border 1 + divider 6 + `.chead` 44.39 with its border), not 45 | B7: at 1280x250 the region is 52 px; `.chead` 205–249.4, `#chatToggle` 215–238.4; at 98 px high still in view. With 45 the bottom 7 px of the head would be cut. Value stated in report §2.0 | Justified. The value is measured with Linux fonts (O-03); N19 survives (F-05) |
| D-03 | L-13 did not reproduce; no change for FR-05 | B8 confirms the scroll ranges reach their end in 108 wheel-scrolled cases. B9 shows that the sticky heading can cover the whole details area. Scrolling then shows no content, which matches "the details area cannot be scrolled" | Allowed by the prompt; the cause analysis is incomplete (F-01) |
| D-04 | `state.modelError` set after the handler's `loadSession()`, so that the reload's render keeps a 400 error visible | True when that render runs at once (B14: kept 3 s). The error is then cleared by the next render of the session, which need not follow a reply (B14: a title change clears it). When the reload's render is deferred by `interacting()`, the deferred render clears it at the release (B15). At `9ad6a95` the error stayed in both cases | Justified against the prompt's literal FR-10, which would clear the error at once. The residue is F-03 |
| D-05 | `renderPickers()` before `renderEvents` so that `state.unavailable` is current for the actions | `renderPickers` reads only `state.view.session`, `state.models` and `state.profiles`; `renderEvents` and the pending-reply lines do not change them. B12: the first view after a usable model is chosen draws both actions enabled | Justified |

### 3.3 Security and Other Constraints

- **Server:** no new route. `GET /api/dashboard/` gains the optional `git.error` key (C3). `git_info` runs the same fixed `git rev-parse` command; no text from the browser reaches a command.
- **Front end:**
  - The lines added under `ai/webui/` contain no `innerHTML`, no inline style or script, and no external URL.
  - The git error and the titles are set through `el()` (textContent) and the `title` property.
- **Docstrings and comments:** each changed file's header comment or module docstring names change-9796bd57. Each changed function, rule and listener names change-9796bd57 and its FR. The new test module's docstring names change-9796bd57.
- **Observations in report §6.0:** one line each, with the live-check items (a) to (j).

### 3.4 Scenarios Examined in the Browser

| Probe | Steps | `6088b71` | `9ad6a95` | Result |
|---|---|---|---|---|
| B1 (M5 a) | Documents, a pending proposal of a new document | Accept `rgb(10, 100, 216)`, opacity 1, text white; Edit transparent, opacity .75 (unchanged); chat card Accept still filled | Accept transparent, opacity .75 | Fixed |
| B2 (M5 b) | Details 130 px (default share 0.6); scrolled to the top and to the end (3484 + 130 = 3614) | Accept, Edit, Reject in `.dhead` and in view at both | In the card; not in view at either position | Fixed |
| B3 (M5 c) | Edit on the proposal (editor 1018 px); 10 px steps | 110 positions with the editor in view: Save and Cancel in view at 103; at 7 the row is partly cut where only the top edge of the editor shows (report §6.0). Save: the new proposal is selected, no error | Save and Cancel out of view at 96 of 104 positions | Fixed |
| B4 (M5 c) | Edit directly on a group of the accepted document, text area 30 rows | 63 positions; 0 out of view; 8 partly cut at the editor's edge. Save: `Edited directly: …` | — | Fixed |
| B5 (L-14) | The proposed row | Path `—` | Path `New issue.` (the summary) | Fixed |
| B6 (L-12) | Accept a proposal titled `Update configuration section in the readme file` | `issue-608c010c-update-configuration-section-in-the.md` | — (C1 and N1 cover the old cut) | Fixed |
| B7 (866 F-01) | Over/under; chat shares 0.15, 0.6, 0.85; 1280x900 to 1280x98, 800x250, 500x250, 360x200 (30 cases) | Chat region 52 px at and below 306 px; `#chatToggle` in view in all 30; the toggle collapses (34.4 px, `Chat ▴`) and opens (52 px, `Hide ▾`) at 1280x250 | Region 1 px at and below 306 px; head and toggle below the viewport in all 27 such cases | Fixed |
| B8 (FR-05) | Chat at 0.85; 1440x900, 1280x720, 1440x600, 1280x500, 1280x420, 1280x360; Documents with a document (all groups open), Documents with a proposal, Work items; divider 0.15, 0.45, 0.85; 80 wheel steps over each area (108 cases) | Every list and details area reaches its end (gap 0; Work items list 1 px, its table ending 12.5 px inside); each ends 18 px above `main`'s bottom | — | No scroll-range defect |
| B9 (L-13 candidate) | 1440x900, chat shares 0.6 and 0.85, divider 0.45 to 0.85; details scrolled in 20 px steps; pixels of content (not `.dhead`) at a column of the details area | Proposal heading 64 px. Chat 0.85: content visible ≤ 2 px at every step from divider 0.6; chat 0.6: from 0.75. Document heading 35 px: the same at 0.85 (both shares) | Proposal heading 34 px: content visible at every step up to 0.75; the same document and Work items results at 0.85 | Pre-existing at 0.85; extended by FR-02 for proposals (F-01) |
| B10 (F-02) | Details scrolled to the end; Reject in the heading; Send rejection with an empty reason | `Give a reason.` written in the card at −3129 px (details at 240–370); focus in the reason field | — | F-02 |
| B11 (347c1afe F-01) | Picker focused; type-ahead `o`, then `p` | Focus on the picker during and after the save; the second key changes the model again | Focus moves to `BODY`; the second key does nothing | Fixed |
| B12 (P4, O-09) | Session model `ant/ant-model`; reload; Reject on the chat card, reason, Enter; then `local/planner-model` chosen | Regenerate and Send rejection disabled, title `The session's model is unavailable: no key for ant`; Enter leaves the card pending; after the choice both enabled, no title | Both enabled; Enter records the rejection (card `rejected`) and the reply fails with 400 | Fixed |
| B13 (O-06) | Reply held; Send; picker changed during the reply; reply released | `Model: session project: a reply is running`, then empty after the reply ends | The error stays | Fixed |
| B14 (planner note) | Settings post refused with 400 by routing; no reply | Error shown and kept 3 s; a rename of the session (control port, an unrelated change) clears it | Kept after the rename | F-03 |
| B15 (planner note) | As B14 with the mouse button held down on the page during the change; then released | Kept while held (no render); cleared at the release (the deferred render) | Kept after the release | F-03 |
| B16 (347c1afe O-05) | Documents; Dashboard clicked with the dashboard request delayed 1.5 s and refused with 500; Documents clicked 0.3 s later | Heading `Documents`, nav `Documents`, no error drawn | Heading `Dashboard` with `Dashboard could not be loaded: boom`, nav `Documents` | Fixed |
| B17 (L-09) | Server with `git_info` returning an error | Git card `Git unavailable: fatal: detected dubious ownership in repository at '/x'`, class `err` | `Not a git repository` | Fixed |
| B18 (L-09, real git) | `git_info` on a repository owned by `nobody`; outside git; with `PATH` without git | `error: fatal: detected dubious ownership in repository at '…/gd/repo'`; no error; `error: git could not be run` | No error key in all three | Fixed |

- **Console:** at `6088b71` only the responses the probes provoke (the 409 of B13, the routed 400 and 500), and in O-05's probe one 400. No other message.
- **Harness validity:** the `9ad6a95` column reproduces M5, L-09, L-14, audit-866fc4ca F-01, audit-347c1afe F-01 (A4) and O-05, and audit-94f50b11 P4, O-06 and O-09. The `6088b71` results therefore come from the change, not the harness.
- **Session handling:** the `ant` session model was set through the session store, as the report did. The server refuses it through the settings route.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `6088b71` tree. The full offline suite ran on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| N1 | `slug` back to `text = text[:SLUG_CHARS]` | 1 failed, 1300 passed | C1 | same |
| N2 | `git_info` without the `not a git repository` test | 3 failed, 1298 passed | C2 outside git, C2 other failure, `test_t7_not_a_git_repository` | same |
| N3 | `git_info` returns no error for other failures | 1 failed, 1300 passed | C2 other failure | same |
| N4 | `.msg.prop .mact button.p` in place of `.mact button.b.p` | 1 failed, 1300 passed | C4 | same |
| N5 | the sticky editor rule removed | 1 failed, 1300 passed | C4 | same |
| N6 | the Path cell shows `p.summary` again | 1 failed, 1300 passed | C5 | same |
| N7 | the focus restore removed | 2 failed, 1299 passed | R1, C7 | same |
| N8 | the picker statement with `&&` | 1 failed, 1300 passed | R1 | same |
| N9 | Regenerate's `b.disabled = true;` removed | 1 failed, 1300 passed | C7 | same |
| N10 | the Dashboard active check removed | 1 failed, 1300 passed | C6 | same |
| N11 | the heading rows back in the card (`dhead.append(h2)`, `card.append(...tools.head, ...tools.body)`) | 1 failed, 1300 passed | C5 | — |
| N12 | `sendReject.disabled = true;` removed | 1 failed, 1300 passed | C7 | — |
| N13 | the Enter guard removed (`sendReject.click();`) | 1 failed, 1300 passed | C7 | — |
| N14 | `renderPickers()` after the events again (before `syncSend`) | 1 failed, 1300 passed | C7 | — |
| N15 | the clearing of the `Model: ` text in `renderView` removed | 1 failed, 1300 passed | C7 | — |
| N16 | `&& !v.reply` removed from the clearing condition | 1 failed, 1300 passed | C7 | — |
| N17 | `state.modelError = id` set in the `catch` (the prompt's literal FR-10) | 1 failed, 1300 passed | C7 | — |
| N18 | the 200-character limit removed | 1 failed, 1300 passed | C2 other failure | — |
| N19 | `--chmin:52px` → `--chmin:45px` | 1301 passed | none | — |
| N20 | `text[SLUG_CHARS] != "-" and` removed (always cut back) | 1 failed, 1300 passed | C1 | — |
| N21 | `stderr.lower()` → `stderr` | 1 failed, 1300 passed | C2 other failure | — |
| N22 | `.mact button.b.p:disabled{opacity:.5}` removed | 1 failed, 1300 passed | C4 | — |

- N1 to N10, the prompt's mutations, each fail their target tests, with the same failing sets as report §3.0.
- Of the twelve additional mutations, eleven are killed.
- N19 survives (F-05). C4 checks only that `--chmin` is a positive px value. With 45 px the lowest 7 px of the head are cut at small heights (D-02).
- No test checks the coverage of F-01 or the error placement of F-02. Static checks cannot express either.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `9ad6a95` (baseline) | 1291 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `6088b71` (after) | 1301 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the same as the report. 1301 = 1291 + 10 (C1, four C2 tests, C3 to C7).
- **Skips:** the four are the report's: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).
- **Linter warnings:** identical at both commits (missing `metadata.schema_type` in three designs; one anchor in design-eb782f83).

### 5.2 Changed Existing Assertions

| File:line at `6088b71` (at `9ad6a95`) | Test | Change | Permission | Result |
|---|---|---|---|---|
| `tests/webui/test_webui_interaction.py:348` (347) | `test_t8_docs_js` | `…RUNNING_NOTICE[^}]*return box;` → `…return \{ head: \[[^\]]*RUNNING_NOTICE[^\]]*\], body:` | A static check of `docs/screen.js` whose text FR-02 changes. Intent kept: a running proposal shows the notice in place of the actions | Permitted |
| `tests/webui/test_webui_interaction.py:439–440` (437–438) | `test_r1_chat_js_bodies` | two operand checks → the verbatim statement | Named by FR-08 | Permitted |
| `tests/webui/test_webui_interaction.py:453–454` (450) | `test_r1_chat_js_bodies` | the `finally` pattern extended by the focus line | A static check of `chat.js` whose text FR-08 changes. It also serves as FR-08's required check of `modelSel.focus()` after `syncSend();`. The prompt asked for an added check; the extension is equivalent and stricter | Permitted |
| `tests/webui/test_webui_screens.py:305` (304) | `test_866_t1_context_panel_minimum` | `max(0px,min(` → `max(var(--chmin),min(` | A static check of `app.css` whose text FR-07 changes. Intent kept: the share and the `--ctxmin` bound are still checked | Permitted |

- `git diff 9ad6a95 6088b71 -- tests/` removes exactly these five lines (the `9ad6a95` side of the four rows). Everything else is added.
- The line numbers and reasons equal report §2.0.

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `2df4752` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `831b7a9` fix(webui) | `ai/webui/static/app.css`, `chat.js`; `ai/webui/src/plugins/docs/screen.js`, `dashboard/screen.js`; `ai/webui/src/services/status.py`, `writer.py` |
| `95897a4` test(webui) | `tests/webui/test_webui_layout_display.py` (new), `test_webui_interaction.py`, `test_webui_screens.py` |
| `9ee202c` test(webui) | `tests/webui/test_webui_layout_display.py` |
| `6088b71` docs(dev) | `dev/reports/report-9796bd57-webui-layout-display.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 9ad6a95 6088b71` touches twelve paths. All are in `deliverable.files`, plus the prompt move. `split.js` and `items/screen.js` are unchanged, as FR-05's outcome requires.
- No other design, governance file, template, checker, README, `dev/task.md` or other document was changed.
- The commit types follow the deliverable. The design commit is first, with the required message.
- The issue (`open`) and change (`approved`) documents were left active.
- `claude/relaxed-pascal-rlzjuw` is on `origin` at `6088b71`, which is `origin/main` (fast-forward). The session did not merge it.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

- **F-01: The sticky details heading can cover the whole details area.**
  - **Location:** `ai/webui/static/app.css` `.dhead{position:sticky;top:0;…}` together with `.fill.split>.details`. `ai/webui/src/plugins/docs/screen.js` `drawProposed` (`dhead.append(h2, ...tools.head)`).
  - **Defect:**
    - When the details area's client height is near or below the heading's height, the sticky heading occupies all of it. The content scrolls beneath it and never comes into view.
    - The scroll range still reaches its end, so the report's FR-05 measurement (scrollTop + clientHeight = scrollHeight) passes.
    - FR-02 raises the proposal heading from 34 to 64 px, so the effect starts at lower divider positions.
  - **Evidence:** B9 (1440x900).
    - **Chat at 0.85 (its maximum):** a proposal shows at most 2 px of content at every scroll step from divider 0.6. At `9ad6a95` it showed 27 px at 0.6 and 5 px at 0.75.
    - **Chat at 0.6 (the default):** the same from divider 0.75.
    - **Documents and Work items with a 35 px heading:** at divider 0.85 with the chat at 0.85, the content is never visible, at both commits.
  - **Relation to L-13:** L-13 reads "Over/under with the chat at maximum: the details area cannot be scrolled", from Safari with a short window. With the chat at its maximum the context panel is 260 px at any window height above 306 px (B8). A details area of 23 to 40 px then sits under a 35 px heading. Scrolling it changes nothing visible. This matches the report. It is an inference, not a reproduction of the operator's case; Safari's font metrics would make the heading higher still.
  - **Effect:** proposal content and document details cannot be read at reachable divider positions. The workaround is to move the divider. FR-05's purpose (every part reachable at every divider position) is not met, and D-03's "cause not established" stands on the scroll range alone.
  - **Criterion affected:** FR-05 in substance; FR-02 enlarges the affected range for proposals (a regression at divider 0.6 and 0.75 with the chat at its maximum).
  - **Remedy (for the planner):** keep a minimum share of the details area below the heading. Options: let the heading stop being sticky when the details area is low (a container query on `.fill`, as change-b93e1a9b FR-13 does for margins). Or give `.fill.split>.details` a minimum height of the heading plus some content, clamping the divider. Or keep only the action row sticky in a low area.
  - **Disposition (P02.11):** medium. One remediation round for change-9796bd57, with an operator live check of L-13 in Safari first, to confirm the mechanism.

### 6.4 Low

- **F-02: The error of an action in the details heading is written out of view.**
  - **Location:** `ai/webui/src/plugins/docs/screen.js` `proposalTools` (`err`, `resultNote(key)` in `body`); `drawProposed`.
  - **Defect:** the action and reason rows moved to the sticky heading. Their error element and the result notes stay in the card at the top of the scrolled content, as the prompt specifies.
  - **Evidence:** B10. With the details scrolled to the end, Send rejection with an empty reason writes `Give a reason.` at −3129 px while the details area is at 240–370 px. The operator sees no response. The same applies to a refused Accept or rejection (`notes`), written into the card by `resultNote`.
  - **Effect:** a failed decision looks like an ignored click, unless the operator scrolls to the top. No decision is lost.
  - **Criterion affected:** none in letter. FR-02 places the error in the card; the consequence was not addressed.
  - **Remedy (for the planner):** put `err` and the result notes in `head` as well, below the rows, or scroll the card's error into view when it is set.
  - **Disposition (P02.11):** low; with F-01 in the remediation round, or in the task register.
- **F-03: A refused model change's error is cleared by an unrelated render.**
  - **Location:** `ai/webui/static/chat.js` the picker handler (`if (failed) state.modelError = id;`) and `renderView` (FR-10 clearing).
  - **Defect:**
    - `state.modelError` is set for every refusal, also when no reply runs.
    - `renderView` then clears the `Model: ` error at the next render of the session without a reply, whatever caused it.
    - When `interacting()` deferred the reload's render (a held pointer, a press whose release the document missed, or a running busy action), that deferred render runs after `modelError` was set and clears the error at once.
  - **Evidence:**
    - B14: a 400 error stays 3 s, then a rename of the session clears it.
    - B15: with the mouse button held during the change, the error is cleared at the release.
    - At `9ad6a95` the error stayed in both cases.
    - On macOS a click on a native select popup can leave the press open until the next pointer move (audit-94f50b11 O-07); there the error may vanish at the next mouse move (inference, not checked).
  - **Effect:** the reason a model change was refused can disappear before it is read. The picker returns to the session's model, so the state stays correct; no change is dropped silently in the sense of FR-01 of change-347c1afe, but the message is.
  - **Criterion affected:** none of FR-10 in letter (the prompt's FR-10 would clear even sooner, D-04). The planner's note on D-04 is correct; this finding adds the deferred case.
  - **Remedy (for the planner):** record the running reply with the error (`state.modelError = {id, reply: state.view && state.view.reply}`) only when a reply was running, and clear only in a render whose view has no reply after one with that reply. A refusal without a reply then keeps its error until the next action, as at `9ad6a95`.
  - **Disposition (P02.11):** low; in the remediation round or in the task register.

### 6.5 Info

- **F-04: FR-03's test for a missing repository depends on the locale.**
  - **Location:** `ai/webui/src/services/status.py` `git_info`; `services/items.py` `run_git` (no locale set).
  - **Defect:** git translates `not a git repository` through gettext. Under a non-English locale with git's translations installed, a missing repository would be shown as `Git unavailable: <translated message>`.
  - **Evidence:** inference from git's message catalogue. Not reproduced: the container has no git translations. Confidence moderate; it can be checked with `LANGUAGE=de git rev-parse --is-inside-work-tree` outside a repository on a machine with Homebrew git.
  - **Remedy (for the planner):** run that call with `LC_ALL=C` (or `LANGUAGE=C`), or test the exit status 128 together with the text.
  - **Disposition (P02.11):** info; no work required for closure.
- **F-05: N19 survives.**
  - **Location:** `tests/webui/test_webui_layout_display.py` `test_c4_app_css` (`int(m.group(1)) > 0`).
  - **Defect:** any positive `--chmin` passes. N19 (45 px, the prompt's literal definition) cuts the lowest 7 px of the head (D-02).
  - **Remedy (for the planner):** assert the value, or at least 52 px, with the reason in a comment.
  - **Disposition (P02.11):** info (surviving mutation); no work required for closure.

**Considered and not a finding**

- **Sticky editor row partly cut at the editor's top edge:** at 7 of 110 positions (B3) and 8 of 63 (B4) the row extends up to 6 px beyond the details area. Sticky positioning keeps the row inside its editor. Report §6.0 records it.
- **Primary buttons lose their hover border:** `.mact button.b.p` outranks the `.mact button.b:hover` border colour at the same specificity by order. As on chat proposal cards before the change; the fill itself marks them.
- **A refused model change after a session switch:** the error is shown under the newly opened session and is not cleared by a render, as before the change (`modelError` names the old session). Pre-existing.
- **Documents' Send rejection with an unusable model:** see O-05.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists its own commit as "(the commit adding this report)", not `6088b71`. A commit cannot contain its own hash.
- **O-02:** change-9796bd57 is v1.0 with status `approved`, and issue-9796bd57 is `open`, as the deliverable requires. The solax-modbus live check is not yet recorded.
- **O-03:** `--chmin` (52 px) and the heading heights were measured with the container's fonts. With macOS system fonts `.chead` may be higher; then part of its bottom border would be cut at the lowest heights. Live check item (f) covers it.
- **O-04:** this audit ran on Linux as root. The four environment skips of the report also occur here.
- **O-05:** in Documents, Send rejection is not disabled for an unusable session model. At `6088b71` the rejection is recorded (`decision rejected`) and the planner's reply fails with 400, as audit-94f50b11 O-09 described for the chat. FR-09 names only the chat. This is outside the change's scope.
- **O-06:** `test_866_t1_context_panel_minimum`'s docstring still says "never below 0" (report §6.0).
- **O-07:** B8 to B10 used Chromium only. Whether L-13 in Safari is F-01's mechanism is a live check item.
- **O-08:** the session's branch `claude/relaxed-pascal-rlzjuw` is still on `origin` at `6088b71`, which is `origin/main`.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-9796bd57"
  title: "Verification audit — change-9796bd57 web GUI layout and display (increment 3, change C)"
  date: "2026-12-12"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/static/ (app.css, chat.js), ai/webui/src/plugins/ (docs, dashboard screen.js), ai/webui/src/services/ (status.py, writer.py), tests/webui/ (test_webui_layout_display.py and the changed assertions), dev/design/design-7d400678 v1.12 (9ad6a95..6088b71; change-9796bd57)"
  criteria:
    - "prompt-9796bd57 FR-01 to FR-11, test cases C1 to C9 and success criteria; change-9796bd57 rational.requirements FR-01 to FR-10"
    - "closure of M5, L-09, L-12, L-13, L-14, audit-866fc4ca F-01, audit-347c1afe F-01, F-02, O-05, audit-94f50b11 P4, O-06, O-09"
    - "deviations D-01 to D-05 of report-9796bd57 and the planner note on D-04"
    - "changed existing assertions against the prompt's constraints"
    - "mutations N1 to N10, and N11 to N22, against the full offline suite"
    - "regressions: full suite at 9ad6a95 and 6088b71; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "defects introduced on lines changed by 9ad6a95..6088b71"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1), except O-05"
    - "Pre-existing defects (recorded under observations only)"
    - "Browsers other than Chromium; macOS fonts and native menus (not available headless)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium:
    - location: "ai/webui/static/app.css .dhead (sticky) with .fill.split>.details; ai/webui/src/plugins/docs/screen.js drawProposed"
      description: "F-01: the sticky details heading can cover the whole details area, so scrolling shows no content; with the chat at its maximum from divider 0.6 for proposals (64 px heading after FR-02) and at 0.85 for documents and work items; likely cause of L-13, which FR-05 recorded as not reproducible on the scroll range alone"
  low:
    - location: "ai/webui/src/plugins/docs/screen.js proposalTools (err, resultNote in body)"
      description: "F-02: the error of Accept, Reject or Send rejection in the sticky heading is written into the card, out of view when the details are scrolled"
    - location: "ai/webui/static/chat.js modelSel change handler and renderView (FR-10)"
      description: "F-03: a 'Model: ' error of a refusal without a running reply is cleared by the next render of the session for any reason, and at once at the end of an interaction that deferred the reload's render (regression against 9ad6a95)"
  info:
    - location: "ai/webui/src/services/status.py git_info; services/items.py run_git"
      description: "F-04: the 'not a git repository' test depends on git's message locale (inference)"
    - location: "tests/webui/test_webui_layout_display.py test_c4_app_css"
      description: "F-05: N19 (--chmin:45px) survives; C4 checks only a positive value"

observations:
  - "O-01: report §7.0 gives its own commit as '(the commit adding this report)', not 6088b71"
  - "O-02: change-9796bd57 v1.0 approved and issue open as the deliverable requires; the solax-modbus live check is not yet recorded"
  - "O-03: --chmin and heading heights measured with Linux fonts; macOS fonts may differ"
  - "O-04: Linux, run as root: the report's four environment skips also skipped here"
  - "O-05: Documents' Send rejection is not disabled for an unusable session model; the rejection is recorded and the reply fails with 400; outside FR-09's chat scope"
  - "O-06: test_866_t1_context_panel_minimum's docstring still says 'never below 0'"
  - "O-07: Chromium only; whether Safari's L-13 is F-01's mechanism is a live check item"
  - "O-08: branch claude/relaxed-pascal-rlzjuw (6088b71) is on origin; 6088b71 is origin/main"

metrics:
  items_audited: 18
  findings_total: 5
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 2
    info: 2

recommendations:
  - "F-01 (medium): one remediation round for change-9796bd57 that keeps content visible below the sticky heading at every divider position (for example a container query that drops stickiness or limits the heading in a low details area, or a minimum details height); confirm the mechanism of L-13 in Safari first"
  - "F-02 (low): place the heading actions' error and result notes in the heading, or bring them into view"
  - "F-03 (low): keep a refusal's 'Model: ' error unless it was refused while a reply ran, and clear only after that reply ended"
  - "F-04 (info): run the rev-parse call of git_info with LC_ALL=C"
  - "F-05 (info): assert the --chmin value in C4"
  - "Then close change-9796bd57 with issue-9796bd57, prompt-9796bd57 (closed), report-9796bd57 and this audit, after the operator's solax-modbus live check"

traceability:
  design_refs:
    - "design-7d400678 v1.12 §7.2, §7.3, §7.7"
  issue_refs:
    - "issue-9796bd57"
  related_audits:
    - { audit_ref: "audit-347c1afe", relationship: "F-01, F-02, O-05 verified closed" }
    - { audit_ref: "audit-94f50b11", relationship: "P4, O-06, O-09 verified closed in the chat" }
    - { audit_ref: "audit-866fc4ca", relationship: "F-01 verified closed" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 9ad6a95 1291 passed, 4 skipped; 6088b71 1301 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. N1 to N10 each killed by their target tests; of N11 to N22, eleven killed, N19 survives (F-05). Browser probes (headless Chromium), each also run at 9ad6a95, which reproduces the audited defects: primary buttons filled; proposal actions in the sticky heading and editor actions sticky; Path '—'; whole-word file name on Accept; chat head in view down to 98 px; scroll ranges reach their end in 108 wheel cases; the sticky heading covers the details at reachable divider positions (F-01); a heading action's error out of view (F-02); picker keeps focus; Regenerate and Send rejection disabled for an unusable model; the 409 error cleared after the reply; a 400 error cleared by an unrelated render or at the end of an interaction (F-03); the Dashboard error branch keeps another screen; the Git card names git's error; git_info on a real dubious-ownership repository and without git."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial verification audit of change-9796bd57"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-9796bd57:**
  - FR-01 to FR-04 and FR-06 to FR-11 are met. The items they address are closed in Chromium (§3.1, §3.4).
  - Every success criterion that can be checked offline is met:
    - C1 to C9 pass, and N1 to N10 each fail their test.
    - There is no failure in the suite. The four changed assertions are permitted. Both checkers report 0 errors.
    - The scope is limited to `deliverable.files` and the prompt move. The branch was pushed, not merged by the session. Report §7.0 lists the branch, the starting commit and every hash but its own (O-01).
  - FR-05 was recorded as not reproducible, which the prompt allows, but F-01 shows a mechanism the probes of the report did not measure. L-13 is therefore not closed.
  - D-01, D-02, D-03 and D-05 are justified; D-04 is justified with the residue F-03 (§3.2).
- **Planner actions:**
  - Dispose of F-01 (medium). Recommended: one remediation round of change-9796bd57 (P02.11). First let the operator check L-13 in Safari for the mechanism: with the chat at its maximum, does the details area show only its heading?
  - Dispose of F-02 and F-03 (low), in the same round or in the task register.
  - Optionally F-04 and F-05 (info), and O-05 in the task register for the next approval or Documents change.
  - Record the operator's solax-modbus live check, then close change-9796bd57 with issue-9796bd57, report-9796bd57 and this audit, and update the `dev/task.md` row for increment 3.
- **Operator check (solax-modbus):** report §6.0 (a) to (j), and in addition:
  - (e) with the chat at its maximum and the divider towards the list, in Safari and Chrome: note whether only the details heading shows (F-01);
  - after (a): scroll a proposal's details down and press Send rejection with an empty reason; note whether a message appears (F-02);
  - (i) also with a model change refused without a reply (for example a model removed from the configuration before choosing it): note whether the error stays until you act (F-03).
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial verification audit of change-9796bd57 |

---

Copyright (c) 2026 William Watson. MIT License.
