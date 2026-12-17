# Verification Audit — Summarisation Cut Stops on an Operator Message (change-c618f79d)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Changed Assertion and Deviation D-01](#40-changed-assertion-and-deviation-d-01)
- [5.0 Mutations](#50-mutations)
- [6.0 Summarisation Probes](#60-summarisation-probes)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Closure of audit-16b7d8f8 Findings](#80-closure-of-audit-16b7d8f8-findings)
- [9.0 Findings](#90-findings)
- [10.0 Observations](#100-observations)
- [11.0 T08 Record](#110-t08-record)
- [12.0 Closure Recommendation](#120-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-c618f79d, the remediation round (P02.11) of change-16b7d8f8 for audit-16b7d8f8 F-01, F-02 and O-07. In `context.build`, the summarisation cut stops only on an operator entry. Claims audited: issue-c618f79d, change-c618f79d v1.1, prompt-c618f79d (closed), report-c618f79d v1.0.
  - Range: `3894be4..73e7a17` on `main`. Four commits, `aac338b` to `73e7a17`. `3894be4` is the implementing session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added the probes P1 to P3, a random-session probe, a check of the changed T7 assertion and of D-01, and additional mutations. This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01, FR-02 and FR-03 are met as written (§3.1).
  - **Suite:** `3894be4` gives 1393 passed, 1 failed, 4 skipped. `73e7a17` gives 1401 passed, 4 skipped. The baseline failure is the protocol checker's error on the then-open prompt-c618f79d itself (§7.1, O-01).
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings at both ends. `protocol_checker.py dev` gives 1 error at `3894be4` and 0 at `73e7a17`.
  - **Probes:** at `73e7a17`, P1, P1 with a larger result, P1 with a retry, P2 and P3 all continue with an operator message after the summary and pass the alternation rule. In 21,000 random builds, no summarised request starts its counted messages with anything but an operator message, and the cut equals an independent minimal-cut oracle in every build (§6.0).
  - **Mutations:** M1 to M4 fail the tests the prompt requires, with the report's failing sets. Of ten added mutations, six are killed. B1 and B2 are equivalent mutants. B3 and B10 survive; they differ from the change only in sessions whose first entry is not an operator message (F-01, info) (§5.0).
  - **T7 and D-01:** the changed T7 assertion was required by FR-01 and is correct, but it is a prefix comparison and does not detect the old cut (O-02). D-01 is justified: P1 at window 700 is not cut, and the prompt's window came from a misstatement in audit-16b7d8f8 (§4.0).
- **Closure of audit-16b7d8f8:** F-01, F-02 and O-07 are closed (§8.0).
- **Findings:** one, F-01 (info): a test gap on the cut step in sessions whose first entry is not an operator message.
- **Recommendation:** the change stop condition (P02.11) is met for change-16b7d8f8 and change-c618f79d. Both can close after the operator live check in solax-modbus (§12.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** session branch `claude/dazzling-brown-4lanx7`, equal to `origin/main` (`73e7a17`) at the start. The implementing branch `claude/zen-fermat-h6guzl` is no longer on `origin`. `73e7a17` is on `main`, which was a fast-forward merge.
- **Documents read:**
  - governance P02.10 and P02.11;
  - issue-c618f79d, change-c618f79d v1.1, prompt-c618f79d (closed) and report-c618f79d v1.0;
  - audit-16b7d8f8-verification-2026-12-17 v1.1, whose layout this audit follows.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q`, `linter.py dev` and `protocol_checker.py dev` were run in `git archive` extracts of `3894be4` and `73e7a17`.
  - `tests/webui` was run in extracts of the intermediate commits `aac338b` and `88aacc1`.
- **Code review:** `git diff 3894be4 73e7a17` was read line by line against FR-01 to FR-03 and the prompt's precisions. These were read with it: `to_openai`, `_paired`, `_answered`, `_merged`, `_entry_events` and the rest of `build`.
- **Mutations:**
  - M1 to M4 (the prompt's) and B1 to B10 (added) were applied by script to fresh copies of the `73e7a17` extract.
  - Each replaced text occurred exactly once, and each mutated file compiled.
  - The full offline suite ran on each copy, four at a time (§5.0).
- **Probes:** scratch scripts, not committed, were run against both extracts (§6.0).
  - **Fixed sequences:** P1 to P3 and the variants of audit-16b7d8f8 §6.1 at its windows.
  - **Random sessions:** 3,000 sessions at seven windows each (21,000 builds per end). The generator is independent of R7's. It adds four cases that R7 lacks: a leading assistant message (5 %), operator messages with `origin: review`, decision events, and a tool round in progress at the end.
  - **Invariants checked in each build:**
    - a summarised request's first counted message is an operator message;
    - the alternation rule passes whenever the uncut request passes it;
    - every tool message has its call;
    - the summary holds no `NO_REPLY`;
    - the last operator message is in the request;
    - `estimate` equals `estimate_tokens(messages)`;
    - the events are unchanged.
  - **Minimal-cut oracle:** for each build, the oracle computes the first operator-entry index from 1 to `last_user` whose request fits the limit, else `last_user`, or 0 when the uncut request fits. It compares that index with `summarised`. The cut of each build at `3894be4` is compared with the cut at `73e7a17`.
  - **Alternation rule:** the one in T8's helper (`mistral_alternation`), as in audit-16b7d8f8 §2.0.
- **Scope limits:**
  - No live endpoint was reached (oMLX, Mistral API). Results about acceptance by a chat template rely on the alternation rule as the issue and T8 state it (audit-16b7d8f8 O-06 still applies).
  - Behaviour on lines this change did not alter is recorded under observations only (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `73e7a17` | Result |
|---|---|---|---|
| FR-01 | The inner cut loop moves past every entry whose message role is not user, up to `last_user`. Every cut greater than 0 stops on an operator entry. The last operator message, the summary lines and the rule that no tool result is sent without its call are unchanged | `context.py:501` is `while cut < last_user and history[cut][1].get("role") != "user": cut += 1`, which is the prompt's text. The outer loop, `last_user`, `assemble` and the `NO_REPLY_MARK` summary filter are unchanged (`git diff`). R1 to R4 and R7 pass. Probes: cut > 0 with a non-operator first message in 0 of 21,000 builds; the oracle matches in 21,000 of 21,000; no tool message without its call, no `NO_REPLY` in a summary, and the last operator message present in every build | Met |
| FR-02 | Tests: two unanswered rounds give two `NO_REPLY` messages and pass the rule; `_merged` called directly on user, assistant (tc), tool, user returns four entries; the E7 comment states that `NO_REPLY` separates the operator messages | R5 and R6 present and passing. M3 fails R5, and M4 fails R6 (§5.0). The E7 comment is rewritten as required, and its second comment now names `MISSING_RESULT` then `NO_REPLY` | Met |
| FR-03 | design-7d400678 §8.2: one sentence after the change-16b7d8f8 sentence; Version History row 1.17 | Scripted match: the sentence occurs once, after "(change-16b7d8f8)." in the "Context window and request" paragraph. Row 1.17 occurs once and matches the prompt. The Status line reads "2026-12-17 (v1.16 and v1.17)". No other design text changed (3 lines in the diff) | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| R1 to R7 pass | 8 new test functions in `tests/webui/test_webui_chat_alternation.py` pass at `73e7a17`. The R7 figures in the report were reproduced: cuts in 404, 400, 345 and 0 sessions; 382 `NO_REPLY` messages at window 100,000 | Met (R1 with D-01, §4.2) |
| M1 to M4 each fail their tests | §5.0. The failing sets are identical to report §3.0 | Met |
| Full suite: no failures beyond the baseline | Baseline 1 failure (O-01); final 0 failures (§7.1) | Met |
| Both checkers: 0 errors on `dev/` | 0 errors at `73e7a17` (§7.1) | Met |
| `git diff` touches only `deliverable.files` and the prompt move | §7.2 | Met |
| Existing assertions change only where FR-01 moves the cut, and each is named in report §2.0 | One assertion changed (T7), with file, line, old and new value and reason. The two E7 changes are comments only (§4.1) | Met |
| Docstrings and comments name change-c618f79d and the FR id; the module docstring gains a change-c618f79d paragraph | Module docstring `context.py:87–91`. The cut-loop comment names change-c618f79d (FR-01). The test comments name change-c618f79d and the FR ids | Met |
| Commits typed as specified; report in the README layout with §7.0 branch, starting commit and hashes | `fix(webui)`, `test(webui)`, `docs(dev)` ×2. Report sections 1.0 to 7.0 present. The last commit is described, not hashed, because a commit cannot name its own hash | Met |
| Prompt closed by `git mv`; issue and change left active | `R100` rename. The issue is `open`; the change is `approved` | Met |
| Commits pushed to the session branch, not merged | The session branch was pushed and later merged by the operator; `73e7a17` is on `main` | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Changed Assertion and Deviation D-01

### 4.1 `test_t7_context_for_item_session` (change-8e6618ed T7)

- **Written for:** a work-item session's request holds the system prompt, the context block and a summary of the earliest messages, in order. It stays within 80 % of the window, and the last operator message is never summarised.
- **Change:** the expected summary list gains a fourth line, "assistant …: Second answer.". The comparison remains `summary == expected[:len(summary)]`.
- **Was the change necessary?** Yes. Instrumented runs of the test give these results:
  - At `3894be4`, `summarised` is 3 and the request after the summary is assistant ("Second answer"), user. That is the O-07 case.
  - At `73e7a17`, `summarised` is 4 and the request after the summary is the last operator message alone.
  - With 4 summary lines, the old three-element list sliced to `[:4]` has three elements, so the old assertion fails at `73e7a17`.
- **Is it correct?** Yes. The four lines are the summary lines of the four entries before `last_user` in order. `summarised == len(summary) >= 1`, the estimate bound and the last-message assertion are unchanged, and the second part ("huge", `summarised == 4`) is unchanged.
- **Does it still test what it was written for?** Yes: order, content and the limit are still asserted.
- **What it does not do:** it does not pin the new cut. The prefix slice accepts 3 lines as well as 4, so the test passes under M1 and M2 (instrumented: `summarised` 3 with the old loop) (O-02). FR-01 is covered by R1 to R4 and R7, which M1 and M2 fail. The report states this itself (report §6.0).

### 4.2 Deviation D-01 (R1 windows)

- **Claim:** with the test helpers' P1, window 700 does not cut, so R1 runs P1 at 600, and P1 with a 600-character result at 600 and 700.
- **Check:** confirmed at both ends.
  - P1 has an estimate of 538 tokens, below `0.8 × 700 = 560`, so the cut at window 700 is 0.
  - P1 with a larger result has an estimate of 687, so it is cut at windows 700 and 600.
  - At `3894be4`, the larger-result variant at 700 gives assistant (tc), tool, `NO_REPLY`, user, which fails the rule. This is the F-01 case.
- **Origin:** the prompt's "windows 600 and 700" copies the F-01 evidence line of audit-16b7d8f8 ("P1 at window 600 and 700"). That audit's own §6.1 table gives window 700 only for "P1, larger result". The misstatement is in the earlier audit, not in the implementation (O-03).
- **Effect on coverage:** none lost. R1's first case (P1, 600) fails under M1, and so do its larger-result cases. The deviation keeps the prompt's intent (a cut at 700 on an unanswered round) with the probe that actually produces it.
- **Verdict:** justified, correctly recorded in report §5.0.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to a fresh copy of `73e7a17`, and the full offline suite ran on it (1401 tests collected plus 4 skipped).

| Mutation | Change applied | Failed | Failing tests |
|---|---|---|---|
| M1 | change-16b7d8f8 inner loop restored (tool or `NO_REPLY_MARK`) | 5 | R1, R2, R3, R4, R7 (same as report) |
| M2 | inner loop also stops on an assistant message without tool calls | 6 | T7 (`test_t7_placeholder_summarised_with_its_round`), R1, R2, R3, R4, R7 (same) |
| M3 | placeholder after the first unanswered round only | 2 | R5, R7 (same) |
| M4 | `_merged` merges across tool messages and assistant tool-call messages | 2 | T8, R6 (same) |
| B1 | inner loop checks the event role (`history[cut][0]`) instead of the message role | **0** | — (equivalent mutant: a merged entry's event keeps role user; oracle: 0 differences in 21,000 builds) |
| B2 | inner loop without the `cut < last_user` guard | **0** | — (equivalent mutant: `history[last_user]` is an operator entry, so the loop stops there; oracle: 0 differences) |
| B3 | outer step `cut += 2`, inner guard `cut <= last_user` | **0** | — (survives, F-01) |
| B4 | `assemble` drops the entry at the cut (`history[cut + 1:]`) | 32 | across the chat, approvals and proposals tests, including R1 to R5, R7 and services T7 |
| B5 | inner loop skips only assistant entries (may stop on a tool entry) | 5 | R1, R2, R4, R7, `test_6f872f37_t6_placeholder_cut_with_its_call` |
| B6 | inner loop stops on any entry without tool calls | 4 | R1, R2, R4, R7 |
| B7 | outer condition `cut <= last_user` (the last operator message can be summarised) | 3 | R7, services T7, `test_h5_merged_last_operator_message_not_summarised` |
| B8 | `last_user` one less (the cut can stop before the last operator message only) | 10 | R1 to R4, R7, services T7, `test_e7_merged_message_is_last_user…`, both H4 tests, H5 |
| B9 | inner loop also stops on a `NO_REPLY` entry | 4 | T7 (alternation), R1, R2, R7 |
| B10 | the first step of the cut is 2 instead of 1 | **0** | — (survives, F-01) |

- **B3 and B10:** an operator entry is never followed directly by another operator entry, because `_merged` joins them. A step of 2 from an operator entry therefore skips only a non-operator entry, and the mutants agree with the change whenever the cut starts on an operator entry.
  - They differ only when the first history entry is not an operator message: the step from 0 jumps over an operator entry at index 1.
  - Oracle: 71 of 21,000 builds differ, all in sessions with a leading non-operator message. Fixed case: assistant (2,000 characters), "Q.", "Answer.", "Next." at window 600. The change cuts 1 and keeps "Q.", "Answer.", "Next."; both mutants cut 3 and keep "Next." only.
  - The request still starts with an operator message and passes the rule. The mutants only summarise more than FR-01 requires.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Summarisation Probes

### 6.1 Fixed Sequences

The first operator message is 2,000 characters. "(tc)" marks an assistant message with tool calls. The rule column applies the alternation rule of §2.0.

| Probe | Window | `3894be4` cut | `3894be4` request after the system messages | Rule | `73e7a17` cut | `73e7a17` request after the system messages | Rule |
|---|---|---|---|---|---|---|---|
| P1 | 100,000 and 700 | 0 | user, assistant (tc), tool, NO_REPLY, user | pass | 0 | same | pass |
| P1 | 600 | 1 | assistant (tc), tool, NO_REPLY, user | **fail** | 4 | user | pass |
| P1, larger result | 1,200 and 900 | 0 | user, assistant (tc), tool, NO_REPLY, user | pass | 0 | same | pass |
| P1, larger result | 700 and 600 | 1 | assistant (tc), tool, NO_REPLY, user | **fail** | 4 | user | pass |
| P1 + retry | 600 | 1 | assistant (tc), tool, NO_REPLY, user | **fail** | 4 | user ("Next.\n\nAgain, please answer.") | pass |
| P2 | 600 | 1 | assistant, user | **fail** | 2 | user | pass |
| P3 | 600 | 1 | assistant (tc), tool, assistant, user | **fail** | 4 | user | pass |

The `3894be4` column reproduces audit-16b7d8f8 §6.1 for `a8d34d8`. The cut-loop lines are identical at the two commits.

### 6.2 Random Sessions

| Measure (21,000 builds per end) | `3894be4` | `73e7a17` |
|---|---|---|
| Builds with a cut | 13,999 | 13,999 |
| Cut > 0 and first counted message not an operator message | 3,351 | **0** |
| Builds failing the alternation rule | 3,602 | 251 |
| … of which the uncut request passes the rule | 3,203 | **0** |
| Tool message without its call; `NO_REPLY` in a summary; last operator message missing; estimate mismatch; events modified | 0 each | 0 each |
| Cut different from the minimal-cut oracle | not applicable | **0** |

- **The 251 remaining failures** are exactly the builds without a cut whose session starts with a non-operator message. No cut means the change does not act, and issue-c618f79d and change-c618f79d `out_of_scope` exclude this case. Each also fails uncut.
- **Cut sizes:** the new cut is never smaller than the old one. In 3,435 of 21,000 builds it is larger, by up to 14 entries (10,565 entries in total). Builds without a cut are the same at both ends. This is the risk the change states (O-04).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `3894be4` | 1393 passed, 4 skipped, 1 failed | 0 errors, 4 warnings | 1 error |
| `73e7a17` | 1401 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Baseline failure:** `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[protocol_checker.py]`. The error is `[prompt_self_contained] dev/prompt/prompt-c618f79d-…: design.components is empty`, the same cause the report gives. It disappears when the prompt moves to `closed/` (O-01).
- **Counts:** they match report §3.0 and §4.0. The 8 new test functions account for the difference.
- **Intermediate commits:** `tests/webui` passes at `aac338b` (428 passed, 2 skipped) and at `88aacc1` (435 passed, 2 skipped). The code commit and its adjusted assertion are in one commit (`aac338b`), as the prompt asks. At both commits the full suite still carries the baseline checker failure, because the prompt is still open there.

### 7.2 Commit Scope

`git diff --name-status -M 3894be4 73e7a17` lists:

- `ai/webui/src/chat/context.py` (M);
- `dev/design/design-7d400678-web-gui.md` (M);
- `tests/webui/test_webui_chat_alternation.py` (M);
- `tests/webui/test_webui_chat_services.py` (M);
- `dev/reports/report-c618f79d-chat-tool-round-alternation-remediation.md` (A);
- the prompt move (R100).

These are the files in `deliverable.files` and the prompt move. Each commit touches only the files its message names. The history is linear (each commit has one parent), and `73e7a17` is `origin/main`.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Closure of audit-16b7d8f8 Findings

| Item | audit-16b7d8f8 statement | Evidence at `73e7a17` | Status |
|---|---|---|---|
| F-01 (medium) | A cut on the tool-call message of an unanswered round leaves `NO_REPLY` first among the counted messages; a retry does not recover | P1 at 600, P1 larger result at 700 and 600, and P1 + retry now give the operator message alone after the summary and pass the rule (§6.1). Random: 0 summarised requests start with a non-operator counted message (§6.2). M1 (the old loop) fails R1, R2 and R7 | **Closed** |
| F-02 (info) | A9 survives (no test with two unanswered rounds); A7 no longer fails `test_e7…` | M3 (= A9) fails R5 and R7. M4 (= A7) fails R6 and T8. The E7 comment is corrected | **Closed** |
| O-07 (pre-existing, included by operator decision) | A cut that leaves a plain assistant message (P2) or an answered round's tool-call message (P3) first | P2 and P3 at 600 now continue with an operator message and pass (§6.1). M2 fails R3 | **Closed** |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Findings

### F-01 (info): the cut step is not pinned for a session whose first entry is not an operator message

- **Class:** surviving mutation (test gap), info under P02.11.
- **Evidence:** B3 and B10 survive the full suite (§5.0). They summarise more than FR-01 requires when the first history entry is not an operator message. For example, a session that starts with an assistant greeting, or one whose first operator message was deleted.
- **Impact:** none on correctness at `73e7a17`. The implementation matches the minimal-cut oracle in every build. Under the mutants, the request still starts with an operator message and passes the rule; it only keeps fewer recent messages.
- **Recommended action (optional):** one assertion that the cut is the first operator entry that fits, for a session with a leading assistant message (the fixed case of §5.0: cut 1, not 3). It can be added when `build` changes next. Under P02.11 no further remediation round applies; record it in the task register only if the planner takes up the action.

No unmet acceptance criterion, no regression and no introduced defect was found.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Observations

- **O-01:** The baseline failure at `3894be4` came from the planner's prompt-c618f79d (`design.components: []`, committed in `f245a3f`). `main` therefore had a failing suite and a protocol-checker error from `f245a3f` until `73e7a17` closed the prompt. Running both checkers before a prompt is committed would catch this.
- **O-02:** The changed T7 assertion compares a prefix, so it accepts the old cut (3 lines) as well as the new (4). It does not detect a reversal of FR-01; R1 to R4 and R7 do. An exact `len(summary) == 4` would pin it.
- **O-03:** The F-01 evidence line of audit-16b7d8f8 ("P1 at window 600 and 700") contradicts that audit's own §6.1 table, where 700 cuts only the larger-result variant. The prompt copied the line, which led to D-01.
- **O-04:** As the change's risk states, the cut now moves in whole exchanges. In the random probe, 16 % of builds summarise more entries than before, by up to 14 entries.
- **O-05:** B1 and B2 are equivalent mutants. B1 is the form audit-16b7d8f8 proposed (event role); the prompt's message-role form gives the same result, because a merged entry's event is a copy of its first operator event.
- **O-06:** A session whose first visible message is not an operator message still fails the rule when it is not summarised (251 builds). This is pre-existing and outside the change's scope.
- **O-07:** The template acceptance is still inferred from the alternation rule (audit-16b7d8f8 O-06). The operator live check is the first test against a real template.
- **O-08:** The probes, the oracle, B1 to B10 and the T7 analysis were run at the operator's request, beyond the P02.10.1 scope.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 T08 Record

```yaml
audit_info:
  id: "audit-c618f79d"
  title: "Verification audit — change-c618f79d summarisation cut stops on an operator message"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/context.py, tests/webui/test_webui_chat_alternation.py, tests/webui/test_webui_chat_services.py, design-7d400678 v1.17 (3894be4..73e7a17; change-c618f79d)"
  criteria:
    - "change-c618f79d rational.requirements FR-01 to FR-03; prompt-c618f79d precisions, constraints, R1 to R7, M1 to M4 and success criteria"
    - "closure of audit-16b7d8f8 F-01, F-02 and O-07"
    - "the changed assertion of test_t7_context_for_item_session and deviation D-01"
    - "summarisation probes P1 to P3 and 21,000 random builds at both ends, with a minimal-cut oracle"
    - "added mutations B1 to B10 (requested)"
    - "regressions: full suite, linter.py dev and protocol_checker.py dev at 3894be4 and 73e7a17"
    - "commit scope against deliverable.files, the report and the prompt move"
  exclusions:
    - "Live endpoints (oMLX, Mistral API) and the real chat template source"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - "F-01: B3 and B10 (a cut step of 2) survive; they differ from FR-01 only in sessions whose first entry is not an operator message, where they summarise more than required"

observations:
  - "O-01: prompt-c618f79d's empty design.components failed the protocol checker on main from f245a3f to 73e7a17"
  - "O-02: the changed T7 assertion is a prefix comparison and accepts the old cut"
  - "O-03: audit-16b7d8f8 F-01 evidence misstates the P1 window; source of D-01"
  - "O-04: larger cuts in 16 % of random builds, as the change's risk states"
  - "O-05: B1 and B2 equivalent mutants"
  - "O-06: a leading non-operator message without a cut still fails the rule (out of scope)"
  - "O-07: template acceptance inferred from the alternation rule only"
  - "O-08: probes, oracle and added mutations at the operator's request"

metrics:
  items_audited: 20
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 1

recommendations:
  - "Close change-c618f79d and change-16b7d8f8 after the operator live check in solax-modbus"
  - "Optional: pin the cut for a session with a leading assistant message (F-01) and the T7 summary length (O-02) when build next changes"
  - "Run both checkers before committing a T03 prompt (O-01)"

traceability:
  design_refs:
    - "design-7d400678 v1.17 §8.2"
  issue_refs:
    - "issue-c618f79d"
    - "issue-16b7d8f8"
  related_audits:
    - { audit_ref: "audit-16b7d8f8", relationship: "remediated (F-01, F-02, O-07)" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 3894be4 1393 passed, 1 failed (protocol checker on the open prompt), 4 skipped; 73e7a17 1401 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 1 error at 3894be4, 0 at 73e7a17. M1 to M4 killed with the report's failing sets; B4 to B9 killed; B1, B2 equivalent; B3, B10 survive (F-01)."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-c618f79d"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Closure Recommendation

- **Stop condition (P02.11):** met. There is no unmet acceptance criterion, no regression and no introduced defect. The only finding is info.
- **change-16b7d8f8:** its remediation round is complete, and audit-16b7d8f8 F-01, F-02 and O-07 are closed (§8.0).
- **Planner actions:**
  - Record this audit in `dev/task.md` against the `7d400678` live-check row.
  - F-01 and O-02 need no work now. Add them to the task register only if the planner takes up the optional action.
- **Operator check (solax-modbus), before closing both changes:**
  - a session whose reply failed after a tool call continues on oMLX;
  - the same with a large tool result in a session long enough to be summarised;
  - a long session with plain answers (P2) continues once summarised.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-c618f79d |

---

Copyright (c) 2026 William Watson. MIT License.
