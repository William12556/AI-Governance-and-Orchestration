# Markdown Conflict Review — 2026-12-21 (report-f82a5e16)

Created: 2026 December 21

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Batch C2 Prompt Permits a Change to engine_control.py That the Design and Its Change Record Exclude](#40-finding-1-batch-c2-prompt-permits-a-change-to-engine_controlpy-that-the-design-and-its-change-record-exclude)
- [5.0 Finding 2: Design Still Names Batch B After v1.26 Split It into B1 and B2](#50-finding-2-design-still-names-batch-b-after-v126-split-it-into-b1-and-b2)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed in the review window that conflict with other statements in the project. Only findings that can be quoted on both sides are listed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-20 00:54 +0100 to 2026-12-21 00:54 +0100 (Europe/Berlin).
- **Commit range:** `24f5134..3fddff6` on `main` (base: parent of `b0d5d95`, the oldest commit in the window). The range holds 32 commits. Branch commits dated 2026-12-19 that reached `main` through merges in the window (`13d8ab3`, `62607e3`) are included, because their documents entered `main` in the window and were not on `main` during the previous review.
- **Uncommitted changes:** included; the working tree had no uncommitted or untracked Markdown files.
- **Documents searched:** 537 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and scheduled reports.
- Assertions extracted from added and removed lines (paths, identifiers, requirement and dependency IDs, plugin ids and orders, batch assignments, state files, exit codes, audit file names and formats, manifest keys, shared touch-point rules) were searched across all other documents. Internal links and heading anchors of the changed documents were checked by script; none is broken. All FR, DEP, CON and NFR identifiers cited in the new triples and in the design exist in `requirements-7d400678`.
- Documents under `closed/`, audit records, Version History rows and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/engine/doc/guide-engine-operations.md` | Modified | `aedfefd` |
| `ai/webui/src/plugins/README.md` | Modified | `f93812a` |
| `dev/audit/audit-4ada53af-verification-2026-12-20.md` | Added | `2f85e8d` |
| `dev/audit/audit-6a770fc6-verification-2026-12-20.md` | Added | `15dbcce` |
| `dev/audit/audit-c33c9452-verification-2026-12-19.md` | Added | `d123d36` |
| `dev/change/change-6a770fc6-webui-tests-logs-remediation.md` | Added | `13d8ab3` (merge) |
| `dev/change/change-9d647a8e-webui-help-guides-overwatch-parity.md` | Added, then modified | `f1988d1`, `3178869` |
| `dev/change/change-af917615-webui-task-register-audits.md` | Added, then modified | `f1988d1`, `3178869` |
| `dev/change/change-f7120c1b-webui-engine-git-remediation.md` | Added | `635766c` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `f1988d1` |
| `dev/issue/issue-6a770fc6-webui-tests-logs-remediation.md` | Added | `13d8ab3` (merge) |
| `dev/issue/issue-9d647a8e-webui-help-guides-overwatch-parity.md` | Added | `f1988d1` |
| `dev/issue/issue-af917615-webui-task-register-audits.md` | Added | `f1988d1` |
| `dev/issue/issue-f7120c1b-webui-engine-git-remediation.md` | Added | `635766c` |
| `dev/prompt/closed/prompt-4ada53af-webui-engine-git-commit-first.md` | Renamed from `dev/prompt/` | `9f42ee7` |
| `dev/prompt/closed/prompt-6a770fc6-webui-tests-logs-remediation.md` | Added, then renamed from `dev/prompt/` | `13d8ab3` (merge), `9162abc` |
| `dev/prompt/closed/prompt-f7120c1b-webui-engine-git-remediation.md` | Added, then renamed from `dev/prompt/` | `635766c`, `13c793f` |
| `dev/prompt/prompt-9d647a8e-webui-help-guides-overwatch-parity.md` | Added | `f1988d1` |
| `dev/prompt/prompt-af917615-webui-task-register-audits.md` | Added | `f1988d1` |
| `dev/reports/report-4ada53af-webui-engine-git-commit-first.md` | Added | `7b330f8` |
| `dev/reports/report-6a770fc6-webui-tests-logs-remediation.md` | Added | `9162abc` |
| `dev/reports/report-f7120c1b-webui-engine-git-remediation.md` | Added | `13c793f` |
| `dev/task.md` | Modified | `200ad39`, `6c8e2f2`, `635766c`, `3178869` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Batch C2 Prompt Permits a Change to engine_control.py That the Design and Its Change Record Exclude

- **Classification:** Confirmed
- **Severity:** Medium

The prompt of batch C2 allows, and lists as a deliverable, an edit of `ai/core/src/engine_control.py`:

> `dev/prompt/prompt-9d647a8e-webui-help-guides-overwatch-parity.md:48`: "Shared touch points with the parallel batch B1 (design §14.2): manifest.yaml: add help only; engine_control.py: comments only (Overwatch mentions), no code change; …"

> `dev/prompt/prompt-9d647a8e-webui-help-guides-overwatch-parity.md:146`: "{ path: "ai/core/src/engine_control.py", content: "modified (FR-05, comments only)" }"

The design's shared touch-point table, the coupled change record and the parallel batch's prompt exclude C2 from that file:

> `dev/design/design-7d400678-web-gui.md:581`: "| `ai/core/src/engine_control.py` | Changed by A in wave 1 and by B1 in wave 2 (pause refusal, `audit=True`); not by C1, C2 or B2 |"

> `dev/change/change-9d647a8e-webui-help-guides-overwatch-parity.md:47`: "Changes to engine_control.py (B1 only in wave 2)" (listed under `out_of_scope`)

> `dev/prompt/prompt-af917615-webui-task-register-audits.md:50`: "engine_control.py: B1 only"

The prompt declares itself governing where it is more specific, so the C2 session will edit a file that B1 changes in parallel for the pause refusal and `audit=True`. The C2 prompt's test H2 ("no 'overwatch' (case-insensitive) in the files of FR-05") makes the edit necessary if `engine_control.py` counts among the FR-05 files; the file currently mentions Overwatch in its docstrings (lines 5 to 7, 124, 170, 195, 268).

**Suggested resolution:** decide whether Overwatch mentions in `engine_control.py` are edited in wave 2. If yes, amend design §14.2 and `change-9d647a8e` `out_of_scope` to allow comment-only edits by C2 and state the merge order with B1. If no, remove the touch-point clause and the deliverable line from `prompt-9d647a8e`, exclude `engine_control.py` from H2, and leave the docstrings to B1 or hardening.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Design Still Names Batch B After v1.26 Split It into B1 and B2

- **Classification:** Confirmed
- **Severity:** Low

Design v1.26 replaces batch B in §14.1 with two batches:

> `dev/design/design-7d400678-web-gui.md:563`: "| B1 | Task register screen and service with the manifest rules (§7.6, §10.2), … Audits screen with reports, dispositions, Ask planner, Close and the ad-hoc audit start (§7.9, v1.26) | FR-10, FR-11 | DEP-04 |"

> `dev/design/design-7d400678-web-gui.md:564`: "| B2 | Settings screen with all ten tabs and the config writer for the remaining keys (§7.11, DP-02), including trace rendering (§9.1), the Release tab (§7.11, v1.26) …"

Other sections of the same document still assign work to batch B, which no longer exists in §14.1:

> `dev/design/design-7d400678-web-gui.md:276`, `:279`, `:282` (§7.13 Screens): Task register, Audits and Settings each have Batch "B".

> `dev/design/design-7d400678-web-gui.md:370`: "Trace rendering (FR-13-05; batch B): … The name is checked against `linter.py` in batch B; …"

> `dev/design/design-7d400678-web-gui.md:634` (DP-02): "… other keys with the Settings screen in batch B; …"

The intended batch can be inferred from §14.1 (Task register and Audits: B1; Settings, trace rendering and DP-02: B2). The risk is limited to a session that reads §7.13 or §9.1 alone, for example batch B1, which is told by `prompt-af917615` to read §7.13 context sections and could take trace rendering or Settings as its own.

**Suggested resolution:** at the next design revision, change §7.13 rows Task register and Audits to B1 and Settings to B2, and change "batch B" in §9.1 and DP-02 to "batch B2".

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

- Resolve Finding 1 before the C2 session starts or, if it has started, before the second wave-2 branch is merged.
- Fold Finding 2 into the next revision of `design-7d400678`; it does not block wave 2.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
