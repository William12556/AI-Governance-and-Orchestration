# Verification Audit — Quarantine in ai/deprecated/, Release Candidates (change-69f29917)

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

- **Subject:** change-69f29917, `ai/deprecated/` in place of `ai-local/` and release candidates (FR-01 to FR-06). change-78bead3c has its own audit of the same date.
- **State audited:** `origin/main` at `d97e472133fa4afd0e605995a1af78e655fef853`. Commits `a6c95a1` to `4f746f8`; base `a6482d4`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no source code, test or existing document.
- **Verdict:**
  - FR-02 to FR-06 are met. FR-01 is met with one exception for a linked `ai/workspace` (F-01).
  - No probe lost, deleted or overwrote a project file, also after a failure or a kill at any step and in the next run.
  - X1, X5, X6, X7 and X9 are killed. Of twelve further mutations eight are killed and four survive (F-04).
  - Suite: 3217 passed, 5 skipped, 0 failed with Python 3.11.18 and with 3.13.18. Both checkers: 0 errors.
- **Findings:** 2 low, 2 info, none security-relevant. No critical, high or medium finding, and no regression.
  - **F-01 (low, not introduced):** a linked `ai/workspace` receives the missing workspace folders outside `ai/`.
  - **F-02 (low, not introduced):** `migrate-layout.sh` moves files out of a linked `ai/ael` or `ai/src`.
  - **F-03 (info, introduced):** after an interruption at the last steps of the move an empty `ai-local/` remains with a wrong note.
  - **F-04 (info, introduced):** three safeguards of the move have no test that fails without them.
- **Stop condition (P02.11): met,** with the reading of FR-01 given in §11.0.
- **Release gate, findings part (dev/README.md §7.0 item 2): met** for this change.
- **Not run:** anything on macOS (§2.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** issue, change, closed prompt and report 1.0; governance 12.20 P10.2 and P10.6; `docs/guide-install.md` §3.3 to §3.5; dev/README.md §7.0 and §7.1; governance P02.10 and P02.11.
- **Code read:** `bin/propagate.sh`, `bin/migrate-layout.sh` and `bin/release.sh` completely, the diff of the other files.
- **Environment:** Linux; Python 3.11.18 and 3.13.18; rsync; bash 5 and bash 3.2.39 (Ubuntu build).
- **Mutations:** each in its own clone of `d97e472`, against the two new test files (79 tests), with Python 3.13.18; one unmutated clone as control.
- **Probes** (scratch, not committed): small framework repositories and projects with real git, checksums of every file before and after. Controls at `a6482d4` for links.

**Compatibility with macOS.** The three scripts give no message with `bash -n` under bash 3.2.39, and the code review found no construct of a later bash and no GNU-only option. The refusals of `mv -n` are recognised by the state of the files, not by its exit code.

| Not run here | Substitute |
|---|---|
| bash 3.2.57 of macOS | bash 3.2.39: both new test files, 531 faults and 140 random projects (§5.1) |
| BSD `find`, `sort -z`, `mv -n`, `mktemp`, `tail`, `xargs`, `rmdir`, `readlink` | Code review only |
| BSD `tar` | `bsdtar` of Linux: tests of `release.sh` pass (15) |
| rsync of macOS (openrsync or 2.6.9) | None |
| Case-insensitive file system | None: a test volume could not be mounted. The refusal is tested on Linux by name only |
| A real release on GitHub | Stand-ins for git and gh |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 Quarantine in `ai/deprecated/` | Declared in `EXCLUDES`, `is_declared` and `list0`; part of the snapshot. X1, X9, N4, N6 killed. All refusals before the first change (§5.2) | **Met** |
| FR-01 "It writes nothing outside ai/" | Links at the declared paths, in the framework folders and in both quarantine folders (§5.3) | **Met, except** for a linked `ai/workspace` (F-01) |
| FR-01 Present guarantees stay | Fault injection and random projects (§5.1): nothing deleted or overwritten | **Met** |
| FR-02 Own `.gitignore` | `make_quarantine`; an existing file is not changed; a relocated `.gitignore` never takes its place. N7 killed | **Met** |
| FR-03 Move of `ai-local/` | Recognition, cases (a) and (b), free names, log row, notes. X5, X6, X7, N2, N3, N5 killed. The first line of every log that a former version created is the one that the recognition expects (git history) | **Met** (F-03, F-04 are info) |
| FR-04 Other scripts | `migrate-layout.sh` (N9 killed; §5.1), `migrate-terms.py`, `tar --exclude='ai/deprecated'` | **Met** (F-02 is older) |
| FR-05 Governance 12.20, guides | Diff read; tests Q5 | **Met**; "only inside ai/" is subject to F-01 |
| FR-06 Release candidates | The form is checked before the first call (§5.4). N10 killed | **Met** |
| Commit scope | Each commit touches only files of `deliverable.files` and the prompt move; in the four existing tests only the folder name or the governance version changed | **Met** |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-69f29917 | Assessment |
|---|---|
| §3.0 remark on X1 (`list0` protects the content as well) | **Confirmed**; N8 shows the reverse |
| §5.0, 1 to 5 and 7 to 12 | **Accept** |
| §5.0, 6 order of the move | **Accept.** After every fault the next run moved the rest and lost nothing; F-03 is the only trace |
| §6.0, 1 and 2 | **Confirmed**; not repeated here |
| §6.0, 3 rsync and equal files | **Accept.** The backup exists, so nothing is lost |
| §6.0, 4 case-insensitive file systems | Outstanding (operator) |
| §6.0, 5 comment in `dev/smoke/config-mistral.reference.yaml` | Resolved with `d97e472` |
| §6.0, 6 `dev/smoke/ai-local/` | **Accept** |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Probes

### 5.1 No File Is Lost

| Probe | Result |
|---|---|
| `propagate.sh --yes`: the n-th call of `mv`, `cp`, `mkdir`, `mktemp`, `rmdir`, `rsync`, `tail`, `date` or `find` fails, or the script is killed before or after it; four projects: without `ai-local/`, case (a), case (a) with an own `.gitignore`, case (b); then a normal run | 882 faults, half with bash 3.2: every file kept, nothing outside `ai/` changed, the next run completes and the run after it is up to date. In 28 cases an empty `ai-local/` remains (F-03) |
| `migrate-layout.sh --apply`: the same with `mv`, `mkdir` and `date`, with and without `ai-local/`; then a commit, the next run and `propagate.sh` | 180 faults, half with bash 3.2: every file kept, both later runs end with exit 0 |
| Random projects (names with blanks, line feeds, dashes; links; used and empty folders) | 340 projects, 140 with bash 3.2: 184 applied, 156 refused, no loss, no change before a refusal |
| Files and folders without write or read permission, without root rights | No loss; exit 3 or 1, and the next run completes |
| A file appears at a destination, or in `ai-local/`, during the move | Exit 3 before the copy; both files kept |

### 5.2 Refusals

- In all runs with exit 3 for a refusal the project was unchanged, byte for byte.
- Refused: `ai/deprecated` as a link or file, another letter case, `RELOCATED.md` that is no regular file, a dangling `config.yaml` and a link inside `ai/deprecated/` on the way of a relocation. `migrate-layout.sh` refuses the same for its folders.
- With a dangling link at `ai/workspace` the script ends with exit 1 after the copy, because the folders cannot be created; the same at `a6482d4` (O-01).

### 5.3 Links

| Link to a folder outside the project's `ai/` | Result |
|---|---|
| `ai/deprecated`, a folder in it, a folder in `ai-local/` that a relocation needs | Refused, unchanged |
| `ai-local`, `ai/engine`, `ai/governance`, `ai/state`, `ai/logs`, `ai/chat`, `ai/workspace/design`, an own folder, `ai/deprecated/.gitignore` | Nothing written to the target |
| **`ai/workspace`** | **The missing workspace folders are created in the target, exit 0; the same at `a6482d4` (F-01)** |
| `migrate-layout.sh`: `ai/deprecated`, its `retired-5bcd46ad/src`, `ai-local`, `ai/templates` | Refused, or nothing changed in the target |
| **`migrate-layout.sh`: `ai/ael`, `ai/src`** | **Files move from the target into `ai/`; the same at `a6482d4` (F-02)** |

### 5.4 Refused Versions

With stand-ins for git, gh and tar, under both versions of bash: no argument, two arguments, an empty one and 16 other forms gave exit 1 and **no call**, among them `v1.0.0-rc.0`, `-rc.01`, `-RC.1`, `v1.0.0-beta.1`, a trailing blank or line feed, a second line, and digits of other scripts. `v1.0.0` and `v1.0.0-rc.1` were accepted. `v01.0.0` is accepted too, as before (O-02).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Point of issue-69f29917 | State |
|---|---|
| Relocated files leave `ai/` | **Closed** (FR-01, FR-03) |
| The quarantine reaches the repository when `.gitignore` misses a line | **Closed** (FR-02); `git status` shows nothing of the folder |
| A release candidate cannot be published | **Closed** (FR-06), verified with stand-ins |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| X1 | `deprecated` missing in `is_declared` | 1 | Q1 |
| X5 | Recognition without the first line | 3 | Q3 |
| X6 | Case (a) also when `ai/deprecated/` is used | 6 | Q3, Q4 |
| X7 | Destination names without the content of `ai-local/` | 1 | Q3 |
| X9 | `ai/deprecated/` left out of the snapshot | 1 | Q1 |
| N1 | `move_old` with `mv -f` and without the test of the destination | 0 | **Survives** (F-04) |
| N2 | The log of `ai-local/` moves first | 1 | Q3 |
| N3 | A file in the way is not refused in the plan | 1 | Q3 |
| N4 | `ai-local/` left out of the snapshot | 1 | Q1 |
| N5 | `.gitignore` of `ai-local/` gets no free name | 2 | Q3 |
| N6 | A link or file at `ai/deprecated` is not refused | 2 | Q1 |
| N7 | `.gitignore` is no reserved name | 2 | Q2 |
| N8 | `ai/deprecated/` not left out in `list0` | 0 | **Survives;** equivalent, because `is_declared` protects the folder as well |
| N9 | `migrate-layout.sh` checks only `ai/deprecated` for a link | 1 | Q4 |
| N10 | `-rc.0` and `-rc.01` accepted | 2 | Q6 |
| N11 | The folder name of case (b) is not tested for being free | 0 | **Survives** (F-04) |
| N12 | New files in `ai-local/` during the move are not noticed | 0 | **Survives** (F-04) |
| Control | No mutation | 0 | 76 passed, 3 skipped |

The counts of the X mutations equal those of the report.

| Run at `d97e472` | Result |
|---|---|
| Suite, `tests/core tests/engine tests/webui`, Python 3.11.18 | 3217 passed, 5 skipped, 0 failed |
| Suite, Python 3.13.18 | 3217 passed, 5 skipped, 0 failed |
| Both new test files with bash 3.2.39 | 76 passed, 3 skipped (root) |
| The three skipped tests without root rights, both versions of bash | 3 passed each |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |
| `bash -n` (both versions); `shellcheck -S warning` | No message; SC2034 in `release.sh` (pre-existing) |

The suite ran once for both audits, as separate pytest processes, up to four at a time and beside the probes; each test file is counted once.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

No remediation is drafted.

| Id | Severity | Security-relevant | Introduced | Location | Finding |
|---|---|---|---|---|---|
| F-01 | Low | No | Behaviour: no (same at `a6482d4`). The statement that it contradicts: yes, `c2f22e0` | `bin/propagate.sh:163` (`create_workspace_folders`), called at `:915` | **A linked `ai/workspace` receives folders outside `ai/`.** Evidence: with `ai/workspace` as a link to a folder outside the project, the run creates the missing folder `design` in the target and ends with exit 0 (§5.3). FR-01, governance P10.6 and `guide-install.md` §3.3 say that the script writes only inside `ai/`. Low, because only empty folders with the names of the manifest are created, they are listed in the preview, the operator has set the link, and no file is changed |
| F-02 | Low | No | No (same at `a6482d4`) | `bin/migrate-layout.sh:183` | **The layout migration moves files out of a linked folder.** Evidence: with `ai/ael` or `ai/src` as a link, `config.yaml` or `govwatch.py` leaves the target and is then in `ai/` (§5.3). `scope.summary` of the change says that the scripts write nothing outside `ai/`. The change adds the check for links to the destinations only. Low, because no content is lost, the plan lists the move, and the script runs once per project of the old layout |
| F-03 | Info | No | Yes, `112774d` | `bin/propagate.sh:477` and `old_failed` | **An empty `ai-local/` can remain with a wrong note.** Evidence: when the script is interrupted, or `rmdir` fails, after the log has moved, the files are all in `ai/deprecated/`; every later run leaves the empty folder and prints "ai-local/ was not created by propagation; left in place" (28 of 882 faults). The error text says that the rest is in `ai-local/`, which is empty. Nothing is lost; the operator can remove the folder |
| F-04 | Info | No | Yes, `112774d` | `tests/engine/test_quarantine_deprecated.py` | **Test gap: N1, N11 and N12 survive.** They remove the safeguards for a destination that appears during the move, for a taken folder name, and for a new file in `ai-local/` during the move. Probes show that the code handles all three (§5.1). Without the first a file would be overwritten; without the other two the run stops with exit 3 and loses nothing |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

These create no work by themselves (P02.10.1).

- **O-01:** pre-existing: a dangling link at `ai/workspace` ends the run with exit 1 after the copy instead of a refusal before it.
- **O-02:** pre-existing: `release.sh` accepts leading zeros such as `v01.0.0`.
- **O-03:** pre-existing pattern: when an existing `RELOCATED.md` cannot be written and there is no `ai-local/`, the run ends with exit 1, not 3; nothing is copied or lost.
- **O-04:** the test of the version rows and names that end with a line feed: report §6.0 items 1 and 2.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-69f29917"
  title: "Verification audit — change-69f29917 quarantine in ai/deprecated/, release candidates"
  date: "2026-12-26"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main d97e472; change-69f29917 commits a6c95a1 to 4f746f8 (base a6482d4)"
  criteria:
    - "change-69f29917 rational.requirements FR-01 to FR-06; scope.out_of_scope is binding"
    - "prompt-69f29917 Q1 to Q6, X1, X5, X6, X7, X9"
    - "report-69f29917 sections 5.0 and 6.0"
    - "the questions of the audit request on loss of files, refusals, links, macOS and release.sh"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope list of change-69f29917"
    - "macOS: bash 3.2.57, BSD tools, rsync, case-insensitive file system (operator)"
    - "A real release on GitHub; propagation to solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "bin/propagate.sh:163 create_workspace_folders"
      id: "F-01"
      description: "Not security-relevant, behaviour not introduced: with ai/workspace as a link the missing workspace folders are created outside ai/, against the new statement of FR-01, P10.6 and the guide"
    - location: "bin/migrate-layout.sh:183"
      id: "F-02"
      description: "Not security-relevant, not introduced: files are moved out of the target of a linked ai/ael or ai/src"
  info:
    - location: "bin/propagate.sh:477 and old_failed"
      id: "F-03"
      description: "Not security-relevant, introduced by 112774d: after an interruption at the last steps of the move an empty ai-local/ remains with a wrong note"
    - location: "tests/engine/test_quarantine_deprecated.py"
      id: "F-04"
      description: "Not security-relevant, introduced by 112774d: test gap, the mutations N1, N11 and N12 survive"

observations:
  - "O-01 (pre-existing): a dangling link at ai/workspace gives exit 1 after the copy"
  - "O-02 (pre-existing): release.sh accepts leading zeros"
  - "O-03 (pre-existing pattern): an unwritable RELOCATED.md gives exit 1 instead of 3"
  - "O-04: items 1 and 2 of report section 6.0"

metrics:
  items_audited: 6
  findings_total: 4
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 2
    info: 2

recommendations:
  - "F-01, F-02: record in dev/task.md as deferred (P02.11)"
  - "F-03, F-04: take up when bin/propagate.sh or its tests change next"

traceability:
  design_refs:
    - "governance P10.2, P10.6, P00.13"
  issue_refs:
    - "issue-69f29917"
  related_audits:
    - audit_ref: "audit-78bead3c"
      relationship: "same audit session"

notes: "Linux; Python 3.11.18 and 3.13.18 each 3217 passed, 5 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. X1, X5, X6, X7, X9 and eight of twelve further mutations killed. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-26"
    changes: ["Initial verification audit of change-69f29917"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Release Gate

| Question | change-69f29917 |
|---|---|
| Unmet acceptance criterion? | No, with the reading below |
| Regression? | No |
| Introduced defect of medium severity or higher? | No; F-03 and F-04 are info |
| **Stop condition (P02.11)** | **Met** |

**Reading of FR-01.** Taken literally, "It writes nothing outside ai/" is not met for a project whose `ai/workspace` is a link (F-01). This audit does not count it as an unmet criterion: the issue concerns relocated files, which stay in `ai/`; the folders are created where the operator's own link points; and the behaviour is older than the change. If the planner reads the sentence literally, F-01 needs a remediation or a corrected sentence before the change closes.

F-01 to F-04 need no remediation round (dev/README.md §7.1 rule 3); the planner records them in `dev/task.md` (rule 4).

**Release gate, dev/README.md §7.0 item 2, findings part: met** for this change.

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No** |
| Security-relevant low finding open? | **No** |
| Basis for the older audits | audit-0c72a526 §11.0; not repeated here |

**Still required for the release:** the suite on macOS (operator), which covers the points of §2.0 that were not run, and the propagation to solax-modbus. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-26 | Initial verification audit of change-69f29917 |

---

Copyright (c) 2026 William Watson. MIT License.
