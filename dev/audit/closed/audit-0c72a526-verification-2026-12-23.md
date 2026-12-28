# Verification Audit — RC1 Key Overlap and Linked Audit Index (change-0c72a526)

Created: 2026 December 23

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

- **Subject:** change-0c72a526 v1.1, the remediation of audit-9981cccd F-01 and F-02. No other change was audited.
- **State audited:** `origin/main` at `9b0df7e075f55055b13dfcbd954f62ac780fa36c`. Commits `b98c062`, `a402f66`, `c2fbdd8`; base `0f61281`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - FR-01 and FR-02 are met.
  - F-01 and F-02 of audit-9981cccd are closed (§6.0).
  - U1 to U6 are killed, and so are five further mutations.
  - Suite: 3024 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.14.6. Both checkers: 0 errors.
- **Findings:** 2 info, neither security-relevant. No critical, high, medium or low finding, and no regression.
  - **F-01 (info):** a guide sentence is broader than the behaviour.
  - **F-02 (info):** a run with a linked index uses all its iterations; the stall detection does not end it.
- **Stop condition (P02.11):** **met** for change-0c72a526 and **met** for change-9981cccd (§11.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): met.**

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** issue, change v1.1, closed prompt and report of the change; audit-9981cccd; change-9981cccd v1.2 `out_of_scope`; dev/README.md §7.0 and §7.1; governance P02.11; the RC1 rows of `dev/task.md`.
- **Code read:** the complete diff `0f61281..c2fbdd8`, and every path of `run_loop` to SHIP.
- **Environment:** Linux; Python 3.11.18 and 3.14.6. All keys and addresses were dummies; all servers were local stubs.
- **Mutations:** each in its own clone of `9b0df7e`, against both RC1 test files and `test_rc1_gate_engine.py` (291 tests), with Python 3.11.18; two unmutated clones as control.
- **Probes** (scratch, not committed): P2, P6 and P7 of audit-9981cccd with the same scripts, and extensions of P6 and P7 (§5.0). Controls at `690be9e` and `d0c4a44`.
- **Not done:** the suite on macOS (operator); a browser smoke. An index without read permission was simulated, because the session runs as root.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 Overlapping occurrences | `ai/core/src/providers.py:276` to `:288` (`_redacted`): every occurrence of every form, joined when they share a character, replaced once. P7: 0 wrong texts of 100,000 (16,155 at `d0c4a44`), and no piece of the key in engine or GUI. U1 to U3 killed | **Met** |
| FR-01, "All other characters stay as they are" | P7 compares the remaining characters in their order; the change's own random test (L1) also compares the number of replacements | **Met** |
| FR-02 No SHIP while the index is not read | `ai/engine/src/orchestrator.py:2397` (`_check_audit_scope`), called at `:2663` after the work and at `:2807` before SHIP; `run_loop` is the only path to SHIP. P6: no SHIP in all 58 runs with such an index. U4, U5 killed | **Met** |
| FR-02, feedback and log | Text `:2381`; console lines `:2669`, `:2812`. P6: the feedback names the file and the reason; neither the name nor the text of the target appears; one warning | **Met** |
| FR-02, no read permission | P6, simulated: `PermissionError`, no SHIP, the same as at `d0c4a44` | **Met** |
| FR-02, every other state as before | P6: exit code and SHIP equal those at `d0c4a44` in all other cases. U6 killed | **Met** |
| Guide | `ai/engine/doc/guide-engine-operations.md` v1.43 §2.4 | Met; one sentence imprecise (F-01) |
| Commit scope | The three commits touch only files of `deliverable.files`; `c461fde` adds the report and moves the prompt. `test_j6_the_audit_index` is the only existing test changed, as the prompt allows | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-0c72a526 | Assessment |
|---|---|
| §5.0, 1 index without read permission | **Accept.** Confirmed (P6); change v1.1 states it |
| §5.0, 2 constant, 3 text of the SHIP gate | **Accept** |
| §5.0, 4 existing test | **Confirmed** |
| §5.0, 5 and 6 | **Accept** |
| §6.0, 1 second pass | **Accept.** It can remove further characters and shows none |
| §6.0, 2 index replaced during a run | **Confirmed** (O-01) |
| §6.0, 3 macOS | Outstanding (operator) |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Probes

### 5.1 P6, Audit Index

The reviewer answered SHIP in every run. The 18 cases of audit-9981cccd were repeated and 84 were added.

| `audit-index.md` | `690be9e` | `d0c4a44` | `9b0df7e` |
|---|---|---|---|
| Link to an index with open items | No SHIP | SHIP | **No SHIP** |
| Link to a checked index, to a text without items, to `/dev/null` | SHIP | SHIP | **No SHIP** |
| Folder, link to a folder, socket | Run ends with an error | SHIP | **No SHIP** |
| Named pipe | Not measured (the read blocks) | SHIP | **No SHIP** |
| Regular: open; checked; emptied | No SHIP; SHIP; SHIP | The same | The same |
| Missing, dangling link | SHIP | SHIP | SHIP (out of scope) |

- The unread states give the same result from the start, made during the work and made during the review, in an audit run and in a loop run.
- A link to a checked index gave SHIP at `690be9e` too. The refusal is stricter than then, as FR-02 asks.

### 5.2 P7, Overlap

- **The 12 overlaps of audit-9981cccd:** no piece of the key and no piece of an address part remains. At `d0c4a44` pieces remained in six of them.
- **Random texts:** 100,000 texts of both provider classes with keys, address parts and complete addresses that overlap, against a check that marks each character: 0 wrong. `_without_address`, which works on the redacted text, shows no key either.
- **Engine, three provider kinds:** no piece in log, `BLOCKED.md`, console or blocked detail. **GUI:** none in the model information, the answer to Load, the model list or the stored session.
- **Duration:** 0.8 s for 1 MB of one repeated character.

### 5.3 P2, Regression

34,494 texts, 36 runs of `main_async` and 18 retries give the same result as at `d0c4a44`: only the two accepted forms show a value (HTML-escaped `'`, and `+` shown as a space). No dummy appears in the runs and retries.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding of audit-9981cccd | State |
|---|---|
| F-01 (security) A piece of the key remains in an error text | **Closed** (P7; U1 to U3) |
| F-02 A linked audit index switches off its checks | **Closed** (P6; U4 to U6) |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

| Id | Mutation | Failed cases | Killed by |
|---|---|---|---|
| U1 | the former `re.sub`, longest first | 28 | L1, L2 |
| U2 | search goes on after the end of a match | 6 | L1 |
| U3 | ranges that touch are joined | 8 | L1 |
| U4 | new check removed | 10 | L3, J6 |
| U5 | check after `if original_count is None` | 8 | L3, J6 |
| U6 | `lexists` instead of `exists` | 1 | L3 |
| Own | end of a range not the maximum; `REDACTED` no form | 6; 4 | L1, J2 |
| Own | links only, no other file type | 5 | L3 |
| Own | check removed at the SHIP gate; after the work | 2; 6 | L3 |
| Control | no mutation, twice | 0; 0 | 291 passed each |

The counts of U1 to U6 equal those of the report.

| Run at `9b0df7e` | Result |
|---|---|
| Suite, `tests/core tests/engine tests/webui`, Python 3.11.18, without other load | 3024 passed, 2 skipped, 0 failed (308 s) |
| Suite, Python 3.14.6, without other load | 3024 passed, 2 skipped, 0 failed (287 s) |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

No remediation is drafted.

| Id | Severity | Security-relevant | Location | Finding |
|---|---|---|---|---|
| F-01 | Info | No | `ai/engine/doc/guide-engine-operations.md:73` (§2.4) | **Introduced by `c2fbdd8`: the sentence "The run cannot end with SHIP until the index is a regular file" is too broad.** When the link is removed during the run, the run ends with SHIP without the checks (P6). The behaviour is out of scope of the change; only the sentence is inexact. The wording comes from the prompt |
| F-02 | Info | No | `ai/engine/src/orchestrator.py:2663` to `:2674` | **Introduced by `a402f66`: a run with a linked index uses every iteration.** The check after the work starts the next iteration before the stall detection. With eight iterations allowed and otherwise equal answers, a regular index with an open item ended as BLOCKED after four work phases; a linked one ran eight without a review and ended with exit code 1. The prompt specifies this path, and the change names the used iterations as a risk; its addition "as before change-9981cccd" is not exact, because at `690be9e` the linked index also ended as BLOCKED after four work phases (measured) |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

These are outside the change and create no work by themselves (P02.10.1).

- **O-01:** when a linked index is replaced during the run by a regular one with fewer items, all checked, the run ends with SHIP; at `690be9e` the scope lock refused it (from `3fdd511`; not security-relevant; report §6.0 item 2).
- **O-02:** F-03, F-04 and O-01 of audit-9981cccd remain, as the change's `out_of_scope` states.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-0c72a526"
  title: "Verification audit — change-0c72a526 RC1 key overlap and linked audit index"
  date: "2026-12-23"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main 9b0df7e; change-0c72a526 commits b98c062, a402f66, c2fbdd8 (base 0f61281)"
  criteria:
    - "change-0c72a526 v1.1 rational.requirements FR-01 and FR-02; scope.out_of_scope is binding"
    - "prompt-0c72a526 L1 to L3, U1 to U6"
    - "report-0c72a526 sections 5.0 and 6.0"
    - "audit-9981cccd F-01, F-02"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope lists of change-0c72a526 v1.1 and change-9981cccd v1.2"
    - "The suite on macOS (operator)"
    - "Browser smoke and combined RC1 live check"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/engine/doc/guide-engine-operations.md:73 section 2.4"
      id: "F-01"
      description: "Not security-relevant, introduced by c2fbdd8: the guide says that no SHIP is possible until the index is a regular file; a link removed during the run also ends in SHIP"
    - location: "ai/engine/src/orchestrator.py:2663 run_loop"
      id: "F-02"
      description: "Not security-relevant, introduced by a402f66 as specified: with a linked index every iteration is used without a review, and the stall detection does not end the run"

observations:
  - "O-01 (from 3fdd511): a linked index replaced during the run by a regular one with fewer items is not refused by the scope lock"
  - "O-02: F-03, F-04 and O-01 of audit-9981cccd remain, out of scope"

metrics:
  items_audited: 2
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 2

recommendations:
  - "F-01: correct the sentence when the guide is next edited"
  - "F-02: no action before the release"

traceability:
  design_refs:
    - "design-7d400678"
    - "design-ael-orchestrator"
  issue_refs:
    - "issue-0c72a526"
  related_audits:
    - audit_ref: "audit-9981cccd"
      relationship: "verification"

notes: "Linux; Python 3.11.18 and 3.14.6 each 3024 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. U1 to U6 and five further mutations killed. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial verification audit of change-0c72a526"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Release Gate

| Question | change-0c72a526 | change-9981cccd |
|---|---|---|
| Unmet acceptance criterion? | No | No |
| Regression? | No | No longer: F-01 of its audit is closed |
| Introduced defect of medium severity or higher? | No; two info findings | No longer: the security-relevant low F-01 is closed; F-03 and F-04 are info and deferred |
| **Stop condition (P02.11)** | **Met** | **Met** |

Both changes can close after the combined RC1 live check (dev/README.md §7.1 rule 5).

**Release gate, dev/README.md §7.0 item 2, findings part: met.**

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No** |
| Security-relevant low finding open? | **No.** audit-9981cccd F-01 was the last one |
| Basis for the older audits | audit-9dac8a16 §11.0, audit-ee853b77 §11.0 and audit-9981cccd §11.0; not repeated here |

**Still required for the release:** the suite on macOS (operator). Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial verification audit of change-0c72a526 |

---

Copyright (c) 2026 William Watson. MIT License.
