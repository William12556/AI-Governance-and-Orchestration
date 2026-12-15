# Markdown Conflict Review — 2026-12-14 (report-e857abf6)

Created: 2026 December 14

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Audit Gives Two Static Thresholds for F-02](#40-finding-1-audit-gives-two-static-thresholds-for-f-02)
- [5.0 Finding 2: Report and Audit Differ on the Smallest Visible Content in B9](#50-finding-2-report-and-audit-differ-on-the-smallest-visible-content-in-b9)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed in the review window that conflict with other statements in the project. Only findings that can be quoted on both sides are listed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-13 00:54 +0100 to 2026-12-14 00:54 +0100 (Europe/Berlin).
- **Commit range:** `b511f74..efa0087` on `main` (base: parent of `93ccec4`, the oldest commit in the window).
- **Uncommitted changes:** included. The only uncommitted Markdown files are this task's own reports, which are excluded.
- **Documents searched:** 449 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and this task's reports.
- **Checks:** assertions in added and removed lines (paths, identifiers, design versions, thresholds, statuses, normative statements) were searched across the project. Internal links and heading anchors of the changed documents were checked. Documents under `closed/`, audit records, Version History tables and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/design/design-7d400678-web-gui.md` | Modified (v1.13) | `93ccec4` |
| `dev/prompt/closed/prompt-c797fb0f-webui-layout-display-remediation.md` | Renamed from `dev/prompt/` (100 %) | `4da1ea0` |
| `dev/reports/report-c797fb0f-webui-layout-display-remediation.md` | Added | `4da1ea0` |
| `dev/change/change-c797fb0f-webui-layout-display-remediation.md` | Modified (status `approved`) | `09c375e` |
| `dev/audit/audit-c797fb0f-verification-2026-12-13.md` | Added | `b0049ee` |
| `dev/task.md` | Modified (row of the deferred chat composer items) | `efa0087` |

No conflict was found in the design v1.13 text, the change status, the prompt move or the task register row. No reference to the prompt's former path remains outside the report's file table, which records the move. All internal links of the changed documents resolve.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Audit Gives Two Static Thresholds for F-02

- **Passage A:** `dev/audit/audit-c797fb0f-verification-2026-12-13.md:40`: "F-02 (info): the 160 px bound applies to the content box. The heading stays static up to a details height of 161.9 px."
- **Passage B:** `dev/audit/audit-c797fb0f-verification-2026-12-13.md:141` (X1): "Sticky from a details height of 162.1 px; static up to 161.7 px (bottom padding 2 px; F-02)". The same value, 161.7 px, appears at lines 294 and 379.
- **Classification:** Confirmed. The summary states 161.9 px; the measurement, the finding text and the T08 record state 161.7 px.
- **Severity:** Low. The difference is 0.2 px and the finding is informational.
- **Suggested resolution:** change line 40 of the audit to 161.7 px, the measured value.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Report and Audit Differ on the Smallest Visible Content in B9

- **Passage A:** `dev/reports/report-c797fb0f-webui-layout-display-remediation.md:114`: "At every step where the scroll position has passed the heading, all of the area shows content. **The smallest visible content height is 25 px** (chat 0.85, divider 0.85: the whole area)."
- **Passage B:** `dev/audit/audit-c797fb0f-verification-2026-12-13.md:130`: "Content visible at every step once the scroll passes the heading: at least 13 px (proposal, chat 0.85, divider 0.85, area 25 px). At the end of every case the content fills the area less 2 px".
- **Classification:** Speculative. Both describe the same case on identical code (`36b8af4` and `4da1ea0` differ only in documents). The audit's method excludes pixels of the details element itself (line 75), which the report's method may count; the difference may therefore come from measurement and not from behaviour. The audit verifies the report but does not note the difference.
- **Severity:** Low. Both documents agree that content is visible at every step, which is the criterion.
- **Suggested resolution:** if the difference is a matter of method, add one sentence to the audit's §3.4 stating it. No change to the report is required.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

- Correct line 40 of `audit-c797fb0f-verification-2026-12-13.md` to 161.7 px (Finding 1).
- Optionally record in the audit why its B9 minimum differs from the report's (Finding 2).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-14 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
