# Markdown Conflict Review — 2026-12-13 (report-c8337d6e)

Created: 2026 December 13

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Task Register Rows Contradict Each Other on Raised Findings](#40-finding-1-task-register-rows-contradict-each-other-on-raised-findings)
- [5.0 Observations](#50-observations)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records conflicts between the Markdown documents that changed in the 24 hours before 2026-12-13 00:54 Europe/Berlin and the other Markdown documents of the project. Only conflicts that can be quoted on both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-12 00:54 +0100 to 2026-12-13 00:54 +0100.
- Commit range: `93615ed` (parent of `7a9f441`, the oldest commit in the window) to `b511f74` (HEAD, branch main). Twelve commits touched Markdown files.
- Uncommitted changes: included. `dev/change/change-c797fb0f-webui-layout-display-remediation.md` has an uncommitted status change from `proposed` to `approved`. The untracked file `dev/reports/report-0e2f1c48-scheduled-daily-2026-12-12.md` is a scheduled review report and is excluded.
- Documents searched: 447 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled review reports.
- Checks: links and heading anchors in all changed documents; file paths in the changed documents against the file tree; references to the two prompts moved to `closed/`; FR, F, O, B, N, P, M and L identifiers and section references between the triples 347c1afe, 9796bd57 and c797fb0f, their audits and reports, `design-7d400678` v1.12 and `dev/task.md`; the `design_text` edits of prompt-c797fb0f against the current design text; commit references in `dev/task.md` against the git history.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/audit/audit-94f50b11-verification-2026-12-12.md` | Added | `7a9f441` |
| `dev/issue/issue-347c1afe-webui-interaction-remediation.md` | Added | `04d6067` |
| `dev/change/change-347c1afe-webui-interaction-remediation.md` | Added, then modified | `04d6067`, `bd49888` |
| `dev/prompt/closed/prompt-347c1afe-webui-interaction-remediation.md` | Added, renamed into `closed/` (unchanged) | `04d6067`, `071bc0c` |
| `dev/reports/report-347c1afe-webui-interaction-remediation.md` | Added | `071bc0c` |
| `dev/audit/audit-347c1afe-verification-2026-12-12.md` | Added | `c650766` |
| `dev/task.md` | Modified (two rows added) | `2846528`, `647c4d0`, `b511f74` |
| `dev/issue/issue-9796bd57-webui-layout-display.md` | Added | `647c4d0` |
| `dev/change/change-9796bd57-webui-layout-display.md` | Added, then modified | `647c4d0`, `9ad6a95` |
| `dev/prompt/closed/prompt-9796bd57-webui-layout-display.md` | Added, renamed into `closed/` (unchanged) | `647c4d0`, `6088b71` |
| `dev/design/design-7d400678-web-gui.md` | Modified (v1.12) | `2df4752` |
| `dev/reports/report-9796bd57-webui-layout-display.md` | Added | `6088b71` |
| `dev/audit/audit-9796bd57-verification-2026-12-12.md` | Added | `51ba004` |
| `dev/issue/issue-c797fb0f-webui-layout-display-remediation.md` | Added | `b511f74` |
| `dev/change/change-c797fb0f-webui-layout-display-remediation.md` | Added, then modified (uncommitted) | `b511f74`, working tree |
| `dev/prompt/prompt-c797fb0f-webui-layout-display-remediation.md` | Added | `b511f74` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Task Register Rows Contradict Each Other on Raised Findings

`dev/task.md:10` defines `Open — not raised` as a status keyword. The two rows added in the window record that live-check findings are taken up by triples, while two older rows of the same register still list those findings as not raised.

Rows added in the window:

- `dev/task.md:40`, row "Web GUI increment 3, change 2: interaction reliability (M4, L-02, L-03, L-04, L-05, L-06, L-10, L-11; ...)", status: "Active — implemented 2026-12-11 (change-94f50b11, main 93615ed), verified by audit-94f50b11-verification-2026-12-12; remediation round change-347c1afe ... verified by audit-347c1afe-verification-2026-12-12".
- `dev/task.md:41`, row "Chat composer and screens, deferred from change-94f50b11 and change-347c1afe", status: "Active — change C triple 9796bd57 written 2026-12-12 (with M5, L-09, L-12, L-13, L-14 and audit-866fc4ca F-01; operator decisions 2026-12-12); implemented 2026-12-12 (main 6088b71), verified by audit-9796bd57-verification-2026-12-12".

Older rows, unchanged:

- `dev/task.md:42`, row "Web GUI usability, live check 2026-12-09/10", lists "M4: no immediate click feedback (no busy state) ..." and "M5: proposal actions hard to find ..." with the status `Open — not raised; M6 needs design work first`.
- `dev/task.md:43`, row "Web GUI low findings, live check 2026-12-09/10", lists L-02, L-04, L-05, L-06, L-09, L-10, L-11, L-12, L-13, L-14 and "audit-866fc4ca F-01 (info, below a viewport height of 306 CSS px the chat region and its Hide/Chat control are out of view)" with the status `Open — not raised`.

Supporting sources: `dev/change/change-9796bd57-webui-layout-display.md:19` names "M5, L-09, L-12, L-13, L-14, audit-866fc4ca F-01" as its source, with `status: "approved"` at line 8.

The report of 2026-12-12 (`report-0e2f1c48`, Finding 2) recorded the M4 and L-01 to L-11 part of this conflict against the triples. The rows added in the window make the conflict internal to `dev/task.md` and extend it to M5, L-09, L-12, L-13, L-14 and audit-866fc4ca F-01.

- Classification: Confirmed. Rows 40 and 41 state that the findings are taken up and implemented; rows 42 and 43 state that the same findings are not raised.
- Severity: Medium. A planner working from the register can raise a duplicate triple for these findings, or select them as open work.
- Suggested resolution: change `dev/task.md`. In rows 42 and 43, mark M4, L-02 to L-06, L-10 and L-11 as taken up by change-94f50b11 (row 40), and M5, L-09, L-12, L-13, L-14 and audit-866fc4ca F-01 as taken up by change-9796bd57 (row 41), or remove them from rows 42 and 43. M6, L-07, L-15 and the other entries that no triple covers keep `Open — not raised`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations

- change-9796bd57 FR-02 (`dev/change/change-9796bd57-webui-layout-display.md`) places the error and result notes of a proposed new document in the card; change-c797fb0f FR-02 moves them into the details heading. This is the intended remediation of audit-9796bd57 F-02, not a conflict.
- `design-7d400678` v1.12 §7.3 states that the details heading "stays in view" without a height bound. prompt-c797fb0f `design_text` (b) qualifies this for v1.13. The edit is pending implementation; the old-text strings of edits (a) to (c) match the current design text exactly.
- References to `dev/prompt/prompt-347c1afe-...` and `dev/prompt/prompt-9796bd57-...` at their former paths occur only in reports and audits that describe the move. They are historical and not reported.
- Finding 1 of `report-0e2f1c48` (`dev/reports/closed/report-7d400678-live-check-increment-2.md` does not exist) remains in `dev/issue/issue-81d5b289-webui-approval-workflow-gaps.md:18` and `dev/issue/issue-94f50b11-webui-interaction-reliability.md:18`. Neither document changed in the window.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Update the status of the entries in rows 42 and 43 of `dev/task.md` that rows 40 and 41 record as taken up (Finding 1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-13 | Initial scheduled conflict review |

---

Copyright (c) 2026 William Watson. MIT License.
