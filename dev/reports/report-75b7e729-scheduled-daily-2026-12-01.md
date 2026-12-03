# Markdown Conflict Review — 2026-12-01 (report-75b7e729)

Created: 2026 December 1

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Web GUI Delivery Plan in the Task Register and the Design](#40-finding-f-01-web-gui-delivery-plan-in-the-task-register-and-the-design)
- [5.0 Finding F-02: Severity of the Active Terminal-Status Finding](#50-finding-f-02-severity-of-the-active-terminal-status-finding)
- [6.0 Finding F-03: Status Keyword Outside the Register's Keyword Set](#60-finding-f-03-status-keyword-outside-the-registers-keyword-set)
- [7.0 Finding F-04: Removal of a Task-Register Row](#70-finding-f-04-removal-of-a-task-register-row)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed between 2026-11-30 00:54 and 2026-12-01 00:54 (Europe/Berlin) that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-11-30T00:54:45+01:00 to 2026-12-01T00:54:45+01:00.
- Commit range: `7c32e1c..a96b3fe` (eight commits on `main`, base is the parent of `70d3e38`).
- Uncommitted changes: included. The only uncommitted Markdown files are two earlier scheduled reports, which are excluded.
- Documents searched: 347 Markdown files outside the excluded paths.
- Assertions extracted from added and removed lines were searched across all documents; internal links and heading anchors of the changed documents were resolved. Records in `closed/` directories and Version History tables were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/governance/software-engineering/governance.md` | Modified | `a96b3fe` |
| `dev/change/change-8df7d823-closed-documents-in-checkers.md` | Added, modified | `0722e39`, `a96b3fe` |
| `dev/issue/issue-8df7d823-closed-documents-in-checkers.md` | Added, modified | `0722e39`, `a96b3fe` |
| `dev/prompt/closed/prompt-8df7d823-closed-documents-in-checkers.md` | Added, renamed from `dev/prompt/` | `0722e39`, `3cf7a09` |
| `dev/reports/report-8df7d823-closed-documents-in-checkers.md` | Added | `3cf7a09` |
| `dev/task.md` | Modified | `d5e1c37`, `3993b26`, `a96b3fe` |
| `dev/requirements/requirements-7d400678-web-gui.md` | Added, modified | `70d3e38`, `d5e1c37`, `86022ee`, `792b006` |
| `dev/design/design-7d400678-web-gui.md` | Added | `792b006` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Web GUI Delivery Plan in the Task Register and the Design

The task register cites the design's delivery plan as version 1.0 and describes seven work items, with the `ai/core/` move and the removal of Overwatch as separate triples. The cited section describes five increments, places the `ai/core/` move in increment 1 and the removal of Overwatch in increment 5, and the design is a draft at version 0.1.

`dev/task.md:38`:

> Seven work items, each with its own triple and one verification audit, in this order: 1a `ai/core/` move (abbreviated triple, no behaviour change; DEP-06); 1b server, security, shell, Dashboard and Work items read-only; 2 chat, proposals, Documents, approvals; 3 engine control with Stop, Git; 4 task register, Audits, Settings; 5 Tests, Logs, Help and tips; then the removal of Overwatch (DEP-11) as a separate triple. [...] | Planned | `requirements-7d400678` v1.0; `design-7d400678` v1.0 §14.0

`dev/design/design-7d400678-web-gui.md:6`:

> **Status:** Draft 2026-11-30 (v0.1).

`dev/design/design-7d400678-web-gui.md:470-478`:

> Each increment is one work item (issue, change, prompt) with a verification audit; Overwatch stays in use until increment 5.
> | 1 | `ai/core/` move; server, security, shell, plugin loader, SSE; Dashboard and Work items read-only; start command | [...] | DEP-06 |
> | 5 | Tests, Logs, Help and tips; removal of Overwatch | FR-14, FR-15, FR-16, FR-17 | DEP-10, DEP-11 |

The commit message of `792b006` ("add approved design-7d400678 v1.0") agrees with the task register, not with the design's own header.

- Classification: Confirmed.
- Severity: Medium. An agent planning the first increment from the design would create one triple where the register expects two, and would schedule the Overwatch removal inside increment 5.
- Resolution: update `dev/design/design-7d400678-web-gui.md` §14.0 (split increment 1 into 1a and 1b; move the Overwatch removal into its own work item), §2.0 ("done in increment 5"), and the status line and Version History to v1.0 approved, if the register reflects the operator's decision. Otherwise correct `dev/task.md:38`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Severity of the Active Terminal-Status Finding

The change record states that an active document with a terminal status gives an error. The implementation report states that it remains a warning.

`dev/change/change-8df7d823-closed-documents-in-checkers.md:106`:

> "Lifecycle: closed document with a non-terminal status → none; active document with a terminal status → error as today"

`dev/reports/report-8df7d823-closed-documents-in-checkers.md:57`:

> An active document with a terminal status is still the `WARN` it was.

`ai/engine/src/protocol_checker.py:420` emits this finding with severity `WARN`, which supports the report. The closed prompt `dev/prompt/closed/prompt-8df7d823-closed-documents-in-checkers.md:104` carries the same error wording as the change record ("ERROR as today"); it is immutable and is not to be changed.

- Classification: Confirmed.
- Severity: Low. The pending verification audit (governance P02.10.1) judges the change against its test cases and may raise a false unmet-criterion finding.
- Resolution: correct the test case in `dev/change/change-8df7d823-closed-documents-in-checkers.md` to "warning as today", with a Version History entry, before the verification audit runs.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding F-03: Status Keyword Outside the Register's Keyword Set

A row changed in the window uses a Status keyword that the register's own rules do not allow.

`dev/task.md:10`:

> Status keywords: `Active`, `Planned`, `Open — not raised`, `Deferred`, `Parked`.

`dev/README.md:60`:

> Status starts with one keyword: `Active`, `Planned`, `Open — not raised`, `Deferred` or `Parked`.

`dev/task.md:26` (row "First change after the freeze"):

> | Implemented — verification audit pending |

- Classification: Confirmed.
- Severity: Low. A tool that parses Status keywords, such as the planned task-register service of `design-7d400678` §7.6, would not recognise the row.
- Resolution: change the Status in `dev/task.md:26` to `Active — implemented; verification audit pending`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Finding F-04: Removal of a Task-Register Row

The web GUI requirements remove a task-register row when its work item is accepted. Governance and the framework's register rules remove a row once the outcome is recorded as a closed triple or an explicit drop.

`dev/requirements/requirements-7d400678-web-gui.md:194` (FR-10-02):

> a row is removed when its work item is accepted.

`ai/governance/software-engineering/governance.md:276` (P00.20):

> removes the row once the outcome is recorded (a closed triple, or an explicit drop)

`dev/README.md:61` states the same rule as governance. `dev/task.md:26` applies it: the row of change-8df7d823 stays after implementation until the verification audit.

- Classification: Speculative. The two rules coincide if acceptance in the SE manifest always coincides with closing the triple; the documents do not state this. DEP-07 reinterprets only who maintains the register, not when a row is removed.
- Severity: Low. The GUI would remove rows while a verification audit is still pending.
- Resolution: align FR-10-02 in `dev/requirements/requirements-7d400678-web-gui.md` with P00.20 (removal when the triple is closed), or record the deviation as a dependency on a governance P00.20 amendment.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

1. Resolve F-01 before the first web GUI triple is written, since the design is the input to that triple.
2. Resolve F-02 before the verification audit of change-8df7d823.
3. Resolve F-03 and F-04 with the next edit of the respective documents.

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-01 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
