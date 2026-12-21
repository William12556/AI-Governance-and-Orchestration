Created: 2026 December 22

# Markdown Conflict Review — 2026-12-22 (report-52008531)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Operator Guide States the Task Register and Audits Screens Are Not Yet Delivered](#40-finding-1-operator-guide-states-the-task-register-and-audits-screens-are-not-yet-delivered)
- [5.0 Finding 2: Web GUI Interpreter Fallback Differs Between Design and Operator Guide](#50-finding-2-web-gui-interpreter-fallback-differs-between-design-and-operator-guide)
- [6.0 Finding 3: Orchestrator Design Still Names the Removed Monitor as the Reader of run.json](#60-finding-3-orchestrator-design-still-names-the-removed-monitor-as-the-reader-of-runjson)
- [7.0 Observations](#70-observations)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed in the review window that conflict with other statements in the project. Only findings that can be quoted on both sides are listed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-21 00:54 +0100 to 2026-12-22 00:54 +0100 (Europe/Berlin).
- **Commit range:** `3fddff6..a2727a0` on `main` (base: parent of `9b0faa3`, the oldest commit in the window). The range holds 35 commits. `dev/audit/audit-f7120c1b-verification-2026-12-20.md` was committed on a branch on 2026-12-20 (`4c3cf2d`) and reached `main` through the merge `f2a5e93` in the window; it is included.
- **Uncommitted changes:** included; the working tree had no uncommitted or untracked Markdown files.
- **Documents searched:** 548 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and scheduled reports.
- Assertions extracted from added and removed lines (paths, commands, configuration keys, plugin ids, screen delivery statements, governance section references, the removal of the read-only monitor and of `ai/dashboard-alerts.md`, the renamed heading `5.0 Web GUI` of `docs/guide-orchestration.md`) were searched across all other documents. Internal links and heading anchors of the changed documents were checked by script; none is broken. The P15 references of `guide-testing.md` were checked against `governance.md` P15 and agree.
- Documents under `closed/`, audit records, Version History rows, dated reports and the test fixture copy under `dev/smoke/` were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `CLAUDE.md` | Modified | `56a3fe5` |
| `README.md` | Modified | `56a3fe5` |
| `ai/engine/doc/guide-engine-operations.md` | Modified | `56a3fe5` |
| `ai/governance/software-engineering/doc/guide-testing.md` | Added | `80f29de` |
| `ai/governance/software-engineering/governance.md` | Modified | `56a3fe5` |
| `ai/governance/software-engineering/primer.md` | Modified | `56a3fe5` |
| `ai/webui/doc/guide-webui.md` | Added, then modified | `80f29de`, `d3f9220` |
| `ai/webui/src/plugins/README.md` | Modified | `32af662`, `069123d` |
| `dev/audit/audit-250201d5-verification-2026-12-21.md` | Added | `772b9b3` |
| `dev/audit/audit-9d647a8e-verification-2026-12-21.md` | Added | `e5606a4` |
| `dev/audit/audit-f7120c1b-verification-2026-12-20.md` | Added (via merge) | `4c3cf2d`, `f2a5e93` (merge) |
| `dev/change/change-250201d5-webui-c2-remediation.md` | Added, then modified | `20b9867`, `ea4b4f3` |
| `dev/issue/issue-250201d5-webui-c2-remediation.md` | Added | `20b9867` |
| `dev/prompt/closed/prompt-250201d5-webui-c2-remediation.md` | Added, then renamed from `dev/prompt/` | `20b9867`, `e74ec8c` |
| `dev/prompt/closed/prompt-9d647a8e-webui-help-guides-overwatch-parity.md` | Renamed from `dev/prompt/` | `cd13666` |
| `dev/prompt/closed/prompt-af917615-webui-task-register-audits.md` | Modified, then renamed from `dev/prompt/` | `7678990`, `b307f21` |
| `dev/reports/report-250201d5-webui-c2-remediation.md` | Added | `e74ec8c` |
| `dev/reports/report-9d647a8e-webui-help-guides-overwatch-parity.md` | Added | `cd13666` |
| `dev/reports/report-af917615-webui-task-register-audits.md` | Added | `b307f21` |
| `dev/task.md` | Modified | `7678990`, `8d80286`, `20b9867`, `ea4b4f3`, `b194950`, `3554a17` |
| `docs/claude/primer.md` | Modified | `56a3fe5` |
| `docs/guide-getting-started.md` | Modified | `56a3fe5` |
| `docs/guide-install.md` | Modified | `56a3fe5` |
| `docs/guide-orchestration.md` | Modified | `56a3fe5` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Operator Guide States the Task Register and Audits Screens Are Not Yet Delivered

The operator guide was written by batch C2 while batch B1 was implemented in parallel. Both are now merged into `main`, but the guide still describes the two B1 screens as undelivered.

`ai/webui/doc/guide-webui.md:134`:

> This section describes the Task register screen as designed (design-7d400678 §7.6, §10.2). The screen is delivered with batch B1 of release candidate 1; until then `ai/task.md` is edited by the planner or by hand.

`ai/webui/doc/guide-webui.md:177`:

> This section describes the Audits screen as designed (design-7d400678 §7.9). The screen is delivered with batch B1 of release candidate 1; until then audit reports are read in Documents and in `ai/workspace/audit/`.

`ai/webui/doc/guide-webui.md:108`:

> a report opens in Documents (in the Audits screen once it exists).

Against:

`dev/reports/report-af917615-webui-task-register-audits.md:26`:

> **FR-05:** the `tasks` plugin (Task register, order 40) is built after the prototype's `vTasks`.

`dev/reports/report-af917615-webui-task-register-audits.md:34`:

> **FR-08:** the `audits` plugin (Audits, order 70) has eight routes.

`ai/webui/src/plugins/README.md:65` and `:68` list the plugins `tasks` (Task register, order 40) and `audits` (Audits, order 70) as current screens. `dev/task.md` records change-af917615 as merged on 2026-12-21.

- **Classification:** Confirmed.
- **Severity:** Medium. The guide is shipped to downstream projects, served in the Help screen and used by the planner to answer operator questions (`guide-webui.md` §14.0). A planner answering from it would direct the operator to edit `ai/task.md` by hand and to read audits in Documents.
- **Resolution:** change `ai/webui/doc/guide-webui.md`: remove the "as designed … until then" sentences of §7.0 and §10.0 and the parenthesis at line 108, and describe the screens as delivered. §13.0 (Settings, batch B2) remains correct as written.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Web GUI Interpreter Fallback Differs Between Design and Operator Guide

`ai/webui/doc/guide-webui.md:55`:

> The Python interpreter is `$AIGO_PYTHON` if set, else `webui.python` in `ai/config.yaml`, else `python3`.

`dev/design/design-7d400678-web-gui.md:100`:

> The start command uses `webui.python` from `ai/config.yaml`, else the engine's interpreter (`~/.venvs/ael` on the operator's machine).

The design names no `$AIGO_PYTHON` override and gives the engine's interpreter as the fallback; the guide gives `python3`. The header comment of `ai/webui/start` (lines 4 to 5) agrees with the guide.

- **Classification:** Confirmed.
- **Severity:** Low. The implementation and the operator guide agree; only the design is outdated.
- **Resolution:** change `dev/design/design-7d400678-web-gui.md` §3.2 to state the order `$AIGO_PYTHON`, `webui.python`, `python3`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding 3: Orchestrator Design Still Names the Removed Monitor as the Reader of run.json

`ai/engine/doc/guide-engine-operations.md:48` (changed in `56a3fe5`):

> Written at start and again at the end of every run after logging starts; the web GUI and engine-mcp derive the engine status from it (change-b8a6c445).

`dev/design/design-ael-orchestrator.md:152`, column "Consumer" of the state-file table:

> | `run.json` | `main_async` (start of the run, and in the final `finally`) | Overwatch (engine status, govwatch FR-02-06 (requirements-govwatch, closed)) | …

change-9d647a8e removed `ai/webui/src/overwatch.py`; the design still names it as the consumer of `run.json`. The same table also names the retired govwatch as consumer of `.complete` and `.timeout` (lines 148 to 149), which predates this window.

- **Classification:** Confirmed.
- **Severity:** Low. The design document is not shipped downstream; a developer reading it would look for a consumer that no longer exists.
- **Resolution:** change `dev/design/design-ael-orchestrator.md` §4.0: name the web GUI (`ai/core/src/engine_control.py`) and engine-mcp as consumers of `run.json`, and correct the govwatch entries in the same table.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

- `dev/design/design-project-overwatch.md` and `dev/requirements/requirements-0c6aedee-project-overwatch.md` specify the removed monitor and carry no retired or superseded marker. `requirements-7d400678-web-gui.md:9` supersedes them only "for the GUI", and FR-14-03 states that the monitor is removed. The removal scope of change-9d647a8e (DEP-11) excluded `dev/`, so this is consistent with the change record; the two documents nevertheless read as current specifications.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

1. Correct `ai/webui/doc/guide-webui.md` §5.0, §7.0 and §10.0 before the combined RC1 live check (Finding 1). This can join the hardening item that already carries audit-9d647a8e O-07 for the same guide.
2. Correct `dev/design/design-7d400678-web-gui.md` §3.2 at its next revision (Finding 2).
3. Correct the state-file table of `dev/design/design-ael-orchestrator.md` (Finding 3).
4. Mark `design-project-overwatch.md` and `requirements-0c6aedee-project-overwatch.md` as retired by change-9d647a8e, or move them to a closed location (Observation).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report: three findings (three Confirmed), one observation |

---

Copyright (c) 2026 William Watson. MIT License.
