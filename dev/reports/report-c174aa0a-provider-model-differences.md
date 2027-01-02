# Implementation Report: Provider Boundary for Sampling Values and Content Chunks

Created: 2026 December 30

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations and Questions for the Planner](#60-observations-and-questions-for-the-planner)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-c174aa0a (change-c174aa0a, status approved) is implemented.

- **FR-01:** the shipped planner profile has no `sampling` block. Its header states why. A request with this profile carries no sampling value.
- **FR-02:** `providers.content_parts()` converts message content, a string or a list of chunks, into text and reasoning. `stream()` and `normalise()` both use it. A chunk of another type is logged once per reply, by its type only.
- **FR-03:** `Completion` and `StreamEvent` have the last field `native`. `providers.native_content()` assembles it.
- **FR-04:** the engine appends `native` to the history of a phase. The chat stores it in the message event and sends it back to the same provider and model only.
- **FR-05:** both token estimates count the text and the thinking of a content list.
- **Follow-up after the planner review (v1.1):** `native` is `None` when a content list assembles to nothing (Q-01). The manifest version is 12.21, and two tests no longer depend on the newest version row (Q-02).
- **Second follow-up (v1.2):** two further tests no longer expect a fixed manifest version (Q-04), and both designs name the cases in which a content list gives no `native` (Q-05).
- **Result:** the full suite has 3283 passed, 5 skipped and no failures. The 4 baseline failures (O-01) are resolved. C1 to C11 pass, M1 to M14 each fail their tests, and both checkers report 0 errors.
- **Not verified:** no provider was called. The chunk forms come from the issue, so the operator's live check is the first test against a real reply.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/governance/software-engineering/planner-profile.yaml` | FR-01 |
| `ai/core/src/providers.py` | FR-02, FR-03: `content_parts`, `native_content` and their helpers; `Completion.native`, `StreamEvent.native`; `stream`, `normalise`; module docstring |
| `ai/webui/src/chat/context.py` | FR-04: `_native`, `to_openai`, `build`; FR-05: `estimate_tokens`; module docstring |
| `ai/webui/src/chat/runner.py` | FR-04: `_stream`, `_run`, `_build`, `context_use`; module docstring |
| `ai/webui/src/chat/sessions.py` | Module docstring: key `native` |
| `ai/engine/src/orchestrator.py` | FR-04: `run_phase`; FR-05: `estimate_tokens` |
| `tests/core/test_content_chunks.py` | New: C1 to C5, 24 tests; Q-01, 2 tests |
| `tests/engine/test_native_content.py` | New: C9 and C10, 6 tests; Q-01, 1 test |
| `tests/webui/test_webui_native_content.py` | New: C6 to C8, C10 and C11, 15 tests |
| `tests/webui/test_webui_chat_services.py` | FR-01: the three named expectations |
| `tests/webui/test_webui_chat_routes.py` | FR-01: the named expectation |
| `ai/governance/software-engineering/manifest.yaml` | Q-02: model version 12.21 |
| `tests/engine/test_quarantine_deprecated.py` | Q-02: `test_q5_governance` without the two comparisons with 12.20 as the current version; the import of `yaml`, unused after this, removed |
| `tests/webui/test_webui_hardening_screens.py` | Q-02: `test_p12_layout_and_anchors` accepts `change-a4efecdd` in any version row |
| `tests/webui/test_webui_rc1_gate.py`, `tests/engine/test_overwatch_removed.py` | Q-04: comparison with the manifest version 12.20 removed (D-09) |
| `dev/design/design-7d400678-web-gui.md` | §8.1, §8.2, §9.1, §10.4; version 1.36; Q-05: §8.1, version 1.37 |
| `dev/design/design-14e05e35-engine-generalisation.md` | §4.1, §4.2; version 1.36; Q-05: §4.1, version 1.37 |
| `dev/requirements/requirements-7d400678-web-gui.md` | DEP-05, OQ-02; version 1.6 |
| `dev/prompt/prompt-c174aa0a-provider-model-differences.md` → `dev/prompt/closed/` | Prompt closed (`git mv`) |
| `dev/reports/report-c174aa0a-provider-model-differences.md` | New (this report) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

| Run | Tests | Passed | Skipped | Failed |
|---|---|---|---|---|
| Baseline (`fde32a6`), `python3 -m pytest tests/engine tests/webui tests/core -q` | 3240 | 3231 | 5 | 4 |
| Baseline, the same tests in four processes (D-01) | 3240 | 3231 | 5 | 4 |
| Implementation (v1.0 of this report), in four processes (D-01) | 3285 | 3276 | 5 | 4 |
| Follow-up (`ff46d83`), in four processes (D-01) | 3288 | 3281 | 5 | 2 |
| Second follow-up (`9198b62`), in four processes (D-01) | 3288 | 3283 | 5 | 0 |

- The 45 additional tests of the implementation are those of the three new files. The follow-up adds 3 tests for Q-01.
- The failed tests are the same in the first three runs (O-01). The follow-up run has none of them; its 2 failures are described in O-03 and resolved in the second follow-up.
- A run at `cf1f224` had a fifth failure, `test_webui_chat_settings.py::test_t8_runner_passes_offered_schemas`. It was caused by this change and is resolved in `aef186c` (D-07).
- The skips: three tests of `test_quarantine_deprecated.py` and one of `test_tracking_state_hygiene.py` do not run as root, and one of `test_stages.py` does not run on a case-sensitive file system.

### 3.2 C1 to C11

| Test | Result |
|---|---|
| C1 (3 tests) | Pass: five events in order, all strings; `native` on the done event only, with one thinking chunk (one item and the extra key) and one text chunk; `delta.reasoning_content` comes first; an empty chunk gives no event and does not start the generation time |
| C2 (2 tests) | Pass: the recorded string stream, which includes `reasoning_content`, and string replies are unchanged; `native` is `None` |
| C3 (6 tests) | Pass: list with a tool call; chunks as objects with and without `model_dump`; thinking as a string; a `[TOOL_CALLS]` marker in the text gives a call, in the thinking none |
| C4 (11 tests) | Pass: streamed and complete replies with a type `reference`, a dict, an int, a tuple, a type of 41 characters and values that JSON cannot write; one warning per type, without content |
| C5 | Pass: the received chunks equal a deep copy made before |
| C6 (2 tests) | Pass: the second and third request carry the native lists with unchanged `tool_calls`; the session file holds `native`, `content` and `reasoning`; the context estimate of the same model is higher than that of another model by the thinking; a done event without the attribute works |
| C7 | Pass: text only for another model and for another provider with the same model name; native again after the change back |
| C8 (9 tests) | Pass: text without usable native; `NO_REPLY` and the error event for thinking only; native with `tool_calls` for thinking with a tool call |
| C9 (4 tests) | Pass: native in both branches of `run_phase`; `work-summary.txt` and the returned text are the text; a stub without the attribute works; the tool call cap leaves native unchanged |
| C10 (4 tests) | Pass: text and thinking counted; strings and plain text blocks as before; `build` summarises because of the thinking |
| C11 | Pass: `sampling` is `{}` and the request has `None`; a project profile with temperature 0.7 still sends it. The route test is `test_t9_message_reply_with_tool_round` |

One further test, `test_native_joins_only_adjacent_chunks`, checks the assembling of FR-03 on its own.

Tests of the follow-up (Q-01), all passed: `test_native_is_none_when_nothing_remains` for `[]` and for one empty text chunk, each streamed and complete; `test_c9_tool_calls_only_with_an_empty_list` for `run_phase` with a reply that holds only a tool call and the content `[]`, where the history has the content `""`.

### 3.3 Mutations

Each mutation was applied to its own copy of the working tree, with the source code of `aef186c`. The three new test files were run in each copy; for M12 also the two changed test files. The unmutated control has 88 passed.

| Mutation | Failed tests | Result |
|---|---|---|
| M1 stream yields the list as text | C1, C4 | Killed |
| M2 thinking added to the text (complete reply; stream) | C3; C1 | Killed, both |
| M3 native also for string content | C2, C4, assembling | Killed |
| M4 adjacent chunks not joined | C1, C3, C5, assembling | Killed |
| M5 warning includes the chunk | C4 | Killed |
| M6 model not compared | C7, C6 | Killed |
| M7 provider not compared | C7 | Killed |
| M8 native for a blank reply without tool calls | C8 | Killed |
| M9 `run_phase` appends the text (both branches; each alone) | C9 | Killed, all three |
| M10 `work-summary.txt` written from native | C9 | Killed |
| M11 thinking not counted (chat; engine) | C10 and C6; C10 | Killed, both |
| M12 sampling block restored | C11, `test_t3_repository_planner_profile`, `test_t9_message_reply_with_tool_round` | Killed |
| M13 callers of `_build` pass no target (both; `_run` alone; `context_use` alone) | C6, C7, C8; C6, C7, C8; C6 | Killed, all three |
| M14 (follow-up, copy of `ff46d83`) `native_content` returns the empty list | The 3 tests of Q-01 | Killed |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final checks include this report, version 1.2, and the prompt move.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

- **D-01 (suite in four processes):** the final run used `pytest-xdist` (`-n 4 --dist loadfile`), installed in the container only, to save time. It does not check for effects between files of different processes. The baseline was run both ways, with the same result.
- **D-02 (objects inside thinking):** the prompt converts chunk objects for `native`. The items of a `thinking` list are converted in the same way. Without this, a reply of plain objects without `model_dump` could not be written as JSON.
- **D-03 (conversion errors):** a chunk without fields, for example a number in the list, cannot be converted. It is treated like a list that `json.dumps` refuses: `native` is `None` and one warning names the exception type.
- **D-04 (single thinking chunk):** a thinking chunk that is not joined with another keeps its field `thinking` as received, also when it is a string or has several items. The prompt states the form with one item for joined chunks only.
- **D-05 (content of another Python type):** the warning for a dict that is not in a list names its type field when it has one, for example `'text'`, by the general rule of FR-02.
- **D-06 (requirements reference):** the header and the References of design-7d400678 name requirements v1.6, as in earlier changes.
- **D-07 (target passed only when needed):** the prompt lets `_build` pass provider and model to `context.build`. The existing test `test_t8_runner_passes_offered_schemas` replaces `context.build` with a function of five parameters, so a sixth argument on every call fails there, and the prompt does not allow a change of that test. `_build` therefore passes `target` only when a visible event of the session has the key `native`. The requests are the same as with an argument on every call, because `target` has no effect without native content. See Q-03.
- **D-08 (follow-up, 2 failures):** the follow-up expects a suite without failures and permits no other file. The manifest change was made as instructed. The two tests that it breaks were not changed, because they are not named (O-03, Q-04).
- **D-09 (second follow-up, Q-04):** in both tests the line that read the manifest was removed with the comparison, because nothing else used its result.
- **D-10 (second follow-up, Q-05):** the designs name a second case in the same sentence: `native` is also `None` when the content cannot be written as JSON. The code has done this since `ebf1c84`, and the designs did not state it. It is added because the designs are to agree with the code before the audit.

The planner review accepted D-01 to D-07. No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations and Questions for the Planner

### 6.1 Observations

- **O-01 (baseline failures, resolved by the follow-up):** four tests failed at the starting commit.
  - `tests/engine/test_run_record.py::test_a4_manifest_version_tracks_governance` and `tests/engine/test_quarantine_deprecated.py::test_q5_governance`: `governance.md` has version 12.21 since `b1a4959`, and `manifest.yaml` still had 12.20.
  - `tests/webui/test_webui_hardening_screens.py::test_p12_layout_and_anchors`, cases `doc-guide-engine-operations.md` and `docs-guide-install.md`: the test expected `change-a4efecdd` in the last version row. `b1a4959` and `1d820d2` added newer rows without it.
- **O-02 (engine estimate):** a content block that has a key `text` but not the type `text` was counted before and is no longer counted. The engine builds no such block.
- **O-03 (two further tests with the version 12.20, resolved by the second follow-up):** `tests/webui/test_webui_rc1_gate.py::test_h9_the_installed_manifest_explains_each_keyword` and `tests/engine/test_overwatch_removed.py::test_h2_governance_version_12_19` each compared the manifest version with `"12.20"`. They passed while the manifest was behind `governance.md` and failed with 12.21. Q-02 of version 1.0 did not name them; the search for that question covered only the failing tests.
- **O-04 (documents and Q-01):** design-14e05e35 §4.1, design-7d400678 §8.1 and change-c174aa0a FR-03 state that `native` is set when the content was a list. Up to version 1.36 the designs did not name the exception for a list that assembles to nothing; version 1.37 of both names it. The approved change document is unchanged: its FR-03 still reads without the exception, and the answer to Q-01 governs.
- **O-05 (`main` has moved):** `origin/main` is at `51a403d`, one commit after the starting commit. A fast-forward merge is not possible (CLAUDE.md §4.0).

### 6.2 Questions for the Planner

- **Q-01:** What is `native` when a reply has a content list that assembles to nothing, for example `[]` or one empty text chunk?
  - Option A: `native` is the empty list, as change-c174aa0a FR-03 reads. The chat then sends the text, because FR-04 requires a non-empty list there. The engine sends `content: []`, because FR-04 tests only for `None`. Whether a provider accepts an empty list is not known; a reply that holds only tool calls could have this form.
  - Option B: `native` is `None` in this case, and both send the text.
  - Recommendation: option B, a change of one line in `native_content`.
  - Reading used for version 1.0: option A, the literal text of the requirement.
  - **Answer (planner review, approved by the operator): option B.** Implemented in `9fa8eda`.
- **Q-02:** How are the baseline failures of O-01 resolved?
  - Option A: set the version in `manifest.yaml` to 12.21, and let the layout test look for `change-a4efecdd` in any version row instead of the last one.
  - Option B: name `change-a4efecdd` in each new last row of the two guides.
  - Recommendation: option A. The manifest version is a real discrepancy, and the expectation of the layout test fails with every new version row.
  - Reading used for version 1.0: the failures belong to the baseline and stay as they are.
  - **Answer (planner review, approved by the operator): option A, extended** to `test_q5_governance`. Implemented in `ff46d83`.
- **Q-03:** Does the condition of D-07 stay?
  - Option A: keep it. No existing test changes.
  - Option B: pass `target` on every call and add the parameter to the stand-in of the test. The code is one line shorter.
  - Recommendation: option A, because the behaviour is the same and the call for sessions without native content is unchanged.
  - Reading used for version 1.0: option A.
  - **Answer (planner review): option A.** No change.
- **Q-04:** How are the two failures of O-03 resolved?
  - Option A: remove the comparison with `"12.20"` from both tests. `test_a4_manifest_version_tracks_governance` compares the manifest with the last version row.
  - Option B: set both comparisons to `"12.21"`. They fail again with the next governance version.
  - Recommendation: option A, one line in each file. In a copy of `ff46d83` with these two lines removed, all tests of the two files and of `test_run_record.py` pass.
  - Reading used for version 1.1: the instruction to change no other file takes precedence over the expected suite result.
  - **Answer (planner review): option A.** Implemented in `7fa3c4b`.
- **Q-05:** Are the documents of O-04 to name the exception?
  - Option A: add it to design-14e05e35 §4.1 and design-7d400678 §8.1 with the next change of these documents.
  - Option B: leave them; the docstring of `native_content` states the rule.
  - Recommendation: option A.
  - Reading used for version 1.1: no change.
  - **Answer (planner review): add it now**, so that the designs are correct before the audit. Implemented in `9198b62`.

No question is open.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/laughing-meitner-u92ii8`
- **Starting commit:** `fde32a6`, equal to `origin/main` after `git fetch origin main` at the start of the session

| Commit | Message |
|---|---|
| `ebf1c84` | fix(core): convert message content of any form at the provider boundary |
| `f707deb` | fix(webui): send no default sampling values and replay native content |
| `7b0057b` | fix(engine): replay native content in a phase |
| `c2f7c65` | test: content chunks, native replay and planner profile without sampling |
| `cf1f224` | docs(dev): requirements v1.6 and designs v1.36, content chunks and sampling |
| `aef186c` | fix(webui): pass the request target only for a session with native content |
| `a04620d` | docs(dev): implementation report c174aa0a, close the prompt |
| `9fa8eda` | fix(core): no native content when a content list assembles to nothing |
| `ff46d83` | fix(governance): manifest version 12.21, version tests without the last row |
| `26e956f` | docs(dev): report c174aa0a v1.1, follow-up after the planner review |
| `7fa3c4b` | test: no fixed manifest version in two tests |
| `9198b62` | docs(dev): designs v1.37, native content is None for an empty list |

`9fa8eda` to `26e956f` are the follow-up, `7fa3c4b` and `9198b62` the second follow-up. They are followed by the commit of version 1.2 of this report. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-30 | Initial report: implementation complete; tests, mutations, governance checks and commits |
| 1.1 | 2026-12-31 | Follow-up after the planner review: answers to Q-01 to Q-03, their implementation and results; D-08, O-03 to O-05, Q-04 and Q-05 added |
| 1.2 | 2027-01-02 | Second follow-up: answers to Q-04 and Q-05, their implementation and results; D-09 and D-10 added |

---

Copyright (c) 2026 William Watson. MIT License.
