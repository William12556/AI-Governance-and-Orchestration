Created: 2026 November 28

# Markdown Conflict Review — 2026-11-28 (report-cc044d1c)

**UUID:** `cc044d1c`
**Captured:** 2026-11-28
**Status:** Open

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 F-01 ai/local/ Goal Exceeds the Stated Scope](#40-f-01-ailocal-goal-exceeds-the-stated-scope)
- [5.0 Recommendations](#50-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records the nightly review of Markdown documents changed in the window for statements that conflict with other documents in the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-11-27 00:55 +0100 to 2026-11-28 00:55 +0100 (Europe/Berlin).
- Commit range: `96f62b6^..HEAD` (`96f62b6` is the only commit in the window that touches a Markdown file; HEAD is `96f62b6`).
- Uncommitted changes were included. The only uncommitted Markdown file is `dev/reports/report-7aca6ac1-scheduled-daily-2026-11-26.md`, a report of this task, and it is excluded.
- Assertions extracted from the change: the reference to row 8a, governance P10.6, `bin/propagate.sh`, `proposal-5bcd46ad` Phase 3 (web GUI), the current relocation target `<project>/ai-local/`, the new path `ai/local/` and `ai/local/chat/`, and the goal that no AI-G&O files sit in the project outside `ai/`.
- Documents searched: 341 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the reports of this task.
- Verified without conflict: row 8a exists (`dev/task.md:29`); P10.6 and `bin/propagate.sh` relocate project files to `ai-local/` (`ai/governance/software-engineering/governance.md:616`; `bin/propagate.sh:74`); `proposal-5bcd46ad` names the web GUI as Phase 3 (`dev/proposals/proposal-5bcd46ad-ai-go-pivot.md:5`, D-17 at line 56). No other document uses `ai/local/`. Documents that describe `ai-local/` as current are not in conflict, because the new row is a deferred plan.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
| --- | --- | --- |
| `dev/task.md` | Modified (one row added) | `96f62b6` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 F-01 ai/local/ Goal Exceeds the Stated Scope

**Classification:** Speculative. **Severity:** Low.

`dev/task.md:38`:

> `ai/local/` becomes the general project-owned area inside `ai/`, so that no AI-G&O files sit in the project outside `ai/`. [...] Scope: `bin/propagate.sh`, governance P10.6, the documents that name `ai-local/`, and a one-time move of the existing `ai-local/` folders in downstream projects (see row 8a).

`ai/governance/software-engineering/governance.md:237`:

> Canonical source: ai/governance/software-engineering/skills/ — provisioned into .claude/ during P10.8; mirrors .claude/ subdirectory organization

`ai/governance/software-engineering/governance.md:657`:

> ├── .claude/                  # Claude Code profiles only; most contents git-tracked (see P10.2 excludes)

The framework provisions skill files and hooks into `.claude/` at the project root, outside `ai/` (also lines 696-697 and 1130). The stated scope covers only the `ai-local/` relocation. A triple raised from the row as written would leave the provisioned `.claude/` files outside `ai/` while the row asserts that none remain. The finding is speculative because "AI-G&O files" may be intended to mean only the files that propagation relocates, not profile-specific provisioning.

**Suggested resolution:** change `dev/task.md:38`. Either restrict the goal to the relocated files ("so that propagation keeps no project files outside `ai/`"), or name the `.claude/` provisioning as an explicit exception or as part of the scope.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Recommendations

- Clarify the goal sentence of the `ai/local/` row in `dev/task.md` before the triple is raised (F-01).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-11-28 | Initial report: one finding (F-01, Speculative, Low). |

---

Copyright (c) 2026 William Watson. MIT License.
