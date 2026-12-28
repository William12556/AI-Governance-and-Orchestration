# Verification Audit — Remediation of RC1 Batch B1 (change-6a18c2a1)

Created: 2026 December 22

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Security](#50-security)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Recommendation](#110-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-6a18c2a1, the remediation round of change-af917615: help catalogue, recorded dispositions, hidden findings, write scope of audit runs, auditor model, read-only register.
- **State audited:** `origin/main` at `f2d09104b9f1a1cbb9fc7fe8197cc0871cd9af5e`. Commits of the change: `6b7fb7b`, `d337264`, `9dfb93c`, `2a71de5`, `0213cf6`, `6e75d6a`, and the closing commit `90e5bbb`. Lines that change-a0ffeb1d rewrote later (`audits.engine_findings`, `finding_of`) are read in their present form.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - FR-01 to FR-06 are met against the code (§3.0). F-01 qualifies the guarantee stated in FR-02.
  - Report §5.0: all 9 items accepted. Report §6.0: 4 of 8 observations are resolved on the audited commit, item 4 becomes F-01, 3 remain without action (§4.0).
  - K1 to K8 are killed, and so are four extra probes X1 to X4 (§7.0).
  - Suite: 2204 passed, 2 skipped, 0 failed (Python 3.13). Both checkers: 0 errors.
- **Findings:** 1 low, security-relevant.
  - **F-01:** an engine run started on the command line with a free-text task and without audit recipes can write an archived audit report together with the GUI's marker. The GUI then shows the findings as disposed, and Close succeeds.
- **Stop condition (P02.11): met.** F-01 is a residual gap, not a defect the change introduced. It is security-relevant, so the release gate (dev/README.md §7.0 item 2) still requires its disposition.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10, P02.11; audit-af917615; issue, change, prompt (closed) and report of 6a18c2a1; design-7d400678 v1.28 §7.9; the recipe `audit-work.yaml`.
- **Code read:** `services/audits.py` in full; `plugins/audits/screen.js`; `ai/core/src/scope.py`; the diffs of `orchestrator.py`, `chat/runner.py`, `chat/sessions.py`, `services/tasks.py` and `help-catalogue.yaml`; the writer's document output (`writer._create`, `dump`); both new test files.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0, offline. The suite was also run with Python 3.11.18 at the operator's request; that result and its finding are in audit-3da86f31.
- **Mutations:** each in its own clone of `f2d0910`, against the test files concerned.
- **Probes (scratch, not committed):**
  - **P1:** 14 engine reports with forged, unmarked, inexact and marked blocks and with entries in other formats, through `audits.report` and `audits.close`.
  - **P2:** `orchestrator.main_async` with a scripted provider and a free-text task without `audit-index.md`; the worker writes an archived report with the marker; the GUI service reads and closes it.
  - **P3:** an audit run whose worker tries `src/`, `ai/task.md`, `ai/config.yaml`, `run.json`, `mcp-run.json` and a `..` path.
  - **P4:** a planner document whose text values hold the marker and a dispositions block, written with `writer.dump`.
  - **P5:** T08 documents with string findings, a findings list, duplicate ids and an unknown severity.
- **Not re-run:** the browser smoke S1 to S3 of report §3.0.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `help-catalogue.yaml` holds the screens `tasks` (anchor `70-task-register`) and `audits` (anchor `100-audits`) in navigation order. 13 and 9 control texts cover the ids that `app.js` derives (A1 runs the real screens under Node). K1 killed | Met |
| FR-02 | `_dispositions_span` accepts a block only when the last non-empty line before its fence is exactly the marker; in an engine report it must also be the last element. `_archive_report` replaces `aigo-gui:` in any letter case before the file reaches the archive, and logs a warning. An unmarked block is ignored, reported and left in place. K3, K4, X1 and X4 killed; P1 confirms inexact markers (other case, trailing no-break space) do not count. The marker constant exists once | Met (F-01) |
| FR-03 | `engine_findings` lists each block with a field, each block with other text, and field lines outside a block. K5 killed. The present rules are those of change-a0ffeb1d; what they still miss is a finding of that change (O-01) | Met |
| FR-04 | `write_scope` is `build_write_scope(root, [], [], state_dir)` when the recipe set is `audit` and no T03 deliverables exist, in worker and loop mode and for an inline task. P3: writes outside the state folder and to the engine's signal files are refused. K2 killed | Met |
| FR-05 | `start()` records `audit_request` in the prepare step, `_with_auditor` applies it to a proposal for the same target, a successful Accept clears it, and the index rebuild keeps it. K6 and X2 killed | Met |
| FR-06 | `register()` applies and writes facts only with rules; the other writers refuse without rules (`tasks.py:412`, `:544`). The symlink refusal of `report_path` has a test. K7, K8 and X3 killed | Met |
| Commit scope | The commits touch only the prompt's `deliverable.files` and the prompt move | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

**Report §5.0**

| Item | Assessment |
|---|---|
| 1 marked block that is not last | **Accept.** It fails safe: the findings become open again. No text explains why (O-04) |
| 2 every YAML fence is tried | **Accept.** An unclosed fence cannot hide the recorded block |
| 3 `(no location), <location>` | **Accept** |
| 4 cleared only for the same target | **Accept.** An index for another target does not answer the start |
| 5 no model chosen drops the planner's | **Accept.** The prompt says so (null means the reviewer role's model) |
| 6 recorded in the prepare step | **Accept.** A refused request leaves no trace (tested) |
| 7 control ids | **Accept** |
| 8 docstring of `scope.py` | **Accept.** Documentation only |
| 9 test layout | **Accept.** The import chain between test files has a cost: one file that does not compile stops others (audit-3da86f31 F-01) |

**Report §6.0**

| Item | Assessment |
|---|---|
| 1 second finding under one heading hidden | Resolved by change-a0ffeb1d (P1: high then low, both listed) |
| 2 unknown severities shown as "none" | Resolved by change-a0ffeb1d (`counts` holds the unknown severity) |
| 3 report that is not UTF-8 not listed | Resolved by change-a0ffeb1d |
| 4 free-text run keeps project-root containment | **Confirmed by P2: F-01** |
| 5 earlier dispositions have no marker | No action. They must be recorded again; this fails safe |
| 6 model only in the collapsed part of the card | No action. The model is the operator's own choice since FR-05 |
| 7 redundant test in `_apply_facts` | No action |
| 8 guide text on batch B1 | Resolved by change-a4efecdd FR-07 (see that audit) |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Security

### 5.1 Forged Dispositions

- **Auditor model, audit run:** not possible. The worker cannot write `ai/workspace/audit/` (FR-04), and the engine removes the marker from the report it archives (FR-02).
- **Planner model:** not possible. A T08 document is written with `yaml.safe_dump`; every continuation line is indented, and the marker counts only at the start of a line (P4: five shapes, none read).
- **Worker of an ordinary run with a T03 prompt:** not possible unless the approved deliverables name the audit folder.
- **Worker of a free-text run without audit recipes:** possible (**F-01**). `main_async` leaves `write_scope` at `None`, so only project-root containment applies. P2: the worker wrote `audit-1a2b3c4d-report.md` with one high finding, the marker and a `none` disposition. The view showed `open: []` and no warning, and Close moved the report.
  - The engine screen and engine-mcp refuse free-text tasks in loop and worker mode (`task_error`), so this needs a start on the command line.
  - Such a worker can write every file of the project, so the audit record is not the most valuable target. Hence severity low.

### 5.2 Hidden Findings

| Shape (P1) | Result |
|---|---|
| Two findings under one heading, fields repeated | Both listed |
| `- No findings.` beside field lines or other text | Listed |
| Unknown severity (`blocker`) | Listed, counted, blocks Close |
| Fields with other separators (U+2028) | Listed |
| Prose below a heading of another format; fields with `*` bullets after a complete finding | **Not listed, no warning** — see O-01 |

### 5.3 Write Scope of Audit Runs

- The scope is the state folder only. Signal files stay protected. A `..` path is resolved first and refused (P3).
- Inside the state folder the worker can still write the engine's log files and the task file copy of the audit (O-05).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding | Check | State |
|---|---|---|
| audit-af917615 F-01 | The suite passes on `main`; both entries present | Closed |
| audit-af917615 F-02, forged dispositions | §5.1; K3, K4 | Closed for audit runs; residual path F-01 |
| audit-af917615 F-02, hidden findings | The two shapes of that audit are listed; K5 | Closed as reported; other shapes: O-01 |
| audit-af917615 F-06 | K6, X2 | Closed |
| audit-af917615 F-07 | K8 | Closed |
| audit-af917615 F-08 | K7. With rules, `GET /api/tasks/` still writes facts, as FR-10 asks | Closed |
| Planner review P-01 | P3; K2 | Closed |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

Test files: `test_webui_b1_remediation.py`, `test_webui_help.py`, `test_webui_audits.py`, `test_webui_tasks.py`, `test_audit_run_scope.py`, `test_webui_hardening_services.py`.

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| K1 | Audits entry removed from the catalogue | 2 | A1, `test_h5_every_screen_has_a_catalogue_entry` |
| K2 | audit scope rule removed | 3 | A2 (both modes), A3 inline text |
| K3 | marker not required | 9 | A4, A5 |
| K4 | marker not removed from the archive | 6 | A5 |
| K5 | "No findings" always skips the block | 10 | A7, H21 |
| K6 | the planner's model wins | 9 | A8 |
| K7 | facts written without rules | 1 | A9 |
| K8 | symlink check of `report_path` removed | 2 | A10 |
| X1 | marked block need not be the last element | 1 | A6 |
| X2 | `audit_request` not cleared by Accept | 8 | A8 |
| X3 | symlinked reports listed | 2 | A10 |
| X4 | marker removed in the exact letter case only | 3 | A5 |

| Run at `f2d0910` | Result |
|---|---|
| Suite, `tests/engine tests/webui tests/core` | 2204 passed, 2 skipped, 0 failed |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | SR | `ai/engine/src/orchestrator.py:3225-3235`; `ai/webui/src/services/audits.py` `_dispositions_span` | **A free-text engine run can write recorded dispositions** (§5.1, P2). FR-02 rests on the statement that a marker in an archived report was written after the run. That holds only for reports that `_archive_report` copied. A run without a T03 prompt and without `audit-index.md` may write below `ai/workspace/audit/` directly, marker included. **Remediation:** protect `ai/workspace/audit/` (and `closed/`) from every worker write, for example as protected paths in the engine's scope check, unless the T03 deliverables name the file. Add a test with a free-text task |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (security-relevant):** text below a heading of another format, without `-` field lines, is neither listed nor reported (planner item 3, **confirmed**). FR-03 of this change does not promise more; change-a0ffeb1d FR-06 does. The finding is audit-a0ffeb1d F-01.
- **O-02 (pre-existing, change-af917615; security-relevant):** `t08_findings` skips entries that are plain strings, and a `findings` value that is a list, without a warning. Such a T08 audit shows no findings and can be closed (P5). The template uses mappings, but the audits of this repository write strings, so an auditor may do the same.
- **O-03 (pre-existing, change-af917615; security-relevant):** two T08 findings with the same id share one disposition. P5: a disposition for the low `F-1` also closed the high `F-1`.
- **O-04:** when text is appended after the recorded block of an engine report, its dispositions stop counting without a warning. This fails safe.
- **O-05 (pre-existing):** a worker may write `engine_*.LOG` and `mcp-*.log` in the state folder, from which the run history and the gate results are read.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-6a18c2a1"
  title: "Verification audit — change-6a18c2a1 remediation of RC1 batch B1"
  date: "2026-12-22"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main f2d0910; commits 6b7fb7b, d337264, 9dfb93c, 2a71de5, 0213cf6, 6e75d6a, 90e5bbb (base a7ef449)"
  criteria:
    - "change-6a18c2a1 rational.requirements FR-01 to FR-06"
    - "prompt-6a18c2a1 A1 to A10, K1 to K8 and success criteria"
    - "report-6a18c2a1 §5.0 items 1 to 9 and §6.0 items 1 to 8"
    - "findings named as closed: audit-af917615 F-01, F-02, F-06, F-07, F-08; planner review P-01"
    - "design-7d400678 v1.28 §7.9; governance P02"
    - "security: forged and hidden dispositions and findings; write scope of audit and free-text runs"
  exclusions:
    - "Smoke S1 to S3 (not re-run; report §3.0)"
    - "Visual parity (combined RC1 live check, V-10)"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/engine/src/orchestrator.py:3225"
      id: "F-01"
      description: "Security-relevant: a free-text engine run without audit recipes can write an archived audit report with the GUI's marker; its dispositions count and Close succeeds"
  info: []

observations:
  - "O-01 (security-relevant): text below a heading of another format is not listed (audit-a0ffeb1d F-01)"
  - "O-02 (pre-existing, security-relevant): T08 findings written as strings or as a list are skipped without a warning"
  - "O-03 (pre-existing, security-relevant): two T08 findings with one id share one disposition"
  - "O-04: text after the recorded block of an engine report voids the dispositions without a warning"
  - "O-05 (pre-existing): a worker may write engine log files in the state folder"

metrics:
  items_audited: 6
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "F-01: protect ai/workspace/audit/ from worker writes"
  - "O-02, O-03: list or report every T08 finding entry; refuse duplicate ids"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-6a18c2a1"
  related_audits:
    - "audit-af917615"
    - "audit-3da86f31"
    - "audit-a0ffeb1d"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0). f2d0910: 2204 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. K1 to K8 and X1 to X4 killed. Probes P1 to P5 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial verification audit of change-6a18c2a1"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

- **Stop condition (P02.11): met for change-6a18c2a1.** No acceptance criterion is unmet, there is no regression, and the change introduced no defect of medium severity or higher.
- **Rounds:** this change is the one remediation round of change-af917615. Remaining items go to `dev/task.md` and do not hold either change open (P02.11).
- **Before the release:** F-01 is a security-relevant low finding, which P02.11 treats as medium and dev/README.md §7.0 item 2 requires to be closed. O-02 and O-03 are pre-existing and create no work by themselves; since they affect the same record, the planner should decide on them together with F-01 and audit-a0ffeb1d F-01.
- **Closure:** after the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial verification audit of change-6a18c2a1 |

---

Copyright (c) 2026 William Watson. MIT License.
