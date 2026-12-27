Created: 2026 December 28

# Markdown Conflict Review — 2026-12-28 (report-ad5c9c8f)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Verdict Parsing Described Differently in the Design](#40-finding-1-verdict-parsing-described-differently-in-the-design)
- [5.0 Finding 2: Section Reference for LC7-22](#50-finding-2-section-reference-for-lc7-22)
- [6.0 Recommendations](#60-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed in the review window that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

| Item | Value |
|---|---|
| Window start | 2026-12-27 00:54 +0100 |
| Window end | 2026-12-28 00:54 +0100 |
| Commit range | No commits in the window; base `4221eaa` (HEAD) |
| Uncommitted changes | Included (working tree diff against HEAD) |
| Documents searched | 604 |

Assertions were extracted from the added and removed lines of each changed document and searched in all other non-excluded Markdown documents. Documents under `closed/`, audit records, Version History tables and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `dev/task.md` | Modified, uncommitted | — |
| `dev/test/test-7d400678-live-check-rc1.md` | Modified, uncommitted | — |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Verdict Parsing Described Differently in the Design

`dev/test/test-7d400678-live-check-rc1.md:401` (added):

> `orchestrator.py` (`_normalize_verdict`) accepts a line that holds only the verdict or a message that starts with it, so these counted as REVISE

`dev/design/design-ael-orchestrator.md:266-267`:

> both normalized via `_normalize_verdict()`, which matches only an exact leading `SHIP` token

`dev/design/design-ael-orchestrator.md:322-323`:

> `_normalize_verdict()` — exact leading-token match against `SHIP`; anything else (including empty) normalizes to `REVISE`.

The test document describes two accepted forms; the design describes one. The code (`ai/engine/src/orchestrator.py`, `_normalize_verdict` and `_is_verdict_line`, two passes since change-3b9e6d72) agrees with the test document. The design was not updated for change-3b9e6d72, and its version 0.17 of 2026-12-26 presents the single-pass rule as current. The new task row for LC7-22 (`dev/task.md:53`) makes this function the subject of a future change, so a planner reading the design would start from a wrong description.

**Classification:** Confirmed.
**Severity:** Medium.
**Resolution:** Correct `dev/design/design-ael-orchestrator.md` §4 step 4 and §5.7 to describe the isolated-line pass (last isolated verdict line wins) followed by the leading-token fallback, with a version row naming change-3b9e6d72. The test document needs no change.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Section Reference for LC7-22

`dev/task.md:53` (added text in the row `7d400678`, "Web GUI: observations of the RC1 live check, after RC1"):

> LC7-22: the engine reads `### Decision: SHIP` and `**Final Verdict**: SHIP` of a reviewer as REVISE ... | Deferred — post-release | `dev/test/test-7d400678-live-check-rc1.md` §12.1

`dev/test/test-7d400678-live-check-rc1.md:401` is in §13.0 (heading at line 376), not in §12.1 (lines 344-374):

> Observation LC7-22 (not assessed as a defect that blocks the release; older than both changes)

The source column of the row names only §12.1, which does not contain LC7-22.

**Classification:** Confirmed.
**Severity:** Low.
**Resolution:** Add `§13.0` to the source column of the row in `dev/task.md`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Correct the verdict parsing description in `dev/design/design-ael-orchestrator.md` before the LC7-22 work item is raised.
2. Extend the source reference of the LC7-22 row in `dev/task.md` to §13.0.

The other changed statements were checked and agree with the documents they reference: governance 12.20 (P10.6, `ai/deprecated/`), solax-modbus commit 2a3bb4d, the macOS suite result of 3222 passed, R1 to R8 against their definitions in §13.0, and FR-10-02 and FR-13-05.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-28 | Initial report (scheduled daily review) |

---

Copyright (c) 2026 William Watson. MIT License.
