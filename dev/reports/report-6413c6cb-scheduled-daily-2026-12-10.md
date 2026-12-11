# Markdown Conflict Review — 2026-12-10 (report-6413c6cb)

Created: 2026 December 10

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Cell Count of the Unchanged-Layout Matrix in audit-866fc4ca](#40-finding-1-cell-count-of-the-unchanged-layout-matrix-in-audit-866fc4ca)
- [5.0 Recommendations](#50-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in the Markdown documents changed in the review window that conflict with other documents of the project. Only conflicts that can be shown by quoting both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-09 00:54 +0100 to 2026-12-10 00:54 +0100 (Europe/Berlin).
- Commit range: `edb2edc..1c1f669` on `main` (base: the parent of `b1e4426`, the oldest commit in the window).
- Uncommitted changes: checked. The working tree has no uncommitted Markdown changes.
- Excluded: the three scheduled reports added by `1c1f669`, which are reports of this task.
- Search scope: 423 Markdown files outside `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports.
- Assertions checked: identifiers (change, issue, prompt, audit and requirement IDs, governance P02.8.2, P02.9.1, P02.10, P02.10.1, P02.11), referenced documents and sections (report-b93e1a9b §3.3, audit-b93e1a9b §9.0, CLAUDE.md §4.0, requirements-7d400678 FR-01-04 and FR-01-08), FR-13 of change-b93e1a9b, the layout values (`--chf` default 0.6, share range 0.15 to 0.85, `--ctxmin` 260 px), measurement and test counts, and the Table of Contents anchors of the two new documents with headings.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/issue/issue-866fc4ca-context-panel-minimum.md` | Added | `b1e4426` |
| `dev/change/change-866fc4ca-context-panel-minimum.md` | Added | `b1e4426` |
| `dev/prompt/closed/prompt-866fc4ca-context-panel-minimum.md` | Added at `dev/prompt/`, then renamed to `dev/prompt/closed/` (R100) | `b1e4426`, `6683eb6` |
| `dev/reports/report-866fc4ca-context-panel-minimum.md` | Added | `6683eb6` |
| `dev/audit/audit-866fc4ca-verification-2026-12-09.md` | Added | `721d1f3` |

No other document references the prompt's former path `dev/prompt/prompt-866fc4ca-context-panel-minimum.md`.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Cell Count of the Unchanged-Layout Matrix in audit-866fc4ca

- **Classification:** Confirmed.
- **Severity:** Low. The verdict of the audit does not depend on the count, but a reader comparing the audit with the report sees two totals for the same matrix.

The audit states that the unchanged-layout matrix, including Side by side, has 96 cells:

> `dev/audit/audit-866fc4ca-verification-2026-12-09.md:32` — "**Unchanged layouts:** 96 further cells (Over/under at chat 0.15 and 0.45, Side by side at 1280 × 600, each at list shares 0.15, 0.45 and 0.85) give identical values before and after (§3.3)."

> `dev/audit/audit-866fc4ca-verification-2026-12-09.md:110` — "Each block has 12 cells per scheme: list share 0.15, 0.45 and 0.85 × 2 screens × with and without a selection. 96 cells were measured, light and dark."

The table that follows line 110 has five blocks, each "24 of 24" (lines 114 to 118), which totals 120 cells. The T08 notes repeat 96:

> `dev/audit/audit-866fc4ca-verification-2026-12-09.md:321` — "96 further cells identical before and after"

The implementation report gives 120 for the same five blocks, and 96 only for the four Over/under blocks:

> `dev/reports/report-866fc4ca-context-panel-minimum.md:24` — "The change-b93e1a9b matrix at chat 0.15 and 0.45 (96 cells), and Side by side at 1280 × 600 (24 cells), give the same values before and after the change."

> `dev/reports/report-866fc4ca-context-panel-minimum.md:97` — "Each block below has 12 cells: list share 0.15, 0.45 and 0.85 × 2 screens × with and without a selection. With light and dark, 120 cells were measured."

**Suggested resolution:** change `audit-866fc4ca` lines 32, 110 and 321 to 120 cells (or to "96 Over/under cells and 24 Side by side cells"). The report is consistent and needs no change. Because P02.8.4 makes closed audits immutable, the correction should be made before the audit is closed.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Recommendations

- Correct the cell count in `audit-866fc4ca` as set out in §4.0 before the audit is closed.
- No other change is required. The before-overrun difference between report-866fc4ca §3.2 (14.19 px) and audit-866fc4ca §3.2 (12.19 px), and the `approved` and `open` statuses of change-866fc4ca and issue-866fc4ca, are already recorded in the audit as O-04 and O-02 and are not reported here.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-10 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
