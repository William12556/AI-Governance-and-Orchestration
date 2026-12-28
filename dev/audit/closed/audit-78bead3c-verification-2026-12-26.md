# Verification Audit — Web GUI RC1 Live Check Corrections (change-78bead3c)

Created: 2026 December 26

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Probes](#50-probes)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Release Gate](#110-stop-condition-and-release-gate)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-78bead3c, corrections after the combined RC1 live check (FR-01 to FR-07). change-69f29917 has its own audit of the same date.
- **State audited:** `origin/main` at `d97e472133fa4afd0e605995a1af78e655fef853`. Commits `fc6b688` to `a75b3a2`; base `de8b1ae`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no source code, test or existing document.
- **Verdict:**
  - FR-01 to FR-07 are met as specified. Two questions of the audit request have an exception: the one for FR-03 (F-01) and the one for FR-04 (F-02).
  - V2, V6, V8, V9 and V10 are killed, and so are nine further mutations.
  - Suite: 3217 passed, 5 skipped, 0 failed with Python 3.11.18 and with 3.13.18. Both checkers: 0 errors.
- **Findings:** 3 low, none security-relevant. No critical, high or medium finding, and no regression.
  - **F-01 (low, introduced):** an accepted item with a second, open change document that awaits approval counts as finished.
  - **F-02 (low, introduced):** one `create` call with an append entry and an overwrite entry for `audit-report.md` loses the appended text.
  - **F-03 (low, not introduced):** the SHIP of a work item's prompt that ran with the audit recipes counts as evidence for acceptance.
- **Stop condition (P02.11): met** (§11.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): met** for this change.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** issue, change, closed prompt and report 1.1; test-7d400678 §12.0 and §12.1; dev/README.md §7.0 and §7.1; governance P02.10 and P02.11; the RC1 rows of `dev/task.md`.
- **Code read:** the diff `de8b1ae..a75b3a2`, all callers of `proposals.validate`, `finished` and `approval_stages`.
- **Environment:** Linux; Python 3.11.18 and 3.13.18; filesystem-mcp 2.5.0 with Node.js 24.24.0.
- **Mutations:** each in its own clone of `d97e472`, against the three new test files (117 tests), with Python 3.13.18; one unmutated clone as control.
- **Probes** (scratch, not committed): work items in temporary projects at `d97e472` and `de8b1ae`; the tool `create` of the real file server with the guard of the engine before it.
- **Not done:** the suite on macOS (operator); a browser smoke, so FR-06 and the screen parts of FR-05 and FR-07 rest on code review, the suite and the smoke of the report; the short live check.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 Proposal of a linked session | `ai/webui/src/chat/proposals.py:236` (`for_session`), used when recorded (`tools.py:469`), accepted (`runner.py:1589`, inside `writer.LOCK`) and edited (`runner.py:2105`). A missing, null or empty UUID is filled in or refused; rule (b) starts a new item only for the kind that started this one. V2, M4, M5, M6, M9 killed | **Met** |
| FR-02 Reply without text | `runner.py:2466`, `context.py:324`; every assistant message without text and calls gets `NO_REPLY`, also in sessions stored before | **Met** |
| FR-03 Finished work item | `ai/webui/src/services/items.py:407` (`finished`), three callers. Closed documents, or a path without a stage left, as the requirement defines it. V6, M8 killed | **Met**; the definition has a gap (F-01) |
| FR-04 Append with `create` | `ai/engine/src/orchestrator.py:399`: only an entry of `files`, of the tool `create`, with the boolean true. V8, M1 killed. No probe lost a finding that was in the file before the call | **Met**; a mixed call loses its own new entry (F-02) |
| FR-05 SHIP of an audit run | `items.py:243` (`audit_run`), `:252` (`_loop_shipped`), `:298`; `routes.py:208` (`accept_open`). The SHIP of an ad-hoc audit needs a SHIPPED latest loop run; a loop SHIP still gives `accept`. V9, V10, M2, M3, M7 killed | **Met** for an audit run as the prompt defines it, by its task name (F-03) |
| FR-06 Texts | Diff compared with the texts of the prompt; tests R6 | **Met** |
| FR-07 Forced stop, history, list | `ai/core/src/engine_control.py:571`, `:600`: no link is followed and no file is created; tests R7 | **Met** |
| Commit scope | Each commit touches only files of `deliverable.files`, the prompt move, and `tests/engine/test_loop_robustness.py` by decision of the planner (one expected text). `help-catalogue.yaml` is unchanged, as the prompt allows | **Met** |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-78bead3c | Assessment |
|---|---|
| §5.0, decision of the planner on FR-04 | Not a finding, as the audit request states. Confirmed: only the expected text of one assertion changed |
| §5.0, 1 to 3 | **Accept** |
| §5.0, 4 revision after acceptance | **Confirmed** by a probe; recorded in `dev/task.md`. F-01 is a different case |
| §5.0, 5 to 9 | **Accept** |
| §6.0, 1 to 4, 7 | **Accept** |
| §6.0, 5 macOS | Outstanding (operator) |
| §6.0, 6 older hint after the refusal | **Confirmed** (`orchestrator.py:2025`); recorded in `dev/task.md` |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Probes

### 5.1 FR-01, Work Item of a Proposal

- No path was found on which a proposal without a UUID reaches another work item, or starts one outside rule (b). A session without a work item behaves as before.
- A UUID that the planner states itself is not changed, also when it names another or no existing work item. The prompt specifies this, and the card shows the UUID (O-01).

### 5.2 FR-03, State of an Item

| State of the item | `de8b1ae` | `d97e472` |
|---|---|---|
| Accepted, all approvals in place, documents open | Not finished | Finished (as FR-03 asks) |
| Accepted; its change document reset to `proposed` | Not finished | Not finished |
| Change document with status rejected, cancelled or empty | Not finished | Not finished |
| Acceptance recorded, but not committed; acceptance without the earlier approvals | Not finished | Not finished |
| **Accepted; a second change document with status `proposed`** | Not finished | **Finished; its approval `change` is open (F-01)** |
| Accepted; the prompt revised | Not finished | Finished (report §5.0 item 4) |

### 5.3 FR-04, Real File Server

Each case ran 15 times with a report that held an earlier finding.

| Entries for `audit-report.md` in one `create` call | Guard | Report afterwards |
|---|---|---|
| One, two or three with `append` true; another spelling of the path | Passes | Everything kept |
| One entry with `append` and `overwrite` true | Passes | Everything kept; the server appends |
| **One with `append` true, one with the full existing content and new text; either order** | Passes; at `de8b1ae` refused | **Earlier finding kept; the appended text lost in 15 of 15 runs, no error reported (F-02)** |
| Two with the full existing content, each with new text | Passes, at `de8b1ae` too | Earlier finding kept; one new text lost |
| `append` as text, number or at the top level; other tools | Refused | Unchanged |

### 5.4 FR-05, Evidence for Acceptance

| Run history, newest last | `de8b1ae` | `d97e472` |
|---|---|---|
| Loop SHIPPED | `accept` | `accept` |
| Loop SHIPPED, ad-hoc audit SHIP | `accept` | `accept` (as specified) |
| Loop SHIPPED, loop BLOCKED, ad-hoc audit SHIP | `accept` | None |
| **Loop BLOCKED, then the item's prompt run with a remaining `audit-index.md`, SHIP** | `accept` | **`accept` (F-03)** |
| **The same, then ad-hoc audit SHIP** | `accept` | **`accept` (F-03)** |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

The findings are the observations of the live check (test-7d400678 §12.1).

| Observation | State |
|---|---|
| LC7-08 (medium) Document written to a separate work item | **Closed** (FR-01) |
| LC7-09 (medium) Session refuses every further message | **Closed** (FR-02) |
| LC7-15 Row of an accepted item stays | **Closed** (FR-03); F-01 remains |
| LC7-18 Append to the audit report refused | **Closed** (FR-04); F-02 remains |
| LC7-20 Audit SHIP offers acceptance | **Closed** for ad-hoc audits (FR-05); F-03 remains |
| LC7-06, LC7-10, LC7-14, LC7-21 Texts | **Closed** (FR-06) |
| LC7-12, LC7-13 History and session list | **Closed** (FR-07); the layout was not measured again |

The confirmation in use follows with the short live check.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| V2 | Rule (b) for every kind that can start an item | 5 | R1 |
| V6 | `finished` without the check of the path | 3 | R3 |
| V8 | `append` by truth value | 3 | R4 |
| V9 | `audit_run` always False | 13 | R5 |
| V10 | Latest run of any type | 7 | R5 |
| M1 | One entry with `append` lets the whole call pass | 4 | R4 |
| M2 | Acceptance review without the run history | 1 | R5 |
| M3 | Any SHIPPED loop run instead of the latest one | 1 | R5 |
| M4 | Rule (a) looks at active documents only | 4 | R1 |
| M5 | Rule left out in edit | 1 | R1 |
| M6 | Empty UUID counts as stated | 3 | R1 |
| M7 | `accept_open` without the approval of the item | 2 | R5 |
| M8 | Archive and delete with `closed` | 1 | R3 |
| M9 | Rule left out when the proposal is recorded | 11 | R1 |
| Control | No mutation | 0 | 117 passed |

The counts of the V mutations equal those of the report.

| Run at `d97e472` | Result |
|---|---|
| Suite, `tests/core tests/engine tests/webui`, Python 3.11.18 | 3217 passed, 5 skipped, 0 failed |
| Suite, Python 3.13.18 | 3217 passed, 5 skipped, 0 failed |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

The suite ran once for both audits, as separate pytest processes, up to four at a time and beside the probes; each test file is counted once. Skipped: three tests for root (they pass without root rights), one for root in the state hygiene tests, one for a case-insensitive file system.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

No remediation is drafted.

| Id | Severity | Security-relevant | Introduced | Location | Finding |
|---|---|---|---|---|---|
| F-01 | Low | No | Yes, `5c0fc65` | `ai/webui/src/services/items.py:407` (`finished`) | **An item with an open approval counts as finished.** Evidence: an accepted item with a second active change document of status `proposed` has no current stage, `approvals: ["change"]`, and `finished` returns True; its register row is removed, and its sessions can be archived and deleted (§5.2). At `de8b1ae` the row stayed. The function does not look at `approvals`. The code follows the wording of FR-03 ("no stage left"). Low, because the GUI refuses a second change for an item, so the document must come from outside the GUI, and no document or approval is lost |
| F-02 | Low | No | Yes, `ea6dd0a` | `ai/engine/src/orchestrator.py:399` (`_validate_audit_report_write`) | **One call can lose a new finding without an error.** Evidence: a `create` with one entry with `append` true and one entry with the full existing content and further text passes the guard; the file server keeps the second only, in 15 of 15 runs, in either order (§5.3). At `de8b1ae` the guard refused the call. Low, because findings that were in the file before the call are never lost, and a model has to use both ways for one file in one call |
| F-03 | Low | No | No (same at `de8b1ae`) | `ai/webui/src/services/items.py:243`, `:252` | **A SHIP reached with the audit recipes can count as evidence.** Evidence: when an `audit-index.md` is left in the state folder and a work item's prompt is started, the engine uses the audit recipes and the run history records the run type `audit`; its SHIP gives `accept`, also through a later ad-hoc audit (§5.4). `audit_run` and `_loop_shipped` look at the task name only, as the prompt specifies. Low, because the Engine screen asks for a confirmation before such a start (`screen.js:283`) and the operator still reviews the acceptance |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

These create no work by themselves (P02.10.1).

- **O-01:** a proposal of a linked session that states another UUID goes to that work item, as specified; the card names it.
- **O-02:** pre-existing: after a loop SHIP and an audit SHIP, the acceptance review shows the planner the `work-summary.txt` of the audit as evidence of the run (`context.py:198`).
- **O-03:** pre-existing: two entries that both hold the full existing content lose one new text (§5.3).
- **O-04:** the revision after acceptance and the older hint after the refusal are in `dev/task.md` already.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-78bead3c"
  title: "Verification audit — change-78bead3c web GUI RC1 live check corrections"
  date: "2026-12-26"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main d97e472; change-78bead3c commits fc6b688 to a75b3a2 (base de8b1ae)"
  criteria:
    - "change-78bead3c rational.requirements FR-01 to FR-07; scope.out_of_scope is binding"
    - "prompt-78bead3c R1 to R7, V2, V6, V8, V9, V10"
    - "report-78bead3c sections 5.0 and 6.0"
    - "the questions of the audit request on FR-01, FR-03, FR-04 and FR-05"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope list of change-78bead3c"
    - "The changed assertion in tests/engine/test_loop_robustness.py (planner decision)"
    - "The suite on macOS (operator)"
    - "Browser smoke and short live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/services/items.py:407 finished"
      id: "F-01"
      description: "Not security-relevant, introduced by 5c0fc65: an accepted item with a second open change document that awaits approval counts as finished"
    - location: "ai/engine/src/orchestrator.py:399 _validate_audit_report_write"
      id: "F-02"
      description: "Not security-relevant, introduced by ea6dd0a: a create call with an append entry and an overwrite entry for audit-report.md passes and loses the appended text"
    - location: "ai/webui/src/services/items.py:243 audit_run, :252 _loop_shipped"
      id: "F-03"
      description: "Not security-relevant, not introduced: the SHIP of a work item's prompt that ran with the audit recipes counts as evidence for acceptance"
  info: []

observations:
  - "O-01: a UUID stated by the planner is not changed, as specified"
  - "O-02 (pre-existing): the acceptance review shows the work summary of a later audit run"
  - "O-03 (pre-existing): two overwrite entries with the full existing content lose one new text"
  - "O-04: revision after acceptance and the older hint are in dev/task.md"

metrics:
  items_audited: 7
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 3
    info: 0

recommendations:
  - "F-01 to F-03: record in dev/task.md as deferred (P02.11)"

traceability:
  design_refs:
    - "design-7d400678"
    - "design-ael-orchestrator"
  issue_refs:
    - "issue-78bead3c"
  related_audits:
    - audit_ref: "audit-69f29917"
      relationship: "same audit session"

notes: "Linux; Python 3.11.18 and 3.13.18 each 3217 passed, 5 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. V2, V6, V8, V9, V10 and nine further mutations killed. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-26"
    changes: ["Initial verification audit of change-78bead3c"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Release Gate

| Question | change-78bead3c |
|---|---|
| Unmet acceptance criterion? | No. F-01 and F-03 follow the wording of FR-03 and of the prompt; F-02 loses no content that the report held before the call |
| Regression? | No |
| Introduced defect of medium severity or higher? | No; F-01 and F-02 are low |
| **Stop condition (P02.11)** | **Met** |

The change can close after the short live check (dev/README.md §7.1 rule 5). F-01 to F-03 need no remediation round (§7.1 rule 3); the planner records them in `dev/task.md` (rule 4).

**Release gate, dev/README.md §7.0 item 2, findings part: met** for this change.

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No.** LC7-08 and LC7-09 are closed |
| Security-relevant low finding open? | **No** |
| Basis for the older audits | audit-0c72a526 §11.0; not repeated here |

**Still required for the release:** the suite on macOS (operator) and the short live check. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-26 | Initial verification audit of change-78bead3c |

---

Copyright (c) 2026 William Watson. MIT License.
