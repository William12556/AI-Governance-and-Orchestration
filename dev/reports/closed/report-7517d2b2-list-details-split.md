Created: 2026 December 4

# Report: List and Details Split on Work Items and Documents (prompt-7517d2b2)

---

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

Complete. FR-01 to FR-04 are implemented. T1 to T4 pass, mutations M1 to M3 each fail their test, the full suite has no failures beyond the baseline, and the browser measurement meets the stated values in both layouts on both screens. The prompt is moved to `dev/prompt/closed/`; the issue and change documents stay active.

| FR | State |
|---|---|
| FR-01 bounded screen | `main:has(> .fill)` gains `overflow:hidden`; the fill container keeps `height:100%`; T3 passes |
| FR-02 helper | `ai/webui/static/split.js` exports `splitPane(container, list, details, key)`; T1 and T4 pass |
| FR-03 screens | Both screens import `splitPane` from `/static/split.js` and call it with keys `items` and `docs`; T2 passes |
| FR-04 tests | Added to `tests/webui/test_webui_screens.py`; docstrings name change-7517d2b2 |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/static/split.js` | New. Divider element (`.splitbar`, role separator, focusable) inserted before details; class `split` on the container while details has child elements (MutationObserver, plus a returned `update()`); share set through the custom property `--split` with `element.style.setProperty`; pointer drag and ArrowUp/ArrowDown (±0.05); share clamped to 0.15–0.85 and rounded to three decimals; stored under `'aigo.split.' + key` inside try/catch, default 0.45 |
| `ai/webui/static/app.css` | `main:has(> .fill)` adds `overflow:hidden`; new rules `.splitbar` (6 px, `row-resize`, `var(--border)`, as `#split`), `.splitbar:focus-visible`, `.fill.split>.splitbar`, `.fill.split>.tscroll` (`flex:var(--split) 1 0`), `.fill.split>.details` (`flex:calc(1 - var(--split)) 1 0`, `max-height:none`, own scroll). Existing rules unchanged |
| `ai/webui/src/plugins/items/screen.js` | Import; one call `splitPane(page, tableCard, details, 'items')`; one header comment line. The status note stays between the table card and the divider |
| `ai/webui/src/plugins/docs/screen.js` | Import; one call `splitPane(page, tableCard, details, 'docs')`; one header comment line |
| `tests/webui/test_webui_screens.py` | `SPLIT_JS` constant; `SPLIT_JS` added to the parameters of `test_t13_static_checks` (T4); new `test_7517_t1_split_helper`, `test_7517_t2_screens_use_split[items, docs]`, `test_7517_t3_fill_screen_bounded`. No existing assertion changed |
| `dev/reports/report-7517d2b2-list-details-split.md` | This report |
| `dev/prompt/closed/prompt-7517d2b2-list-details-split.md` | Moved from `dev/prompt/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

Command: `python3 -m pytest tests/engine tests/webui tests/core -q` (dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest --break-system-packages`).

| Run | Result |
|---|---|
| Baseline at 20a094d, before any edit | 1080 passed, 4 skipped |
| Final | 1085 passed, 4 skipped (five new: T1, T2 ×2, T3, T4) |

**Mutation checks (full suite, not committed; each file restored afterwards):**

| Mutation | Result |
|---|---|
| M1 import and `splitPane` call removed from `items/screen.js` | 1 failed (`test_7517_t2_screens_use_split[items]`), 1084 passed |
| M2 `overflow:hidden` removed from `main:has(> .fill)` | 1 failed (`test_7517_t3_fill_screen_bounded`), 1084 passed |
| M3 `localStorage.setItem` moved outside `try` | 1 failed (`test_7517_t1_split_helper`), 1084 passed |

**Browser measurement** (headless Chromium via Playwright, script not committed; fixture project with 60 open work items, each with one issue document, so 60 items and 60 documents; window 1440×900; `colorScheme: 'dark'`, body background `rgb(22, 22, 24)`; over/under with chat share 0.6; row 31 selected). Pixel values are client coordinates.

| Layout / screen | Panel (main) top–bottom, height | Panel vertical overflow | Default share: details top, height, ratio to panel | No selection: divider, list bottom / fill bottom |
|---|---|---|---|---|
| Over/under, Work items | 46–388, 342 | 0 | 245, 124, 0.364 | hidden, 362 / 370 (status note below) |
| Over/under, Documents | 46–388, 342 | 0 | 241, 129, 0.377 | hidden, 370 / 370 |
| Side by side, Work items | 46–900, 854 | 0 | 476, 406, 0.476 | hidden, 874 / 882 (status note below) |
| Side by side, Documents | 46–900, 854 | 0 | 471, 411, 0.481 | hidden, 882 / 882 |

| Layout / screen | Drag +120 px: list / details height, share | ArrowUp: share | Stored value | After reload and reselect: share, list / details height |
|---|---|---|---|---|
| Over/under, Work items | 116→206 / 124→34, 0.85 (upper bound) | 0.80 | `0.8` | 0.800, 195 / 45 |
| Over/under, Documents | 119→213 / 129→35, 0.85 (upper bound) | 0.80 | `0.8` | 0.800, 201 / 47 |
| Side by side, Work items | 346→473 / 406→280, 0.621 | 0.571 | `0.571` | 0.571, 436 / 317 |
| Side by side, Documents | 350→473 / 411→287, 0.615 | 0.565 | `0.565` | 0.565, 436 / 325 |

In every state the panel overflow stayed 0 and the list scrolled within its card. Filtering to no rows kept the share. Console messages and page errors: none.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Before | After |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (unchanged; the warnings concern existing documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Prompt integration line numbers refer to 61d87d8; the session started at 20a094d, whose touched files matched those line references.
- The list share divides the height left after the head, the status note and the divider, not the exact height below the head; the difference is the note and the divider (about 18–26 px).
- In over/under with chat at 60 %, the context panel is 342 px high; at share 0.85 the details part is about 34 px. The bounds are as specified; the operator may judge whether 0.85 is too high for that layout.
- The divider has `touch-action:none` so a touch drag does not scroll the page.
- Operator browser check in GTach: on Work items and Documents, with Show closed, in both layouts: select a row and confirm the details are visible below the list without scrolling the panel; drag the divider and use the arrow keys on it; reload and confirm the share is kept per screen; deselect by filtering and confirm the list fills the height; check light and dark appearance.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

| Item | Value |
|---|---|
| Branch | `claude/cool-feynman-52263q` |
| Starting commit | `20a094d` |
| fix(webui) | `487a70c` |
| test | `129312e` |
| docs(dev) | The commit adding this report and closing the prompt (hash in `git log` of the branch) |

Not merged into `main`; no pull request.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial report (prompt-7517d2b2) |

---

Copyright (c) 2026 William Watson. MIT License.
