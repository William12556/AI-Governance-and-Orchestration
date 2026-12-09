# Markdown Conflict Review — 2026-12-07 (report-41e43b6e)

Created: 2026 December 7

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Work Item for atomic.py](#40-finding-f-01-work-item-for-atomicpy)
- [5.0 Finding F-02: Test Location of atomic.py and stream()](#50-finding-f-02-test-location-of-atomicpy-and-stream)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed in the review window that conflict with other documents in the project. Only substantiated conflicts are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-06 00:54 +0100 to 2026-12-07 00:54 +0100 (Europe/Berlin).
- Commit range: `4280595` (`42805957c870958aea83d454292b871a1835a513`)..HEAD (`14d4fc4`), one commit on `main`.
- Uncommitted changes were included. The only uncommitted Markdown file is a scheduled conflict report, which is excluded.
- Assertions extracted from the diff: module names (`atomic.py`, `providers.stream()`), the file `planner-profile.yaml` and its folder, governance version 12.17, requirement DEP-05, change and issue status values, and the work-item plan in `dev/task.md`.
- Documents searched: 387 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and scheduled reports. Documents under `closed/` were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/core/README.md` | modified | `14d4fc4` |
| `ai/governance/software-engineering/governance.md` | modified | `14d4fc4` |
| `dev/change/change-e534ddb0-webui-planner-chat.md` | modified | `14d4fc4` |
| `dev/issue/issue-e534ddb0-webui-planner-chat.md` | modified | `14d4fc4` |
| `dev/task.md` | modified | `14d4fc4` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Work Item for atomic.py

`ai/core/README.md:19` (added):

> Since change-e534ddb0, `providers.py` also offers streamed completions (`stream()`) for the web GUI's planner chat, and `atomic.py` writes a file atomically (temporary file in the same folder, then replace); the engine keeps its own write helpers for now.

`dev/design/design-7d400678-web-gui.md:499`:

> Increment 2 is four work items, 2a to 2d (table above). DEP-05 (planner profile) is delivered with 2b, the first user of the profile; `atomic.py` with 2c, the first GUI write.

`dev/design/design-7d400678-web-gui.md:488` (increment 2 row) also reads "2c proposals and document writes with `atomic.py`".

change-e534ddb0 is work item 2b1 (`dev/change/change-e534ddb0-webui-planner-chat.md:6`). The README therefore states that `atomic.py` exists from 2b1, while the design states that it is delivered with 2c. The implementation report records the deviation (`dev/reports/report-e534ddb0-webui-planner-chat.md:173`: "Design §14.0 v1.4 places `atomic.py` in work item 2c; the prompt delivers it in 2b1"), but the design was not amended.

- Classification: Confirmed.
- Severity: Low. A planner preparing 2c from the design would plan to create a module that already exists.
- Suggested resolution: amend `design-7d400678` §14.0 (lines 488 and 499) and its Version History to state that `atomic.py` was delivered with 2b1 (change-e534ddb0), first used by the session index. The README is correct.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Test Location of atomic.py and stream()

`ai/core/README.md:19` places the new sentence about `atomic.py` and `stream()` directly before the existing sentence:

> Their requirements are in `requirements.txt`. Their tests are in `tests/engine/`, because they also exercise the engine; `tests/core/` is for tests that use `ai/core/` alone.

Every other module added after the move carries its own test location in the same paragraph ("its tests are in `tests/core/`"). The new sentence carries none, so the following "Their tests are in `tests/engine/`" reads as applying to `atomic.py` and `stream()`. The implementation report states otherwise:

`dev/reports/report-e534ddb0-webui-planner-chat.md:56`:

> | `tests/core/test_stream_atomic.py` | new (FR-12) | T1, T2, T5 |

The file `tests/core/test_stream_atomic.py` exists.

- Classification: Speculative. The conflict depends on which antecedent the reader assigns to "Their".
- Severity: Low.
- Suggested resolution: in `ai/core/README.md` §1.0, add "their tests are in `tests/core/test_stream_atomic.py`" to the change-e534ddb0 sentence.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `dev/change/change-e534ddb0-webui-planner-chat.md:35-43` (`affected_components`) does not list `ai/core/src/atomic.py`, and `affected_designs` lists §8.0, §9.1, §9.2 and §10.4 but not §13.0 or §14.0. `ai/core/README.md:19` attributes `atomic.py` to this change. This is an omission in the change record rather than a contradiction; it is the origin of F-01.
- `dev/smoke/ai/governance/software-engineering/governance.md:595` keeps the layout comment without `planner-profile.yaml`. It is a smoke-test copy, not current guidance, and is not reported as a conflict.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Amend `design-7d400678` §14.0 for F-01.
2. Add the test location to `ai/core/README.md` §1.0 for F-02.
3. Optionally record `ai/core/src/atomic.py` in the `affected_components` of change-e534ddb0 before the verification audit.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
