# Markdown Conflict Review — 2026-12-31 (report-2ffcef36)

Created: 2026 December 31

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Governance Version 12.21 Not Carried into manifest.yaml](#40-finding-f-01-governance-version-1221-not-carried-into-manifestyaml)
- [5.0 Observations](#50-observations)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This review checks the Markdown documents that changed in the 24 hours before the run for statements that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-30 00:54 +0100 to 2026-12-31 00:54 +0100 (Europe/Berlin).
- Commit range: `40da48e..fde32a6` (base is the parent of `41c9c91`, the oldest commit in the window). The range includes the merge `3bfd1f1` of `origin/claude/amazing-fermat-57s955`, whose branch commits (`fa6ef38`, `e2aabd4`, `ddab69a`) are attributed below.
- Uncommitted changes: checked; the working tree had no uncommitted or untracked Markdown changes.
- Documents searched: 612 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports.
- Checks: renamed headings and terms of the "human" → "operator" change (P13.3, P02.2, P10.7, P10.8, P15.14, "Human Acceptance") against all other documents; internal links and heading anchors of every changed document; file paths named in the changed documents; section, version and identifier references of issue-, change- and prompt-c174aa0a against requirements-7d400678, design-7d400678, design-14e05e35, `dev/README.md` §7.0 and the code they name; installation statements of `docs/guide-install.md` against `README.md`, `docs/guide-getting-started.md` and `bin/bootstrap.sh`; Start new statements of `guide-webui.md`, design-7d400678 and requirements-7d400678 against each other and against audit-41d4378e and `dev/task.md`.
- `dev/smoke/` holds a test-fixture copy of `ai/` that still uses "human"; it is not treated as current guidance.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `README.md` | Modified | `dbf8857`, `b1a4959` |
| `ai/engine/README.md` | Modified | `b1a4959` |
| `ai/engine/doc/guide-engine-operations.md` | Modified | `b1a4959` |
| `ai/governance/software-engineering/doc/guide-audit-loop.md` | Modified | `b1a4959` |
| `ai/governance/software-engineering/governance.md` | Modified | `b1a4959` |
| `ai/governance/software-engineering/primer.md` | Modified | `b1a4959` |
| `ai/governance/software-engineering/workflow.md` | Modified | `b1a4959` |
| `ai/profiles/claude-code.md` | Modified | `b1a4959` |
| `ai/profiles/claude-omlx.md` | Modified | `b1a4959` |
| `ai/profiles/mistral-vibe.md` | Modified | `b1a4959` |
| `ai/webui/doc/guide-webui.md` | Modified | `fa6ef38`, `df5159d` |
| `dev/audit/audit-41d4378e-verification-2026-12-30.md` | Added | `69e193d` |
| `dev/change/change-c174aa0a-provider-model-differences.md` | Added | `15ac96e`, `fde32a6` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `e2aabd4`, `df5159d` |
| `dev/issue/issue-c174aa0a-provider-model-differences.md` | Added | `15ac96e` |
| `dev/prompt/prompt-41d4378e-webui-project-session-start-new.md` → `dev/prompt/closed/` | Renamed | `ddab69a` |
| `dev/prompt/prompt-c174aa0a-provider-model-differences.md` | Added | `fde32a6` |
| `dev/reports/report-41d4378e-webui-project-session-start-new.md` | Added | `ddab69a` |
| `dev/requirements/requirements-7d400678-web-gui.md` | Modified | `e2aabd4` |
| `dev/task.md` | Modified | `ce907eb`, `df5159d`, `c234452`, `fde32a6` |
| `docs/claude/primer.md` | Modified | `b1a4959` |
| `docs/guide-audit-loop.md` | Modified | `b1a4959` |
| `docs/guide-getting-started.md` | Modified | `b1a4959` |
| `docs/guide-install.md` | Modified | `1d820d2` |
| `docs/guide-orchestration.md` | Modified | `b1a4959` |
| `docs/guide-profile-selection.md` | Modified | `b1a4959` |
| `docs/guide-software-testing.md` | Modified | `b1a4959` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Governance Version 12.21 Not Carried into manifest.yaml

- **Classification:** Confirmed
- **Severity:** Low

`ai/governance/software-engineering/governance.md:1323` (added in `b1a4959`):

> `| 12.21 | 2026-12-30 | Terminology: "human" → "operator"; operator defined in P00.4; P13.3 renamed Operator Handoff; ... Non-breaking. |`

`dev/design/design-7d400678-web-gui.md:272`:

> `The release check compares it with the governance version of a local framework clone when webui.framework_path is set (v1.27: read as model.version from that clone's ai/governance/<name>/manifest.yaml, which tracks governance.md)`

`ai/governance/software-engineering/manifest.yaml:7` (not Markdown; quoted as the value the design statement refers to):

> `version: "12.20"   # tracks governance.md`

The design states that `manifest.yaml` tracks `governance.md`. After `b1a4959` the governance document is at 12.21 and the manifest at 12.20. Every earlier governance increment from 12.14 to 12.20 changed the manifest version in the same or an adjacent commit; 12.21 did not. The web GUI shell and its Release tab read the manifest, so a project with 12.21 shows 12.20, and the release check against a clone compares 12.20 with 12.20. `bin/propagate.sh` reads `governance.md` and is not affected.

**Suggested resolution:** set `model.version` in `ai/governance/software-engineering/manifest.yaml` to `"12.21"`. No Markdown document needs to change.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations

- The renamed heading P13.3 Operator Handoff and the other renamed entries are referenced by no other active document under their former names; the former names remain only in Version History rows and in `dev/smoke/`.
- All internal links and heading anchors of the changed documents resolve, except the literal example `file.md#heading-anchor` in `governance.md:869`, which is unchanged in the window and is an illustration, not a link.
- issue-, change- and prompt-c174aa0a describe intended changes to requirements-7d400678 DEP-05 and OQ-02 and design-7d400678 §10.4; these are planned revisions, not conflicts. The version numbers the prompt names as next (design-7d400678 1.36, design-14e05e35 1.36, requirements-7d400678 1.6) and the stated row positions match the current documents.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Update `model.version` in `ai/governance/software-engineering/manifest.yaml` to `"12.21"` (F-01).
2. Include the manifest version in future governance increments, as in 12.14 to 12.20.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-31 | Initial report: scheduled Markdown conflict review of the window 2026-12-30 00:54 to 2026-12-31 00:54 (Europe/Berlin) |

---

Copyright (c) 2026 William Watson. MIT License.
