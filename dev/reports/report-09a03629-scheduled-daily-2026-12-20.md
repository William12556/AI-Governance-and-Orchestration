# Markdown Conflict Review — 2026-12-20 (report-09a03629)

Created: 2026 December 20

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Design Endpoint Table Contradicts the Built Tests and Logs Routes](#40-finding-1-design-endpoint-table-contradicts-the-built-tests-and-logs-routes)
- [5.0 Finding 2: Prompt-4ada53af Names a Step 8 That Does Not Exist](#50-finding-2-prompt-4ada53af-names-a-step-8-that-does-not-exist)
- [6.0 Finding 3: Design §2.0 Calls the Guides and Overwatch Removal Separate Work Items](#60-finding-3-design-20-calls-the-guides-and-overwatch-removal-separate-work-items)
- [7.0 Finding 4: Design §7.3 Still Points to the Git Screen of Increment 3](#70-finding-4-design-73-still-points-to-the-git-screen-of-increment-3)
- [8.0 Finding 5: Commit-First Scope Differs Between Design §7.4 and Change-4ada53af](#80-finding-5-commit-first-scope-differs-between-design-74-and-change-4ada53af)
- [9.0 Observations](#90-observations)
- [10.0 Recommendations](#100-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed in the review window that conflict with other statements in the project. Only findings that can be quoted on both sides are listed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-19 00:54 +0100 to 2026-12-20 00:54 +0100 (Europe/Berlin).
- **Commit range:** `5e2cd64..24f5134` on `main` (base: parent of `3229b14`, the oldest commit in the window). Thirteen commits fall in the window; five of them touched Markdown files.
- **Uncommitted changes:** included; the working tree had no uncommitted or untracked Markdown files.
- **Documents searched:** 519 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and earlier scheduled reports.
- Assertions extracted from added and removed lines (paths, identifiers, endpoints, plugin ids and orders, batch assignments, normative rules) were searched across all other documents. Internal links and heading anchors of the changed documents were checked by script; none is broken.
- Documents under `closed/`, audit records, Version History rows and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/webui/src/plugins/README.md` | Modified | `2272fb3` |
| `dev/README.md` | Modified | `3229b14`, `d44a346` |
| `dev/change/change-4ada53af-webui-engine-git-commit-first.md` | Added | `d55bb18` |
| `dev/change/change-c33c9452-webui-tests-logs.md` | Added | `d55bb18` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `3229b14`, `d44a346`, `d55bb18` |
| `dev/issue/issue-4ada53af-webui-engine-git-commit-first.md` | Added | `d55bb18` |
| `dev/issue/issue-c33c9452-webui-tests-logs.md` | Added | `d55bb18` |
| `dev/prompt/prompt-4ada53af-webui-engine-git-commit-first.md` | Added | `d55bb18` |
| `dev/prompt/closed/prompt-c33c9452-webui-tests-logs.md` | Added, then renamed from `dev/prompt/` | `d55bb18`, `24f5134` |
| `dev/reports/report-7d400678-rc1-coverage.md` | Added, then modified | `3229b14`, `d44a346` |
| `dev/reports/report-c33c9452-webui-tests-logs.md` | Added | `24f5134` |
| `dev/requirements/requirements-7d400678-web-gui.md` | Modified | `3229b14`, `d44a346` |
| `dev/task.md` | Modified | `3229b14`, `d44a346`, `d55bb18` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Design Endpoint Table Contradicts the Built Tests and Logs Routes

**Changed document:** `ai/webui/src/plugins/README.md:65-66`

> | `tests` | Tests | 60 | `GET /api/tests/?uuid=`, `GET /api/tests/runs/{id}`, `POST /api/tests/run`, `POST /api/tests/cancel` | …

> | `logs` | Logs | 80 | `GET /api/logs/`, `GET /api/logs/read?path=&offset=`, `POST /api/logs/collect` | …

**Conflicting document:** `dev/design/design-7d400678-web-gui.md:125` and `:129` (§5.2 Endpoints)

> | Tests | `GET /api/tests/{uuid}`, `POST /api/tests/run`, `POST /api/tests/cancel` | FR-15 |

> | Logs | `GET /api/logs`, `GET /api/logs/{file}?tail=n`, `POST /api/logs/collect` | FR-16 |

**Classification:** Confirmed. The design's current endpoint table names routes that the implementation does not provide (`GET /api/tests/{uuid}`, `GET /api/logs/{file}?tail=n`). `dev/reports/report-c33c9452-webui-tests-logs.md:133` records this as deviation D-02, but the design was not amended.

**Severity:** Medium. Batch C2 (FR-06-04 test runs in the work item details) and the verification audit of change-c33c9452 read §5.2 as the interface specification.

**Suggested resolution:** Amend `design-7d400678` §5.2 to the built routes. The plugins README is correct.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Prompt-4ada53af Names a Step 8 That Does Not Exist

**Document:** `dev/prompt/prompt-4ada53af-webui-engine-git-commit-first.md:64-69`

> Steps, in this order, at least one commit each: (1) FR-01 engine Stop; (2) FR-02 engine control and engine-mcp; (3) FR-03 Engine screen; (4) FR-04 git service and Git screen; (5) FR-05 and FR-06 commit proposals and commit-first; (6) FR-07 approval-flow findings; (7) FR-08 and FR-09 dashboard and docs; then mutations, smoke and report.

**Same document:** `dev/prompt/prompt-4ada53af-webui-engine-git-commit-first.md:167`

> "Commits: feat(engine) for step 1, feat(core) for step 2, feat(webui) for steps 3 to 6 and 8, test(...) for tests, docs(...) for guides, the report and the prompt move"

**Classification:** Confirmed (internal contradiction). The prompt defines steps 1 to 7; step 8 is undefined, and step 7 has no commit type assigned. The same step list appears in `change-4ada53af` line 175.

**Severity:** Low. The session must guess the commit type for step 7, which mixes dashboard code (FR-08) and documentation (FR-09).

**Suggested resolution:** Correct `prompt-4ada53af` line 167, for example "feat(webui) for steps 3 to 7", before the batch A session starts.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding 3: Design §2.0 Calls the Guides and Overwatch Removal Separate Work Items

**Changed document:** `dev/design/design-7d400678-web-gui.md:49` (§2.0, amended in v1.23)

> Separate work items, not designed here: the guides (DEP-08, DEP-09), … and the removal of Overwatch (DEP-11; done in batch C2, §14.1).

**Same document:** `dev/design/design-7d400678-web-gui.md:561` (§14.1)

> | C2 | Help and tips (§7.12, §10.3) for all screens; guides; removal of Overwatch; parity of … | FR-06-04, FR-14, FR-15-08, FR-17 | DEP-08, DEP-09, DEP-10, DEP-11 |

**Conflicting document:** `dev/README.md:108` (§7.1, added in the window)

> 1. Each batch is one issue, change and prompt.

**Classification:** Confirmed. §14.1 and `dev/README.md` §7.1 place the guides and the Overwatch removal in the single work item of batch C2; §2.0 still calls them separate work items.

**Severity:** Low. A planner writing the wave 2 triples could raise separate triples for DEP-08, DEP-09 and DEP-11.

**Suggested resolution:** Amend `design-7d400678` §2.0 to state that the guides and the Overwatch removal are part of batch C2. Note that `requirements-7d400678` §6.0 (line 303, "Each is raised as its own work item") already conflicted with the bundling of dependencies into increments before this window; the operator may wish to amend it at the same time.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Finding 4: Design §7.3 Still Points to the Git Screen of Increment 3

**Document:** `dev/design/design-7d400678-web-gui.md:201` (§7.3, unchanged)

> - Accept: apply to the document (§7.2), leave the changed file for the Git screen of increment 3 (v1.8), … and, from increment 4, links the task-register row (FR-06-01, FR-10-06).

**Changed passage:** `dev/design/design-7d400678-web-gui.md:531` (§14.0, amended in v1.23)

> Increment 3 as delivered … was approval, review and live-check fixes; Engine control, Stop, run history and Git were not built. From v1.23 the remaining scope of increments 3 to 5 is delivered as the RC1 batches of §14.1 …

**Classification:** Speculative. §14.0 keeps the increment table "for traceability", so the §7.3 wording can be read as a reference to the original plan. However, v1.23 retargeted the equivalent pointers in §7.4 and §12.0 to batch A (Version History 1.23: "§7.4, §12.0 and §2.0 point to the batches") and left §7.3 unchanged.

**Severity:** Low.

**Suggested resolution:** Amend `design-7d400678` §7.3 to "the Git screen (batch A)" and "from batch B".

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Finding 5: Commit-First Scope Differs Between Design §7.4 and Change-4ada53af

**Changed documents:** `dev/change/change-4ada53af-webui-engine-git-commit-first.md:110-113`

> A review card whose stage documents are uncommitted offers "Commit documents, then approve" next to approval without commit. It obtains a commit-message proposal for exactly those documents; …

and `dev/prompt/prompt-4ada53af-webui-engine-git-commit-first.md:79`

> … 'Propose a commit message with propose_commit_message for exactly these paths:' with the uncommitted stage documents …

**Conflicting document:** `dev/design/design-7d400678-web-gui.md:210` (§7.4, cited by both as the governing step)

> 2. If `commit_first`, commit the work item's uncommitted documents with the planner-drafted message (§7.7).

**Classification:** Speculative. The design commits all uncommitted documents of the work item; the change and prompt commit only the stage's documents. A work item can hold uncommitted documents of other stages. The difference may be loose wording in the design rather than an intended scope.

**Severity:** Low. The prompt states that it governs where more specific, so the session will follow the narrower rule; the design then misdescribes the built behaviour.

**Suggested resolution:** Amend `design-7d400678` §7.4 step 2 to "the stage's uncommitted documents", if the narrower scope is intended.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- O-01: `issue-c33c9452` (lines 21, 34, 56) and `change-c33c9452` (lines 90, 110, 221) cite design v1.24 as governing, while their scope follows v1.25 (FR-15-08 second sentence and FR-06-04 moved to C2). The v1.24 §14.1 C1 row assigns all of FR-15 to C1. The content matches the current design; only the version pin is stale. The same applies to `issue-4ada53af` and `change-4ada53af`, which cite v1.24 while their prompt cites v1.25.
- O-02: `report-7d400678-rc1-coverage.md:47` assigns FR-06-04 to batches A, B and C1; design v1.25 §14.1 assigns it to C2. The report is dated and states that its batch columns follow v1.24, so this is not reported as a conflict.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Recommendations

1. Amend `design-7d400678` §5.2 to the built Tests and Logs routes (Finding 1) before the verification audit of change-c33c9452.
2. Correct the step reference in `prompt-4ada53af` (Finding 2) before the batch A session starts.
3. Amend `design-7d400678` §2.0, §7.3 and §7.4 (Findings 3 to 5) in one design version before the wave 2 triples are written.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial report: two Confirmed and three Speculative findings on the RC1 plan and wave 1 triples |

---

Copyright (c) 2026 William Watson. MIT License.
