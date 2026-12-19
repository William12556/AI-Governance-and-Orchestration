# Web GUI RC1 Coverage Review

Created: 2026 December 19

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Coverage](#30-coverage)
- [4.0 Design and Requirements Gaps](#40-design-and-requirements-gaps)
- [5.0 Decisions](#50-decisions)
- [6.0 Release Gate](#60-release-gate)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Purpose

This review compares the web GUI as merged on main with RC1, which is the full scope of `requirements-7d400678` (FR-01 to FR-17; operator decision 2026-12-18). It identifies the gaps in the design and requirements that have to be closed before the RC1 batches start.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read in full: requirements v1.0, design v1.22 and the prototype's render functions (`vTasks` to `vHelp`).
- Checked against the code on main: the plugins in `ai/webui/src/plugins/` (dashboard, items, docs), the services in `ai/webui/src/services/`, `overwatch.py`, the engine and `engine-mcp` (no `STOP` or `STOPPED.md` handling, no `stop_engine`), and the manifest (no `task_register:` or `help:` keys).
- The status of each requirement group was derived from the code and the closed changes. It was not tested again.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Coverage

| Group | Status on main | Gap | Batch |
|---|---|---|---|
| FR-01 Shell and layout | Implemented | FR-01-10 (LC6-01, new in v1.1) | Hardening |
| FR-02 Start, stop, address | Implemented | — | — |
| FR-03 Planner chat | Implemented; reasoning level deferred | — | — |
| FR-04 Proposals | Implemented for documents | Commit-message, task and disposition proposals (FR-04-06) come with their screens | A, B |
| FR-05 Documents | Implemented | Parity with `vDocuments` | C2 |
| FR-06 Work items | Implemented | Engine runs, audit reports and test runs in the details (FR-06-04) come with their services | A, B, C1 |
| FR-07 Approvals | Implemented except commit-first | FR-07-03; the approval-flow residues (audit-81d5b289) | A |
| FR-08 Dashboard | Implemented for the data available | Waiting for you entries for runs, audits, task register and push; parity with `vDashboard` | A, B, C1, C2 |
| FR-09 Engine | Not implemented (status card only); no engine Stop | Whole group; DEP-01 | A |
| FR-10 Task register | Not implemented; no manifest rules | Whole group; DEP-04 | B |
| FR-11 Audits | Not implemented | Whole group | B |
| FR-12 Git | Not implemented (Dashboard card only) | Whole group | A |
| FR-13 Settings | Partial: roles, default planner and context windows are written from the Model tab | Settings screen with ten tabs; trace rendering | B |
| FR-14 Overwatch absorption | Not done; `overwatch.py` present | DEP-11 | C2 |
| FR-15 Tests | Not implemented | Whole group | C1 |
| FR-16 Logs | Not implemented | Whole group | C1 |
| FR-17 Help and tips | Not implemented; no help catalogue | Whole group; DEP-08 to DEP-10 | C2 |

Summary: 8 of the prototype's 11 screens do not exist. `dev/task.md` recorded increment 3 as complete, but its changes were approval, review and live-check fixes. That entry was corrected on 2026-12-19.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Design and Requirements Gaps

| Gap | Resolution |
|---|---|
| The design specifies services and endpoints, but not screen layout or controls | Design v1.23 §7.13 makes the prototype the reference for screens, lists the exclusions and assigns plugin ids and order |
| Delivery plan out of date (increments 3 to 5) | Design v1.23 §14.0 records increment 3 as delivered; §14.1 adds the RC1 batches, cut in v1.24 into two waves of two sessions; §14.2 adds the shared touch points for parallel batches |
| Open design points DP-01, DP-02, DP-03 and DP-05 | DP-03 decided (log parsing); DP-01 and DP-02 assigned to batch B; DP-05 resolved |
| Requirements behind the delivered behaviour (session archive, Model tab, trace rendering wording) | Requirements v1.1: FR-03-03, FR-03-05, FR-03-09, FR-13-03, FR-13-05 |
| No requirement for an unobstructed composer | Requirements v1.1 FR-01-10 |
| No verification against the prototype | Requirements v1.1 V-10 |
| No rules for autonomous batch sessions | `dev/README.md` v1.4 §7.1 |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Decisions

Operator decisions of 2026-12-18:

1. RC1 is the full requirements scope.
2. Delivery in batches, then hardening and one combined live check, with more autonomy for the session. On 2026-12-19 the operator chose two sessions at a time: wave 1 A and C1, wave 2 B and C2.
3. R-09: chat slash commands are deferred until after RC1.
4. DP-03: gate results are parsed from the engine log.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Release Gate

The following items of `dev/README.md` §7.0 are still open for RC1:

- audit-ad2cccfe O-01, a security-relevant low finding: a disposition is needed before release (in hardening at the latest).
- A full-suite run on macOS after hardening.
- Both checkers reporting 0 errors on `dev/`.

[Return to Table of Contents](#table-of-contents)

---

## References

Internal documents only:

- `dev/requirements/requirements-7d400678-web-gui.md` v1.1
- `dev/design/design-7d400678-web-gui.md` v1.24
- `dev/mockups/webui-prototype.html`
- `dev/README.md` v1.4
- `dev/reports/report-7d400678-live-check-five-changes.md`

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-19 | Initial review; batch columns follow design v1.24 |

---

Copyright (c) 2026 William Watson. MIT License.
