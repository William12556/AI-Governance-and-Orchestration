# Verification Audit — Provider Context Window (change-0ba10345)

Created: 2026 December 16

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-0ba10345, option A of report-7d400678-model-connections-review. It makes the provider's live value the first tier of the context-window chain in the engine and the web GUI, adds a live window for kind `openai_compatible`, and merges consecutive operator messages in the chat request. The claims audited are issue-0ba10345, change-0ba10345 v1.1, prompt-0ba10345 (closed, with its constraint addition) and report-0ba10345 v1.1.
  - Implementing session (branch `claude/adoring-mendel-nr2kx4`): eleven commits, `5432ae5` to `3af5885` (§5.3).
  - Range requested: `67e4d23..3af5885` on `main`. `67e4d23` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added mutations beyond the prompt's own (the FR-04 merge with summarisation and decision prefixes, the GUI window cache, key redaction in the Models API query) and a check that no key reaches a log, error text or response. This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01, FR-03, FR-04, FR-05 (designs) and FR-06 (documentation) are met as the prompt specifies, apart from one stale comment block (F-04). FR-02 is met in letter, but the prompt's security criterion is not met in two conditions (F-01, F-02).
  - **Design edits:** applied byte for byte. The prompt's edits (a) to (g), applied by script to `67e4d23`, give the files of `5432ae5` and `3af5885` exactly.
  - **Changed existing assertions:** fourteen rows, as report §2.0 lists them. All are permitted by the prompt's constraints and its addition of 2026-12-16 (§5.2).
  - **Mutations:**
    - The prompt's Q1 to Q8 each fail their target tests, with the same failing sets and counts as report §3.0.
    - Of 24 additional mutations, 11 are killed. R1 and R2 survive only because each covers the other; R3, which removes both, is killed.
    - Eleven survive: the GUI window cache and its worker-thread calls (C1 to C5, C8), the protection of a merged last operator message from summarisation (M1), the decision prefix of a merged second message (M3), header logging at DEBUG (R4), the bearer's source (R6) and the legacy tier 1 label (E2) (F-05).
  - **Suite:** `67e4d23` 1307 passed, 4 skipped; `3af5885` 1341 passed, 4 skipped. `linter.py dev` gives 0 errors and 4 warnings at both commits. `protocol_checker.py dev` gives 0 errors and 0 warnings at both (§5.1).
  - **Commit scope:** limited to `deliverable.files`, the report and the prompt's constraint addition and move (§5.3).
  - **Key exposure:** no key reaches a response body (G1 to G4) or the log for well-formed keys and for HTTP errors that echo the header (K1, K2, G1, G2). Two paths remain:
    - F-01 (medium): a key that ends in CR or LF reaches the WARNING log in repr form.
    - F-02 (low, security-relevant): the bearer header follows a redirect to another host or scheme.
  - **Findings:**
    - F-01 (medium): `query_models_api_context_window` writes a key with a CR or LF into the WARNING line. `http.client` rejects the header with a `ValueError` whose text holds the header value in repr form, and neither the key replacement nor `redact()` matches that form.
    - F-02 (low, security-relevant): `urllib` forwards `Authorization: Bearer <key>` on a redirect to another host, and to `http` from `https`. The OpenAI SDK's client strips the header on such redirects.
    - F-03 (low): when a merged operator message is summarised, only its first message gets a summary line. The later messages leave the request entirely; at `67e4d23` each had its own line.
    - F-04 (low): the `model_context_windows` comments in `ai/engine/config.template.yaml` still say the entries override the live value.
    - F-05 (info): eleven additional mutations survive.
- **Recommendation:** F-01 is an introduced defect of medium severity, and F-02 is a security-relevant low treated as medium (P02.11). change-0ba10345 does not meet the change stop condition. One remediation round is required for F-01 and F-02; F-03 to F-05 can go into it or to the task register (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. The audit worked on session branch `claude/clever-curie-vd6f45`, which was at `5cd7848` (= `origin/main`) when the audit started. `5cd7848` is `3af5885` plus one documentation commit (the change-b5ecda1f triple and `dev/task.md`; O-13).
- **Documents read:**
  - governance P02.10 and P02.11;
  - change-0ba10345, issue-0ba10345, prompt-0ba10345 (closed; constraints, the addition of 2026-12-16, E1 to E8, Q1 to Q8, success criteria);
  - report-0ba10345 v1.1;
  - report-7d400678-model-connections-review §3.3 to §3.5;
  - audit-c797fb0f, whose layout this audit follows.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `67e4d23` and `3af5885`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff 67e4d23 3af5885` was read line by line against FR-01 to FR-06 of change-0ba10345 and the prompt's precisions. The call sites it depends on were read with it:
  - `providers.py`: `query_omlx_context_window`, `_resolve_api_key`, `_keychain_secret`, `make_provider`, `OpenAICompatProvider.redact`, `AnthropicProvider.live_context_window`;
  - `orchestrator.py`: `main_async` (readiness before the window, the `unknown` branch);
  - `context.py`: `to_openai`, `decision_prefixes`, `summary_line`, `_paired`, `build`;
  - `runner.py`: `window`, `model_info`, `context_use`; `binding.py`: `Providers.provider` (instance cache, failure TTL).
- **Design check:** a script applied design_text (a) to (g) to the `67e4d23` files. Each old text occurred exactly once. The results were compared with the files at `5432ae5` and `3af5885`.
- **Mutations:** each of Q1 to Q8 and 24 additional mutations was applied by script to its own copy of the `3af5885` tree. Each replaced text occurred exactly once, and each result compiled. The full offline suite ran on each copy, four in parallel. The copies were removed afterwards (§4.0).
- **Probes** (scratch scripts and a scratch test module in a copy of the tree, not committed):
  - **K1 to K6:** `OpenAICompatProvider(kind='openai_compatible')` against two local HTTP servers. One serves the Models API: `200` with `max_context_length`, a `401` whose reason phrase echoes the `Authorization` header, or a `302` to the second server. Root logger at DEBUG. For each case the probe recorded the requests each server received and every log record.
  - **G1 to G4:** `GET /api/chat/model?session=project` on the real app (`server.create_app`) with the default `make_provider` factory and the default `window_query`. The provider is `openai_compatible` with `api_key_env`, pointing at the local server. The probe checked the response body, every log record (caplog at DEBUG), stderr and the requests received.
  - **S1:** `openai.OpenAI(...).models.list()` with the keys of K4 and K5, to compare the SDK's error text with F-01.
  - **X1 to X4:** `context.build` at both commits for summarised merged messages and decision prefixes, the observable effect of M1, and the tier 1 label for kind `anthropic`.
- **Scope limits:**
  - No live endpoint was reached (oMLX, Mistral). The planner's facts of 2026-12-16 (report-7d400678-model-connections-review §3.3, §3.5) were taken as given.
  - Pre-existing behaviour is recorded under observations only (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

Requirement ids follow change-0ba10345 `rational.requirements`. The prompt numbers documentation FR-05 and the designs FR-06 (O-08).

| FR | Requirement (abridged) | Evidence at `3af5885` | Result |
|---|---|---|---|
| FR-01 | `resolve_context_window`: tier 1 live value when a positive int (bool excluded); tier 2 per-model entry; tier 3 global when not null; tier 4 `DEFAULT_CONTEXT_WINDOW = 32768` in `providers.py` with a WARNING naming the tiers tried; INFO names the tier and, for tier 1, `oMLX admin query` or `provider Models API`; legacy `omlx.base_url` query is tier 1; `model_context_length` never used | Code as specified, including the optional `kind` keyword and the derivation from `live_query.__self__.kind`. The legacy path sets `kind = 'omlx'`. E1 (13 cases), E2; Q1, Q2, Q8, E1, E3 killed. `model_context_length` appears in no code path. X4: kind `anthropic` is labelled `provider Models API` (O-03) | Met |
| FR-02 | `live_context_window` for `openai_compatible`: `GET <base_url>/models/<quote(model, safe='')>`, `Accept`, bearer only for a non-empty key, 10 s, positive int else `None`; never raises; failures at WARNING through `redact()`; kind `omlx` unchanged | `query_models_api_context_window` as specified (K1: URL, value; E3: quoting, headers, timeout). The failure text has the key replaced and then `redact()` applied. Kind `omlx` still calls `query_omlx_context_window` (E4). Q3, Q4, R3, R5 killed | Met in letter; key exposure in F-01, F-02 |
| FR-03 | GUI order live, per-model, global (positive int), `DEFAULT_WINDOW` = the shared constant; sources `oMLX`, `provider`, `ai/config.yaml`, `default`; `window_query(model, provider_name)` through `Providers.provider` and `live_context_window`, any exception `None`; `window` and `model_info` in a worker thread; helpers `lambda m, u:` keep working; 60 s cache kept | `context_window_source` and `_live_window` as specified. `window()` and `model_info()` use `asyncio.to_thread`. The 60 s cache code is unchanged. E5, E6; G1 (`262144`, `provider`); Q5, C6, C7, S1, S2 killed. No test covers the cache or the worker-thread calls: C1 to C5 and C8 survive (F-05) | Met; tests incomplete (F-05) |
| FR-04 | `build` merges adjacent user messages after the decision prefixes and `_paired`, joined by a blank line; merged message counts as one for `last_user`; its summary line is its first event's; a tool, assistant or system message prevents the merge; session file unchanged; estimate on the merged request | `_merged` applied to `_paired(...)` before `last_user` and the reduction loop. The merged entry keeps its first event. E7 (three tests); Q6, Q7, M2, M4, M5 killed. X2: a decision prefix on the second message is kept inside the merged content. M1 and M3 survive (F-05). X1: the second message's summary line is lost (F-03) | Met as specified; see F-03 |
| FR-05 (designs) | design_text (a) to (g) exactly, first commit `docs(dev): design-14e05e35 v1.35 and design-7d400678 v1.14 (provider context window)` | `5432ae5` is the first commit, with that message, and changes only the two designs. The scripted application of (a) to (g) to `67e4d23` equals both files at `5432ae5` and at `3af5885` | Met |
| FR-06 (documentation) | The seven listed documents state the FR-01 order where they state the current order; oMLX's value is `settings.max_context_window` set in oMLX; the Mistral profile states the live `max_context_length`; one Version History row each; no other text | Six documents gain a row (README v2.16, operations guide v1.37, getting started v1.16, orchestration v1.9, Mistral profile v1.6, MLX profile v1.7). `config.template.yaml` has no Version History (report §5.0). The changed sentences state the new order. `config.template.yaml` lines 129 and 130 still say the per-model entries override the live value (F-04) | Met apart from F-04 |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| E1 to E7 pass | All pass at `3af5885` (§5.1) | Met |
| E8: no failure beyond the baseline | 1307 → 1341 passed, 4 skipped at both, the same skips | Met |
| Q1 to Q8 each fail their test | §4.0: each killed, with the report's failing sets | Met |
| Existing assertions changed only as permitted | §5.2 | Met |
| Both checkers 0 errors on `dev/` | §5.1 | Met |
| No key in any log, error text or response | Response bodies: no key (G1 to G4). Log: no key for well-formed keys (K1, G1) and for an HTTP error that echoes the header (K2, G2). A key ending in CR or LF is logged in repr form (K4, K5, G3, G4; F-01). A redirect sends the key to another host (K3; F-02) | Not met (F-01); F-02 |
| No new route; no key to the browser (NFR-02) | `server.py` is not in the diff. G1 to G4: the `/api/chat/model` body holds no key | Met |
| NFR-05: session file append-only; FR-04 changes the request only | `_merged` builds new dicts. E7 compares the events before and after `build`. No store call was added | Met |
| Docstrings and comments name change-0ba10345 and the FR | The module docstrings of `providers.py`, `orchestrator.py`, `context.py` and `runner.py` name change-0ba10345. Each new or changed function and constant names the change and its FR | Met |
| Report in the README layout with sections 1.0 to 7.0 and every changed assertion | Present. §7.0 lists the branch, the starting commit and every hash but its own (O-01). One line range is wide by one line (O-11) | Met |
| Commits pushed to the session branch, not merged by the session | `claude/adoring-mendel-nr2kx4` is on `origin` at `3af5885`. `main` reached `3af5885` by fast-forward | Met |
| Diff limited to `deliverable.files` and the prompt move | §5.3 | Met |

### 3.3 Key Exposure

`query_models_api_context_window` is the only new code that handles a key. The GUI's `_live_window` swallows every exception and returns `None`, so no exception text reaches a response.

| Probe | Case | Value | Log | Wire |
|---|---|---|---|---|
| K1 | Well-formed key, `200` | 4096 | No key | Bearer to the configured host only |
| K2 | `401` whose reason phrase echoes `Bearer <key>` | `None` | `API-KEY-REDACTED`; no key | — |
| K3 | `302` to a second host | 4096 (from the second host) | No key | **Bearer sent to the second host** (F-02) |
| K4 | Key ending in `\r` | `None`; no request sent | **`Invalid header value b'Bearer <key>\r'`** (F-01) | — |
| K5 | Key ending in `\n` | `None`; no request sent | **`Invalid header value b'Bearer <key>\n'`** (F-01) | — |
| K6 | Key with an inner `\n` followed by text | `None` | No key (`http.client` accepts a folded line here; the server rejects the request) | — |
| G1 | GUI, well-formed key | `262144`, `provider` | No key | Bearer; two requests per GET (O-04) |
| G2 | GUI, `401` echoing the header | `16384`, `ai/config.yaml` | No key | — |
| G3 | GUI, key ending in `\r` | `16384`, `ai/config.yaml`; status 200 | **Key in two WARNING records** | — |
| G4 | GUI, key ending in `\n` | The same | **Key in two WARNING records** | — |
| S1 | OpenAI SDK `models.list()` with the K4 and K5 keys | `APIConnectionError` | `str(e)` is `Connection error.` without the key (the key is in the chained cause only) | — |

- **Engine:** `main_async` runs `await_ready` (`models.list()` through the SDK) before `resolve_context_window`. A key ending in CR or LF fails readiness first (S1), so in the engine the window query is not reached with such a key. This is inferred from the code order; no engine run was made.
- **GUI:** no module under `ai/webui/src/` configures a handler for the `engine` logger. A WARNING record therefore goes to Python's last-resort handler, which writes to the GUI process's stderr. This is inferred from the code; the probes captured the records through pytest's caplog.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `3af5885` tree. The full offline suite ran on each. The suite has 1341 tests.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| Q1 | Configuration (global, then per-model) before the live value in `resolve_context_window` | 9 failed | `test_context_window_per_role`, D1, D3, E1 (four cases), `test_e1_legacy_query_is_tier_1`, E2 | same (9) |
| Q2 | Global before per-model | 3 failed | D3, E1 `[None-40960-8192-40960]`, E2 | same (3) |
| Q3 | Bearer header also with an empty key | 1 failed | `test_e3_no_bearer_without_key` | same (1) |
| Q4 | `max_context_length` returned without the positive-int check | 3 failed | E3 cases `0`, `"262144"`, `true` | same (3) |
| Q5 | GUI live value used only for kind `omlx` | 3 failed | `test_t7_window_sources`, E5 `[openai_compatible-provider]`, E6 provider | same (3) |
| Q6 | `_merged` removed from `build` | 4 failed | E7 (two tests), `test_t7_build_after_delete_in_tool_round`, `test_t5_decision_lines` | same (4) |
| Q7 | A user message also merged into a preceding tool message | 4 failed | `test_e7_tool_message_prevents_merge`, `test_t7_tool_results_replaced_with_their_call`, `test_6f872f37_t5_*`, `test_6f872f37_t6_*` | same (4) |
| Q8 | Tier 4 returns `None` | 9 failed | `test_context_window_per_role`, both D4, E1 (three cases), `test_t4_*` (three cases) | same (9) |
| M1 | `last_user` computed on the history before the merge | 1341 passed | none | — |
| M2 | The merged entry keeps its last event | 1 failed | `test_e7_merged_message_is_last_user_and_one_summary_line` | — |
| M3 | The second merged message taken from its event (decision prefix dropped) | 1341 passed | none | — |
| M4 | Merge separator `\n` instead of a blank line | 4 failed | E7 (two tests), `test_t7_build_after_delete_in_tool_round`, `test_t5_decision_lines` | — |
| M5 | Merge applied only to the assembled output (reduction and summary on the unmerged history) | 1 failed | `test_e7_merged_message_is_last_user_and_one_summary_line` | — |
| C1 | Window cache never read | 1341 passed | none | — |
| C2 | Cache key without the provider | 1341 passed | none | — |
| C3 | Cache never expires | 1341 passed | none | — |
| C4 | `window()` calls `context_window` on the event loop thread | 1341 passed | none | — |
| C5 | `model_info()` calls `context_window_source` on the event loop thread | 1341 passed | none | — |
| C6 | `_live` without its exception guard | 1 failed | `test_e6_window_query_raising_gives_configuration_value` (500) | — |
| C7 | `window_query(provider_name, model)` (arguments swapped) | 2 failed | `test_t5_model_information`, E6 provider | — |
| C8 | Window cache never written | 1341 passed | none | — |
| R1 | Key replacement in the failure text removed | 1341 passed | none (`redact()` still replaces it) | — |
| R2 | `redact()` call removed | 1341 passed | none (the key replacement still applies) | — |
| R3 | Both removed | 2 failed | `test_e3_failures_are_redacted` (both cases) | — |
| R4 | `log.debug` of the URL also logs the headers (with the bearer) | 1341 passed | none | — |
| R5 | WARNING logs the raw exception | 2 failed | `test_e3_failures_are_redacted` (both cases) | — |
| R6 | Bearer taken from the provider's secret, not `client.api_key` | 1341 passed | none | — |
| E1 | Kind not derived from a bound `live_query` | 1 failed | E2 | — |
| E2 | Legacy path without `kind = 'omlx'` | 1341 passed | none | — |
| E3 | Tier 1 accepts any non-`None` live value | 5 failed | E1 cases `0`, `-1`, `True`, `"1000"`, `1.5` | — |
| S1 | GUI ignores `context.context_window` | 4 failed | E5 (both kinds), E6 raising, E6 without value | — |
| S2 | GUI source `oMLX` for every kind | 2 failed | E5 `[openai_compatible-provider]`, E6 provider | — |

- Q1 to Q8, the prompt's mutations, each fail their target tests, with the same counts and failing sets as report §3.0.
- The first Q6 run of this audit did not compile, because of an error in the audit's mutation text. It was corrected and rerun; the table gives the rerun. The report records the same mistake in its own first Q6 run.
- **M1 is observable (X3).** Events: user, assistant, user (4,000 characters), user, with a window of 1,000. At `3af5885` the request ends with the merged operator message (2 summarised). Under M1 all three history entries are summarised, and the request holds no operator message.
- **M3:** X2 shows that `3af5885` keeps a decision prefix inside the merged content (`one`, blank line, the decision line, blank line, `two`). `test_t5_decision_lines` cannot detect M3, because there the decision line is the second message's own text, so no prefix is added.
- **R1 and R2:** each layer covers the other. They are not a test gap. `make_provider` sets the secret to the key for keys from `api_key_env` and `api_key_keychain`, so both layers act in production.
- **R4:** the `engine_log` fixture captures INFO and above, so a DEBUG record with the key is not checked.
- **R6:** every E3 provider has the same key as client key and secret. A literal key (kind `openai_compatible` on a local `base_url`) has no secret, so under R6 it would not be sent.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `67e4d23` (baseline) | 1307 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `3af5885` (after) | 1341 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the same as the report. 1341 = 1307 + 34 new tests (E1 13 + 1, E2 1, E3 7 + 2 + 1, E4 1, E5 2, E6 3, E7 3).
- **Skips:** the same four at both commits: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).
- **Linter warnings:** the same four at both commits. Three designs lack `metadata.schema_type`, and design-eb782f83 has one anchor that is not found.

### 5.2 Changed Existing Assertions

Line numbers are at `67e4d23`.

| File:line | Test | Change | Permission | Result |
|---|---|---|---|---|
| `test_providers.py:123` | `test_live_context_window_only_for_omlx` | `is None` → stubbed Models API query, `== 8192` | Named (FR-02). Intent kept: kind dispatch | Permitted |
| `test_providers.py:296–297` | `test_context_window_per_role` | `40960` → `1000` (live first); `is None` → `32768` | Tier-order assertions | Permitted |
| `test_providers.py:311–312` | `test_d1_per_model_entry_before_live_query` | live `lambda m: 1000` → `lambda m: None`; INFO text `tier 2: config per-model entry for magistral` | Tier-order assertion. Intent kept: the entry is used and logged | Permitted |
| `test_providers.py:318` | `test_d2_live_query_without_entry` | INFO text `tier 1: live provider Models API` | As above | Permitted |
| `test_providers.py:323` | `test_d3_global_override_wins` | `8192` → `1000`; two lines added (per-model before global; global alone) | As above | Permitted |
| `test_providers.py:327, 329–331` | `test_d4_unresolved_lists_tiers_2_and_3` | `is None` → `32768`; tier names; tier 1 before tier 2 | As above | Permitted |
| `test_providers.py:335, 337` | `test_d4_unresolved_without_live_query` | `is None` → `32768`; `tier 1 (live query): not available` | As above | Permitted |
| `test_runtime_hygiene.py:145` | `test_t4_null_model_context_windows_is_empty` | `is None` → `32768` | Named | Permitted |
| `test_runtime_hygiene.py:166` | `test_t6_valid_model_context_windows_entry_passes` | `live_query=lambda m: 1000` → `live_query=None` | Named. Intent kept: the valid entry is used | Permitted |
| `test_webui_chat_services.py:245–248` | `test_t7_window_sources` | new `live` callable form; live first; live accepted for `openai_compatible`; one line added | Named | Permitted |
| `test_webui_chat_actions.py:335` | `test_t7_build_after_delete_in_tool_round` | `"q1", "q2"` → `"q1\n\nq2"` | Addition of 2026-12-16 | Permitted |
| `test_webui_documents_proposals.py:338` | `test_t5_decision_lines` | merged message; a line checks that the decision line appears once | Addition of 2026-12-16, including the once-check | Permitted |
| `test_webui_chat_settings.py:455` | `test_t5_key_source_order_and_legacy_roles` | `context_window({}, "m", "omlx", lambda: 4096)` | Addition of 2026-12-16 | Permitted |

- `git diff 67e4d23 3af5885 -- tests/` removes 23 lines. All are on the `67e4d23` side of these rows. Everything else is added.
- No `window_source` assertion of `test_webui_chat_settings.py` changed. The `svc.window_query = lambda m, u: ...` helpers are unchanged and still pass (positional arguments).
- Four test names now contradict what the tests check (O-07).

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `5432ae5` docs(dev) | `dev/design/design-14e05e35-engine-generalisation.md`, `dev/design/design-7d400678-web-gui.md` |
| `5f8b604` fix(core) | `ai/core/src/providers.py` |
| `0238bb5` fix(engine) | `ai/engine/src/orchestrator.py` |
| `e9b3a1e` fix(webui) | `ai/webui/src/chat/context.py`, `runner.py` |
| `01933f4` test(engine,webui) | `tests/engine/test_providers.py`, `test_runtime_hygiene.py`; `tests/webui/test_webui_chat_services.py` |
| `8dbdcbf` docs(dev) | `dev/reports/report-0ba10345-provider-context-window.md` (new, v1.0, stop) |
| `0e1b6b2` docs(dev) | `dev/prompt/prompt-0ba10345-provider-context-window.md` (one constraint line) |
| `d248122` fix(webui) | `ai/webui/src/chat/context.py` (compatibility argument removed) |
| `40891a5` test(engine,webui) | `tests/engine/test_providers.py`; `tests/webui/test_webui_chat_actions.py`, `test_webui_chat_services.py`, `test_webui_chat_settings.py`, `test_webui_documents_proposals.py` |
| `ef55b24` docs | the seven FR-06 documents |
| `3af5885` docs(dev) | report v1.1; prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 67e4d23 3af5885` touches 21 paths: the files in `deliverable.files`, the report and the prompt (its addition and move).
- No other design, governance file, template, checker, repository README, `dev/task.md` or other document was changed.
- The commit types follow the deliverable. The design commit is first, with the required message.
- The issue (`open`) and change (`approved`) documents were left active.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

- **F-01: A key ending in CR or LF is written to the log.**
  - **Location:** `ai/core/src/providers.py` `query_models_api_context_window`, the `except` block (`text = str(exc)`, the key replacement, `redact(text)`, `log.warning`).
  - **Defect:**
    - With a key such as `sk-…\r`, `http.client.putheader` refuses the header before any request. It raises `ValueError("Invalid header value b'Bearer sk-…\\r'")`.
    - In the text, the key appears in repr form, with `\r` as two characters. `text.replace(key, REDACTED)` and `OpenAICompatProvider.redact()` search for the raw key, which contains a real CR, so neither matches.
    - The WARNING line `live context window query failed for <model>: Invalid header value b'Bearer <key>\r'` therefore holds the key.
  - **Evidence:** K4, K5 (provider level); G3, G4 (`GET /api/chat/model` with `api_key_env`: two WARNING records with the key, status 200, no key in the body). S1: the OpenAI SDK's error text for the same keys does not contain the key.
  - **How such a key arises:** `_resolve_api_key` uses an environment value as it is. `_keychain_secret` strips trailing LF only (`rstrip("\n")`), so a Keychain item stored from CRLF text keeps a trailing CR. Model requests with such a key fail too, so the operator would notice, but only after the key is already in the log.
  - **Effect:** in the GUI, each Model tab request on a cold window cache logs the key twice. With no handler configured, the records go to the GUI process's stderr (§3.3). In the engine, readiness fails first, so the query is not reached.
  - **Criterion affected:** prompt success criterion and constraint "no key in any log line, exception text…". FR-02's wording ("text passed through redact()") is met.
  - **Remedy:** do not put an exception's text into the log when it can contain the request headers. For example:
    - log only the exception type and HTTP status for errors other than `HTTPError` and `URLError`; or
    - validate the key before building the header (no CR or LF; otherwise skip the query with a fixed message); or
    - also replace `repr(key)[1:-1]` and the key with surrounding whitespace removed.
    
    Add an E3 case with a key ending in `\r` and one ending in `\n`.
  - **Disposition (P02.11):** medium, introduced on lines the change added. Remediate in the change's remediation round.

### 6.4 Low

- **F-02: The bearer key follows redirects to another host.**
  - **Location:** `ai/core/src/providers.py` `query_models_api_context_window` (`urllib.request.urlopen` with the default opener).
  - **Defect:** `urllib.request.HTTPRedirectHandler.redirect_request` copies every request header except `Content-Length` and `Content-Type` to the redirected request. It follows `http`, `https` and `ftp` targets, so it also follows a redirect from `https` to `http`. The `Authorization: Bearer <key>` header therefore goes to whatever host a redirect names.
  - **Evidence:** K3: a `302` from the configured server to a second local server; the second server received `Bearer <key>`. By contrast, the OpenAI SDK's `httpx` client removes `Authorization` on a redirect to another origin (`_redirect_headers`), except from `http` to `https` on the same host. So the change sends the key on a path that the existing model requests do not use.
  - **Effect:** a configured endpoint (or a proxy or CDN in front of it) that redirects `/models/<id>` to another host or to plain `http` would receive the key there. This does not happen with the Mistral API as checked on 2026-12-16 (it answered directly; review report §3.5).
  - **Criterion affected:** none in letter. It weakens NFR-05 (key handling) compared with the SDK path.
  - **Remedy:** use an opener whose redirect handler refuses redirects (treat 3xx as failure), or one that drops `Authorization` when the host or scheme changes. Add a test with a stubbed redirect.
  - **Disposition (P02.11):** low, security-relevant, so treated as medium. Remediate with F-01.
- **F-03: A summarised merged operator message keeps only its first message's line.**
  - **Location:** `ai/webui/src/chat/context.py` `_merged` (the merged entry keeps `first_event`) and `build` (`summary_line(e)` for each history entry before `cut`).
  - **Defect:** once the merged entry is summarised, its later operator messages have no summary line and no message in the request. Any decision prefix they carried is gone with them.
  - **Evidence:** X1. Events: `Alpha first.`, `Beta second.` (with an accepted decision before it), a long answer, and a long last message, with a window of 1,000:
    - At `3af5885` the summary holds `user …:00: Alpha first.` and `assistant …:03: Ans.`.
    - At `67e4d23` it also holds `user …:02: Beta second.`.
  - **Effect:** in a long session, an operator message sent after a failed reply disappears from the model's view once the history is summarised. Design §8.2 says the oldest messages "are replaced by one summary line each".
  - **Criterion affected:** none in letter. The prompt specifies that "the summary line of a merged message is the line of its first event". Neither the prompt nor the design v1.14 text states that the later messages then leave the request.
  - **Remedy (for the planner):** accept and record it, or let a merged entry keep its events and give one summary line per event.
  - **Disposition (P02.11):** low; the task register or the remediation round.
- **F-04: The configuration template still says the per-model entries override the live value.**
  - **Location:** `ai/engine/config.template.yaml` lines 129 and 130 (the `model_context_windows` entries).
  - **Defect:**
    - Line 129, Devstral 8Bit: "overrides unvalidated live 393216 RoPE ceiling".
    - Line 130, Magistral 8bit: "overrides 131072 native max".
    - Under FR-01 an entry is tier 2. It applies only when the provider gives no live value, and the live oMLX value is `settings.max_context_window`, not 393,216 (the planner's facts of 2026-12-16). The block comment above, which the change rewrote, states the new order, so the template now contradicts itself.
  - **Effect:** an operator who relies on the 40,960 entry to keep Magistral below its accuracy limit gets oMLX's value instead whenever oMLX has a setting. The operations guide §6.5 now tells the operator to set 131,072 for Magistral in oMLX. That conflicts with the template's 40,960, a conflict that predates the change (the guide said 131,072 before), but the entry no longer resolves it.
  - **Criterion affected:** FR-06 ("state the FR-01 order where they state the current order").
  - **Remedy:** reword the two comments: the entries are fallbacks, and the effective window is set in oMLX. The planner should decide between 40,960 and 131,072 for Magistral and state that value in the guide and the template.
  - **Disposition (P02.11):** low; the remediation round (documentation only) or the task register.

### 6.5 Info

- **F-05: Eleven additional mutations survive.**
  - **Location:** `tests/webui/test_webui_chat_settings.py` and `test_webui_chat_services.py` (E5 to E7); `tests/engine/test_providers.py` (E2, E3).
  - **Defect:** no test detects:
    - C1, C2, C3, C8: the 60 s window cache (read, key, expiry, write). FR-03 says the cache stays, but no test covers it before or after the change.
    - C4, C5: the worker-thread calls of `window()` and `model_info()`. FR-03 requires them, and the query can block for 10 s.
    - M1: the protection of a merged last operator message from summarisation (observable, X3).
    - M3: the decision prefix of a merged second message.
    - R4: a DEBUG record with the headers; E3's log check covers INFO and above.
    - R6: the bearer's source for a literal key.
    - E2: the legacy path's `oMLX admin query` label.
  - **Evidence:** §4.0.
  - **Remedy (for the planner):**
    - a GUI test that counts `window_query` calls across two `window()` calls and two provider names, with a patched clock;
    - a loop-lag test for `GET /api/chat/model` with a slow `window_query`, like `test_t12_load_off_loop`;
    - an E7 case where the reduction would reach a merged last message;
    - an E7 case with a decision between two adjacent operator messages;
    - E3 with the log captured at DEBUG and with a literal key without a secret;
    - an E2 line for the legacy path.
  - **Disposition (P02.11):** info (surviving mutations).

**Considered and not a finding**

- **K6 (inner LF):** `http.client` accepts `\n` followed by a non-blank character as a folded header line, so no exception text is produced and nothing is logged. The server refuses the request.
- **HTTP errors that echo the header (K2, G2):** the reason phrase is replaced by `API-KEY-REDACTED`. The response body of an `HTTPError` is never read.
- **`json` and `UnicodeDecodeError` texts:** these name a position or one byte, never the document.
- **DEBUG URL line:** the URL contains the base URL and the quoted model, never the key.
- **`_live_window` and `_live`:** every exception gives `None`. No exception text reaches a response, and the route answers 200 (G3, G4; C6 killed).
- **Order of merge and prefixes:** prefixes are placed per event before `_paired` and `_merged`, so a merged message carries each part's prefix (X2).
- **Live value `0` or negative from oMLX:** `query_omlx_context_window` returns `int(ctx)` for any non-null setting. Tier 1 now refuses values that are not positive ints, in the engine and the GUI (E1, E5).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists its own commit as "(this commit)", not `3af5885`. A commit cannot contain its own hash.
- **O-02:** `main_async`'s branch `context window (<role>): unknown — budget tracking disabled` and the `context_window is None` note in `write_context_budget` are no longer reached (report §6.0).
- **O-03:** for kind `anthropic`, which has no live query, the tier 4 WARNING says `tier 1 (live provider Models API): null or failed` (X4). The prompt's label rule ("'provider Models API' otherwise") produces this. Before the change the same case said `live oMLX query`.
- **O-04:** `model_info` does not read the 60 s window cache; `context_use` then calls `window()`. On a cold cache, one `GET /api/chat/model` sends two Models API requests (G1), each bounded at 10 s in a worker thread. With a warm cache it sends one. The tab's window and the context-use window can then come from different moments. The structure predates the change; it now also applies to remote APIs.
- **O-05:** a decision line placed as a prefix is lost when its operator message is summarised, because `summary_line` uses the event's content. This holds at `67e4d23` as well (X1). Design §8.2 says decisions are never dropped; the decision events themselves stay in the session file.
- **O-06:** `ai/governance/software-engineering/governance.md` line 729 still states an older order ("config.yaml override → live oMLX query → per-model config.yaml override → unknown"). Governance files were outside the change's scope, and the text was already stale before it.
- **O-07:** four test names now contradict their content: `test_live_context_window_only_for_omlx`, `test_d1_per_model_entry_before_live_query`, `test_d3_global_override_wins` and `test_d4_unresolved_lists_tiers_2_and_3`.
- **O-08:** the change numbers the designs FR-05 and the documentation FR-06. The prompt numbers them the other way round and also names "FR-07 (designs)" in `specification.description`. The report follows the prompt.
- **O-09:** `ai/engine/config.template.yaml` has no Version History, so the one-row rule cannot apply to it (report §5.0).
- **O-10:** the constraint addition (`0e1b6b2`) was committed on the implementing branch. The repository records the decision of 2026-12-16 only in that line and in report §5.0.
- **O-11:** report §2.0 gives `test_providers.py:311-313` for D1; the changed lines are 311 and 312.
- **O-12:** this audit ran on Linux as root. The report's four environment skips also occur here.
- **O-13:** branch `claude/adoring-mendel-nr2kx4` is still on `origin` at `3af5885`. `origin/main` is `5cd7848`, which is `3af5885` plus the change-b5ecda1f triple, a review report row and `dev/task.md`.
- **O-14:** P02.10.1 excludes exploratory mutations and probes. M1 to M5, C1 to C8, R1 to R6, E1 to E3, S1, S2 and the probes were run because the audit request names them.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-0ba10345"
  title: "Verification audit — change-0ba10345 provider context window"
  date: "2026-12-16"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py, ai/engine/src/orchestrator.py, ai/webui/src/chat/context.py, ai/webui/src/chat/runner.py, tests/engine/ and tests/webui/ (E1 to E7 and the changed assertions), the seven FR-06 documents, design-14e05e35 v1.35 and design-7d400678 v1.14 (67e4d23..3af5885; change-0ba10345)"
  criteria:
    - "change-0ba10345 rational.requirements FR-01 to FR-06; prompt-0ba10345 precisions, constraints with the addition of 2026-12-16, test cases E1 to E8 and success criteria"
    - "design_text (a) to (g) applied exactly"
    - "changed existing assertions against the prompt's constraints"
    - "mutations Q1 to Q8, and M1 to M5, C1 to C8, R1 to R6, E1 to E3, S1, S2 (FR-04 merge with summarisation and prefixes, GUI window cache, key redaction), against the full offline suite"
    - "no key in any log, error text or response (probes K1 to K6, G1 to G4)"
    - "regressions: full suite at 67e4d23 and 3af5885; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the report and the prompt's addition and move"
    - "defects introduced on lines changed by 67e4d23..3af5885"
  exclusions:
    - "Live endpoints (oMLX, Mistral API); the planner's facts of 2026-12-16 taken as given"
    - "Pre-existing defects (recorded under observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium:
    - location: "ai/core/src/providers.py query_models_api_context_window (except block)"
      description: "F-01: a key ending in CR or LF makes http.client raise ValueError('Invalid header value b\\'Bearer <key>\\\\r\\'') before the request; the key appears in repr form, which neither the key replacement nor redact() matches, so the WARNING line holds the key (K4, K5; GUI G3, G4: two records per Model tab request on a cold cache); the SDK's error text for the same key does not contain it"
  low:
    - location: "ai/core/src/providers.py query_models_api_context_window (urllib default opener)"
      description: "F-02 (security-relevant, treated as medium): urllib forwards Authorization: Bearer <key> on a redirect to another host or from https to http (K3); httpx in the OpenAI SDK strips it on such redirects"
    - location: "ai/webui/src/chat/context.py _merged and build"
      description: "F-03: a summarised merged operator message keeps only its first event's summary line; the later messages and their decision prefixes leave the request (X1); at 67e4d23 each had a line; as the prompt specifies, but not stated in the prompt or design v1.14"
    - location: "ai/engine/config.template.yaml lines 129 and 130"
      description: "F-04: model_context_windows comments still say the entries override the live value (Devstral 393216 RoPE ceiling, Magistral 131072); under FR-01 they are tier 2 fallbacks; FR-06"
  info:
    - location: "tests/webui (E5 to E7), tests/engine/test_providers.py (E2, E3)"
      description: "F-05: C1 to C5 and C8 (window cache, worker-thread calls), M1 (merged last operator message protected from summarisation; observable, X3), M3 (decision prefix of a merged second message), R4 (DEBUG header logging), R6 (bearer source for a literal key) and E2 (legacy label) survive"

observations:
  - "O-01: report §7.0 gives its own commit as '(this commit)', not 3af5885"
  - "O-02: the 'unknown — budget tracking disabled' branch and the write_context_budget null note are no longer reached"
  - "O-03: kind anthropic is labelled 'live provider Models API: null or failed' in the tier 4 WARNING (prompt's label rule)"
  - "O-04: model_info bypasses the 60 s cache; a cold GET /api/chat/model sends two Models API requests"
  - "O-05: a decision prefix is lost when its operator message is summarised; pre-existing at 67e4d23"
  - "O-06: governance.md line 729 states an older context-window order; outside the change's scope"
  - "O-07: four test names contradict their content after the change"
  - "O-08: FR numbering of designs and documentation differs between the change and the prompt"
  - "O-09: config.template.yaml has no Version History"
  - "O-10: the constraint addition 0e1b6b2 was committed on the implementing branch"
  - "O-11: report §2.0 gives test_providers.py:311-313 for D1; the changed lines are 311 and 312"
  - "O-12: Linux, run as root: the report's four environment skips also skipped here"
  - "O-13: branch claude/adoring-mendel-nr2kx4 (3af5885) is on origin; origin/main is 5cd7848"
  - "O-14: additional mutations and probes run because the request names them"

metrics:
  items_audited: 17
  findings_total: 5
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 3
    info: 1

recommendations:
  - "F-01 (medium): never log exception text that can hold request headers, or validate the key (no CR or LF) before building the header; add E3 cases with keys ending in CR and LF"
  - "F-02 (low, security-relevant): refuse redirects in the Models API query, or drop Authorization when host or scheme changes; add a redirect test"
  - "F-03 (low): accept and record, or give a merged entry one summary line per event"
  - "F-04 (low): reword the template's model_context_windows comments as fallbacks; settle the Magistral window (40960 or 131072) in the guide and the template"
  - "F-05 (info): tests for the window cache, the worker-thread calls, M1, M3, DEBUG logging, a literal key and the legacy label"
  - "One remediation round (P02.11) for F-01 and F-02, optionally with F-03 to F-05; then a verification audit of that round and the operator's solax-modbus live check"

traceability:
  design_refs:
    - "design-14e05e35 v1.35 §4.1 to §4.3"
    - "design-7d400678 v1.14 §8.2"
  issue_refs:
    - "issue-0ba10345"
  related_audits:
    - { audit_ref: "audit-c797fb0f", relationship: "format model; LC3-01 and LC3-02 of its live check are the source of this change" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 67e4d23 1307 passed, 4 skipped; 3af5885 1341 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. Designs equal design_text (a) to (g) applied to 67e4d23. Q1 to Q8 killed with the report's failing sets; of 24 additional mutations 11 killed, R1 and R2 cover each other (R3 killed), 11 survive (F-05). Key probes: no key in any response; no key in the log for well-formed keys or echoed HTTP errors; a key ending in CR or LF is logged (F-01); a redirect carries the bearer to another host (F-02)."

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial verification audit of change-0ba10345"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-0ba10345:**
  - FR-01, FR-03, FR-04 and FR-05 are met. FR-06 is met apart from F-04. FR-02 is met in letter (§3.1).
  - E1 to E8 pass, and Q1 to Q8 each fail their tests. There is no failure in the suite, the changed assertions are permitted, both checkers report 0 errors, and the scope is limited to the deliverable (§3.2, §5.0).
  - The success criterion "no key in any log, error text or response" is not met for a key ending in CR or LF (F-01, medium). F-02 is a security-relevant low, which P02.11 treats as medium.
  - The change stop condition is therefore not met. change-0ba10345 has its one remediation round available.
- **Planner actions:**
  - Raise one remediation round (T06, T07, T03) for F-01 and F-02. It changes only `query_models_api_context_window` and its E3 tests.
  - Optionally add F-04 (two template comments, the Magistral value) and F-03 to the same round. Otherwise enter them in the task register as deferred lows, or accept F-03.
  - Optionally enter F-05 in the task register.
  - After the round: a verification audit of the round, then the operator's live check, then close change-0ba10345 with issue-0ba10345, the prompts, the reports and the audits. Update the `dev/task.md` row for the model connections review.
- **Operator check (solax-modbus):** report §6.0, and in addition:
  - the Model tab for `mistral-medium-3.5` shows `provider` and 262,144 (review report §3.5), and the GUI's terminal shows no `live context window query failed` line;
  - decide the Magistral window in oMLX (40,960 or 131,072; F-04) before `context.context_window` is set to null.
- **Change D (b5ecda1f):** it will write `context.model_context_windows` entries from the GUI as the fallback after the provider value. F-04's comment wording and F-01's key handling should be settled before it builds on this code.
- **Observations:** the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial verification audit of change-0ba10345 |

---

Copyright (c) 2026 William Watson. MIT License.
