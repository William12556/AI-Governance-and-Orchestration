# Implementation Report: Context Panel Minimum Height in Over/under (prompt-866fc4ca)

Created: 2026 December 9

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

prompt-866fc4ca (change-866fc4ca, issue-866fc4ca) is **implemented**. It is a remediation round of change-b93e1a9b.

- **FR-01:** `:root` defines `--ctxmin:260px`. In Over/under, the chat region's height is `max(0px, min(calc((100vh - var(--hdr)) * var(--chf)), calc(100vh - var(--hdr) - var(--ctxmin))))`. The stored share and `app.js` are unchanged. The collapsed rule `body.stack aside.collapsed{height:auto}` still applies when the chat is hidden.
- **FR-02:** at chat share 0.85, all 24 cells hold: 3 windows × 2 screens × with and without a selection, in light and in dark. At baseline, none of them held.
- The change-b93e1a9b matrix at chat 0.15 and 0.45 (96 cells), and Side by side at 1280 × 600 (24 cells), give the same values before and after the change.
- T1 and T2 pass. M1 fails T1 only. The full suite has no failure: 1251 passed and 4 skipped, against a baseline of 1249 passed and 4 skipped.
- Both checkers report 0 errors on `dev/`.
- The prompt is moved to `dev/prompt/closed/`. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/static/app.css` | FR-01: `--ctxmin:260px` in `:root`; the `body.stack aside` height is bounded by `min()` and `max(0px, ...)` |
| `tests/webui/test_webui_screens.py` | Added `test_866_t1_context_panel_minimum` (T1) and `test_866_t2_app_js_custom_properties_only` (T2). No existing assertion was changed. |
| `dev/reports/report-866fc4ca-context-panel-minimum.md` | This report |
| `dev/prompt/closed/prompt-866fc4ca-context-panel-minimum.md` | Moved from `dev/prompt/` (git mv; content unchanged) |

`app.js` was not changed. Neither were `split.js` or the screens.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Measurement and Test Results

### 3.1 Method

The measurement ran in headless Chromium (Playwright) at device scale 1. It was not committed.

- **Fixture:** a git project with 40 issues. This gives 40 work items in Work items and 40 documents in Documents. The web GUI was served from the working tree, so the before and after runs differ only in `app.css`.
- **Settings:** the shell layout and share were set through `localStorage['aigo.shell']`. The list share was set through `localStorage['aigo.split.items']` and `localStorage['aigo.split.docs']`, followed by a reload.
- **Selection:** a selection is the first row, clicked.
- **Content bottom:** the panel content bottom is the bottom of `main` minus its bottom padding.

FR-02 checks, at list share 0.45 (the default):

- **Head:** the screen head lies within `main` and above the content bottom.
- **Header:** the `thead` lies inside the list's visible area.
- **Row:** at least one `tbody` row lies wholly below the sticky header and inside the list's visible area, and `elementFromPoint` at its centre is inside that row.
- **Details heading:** with a selection, `.dhead` lies inside the details area's visible area.
- **FR-13 parts:** every visible child of `.fill` ends at or above the content bottom. No tolerance.

change-b93e1a9b matrix checks, using the report-b93e1a9b §3.3 method:

- **FR-13 parts:** as above.
- **FR-13 scrolling:** after scrolling to the end, the last row and the last details child end at or above the scroll area's padding-box bottom, limited by the content bottom.

### 3.2 FR-02 matrix (Over/under, chat share 0.85)

"Panel" is the context panel's height (`main`) in px. "Chat" is the chat region's height in px. Light and dark gave identical values in every cell.

| Window | Screen | Selection | Before: panel / chat | Before: head, header, row, details heading | Before: overrun | After: panel / chat | After: head, header, row, details heading | After: overrun |
|---|---|---|---|---|---|---|---|---|
| 1440 × 900 | Work items | no | 128.1 / 725.9 | yes, yes, **no**, – | 0 | 260 / 594 | yes, yes, yes, – | 0 |
| 1440 × 900 | Work items | yes | 128.1 / 725.9 | yes, **no**, **no**, **no** | 0 | 260 / 594 | yes, yes, yes, yes | 0 |
| 1440 × 900 | Documents | no | 128.1 / 725.9 | yes, yes, **no**, – | 0 | 260 / 594 | yes, yes, yes, – | 0 |
| 1440 × 900 | Documents | yes | 128.1 / 725.9 | yes, **no**, **no**, **no** | 0 | 260 / 594 | yes, yes, yes, yes | 0 |
| 1280 × 600 | Work items | no | 83.1 / 470.9 | yes, **no**, **no**, – | 0 | 260 / 294 | yes, yes, yes, – | 0 |
| 1280 × 600 | Work items | yes | 83.1 / 470.9 | yes, **no**, **no**, **no** | 0 | 260 / 294 | yes, yes, yes, yes | 0 |
| 1280 × 600 | Documents | no | 83.1 / 470.9 | yes, **no**, **no**, – | 0 | 260 / 294 | yes, yes, yes, – | 0 |
| 1280 × 600 | Documents | yes | 83.1 / 470.9 | yes, **no**, **no**, **no** | 0 | 260 / 294 | yes, yes, yes, yes | 0 |
| 1280 × 500 | Work items | no | 68.1 / 385.9 | **no**, **no**, **no**, – | 4.19 | 260 / 194 | yes, yes, yes, – | 0 |
| 1280 × 500 | Work items | yes | 68.1 / 385.9 | **no**, **no**, **no**, **no** | 14.19 | 260 / 194 | yes, yes, yes, yes | 0 |
| 1280 × 500 | Documents | no | 68.1 / 385.9 | **no**, **no**, **no**, – | 4.19 | 260 / 194 | yes, yes, yes, – | 0 |
| 1280 × 500 | Documents | yes | 68.1 / 385.9 | **no**, **no**, **no**, **no** | 14.19 | 260 / 194 | yes, yes, yes, yes | 0 |

- Before: 0 of 24 cells hold, counting light and dark.
- After: 24 of 24 cells hold.
- After the change, the FR-02 cells also meet the FR-13 scrolling check: smallest last-row margin 11.98 px, smallest last-card margin 2.05 px.

### 3.3 Unchanged layouts

Each block below has 12 cells: list share 0.15, 0.45 and 0.85 × 2 screens × with and without a selection. With light and dark, 120 cells were measured.

| Block | Panel / chat (px) | Before: hold | After: hold |
|---|---|---|---|
| Over/under 1440 × 900, chat 0.15 | 725.9 / 128.1 | 12 of 12 | 12 of 12 |
| Over/under 1440 × 900, chat 0.45 | 469.7 / 384.3 | 12 of 12 | 12 of 12 |
| Over/under 1280 × 600, chat 0.15 | 470.9 / 83.1 | 12 of 12 | 12 of 12 |
| Over/under 1280 × 600, chat 0.45 | 304.7 / 249.3 | 12 of 12 | 12 of 12 |
| Side by side 1280 × 600 | 554 (panel) | 12 of 12 | 12 of 12 |

- All 120 cells hold before and after.
- Every measured value is identical before and after: panel and chat heights, overrun, last-row and last-card margins, and the FR-02 flags.
- Largest part overrun: 0.00 px.
- Smallest last-row margin: 11.72 px.
- Smallest last-card margin: 1.92 px.

### 3.4 Tests

| Run | Command | Result |
|---|---|---|
| Baseline (`b1e4426`, before any edit) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1249 passed, 4 skipped |
| After (`848d78a`) | same | 1251 passed, 4 skipped |
| T1, T2 | `tests/webui/test_webui_screens.py -k 866` | 2 passed |

At baseline, the first run had collection errors because the dependencies were missing. They were installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` before the counted baseline run.

### 3.5 Mutation

| Mutation | Change | Failing tests | Suite |
|---|---|---|---|
| M1 | `body.stack aside` height back to `calc((100vh - var(--hdr)) * var(--chf))` (no `min()` bound), in a detached worktree of `848d78a` | T1 (`test_866_t1_context_panel_minimum`) | 1 failed, 1250 passed, 4 skipped |

M1 was not committed. The worktree was removed afterwards.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Result |
|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |

The 4 linter warnings are on documents this change does not touch:

- `schema_type` is missing in `design-14e05e35`, `design-7d400678` and `design-eb782f83`.
- An anchor is missing in `design-eb782f83`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- At 260 px the FR-02 cells hold with margin: the smallest last-row margin is 11.98 px, and the selected-row details heading is fully visible.
- At 1280 × 500 and chat 0.85, the chat region is 194 px high. That holds its head, the 6 px divider and a short history, which scrolls inside the region.
- Below 306 px of viewport height (46 px header + 260 px), the chat region's height is 0; `max(0px, ...)` keeps it from going negative. No window that low was measured.
- When the bound applies, the divider follows the pointer only down to the bound. Dragging above it raises the stored share without moving the divider. Dragging down moves the divider again once the pointer passes it.
- In a taller window, the stored share again gives the chat its full share. No share is rewritten.
- The FR-02 matrix was measured at list share 0.45 (the default). With a selection, the selected row is centred, so the clickable row found is usually the selected one.
- The measurement harness overwrote its "chat share" label with the measured chat height. Cells were matched by their fixed run order, which is identical before and after. This did not affect any measured value.
- Light and dark gave identical geometry in every cell.
- §7.0 cannot give the hash of the commit that adds this report, because a commit cannot contain its own hash. It is the head of the session branch.
- Operator check in Safari:
  - In Over/under, drag the chat divider to the top: the context panel stays about 260 px high.
  - In Work items and in Documents, select a row: the row can be clicked, and the details heading shows in full.
  - Make the window taller and then shorter: the chat region regains its share, then yields again.
  - Click Hide: the collapsed chat bar still shows as before.
  - Check Side by side: nothing should change.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch: `claude/loving-ritchie-t66rgy`. Starting commit: `b1e4426`, which is `main` at session start and a descendant of `edb2edc`.

| Commit | Message |
|---|---|
| `cc69ee1` | fix(webui): context panel keeps a minimum height in Over/under |
| `848d78a` | test(webui): context panel minimum checks (prompt-866fc4ca T1, T2) |
| head of the branch (the commit adding this report) | docs(dev): report for prompt-866fc4ca; close the prompt |

The branch is pushed and not merged. No pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-09 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
