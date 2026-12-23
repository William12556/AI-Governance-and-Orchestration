Created: 2026 December 24

# Markdown Conflict Review — 2026-12-24 (report-09088d6c)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: ai-local/ Committed in the RC1 Live Check](#40-finding-1-ai-local-committed-in-the-rc1-live-check)
- [5.0 Finding 2: FR-07 in Version 1.5 of the GUI Guide](#50-finding-2-fr-07-in-version-15-of-the-gui-guide)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in the Markdown documents changed in the review window that conflict with other documents of the project. Only conflicts substantiated by quoted passages are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-23 00:54 +0100 to 2026-12-24 00:54 +0100 (Europe/Berlin).
- Commit range: `c1c7204..6d726f5` (base is the parent of the oldest commit in the window, `cc6e53b`).
- Uncommitted changes: included; the working tree holds uncommitted changes to `dev/task.md` and `dev/test/test-7d400678-live-check-rc1.md`.
- Documents searched: 594 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports.
- Changed documents: 19. `dev/prompt/closed/prompt-ee853b77-webui-rc1-gate-findings.md` appears in the diff of the range but was moved before the window and is not included.
- Audit records, closed prompts, implementation reports and Version History rows were treated as historical, except where a row misstates its own content.
- Test counts, Python versions, mutation ranges and finding identifiers in `dev/task.md` were compared with the reports and audits they cite; they agree.
- Internal links and heading anchors of all changed documents were checked; none is broken.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/engine/doc/guide-engine-operations.md` | Modified | 278f659, 2e00f54, c2fbdd8 |
| `ai/webui/doc/guide-webui.md` | Modified | 478c964, 278f659, 2e00f54 |
| `dev/audit/audit-0c72a526-verification-2026-12-23.md` | Added | ded34d4 |
| `dev/audit/audit-9981cccd-verification-2026-12-23.md` | Added | 21acf8b |
| `dev/audit/audit-ee853b77-verification-2026-12-23.md` | Added | 0d79e25 |
| `dev/change/change-0c72a526-webui-rc1-key-overlap.md` | Added, modified | 0f61281, 9b0df7e |
| `dev/change/change-9981cccd-webui-rc1-state-reads-and-addresses.md` | Added, modified | 690be9e, d0c4a44 |
| `dev/change/change-ee853b77-webui-rc1-gate-findings.md` | Modified | 82f7ebb |
| `dev/issue/issue-0c72a526-webui-rc1-key-overlap.md` | Added | 0f61281 |
| `dev/issue/issue-9981cccd-webui-rc1-state-reads-and-addresses.md` | Added | 690be9e |
| `dev/issue/issue-ee853b77-webui-rc1-gate-findings.md` | Modified | 82f7ebb |
| `dev/prompt/closed/prompt-0c72a526-webui-rc1-key-overlap.md` | Added, renamed from `dev/prompt/` | 0f61281, c461fde |
| `dev/prompt/closed/prompt-9981cccd-webui-rc1-state-reads-and-addresses.md` | Added, renamed from `dev/prompt/` | 690be9e, 53a919c |
| `dev/reports/report-0c72a526-webui-rc1-key-overlap.md` | Added | c461fde |
| `dev/reports/report-9981cccd-webui-rc1-state-reads-and-addresses.md` | Added | 53a919c |
| `dev/reports/report-ee853b77-webui-rc1-gate-findings.md` | Modified | 6f50a65 |
| `dev/requirements/requirements-7d400678-web-gui.md` | Modified | d0c4a44 |
| `dev/task.md` | Modified; uncommitted changes | 82f7ebb, 690be9e, d0c4a44, 0f61281, 9b0df7e, 6d726f5, working tree |
| `dev/test/test-7d400678-live-check-rc1.md` | Added, modified; uncommitted changes | d0c4a44, 6d726f5, working tree |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: ai-local/ Committed in the RC1 Live Check

Step P3 of the live-check checklist commits the propagation quarantine folder of the downstream project. The governance model and the task register state that this folder is excluded from git.

`dev/test/test-7d400678-live-check-rc1.md:79` (uncommitted change):

> git add ai ai-local

`dev/test/test-7d400678-live-check-rc1.md:379` (uncommitted change):

> | 1.2 | 2026-12-23 | §2.0: P2 names the two expected relocations; P3 also commits `ai-local/` |

`ai/governance/software-engineering/governance.md:656`:

> ├── ai-local/                 # Project files relocated from ai/ by propagation (see RELOCATED.md; excluded from git)

`ai/governance/software-engineering/governance.md:589`, in the `.gitignore` template that P01 requires in the project root (from line 543):

> ai-local/

`ai/governance/software-engineering/governance.md:617`:

> bin/propagate.sh never deletes a file; a locally edited framework file is copied to ai-local/ before it is overwritten; the human deletes relocated files after review

`dev/task.md:50`:

> quarantine for retired framework files and misplaced project files that propagation relocates, ignored by git, deleted by the operator after review

- **Classification:** Confirmed.
- **Severity:** Medium. An operator or agent following P3 commits relocated project content and retired framework files into the downstream history, which governance P10.6 and the `.gitignore` template exclude. Where the downstream `.gitignore` follows the template, the command fails for `ai-local`. §12.0 records P1 to P5 as passed with solax-modbus commit `49a7ebc`; whether that commit contains `ai-local/` cannot be determined from this repository.
- **Suggested resolution:** `dev/test/test-7d400678-live-check-rc1.md` should change: P3 should read `git add ai`, and version row 1.2 should drop "P3 also commits `ai-local/`". If committing `ai-local/` was intended, the governance model must change instead, by a triple. In either case, solax-modbus commit `49a7ebc` should be checked for files below `ai-local/`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: FR-07 in Version 1.5 of the GUI Guide

Version row 1.5 of the GUI guide, dated 2026-12-22, was extended in the window to name FR-07 of change-ee853b77. The change record states that FR-07 was added on 2026-12-23.

`ai/webui/doc/guide-webui.md:359` (edited by commit `478c964`, 2026-12-23):

> | 1.5 | 2026-12-22 | §10.0: a heading without text, a repeated key; §17.0: links in the engine's state folder, test run records (change-ee853b77 FR-01, FR-03, FR-07, after change-a4efecdd) |

`dev/change/change-ee853b77-webui-rc1-gate-findings.md:130`:

> changes: ["FR-06 with a change of the manifest loader; FR-07 added: test run records behind a link; operator decision 2026-12-23"]

The row previously read "§17.0: links in the engine's state folder (change-ee853b77 FR-01, FR-03, after change-a4efecdd)". The edit rewrites a historic version row, which `dev/task.md` lists as a defect class in the row of work item `7d400678` ("F-03 historic version-history rows rewritten (restore them; limit H2 to text outside version histories)").

- **Classification:** Confirmed.
- **Severity:** Low. A reader dating the guide content for test run records from the version history obtains a date one day before the requirement existed.
- **Suggested resolution:** `ai/webui/doc/guide-webui.md` should change: restore row 1.5 to its earlier text and record the §17.0 text on test run records (change-ee853b77 FR-07) in row 1.6 or a new row dated 2026-12-23.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. The uncommitted §12.1 of `dev/test/test-7d400678-live-check-rc1.md` records two release-blocking medium defects (LC7-08, LC7-09) and an operator decision of 2026-12-23 to correct the wording of CON-06 and of the Access tab (LC7-06). Neither `dev/task.md` nor `dev/requirements/requirements-7d400678-web-gui.md` records these yet; `dev/task.md` records only LC7-01. This is consistent with work in progress.
2. Version row 1.3 of the same checklist reads "§12.0: results of P1 to W3", while §12.0 records results up to E8. The row is uncommitted and is expected to be updated with the remaining results.
3. `ai/engine/doc/guide-engine-operations.md` §2.4 states more than the engine does in two cases already recorded as info findings: audit-0c72a526 F-01 (the SHIP sentence) and audit-9981cccd F-03 (`--task` with another name of the state folder). Both are listed for after RC1 in `dev/task.md`; they are not reported again here.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Correct step P3 and version row 1.2 of `dev/test/test-7d400678-live-check-rc1.md` before the checklist is committed, and check solax-modbus commit `49a7ebc` for `ai-local/` content (Finding 1).
2. Restore version row 1.5 of `ai/webui/doc/guide-webui.md` and record FR-07 in a row dated 2026-12-23 (Finding 2).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-24 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
