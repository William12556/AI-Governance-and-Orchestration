# Markdown Conflict Review — 2026-12-12 (report-0e2f1c48)

Created: 2026 December 12

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Report Path Under closed/ Does Not Exist](#40-finding-1-report-path-under-closed-does-not-exist)
- [5.0 Finding 2: Task Register Lists Raised Findings as Not Raised](#50-finding-2-task-register-lists-raised-findings-as-not-raised)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records conflicts between the Markdown documents that changed in the 24 hours before 2026-12-12 00:54 Europe/Berlin and the other Markdown documents of the project. Only conflicts that can be quoted on both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-11 00:54 +0100 to 2026-12-12 00:54 +0100.
- Commit range: `1c1f669` (parent of `139660d`, the oldest commit in the window) to `4dff129` (HEAD, branch main). Fourteen commits touched Markdown files.
- Uncommitted changes: checked; the working tree had no uncommitted or untracked Markdown changes.
- Documents searched: 432 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled review reports.
- Checks: paths and links in the changed documents against the file tree; references to the 25 moved documents from other documents; heading anchors of the Table of Contents in the changed reports, the audit, the design and `dev/task.md`; identifiers (FR, M, L, F, O numbers), section references and statuses against their source documents.
- The 24 documents moved to `closed/` folders on 2026-12-11 are referenced at their former paths only from closed prompts and closed audits, as historical records. These references are not reported.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/reports/report-7d400678-live-check-increment-2.md` | Added | `139660d` |
| `dev/task.md` | Modified | `526a70d`, `fcadbf8`, `4180350`, `097233a`, `1c7236e` |
| `dev/audit/closed/audit-{22173e83,b6ea5352,fba779c0}-verification-2026-12-07.md`, `audit-{6e97d1c0,b93e1a9b}-verification-2026-12-08.md`, `audit-866fc4ca-verification-2026-12-09.md` (6 files) | Renamed into `closed/` (unchanged) | `526a70d` |
| `dev/change/closed/change-{22173e83,6e97d1c0,866fc4ca,b6ea5352,b93e1a9b,fba779c0}-*.md` (6 files) | Renamed into `closed/`, status and Version History modified | `526a70d` |
| `dev/issue/closed/issue-{22173e83,6e97d1c0,866fc4ca,b6ea5352,b93e1a9b,fba779c0}-*.md` (6 files) | Renamed into `closed/`, status and Version History modified | `526a70d` |
| `dev/reports/closed/report-{22173e83,6e97d1c0,866fc4ca,b6ea5352,b93e1a9b,fba779c0}-*.md` (6 files) | Renamed into `closed/` (unchanged) | `526a70d` |
| `dev/issue/issue-81d5b289-webui-approval-workflow-gaps.md` | Added | `4180350` |
| `dev/change/change-81d5b289-webui-approval-workflow-gaps.md` | Added, then modified | `4180350`, `bd313be` |
| `dev/prompt/closed/prompt-81d5b289-webui-approval-workflow-gaps.md` | Added, amended, renamed into `closed/` | `bd313be`, `acb6e7c`, `a4a7dc0` |
| `dev/design/design-7d400678-web-gui.md` | Modified (v1.10) | `58a2576` |
| `dev/reports/report-81d5b289-webui-approval-workflow-gaps.md` | Added, then modified (v1.1) | `e76fc54`, `a4a7dc0` |
| `dev/audit/audit-81d5b289-verification-2026-12-11.md` | Added | `f4e4647` |
| `dev/issue/issue-94f50b11-webui-interaction-reliability.md` | Added | `c084619` |
| `dev/change/change-94f50b11-webui-interaction-reliability.md` | Added, then modified | `c084619`, `4dff129` |
| `dev/prompt/prompt-94f50b11-webui-interaction-reliability.md` | Added | `c084619` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Report Path Under closed/ Does Not Exist

Three active documents cite the live check report of increment 2 under `dev/reports/closed/`. The report is at `dev/reports/` and has not been moved.

- `dev/issue/issue-81d5b289-webui-approval-workflow-gaps.md:18`: `test_ref: "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1, §5.2"`
- `dev/issue/issue-94f50b11-webui-interaction-reliability.md:18`: `test_ref: "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1 M4, §5.2 L-02 to L-06, L-10, L-11"`
- `dev/prompt/prompt-94f50b11-webui-interaction-reliability.md:53`: `- "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1, §5.2"`

Other side:

- The file exists only as `dev/reports/report-7d400678-live-check-increment-2.md` (added in `139660d`); `dev/reports/closed/` holds no report-7d400678 file.
- `dev/task.md:37` cites it as an active source: `` `report-7d400678-live-check-increment-2` `` and states "live-check findings in the rows below", so the report is still the evidence for open register rows.

The closed prompt `dev/prompt/closed/prompt-81d5b289-webui-approval-workflow-gaps.md:64` carries the same path; as a closed record it needs no change.

- Classification: Confirmed. The target file does not exist.
- Severity: Medium. prompt-94f50b11 is an instruction to an implementing agent, which will fail to read the cited source at that path.
- Suggested resolution: change the path to `dev/reports/report-7d400678-live-check-increment-2.md` in issue-81d5b289, issue-94f50b11 and prompt-94f50b11, unless the report is to be moved to `closed/` before prompt-94f50b11 runs; in that case move it first.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Task Register Lists Raised Findings as Not Raised

`dev/task.md` defines `Open — not raised` as a status keyword (`dev/task.md:10`). Two rows carry that status for findings that triples 81d5b289 and 94f50b11 have since taken up.

Register side:

- `dev/task.md:40`, row "Web GUI usability, live check 2026-12-09/10", lists M4 ("no immediate click feedback (no busy state) and the first click is often lost") with the status `Open — not raised; M6 needs design work first`.
- `dev/task.md:41`, row "Web GUI low findings, live check 2026-12-09/10", lists L-01, L-02, L-04, L-05, L-06, L-08, L-10, L-11 and "audit-6e97d1c0 F-01 (info, a failed approval card says the status change was undone also when there was none)" with the status `Open — not raised`.

Triple side:

- `dev/change/change-81d5b289-webui-approval-workflow-gaps.md:19`: `description: "Live-check findings M1, M2, M3 with L-01, L-08 and audit-6e97d1c0 F-01 (report-7d400678; ...)"`. `dev/task.md:38` records this change as "implemented 2026-12-11 (change-81d5b289, main a4a7dc0), verified by audit-81d5b289-verification-2026-12-11".
- `dev/design/design-7d400678-web-gui.md:212` (v1.10) now states the fixed behaviour of audit-6e97d1c0 F-01: "A failed approval reports an undone status change only when one was made."
- `dev/change/change-94f50b11-webui-interaction-reliability.md:19`: `description: "Live-check findings M4, L-02, L-03, L-04, L-05, L-06, L-10, L-11 (report-7d400678; operator agreement 2026-12-11)."`, with `status: "approved"` at line 8.

- Classification: Confirmed. The register status contradicts the existence of approved triples, one of them implemented and verified.
- Severity: Medium. A planner working from the register can raise a duplicate triple for these findings or treat audit-6e97d1c0 F-01 and L-01/L-08 as still unresolved.
- Suggested resolution: change `dev/task.md`. Remove L-01, L-08 and audit-6e97d1c0 F-01 from row 41 or mark them as taken up by change-81d5b289. Mark M4 (row 40) and L-02, L-04, L-05, L-06, L-10, L-11 (row 41) as taken up by change-94f50b11, or move them into a row for increment 3, change 2, as was done for M1 to M3 at line 38.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- The register row for change-81d5b289 (`dev/task.md:38`) cites `main a4a7dc0` as the implementation. `a4a7dc0` is the documentation commit "report-81d5b289 v1.1 and close prompt-81d5b289"; the implementation commits are `a1cd7f7` and `59319de` (`dev/reports/report-81d5b289-webui-approval-workflow-gaps.md:197-198`). As the head of main after the merge, the reference is accurate; it is not a conflict.
- change-81d5b289 keeps `status: "approved"` (line 8) while the register states that it is verified. The closed changes of increment 2 show that the project updates the status at closure, so this is consistent with practice.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Correct the report path in prompt-94f50b11 before the prompt is executed (Finding 1), and in issue-81d5b289 and issue-94f50b11.
2. Update the status of rows 40 and 41 of `dev/task.md` to reflect changes 81d5b289 and 94f50b11 (Finding 2).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-12 | Initial scheduled conflict review |

---

Copyright (c) 2026 William Watson. MIT License.
