Created: 2026 December 25

# Markdown Conflict Review — 2026-12-25 (report-a2b5b289)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: ai-local/ Committed in the RC1 Live Check](#40-finding-1-ai-local-committed-in-the-rc1-live-check)
- [5.0 Observations](#50-observations)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in the Markdown documents changed in the review window that conflict with other documents of the project. Only conflicts substantiated by quoted passages are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-24 00:54 +0100 to 2026-12-25 00:54 +0100 (Europe/Berlin).
- Commit range: `6d726f5..de8b1ae` (base is the parent of the oldest commit in the window, `9946ee4`).
- Uncommitted changes: checked; the working tree holds no uncommitted Markdown changes.
- Documents searched: 597 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports.
- Changed documents: 6. Commit `9946ee4` adds only a scheduled report and is excluded.
- Checked against other documents: requirement and constraint identifiers (CON-06, CON-09, CON-11, FR-09-06, FR-09-08, FR-10-02, FR-13-05, FR-13-06), `dev/README.md` §7.0 and §7.1, governance P00.14.4 and P10.6, design `design-7d400678` sections and version, the `mcp_servers` key, the tool round limit, the observation identifiers LC7-01 to LC7-21 across the issue, change, prompt, task register and test record, and the code paths, functions and tests named in the prompt.
- Internal links and heading anchors of all changed documents were checked; none is broken.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/change/change-78bead3c-webui-rc1-live-check-corrections.md` | Added | de8b1ae |
| `dev/issue/issue-78bead3c-webui-rc1-live-check-corrections.md` | Added | de8b1ae |
| `dev/prompt/prompt-78bead3c-webui-rc1-live-check-corrections.md` | Added | de8b1ae |
| `dev/requirements/requirements-7d400678-web-gui.md` | Modified | de8b1ae |
| `dev/task.md` | Modified | de8b1ae |
| `dev/test/test-7d400678-live-check-rc1.md` | Modified | de8b1ae |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: ai-local/ Committed in the RC1 Live Check

Step P3 of the live-check checklist commits the propagation quarantine folder of the downstream project. The governance model and the task register state that this folder is excluded from git. The finding was reported in report-09088d6c §4.0 against the uncommitted text; commit `de8b1ae` committed the text unchanged.

`dev/test/test-7d400678-live-check-rc1.md:79`:

> git add ai ai-local

`dev/test/test-7d400678-live-check-rc1.md:389`:

> | 1.2 | 2026-12-23 | §2.0: P2 names the two expected relocations; P3 also commits `ai-local/` |

`ai/governance/software-engineering/governance.md:656`:

> ├── ai-local/                 # Project files relocated from ai/ by propagation (see RELOCATED.md; excluded from git)

`ai/governance/software-engineering/governance.md:589`, in the `.gitignore` template of P10.2:

> ai-local/

`ai/governance/software-engineering/governance.md:617`:

> bin/propagate.sh never deletes a file; a locally edited framework file is copied to ai-local/ before it is overwritten; the human deletes relocated files after review

`dev/task.md:50`:

> quarantine for retired framework files and misplaced project files that propagation relocates, ignored by git, deleted by the operator after review

- **Classification:** Confirmed.
- **Severity:** Medium. The checklist remains the procedure for the short live check that `change-78bead3c` plans before the release gate. An operator or agent following P3 commits relocated project content and retired framework files into the downstream history, which governance P10.6 and the `.gitignore` template exclude. Where the downstream `.gitignore` follows the template, `git add` refuses the `ai-local` path. Whether solax-modbus commit `49a7ebc` contains `ai-local/` cannot be determined from this repository.
- **Suggested resolution:** `dev/test/test-7d400678-live-check-rc1.md` should change: P3 should read `git add ai`, and version row 1.2 should drop "P3 also commits `ai-local/`" or a new row should record the correction. If committing `ai-local/` is intended, the governance model must change instead, by a triple. In either case, solax-modbus commit `49a7ebc` should be checked for files below `ai-local/`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations

1. `dev/design/design-7d400678-web-gui.md:7` names `requirements-7d400678-web-gui.md` v1.2, while the requirements now stand at v1.4 (v1.3 changed V-08, v1.4 changed CON-06). The design text does not contradict either change. `prompt-78bead3c` schedules the header update with design version 1.32, so this is recorded as work in progress, not as a finding.
2. Report-09088d6c Observation 1 (LC7-06, LC7-08 and LC7-09 not yet recorded in `dev/task.md` and the requirements) is resolved: `dev/task.md` rows `78bead3c` and `7d400678` and requirements v1.4 CON-06 now record them consistently with the test record §12.1.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Correct step P3 and version row 1.2 of `dev/test/test-7d400678-live-check-rc1.md` before the short live check of change-78bead3c, and check solax-modbus commit `49a7ebc` for `ai-local/` content (Finding 1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-25 | Initial report (scheduled daily conflict review) |

---

Copyright (c) 2026 William Watson. MIT License.
