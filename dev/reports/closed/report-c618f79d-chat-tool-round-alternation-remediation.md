# Implementation Report: Summarisation Cut Stops on an Operator Message

Created: 2026 December 17

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-c618f79d (change-c618f79d, the remediation round of change-16b7d8f8 for audit-16b7d8f8 F-01, F-02 and O-07) is implemented.

- **FR-01:** the inner loop of the cut in `context.build` is now `while cut < last_user and history[cut][1].get("role") != "user": cut += 1`. Every cut greater than 0 stops on an operator entry, a merged entry included. The outer loop, `last_user`, `assemble` and the summary-line rules are unchanged. `NO_REPLY_MARK` is still used by the summary-line filter. The module docstring has a change-c618f79d paragraph.
- **FR-02:** R5 (two unanswered rounds) and R6 (`_merged` called directly on a tool round) are added. The comment of `test_e7_tool_message_prevents_merge` now says that the `NO_REPLY` message separates the operator messages.
- **FR-03:** design-7d400678 §8.2 has the specified sentence, the status line is amended and Version History row 1.17 is added.
- **Result:** the full suite has 1401 passed and 4 skipped, with no failures. The baseline had 1 failed, 1393 passed and 4 skipped. R1 to R7 pass, M1 to M4 each fail their tests, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/context.py` | FR-01: inner cut-loop condition in `build`, its comment and a module docstring paragraph |
| `tests/webui/test_webui_chat_alternation.py` | R1 to R7 and the helpers `_first_counted`, `_calls_precede_results`, `_p1` and `_session`; the module docstring names change-c618f79d |
| `tests/webui/test_webui_chat_services.py` | One expected list extended (below); E7 comments (FR-02) |
| `dev/design/design-7d400678-web-gui.md` | §8.2 sentence, status line and Version History 1.17 (FR-03) |
| `dev/prompt/prompt-c618f79d-…` → `dev/prompt/closed/` | Prompt closed (`git mv`) |
| `dev/reports/report-c618f79d-chat-tool-round-alternation-remediation.md` | New (this report) |

**Changed existing assertion (permitted by the prompt's constraints: FR-01 moves the cut):**

- `tests/webui/test_webui_chat_services.py`, `test_t7_context_for_item_session`. The line was 221 and is now 224.
  - Old: the expected summary lines were `[First question, First answer, Second question][:len(summary)]`.
  - New: the same list plus `"assistant 2026-12-04T10:03:00+00:00: Second answer."`.
  - Reason: under FR-01, a cut cannot stop on the assistant message "Second answer". The cut therefore reaches `last_user`, the summary has four lines, and `summarised` is 4 instead of 3. Before the change, the request continued with "Second answer", which is the O-07 case. The assertions `summarised == len(summary) >= 1`, the estimate and the last message are unchanged.

No other existing assertion changed. The two E7 changes alter comments only.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Passed | Failed | Skipped |
|---|---|---|---|
| Baseline (`3894be4`, after `pip install`) | 1393 | 1 | 4 |
| Final (`aac338b`..this commit, prompt moved to `closed/`) | 1401 | 0 | 4 |

- **Baseline failure:** `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[protocol_checker.py]`. Its cause is the protocol checker error on the open prompt-c618f79d: "design.components is empty — prompt is not self-contained". The failure was not fixed. Moving the prompt to `closed/` (a deliverable) removes it from the checked corpus, so the final run has no failure (§6.0).
- **New tests:** there are 8 (R1 to R7, with R1 to R4 as four functions), all passing.

| Test | Scenario | Result |
|---|---|---|
| R1 `test_r1_…` | P1 at window 600; P1 with a 600-character result at windows 600 and 700 (§5.0) | pass: `summarised` > 0, the operator message comes first, the rule passes |
| R2 `test_r2_…` | P1, error, "Again, please answer." at window 600 | pass: the first message is `Next.\n\nAgain, please answer.` and is the last message |
| R3 `test_r3_…` | P2 at window 600 | pass |
| R4 `test_r4_…` | P3 at window 600 | pass; every tool message follows its call |
| R5 `test_r5_…` | two unanswered rounds, no cut | pass: two `NO_REPLY` messages, each before an operator message |
| R6 `test_r6_…` | `_merged` on user, assistant (tc), tool, user | pass: four entries |
| R7 `test_r7_…` | `random.Random(16)`, 500 sessions × windows 400, 800, 1,600 and 100,000 | pass (cuts in 404, 400, 345 and 0 sessions; 382 `NO_REPLY` messages without a cut) |

**Mutations:** each mutation was applied to its own copy of the working tree, and the full offline suite was run on it. None was committed.

| Mutation | Change | Failed (beyond the baseline checker test, which the open prompt fails in each copy) | Required |
|---|---|---|---|
| M1 | change-16b7d8f8 inner loop restored (tool or `NO_REPLY_MARK`) | R1, R2, R3, R4, R7 | R1, R2, R7: met |
| M2 | inner loop also stops on an assistant message without tool calls | T7, R1, R2, R3, R4, R7 | R3: met |
| M3 | placeholder after the first unanswered round only | R5, R7 | R5: met |
| M4 | `_merged` merges across tool messages and assistant tool-call messages | T8, R6 | R6: met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 1 error (prompt-c618f79d `design.components` empty) | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (R1 windows):** the prompt specifies audit P1 at windows 600 and 700. With the P1 of the test helpers (block "B", tool result "status"), the estimate at window 700 is about 523 tokens, below the limit of 560, so no cut occurs and "summarised > 0" cannot hold. In audit §6.1 the cut at 700 belongs to the variant "P1, larger result" (a 600-character result). R1 therefore runs plain P1 at window 600 and the larger-result variant at windows 600 and 700. Under M1, R1 fails on the first case.

No other deviation. No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- The adjusted `test_t7_context_for_item_session` assertion compares a prefix (`[:len(summary)]`), so it also accepts the change-16b7d8f8 cut; it does not fail under M1. R1 to R4 and R7 cover FR-01.
- The baseline protocol-checker failure was caused by the open prompt itself (empty `design.components`, as the prompt states: "No new function"). Closing the prompt removes it. The prompt was not edited.
- As the change's risk states, the cut now moves in whole exchanges. A summarised request can therefore hold fewer recent messages than before. In the services test, the cut moves from 3 to 4.
- Under M2, T7 also fails, because the inner loop stops on the `NO_REPLY` entry, an assistant message without tool calls.
- The local `origin/main` ref was stale (`67e4d23`) at the start of the session. `git ls-remote` showed `main` at `3894be4`, which the session branch already held.
- The previous session ended at the usage limit before any edit. This session resumed from a clean tree at `3894be4`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/zen-fermat-h6guzl`
- **Starting commit:** `3894be4`, equal to `origin/main` (`git ls-remote`) at the start of the session

| Commit | Message |
|---|---|
| `aac338b` | fix(webui): summarisation cut stops only on an operator message (change-c618f79d) |
| `88aacc1` | test(webui): R1 to R7 of prompt-c618f79d |
| `81c5ede` | docs(dev): design-7d400678 v1.17, §8.2 the summary ends before an operator message |

These commits are followed by the commit that adds this report and moves the prompt to `dev/prompt/closed/`. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation complete; tests, mutations, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
