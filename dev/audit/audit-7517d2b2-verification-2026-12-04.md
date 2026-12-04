# Verification Audit — List and Details Split on Work Items and Documents (change-7517d2b2)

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

- **Subject:** change-7517d2b2 (issue-7517d2b2 v1.1; change-7517d2b2 v1.2; prompt-7517d2b2, closed; report-7517d2b2 v1.0).
  - Starting commit: `20a094d`.
  - Implementation commits: `487a70c` (fix(webui)) and `129312e` (test).
  - Report and prompt move: `7b1ae0b`.
  - `7b1ae0b` is an ancestor of `origin/main`. The following commits `3afe0ab` and `26dd391` change no file under `ai/` or `tests/`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the issue, change, prompt and report as claims, and it changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-04 are implemented. T1 to T4 are present and pass.
  - M1 to M3 were re-run against the full offline suite. Each is killed by its named test (§4.0).
  - Suite results: `20a094d` gives 1080 passed, 4 skipped. `7b1ae0b` gives 1085 passed, 4 skipped. Both checkers on `dev/` give 0 errors, with the same 4 linter warnings as the report.
  - The browser measurement was re-run independently. It reproduces every value in report §3.0 to the pixel and meets the stated values (§3.3).
  - Implementation paths are limited to `deliverable.files` and the prompt move (§5.2).
  - **Findings:** one low finding, F-01. In the over/under layout with the chat divider at its 0.85 maximum and no row selected, the list card extends 20 px below the context panel. The panel no longer scrolls, so the last 6 px of the last row cannot be brought into view. Before the change the panel scrolled to reveal it. This is a regression on the changed `main:has(> .fill)` rule, and FR-01 is not met at that divider position (§6.4).
- **Recommendation:** under P02.11, F-01 is an introduced low defect. It is also a regression, and the change stop condition requires no regression, so it holds the change open. The planner decides between a remediation round and documented acceptance of F-01 as a deferred low. The defect is small, and it is next to the details bottom-edge point already in `dev/task.md` for work item 2c (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Confirmed the repository: `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`.
- Read governance P02.10 and P02.11, and the claim documents: issue-7517d2b2, change-7517d2b2, prompt-7517d2b2 (closed) and report-7517d2b2. Read the `dev/task.md` row `7d400678`.
- Installed dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` (Python 3.13.18, aiohttp 3.14.5, Linux, root).
- Ran `python3 -m pytest tests/engine tests/webui tests/core -q` at `7b1ae0b` (the checkout, which is identical in `ai/` and `tests/`) and at a detached worktree of `20a094d`. Ran `python3 ai/engine/src/linter.py dev` and `python3 ai/engine/src/protocol_checker.py dev`.
- Read `git diff 20a094d..7b1ae0b` line by line against the prompt, together with the surrounding rules of `app.css` and the call sites in both screens.
- Applied M1 to M3 to the working tree one at a time, ran the full offline suite on each, and restored the files with `git checkout -- ai` (§4.0).
- Ran a browser measurement (headless Chromium, Playwright 1.63.0, scripts in the session scratchpad and not committed):
  - Fixture project: `tests/webui/fixture_project.py` helpers, 60 open work items each with one issue document, so 60 items and 60 documents, served by `server.create_app` on 127.0.0.1.
  - Window 1440 × 900, `colorScheme: 'dark'`, both layouts with the default chat share 0.6, row 31 selected.
  - The same sequence as the prompt and report: no selection, selection, a drag of +120 px, ArrowUp, the stored value, then reload and reselect.
  - Additional changed-line probes: chat shares 0.75, 0.8 and 0.85 in over/under, with and without a selection; filtering to no rows and clearing the filter; the Dashboard's `main` overflow.
  - For F-01 the comparison case set `main` back to `overflow:auto` in the page. This is the pre-change value of that one declaration.
- No exploratory mutation and no probe of code the change did not alter was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | When the screen root is a `fill` container, the screen is exactly as high as the context panel, and the panel does not scroll. Only the list and the details part scroll. This applies in both layouts and at any chat divider position | `app.css:82` `main:has(> .fill){padding-bottom:18px;overflow:hidden}`; `.fill{height:100%}` is unchanged (`:75`). Browser at chat share 0.6, both layouts: panel vertical overflow 0, panel `scrollTop` 0, and fill bottom 18 px above the panel bottom (the padding) in every state. At chat share 0.85 with no selection the fill's content overflows the panel by 20 px and cannot be scrolled (F-01) | Not met at chat share 0.85 without a selection (F-01, low); met otherwise |
| FR-02 | `split.js` exports `splitPane(container, list, details, key)`. A 6 px `row-resize` divider in the style of `#split` sits between list and details, and is hidden while details has no child elements. The list gets share s and details the rest, each with `overflow:auto`. A drag sets s within 0.15–0.85. The default is 0.45, stored under `'aigo.split.' + key` inside try/catch. The divider is focusable, and ArrowUp/ArrowDown change s by 0.05. A comment names change-7517d2b2 | `split.js:15-86`. The divider is inserted before details (`:44`). `update()` toggles `split` on `childElementCount > 0` and is driven by a `MutationObserver` on details (`:56-58`, `:82`). The share goes through `--split` with `style.setProperty` (`:47`). `clamp` gives 0.15–0.85 (`:21`). `load` and `save` call `localStorage` only inside `try` (`:23-31`). Invalid or absent values give 0.45 (`NaN` fails the range test). `tabIndex = 0`, ArrowUp −0.05, ArrowDown +0.05 (`:75-80`). `.splitbar` is 6 px, `row-resize`, `var(--border)` (`app.css:86`). `.fill.split>.tscroll` and `>.details` have `flex` grow by `--split`, `min-height:0`, and details `overflow:auto`; the list keeps `overflow:auto` from `.fill>.tscroll`. The header comment names change-7517d2b2. Browser: divider hidden with no selection; shown with one; drag, keys, bound 0.85 and storage as in §3.3; aria `valuemin` 15, `valuemax` 85 | Met |
| FR-03 | `items/screen.js` uses `splitPane` with key `items` (list: table card; details: the details panel; the status note stays with the list), and `docs/screen.js` with key `docs`. Selecting, deselecting, filtering and re-fetching keep the share. Nothing else in the screens changes | `items/screen.js:16`, `:121`; `docs/screen.js:16`, `:116`. The status note stays between the table card and the divider (`.fill>*{flex:none}`). Each screen's diff adds only the import, the call and one header comment line. The share lives in the `splitPane` closure: `refresh` on state events and `draw` on filter do not call `render` or `splitPane` again. Browser: filtering to no rows kept `--split` and the selection's details | Met |
| FR-04 | T1 to T4 added; docstrings name change-7517d2b2 | §3.2. Each new test docstring names change-7517d2b2; the `SPLIT_JS` parameter carries a comment naming it | Met |

### 3.2 Test Cases

| Test | Test function | Result |
|---|---|---|
| T1 | `test_7517_t1_split_helper`: export, no external URL, no `innerHTML` (also `outerHTML` and `insertAdjacentHTML`), every `localStorage` line contains `try {`, prefix, bounds, default, step, arrow keys, `tabIndex`, `setProperty('--split'` and no other `.style.` use | Present, pass |
| T2 | `test_7517_t2_screens_use_split[items]`, `[docs]` | Present, pass |
| T3 | `test_7517_t3_fill_screen_bounded`: `overflow:hidden` in `main:has(> .fill)`, plus the divider and split rules | Present, pass |
| T4 | `test_t13_static_checks[static/split.js]` | Present, pass |

- `test_b82_t9_table_header_rule`, `test_b82_t9_docs_screen`, `test_b82_t9_items_links_open_docs` and the other `test_t13_static_checks` cases are unchanged and pass. The only edit to an existing test is the added `SPLIT_JS` parameter, which T4 requires.
- T3 checks that the bounding rule is present. It cannot detect F-01, which is a layout result.

### 3.3 Browser Measurement

Values from this audit's run, in client pixels. Panel means the context panel (`main`).

| Layout / screen | Panel top–bottom, height | Panel overflow | Details top, height, ratio to panel (default share) | No selection: divider, list bottom / fill bottom |
|---|---|---|---|---|
| Over/under, Work items | 46–388, 342 | 0 | 245, 124, 0.364 | hidden, 362 / 370 |
| Over/under, Documents | 46–388, 342 | 0 | 241, 129, 0.376 | hidden, 370 / 370 |
| Side by side, Work items | 46–900, 854 | 0 | 476, 406, 0.476 | hidden, 874 / 882 |
| Side by side, Documents | 46–900, 854 | 0 | 471, 411, 0.481 | hidden, 882 / 882 |

| Layout / screen | Drag +120 px: list / details height, share | ArrowUp | Stored | After reload and reselect |
|---|---|---|---|---|
| Over/under, Work items | 116→206 / 124→34, 0.850 | 0.800 | `0.8` | 0.800, 195 / 45 |
| Over/under, Documents | 119→213 / 129→35, 0.850 | 0.800 | `0.8` | 0.800, 201 / 47 |
| Side by side, Work items | 346→473 / 406→280, 0.621 | 0.571 | `0.571` | 0.571, 436 / 317 |
| Side by side, Documents | 350→473 / 411→287, 0.615 | 0.565 | `0.565` | 0.565, 436 / 325 |

- Every value equals report §3.0. The report's Documents over/under ratio of 0.377 is 0.376 here, a rounding difference.
- At the default share, the details top is inside the panel and its height is at least 25 % of the panel in all four cases. The panel has no vertical scroll. The list scrolls within its card. Body background is `rgb(22, 22, 24)`. There were no console messages and no page errors.

### 3.4 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 to FR-04 implemented; T1 to T4 pass; M1 to M3 fail their tests | §3.1, §3.2, §4.0 | Met, except FR-01 at chat share 0.85 without a selection (F-01) |
| Full suite: no failures beyond the baseline; existing assertions unchanged | §5.1; §3.2 | Met |
| Browser measurement recorded and meeting the stated values | report §3.0; reproduced in §3.3 | Met |
| `git diff` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| Commits pushed to the session branch, not merged; report §7.0 lists branch and hashes | Report §7.0 gives the branch `claude/cool-feynman-52263q`, start `20a094d`, `487a70c` and `129312e`, and describes the docs(dev) commit without its hash (`7b1ae0b`). The hashes match `git log`. `7b1ae0b` is on `main` by fast-forward, per CLAUDE.md §4.0, after the session. The branch is no longer on `origin` (O-02) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Full offline suite `python3 -m pytest tests/engine tests/webui tests/core -q` on the working tree at `7b1ae0b`. Unmutated: 1085 passed, 4 skipped.

| ID | Mutation (as applied) | Named test | Result | Failing test |
|---|---|---|---|---|
| M1 | `import { splitPane }` line and the `splitPane(page, tableCard, details, 'items')` line deleted from `items/screen.js` | T2 | 1 failed, 1084 passed | `test_7517_t2_screens_use_split[items]` |
| M2 | `;overflow:hidden` removed from `main:has(> .fill){…}` in `app.css` | T3 | 1 failed, 1084 passed | `test_7517_t3_fill_screen_bounded` |
| M3 | `save`: `try { localStorage.setItem(…); } catch {…}` replaced by a bare `localStorage.setItem(PREFIX + key, String(s));` | T1 | 1 failed, 1084 passed | `test_7517_t1_split_helper` |

- All three mutations are killed by their named tests. The counts and failing tests agree with report §3.0.
- After each run the files were restored. `git status` showed no change under `ai/` or `tests/`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | `20a094d` | `7b1ae0b` |
|---|---|---|
| Suite (`tests/engine tests/webui tests/core`) | 1080 passed, 4 skipped | 1085 passed, 4 skipped |
| `python3 ai/engine/src/linter.py dev` | — | 0 errors, 4 warnings (existing design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | — | 0 errors, 0 warnings |

- 1080 + 5 = 1085. No pre-existing test fails, and the same 4 skips occur at both commits.
- The checkers were run on the current `dev/`. Their results equal report §4.0 "After".
- Dashboard: `main` keeps `overflow:auto`, and its root is not a `fill` container, so the new rule does not apply.
- Layout regression: F-01 (§6.4). Before the change, `main` scrolled whenever a fill screen's content exceeded it. With `overflow:hidden` it does not. At chat share 0.75 and 0.8 nothing is clipped. At 0.85 the list card is clipped when no row is selected.

### 5.2 Commit Scope

| Commit | Files |
|---|---|
| `487a70c` | added: `ai/webui/static/split.js`; modified: `ai/webui/static/app.css`, `ai/webui/src/plugins/items/screen.js`, `ai/webui/src/plugins/docs/screen.js` |
| `129312e` | `tests/webui/test_webui_screens.py` (constant, T4 parameter, three new test functions) |
| `7b1ae0b` | added: `dev/reports/report-7517d2b2-list-details-split.md`; renamed: `dev/prompt/prompt-7517d2b2-…` → `dev/prompt/closed/` (R100) |

- Every path in `20a094d..7b1ae0b` is in `deliverable.files` or is the prompt move.
- Commit types follow `deliverable.format_requirements`.
- The issue, change and `dev/task.md` updates in `26dd391` are planner commits and are outside the implementation range.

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

- **F-01: With the chat at its maximum share and no row selected, the list's bottom is clipped and cannot be scrolled into view.**
  - **Location:** `ai/webui/static/app.css:82` (`main:has(> .fill){…;overflow:hidden}`, changed by `487a70c`), together with the existing `.fill>.tscroll{…min-height:90px…}` (`:76`).
  - **Defect:** with no selection the fill container is not in `split` mode, so the list keeps `min-height:90px`. When the panel's content height is less than the screen head plus 90 px, the list card extends below the fill container and below the panel. Before the change, `main` (`overflow:auto`) scrolled by the excess. Now it cannot, and the excess is unreachable. The list's own scroll cannot help, because the clipped part is the bottom of the scroll container itself.
  - **Reproduction:** the fixture of §2.0, over/under, `--chf` 0.85 (the maximum the chat divider allows), window 1440 × 900, no selection, both screens.
    - Panel 46–174. List card 104–194, so the panel's scroll height exceeds its client height by 20 px.
    - With the list scrolled to its end, the last row ends at 180, 6 px below the panel's visible bottom (174). The card's bottom padding and border are also hidden.
    - With `main` set back to `overflow:auto`, the panel scrolls 20 px and the last row ends at 160, fully visible.
    - At `--chf` 0.75 and 0.8, and with a row selected at 0.85 (list `min-height:0`), nothing is clipped.
  - **Exposure:** the clipped part is 20 px of a list that otherwise scrolls. It shows only near the chat divider's limit at 900 px, or with a correspondingly shorter window. No data is hidden other than the lower part of the last row.
  - **Criterion affected:** FR-01, "the screen is exactly as high as the context panel … at any chat divider position". This is also a regression: the content was reachable before the change.
  - **Relation to the known point:** `dev/task.md` (work item 2c) records that the details area cannot be scrolled to the bottom edge of its last card. F-01 is a different state (no selection, list only) with a different, reproducible cause (`min-height:90px` under a bounded panel). Both concern the bottom of a bounded fill screen.
  - **Remedy (suggested):** let a bounded fill screen's list shrink below 90 px, for example `min-height:0` for `.fill>.tscroll` when `main` bounds it. Alternatively, keep a minimum by bounding the head instead. Verify at `--chf` 0.85.
  - **Disposition (P02.11):** other low. Because it is a regression, the change stop condition is not met while F-01 stands (§9.0).

### 6.5 Info

None.

Considered and not a finding:

- **The share does not divide exactly the height below the head.** With `flex-basis:0`, the list card's 12 px bottom padding and 2 px border lie outside the shared space, as do the divider (6 px plus 12 px margin) and the Work items status note. At the default share the list therefore gets about 46–48 % of list plus details, not 45 %. The drag maps the pointer to s over the whole span, so the divider settles within a few pixels of the pointer. Report §6.0 records the note and divider part. FR-02's bounds, default and storage are met as specified.
- **Pointer handling** has no `setPointerCapture`, no `pointercancel` handler and no button check. It follows the chat divider in `app.js:149-160`, which the prompt names as the model. The divider sets `touch-action:none`.
- **`aria-valuemin`/`aria-valuemax`** render as `15` and `85` (measured). The floating-point product does not leak.
- **`load` accepts a stored string with trailing characters** (`parseFloat`). The value is still range-checked, and only this module writes the key.
- **The `MutationObserver`** is never disconnected. It is released together with the detached screen when the screen is replaced, and it has no effect on other screens.
- **Already known and excluded by the audit request:** the bottom edge of the details area that cannot be scrolled into view (`dev/task.md`, work item 2c). It did not reproduce in headless Chromium at 1440 × 900, where the details bottom is 18 px above the panel bottom in both layouts. The operator saw it in GTach.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report-7517d2b2 §7.0 gives no hash for the docs(dev) commit. The hash is `7b1ae0b`, as the issue and change records state.
- **O-02:** the session branch `claude/cool-feynman-52263q` is no longer on `origin`. The "pushed, not merged" criterion is evidenced by report §7.0 and the fast-forward ancestry of `main`.
- **O-03:** issue-7517d2b2 v1.1 is already `resolved` and change-7517d2b2 v1.2 is `implemented` while this verification audit is open. The issue's history states that the audit is open.
- **O-04:** the new tests were not run under Python 3.11; this container's Python 3.11 has neither pytest nor aiohttp. The tests are static text checks, so the interpreter version does not bear on them.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-7517d2b2"
  title: "Verification audit — change-7517d2b2 list and details split on Work items and Documents"
  date: "2026-12-04"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/webui/static/split.js, ai/webui/static/app.css, ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/docs/screen.js, tests/webui/test_webui_screens.py (20a094d..7b1ae0b)"
  criteria:
    - "prompt-7517d2b2 FR-01 to FR-04, test cases T1 to T4 and success criteria"
    - "mutations M1 to M3 against the full offline suite"
    - "regressions: full suite at 20a094d and 7b1ae0b; linter.py dev and protocol_checker.py dev; browser measurement in both layouts and at chat shares 0.6 to 0.85"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by 20a094d..7b1ae0b"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "dev/task.md work item 2c: the bottom edge of the details area that cannot be scrolled into view (already recorded)"
    - "Planner document commits (20a094d, 26dd391) other than as claims"
    - "Operator browser check in GTach; here headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/static/app.css:82 (main:has(> .fill) overflow:hidden) with :76 (.fill>.tscroll min-height:90px)"
      description: "F-01: over/under, chat share 0.85, no selection: the list card extends 20 px below the context panel, which no longer scrolls, so the last 6 px of the last row cannot be brought into view (reachable before the change). FR-01 not met at that divider position; regression. Suggested: let a bounded fill screen's list shrink below 90 px"
  info: []

observations:
  - "O-01: report-7517d2b2 §7.0 gives no hash for the docs(dev) commit; it is 7b1ae0b"
  - "O-02: session branch claude/cool-feynman-52263q is no longer on origin; 'pushed, not merged' evidenced by report §7.0 and main's fast-forward ancestry"
  - "O-03: issue-7517d2b2 is resolved and change-7517d2b2 implemented while this verification audit is open"
  - "O-04: new tests not run under Python 3.11 (no pytest or aiohttp there); they are static text checks"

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
  - "Planner decision on F-01 (a low regression): one remediation round under change-7517d2b2 (P02.11 allows one), or documented acceptance of F-01 as a deferred low recorded in dev/task.md for work item 2c next to the details bottom-edge point"
  - "On either path, close change-7517d2b2 with issue-7517d2b2 and report-7517d2b2 once F-01 is disposed of; all other criteria are met"

traceability:
  design_refs:
    - "requirements-7d400678 FR-01-04, FR-01-08"
    - "design-7d400678 §3.1"
  issue_refs:
    - "issue-7517d2b2"
  related_audits:
    - { audit_ref: "audit-b82c3087", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5): 20a094d 1080 passed, 4 skipped; 7b1ae0b 1085 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors, 0 warnings. M1 to M3 each killed by its named test (1 failed, 1084 passed). Browser measurement (Chromium, Playwright 1.63.0, 1440x900, dark, 60 items and 60 documents) reproduces report-7517d2b2 §3.0."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial verification audit of change-7517d2b2"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 change stop condition for change-7517d2b2:**
  - Every acceptance criterion is met except FR-01 at the chat divider's maximum without a selection (F-01).
  - F-01 is also a regression, so the stop condition ("no regression") is not met while it stands.
  - There is no introduced defect of medium severity or higher.
- **Decision for the planner:**
  - **Option A:** one remediation round (P02.11 allows one) that lets a bounded fill screen's list shrink below 90 px, verified at `--chf` 0.85. A later verification audit then confirms it.
  - **Option B:** documented acceptance of F-01 as a low deferred to work item 2c. It concerns the bottom of the same bounded fill screen as the details bottom-edge point already recorded there. The change then closes with issue-7517d2b2 and report-7517d2b2.
  - The defect's size (20 px at one extreme of the divider, last row only) makes option B proportionate. The choice is the planner's.
- **Observations:** the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial verification audit of change-7517d2b2 |

---

Copyright (c) 2026 William Watson. MIT License.
