# Verification Audit — List and Details Split (change-7517d2b2) and Its Remediation Round (change-ea3a0388)

Created: 2026 December 4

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

- **Subject:** change-7517d2b2 and its remediation round change-ea3a0388 (governance P02.11).
  - change-7517d2b2: issue-7517d2b2 v1.1, change-7517d2b2 v1.3, prompt-7517d2b2 (closed), report-7517d2b2 v1.0, audit-7517d2b2 v1.0. Implementation commits `487a70c` (fix(webui)) and `129312e` (test); report and prompt move `7b1ae0b`.
  - change-ea3a0388: issue-ea3a0388 v1.0, change-ea3a0388 v1.0, prompt-ea3a0388 (closed), report-ea3a0388 v1.0. Triple `a5ad8b8`; implementation commits `fe46368` (fix(webui)) and `da523f7` (test); report and prompt move `fbe2ed3`; report hash entry `f252a56`.
  - Range audited: `20a094d..f252a56`. History on `main` is linear (fast-forward); `f252a56` is the merge of change-ea3a0388 on `main`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session implemented neither change. It treated the documents named above as claims, and it changed no source, test or governance file.
- **Verdict:**
  - prompt-7517d2b2 FR-01 to FR-04 and prompt-ea3a0388 FR-01 and FR-02 are implemented. T1 to T4 (7517d2b2) and T1, T2 (ea3a0388) are present and pass.
  - audit-7517d2b2 F-01 is resolved. Its before-state reproduces at `a5ad8b8` (panel scroll range 20 px, last row 5.8 px below the list's visible bottom). At `f252a56` the panel has no scroll range and the last row ends 12.6 px inside the list's visible bottom (§3.4).
  - M1 to M3 of prompt-7517d2b2 and M1 of prompt-ea3a0388 were re-run against the full offline suite. Each is killed by its named test (§4.0).
  - Suite: `20a094d` 1080 passed, 4 skipped; `a5ad8b8` 1085 passed, 4 skipped; `f252a56` 1087 passed, 4 skipped. Both checkers on `dev/`: 0 errors, the same 4 linter warnings as both reports.
  - The measurement matrix of report-ea3a0388 §3.0 was repeated in full (64 cells, scale 1; 64 cells, scale 2 with Documents groups expanded; 64 cells, scale 1 with groups expanded). FR-01 and FR-02 hold in every cell, with no console message. All 32 Work items cells equal the report to 0.1 px. Documents cells differ only in last-row and last-card positions (0.1 to 1.1 px, and one cell where this fixture's document fills the details area), because the fixture content differs; no verdict differs (§3.4).
  - Implementation paths are limited to both prompts' `deliverable.files` and prompt moves (§5.2).
  - **Findings:** one low finding, F-01. Below the 900 px window of the validation matrix, with the chat divider at its 0.85 maximum and a row selected, a fill screen still extends below the context panel, which does not scroll. At a 1440 × 700 window the Work items details area ends 1.4 px below the panel; at 1440 × 650 the last details card ends 6.8 px below the details area's visible bottom and cannot be scrolled into view. Before change-7517d2b2 the panel scrolled to reveal it. This is a regression outside the measured window, on the changed lines `main:has(> .fill){…overflow:hidden}` and `.fill.split>.details{…padding-bottom:2px}` (§6.4).
- **Recommendation:** P02.11 allows one remediation round per change, and change-ea3a0388 is that round. F-01 is an other-low finding remaining after it: it is recorded in `dev/task.md` as deferred and does not hold either change open. Both changes can close (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Confirmed the repository: `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/ecstatic-goodall-gu50cw`, at `f252a56` when the audit started.
- Read governance P02.10 and P02.11; the claim documents of both changes in `dev/issue/`, `dev/change/`, `dev/prompt/closed/` and `dev/reports/`; `dev/audit/audit-7517d2b2-verification-2026-12-04.md`; and the `dev/task.md` row `7d400678`.
- Installed dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` (Python 3.13.18, aiohttp 3.14.5, Linux, root).
- Ran `python3 -m pytest tests/engine tests/webui tests/core -q` at `f252a56` (the checkout) and at detached worktrees of `20a094d` and `a5ad8b8`. Ran `python3 ai/engine/src/linter.py dev` and `python3 ai/engine/src/protocol_checker.py dev`.
- Read `git diff 20a094d..f252a56 -- ai tests` line by line against both prompts, with the surrounding rules of `app.css` and the call sites in both screens. Listed every commit's files.
- Applied the four mutations to the working tree one at a time, ran the full offline suite on each, and restored the files with `git checkout -- ai` (§4.0).
- Browser measurement (headless Chromium, Playwright 1.63.0; scripts in the session scratchpad, not committed):
  - Fixture: a git project with the repository's governance model linked in and 60 open issue documents (`issue-a0000000` to `issue-a000003b`), each with five top-level groups after `issue_info`, so 60 work items and 60 documents. Served by `server.create_app` on 127.0.0.1, one server each for `f252a56` (after), `a5ad8b8` (before-state of audit-7517d2b2 F-01) and `20a094d` (before change-7517d2b2).
  - The method of report-ea3a0388 §3.1: window 1440 × 900; light and dark; chat share and layout through `localStorage['aigo.shell']`, list share through `localStorage['aigo.split.<key>']`, then a reload; selection by Enter on row 31; panel content bottom = bottom of `main` minus its bottom padding; FR-01 holds when every part ends at or above it; FR-02 after scrolling the list and the details area to `scrollHeight`, against the scroll area's padding-box bottom limited by the bottom of `main`, with no tolerance. The last card is the lowest `.card` in the details area.
  - One matrix run aborted once because the screen root was not yet present when the page was read; the repeated run completed. No other run was affected.
  - Changed-line probes: the prompt-7517d2b2 measurement at the default chat share 0.6 and list share 0.45; the Dashboard's `main`; and the over/under layout at chat 0.85 for window heights 800, 760, 720, 700, 680 and 650, with and without a selection, at `a5ad8b8` and `f252a56`.
- No exploratory mutation and no probe of code the changes did not alter was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 change-7517d2b2 (prompt-7517d2b2)

| FR | Requirement (abridged) | Evidence at `f252a56` | Result |
|---|---|---|---|
| FR-01 | When the screen root is a `fill` container, the screen is exactly as high as the context panel, and the panel does not scroll; only list and details scroll; both layouts, any chat divider position | `app.css:83` `main:has(> .fill){padding-bottom:18px;overflow:hidden}`. The audit-7517d2b2 F-01 gap (`.fill>.tscroll{min-height:90px}`) is closed by `app.css:77` `min-height:0`. Browser, 1440 × 900: panel scroll range 0 in all 192 cells of §3.4 and at the default chat share in both layouts. Below 900 px, see F-01 | Met at the validation window; F-01 below it |
| FR-02 | `split.js` exports `splitPane(container, list, details, key)` with a hidden-when-empty 6 px `row-resize` divider, share 0.15–0.85, default 0.45, `'aigo.split.' + key` inside try/catch, arrow keys ±0.05; comment names change-7517d2b2 | `split.js` is unchanged since `487a70c` (`git diff a5ad8b8 f252a56 -- ai/webui/static/split.js` is empty). audit-7517d2b2 §3.1 verified it; T1 and M3 re-run here. The matrix exercised stored shares 0.15, 0.45 and 0.85 and the hidden divider with no selection | Met |
| FR-03 | Both screens use `splitPane` with keys `items` and `docs`; nothing else in the screens changes | `items/screen.js:16`, `:121`; `docs/screen.js:16`, `:116`. Neither screen changed after `487a70c`. Each screen's diff adds only the import, the call and one header comment line | Met |
| FR-04 | T1 to T4 added; docstrings name change-7517d2b2 | §3.3 | Met |

### 3.2 change-ea3a0388 (prompt-ea3a0388)

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | Measure the causes at the starting commit and record them; then every part of a fill screen ends at or above the panel's content bottom at any chat share and list share (0.15–0.85), both layouts, with and without a selection; the list may shrink to any height; the head stays visible; comment names change-ea3a0388 (audit-7517d2b2 F-01) | Report §1.0 and §3.2 record the cause (`min-height:90px`; 39.5 px head plus 90 px list against a 92.1 px panel content height). This audit's before-state at `a5ad8b8` reproduces the report's F-01 rows exactly (§3.4). `app.css:77` `.fill>.tscroll{flex:1 1 auto;min-height:0;overflow:auto}` with the comment at `:76` naming change-ea3a0388 (FR-01). Browser, 1440 × 900: FR-01 holds in all 192 cells. The head bottom is 103.5 in every cell. Below 900 px, see F-01 | Met at the validation window; F-01 below it |
| FR-02 | After scrolling each to its end, the last row and the last card (border included) are within their scroll area's visible box | `app.css:93` adds `padding-bottom:2px` to `.fill.split>.details`, comment at `:91-92` naming change-ea3a0388 (FR-02). Browser: FR-02 holds in all 192 cells. The smallest margin of a last card above its visible bottom is 1.6 px (scale 1), 1.7 px (scale 1, groups expanded) and 1.8 px (scale 2); at `a5ad8b8` the same check failed in 26 cells by details rounding alone, by up to 0.4 px | Met |

The report names the second change (`padding-bottom:2px`) as needed for FR-02, and the measurement supports it: at `a5ad8b8` the last card ended up to 0.4 px below the details area's visible bottom in this fixture; at `f252a56` it ends at least 1.6 px inside.

### 3.3 Test Cases

| Change | Test | Test function | Result |
|---|---|---|---|
| 7517d2b2 | T1 | `test_7517_t1_split_helper` | Present, pass |
| 7517d2b2 | T2 | `test_7517_t2_screens_use_split[items]`, `[docs]` | Present, pass |
| 7517d2b2 | T3 | `test_7517_t3_fill_screen_bounded` | Present, pass |
| 7517d2b2 | T4 | `test_t13_static_checks[static/split.js]` | Present, pass |
| ea3a0388 | T1 | `test_ea3_t1_list_shrinks`: every `min-height` in `.fill>.tscroll{…}` is `0` or `0px` | Present, pass |
| ea3a0388 | T2 | `test_ea3_t2_details_bottom_padding`: `.fill.split>.details{…}` has `padding-bottom` of at least 1 px | Present, pass |

- `da523f7` only adds lines. The one removed line in the range is the `SPLIT_JS` parametrisation in `129312e`, which prompt-7517d2b2 T4 requires. All other existing assertions, including `test_b82_t9_table_header_rule` and `test_7517_t3_fill_screen_bounded`, are unchanged and pass.
- The T1 regex of ea3a0388 matches `.fill>.tscroll{` only; `.fill.split>.tscroll{` does not match it, so the test reads the intended rule.
- prompt-ea3a0388 T2 asks for one static assertion per further changed fact, named in the report. The only further fact is the bottom padding; report §3.4 names T2 for it.

### 3.4 Measurement Matrix (report-ea3a0388 §3.0)

| Run | Build | Cells | FR-01 failures | FR-02 failures | Panel scroll range > 0 | Console messages |
|---|---|---|---|---|---|---|
| Scale 1 | `a5ad8b8` (before) | 64 | 4 | 30 | 4 | none |
| Scale 1 | `f252a56` | 64 | 0 | 0 | 0 | none |
| Scale 1, Documents groups expanded | `f252a56` | 64 | 0 | 0 | 0 | none |
| Scale 2, Documents groups expanded | `f252a56` | 64 | 0 | 0 | 0 | none |

- The four before-state FR-01 failures are exactly the report's: over/under, chat 0.85, no selection, both screens, both schemes. The other 26 FR-02 failures are details-area rounding; the report has 22 in its fixture. It states that the set varies with content.
- Background: light `rgb(255, 255, 255)`, dark `rgb(22, 22, 24)` in every run.

Before-state of audit-7517d2b2 F-01 at `a5ad8b8` (dark; light identical). The panel's scroll range is 20 px, as audit-7517d2b2 measured:

| Scheme | Screen | Layout | Chat | List share | Panel top / content bottom | Head | List | Note | Divider | Details | Last row / list visible bottom | Last card / details visible bottom | FR-01 | FR-02 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dark | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 193.5 | 201.5 | — | 201.5 | 179.9 / 174.1 | — | NO | NO |
| dark | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 193.5 | — | — | 193.5 | 179.9 / 174.1 | — | NO | NO |

Sample of 12 cells at `f252a56`, scale 1, including the F-01 state (first two rows). Column "Scale 2" gives the FR-01 and FR-02 result of the same cell at scale 2 with Documents groups expanded. Values marked ‡ differ from report-ea3a0388 §3.3; all others equal it:

| Scheme | Screen | Layout | Chat | List share | Panel top / content bottom | Head | List | Note | Divider | Details | Last row / list visible bottom | Last card / details visible bottom | FR-01 | FR-02 | Scale 2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dark | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 148.1 | 156.1 | — | 156.1 | 134.9 / 147.5 | — | yes | yes | yes |
| dark | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 156.1 | — | — | 156.1 | 142.9 / 155.5 | — | yes | yes | yes |
| light | Work items | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 208.8 | 216.8 | 228.8 | 753.9 | 194.9 / 207.5 | 605.7 / 753.8 | yes | yes | yes |
| light | Work items | over/under | 0.45 | 0.45 | 46 / 497.7 | 103.5 | 276 | 284 | 296 | 497.7 | 261.9 / 274.5 | 495.9 / 498 | yes | yes | yes |
| dark | Work items | over/under | 0.85 | 0.85 | 46 / 156.1 | 103.5 | 126.5 | 134.5 | 146.5 | 156.1 | 112.9 / 125.5 | 154.4 / 156.5 | yes | yes | yes |
| dark | Documents | over/under | 0.85 | 0.15 | 46 / 156.1 | 103.5 | 120.3 | — | 132.3 | 156.1 | 106.9 / 119.5 | 154.7‡ / 156.3 | yes | yes | yes |
| light | Documents | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 210 | — | 222 | 753.9 | 195.9 / 208.5 | 752.4‡ / 754 | yes | yes | yes |
| dark | Documents | over/under | 0.45 | 0.85 | 46 / 497.7 | 103.5 | 423.7 | — | 435.7 | 497.7 | 409.9 / 422.5 | 496 / 497.7 | yes | yes | yes |
| light | Work items | side by side | — | no selection | 46 / 882 | 103.5 | 874 | 882 | — | 882 | 859.7 / 872.5 | — | yes | yes | yes |
| dark | Work items | side by side | — | 0.45 | 46 / 882 | 103.5 | 449 | 457 | 469 | 882 | 434.7 / 447.5 | 871.2 / 882 | yes | yes | yes |
| light | Documents | side by side | — | 0.15 | 46 / 882 | 103.5 | 229.2 | — | 241.2 | 882 | 216.3‡ / 228.5 | 880.6‡ / 882.2 | yes | yes | yes |
| dark | Documents | side by side | — | 0.85 | 46 / 882 | 103.5 | 750.3 | — | 762.3 | 882 | 737.3‡ / 749.5 | 880.7‡ / 882.3 | yes | yes | yes |

- Full comparison of the 64 scale 1 cells: all 32 Work items cells equal the report in every column. 11 Documents cells per scheme differ, only in "Last row" (+0.4 px, side by side) and "Last card" (+0.1 to +1.1 px; one cell, side by side at list share 0.15, has 880.6 against the report's 770.5, because this fixture's document fills the details area). Panel, head, list, note, divider and details bottoms equal the report in every cell, and every FR-01 and FR-02 verdict is the same.
- prompt-7517d2b2 criterion at the default chat share 0.6 and list share 0.45, row 31 selected, dark: details top and height (ratio to panel) Work items over/under 244.4, 125.2 (0.367); Documents over/under 240, 129.6 (0.379); Work items side by side 475, 407 (0.477); Documents side by side 470.5, 411.5 (0.482). The panel has no scroll range. The criterion (details top inside the panel, height at least 25 %) is still met; the values are within 1 px of audit-7517d2b2 §3.3.

### 3.5 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| 7517d2b2: FR-01 to FR-04 implemented; T1 to T4 pass; M1 to M3 fail their tests | §3.1, §3.3, §4.0. FR-01 is now met at chat 0.85 without a selection | Met (F-01 below the validation window) |
| 7517d2b2: full suite no failures beyond the baseline; existing assertions unchanged | §5.1, §3.3 | Met |
| 7517d2b2: browser measurement recorded and meeting the stated values | audit-7517d2b2 §3.3; re-checked at `f252a56` in §3.4 | Met |
| 7517d2b2: `git diff` touches only `deliverable.files` and the prompt move | audit-7517d2b2 §5.2; §5.2 | Met |
| 7517d2b2: commits pushed to the session branch, not merged; report §7.0 lists branch and hashes | audit-7517d2b2 §3.4 (O-01, O-02) | Met |
| ea3a0388: FR-01 and FR-02 met in every cell of the measurement matrix; T1, T2 pass; M1 fails T1 | §3.2, §3.4 (192 cells), §3.3, §4.0 | Met |
| ea3a0388: full suite no failures beyond the baseline; existing assertions unchanged | §5.1, §3.3 | Met |
| ea3a0388: `git diff` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| ea3a0388: commits pushed to the session branch, not merged; report §7.0 lists branch and all hashes | Report §7.0 gives branch `claude/gracious-brahmagupta-avst6a`, start `a5ad8b8`, `fe46368`, `da523f7`, `fbe2ed3`, and the following docs(dev) commit (`f252a56`). The hashes match `git log`. `main` reached them by fast-forward. The branch is no longer on `origin` (O-01) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Full offline suite `python3 -m pytest tests/engine tests/webui tests/core -q` on the working tree at `f252a56`. Unmutated: 1087 passed, 4 skipped.

| ID | Mutation (as applied) | Named test | Result | Failing test |
|---|---|---|---|---|
| 7517d2b2 M1 | `import { splitPane }` line and the `splitPane(page, tableCard, details, 'items')` line deleted from `items/screen.js` | T2 | 1 failed, 1086 passed | `test_7517_t2_screens_use_split[items]` |
| 7517d2b2 M2 | `;overflow:hidden` removed from `main:has(> .fill){…}` in `app.css` | T3 | 1 failed, 1086 passed | `test_7517_t3_fill_screen_bounded` |
| 7517d2b2 M3 | `save`: `try { localStorage.setItem(…); } catch {…}` replaced by a bare `localStorage.setItem(PREFIX + key, String(s));` | T1 | 1 failed, 1086 passed | `test_7517_t1_split_helper` |
| ea3a0388 M1 | `min-height:0` → `min-height:90px` on `.fill>.tscroll` in `app.css` | T1 | 1 failed, 1086 passed | `test_ea3_t1_list_shrinks` |

- All four mutations are killed by their named tests. The ea3a0388 M1 result equals report-ea3a0388 §3.4. The 7517d2b2 results equal audit-7517d2b2 §4.0, with one more passing test from ea3a0388.
- After each run the files were restored. `git status` showed no change under `ai/` or `tests/`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | `20a094d` | `a5ad8b8` | `f252a56` |
|---|---|---|---|
| Suite (`tests/engine tests/webui tests/core`) | 1080 passed, 4 skipped | 1085 passed, 4 skipped | 1087 passed, 4 skipped |
| `python3 ai/engine/src/linter.py dev` | — | — | 0 errors, 4 warnings (existing design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | — | — | 0 errors, 0 warnings |

- 1080 + 5 = 1085 and 1085 + 2 = 1087. No pre-existing test fails; the same 4 skips occur at all three commits.
- The checkers were run on the current `dev/`. Their results equal report-ea3a0388 §4.0.
- Dashboard: `main` keeps `overflow-y:auto` and bottom padding 40 px; its root is not a `fill` container (measured).
- `.fill>.tscroll{min-height:0}` also applies without a selection, where the list is the only flexible part. In the 64-cell matrix the list then fills the space to the note or the content bottom in every cell; nothing else changes.
- Layout regression below the validation window: F-01 (§6.4).

### 5.2 Commit Scope

| Commit | Author role | Files |
|---|---|---|
| `487a70c` | implementing session (7517d2b2) | added `ai/webui/static/split.js`; modified `ai/webui/static/app.css`, `ai/webui/src/plugins/items/screen.js`, `ai/webui/src/plugins/docs/screen.js` |
| `129312e` | implementing session (7517d2b2) | `tests/webui/test_webui_screens.py` |
| `7b1ae0b` | implementing session (7517d2b2) | added report-7517d2b2; prompt-7517d2b2 → `dev/prompt/closed/` (R100) |
| `f8025bd` | audit session (b82c3087) | added audit-b82c3087 |
| `3afe0ab` | operator | `.gitignore` (`**/graphify-out`); added report-c7ed0c83 (O-02) |
| `26dd391`, `a5d9f32`, `a5ad8b8` | planner / audit session | issue, change, prompt and audit documents; `dev/task.md` |
| `fe46368` | implementing session (ea3a0388) | `ai/webui/static/app.css` |
| `da523f7` | implementing session (ea3a0388) | `tests/webui/test_webui_screens.py` (two added test functions) |
| `fbe2ed3` | implementing session (ea3a0388) | added report-ea3a0388; prompt-ea3a0388 → `dev/prompt/closed/` |
| `f252a56` | implementing session (ea3a0388) | report-ea3a0388 §7.0 hash entry |

- Every path in the implementation commits of either change is in that change's `deliverable.files` or is its prompt move. `split.js`, listed for ea3a0388 "only if needed", is unchanged, as the report states.
- Commit types follow both prompts' `deliverable.format_requirements`.
- Under `ai/` and `tests/`, the range `20a094d..f252a56` touches only `split.js`, `app.css`, the two screens and `test_webui_screens.py`. The only other non-`dev/` path is `.gitignore` (`3afe0ab`, O-02).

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

- **F-01: Below the validation window, with the chat at its maximum and a row selected, a fill screen still extends below the context panel, which does not scroll.**
  - **Location:** `ai/webui/static/app.css:83` (`main:has(> .fill){…;overflow:hidden}`, changed by `487a70c`) and `:93` (`.fill.split>.details{…;padding-bottom:2px}`, changed by `fe46368`), with the fixed-height parts of a fill screen.
  - **Defect:** with a selection, the parts that do not shrink are the head (39.5 px), the list card's bottom padding and border (14 px; `min-height:0` does not remove them), the Work items note margin (8 px), the divider with its margins (18 px) and the details area (8 px, including the new 2 px padding). From the panel's content top (64) the fill screen therefore ends at least 81.5 px lower for Work items and 73.5 px for Documents. When the panel's content height is smaller, the screen extends below the content bottom; when it is smaller by more than the panel's 18 px bottom padding, below the panel itself, which no longer scrolls.
  - **Reproduction:** fixture of §2.0, over/under, `--chf` 0.85, width 1440, dark, row 31 selected, list share 0.45, Work items:

    | Window height | Panel content bottom / panel bottom | Details bottom | Last card / details visible bottom | Panel scroll range | FR-01 | FR-02 |
    |---|---|---|---|---|---|---|
    | 900 (matrix) | 156.1 / 174.1 | 156.1 | inside | 0 | yes | yes |
    | 760 | 135.1 / 153.1 | 145.5 | 143.4 / 145.5 | 0 | no (10.4 px, inside the padding) | yes |
    | 700 | 126.1 / 144.1 | 145.5 | 143.4 / 144.1 | 2 | no (1.4 px past the panel) | yes |
    | 650 | 118.6 / 136.6 | 145.5 | 143.4 / 136.6 | 9 | no | no (6.8 px hidden) |

    - Documents, same state: details bottom 137.5; past the panel below about 656 px (0.9 px at 650).
    - `a5ad8b8` gives the same picture 2 px smaller (details bottom 143.5), so the `padding-bottom:2px` line adds 2 px to it.
    - At `20a094d` `main` keeps `overflow:auto` for a fill screen, so the panel scrolled and the content was reachable.
    - Without a selection the fixed parts are 61.5 px (Work items) and 53.5 px (Documents); at a 680 px window Work items ends 2.4 px below the content bottom, inside the padding, and nothing is clipped.
  - **Exposure:** only with the chat divider near its maximum and a window shorter than the 900 px matrix window. Visible clipping starts below a 1440 × ~709 px window (Work items) or ~656 px (Documents); a last card is unreachable below ~695 px. At those sizes the list shows no rows and the details area is a few pixels high, so the screen is unusable at that divider position regardless.
  - **Criterion affected:** the matrix-bound success criterion of prompt-ea3a0388 is met. The FR text of prompt-7517d2b2 FR-01 and prompt-ea3a0388 FR-01 ("at any chat divider position") names no window size; at shorter windows it does not hold. It is a regression relative to `20a094d`, where the panel scrolled.
  - **Remedy (suggested, for the planner):** let the panel scroll again when the fill screen's minimum exceeds it, for example `main:has(> .fill){overflow:auto}` with `.fill{min-height:<sum of fixed parts>}`; or let the head wrap or shrink. Verify at 1440 × 650 with chat 0.85.
  - **Disposition (P02.11):** other low, remaining after the one remediation round of change-7517d2b2: recorded in `dev/task.md` as deferred; does not hold either change open.

### 6.5 Info

None.

Considered and not a finding:

- **The share does not divide exactly the space below the head** (audit-7517d2b2 §6.5). Unchanged by ea3a0388.
- **`padding-bottom:2px` makes the details area 2 px taller at its minimum.** Its only effect outside F-01 is 2 px less list at a given share; the matrix shows it inside the panel in every cell.
- **Already known and excluded by the audit request:** the fixed details heading on Work items and Documents and audit-b82c3087 F-01 (a late Documents view response can replace the selected document), both recorded in `dev/task.md` for work item 2c.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** the session branch `claude/gracious-brahmagupta-avst6a` (ea3a0388) is no longer on `origin`. The "pushed, not merged" criterion is evidenced by report §7.0 and the fast-forward ancestry of `main`.
- **O-02:** `3afe0ab` (message ".") adds `**/graphify-out` to `.gitignore` and a scheduled report. It is an operator commit outside both changes and touches no audited file.
- **O-03:** report-ea3a0388 §6.0 gives the residual threshold as "panel heights below about 66 px (head, note and divider)". Measured from the panel's content top, the fixed parts are 81.5 px (Work items) and 73.5 px (Documents) with a selection, and 61.5 px and 53.5 px without, because the list card's padding and border and the details area also stay and the divider is hidden without a selection. F-01 records the measured values.
- **O-04:** issue-ea3a0388 is still `open` and change-ea3a0388 `approved` (v1.0), although `f252a56` is on `main`; issue-7517d2b2 is `resolved` and change-7517d2b2 `implemented`. The planner updates them on closure.
- **O-05:** the tests were not run under Python 3.11; the new tests are static text checks, so the interpreter version does not bear on them.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-ea3a0388"
  title: "Verification audit — change-7517d2b2 list and details split and its remediation round change-ea3a0388 (fill screens fit inside the panel)"
  date: "2026-12-04"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/webui/static/split.js, ai/webui/static/app.css, ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/docs/screen.js, tests/webui/test_webui_screens.py (20a094d..f252a56; change-7517d2b2 and change-ea3a0388)"
  criteria:
    - "prompt-7517d2b2 FR-01 to FR-04, test cases T1 to T4 and success criteria"
    - "prompt-ea3a0388 FR-01, FR-02, test cases T1, T2 and success criteria"
    - "audit-7517d2b2 F-01 resolved"
    - "mutations: prompt-7517d2b2 M1 to M3, prompt-ea3a0388 M1, against the full offline suite"
    - "regressions: full suite at 20a094d, a5ad8b8 and f252a56; linter.py dev and protocol_checker.py dev; report-ea3a0388 §3.0 measurement matrix repeated in full (192 cells) with a 12-cell sample compared value by value"
    - "commit scope against both prompts' deliverable.files and prompt moves"
    - "defects introduced on lines changed by 20a094d..f252a56"
  exclusions:
    - "Exploratory mutations; probes of code the changes did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Work item 2c: fixed details heading on Work items and Documents; audit-b82c3087 F-01 (already recorded in dev/task.md)"
    - "Planner, operator and audit document commits other than as claims"
    - "Operator browser check in GTach and Safari; here headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/static/app.css:83 (main:has(> .fill) overflow:hidden) and :93 (.fill.split>.details padding-bottom:2px)"
      description: "F-01: over/under, chat 0.85, a row selected, window shorter than the 900 px matrix window: the fill screen's fixed parts (81.5 px Work items, 73.5 px Documents) exceed the panel, which does not scroll; at 1440x700 the Work items details area ends 1.4 px below the panel, at 1440x650 the last details card is 6.8 px out of reach. Regression relative to 20a094d (panel scrolled); the 2 px padding adds 2 px. FR-01 of both prompts met at the validation window only"
  info: []

observations:
  - "O-01: session branch claude/gracious-brahmagupta-avst6a is no longer on origin; 'pushed, not merged' evidenced by report-ea3a0388 §7.0 and main's fast-forward ancestry"
  - "O-02: 3afe0ab ('.') adds **/graphify-out to .gitignore and a scheduled report; operator commit outside both changes"
  - "O-03: report-ea3a0388 §6.0 residual threshold of about 66 px is approximate; measured fixed parts 81.5 px (Work items) and 73.5 px (Documents) with a selection, 61.5 px and 53.5 px without"
  - "O-04: issue-ea3a0388 open and change-ea3a0388 approved although merged; planner updates on closure"
  - "O-05: tests not run under Python 3.11; the new tests are static text checks"

metrics:
  items_audited: 5
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Record F-01 in dev/task.md as a deferred low (P02.11: remaining after the one remediation round), next to the work item 2c points for the fill screens"
  - "Close change-7517d2b2 with issue-7517d2b2, report-7517d2b2 and audit-7517d2b2, and change-ea3a0388 with issue-ea3a0388 and report-ea3a0388; all acceptance criteria within the validation matrix are met and audit-7517d2b2 F-01 is resolved"

traceability:
  design_refs:
    - "requirements-7d400678 FR-01-04, FR-01-08"
    - "design-7d400678 §3.1"
  issue_refs:
    - "issue-7517d2b2"
    - "issue-ea3a0388"
  related_audits:
    - { audit_ref: "audit-7517d2b2", relationship: "verification" }
    - { audit_ref: "audit-b82c3087", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5): 20a094d 1080 passed, 4 skipped; a5ad8b8 1085 passed, 4 skipped; f252a56 1087 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors, 0 warnings. Four mutations each killed by its named test (1 failed, 1086 passed). Measurement (Chromium, Playwright 1.63.0, 1440x900, light and dark, scale 1 and 2, 60 items and 60 documents): 192 cells, FR-01 and FR-02 met in all; audit-7517d2b2 F-01 before-state reproduced at a5ad8b8 and resolved at f252a56."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial verification audit of change-7517d2b2 and change-ea3a0388"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **audit-7517d2b2 F-01:** resolved by change-ea3a0388 (§3.4).
- **P02.11 for change-7517d2b2 and change-ea3a0388:**
  - Every acceptance criterion is met within the validation matrix, and every success criterion is met.
  - F-01 is a low regression below the matrix window. change-ea3a0388 is the one remediation round P02.11 allows for change-7517d2b2, so F-01 is recorded in the task register and does not hold either change open.
  - There is no introduced defect of medium severity or higher.
- **Planner actions:**
  - Record F-01 in `dev/task.md` as a deferred low, with the work item 2c points for the fill screens.
  - Close change-7517d2b2 with issue-7517d2b2, report-7517d2b2 and audit-7517d2b2, and change-ea3a0388 with issue-ea3a0388 and report-ea3a0388 (O-04).
- **Operator check:** report-ea3a0388 §6.0 asks for a check in Safari, whose scroll-range rounding this audit could not measure.
- **Observations:** the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial verification audit of change-7517d2b2 and change-ea3a0388 |

---

Copyright (c) 2026 William Watson. MIT License.
