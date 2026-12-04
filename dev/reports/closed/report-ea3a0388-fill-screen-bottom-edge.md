# Report: Fill Screens Fit Inside the Context Panel (prompt-ea3a0388)

Created: 2026 December 4

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Measurement and Test Results](#30-measurement-and-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

Complete. FR-01 and FR-02 are met in all 64 cells of the measurement matrix, at device scale factor 1 and 2. T1 and T2 pass, M1 fails T1, and the full suite has no failures beyond the baseline. `split.js` needed no change. The prompt is moved to `dev/prompt/closed/`; the issue and change documents stay active.

| FR | Cause measured at the starting commit | Change |
|---|---|---|
| FR-01 fit | `.fill>.tscroll{min-height:90px}`: in over/under with chat 0.85 and no selection, the panel content height is 92.1 px; head (39.5 px) plus a 90 px list ends 37.4 px below the panel content bottom and 19.4 px below the panel's own bottom edge (audit-7517d2b2 F-01: 20 px) | `min-height:0` on `.fill>.tscroll` |
| FR-02 scroll to end | The details area's height is fractional (flex share of a fractional height) and its scroll range is rounded to whole pixels, so after scrolling to the end the last card's bottom border stays 0.1 to 0.3 px below the visible bottom (operator finding on Documents). The list was not affected: its card's 12 px bottom padding absorbs the rounding | `padding-bottom:2px` on `.fill.split>.details` |

No other part (divider margin, status note margin, card margins, panel padding) placed a part below the panel once the list could shrink: see §3.2.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/static/app.css` | `.fill>.tscroll`: `min-height:90px` → `min-height:0` (FR-01). `.fill.split>.details`: adds `padding-bottom:2px` (FR-02). One comment line per change naming change-ea3a0388 |
| `tests/webui/test_webui_screens.py` | Adds `test_ea3_t1_list_shrinks` (T1) and `test_ea3_t2_details_bottom_padding` (T2). No existing test changed |
| `dev/reports/report-ea3a0388-fill-screen-bottom-edge.md` | This report |
| `dev/prompt/closed/prompt-ea3a0388-fill-screen-bottom-edge.md` | Moved from `dev/prompt/` |

`ai/webui/static/split.js` is unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Measurement and Test Results

### 3.1 Method

- Headless Chromium through Playwright 1.63.0 (Node), Python 3.13.18, aiohttp 3.14.5. Scripts in the session scratchpad; not committed.
- Fixture: a git project with the repository's governance model linked in and 60 open issue documents (`issue-a0000000` to `issue-a000003b`), each with five top-level groups after `issue_info`, so 60 work items and 60 documents. Served by `server.create_app` on 127.0.0.1:8731; static files are read from the working tree.
- Window 1440 × 900, `colorScheme` light and dark, device scale factor 1 (main matrix) and 2 (repeat).
- Chat share and layout set through `localStorage['aigo.shell']`, list share through `localStorage['aigo.split.<key>']`, then a reload. Selection: Enter on row 31 (the list is too short at chat 0.85 for a pointer click past the sticky header).
- Values are client pixels. Panel content bottom = bottom of `main` minus its bottom padding. Each part's bottom is its border-box bottom. FR-01 holds when every part ends at or above the panel content bottom.
- FR-02: the list and the details area are each scrolled to `scrollHeight`. The visible bottom is the scroll area's padding-box bottom (top + clientTop + clientHeight), limited by the bottom of `main`, which clips. For Work items the last card is the lower of the two cards in the details grid; for Documents it is the last group card. FR-02 holds when the last row and the last card (border included) end at or above their visible bottom, with no tolerance.
- Console messages and page errors were collected in every run.

### 3.2 Before the change (starting commit)

| Run | Cells | FR-01 failures | FR-02 failures |
|---|---|---|---|
| Scale 1 | 64 | 4 | 26 |
| Scale 2 | 64 | 4 | 6 |
| Scale 2, Documents groups expanded | 64 | 4 | 30 |

- The FR-01 failures are the four cells over/under, chat 0.85, no selection (both screens, both schemes): the audit-7517d2b2 F-01 state. Their FR-02 failure follows: the last row ends below the panel, which clips it.
- The other FR-02 failures are the details area's last card, 0.1 to 0.3 px below the visible bottom. Which cells fail varies with the scale factor and content height (rounding).
- Before-state of F-01 (dark; light identical):

| Scheme | Screen | Layout | Chat | List share | Panel top / content bottom | Head | List | Note | Divider | Details | Last row / list visible bottom | Last card / details visible bottom | FR-01 | FR-02 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dark | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 193.5 | 201.5 | — | 201.5 | 179.9 / 174.1 | — | NO | NO |
| dark | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 193.5 | — | — | 193.5 | 179.9 / 174.1 | — | NO | NO |

### 3.3 After the change

| Run | Cells | FR-01 failures | FR-02 failures | Console messages |
|---|---|---|---|---|
| Scale 1 | 64 | 0 | 0 | none |
| Scale 2 | 64 | 0 | 0 | none |
| Scale 2, Documents groups expanded | 64 | 0 | 0 | none |

F-01 state after the change (dark; light identical):

| Scheme | Screen | Layout | Chat | List share | Panel top / content bottom | Head | List | Note | Divider | Details | Last row / list visible bottom | Last card / details visible bottom | FR-01 | FR-02 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dark | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 148.1 | 156.1 | — | 156.1 | 134.9 / 147.5 | — | yes | yes |
| dark | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 156.1 | — | — | 156.1 | 142.9 / 155.5 | — | yes | yes |

Full matrix, scale 1 (Divider "—": hidden; Details equal to the list or note bottom with no selection: empty, zero height; Last card "—": no selection):

| Scheme | Screen | Layout | Chat | List share | Panel top / content bottom | Head | List | Note | Divider | Details | Last row / list visible bottom | Last card / details visible bottom | FR-01 | FR-02 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| light | Work items | over/under | 0.15 | no selection | 46 / 753.9 | 103.5 | 745.9 | 753.9 | — | 753.9 | 731.9 / 744.5 | — | yes | yes |
| light | Work items | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 208.8 | 216.8 | 228.8 | 753.9 | 194.9 / 207.5 | 605.7 / 753.8 | yes | yes |
| light | Work items | over/under | 0.15 | 0.45 | 46 / 753.9 | 103.5 | 391.3 | 399.3 | 411.3 | 753.9 | 377.9 / 390.5 | 752.2 / 754.3 | yes | yes |
| light | Work items | over/under | 0.15 | 0.85 | 46 / 753.9 | 103.5 | 634.7 | 642.7 | 654.7 | 753.9 | 620.9 / 633.5 | 751.5 / 753.7 | yes | yes |
| light | Work items | over/under | 0.45 | no selection | 46 / 497.7 | 103.5 | 489.7 | 497.7 | — | 497.7 | 475.9 / 488.5 | — | yes | yes |
| light | Work items | over/under | 0.45 | 0.15 | 46 / 497.7 | 103.5 | 170.4 | 178.4 | 190.4 | 497.7 | 156.9 / 169.5 | 495.3 / 497.4 | yes | yes |
| light | Work items | over/under | 0.45 | 0.45 | 46 / 497.7 | 103.5 | 276 | 284 | 296 | 497.7 | 261.9 / 274.5 | 495.9 / 498 | yes | yes |
| light | Work items | over/under | 0.45 | 0.85 | 46 / 497.7 | 103.5 | 416.9 | 424.9 | 436.9 | 497.7 | 402.9 / 415.5 | 495.8 / 497.9 | yes | yes |
| light | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 148.1 | 156.1 | — | 156.1 | 134.9 / 147.5 | — | yes | yes |
| light | Work items | over/under | 0.85 | 0.15 | 46 / 156.1 | 103.5 | 119.1 | 127.1 | 139.1 | 156.1 | 105.9 / 118.5 | 154 / 156.1 | yes | yes |
| light | Work items | over/under | 0.85 | 0.45 | 46 / 156.1 | 103.5 | 122.3 | 130.3 | 142.3 | 156.1 | 108.9 / 121.5 | 154.2 / 156.3 | yes | yes |
| light | Work items | over/under | 0.85 | 0.85 | 46 / 156.1 | 103.5 | 126.5 | 134.5 | 146.5 | 156.1 | 112.9 / 125.5 | 154.4 / 156.5 | yes | yes |
| light | Work items | side by side | — | no selection | 46 / 882 | 103.5 | 874 | 882 | — | 882 | 859.7 / 872.5 | — | yes | yes |
| light | Work items | side by side | — | 0.15 | 46 / 882 | 103.5 | 228 | 236 | 248 | 882 | 213.7 / 226.5 | 650.3 / 882 | yes | yes |
| light | Work items | side by side | — | 0.45 | 46 / 882 | 103.5 | 449 | 457 | 469 | 882 | 434.7 / 447.5 | 871.2 / 882 | yes | yes |
| light | Work items | side by side | — | 0.85 | 46 / 882 | 103.5 | 743.5 | 751.5 | 763.5 | 882 | 729.7 / 742.5 | 879.8 / 881.5 | yes | yes |
| light | Documents | over/under | 0.15 | no selection | 46 / 753.9 | 103.5 | 753.9 | — | — | 753.9 | 739.9 / 752.5 | — | yes | yes |
| light | Documents | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 210 | — | 222 | 753.9 | 195.9 / 208.5 | 751.3 / 754 | yes | yes |
| light | Documents | over/under | 0.15 | 0.45 | 46 / 753.9 | 103.5 | 394.9 | — | 406.9 | 753.9 | 380.9 / 393.5 | 752.2 / 753.9 | yes | yes |
| light | Documents | over/under | 0.15 | 0.85 | 46 / 753.9 | 103.5 | 641.5 | — | 653.5 | 753.9 | 627.9 / 640.5 | 751.7 / 753.5 | yes | yes |
| light | Documents | over/under | 0.45 | no selection | 46 / 497.7 | 103.5 | 497.7 | — | — | 497.7 | 483.9 / 496.5 | — | yes | yes |
| light | Documents | over/under | 0.45 | 0.15 | 46 / 497.7 | 103.5 | 171.6 | — | 183.6 | 497.7 | 157.9 / 170.5 | 495.9 / 497.6 | yes | yes |
| light | Documents | over/under | 0.45 | 0.45 | 46 / 497.7 | 103.5 | 279.6 | — | 291.6 | 497.7 | 265.9 / 278.5 | 495.9 / 497.6 | yes | yes |
| light | Documents | over/under | 0.45 | 0.85 | 46 / 497.7 | 103.5 | 423.7 | — | 435.7 | 497.7 | 409.9 / 422.5 | 496 / 497.7 | yes | yes |
| light | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 156.1 | — | — | 156.1 | 142.9 / 155.5 | — | yes | yes |
| light | Documents | over/under | 0.85 | 0.15 | 46 / 156.1 | 103.5 | 120.3 | — | 132.3 | 156.1 | 106.9 / 119.5 | 154.6 / 156.3 | yes | yes |
| light | Documents | over/under | 0.85 | 0.45 | 46 / 156.1 | 103.5 | 125.9 | — | 137.9 | 156.1 | 111.9 / 124.5 | 154.2 / 155.9 | yes | yes |
| light | Documents | over/under | 0.85 | 0.85 | 46 / 156.1 | 103.5 | 133.3 | — | 145.3 | 156.1 | 119.9 / 132.5 | 154.6 / 156.3 | yes | yes |
| light | Documents | side by side | — | no selection | 46 / 882 | 103.5 | 882 | — | — | 882 | 867.9 / 880.5 | — | yes | yes |
| light | Documents | side by side | — | 0.15 | 46 / 882 | 103.5 | 229.2 | — | 241.2 | 882 | 215.9 / 228.5 | 770.5 / 882.2 | yes | yes |
| light | Documents | side by side | — | 0.45 | 46 / 882 | 103.5 | 452.5 | — | 464.5 | 882 | 438.9 / 451.5 | 879.8 / 881.5 | yes | yes |
| light | Documents | side by side | — | 0.85 | 46 / 882 | 103.5 | 750.3 | — | 762.3 | 882 | 736.9 / 749.5 | 880.6 / 882.3 | yes | yes |
| dark | Work items | over/under | 0.15 | no selection | 46 / 753.9 | 103.5 | 745.9 | 753.9 | — | 753.9 | 731.9 / 744.5 | — | yes | yes |
| dark | Work items | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 208.8 | 216.8 | 228.8 | 753.9 | 194.9 / 207.5 | 605.7 / 753.8 | yes | yes |
| dark | Work items | over/under | 0.15 | 0.45 | 46 / 753.9 | 103.5 | 391.3 | 399.3 | 411.3 | 753.9 | 377.9 / 390.5 | 752.2 / 754.3 | yes | yes |
| dark | Work items | over/under | 0.15 | 0.85 | 46 / 753.9 | 103.5 | 634.7 | 642.7 | 654.7 | 753.9 | 620.9 / 633.5 | 751.5 / 753.7 | yes | yes |
| dark | Work items | over/under | 0.45 | no selection | 46 / 497.7 | 103.5 | 489.7 | 497.7 | — | 497.7 | 475.9 / 488.5 | — | yes | yes |
| dark | Work items | over/under | 0.45 | 0.15 | 46 / 497.7 | 103.5 | 170.4 | 178.4 | 190.4 | 497.7 | 156.9 / 169.5 | 495.3 / 497.4 | yes | yes |
| dark | Work items | over/under | 0.45 | 0.45 | 46 / 497.7 | 103.5 | 276 | 284 | 296 | 497.7 | 261.9 / 274.5 | 495.9 / 498 | yes | yes |
| dark | Work items | over/under | 0.45 | 0.85 | 46 / 497.7 | 103.5 | 416.9 | 424.9 | 436.9 | 497.7 | 402.9 / 415.5 | 495.8 / 497.9 | yes | yes |
| dark | Work items | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 148.1 | 156.1 | — | 156.1 | 134.9 / 147.5 | — | yes | yes |
| dark | Work items | over/under | 0.85 | 0.15 | 46 / 156.1 | 103.5 | 119.1 | 127.1 | 139.1 | 156.1 | 105.9 / 118.5 | 154 / 156.1 | yes | yes |
| dark | Work items | over/under | 0.85 | 0.45 | 46 / 156.1 | 103.5 | 122.3 | 130.3 | 142.3 | 156.1 | 108.9 / 121.5 | 154.2 / 156.3 | yes | yes |
| dark | Work items | over/under | 0.85 | 0.85 | 46 / 156.1 | 103.5 | 126.5 | 134.5 | 146.5 | 156.1 | 112.9 / 125.5 | 154.4 / 156.5 | yes | yes |
| dark | Work items | side by side | — | no selection | 46 / 882 | 103.5 | 874 | 882 | — | 882 | 859.7 / 872.5 | — | yes | yes |
| dark | Work items | side by side | — | 0.15 | 46 / 882 | 103.5 | 228 | 236 | 248 | 882 | 213.7 / 226.5 | 650.3 / 882 | yes | yes |
| dark | Work items | side by side | — | 0.45 | 46 / 882 | 103.5 | 449 | 457 | 469 | 882 | 434.7 / 447.5 | 871.2 / 882 | yes | yes |
| dark | Work items | side by side | — | 0.85 | 46 / 882 | 103.5 | 743.5 | 751.5 | 763.5 | 882 | 729.7 / 742.5 | 879.8 / 881.5 | yes | yes |
| dark | Documents | over/under | 0.15 | no selection | 46 / 753.9 | 103.5 | 753.9 | — | — | 753.9 | 739.9 / 752.5 | — | yes | yes |
| dark | Documents | over/under | 0.15 | 0.15 | 46 / 753.9 | 103.5 | 210 | — | 222 | 753.9 | 195.9 / 208.5 | 751.3 / 754 | yes | yes |
| dark | Documents | over/under | 0.15 | 0.45 | 46 / 753.9 | 103.5 | 394.9 | — | 406.9 | 753.9 | 380.9 / 393.5 | 752.2 / 753.9 | yes | yes |
| dark | Documents | over/under | 0.15 | 0.85 | 46 / 753.9 | 103.5 | 641.5 | — | 653.5 | 753.9 | 627.9 / 640.5 | 751.7 / 753.5 | yes | yes |
| dark | Documents | over/under | 0.45 | no selection | 46 / 497.7 | 103.5 | 497.7 | — | — | 497.7 | 483.9 / 496.5 | — | yes | yes |
| dark | Documents | over/under | 0.45 | 0.15 | 46 / 497.7 | 103.5 | 171.6 | — | 183.6 | 497.7 | 157.9 / 170.5 | 495.9 / 497.6 | yes | yes |
| dark | Documents | over/under | 0.45 | 0.45 | 46 / 497.7 | 103.5 | 279.6 | — | 291.6 | 497.7 | 265.9 / 278.5 | 495.9 / 497.6 | yes | yes |
| dark | Documents | over/under | 0.45 | 0.85 | 46 / 497.7 | 103.5 | 423.7 | — | 435.7 | 497.7 | 409.9 / 422.5 | 496 / 497.7 | yes | yes |
| dark | Documents | over/under | 0.85 | no selection | 46 / 156.1 | 103.5 | 156.1 | — | — | 156.1 | 142.9 / 155.5 | — | yes | yes |
| dark | Documents | over/under | 0.85 | 0.15 | 46 / 156.1 | 103.5 | 120.3 | — | 132.3 | 156.1 | 106.9 / 119.5 | 154.6 / 156.3 | yes | yes |
| dark | Documents | over/under | 0.85 | 0.45 | 46 / 156.1 | 103.5 | 125.9 | — | 137.9 | 156.1 | 111.9 / 124.5 | 154.2 / 155.9 | yes | yes |
| dark | Documents | over/under | 0.85 | 0.85 | 46 / 156.1 | 103.5 | 133.3 | — | 145.3 | 156.1 | 119.9 / 132.5 | 154.6 / 156.3 | yes | yes |
| dark | Documents | side by side | — | no selection | 46 / 882 | 103.5 | 882 | — | — | 882 | 867.9 / 880.5 | — | yes | yes |
| dark | Documents | side by side | — | 0.15 | 46 / 882 | 103.5 | 229.2 | — | 241.2 | 882 | 215.9 / 228.5 | 770.5 / 882.2 | yes | yes |
| dark | Documents | side by side | — | 0.45 | 46 / 882 | 103.5 | 452.5 | — | 464.5 | 882 | 438.9 / 451.5 | 879.8 / 881.5 | yes | yes |
| dark | Documents | side by side | — | 0.85 | 46 / 882 | 103.5 | 750.3 | — | 762.3 | 882 | 736.9 / 749.5 | 880.6 / 882.3 | yes | yes |

### 3.4 Tests

Command: `python3 -m pytest tests/engine tests/webui tests/core -q` (dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`).

| Run | Result |
|---|---|
| Baseline at `a5ad8b8`, before any edit | 1085 passed, 4 skipped |
| Final | 1087 passed, 4 skipped (two new: T1, T2) |

| Test | Function | Asserts | Result |
|---|---|---|---|
| T1 | `test_ea3_t1_list_shrinks` | `.fill>.tscroll` sets `min-height`, and only to `0` | Pass |
| T2 | `test_ea3_t2_details_bottom_padding` | `.fill.split>.details` sets `padding-bottom` of at least 1px | Pass |

All existing assertions, including `test_b82_t9_table_header_rule` and `test_7517_t3_fill_screen_bounded`, are unchanged and pass.

**Mutation check** (full suite, not committed; file restored afterwards):

| Mutation | Result |
|---|---|
| M1 `min-height:90px` restored on `.fill>.tscroll` | 1 failed (`test_ea3_t1_list_shrinks`), 1086 passed, 4 skipped |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Result |
|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings (the same 4 as at `a5ad8b8`; none in files of this change) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Operator check in the browser: over/under with the chat divider at its maximum and no selection, the list's last row scrolls fully into view and nothing lies below the panel; on Documents, select a document, expand its groups, scroll the details area to the end, and the last card's bottom border is visible; repeat side by side.
- At chat 0.85 with no selection the list is 44.6 px (Work items) and 52.6 px (Documents) high, so one or two rows show below the sticky header; this is the intended effect of FR-01 ("the list may shrink to any height").
- The FR-02 rounding was measured in Chromium only; Safari and Firefox round scroll ranges differently, and the 2 px padding is meant to cover a loss below 1 px in any of them. The operator's Safari check should confirm it.
- The empty status note (Work items) keeps its 8 px top margin; it fits in every cell and was left unchanged.
- The head does not shrink; at panel heights below about 66 px (head, note and divider) a fill screen would still overflow. No window in the matrix reaches that size.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

| Item | Value |
|---|---|
| Branch | `claude/gracious-brahmagupta-avst6a` |
| Starting commit | `a5ad8b8` (equal to `a5d9f32` in `ai/` and `tests/`) |
| fix(webui) | `fe46368` |
| test | `da523f7` |
| docs(dev) report and prompt move | `fbe2ed3`; this hash entry: the following docs(dev) commit |

Not merged into `main`; no pull request.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial report (prompt-ea3a0388) |

---

Copyright (c) 2026 William Watson. MIT License.
