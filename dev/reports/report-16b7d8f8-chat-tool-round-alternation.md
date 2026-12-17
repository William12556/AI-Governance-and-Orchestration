# Implementation Report: Placeholder Reply After an Unanswered Tool Round (Stopped)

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

prompt-16b7d8f8 (change-16b7d8f8, LC4-02) was not implemented. The session stopped under the prompt's stop condition: two existing assertions expect a tool result followed directly by an operator message in a request, which FR-01 changes.

- **Conflicting tests:** `test_6f872f37_t5_placeholder_for_unpaired_call` and `test_e7_tool_message_prevents_merge` in `tests/webui/test_webui_chat_services.py` (Section 5.0).
- **Evidence:** a minimal FR-01 implementation in an uncommitted scratch copy fails exactly these two tests and no other (Section 3.0).
- **State:** no code, test or design change is committed. The prompt stays in `dev/prompt/`; the issue and change stay active.
- **Needed decision:** the planner permits updating the two assertions (or revises the prompt), then the prompt is run again.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/reports/report-16b7d8f8-chat-tool-round-alternation.md` | New (this report) |

No file of `deliverable.files` other than this report was changed. The prompt was not moved to `dev/prompt/closed/`, because it is not complete.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Command | Result |
|---|---|---|
| Baseline (starting commit) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1384 passed, 4 skipped, 0 failed |
| Probe (scratch copy, not committed) | same, with a minimal FR-01 helper applied in `build` between `_paired` and `_merged` | 1382 passed, 2 failed, 4 skipped |

Failures of the probe:

- `test_6f872f37_t5_placeholder_for_unpaired_call`
- `test_e7_tool_message_prevents_merge`

T1 to T8 were not written and N1 to N5 were not run, because the implementation stopped before the code change.

The baseline needed the dependencies of `ai/engine/requirements.txt` and `ai/webui/requirements.txt` installed; before installation, collection failed with 6 errors.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Errors | Warnings |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` (baseline) | 0 | 4 (pre-existing: YAML `schema_type` in three design documents; one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` (baseline) | 0 | 0 |

The checks are re-run after this report is added; the results are stated in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

**D-01 (stop condition: existing assertions).** The prompt's constraint reads: "If an existing assertion expects a tool result followed directly by an operator message in a request, stop." Two assertions do:

1. `test_6f872f37_t5_placeholder_for_unpaired_call` (change-6f872f37):
   - the expected roles end with `("tool", "c2"), ("user", None)`; FR-01 inserts an assistant `NO_REPLY` message between them;
   - the second part compares the request of a fully paired session (user, assistant with two tool calls, two tool results, user) with `to_openai` of each event; FR-01 adds `NO_REPLY` after the second tool result.
2. `test_e7_tool_message_prevents_merge` (change-0ba10345 E7):
   - both role lists are `["system", "user", "assistant", "tool", "user"]`; FR-01 makes them `["system", "user", "assistant", "tool", "assistant", "user"]`.

Proposed resolution, for the planner to decide: update the three expectations to include the assistant `NO_REPLY` message before the final operator message (the intent of both tests, a tool result never merged into or lost before an operator message, is kept), and re-issue the prompt with that permission.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: The stop condition applied: `test_6f872f37_t5_placeholder_for_unpaired_call` and `test_e7_tool_message_prevents_merge` assert a tool message followed directly by a user message (D-01).
- O-02: No other test in `tests/engine`, `tests/webui` or `tests/core` failed under the probe, so the two assertions are the full extent of the conflict.
- O-03: `test_6f872f37_t6_placeholder_cut_with_its_call` passed under the probe; its window (400) summarises the tool round together with the placeholder.
- O-04: The test environment had no engine or web GUI dependencies installed; `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` was needed before the baseline.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/jolly-lamport-lm7m64`
- **Starting commit:** `0b23876` (equal to `origin/main` at the start of the session)
- **Commits:** one commit adding this report (`docs(dev)`); its hash is given in the session's final message, since a commit cannot name its own hash.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation stopped under the prompt's stop condition (D-01) |

---

Copyright (c) 2026 William Watson. MIT License.
