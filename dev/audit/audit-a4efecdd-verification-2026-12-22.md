# Verification Audit — Hardening Batch Part 2, Screens (change-a4efecdd)

Created: 2026 December 22

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Points Examined Closely](#50-points-examined-closely)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Recommendation](#110-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-a4efecdd, part 2 of the hardening batch: settings drawer, links to runs and reports, tips, Tests and Logs screens, chat cards, UUID matching, merge versions in `propagate.sh`, guides and history rows, notes for unchanged settings.
- **State audited:** `origin/main` at `f2d09104b9f1a1cbb9fc7fe8197cc0871cd9af5e`. Commits of the change: `2bd32a5`, `8234935`, `b71d794`, `8430aca`, `54e31d0`, `57b9f9f`, `c9f56a8`, `2d3437c`, `8452e95`, `f46affe`, `55cb2f8`, and the closing commit `f2d0910`; `389ae44` merges the extension of the prompt.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than its audits.
- **Verdict:**
  - FR-01 to FR-09 are met. FR-03 is met for the seven screens the prompt lists; one chip of the Settings screen has no tip (F-01).
  - FR-09: unchanged values give a note, changed ones are still refused, in every combination tried (§5.1).
  - FR-08: on this repository's own history the list of framework versions is now complete; eleven versions were missing before (§5.2).
  - FR-07: every version-history row that stood in the six documents before change-9d647a8e stands there again word for word (§5.3).
  - Report §5.0: all 19 items accepted. Report §6.0: no item needs a decision before the release.
  - Q1 to Q9 are killed. Of six extra probes four are killed, one is equivalent, one survives.
  - Suite: 2204 passed, 2 skipped, 0 failed (Python 3.13). Both checkers: 0 errors.
- **Findings:** 2 info. None is security-relevant.
- **Stop condition (P02.11): met.**

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10, P02.11; issue, change v1.2, prompt (closed) and report of a4efecdd; audit-9d647a8e F-03.
- **Code read:** the complete diff `e457242..f2d0910`, tests and documents included.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0, Chromium (Playwright), offline. With Python 3.11 the tests P1 to P9 and P11 to P13 cannot be collected, because their file imports `test_webui_settings.py` (audit-3da86f31 F-01).
- **Mutations:** each in its own clone of `f2d0910`, against the test files concerned.
- **Probes (scratch, not committed):**
  - **P1:** `settings.validate` and `settings.notes` for four provider states (offered, not configured, not answering, model missing), each with no change and with every external field changed to bad values.
  - **P2:** the list that `propagate.sh` builds, compared with every file version in every commit of the history (`git ls-tree` per commit), with and without the change and with the `-m` fallback.
  - **P3:** the version-history rows of six documents compared by program with `git show 56a3fe5^`.
  - **P4:** headless Chromium: position of drawer, composer and Send in three window sizes, both layouts and two divider positions; a walk through all eleven screens.
- **Not re-run:** the browser smoke S2 of report §3.0 (links); it is covered by the Node tests P2 and P3 of the prompt.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | The drawer lies in `.carea`, beside the messages and above the composer; no measuring in JavaScript. P4: the drawer ends exactly at the composer's upper edge in all combinations, and the element at the centre of Send is Send. Q1 killed | Met |
| FR-02 | Engine, Tests and Audits take the parameter once and name a target that is gone; the Work items links use them (Q2, Q3, Z5, Z6 killed) | Met |
| FR-03 | Tips on the stage, state and status chips of Dashboard, Work items, Documents, Engine, Tests, Audits and Task register; an unknown state has none | Met for the prompt's list (F-01) |
| FR-04 | Test-plan card with path, type, status and Open; early output kept (Z4 killed); 5000 and 10000 lines with the count of the others (Q7 killed); Logs adds nodes instead of building the list anew | Met |
| FR-05 | Sequence number per work item (Q4 killed); `openExisting` rejects for an unknown session (Z2 killed); cards name kind, target and auditor model | Met |
| FR-06 | `names_uuid` is the one rule for engine state, run tasks and audit file names; no other substring match was found in `ai/webui/src/` (Q5 killed) | Met |
| FR-07 | Rows restored (§5.3); the three guide sections describe the delivered screens; the Reset list equals `_RESET_FILES`; `ai/core/README.md` names all ten modules; `.gitignore` and the install guide as asked | Met |
| FR-08 | §5.2 (Q6 killed) | Met |
| FR-09 | §5.1 (Q8, Q9 killed) | Met |
| Commit scope | The commits touch only `deliverable.files` and the prompt move. governance.md and the primers: only the restored rows, no version change. The files below `dev/` in the merge `389ae44` come from `main` | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

**Report §5.0**

| Item | Assessment |
|---|---|
| 1 minimum height with an open drawer | **Accept.** P4: Send is usable at the lowest divider position too |
| 2 the drawer's head wraps | **Accept** |
| 3 a chosen finished run stays shown during another run | **Accept.** The active run remains reachable in the list |
| 4 ids `register.*` and `audit.*` | **Accept.** An existing assertion was not changed |
| 5 texts for further states; gate results without a tip | **Accept.** See F-01 for the chip that is left |
| 6 the longer of view and record is kept | **Accept** |
| 7 the plan in `routes.py` | **Accept.** The prompt allows it |
| 8 a listed session that cannot be loaded is still opened | **Accept.** The error is shown in the chat region |
| 9 second line of the new cards | **Accept** |
| 10 `--diff-merges=separate`, else `-m` | **Accept.** P2: both give the same list |
| 11 the monitor is not named in the install guide | **Accept.** The text says enough to find the two files |
| 12 restored rows compared with text in the test | **Accept.** P3 compared them with git |
| 13 further outdated rows of `plugins/README.md` corrected | **Accept.** The prompt asks for all plugins |
| 14 an unset worker or reviewer stays an error | **Accept.** FR-09 speaks of values that are not available, not of missing ones |
| 15 life of the notes | **Accept** |
| 16 `b71d794` held failing tests | **Accept.** Pushed only together with its correction |
| 17 one merge of `origin/main` | **Accept.** The prompt's one permitted merge |
| 18 part of O-07 done earlier | **Accept** |
| 19 `chat-settings.js` unchanged | **Accept** |

**Report §6.0**

| Item | Assessment |
|---|---|
| 1 composer cut off at 15 % with the drawer closed | Pre-existing. For the live check |
| 2 low drawer at 900 × 600 | Confirmed (P4: 66 to 95 px high). It scrolls; no action |
| 3 lines left out by the server not counted | No action |
| 4 output between overview and display | No action. The record holds it at the end of the run |
| 5 chips without a tip | F-01 |
| 6 help button without the Web GUI guide | No action |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Points Examined Closely

### 5.1 FR-09: Changed and Unchanged Values

| Case (P1) | Result |
|---|---|
| Nothing changed; provider not configured, not answering, or model missing | No error; one note each for worker, reviewer and planner |
| Nothing changed; everything available | No error, no note |
| Worker, reviewer or planner changed to a model that is not offered, an unknown provider, a malformed value or nothing | Error for that field, in all four provider states |
| Framework path changed to a missing or a relative path | Error for that field |
| One field changed to a bad value while others are unavailable | Error for the changed field only |

- The comparison uses the present file, and a stale revision is refused, so a value cannot pass as unchanged against an older file.
- The notes carry the text of the provider list, which is redacted already.

### 5.2 FR-08: Versions Created by Merges

- History of `f2d0910` in this clone, 14 merge commits: every commit's files give 327 pairs of version and path. The new list has the same 327, with `--diff-merges=separate` and with `-m`; the old one had 316.
- The list still covers `HEAD` only and names no version that is not in the history, so a true local modification is still moved to `ai-local/` (test P10).
- The run time of the list does not change noticeably.

### 5.3 FR-07: Restored History Rows

| Document | Rows before change-9d647a8e | Missing or different now | Added since |
|---|---|---|---|
| `ai/governance/software-engineering/governance.md` | 127 | 0 | 12.19 |
| `ai/governance/software-engineering/primer.md` | 21 | 0 | 0.22 |
| `docs/claude/primer.md` | 21 | 0 | 0.22 |
| `docs/guide-orchestration.md` | 10 | 0 | 1.10 |
| `CLAUDE.md` | 10 | 0 | 0.11 |
| `README.md` | 38 | 0 | 4.8 |

The comparison covers all rows, not only the eleven that the report names.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding | Check | State |
|---|---|---|
| LC6-01 | P4, Q1 | Closed; to be confirmed in the live check |
| audit-9d647a8e F-03 | P3 | Closed |
| audit-9d647a8e F-04 | Tests P4 | Closed; remainder F-01 |
| audit-9d647a8e F-05 | Q2, Q3, Z5, Z6 | Closed |
| audit-9d647a8e F-06, O-03 | `.gitignore`, install guide | Closed |
| audit-9d647a8e F-08 | Q5 | Closed |
| audit-9d647a8e O-04 | P2, Q6 | Closed |
| audit-9d647a8e O-07 | Guide read against the screens | Closed |
| audit-250201d5 F-01, F-04 | Q4, Z2 | Closed |
| audit-c33c9452 F-08 (screens), F-09, O-02 | Q7, tests P5, Z4 | Closed |
| audit-af917615 O-01, O-02 | Guide, links, cards (tests P3, P8) | Closed |
| audit-4ada53af O-01, O-02 | Reset list, `ai/core/README.md` | Closed |
| report-6a18c2a1 §6.0 item 6 | Card head names the auditor model | Closed |
| report-3da86f31 §6.0 items 1, 2 | §5.1 | Closed |
| report-6a18c2a1 §6.0 item 8; report-3da86f31 §6.0 item 8 | None of "as designed", "until then", "batch B" is left in guide §7.0, §10.0 and §13.0 | Closed |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

Test files: `test_webui_hardening_screens.py`, `test_webui_settings.py`, `test_webui_services.py`, `test_webui_chat_settings.py`, `test_propagate_merge_blobs.py`, `test_bin_scripts.py`, as concerned.

| Id | Mutation | Failed tests | Result |
|---|---|---|---|
| Q1 | drawer over the whole chat body | 1 | Killed (static test of the placement) |
| Q2 | `params.run` ignored on Engine | 3 | Killed |
| Q3 | parameter applied on every redraw | 3 | Killed |
| Q4 | sequence number removed | 1 | Killed |
| Q5 | substring matching of the UUID | 2 | Killed |
| Q6 | merges left out in `propagate.sh` | 2 | Killed |
| Q7 | line limits removed | 2 | Killed |
| Q8 | unchanged roles, planner and path checked as errors | 6 | Killed |
| Q9 | changed ones not checked | 9 | Killed |
| Z1 | `notes()` also names changed values | 0 | Equivalent: a changed value with a problem is refused before the notes are made |
| Z2 | unknown session not an error for the caller | 1 | Killed |
| Z3 | fallback for an older git follows first parents only | 0 | **Survives (F-02)** |
| Z4 | early output not kept | 1 | Killed |
| Z5 | Tests: parameter applied again on each load | 1 | Killed |
| Z6 | the linked run's row is not scrolled into view | 1 | Killed |

| Run at `f2d0910` | Result |
|---|---|
| Suite, `tests/engine tests/webui tests/core`, Python 3.13 | 2204 passed, 2 skipped, 0 failed |
| Suite with Python 3.11 | See audit-3da86f31 §7.0 |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |
| P4, eleven screens in Chromium | No console error |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Info | — | `ai/webui/src/plugins/settings/screen.js`, Providers tab | **One status chip has no tip.** FR-03 says "all screens"; the prompt's list leaves out Settings, and the report names the gap (§6.0 item 5). **Remediation:** two texts in the catalogue. Can go to `dev/task.md` |
| F-02 | Info | — | `tests/engine/test_propagate_merge_blobs.py` | **The fallback for an older git is tested for the merge's own version only** (Z3). A version that exists only on a merged side branch is not in the test. The code is right (P2). No action recommended |

No finding is security-relevant.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (pre-existing):** in the work item details a shipped run has the colour of a blocked one: `items/screen.js` compares the result with `SHIP`, but the outcome is `SHIPPED`. The text and the new tip are right.
- **O-02:** guide §17.0 says that links are not followed. This holds for Logs; the Engine screen still follows them (audit-a0ffeb1d F-02).

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-a4efecdd"
  title: "Verification audit — change-a4efecdd hardening batch part 2, screens"
  date: "2026-12-22"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main f2d0910; commits 2bd32a5, 8234935, b71d794, 8430aca, 54e31d0, 57b9f9f, c9f56a8, 2d3437c, 8452e95, f46affe, 55cb2f8, f2d0910 (base e457242; merge 389ae44)"
  criteria:
    - "change-a4efecdd v1.2 rational.requirements FR-01 to FR-09"
    - "prompt-a4efecdd P1 to P13, Q1 to Q9 and success criteria"
    - "report-a4efecdd §5.0 items 1 to 19 and §6.0 items 1 to 6"
    - "findings named as closed in report-a4efecdd §1.0"
    - "FR-09 with changed and unchanged values; propagate.sh with merge commits; history rows against 56a3fe5^"
  exclusions:
    - "Smoke S2 (not re-run; report §3.0)"
    - "Visual parity (combined RC1 live check, V-10)"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/webui/src/plugins/settings/screen.js"
      id: "F-01"
      description: "The provider status chip on the Settings screen has no tip"
    - location: "tests/engine/test_propagate_merge_blobs.py"
      id: "F-02"
      description: "The fallback for an older git is not tested with a version that exists only on a merged side branch (mutation Z3 survives); no action"

observations:
  - "O-01 (pre-existing): a shipped run has the colour of a blocked one in the work item details"
  - "O-02: guide §17.0 on links does not hold for the Engine screen (audit-a0ffeb1d F-02)"

metrics:
  items_audited: 9
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 2

recommendations:
  - "F-01, O-01: small items for dev/task.md"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-a4efecdd"
  related_audits:
    - "audit-9d647a8e"
    - "audit-3da86f31"
    - "audit-a0ffeb1d"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0, Chromium). f2d0910: 2204 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. Q1 to Q9 killed; Z2, Z4, Z5, Z6 killed, Z1 equivalent, Z3 survives. Probes P1 to P4 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial verification audit of change-a4efecdd"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

- **Stop condition (P02.11): met for change-a4efecdd.** No acceptance criterion is unmet, there is no regression, and the change introduced no defect of medium severity or higher.
- **No remediation round is needed.** F-01 and O-01 can be recorded in `dev/task.md`.
- **On macOS:** the tests of this change run only after the correction of audit-3da86f31 F-01.
- **Closure:** after the combined RC1 live check (dev/README.md §7.1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial verification audit of change-a4efecdd |

---

Copyright (c) 2026 William Watson. MIT License.
