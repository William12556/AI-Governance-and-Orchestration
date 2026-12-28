Created: 2026 December 29

# Markdown Conflict Review — 2026-12-29 (report-66138183)

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Overwatch Constraint Named as CON-07 in the Web GUI Requirements](#40-finding-1-overwatch-constraint-named-as-con-07-in-the-web-gui-requirements)
- [5.0 Finding 2: Approval-Flow Row Still Planned for a Closed Batch](#50-finding-2-approval-flow-row-still-planned-for-a-closed-batch)
- [6.0 Finding 3: Status Keyword Closed in the Task Register](#60-finding-3-status-keyword-closed-in-the-task-register)
- [7.0 Finding 4: FR-AEL-012 Names the Retired govwatch](#70-finding-4-fr-ael-012-names-the-retired-govwatch)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed in the review window that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

| Item | Value |
|---|---|
| Window start | 2026-12-28 00:54 +0100 |
| Window end | 2026-12-29 00:54 +0100 |
| Commit range | `2c174ad..2f96afa` (base: parent of `6c04c87`, the oldest commit in the window; three commits) |
| Uncommitted changes | Included; none present |
| Documents searched | 604 |

Assertions were extracted from the added and removed lines of each changed document and searched in all other non-excluded Markdown documents. Internal links and heading anchors of the modified documents were checked; none is broken. References to the old paths of the 71 moved documents occur only in dated scheduled reports. Documents under `closed/`, audit records, Version History tables and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

The scheduled report `report-ad5c9c8f-scheduled-daily-2026-12-28.md` (commit `6c04c87`) is excluded. 81 documents changed.

| Path | Change type | Commits |
|---|---|---|
| `README.md` | Modified | `2f96afa` |
| `ai/governance/software-engineering/doc/guide-audit-loop.md` | Modified | `2f96afa` |
| `ai/governance/software-engineering/templates/T03-prompt.md` | Modified | `2f96afa` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `2f96afa` |
| `dev/design/design-ael-orchestrator.md` | Modified | `f66ecf1`, `2f96afa` |
| `dev/proposals/proposal-5bcd46ad-ai-go-pivot.md` | Modified | `2f96afa` |
| `dev/requirements/requirements-1c1f4ef6-ael.md` | Modified | `2f96afa` |
| `dev/task.md` | Modified | `f66ecf1`, `2f96afa` |
| `dev/test/test-7d400678-live-check-rc1.md` | Modified | `f66ecf1` |
| `docs/guide-audit-loop.md` | Modified | `2f96afa` |
| `dev/audit/audit-*-verification-*.md` (17 documents) | Renamed to `dev/audit/closed/` | `f66ecf1` |
| `dev/change/change-*.md` (18 documents) | Renamed to `dev/change/closed/`, status updated | `f66ecf1` |
| `dev/issue/issue-*.md` (18 documents) | Renamed to `dev/issue/closed/`, status updated | `f66ecf1` |
| `dev/reports/report-*.md` (18 documents) | Renamed to `dev/reports/closed/` | `f66ecf1` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Overwatch Constraint Named as CON-07 in the Web GUI Requirements

`dev/proposals/proposal-5bcd46ad-ai-go-pivot.md:56` (changed):

> It has write access, which supersedes the read-only constraint (CON-01), the document-authorship constraint (CON-07) and the static-HTML, no-server architecture of Project Overwatch for the GUI.

`dev/requirements/requirements-0c6aedee-project-overwatch.md:65` and `:71`:

> `| CON-01 | Read-only. The tool must not create, edit, or delete any file in ...`
> `| CON-07 | Document authorship (creation of any governance document) remains exclusively a Strategic Domain function. ...`

`dev/requirements/requirements-7d400678-web-gui.md:9` and `:70`:

> **Superseded for the GUI:** `dev/requirements/requirements-0c6aedee-project-overwatch.md` CON-07 (read-only) and the static-HTML, no-server architecture (D-17)

> `| CON-05 | The GUI has write access. This supersedes Overwatch CON-07 and its static-HTML, no-server architecture for the GUI. | D-17 |`

The proposal was corrected; the web GUI requirements still call CON-07 the read-only constraint and do not name CON-01 as superseded.

- Classification: Confirmed.
- Severity: Low.
- Resolution: change `requirements-7d400678` line 9 and CON-05 to name CON-01 (read-only) and CON-07 (document authorship), as D-17 now does.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Approval-Flow Row Still Planned for a Closed Batch

`dev/task.md:37` (changed), Status column:

> Closed 2026-12-28 (RC1 scope; the 18 RC1 changes closed after the live check, `test-7d400678-live-check-rc1` §12.0 and §13.0); deferred items open

`dev/task.md:38`, Status column of the row "Approval flow, deferred from change-81d5b289 to increment 3":

> Planned — RC1 batch A, with commit-first (design-7d400678 v1.23 §14.1)

`dev/change/closed/change-4ada53af-webui-engine-git-commit-first.md:30` (batch A, moved to `closed/` in the window):

> The approval-flow findings deferred from change-81d5b289 are resolved.

`dev/reports/closed/report-4ada53af-webui-engine-git-commit-first.md:28`:

> - FR-07: the approval-flow findings of change-81d5b289.

Batch A delivered and closed the row's scope, yet the register still lists it as planned work.

- Classification: Confirmed.
- Severity: Low.
- Resolution: remove row 38 from `dev/task.md` (`dev/README.md` §4.0 item 4), or mark it with the outcome of change-4ada53af FR-07.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding 3: Status Keyword Closed in the Task Register

`dev/README.md:60` and `:61`:

> 3. Format: one table with the columns ID, Item, Status and References. Status starts with one keyword: `Active`, `Planned`, `Open — not raised`, `Deferred` or `Parked`.
> 4. A row is removed once its outcome is recorded (a closed triple, or an explicit drop). Git history preserves prior state.

`dev/task.md:37`, `:50` and `:52` (changed), Status column:

> Closed 2026-12-28 (RC1 scope; ...); deferred items open
> Closed 2026-12-28; deferred items open

The status keyword `Closed` is not among the permitted keywords, and the rule removes a row once its triple is closed. Rows 40 and 43 used the same form before the window.

- Classification: Confirmed.
- Severity: Low.
- Resolution: either change the rows in `dev/task.md` to `Deferred` rows holding only the deferred items, or amend `dev/README.md` §4.0 to admit a closed row with open deferred items.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Finding 4: FR-AEL-012 Names the Retired govwatch

`dev/requirements/requirements-1c1f4ef6-ael.md:100` (changed):

> This file is retained for human/govwatch visibility; the Strategic Domain's T04-authoring precondition instead calls `omlx_model_status` directly rather than checking for this file's presence (P09 §1.10.2).

`dev/design/design-ael-orchestrator.md:143` and `:151` (v0.19, changed: readers of the state files without the removed monitor):

> `| iteration.txt | run_loop | — (human reference) | ...`
> `| context-budget.md | write_context_report (startup) | Strategic Domain (T04 authoring precondition) | ...`

`ai/governance/software-engineering/governance.md:1297` (version 11.0): "govwatch retired (overwatch remains)"; the former monitor was removed in governance 12.19.

The requirement was edited in the window but still names govwatch as a consumer of `context-budget.md`; the design removed govwatch from the readers in the same window.

- Classification: Confirmed.
- Severity: Low.
- Resolution: change FR-AEL-012 in `requirements-1c1f4ef6` to "retained for human visibility".

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

1. Correct the superseded constraint identifiers in `requirements-7d400678` (Finding 1).
2. Remove or resolve the approval-flow row in `dev/task.md` (Finding 2).
3. Decide whether closed rows with deferred items stay in the register, and align `dev/task.md` or `dev/README.md` §4.0 accordingly (Finding 3).
4. Remove the govwatch reference from FR-AEL-012 (Finding 4).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-29 | Initial report: Findings 1 to 4 |

---

Copyright (c) 2026 William Watson. MIT License.
