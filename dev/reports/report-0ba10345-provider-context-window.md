# Provider Context Window: Implementation Report

Created: 2026 December 16

**Prompt:** `prompt-0ba10345` (iteration 1, with the constraint addition of 2026-12-16)
**Change:** `change-0ba10345`; issue `issue-0ba10345`
**Outcome:** complete. FR-01 to FR-06 and FR-07 (designs) are met, E1 to E8 pass, Q1 to Q8 each fail their tests, and the prompt is closed.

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

- **Designs:** edits (a) to (g) are applied exactly, in a separate first commit (prompt FR-06).
- **FR-02:** `OpenAICompatProvider.live_context_window` for kind `openai_compatible` calls the new module-level `query_models_api_context_window(base_url, key, model, redact)`. The helper sends `GET <base_url>/models/<model>` with the model quoted (`safe=''`) and a 10 s timeout, and adds the bearer key only when it is non-empty. It returns `max_context_length` only when that is a positive int (bool excluded); on any failure it logs a redacted WARNING and returns `None`. Kind `omlx` is unchanged. `DEFAULT_CONTEXT_WINDOW = 32768` is added to `ai/core/src/providers.py`.
- **FR-01:** `resolve_context_window` uses the order live value, per-model entry, global `context_window`, then `DEFAULT_CONTEXT_WINDOW`, logging a WARNING that lists the tiers tried. The function never returns `None` now. The tier 1 INFO line names `oMLX admin query` for the legacy path and kind `omlx`, and `provider Models API` otherwise. The kind is passed through an optional keyword `kind` or taken from the provider of a bound `live_query`.
- **FR-03:** `context.context_window_source(config, model, kind, live)` follows the FR-01 order with the sources `oMLX`, `provider`, `ai/config.yaml` and `default`. `context.context_window(config, model, kind, live)` returns the window only, and `DEFAULT_WINDOW` is the shared constant. `ChatService.window_query` is `(model, provider_name)`. Its default builds the provider through `Providers.provider` and calls `live_context_window`; any exception gives `None`. `window()` and `model_info()` run the query in a worker thread.
- **FR-04:** `context.build` merges adjacent role `user` messages after the decision prefixes and `_paired`, and before the size reduction. The merged entry keeps the event of its first message, so its summary line is that event's line. `last_user` is computed on the merged history.
- **FR-05 (documentation):** seven documents now state the new order (§2.0).
- **Stop and resumption:** the first run stopped on two assertions that contradicted FR-04. The planner and operator decision of 2026-12-16, recorded as an addition to the prompt's constraints, resolved it (§5.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `dev/design/design-14e05e35-engine-generalisation.md` | design_text (a) to (d); v1.35 |
| `dev/design/design-7d400678-web-gui.md` | design_text (e) to (g); v1.14 |
| `ai/core/src/providers.py` | FR-02; `DEFAULT_CONTEXT_WINDOW`; `_positive_int`; `query_models_api_context_window`; module docstring |
| `ai/engine/src/orchestrator.py` | FR-01; optional `kind` keyword; import of `DEFAULT_CONTEXT_WINDOW`; caller comment; module docstring |
| `ai/webui/src/chat/context.py` | FR-03 (`context_window`, `context_window_source`, `_positive`); FR-04 (`_merged`, used in `build`); module docstring |
| `ai/webui/src/chat/runner.py` | FR-03 (`_live_window`, `_live`, `window`, `model_info`); module docstring |
| `tests/engine/test_providers.py` | E1 to E4 added; existing assertions, below |
| `tests/engine/test_runtime_hygiene.py` | existing assertions, below |
| `tests/webui/test_webui_chat_services.py` | E5 and E7 added; existing assertions, below |
| `tests/webui/test_webui_chat_settings.py` | E6 added; existing assertion, below |
| `tests/webui/test_webui_chat_actions.py` | existing assertion, below |
| `tests/webui/test_webui_documents_proposals.py` | existing assertion, below |
| `ai/engine/config.template.yaml` | FR-05: provider example comment, API model note, context block comments |
| `ai/engine/README.md` | FR-05: §6.0 config example comments and resolver sentence; v2.16 |
| `ai/engine/doc/guide-engine-operations.md` | FR-05: §3.0 context comments and the per-role window sentence; §6.5; v1.37 |
| `docs/guide-getting-started.md` | FR-05: §5.1 comment; v1.16 |
| `docs/guide-orchestration.md` | FR-05: §1.0 `context` row; v1.9 |
| `ai/profiles/mistral_api.md` | FR-05: §6.0 prerequisite (live `max_context_length`; entry as fallback); v1.6 |
| `ai/profiles/mlx_devstral_magistral_heterogeneous.md` | FR-05: §7.0 context-window sentence (set in oMLX; entry as fallback); v1.7 |
| `dev/prompt/prompt-0ba10345-provider-context-window.md` | constraint addition (decision of 2026-12-16), then moved to `dev/prompt/closed/` |
| `dev/reports/report-0ba10345-provider-context-window.md` | this report |

Existing assertions changed (line numbers before the change):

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
| `tests/webui/test_webui_chat_actions.py:335` | `test_t7_build_after_delete_in_tool_round` | q1 and q2 are adjacent after the deletion and are merged (FR-04): `"q1\n\nq2"`. Permitted by the decision of 2026-12-16. |
| `tests/webui/test_webui_documents_proposals.py:338` | `test_t5_decision_lines` | The two operator messages are merged (FR-04): `"one\n\nProposal p-00000006 rejected: Bad."`. A line is added checking that the decision line appears once. Permitted by the decision of 2026-12-16. |
| `tests/webui/test_webui_chat_settings.py:455` | `test_t5_key_source_order_and_legacy_roles` | New form `context.context_window({}, "m", "omlx", lambda: 4096)`. Permitted by the decision of 2026-12-16. |

No `window_source` assertion of `tests/webui/test_webui_chat_settings.py` needed a change. The `svc.window_query = lambda m, u: ...` helpers are unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

| Run | Command | Result |
|---|---|---|
| Baseline (`67e4d23`) | `python3 -m pytest tests/engine tests/webui tests/core -q` | 1307 passed, 4 skipped |
| First stop (`01933f4`) | same | 2 failed (the FR-04 conflict, §5.0), 1305 passed, 4 skipped |
| Final (`ef55b24` plus this commit) | same | 1341 passed, 4 skipped |

| Test | Location | Result |
|---|---|---|
| E1 tier order | `test_providers.py::test_e1_tier_order` (13 cases), `test_e1_legacy_query_is_tier_1` | pass |
| E2 log lines | `test_providers.py::test_e2_log_lines` | pass |
| E3 Models API query | `test_providers.py::test_e3_models_api_window` (7 cases), `test_e3_failures_are_redacted` (401, timeout), `test_e3_no_bearer_without_key` | pass |
| E4 omlx and anthropic | `test_providers.py::test_e4_omlx_and_anthropic_unchanged` | pass |
| E5 GUI order and sources | `test_webui_chat_services.py::test_e5_window_source_order` (omlx, openai_compatible) | pass |
| E6 model route | `test_webui_chat_settings.py::test_e6_*` (live 131072 `provider`; `window_query` raising; no live value) | pass |
| E7 request merge | `test_webui_chat_services.py::test_e7_*` (merge, tool and placeholder separation, merged last message and summary line) | pass |
| E8 full suite | as above | pass: no failure, 34 new tests |

Mutations (not committed). Each was run on the full offline suite in its own worktree at `ef55b24`:

| Mutation | Result | Target tests failing |
|---|---|---|
| Q1 configuration before live | killed (9 failed) | E1, E2, D1, D3, `test_context_window_per_role` |
| Q2 global before per-model | killed (3 failed) | E1 `[None-40960-8192-40960]`, E2, D3 |
| Q3 bearer header with an empty key | killed (1 failed) | E3 `test_e3_no_bearer_without_key` |
| Q4 `max_context_length` without the positive-int check | killed (3 failed) | E3 cases `0`, `"262144"`, `true` |
| Q5 GUI live value ignored for `openai_compatible` | killed (3 failed) | E5 `[openai_compatible-provider]`, E6, `test_t7_window_sources` |
| Q6 merge removed | killed (4 failed) | E7 (two tests), `test_t7_build_after_delete_in_tool_round`, `test_t5_decision_lines` |
| Q7 merge across a tool message | killed (4 failed) | E7 `test_e7_tool_message_prevents_merge` and three existing placeholder tests |
| Q8 tier 4 returns `None` | killed (9 failed) | E1 (three cases), D4, `test_context_window_per_role`, `test_t4_*` |

The first Q6 run was invalid: the mutation edit left a parenthesis unclosed, so collection failed. It was corrected and rerun; the result above is from the rerun.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same pre-existing warnings: schema_type of three designs, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **Stop on an FR-04 test conflict (resolved).** The first run stopped because two existing assertions expected adjacent operator messages to stay separate: `tests/webui/test_webui_chat_actions.py:335` and `tests/webui/test_webui_documents_proposals.py:338`. Neither was among the permitted changes. The planner and operator decision of 2026-12-16 permitted changing them, together with `tests/webui/test_webui_chat_settings.py:455`, and removing the optional fifth argument `query` of `context.context_window`. The decision is recorded as an addition to the prompt's constraints (`0e1b6b2`). The work then resumed and is complete. The temporary compatibility argument was removed in `d248122`.
- **`ai/engine/config.template.yaml` has no Version History table.** The rule "one Version History row per document" cannot apply to it without changing its layout, which the prompt forbids. The change id `change-0ba10345` is named in the edited comments instead.
- **Optional `kind` keyword in `resolve_context_window`.** It is added, as the prompt allows ("pass the kind from the caller or derive it from the bound provider"). When it is omitted, the kind is taken from `live_query.__self__.kind`. A plain callable without a kind is logged as `provider Models API`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- In `main_async`, the branch `context window (<role>): unknown — budget tracking disabled` is still in the code but is no longer reached, because `resolve_context_window` never returns `None`. The same holds for the `context_window is None` note in `write_context_budget` (set `context.context_window`).
- The tier 1 check refuses a live value that is not a positive int (`0`, negatives, `True`, strings, floats). Before this change, tier 3 accepted any non-`None` value. `query_omlx_context_window` itself is unchanged and still returns `int(ctx)` for any non-null setting.
- `query_models_api_context_window` replaces the key it was given and then applies the provider's `redact()`. The key is read from `client.api_key`, the value the GUI's `_omlx_key` also reads.
- In the GUI, the 60 s window cache is unchanged. A provider's live value is cached per `(provider, model)` like a configured value.
- `guide-engine-operations.md` §6.5 previously said Devstral reports `max_context_window: 393216`. The planner's facts in the prompt place 393,216 in `model_context_length`, so the sentence now names that field as unvalidated and unused.
- Q7 also killed three existing placeholder tests (change-6f872f37). Their placeholder tool results separate operator messages in the same way as stored results do.
- For the operator, a live check in solax-modbus after propagation:
  - Engine start lines show tier 1 (`live oMLX admin query`) with 262,144 for the Devstral 8Bit roles.
  - The Model tab shows `oMLX` for Devstral 8Bit. For Devstral 6Bit it shows the configured value or `default` until `max_context_window` is set in oMLX.
  - For mistral-medium-3.5 the Model tab shows `provider` with the model card's window. Check that the Models API does not return its documented default of 32,768.
  - A session with two operator messages in a row continues on oMLX.
  - Set `context.context_window` to null there, per the change's deployment notes. A non-null global no longer overrides a live value.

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
| `8dbdcbf` | docs(dev): report-0ba10345 (stopped on a test conflict) |
| `0e1b6b2` | docs(dev): prompt-0ba10345 constraint addition (FR-04 test conflict) |
| `d248122` | fix(webui): remove the compatibility argument of context.context_window |
| `40891a5` | test(engine,webui): E1 to E7 for change-0ba10345; FR-04 merged-message assertions |
| `ef55b24` | docs: context-window order with the provider's live value first |
| (this commit) | docs(dev): report-0ba10345 v1.1; close prompt-0ba10345 |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial report: stopped under the prompt's stop condition at the FR-04 test conflict |
| 1.1 | 2026-12-16 | Resumed after the planner and operator decision of 2026-12-16: three further assertions (§2.0), FR-05 documentation, E1 to E8, Q1 to Q8, final suite and checks; §5.0 resolved; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
