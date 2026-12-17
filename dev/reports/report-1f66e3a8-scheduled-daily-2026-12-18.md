# Markdown Conflict Review — 2026-12-18 (report-1f66e3a8)

Created: 2026 December 18

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Cloud Sessions and Pushes to main in CLAUDE.md](#40-finding-f-01-cloud-sessions-and-pushes-to-main-in-claudemd)
- [5.0 Finding F-02: Two Meanings of Archive for Chat Sessions](#50-finding-f-02-two-meanings-of-archive-for-chat-sessions)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed in the review window that conflict with other documents of the project, or with other statements in the same document.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-17 00:54 to 2026-12-18 00:54 Europe/Berlin.
- **Commit range:** `03a188d..b0b1858` on `main` (base: parent of `ee5dc05`, the oldest commit in the window).
- **Uncommitted changes:** included. The working tree has edits to `dev/design/design-7d400678-web-gui.md` (v1.20) and `dev/task.md`, and three untracked documents of change-dc05ba17.
- **Documents searched:** 497 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled conflict reviews.
- **Checks:** added and removed lines of each changed document were searched for paths, links, identifiers, configuration keys, commands and normative rules. Every hit in another document was read in context. Internal links of all changed documents were resolved against files and headings. Documents in `closed/`, audit records, dated reports and Version History rows were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

Paths are given in their state at the end of the window. Documents added and then moved to `closed/` within the window are listed once, at their final path.

| Path | Change type | Commits |
|---|---|---|
| `CLAUDE.md` | Modified | `47c2ca9` |
| `ai/governance/software-engineering/governance.md` | Modified | `c6a7bf5` |
| `dev/design/design-7d400678-web-gui.md` | Modified; uncommitted edit (v1.20) | `9d2bcf4`, `81c5ede`, `d47ab4a`, `f15c641` |
| `dev/task.md` | Modified; uncommitted edit | `9b247f6`, `865313d`, `abcff95`, `1b0df9e`, `c6129ea`, `0b23876`, `f184c4a`, `f245a3f`, `3894be4`, `fcdc99d`, `e4a6bd0`, `fe8b93a`, `153cb99`, `a54cd35`, `0944679` |
| `dev/test/test-7d400678-live-check-changes-e-d.md` | Added | `8ed4ced` |
| `dev/audit/audit-d94195f2-verification-2026-12-17.md` | Added | `4b1d4c0` |
| `dev/audit/audit-e7d4d183-verification-2026-12-17.md` | Added | `e9e3aa7` |
| `dev/audit/audit-fede76db-verification-2026-12-17.md` | Added | `6a25f03` |
| `dev/audit/closed/audit-0ba10345-verification-2026-12-16.md` | Renamed | `1b0df9e` |
| `dev/audit/closed/audit-8e6618ed-verification-2026-12-16.md` | Renamed | `1b0df9e` |
| `dev/audit/closed/audit-b5ecda1f-verification-2026-12-17.md` | Added, renamed | `f796723`, `1b0df9e` |
| `dev/audit/closed/audit-16b7d8f8-verification-2026-12-17.md` | Added, modified, renamed | `d50a978`, `53d1017`, `e4a6bd0` |
| `dev/audit/closed/audit-c618f79d-verification-2026-12-17.md` | Added, renamed | `3718767`, `e4a6bd0` |
| `dev/change/change-d94195f2-webui-session-archive-delete.md` | Added | `a54cd35` |
| `dev/change/change-e7d4d183-omlx-warning-credentials-load-error.md` | Added | `0944679` |
| `dev/change/change-fede76db-webui-model-tab-defect-bundle.md` | Added, modified | `fe8b93a`, `153cb99` |
| `dev/change/change-dc05ba17-log-url-ids-archived-read-only.md` | Untracked | — |
| `dev/change/closed/change-0ba10345-provider-context-window.md` | Modified, renamed | `1b0df9e` |
| `dev/change/closed/change-8e6618ed-provider-context-window-remediation.md` | Modified, renamed | `1b0df9e` |
| `dev/change/closed/change-b5ecda1f-webui-model-tab-roles.md` | Modified, renamed | `1b0df9e` |
| `dev/change/closed/change-16b7d8f8-chat-tool-round-alternation.md` | Added, modified, renamed | `c6129ea`, `0b23876`, `e4a6bd0` |
| `dev/change/closed/change-c618f79d-chat-tool-round-alternation-remediation.md` | Added, modified, renamed | `f245a3f`, `3894be4`, `e4a6bd0` |
| `dev/issue/issue-d94195f2-webui-session-archive-delete.md` | Added | `a54cd35` |
| `dev/issue/issue-e7d4d183-omlx-warning-credentials-load-error.md` | Added | `0944679` |
| `dev/issue/issue-fede76db-webui-model-tab-defect-bundle.md` | Added | `fe8b93a` |
| `dev/issue/issue-dc05ba17-log-url-ids-archived-read-only.md` | Untracked | — |
| `dev/issue/closed/issue-0ba10345-provider-context-window.md` | Modified, renamed | `1b0df9e` |
| `dev/issue/closed/issue-8e6618ed-provider-context-window-remediation.md` | Modified, renamed | `1b0df9e` |
| `dev/issue/closed/issue-b5ecda1f-webui-model-tab-roles.md` | Modified, renamed | `1b0df9e` |
| `dev/issue/closed/issue-16b7d8f8-chat-tool-round-alternation.md` | Added, modified, renamed | `c6129ea`, `e4a6bd0` |
| `dev/issue/closed/issue-c618f79d-chat-tool-round-alternation-remediation.md` | Added, modified, renamed | `f245a3f`, `e4a6bd0` |
| `dev/prompt/prompt-dc05ba17-log-url-ids-archived-read-only.md` | Untracked | — |
| `dev/prompt/closed/prompt-16b7d8f8-chat-tool-round-alternation.md` | Added, renamed | `c6129ea`, `a8d34d8` |
| `dev/prompt/closed/prompt-c618f79d-chat-tool-round-alternation-remediation.md` | Added, renamed | `f245a3f`, `73e7a17` |
| `dev/prompt/closed/prompt-d94195f2-webui-session-archive-delete.md` | Added, renamed | `a54cd35`, `09496f7` |
| `dev/prompt/closed/prompt-e7d4d183-omlx-warning-credentials-load-error.md` | Added, renamed | `0944679`, `c93b5d2` |
| `dev/prompt/closed/prompt-fede76db-webui-model-tab-defect-bundle.md` | Added, renamed | `fe8b93a`, `c870cc4` |
| `dev/reports/report-7d400678-live-check-changes-e-d.md` | Added | `1b0df9e` |
| `dev/reports/report-7d400678-live-check-lc4-02.md` | Added | `e4a6bd0` |
| `dev/reports/report-d94195f2-webui-session-archive-delete.md` | Added | `09496f7` |
| `dev/reports/report-e7d4d183-omlx-warning-credentials-load-error.md` | Added | `c93b5d2` |
| `dev/reports/report-fede76db-webui-model-tab-defect-bundle.md` | Added | `c870cc4` |
| `dev/reports/closed/report-0ba10345-provider-context-window.md` | Renamed | `1b0df9e` |
| `dev/reports/closed/report-8e6618ed-provider-context-window-remediation.md` | Renamed | `1b0df9e` |
| `dev/reports/closed/report-b5ecda1f-webui-model-tab-roles.md` | Renamed | `1b0df9e` |
| `dev/reports/closed/report-16b7d8f8-chat-tool-round-alternation.md` | Added, modified, renamed | `8541646`, `a8d34d8`, `e4a6bd0` |
| `dev/reports/closed/report-c618f79d-chat-tool-round-alternation-remediation.md` | Added, renamed | `73e7a17`, `e4a6bd0` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Cloud Sessions and Pushes to main in CLAUDE.md

**Classification:** Confirmed (internal contradiction). **Severity:** Low.

`CLAUDE.md:38` (added by `47c2ca9`):

> - Other writers push to `main` (nightly scheduled reports, cloud sessions). Treat a local `main` as possibly stale.

`CLAUDE.md:44` (added by `47c2ca9`):

> - Cloud sessions start from the latest `origin/main`, never rebase or force-push commits already pushed, and never push to `main`.

`CLAUDE.md:33` agrees with line 44: "Claude Code cloud sessions commit to their session branch and push it; they do not merge into `main`."

Line 38 names cloud sessions as writers that push to `main`; lines 33 and 44 forbid it. The commits in the window agree with lines 33 and 44: cloud-session work reached `main` through operator merges (`ea2c167`, `b0b1858`). Line 38 is read by every cloud session, and an agent reading it alone can take a push to `main` as normal. The explicit prohibition in line 44 limits the risk.

**Resolution:** change `CLAUDE.md:38`. Name the scheduled reports as the writers that push to `main`, and state that cloud-session branches reach `main` through operator merges.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Two Meanings of Archive for Chat Sessions

**Classification:** Confirmed for the design; Speculative for the requirement. **Severity:** Low.

`dev/design/design-7d400678-web-gui.md:618` (Version History v1.20, uncommitted):

> | 1.20 | 2026-12-17 | §9.1 wording: deleted text leaves the file on permanent delete or trace rendering; the FR-13-05 rendering is named trace rendering, not archive (audit-d94195f2 F-01) |

`dev/design/design-7d400678-web-gui.md:340` (§9.1, v1.19):

> A session can be archived (a settings event archived: true; hidden from the session list, its file kept) and restored (archived: null).

`dev/design/design-7d400678-web-gui.md:570` (§16.0, unchanged):

> | DP-01 | Session archives in `ai/workspace/trace/` must pass `linter.py`; the trace folder's naming rules are not checked yet | Check in increment 2; adjust the archive name or the linter's trace rule |

`dev/requirements/requirements-7d400678-web-gui.md:233` (unchanged):

> | FR-13-05 | Stored data: the files in `ai/chat/` with their sizes and last use. Sessions of completed work items can be archived, one at a time or all at once, to `ai/workspace/trace/`. |

Since v1.19, "archive" in the design means a hidden session whose file stays in `ai/chat/sessions/`; v1.20 renames the FR-13-05 output to "trace rendering". DP-01 still calls the files in `ai/workspace/trace/` "session archives", which contradicts the v1.20 naming in the same document. FR-13-05 uses "archived" for the trace output. A reader who implements FR-13-05 or DP-01 can take the existing archive function as their fulfilment, or apply the archive rules of §9.1 to the trace output. Whether the requirement needs an amendment depends on whether the operator regards FR-13-05 as fulfilled by trace rendering alone; this part is therefore speculative.

**Resolution:** change `dev/design/design-7d400678-web-gui.md` §16.0 DP-01 to "Session trace renderings in `ai/workspace/trace/`". Amend FR-13-05 in `dev/requirements/requirements-7d400678-web-gui.md` to "rendered to `ai/workspace/trace/`" at its next revision, or add a sentence to design §9.1 stating that the FR-13-05 "archive" is the trace rendering.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- **O-01 Context-window order in baseline documents.** `governance.md:729` (12.18) now states the order provider live value, `context.model_context_windows`, `context.context_window`, 32,768. `dev/design/design-ael-orchestrator.md:405` to `:412` (§7.0) and `dev/requirements/requirements-1c1f4ef6-ael.md:79` and `:88` (FR-AEL-005, FR-AEL-008) state the older order with `context.context_window` first and an unresolved window instead of 32,768. These are not reported as conflicts: `design-14e05e35-engine-generalisation.md` declares itself a delta on `design-ael-orchestrator` and states the new chain in its line 165, and `requirements-14e05e35` FR-04-05 supersedes FR-AEL-008. A reader of the baseline documents alone sees no pointer to the replacement. A supersession note in design-ael §7.0 and FR-AEL-008 would remove the trap.
- **O-02 Example link in governance.md.** `governance.md:868` contains the link `file.md#heading-anchor`, which does not resolve. The line was not changed in the window and serves as a syntax example.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Correct `CLAUDE.md:38` (F-01).
2. Rename DP-01 in design-7d400678 §16.0 with the next design amendment, for example together with v1.21 of change-dc05ba17 (F-02).
3. Decide whether FR-13-05 is amended or the design records the naming (F-02).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial report: nightly Markdown conflict review, window 2026-12-17 00:54 to 2026-12-18 00:54 Europe/Berlin |

---

Copyright (c) 2026 William Watson. MIT License.
