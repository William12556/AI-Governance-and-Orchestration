# Implementation Report: Placeholder Reply After an Unanswered Tool Round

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

prompt-16b7d8f8 (change-16b7d8f8, live check finding LC4-02) is implemented.

- **FR-01:** `context.build` inserts one assistant message, `NO_REPLY = '(no reply: the reply ended after its tool results)'`, after a role tool message whose next message has role user. The helper `_answered` runs between `_paired` and `_merged`. The placeholder event carries the marker `NO_REPLY_MARK` (`_no_reply`) and the time of the tool event before it. The events given to `build` are not modified.
- **FR-02:** the cut loop skips a marked entry as it skips a role tool entry; `assemble` gives no summary line for a marked entry.
- **FR-03:** design-7d400678 §8.2 has the specified sentence; Version History row 1.16.
- **Interruption:** the first run stopped under the prompt's stop condition (D-01). The operator then permitted updating the two conflicting assertions, and the implementation was completed in the same session.
- **Result:** full suite 1394 passed, 4 skipped (baseline 1384 passed, 4 skipped; +10 new tests); T1 to T8 pass; N1 to N5 each fail their tests; both checkers 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/context.py` | `NO_REPLY`, `NO_REPLY_MARK`, `_answered`; two conditions in `build` (FR-01, FR-02); module docstring paragraph change-16b7d8f8 |
| `tests/webui/test_webui_chat_alternation.py` | New: T1 to T8, the two-result edge case, and the Mistral alternation rule helper |
| `tests/webui/test_webui_chat_services.py` | Expectations of two existing tests include the `NO_REPLY` message (D-01) |
| `dev/design/design-7d400678-web-gui.md` | §8.2 sentence, status line, Version History 1.16 (FR-03) |
| `dev/reports/report-16b7d8f8-chat-tool-round-alternation.md` | New (this report) |
| `dev/prompt/closed/prompt-16b7d8f8-chat-tool-round-alternation.md` | Moved from `dev/prompt/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (starting commit `0b23876`) | 1384 passed, 4 skipped, 0 failed |
| Probe of FR-01 before the stop (scratch copy) | 1382 passed, 2 failed, 4 skipped |
| Final | 1394 passed, 4 skipped, 0 failed |

### 3.2 New Tests

All in `tests/webui/test_webui_chat_alternation.py`; all pass.

| Test | Scenario | Function |
|---|---|---|
| T1 | user, tool call, result, error, user: NO_REPLY before the user message; events unchanged (deep copy) | `test_t1_placeholder_after_unanswered_tool_round`, `test_t1_placeholder_event` |
| T2 | call without a stored result: MISSING_RESULT, then NO_REPLY | `test_t2_placeholder_after_missing_result` |
| T3 | complete tool round, then user: no NO_REPLY | `test_t3_complete_tool_round_no_placeholder` |
| T4 | last message is the tool result: no NO_REPLY | `test_t4_round_in_progress_no_placeholder` |
| T5 | tool result, user A, error, user B: one NO_REPLY, one merged message | `test_t5_one_placeholder_before_merged_operator_messages` |
| T6 | result without its call: left out, no NO_REPLY, operator messages merged | `test_t6_result_without_call_no_placeholder` |
| T7 | first tool round summarised: no NO_REPLY message or summary line; no tool message without its call; last operator message kept | `test_t7_placeholder_summarised_with_its_round` |
| T8 | Mistral alternation rule passes with the placeholder and fails with `_answered` replaced by the identity | `test_t8_mistral_alternation_rule` |
| Edge case | two results of one call message: one NO_REPLY after the second | `test_two_results_one_placeholder` |

### 3.3 Mutations

Each in its own copy of the working tree, full suite; not committed.

| Mutation | Required failures | Failed tests |
|---|---|---|
| N1 `_answered` not applied | T1, T2, T8 | T1, T2, T5, T7, T8, edge case; `test_6f872f37_t5…`, `test_e7_tool_message_prevents_merge` (8) |
| N2 placeholder also after a last tool message | T4 | T4; `test_t9_message_reply_with_tool_round`, `test_t8_round_limit`, `test_t4_max_rounds_limits_tool_rounds` (4) |
| N3 placeholder also before an assistant message | T3 | T3; `test_t11_build_after_proposal_and_decision` (2) |
| N4 cut may stop on the placeholder | T7 | T7 (1) |
| N5 placeholder gives a summary line | T7 | T7 (1) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Errors | Warnings |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` (baseline and final) | 0 | 4 (pre-existing: YAML `schema_type` in three design documents; one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` (baseline and final) | 0 | 0 |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

**D-01 (stop condition: existing assertions; resolved by operator permission).** The prompt's constraint reads: "If an existing assertion expects a tool result followed directly by an operator message in a request, stop." Two assertions in `tests/webui/test_webui_chat_services.py` did:

1. `test_6f872f37_t5_placeholder_for_unpaired_call` (change-6f872f37):
   - the expected roles ended `("tool", "c2"), ("user", None)`;
   - its second part compared the request of a fully paired session with `to_openai` of each event.
2. `test_e7_tool_message_prevents_merge` (change-0ba10345 E7): both role lists were `["system", "user", "assistant", "tool", "user"]`.

The session stopped and pushed a report (commit `8541646`). The operator then permitted updating the assertions (2026-12-17). The three expectations now include the assistant `NO_REPLY` message before the final operator message. The intent of both tests is kept: a tool result is not merged into an operator message, and a missing result still gets its placeholder.

**D-02 (version line).** The design has no separate version line; its Status line lists the amendment dates and versions. It gained "and 2026-12-17 (v1.16)".

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: The stop condition applied before any code change; the operator permitted the assertion update and the session continued (D-01).
- O-02: Under the pre-stop probe, no test outside the two in D-01 failed, so they were the full extent of the conflict.
- O-03: `test_6f872f37_t6_placeholder_cut_with_its_call` passes unchanged; its window (400) summarises the tool round together with the placeholder.
- O-04: N2 and N3 also fail tests of the runner and proposals (Section 3.3), which build requests with completed tool rounds; the placeholder rule is therefore covered beyond the new tests.
- O-05: T8 removes the placeholder by replacing `context._answered` with the identity (monkeypatch), so the test shows the rule fails without the change.
- O-06: The test environment had no engine or web GUI dependencies installed; `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` was needed before the baseline.
- O-07: The issue's out-of-scope note stands: a summarisation cut can still leave an assistant message first after the system messages; not changed here.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/jolly-lamport-lm7m64`
- **Starting commit:** `0b23876` (equal to `origin/main` at the start of the session)

| Commit | Message |
|---|---|
| `8541646` | docs(dev): report-16b7d8f8, implementation stopped (existing assertions conflict with FR-01) |
| `0dad518` | fix(webui): NO_REPLY placeholder after an unanswered tool round (change-16b7d8f8) |
| `66b6208` | test(webui): T1 to T8 of prompt-16b7d8f8; existing expectations include NO_REPLY |
| `9d2bcf4` | docs(dev): design-7d400678 v1.16, §8.2 placeholder after an unanswered tool round |

The commit that adds version 1.1 of this report and moves the prompt to `dev/prompt/closed/` follows these; its hash is given in the session's final message, since a commit cannot name its own hash.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation stopped under the prompt's stop condition (D-01) |
| 1.1 | 2026-12-17 | Implementation completed after operator permission for D-01; test, mutation and governance results; commits |

---

Copyright (c) 2026 William Watson. MIT License.
