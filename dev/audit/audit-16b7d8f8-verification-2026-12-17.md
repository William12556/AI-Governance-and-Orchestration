# Verification Audit — Placeholder Reply After an Unanswered Tool Round (change-16b7d8f8)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Changed Assertions (D-01)](#40-changed-assertions-d-01)
- [5.0 Mutations](#50-mutations)
- [6.0 Summarisation Probes](#60-summarisation-probes)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Closure Recommendation](#110-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-16b7d8f8 (live check finding LC4-02). `context.build` adds an assistant message, `NO_REPLY`, between a tool result and an operator message that follows it directly. Claims audited: issue-16b7d8f8, change-16b7d8f8 v1.1, prompt-16b7d8f8 (closed), report-16b7d8f8 v1.1.
  - Range: `0b23876..a8d34d8` on `main`. Five commits, `8541646` to `a8d34d8`. `0b23876` is the implementing session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added three things beyond that class: the summarisation path, the two changed assertions (D-01), and additional mutations. This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01, FR-02 and FR-03 are met as written (§3.1).
  - **Suite:** `0b23876` gives 1384 passed, 4 skipped. `a8d34d8` gives 1394 passed, 4 skipped. Both checkers give 0 errors at both commits (§7.1).
  - **Mutations:** N1 to N5 fail their tests, with the same failing sets as the report. Of ten added mutations, seven are killed. One survivor is an equivalent mutant (A5); two survivors are test gaps (A7 at `a8d34d8`, A9) (§5.0).
  - **D-01:** `test_6f872f37_t5…` still tests what it was written for. `test_e7_tool_message_prevents_merge` still asserts its end-to-end result, but it no longer detects a `_merged` that merges across a tool round: the `NO_REPLY` message now separates the two operator messages on its own (§4.0).
  - **Summarisation:** the cut never stops on the placeholder, and the placeholder never comes first after the system messages. The cut can still stop on the assistant tool-call message of an unanswered round. The `NO_REPLY` message is then the first message the Mistral alternation rule counts, and the request fails that rule. At `0b23876` the same request passed it (F-01). An assistant message first after the cut is the pre-existing case the issue excludes; its frequency is unchanged (§6.0).
- **Findings:** F-01 (medium): a regression on the summarisation path. F-02 (info): two test gaps.
- **Recommendation:** change-16b7d8f8 does not yet meet the change stop condition (P02.11), because F-01 is an introduced defect of medium severity. One remediation round is proposed: the cut stops only on an operator entry. That fix also removes the pre-existing case the change excluded; including that case is the operator's decision (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** session branch `claude/gifted-cannon-2n14oy`, equal to `origin/main` (`f184c4a`) at the start. `f184c4a` is `a8d34d8` plus one `dev/task.md` row.
- **Documents read:**
  - governance P02.10 and P02.11;
  - issue-16b7d8f8, change-16b7d8f8, prompt-16b7d8f8 (closed) and report-16b7d8f8 v1.0 (`8541646`) and v1.1;
  - audit-b5ecda1f-verification-2026-12-17, whose layout this audit follows.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q`, `linter.py dev` and `protocol_checker.py dev` were run in `git archive` extracts of `0b23876` and `a8d34d8`. `tests/webui/test_webui_chat_services.py` was also run in an extract of `0dad518` (§9.0 O-01).
- **Code review:** `git diff 0b23876 a8d34d8` was read line by line against FR-01 to FR-03 and the prompt's precisions. These were read with it: `to_openai`, `summary_line`, `_paired`, `_merged`, `_entry_events` and the rest of `build`.
- **Mutations:** N1 to N5 (the prompt's) and A1 to A10 (added) were applied by script to fresh copies of the extracts. Each replaced text occurred exactly once, and each mutated file compiled. The full offline suite ran on each copy, four at a time (§5.0).
- **Probes:** a scratch script, not committed, was run against both extracts (§6.0):
  - three fixed sequences (P1 to P3) at several windows;
  - 3,000 random sessions at six windows each (18,000 builds). Each build was checked against these invariants: the placeholder never comes first, every tool message has its call, the summary holds no `NO_REPLY`, the request ends with an operator message, the events are unchanged, and the request passes the Mistral alternation rule.
  - The alternation rule is the one in T8's helper (`mistral_alternation`): system and tool messages are left out, and so are assistant messages with tool calls. The remaining messages must alternate user and assistant, starting with user.
- **Scope limits:**
  - No live endpoint was reached (oMLX, Mistral API). Results about acceptance by a chat template rely on the alternation rule as the issue and T8 state it. The real Devstral template was not run (§9.0 O-06).
  - Behaviour on lines this change did not alter is recorded under observations only (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `a8d34d8` | Result |
|---|---|---|---|
| FR-01 | One assistant `NO_REPLY` message after a role tool message (stored result or `MISSING_RESULT`) that is followed directly by a role user message. None after a last tool message, and none after one followed by any other role. The session file is unchanged. | `_answered` (`context.py:401–418`) runs between `_paired` and `_merged` (`:470`). The constant text matches the change. The placeholder event has `role` assistant, `NO_REPLY_MARK` and the time of the tool event. T1 to T6, T8 and the two-results edge case pass. Probes: in 18,000 builds the events were never modified; A10 (an in-place edit of an event) is killed by T1's deep-copy compare | Met |
| FR-02 | When `build` summarises, the cut never stops on the placeholder, and the placeholder gives no summary line. FR-04 of change-0ba10345 and the rule that every tool result keeps its call are unchanged | The cut loop skips a marked entry as it skips a tool entry (`:492–494`). `assemble` filters marked entries out of the summary lines (`:479`). T7 passes, and N4 and N5 kill it. Probes: no build had a placeholder first, a placeholder in the summary or a tool message without its call. The merge tests of change-0ba10345 (E7) pass | Met, with F-01 |
| FR-03 | design-7d400678 §8.2 gets the given sentence; Version History row 1.16 | The sentence is present word for word (scripted match, 1 occurrence), after the merge sentence. Row 1.16 matches the prompt. The Status line gains "2026-12-17 (v1.16)" (report D-02). No other design text changed | Met |

FR-02 is met as written: the cut never stops on the placeholder. F-01 is a consequence of FR-01 that FR-02 does not cover: the cut stopping on the assistant message before the placeholder.

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| T1 to T8 pass | 10 new tests in `tests/webui/test_webui_chat_alternation.py` pass at `a8d34d8` | Met |
| N1 to N5 each fail their tests | §5.0. The failing sets are identical to report §3.3 | Met |
| Full suite: no failure beyond the baseline | 0 failures at both ends (§7.1) | Met |
| Both checkers: 0 errors on `dev/` | §7.1 | Met |
| `git diff` touches only `deliverable.files` and the prompt move | §7.2 | Met |
| No existing assertion changes, unless the stop condition applies | Two assertions changed after the stop condition applied and the operator gave permission (report D-01). The permission is recorded in the report and in `dev/task.md` (§9.0 O-02) | Met as a recorded deviation |
| Docstrings and comments name change-16b7d8f8 and the FR; the module docstring gains a change-16b7d8f8 paragraph | Module docstring `context.py:80–85`. `NO_REPLY`, `NO_REPLY_MARK`, `_answered` and the three `build` comments name the change and the FR | Met |
| Commits typed as specified; report in the README layout with §7.0 branch, starting commit and hashes | `fix(webui)`, `test(webui)`, `docs(dev)` ×3. Report sections 1.0 to 7.0 are present. The last commit is described, not hashed, because a commit cannot name its own hash | Met |
| Prompt closed by `git mv`; issue and change left active | `R100` rename. The issue is `open`; the change is `approved` | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Changed Assertions (D-01)

The question is whether each changed test still detects the defect it was written to catch. Each was checked against a mutation of that property, applied at both ends of the range.

### 4.1 `test_6f872f37_t5_placeholder_for_unpaired_call` (change-6f872f37 FR-04)

- **Written for:**
  - a call without a stored result gets a `MISSING_RESULT` tool message in the request only;
  - the session file is unchanged;
  - a fully paired session gets no placeholder tool message (second part).
- **Change:** a `("assistant", None)` entry before the final operator message in the role list, and `expected.insert(-1, NO_REPLY message)` in the second part.
- **Check:**
  - The `messages[4] == MISSING_RESULT` assertion and the file-bytes check are unchanged.
  - The second part still compares the whole request for equality, so an extra tool placeholder is still detected. A8, which adds a placeholder for every call, answered or not, fails this test at both `0b23876` and `a8d34d8`.
  - The second part no longer states that a well-formed session's request is exactly `to_openai` of its events. That property no longer holds by design.
- **Verdict:** still tests what it was written for.

### 4.2 `test_e7_tool_message_prevents_merge` (change-0ba10345 E7)

- **Written for:** two operator messages with a tool round between them are not merged by `_merged`. This covers both a stored result and the `MISSING_RESULT` placeholder.
- **Change:** both role lists gain `"assistant"` (the `NO_REPLY` message) before the final `"user"`.
- **Check:** A7 changes `_merged` to merge an operator message into the previous one across tool messages and assistant tool-call messages.
  - At `0b23876`, A7 fails this test and three others.
  - At `a8d34d8`, this test passes under A7, because the `NO_REPLY` assistant message is an ordinary assistant message between the two operator messages. Only T8 fails, in its branch that replaces `_answered` with the identity.
  - The comment in the test ("its placeholder result also separates the two operator messages") no longer describes what keeps the messages apart.
- **Verdict:** the end-to-end assertion holds: the request keeps two separate operator messages. The test no longer isolates `_merged`.
  - Through `build`, `_merged` no longer receives a tool message followed directly by an operator message, so its tool-round rule cannot be observed there. If `_answered` is later changed or removed, this test would still fail (N1 shows it), but it would not show which function is at fault.
  - This is recorded with A9 under F-02 (info). It does not make the update wrong.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to a fresh copy of the named tree, and the full offline suite ran on it (1394 tests at `a8d34d8`, 1384 at `0b23876`).

| Mutation | Tree | Change applied | Failed | Failing tests |
|---|---|---|---|---|
| N1 | a8d34d8 | `_answered` not applied | 8 | T1, T2, T5, T7, T8, two-results edge case, `test_6f872f37_t5…`, `test_e7_tool_message_prevents_merge` (same as report) |
| N2 | a8d34d8 | placeholder also after a last tool message | 4 | T4, `test_t9_message_reply_with_tool_round`, `test_t8_round_limit`, `test_t4_max_rounds_limits_tool_rounds` (same) |
| N3 | a8d34d8 | placeholder also before an assistant message | 2 | T3, `test_t11_build_after_proposal_and_decision` (same) |
| N4 | a8d34d8 | cut may stop on the placeholder | 1 | T7 (same) |
| N5 | a8d34d8 | placeholder gives a summary line | 1 | T7 (same) |
| A1 | a8d34d8 | placeholder after a tool message followed by any role except assistant | 2 | two-results edge case, `test_6f872f37_t5…` |
| A3 | a8d34d8 | placeholder event without `NO_REPLY_MARK` | 2 | `test_t1_placeholder_event`, T7 |
| A4 | a8d34d8 | placeholder event without the tool event's time | 1 | `test_t1_placeholder_event` |
| A5 | a8d34d8 | order `_answered(_merged(_paired(…)))` | **0** | — (equivalent mutant, §9.0 O-05) |
| A6 | a8d34d8 | order `_merged(_paired(_answered(…)))` | 3 | T2, T6, `test_e7_tool_message_prevents_merge` |
| A7 | 0b23876 | `_merged` merges across tool messages and assistant tool-call messages | 4 | `test_6f872f37_t5…`, `test_6f872f37_t6…`, `test_e7_tool_message_prevents_merge`, `test_t7_tool_results_replaced_with_their_call` |
| A7 | a8d34d8 | same | 1 | T8 only (**`test_e7…` no longer fails**, §4.2) |
| A8 | 0b23876 | `MISSING_RESULT` placeholder for every call, answered or not | 3 | `test_6f872f37_t5…`, `test_e7…`, `test_t11_build_after_proposal_and_decision` |
| A8 | a8d34d8 | same | 7 | `test_6f872f37_t5…`, `test_e7…`, `test_t11…`, T1, T3, T5, two-results edge case |
| A9 | a8d34d8 | placeholder after the first unanswered round only | **0** | — (test gap: no test has two unanswered rounds, F-02) |
| A10 | a8d34d8 | `_answered` writes a key into the tool event | 1 | T1 (deep-copy compare) |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Summarisation Probes

### 6.1 Fixed Sequences

The first operator message is 2,000 characters. "(tc)" marks an assistant message with tool calls; the Mistral column applies the alternation rule of §2.0.

| Probe | Events | Window | `0b23876` request after the system messages | Mistral | `a8d34d8` request after the system messages | Mistral |
|---|---|---|---|---|---|---|
| P1 | user, assistant (tc), tool, error, user | 100,000 | user, assistant (tc), tool, user | fail (LC4-02) | user, assistant (tc), tool, NO_REPLY, user | pass |
| P1 | same | 600 (cut 1) | assistant (tc), tool, user | pass | assistant (tc), tool, NO_REPLY, user | **fail** |
| P1 + retry | P1, error, user "Again, please answer." | 600 (cut 1) | — | — | assistant (tc), tool, NO_REPLY, user | **fail** |
| P1, larger result | P1 with a 600-character result | 1,200 and 900 / 700 and 600 | — | — | no cut: pass / cut 1: **fail** | — |
| P2 | user, assistant, user | 600 (cut 1) | assistant, user | fail | assistant, user | fail (pre-existing, unchanged) |
| P3 | user, assistant (tc), tool, assistant, user | 600 (cut 1) | assistant (tc), tool, assistant, user | fail | same | fail (pre-existing, unchanged) |

### 6.2 Answers to the Request

- **Can the cut leave the placeholder first?** No.
  - The placeholder is always followed by an operator entry, so its index is below `last_user`. The inner loop of the cut steps past a marked entry while `cut < last_user`.
  - In 18,000 random builds no request had the placeholder first after the system messages, and no summary held `NO_REPLY`. N4 shows that T7 detects the opposite.
- **Can the cut leave an assistant message first?** Yes, as before the change.
  - With a plain assistant message, the case is pre-existing and excluded by the issue and the change. Its frequency is unchanged: 3,515 builds at both ends.
  - With an assistant tool-call message first, the change alters the outcome:
    - When the round was answered (P3), the request failed the rule before the change and still fails it.
    - When the round was unanswered (P1, cut 1), the request passed the rule at `0b23876`: after the tool-call message and the tool message are left out, the first counted message is the operator's. At `a8d34d8` the first counted message is `NO_REPLY`, and the request fails the rule.
  - A retry does not move the cut, because the merged operator message stays short (P1 + retry). The session stays refused until the operator deletes the round or the window changes. This is F-01.
- **Other invariants (18,000 builds at each end):** every tool message had its call, every request ended with an operator message, and no events list was modified.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `0b23876` | 1384 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `a8d34d8` | 1394 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

The counts match report §3.1 and §4.0. The 10 added tests account for the difference.

### 7.2 Commit Scope

`git diff --name-status -M 0b23876 a8d34d8` lists:

- `ai/webui/src/chat/context.py` (M);
- `dev/design/design-7d400678-web-gui.md` (M);
- `tests/webui/test_webui_chat_alternation.py` (A);
- `tests/webui/test_webui_chat_services.py` (M);
- `dev/reports/report-16b7d8f8-chat-tool-round-alternation.md` (A);
- the prompt move (R100).

These are the files in `deliverable.files` and the prompt move. Each commit touches only the files its message names. The history is linear (each commit has one parent), and `a8d34d8` is an ancestor of `origin/main`.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

### F-01 (medium): a summarised request can put `NO_REPLY` first among the messages the template counts

- **Class:** regression, and a defect introduced on lines the change altered (`_answered`; the cut loop in `build`).
- **Evidence:** P1 at window 600 and 700 (§6.1).
  - The cut stops on the assistant tool-call message of an unanswered round, because it skips tool entries and placeholders but not assistant entries.
  - The request after the system messages is then: assistant (tc), tool, `NO_REPLY`, user.
  - The alternation rule leaves out the first two, so it counts assistant, user, which is refused. The same request without the placeholder (at `0b23876`) counted user only, which is accepted.
- **Conditions:** every entry before the unanswered round is summarised, and the round and the following operator message fit in the window. A large tool result (for example `read_file`) makes this likely: the cut cannot stop on any earlier entry, and it stops on the call before it would summarise the result.
- **Impact:** the session is refused with the LC4-02 error. A retry does not help, because the merged operator message does not move the cut (P1 + retry). The workaround is the issue's: delete the tool-call message. The impact equals the defect the change fixes; the condition is narrower.
- **Rating:** medium. The rating follows the issue's own medium rating for the same consequence; the condition is narrower, but the failure persists. The planner may judge it low if it is classed with the pre-existing assistant-first case, which the change excluded. Both have the same remedy.
- **Confidence:** high, under the alternation rule the change itself adopts (T8). Not verified against a live oMLX template (O-06). It can be verified by sending the P1 window-600 request to Devstral on oMLX.
- **Remedy (proposed):** in the cut loop, step past every entry that is not an operator message: `while cut < last_user and history[cut][0].get("role") != "user"`. The cut then always stops on an operator message. This removes F-01 and the pre-existing assistant-first case (P2, P3). A test would run `mistral_alternation` over the requests of P1, P2 and P3 at windows that force a cut. A narrower remedy is to skip an assistant tool-call entry only when its round ends in a marked entry.

### F-02 (info): two test gaps

- A9 survives: no test has two unanswered tool rounds in one session, so a placeholder after the first round only would pass the suite.
- A7 survives `test_e7_tool_message_prevents_merge` at `a8d34d8` (§4.2). The `_merged` rule for tool rounds is now covered only by T8's identity branch.
- **Recommended action:** add one test with two unanswered rounds (two `NO_REPLY` messages; the rule passes). Add one assertion that runs `_merged` on `[user, assistant (tc), tool, user]` directly, and correct the E7 comment. Both fit in the F-01 remediation commit.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- O-01: `0dad518` (code) alone fails the two D-01 tests; `66b6208` makes them pass. The intermediate commit is not green, which affects bisection only.
- O-02: The operator permission for D-01 is recorded in report D-01 and in `dev/task.md`. The prompt and the change record are unchanged; the prompt is closed.
- O-03: `build`'s `summarised` count includes `NO_REPLY` entries, as it already included `MISSING_RESULT` entries. No code in `ai/` reads `summarised` outside `context.py`; only tests do.
- O-04: The design sentence says the operator message "is preceded" by the placeholder. That holds when the request is not summarised; under a cut both are summarised together (FR-02). This is consistent.
- O-05: A5 is equivalent. `_merged` merges only adjacent operator messages, and `_answered` inserts only between a tool message and an operator message. The order of the two therefore does not change the result.
- O-06: The alternation rule used by T8 and by these probes is the issue's description of the Mistral-family templates. It also assumes that templates accept the request's two or three system messages, as they did before the change. Neither was checked against the template source or a live endpoint.
- O-07: Pre-existing and excluded by the change: a cut that leaves a plain assistant message, or an answered round's tool-call message, first (P2, P3). The F-01 remedy would also remove it.
- O-08: Probes, A1 to A10 and the D-01 analysis were run at the operator's request, beyond the P02.10.1 scope.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-16b7d8f8"
  title: "Verification audit — change-16b7d8f8 placeholder reply after an unanswered tool round"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/context.py, tests/webui/test_webui_chat_alternation.py, tests/webui/test_webui_chat_services.py, design-7d400678 v1.16 (0b23876..a8d34d8; change-16b7d8f8)"
  criteria:
    - "change-16b7d8f8 rational.requirements FR-01 to FR-03; prompt-16b7d8f8 precisions, constraints, T1 to T8, N1 to N5 and success criteria"
    - "the two assertions changed under report D-01, checked by mutation at both ends of the range"
    - "summarisation path: fixed probes and 18,000 random builds at both ends against the Mistral alternation rule"
    - "added mutations A1 to A10 (requested)"
    - "regressions: full suite, linter.py dev and protocol_checker.py dev at 0b23876 and a8d34d8"
    - "commit scope against deliverable.files, the report and the prompt move"
  exclusions:
    - "Live endpoints (oMLX, Mistral API) and the real chat template source"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium:
    - "F-01: a cut that stops on the tool-call message of an unanswered round leaves NO_REPLY as the first message the alternation rule counts; the request is refused, whereas at 0b23876 the same request passed; a retry does not recover"
  low: []
  info:
    - "F-02: A9 (placeholder after the first unanswered round only) survives; A7 (_merged across a tool round) no longer fails test_e7_tool_message_prevents_merge"

observations:
  - "O-01: 0dad518 alone fails the two D-01 tests"
  - "O-02: D-01 permission recorded in the report and dev/task.md only"
  - "O-03: summarised counts NO_REPLY entries; no consumer outside context.py"
  - "O-04: design sentence consistent with FR-02"
  - "O-05: A5 equivalent mutant"
  - "O-06: alternation rule and multiple system messages taken from the issue, not from the template"
  - "O-07: pre-existing assistant-first cut (P2, P3), unchanged in frequency"
  - "O-08: probes and added mutations at the operator's request"

metrics:
  items_audited: 18
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 0
    info: 1

recommendations:
  - "One remediation round for F-01: the cut stops only on an operator entry, which also removes O-07 (included by operator decision 2026-12-17); test over P1 to P3 with mistral_alternation"
  - "Fold the F-02 tests into the same commit"
  - "Verification audit of the remediation, then the operator live check in solax-modbus"

traceability:
  design_refs:
    - "design-7d400678 v1.16 §8.2"
  issue_refs:
    - "issue-16b7d8f8"
  related_audits:
    - { audit_ref: "audit-0ba10345", relationship: "related (FR-04 merge)" }
    - { audit_ref: "audit-b5ecda1f", relationship: "format model" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 0b23876 1384 passed, 4 skipped; a8d34d8 1394 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. N1 to N5 killed with the report's failing sets; A1, A3, A4, A6, A7 (0b23876), A8, A10 killed; A5 equivalent; A7 (a8d34d8) killed by T8 only; A9 survives."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-16b7d8f8"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Operator decision: F-01 remediation includes the pre-existing assistant-first case (O-07)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **Stop condition (P02.11):** not met. F-01 is an introduced defect of medium severity. change-16b7d8f8 stays open for one remediation round.
- **Planner actions:**
  - Raise F-01 as a remediation of change-16b7d8f8: a T03 prompt with the cut rule of §8.0, a test over P1 to P3, and the F-02 tests.
  - Operator decision 2026-12-17: the remediation also covers the pre-existing assistant-first case (O-07), with the proposed rule (the cut stops only on an operator entry). The out-of-scope entry of change-16b7d8f8 and the technical_notes of issue-16b7d8f8 that exclude this case are to be revised accordingly in the remediation documents.
  - If the operator rates F-01 low instead, record it in `dev/task.md` as a deferred low, and record F-02 as an info with its recommended action. The change can then close after the live check.
- **Operator check (solax-modbus), after the remediation:**
  - a session whose reply failed after a tool call continues on oMLX;
  - the same with a large tool result in a session long enough to be summarised.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-16b7d8f8 |
| 1.1 | 2026-12-17 | §10.0, §11.0: operator decision to include the pre-existing assistant-first case (O-07) in the F-01 remediation |

---

Copyright (c) 2026 William Watson. MIT License.
