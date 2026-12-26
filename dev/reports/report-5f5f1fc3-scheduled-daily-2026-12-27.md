Created: 2026 December 27

# Markdown Conflict Review — 2026-12-27 (report-5f5f1fc3)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Status of the macOS Suite for change-78bead3c](#40-finding-1-status-of-the-macos-suite-for-change-78bead3c)
- [5.0 Observations](#50-observations)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in the Markdown documents changed in the review window that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-26 00:54 +0100 to 2026-12-27 00:54 +0100 (Europe/Berlin).
- Commit range: `f471c14..4221eaa` (base is the parent of the oldest commit in the window, `ea6dd0a`).
- Uncommitted changes: checked; the working tree held no uncommitted or untracked `*.md` changes.
- Documents searched: 604 non-excluded `*.md` files.
- Assertions checked: the replacement of `ai-local/` by `ai/deprecated/` (governance 12.20, both guides, `dev/test/test-7d400678-live-check-rc1.md`), the list of declared project files, release candidates and `bin/bootstrap.sh`, the questions rule in `CLAUDE.md`, the protection of `audit-report.md` in `design-ael-orchestrator.md` §5.7, work item states in `dev/task.md`, and internal links and heading anchors of all changed documents.
- Historical records (closed prompts, audit records, Version History tables, dated reports) were not treated as conflicts.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `CLAUDE.md` | Modified | `4221eaa` |
| `ai/governance/software-engineering/governance.md` | Modified | `c2f22e0` |
| `dev/audit/audit-69f29917-verification-2026-12-26.md` | Added | `96e7ce0` |
| `dev/audit/audit-78bead3c-verification-2026-12-26.md` | Added | `96e7ce0` |
| `dev/change/change-69f29917-quarantine-in-ai-deprecated.md` | Added | `a6482d4` |
| `dev/design/design-ael-orchestrator.md` | Modified | `a6482d4` |
| `dev/issue/issue-69f29917-quarantine-in-ai-deprecated.md` | Added | `a6482d4` |
| `dev/prompt/closed/prompt-69f29917-quarantine-in-ai-deprecated.md` | Added, then renamed from `dev/prompt/` | `a6482d4`, `4f746f8` |
| `dev/reports/report-69f29917-quarantine-in-ai-deprecated.md` | Added | `4f746f8` |
| `dev/reports/report-78bead3c-webui-rc1-live-check-corrections.md` | Modified | `a75b3a2` |
| `dev/task.md` | Modified | `a6482d4`, `d97e472`, `e998540`, `4221eaa` |
| `dev/test/test-7d400678-live-check-rc1.md` | Modified | `a6482d4`, `e998540`, `4221eaa` |
| `docs/guide-getting-started.md` | Modified | `c2f22e0` |
| `docs/guide-install.md` | Modified | `c2f22e0`, `3e34878`, `a2b42d7` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Status of the macOS Suite for change-78bead3c

`dev/task.md:52` (row `78bead3c`):

> Next: macOS suite, short live check (`test-7d400678-live-check-rc1` §13.0), release gate.

`dev/task.md:50` (row `69f29917`):

> The macOS suite passed 2026-12-26 (3222)

`dev/test/test-7d400678-live-check-rc1.md:378` and `:392`:

> Confirms change-78bead3c and change-69f29917 in use. Start condition: both changes audited, the suite passed on macOS.

> | Start condition | Met 2026-12-26: both audits done; suite on macOS (Python 3.11.14, bash 3.2.57) 3222 passed.

The test document records one macOS suite run that covers both changes and declares the start condition met. Commit `4221eaa` removed the macOS suite from the next steps of row `69f29917` but left it in row `78bead3c`.

- Classification: Confirmed.
- Severity: Low. A reader of the task register may run the macOS suite again or hold the short live check back.
- Resolution: `dev/task.md` row `78bead3c` changes: record that the macOS suite passed on 2026-12-26 (3222) and name the short live check and the release gate as next steps.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations

1. `dev/task.md:28` (row 8a, Active) directs the operator to the downstream `ai-local/` folders. Row `69f29917` and governance P10.6 (line 619) state that an `ai-local/` moves into `ai/deprecated/` with the next propagation. The row is correct for projects not yet propagated and becomes stale for each project after its propagation. No finding is raised.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Correct row `78bead3c` of `dev/task.md` as stated in Finding 1.
2. When the propagation of step R1 in `test-7d400678-live-check-rc1` §13.0 is done, revise row 8a of `dev/task.md` to name `ai/deprecated/` for that project.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-27 | Initial report (scheduled daily review) |

---

Copyright (c) 2026 William Watson. MIT License.
