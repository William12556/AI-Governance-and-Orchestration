# Provider Context Window: Implementation Report

Created: 2026 December 16

**Prompt:** `prompt-0ba10345` (iteration 1)
**Change:** `change-0ba10345`; issue `issue-0ba10345`
**Outcome:** stopped under the prompt's stop condition (§5.0). FR-01 to FR-04 are implemented and FR-06 (designs) is applied. FR-05 (documentation), tests E1 to E7, mutations Q1 to Q8 and the prompt move were not done.

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session branch and commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

- The design edits (a) to (g) are applied exactly, in a separate first commit (prompt FR-06).
- FR-02: `OpenAICompatProvider.live_context_window` for kind `openai_compatible` calls the new module-level `query_models_api_context_window(base_url, key, model, redact)`. The helper sends `GET <base_url>/models/<quoted model>` with a 10 s timeout and a bearer key only when the key is non-empty. It returns `max_context_length` only when that is a positive int (bool excluded); on any failure it logs a redacted WARNING and returns `None`. Kind `omlx` is unchanged. `DEFAULT_CONTEXT_WINDOW = 32768` is added to `ai/core/src/providers.py`.
- FR-01: `resolve_context_window` uses the order live value, per-model entry, global `context_window`, then `DEFAULT_CONTEXT_WINDOW`, logging a WARNING that lists the tiers tried. The function never returns `None` now. The tier 1 INFO line names `oMLX admin query` for the legacy path and kind `omlx`, and `provider Models API` otherwise. The kind is passed through an optional keyword `kind` or taken from the provider of a bound `live_query`.
- FR-03: `context.context_window_source(config, model, kind, live)` follows the FR-01 order with the sources `oMLX`, `provider`, `ai/config.yaml` and `default`, and `DEFAULT_WINDOW` is now the shared constant. `ChatService.window_query` is `(model, provider_name)`. Its default builds the provider through `Providers.provider` and calls `live_context_window`; any exception gives `None`. `window()` and `model_info()` run the query in a worker thread.
- FR-04: `context.build` merges adjacent role `user` messages after the decision prefixes and `_paired`, and before the size reduction. The merged entry keeps its first event, and `last_user` is computed on the merged history.
- The work stopped because two existing assertions, which the prompt does not permit to change, contradict FR-04 (§5.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `dev/design/design-14e05e35-engine-generalisation.md` | design_text (a) to (d); v1.35 |
| `dev/design/design-7d400678-web-gui.md` | design_text (e) to (g); v1.14 |
| `ai/core/src/providers.py` | FR-02; `DEFAULT_CONTEXT_WINDOW`; `_positive_int`; `query_models_api_context_window`; module docstring |
| `ai/engine/src/orchestrator.py` | FR-01; `kind` keyword; import of `DEFAULT_CONTEXT_WINDOW`; caller comment; module docstring |
| `ai/webui/src/chat/context.py` | FR-03 (`context_window`, `context_window_source`, `_positive`); FR-04 (`_merged`, used in `build`); module docstring |
| `ai/webui/src/chat/runner.py` | FR-03 (`_live_window`, `_live`, `window`, `model_info`); module docstring |
| `tests/engine/test_providers.py` | existing assertions, below |
| `tests/engine/test_runtime_hygiene.py` | existing assertions, below |
| `tests/webui/test_webui_chat_services.py` | existing assertions, below |
| `dev/reports/report-0ba10345-provider-context-window.md` | this report |

Existing assertions changed (line numbers before the change). All are permitted by the prompt's constraints:

| File:line | Test | Change and reason |
|---|---|---|
| `tests/engine/test_providers.py:123` | `test_live_context_window_only_for_omlx` | `openai_compatible` now has a live query (FR-02). The query is stubbed and the test expects its value instead of `None`. |
| `tests/engine/test_providers.py:296` | `test_context_window_per_role` | Live before per-model (FR-01): 40960 becomes 1000. |
| `tests/engine/test_providers.py:297` | `test_context_window_per_role` | Unresolved `is None` becomes 32768 (FR-01 tier 4). |
| `tests/engine/test_providers.py:311-313` | `test_d1_per_model_entry_before_live_query` | The per-model entry is tier 2, so the live query now returns `None`. INFO text is `tier 2: config per-model entry for magistral`. |
| `tests/engine/test_providers.py:318` | `test_d2_live_query_without_entry` | INFO text is `tier 1: live provider Models API` (a lambda has no kind). |
| `tests/engine/test_providers.py:323` | `test_d3_global_override_wins` | Live 1000 now wins over global. Two lines are added for per-model before global and for global alone. |
| `tests/engine/test_providers.py:327-330` | `test_d4_unresolved_lists_tiers_2_and_3` | `is None` becomes 32768. The tier names change and tier 1 is now listed before tier 2. |
| `tests/engine/test_providers.py:335, 337` | `test_d4_unresolved_without_live_query` | `is None` becomes 32768, and the text becomes `tier 1 (live query): not available`. |
| `tests/engine/test_runtime_hygiene.py:145` | `test_t4_null_model_context_windows_is_empty` | `is None` becomes 32768. |
| `tests/engine/test_runtime_hygiene.py:166` | `test_t6_valid_model_context_windows_entry_passes` | Live before per-model: the call now uses `live_query=None`, so the entry (tier 2) is checked. |
| `tests/webui/test_webui_chat_services.py:245-248` | `test_t7_window_sources` | New `live` callable form. Live before configuration, and a live value is accepted for `openai_compatible` (FR-03). |

No `window_source` assertion of `tests/webui/test_webui_chat_settings.py` needed a change. The `svc.window_query = lambda m, u: ...` helpers are unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

| Run | Command | Result |
|---|---|---|
| Baseline (`67e4d23`) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1307 passed, 4 skipped |
| At stop (`01933f4`) | same | 2 failed, 1305 passed, 4 skipped |

Failures at the stop, both caused by FR-04 (§5.0):

- `tests/webui/test_webui_chat_actions.py::test_t7_build_after_delete_in_tool_round`
- `tests/webui/test_webui_documents_proposals.py::test_t5_decision_lines`

| Test | Status |
|---|---|
| E1 to E7 | Not written (stopped) |
| E8 | Not met: 2 failures beyond the baseline |
| Q1 to Q8 | Not run (stopped) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | At stop |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same pre-existing warnings: schema_type of three designs, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **Stop (conflict with existing tests).** FR-04 merges adjacent user messages in the request. Two existing assertions expect such messages to stay separate, and the prompt's constraints do not permit changing either of them:
  - `tests/webui/test_webui_chat_actions.py:335` (`test_t7_build_after_delete_in_tool_round`). After q1's reply group is deleted, q1 and q2 are adjacent. The assertion expects `["B", "q1", "q2", "a2", "q3", "a3"]`; the request now holds `"q1\n\nq2"`. The test is about tool-call pairing after deletion; its message list is incidental to that intent.
  - `tests/webui/test_webui_documents_proposals.py:338` (`test_t5_decision_lines`). The sequence user `one`, a rejected decision, then user `Proposal p-00000006 rejected: Bad.` has no reply between the two operator messages. The assertion expects `["one", "Proposal p-00000006 rejected: Bad."]`; the request now holds one merged message. The test is about not repeating a decision line.
  
  Under the prompt's stop condition, the work ended here. FR-05 (documentation), E1 to E7, Q1 to Q8, the prompt move to `dev/prompt/closed/` and the final run were not done.
- **`context.context_window` compatibility form.** `tests/webui/test_webui_chat_settings.py:455` (`test_t5_key_source_order_and_legacy_roles`) calls `context.context_window(config, model, kind, base_url, query)` with five arguments. That line is outside the permitted assertions. So that it passes unchanged, `context_window` takes an optional fifth argument, `query`: when `query` is given, the fourth argument is a base_url and the live value is `query(model, base_url)`. `context_window_source` has only the prompt's signature, `(config, model, kind, live)`.
- **Optional `kind` keyword in `resolve_context_window`.** It is added, as the prompt allows ("pass the kind from the caller or derive it from the bound provider"). When it is omitted, the kind is taken from `live_query.__self__.kind`. A plain callable without a kind is logged as `provider Models API`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- To resume, the planner decides whether `test_webui_chat_actions.py:335` and `test_webui_documents_proposals.py:338` may change. Both expected values would become the merged message (`"q1\n\nq2"`; `"one\n\nProposal p-00000006 rejected: Bad."`), or the test inputs would gain a reply between the two operator messages.
- Remaining work for a next iteration: FR-05 documentation (seven files); tests E1 to E7; mutations Q1 to Q8; final suite and checkers; prompt move.
- In `main_async`, the branch `context window (<role>): unknown — budget tracking disabled` is still in the code but is no longer reached, because `resolve_context_window` never returns `None`. The same holds for the `context_window is None` note in `write_context_budget` (set `context.context_window`).
- The tier 1 check now refuses a live value that is not a positive int (`0`, negatives, `True`, strings). Before this change, tier 3 accepted any non-`None` value. `query_omlx_context_window` itself is unchanged and still returns `int(ctx)` for any non-null setting.
- `query_models_api_context_window` redacts the key it was given and then applies the provider's `redact()`. The key itself is read from `client.api_key`, the same value `_omlx_key` reads in the GUI.
- The GUI's 60 s window cache is unchanged. A provider's live value is cached per `(provider, model)` like the configured value.
- Operator live check after propagation to solax-modbus, as the prompt's notes describe:
  - Engine start lines show tier 1 for the Devstral 8Bit roles (262,144).
  - The Model tab shows `oMLX` for Devstral 8Bit. For Devstral 6Bit it shows the configured value or `default` until `max_context_window` is set in oMLX. For mistral-medium-3.5 it shows `provider` with the model card's window; check that the Models API does not return its documented default of 32,768.
  - A session with two operator messages in a row continues on oMLX.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch and commits

**Branch:** `claude/adoring-mendel-nr2kx4` (pushed, not merged)
**Starting commit:** `67e4d238eb93bcbf7021f5a9518b352f6a5e7d3e` (origin/main)

| Commit | Message |
|---|---|
| `5432ae5` | docs(dev): design-14e05e35 v1.35 and design-7d400678 v1.14 (provider context window) |
| `5f8b604` | fix(core): live context window for openai_compatible; DEFAULT_CONTEXT_WINDOW |
| `0238bb5` | fix(engine): provider value first in the context-window chain |
| `e9b3a1e` | fix(webui): window from the provider first; merge adjacent operator messages |
| `01933f4` | test(engine,webui): tier-order assertions for change-0ba10345 |
| (this commit) | docs(dev): report-0ba10345 (stopped on a test conflict) |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial report: stopped under the prompt's stop condition at the FR-04 test conflict |

---

Copyright (c) 2026 William Watson. MIT License.
