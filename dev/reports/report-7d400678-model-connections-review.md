# Web GUI Model Connections Review

Created: 2026 December 16

**Work item:** `7d400678` (web GUI)
**Trigger:** live check finding LC3-06 (`report-7d400678-live-check-increment-3` §5.0); operator decision 2026-12-16
**Scope:** how the web GUI and the engine connect to, select and size models; input to change E (`change-0ba10345`) and the M6 design (change D)

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Findings](#30-findings)
- [4.0 Options](#40-options)
- [5.0 Operator Decisions](#50-operator-decisions)
- [6.0 Follow-up](#60-follow-up)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Summary

The GUI sets models in three places with different lifetimes, shows provider failures only after long waits, and takes a model's context window from configuration before the provider. The 32,768-token window of the live check (LC3-02) has a confirmed cause: oMLX returns no `settings.max_context_window` for a model without its own oMLX settings, and the query does not read the `model_context_length` that oMLX also returns. The operator chose a small correction first (change E) and then the M6 design (change D), with providers authoritative for the context window.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Code read at main after the closure of increment 3: `ai/webui/src/chat/binding.py`, `omlx_admin.py`, `context.py`, `runner.py`, `ai/webui/src/server.py`, `ai/core/src/providers.py`, `ai/engine/src/orchestrator.py` (`resolve_context_window`, `_completion_with_retry`).
- oMLX admin API queried on the operator's machine on 2026-12-16 (without and with a key, and per model).
- Mistral Models API documentation checked for the context field [1].
- Evidence and inference are marked in each finding.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Findings

### 3.1 R1: Three Model Settings (evidence: code)

| Setting | Where | Lifetime | GUI |
|---|---|---|---|
| Engine roles | `roles:` in `ai/config.yaml` | Until edited | Read only (`binding.engine_roles`); shown as a role label |
| Planner default | `webui.planner` (else legacy `omlx.default_model`) | Until edited | Read only |
| Session model | `ai/chat/sessions/index.json`, per session | Copied from the planner default when the session is created; changed by the chat picker | Read and write |

The Model tab shows and manages the model selected in the chat picker (`ChatService.model_info`), so the roles cannot be managed there. This is the basis of M6 and L-15.

### 3.2 R2: Late Failure Reports (evidence: code)

- Every model request is bounded at 300 s (`DEFAULT_REQUEST_TIMEOUT_SECONDS`); the SDK's own retries are off.
- The engine retries a failed call up to 3 times, so an unreachable provider can take about 15 minutes before BLOCKED.
- The chat makes one streamed request; the operator sees an error only when it ends.
- The model list waits up to 10 s per provider and caches its result and a failed provider construction for 60 s.
- No provider state (reachable, last error, latency) is shown before a provider is used.

### 3.3 R3: Context Window of 32,768 (evidence: oMLX answers of 2026-12-16)

- The admin endpoint answers without a key (HTTP 200), so a missing `Authorization` header is not the cause.
- `mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-6Bit`: `settings.max_context_window` is `null`; `model_context_length` is 393,216.
- `mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit`: `settings.max_context_window` is 262,144 (set in oMLX); `model_context_length` is 393,216.
- `providers.query_omlx_context_window` reads only `settings.max_context_window`, so a model without oMLX settings resolves to the configuration or the default (32,768 in the GUI).
- The same admin URL is built in two places (`providers.query_omlx_context_window`, `omlx_admin.admin_root`).

### 3.4 R4: Model Differences (evidence: live check)

- Requests are sent as built. oMLX chat templates refuse two operator messages in a row (LC3-01), which a session holds after failed replies.
- Tool-call behaviour differs between models: Magistral returned an empty assessment; Devstral called a tool the worker phase does not offer.

### 3.5 R5: Engine Window in solax-modbus (evidence: configuration and oMLX)

- `context.context_window: 262144` is set for all models (tier 1) and overrides every other source.
- For the current roles (Devstral 8Bit) oMLX also limits the window to 262,144, so the values agree today.
- A configured value can disagree with the provider after any model change. Operator view: the providers should be authoritative.
- The Mistral Models API returns `max_context_length` for each model (`GET /v1/models/{model_id}`) [1]; the engine reads no live value for kind `openai_compatible` (design-14e05e35 §4.2).
- Operator check 2026-12-16: `GET /v1/models/mistral-medium-3.5` returned `max_context_length: 262144`, the model card's 256k, not the schema default of 32,768.

### 3.6 R6: Load and Unload (evidence: code)

- oMLX only, for the model selected in the chat picker. Unloading a model that a running engine uses by its role binding is refused (409). This rule is sound and should be kept in M6.

### 3.7 R7: Testing a Provider Failure

- No supported method. The safe method is a non-existent `api_key_keychain` name in the project's `ai/config.yaml`; locking the Keychain disturbs other applications (live check 2026-12-15/16).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Options

| Option | Content | For | Against |
|---|---|---|---|
| A | Change E: context window from the provider (R3, R5) and consecutive operator messages merged in the request (LC3-01) | Small; removes two live-check findings; independent of M6 | R1 and R2 unchanged |
| B | Change D (M6): Model tab with Planner, Worker and Reviewer sections, each with a picker and load state; provider state line (R2, R6); R-06 | Resolves R1, L-15, R-06 | Larger; writes `ai/config.yaml` |
| C | A provider switch in `ai/config.yaml` for tests (R7) | Simple failure tests | Beyond the need; the state line of B suffices |

Recommendation: A, then B; C not taken.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Operator Decisions

Operator decisions of 2026-12-16:

1. Options A, then B.
2. The providers are authoritative for the context window: the live value is used first; configuration is the fallback.
3. M6: the GUI may write the engine roles to `ai/config.yaml`; the planner model stays free per session; a role cannot be changed while an engine run is in progress.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Follow-up

| Item | Where |
|---|---|
| Change E (option A) | `dev/issue/issue-0ba10345-*`, `dev/change/change-0ba10345-*`, `dev/prompt/prompt-0ba10345-*` |
| Change D (M6, option B) with R2 and R6 | design-7d400678 amendment, after change E |
| R-01 to R-06 scoping | after the M6 design; R-06 goes into M6 |
| solax-modbus `context.context_window: 262144` | operator: set to `null` after change E, so the provider value applies |

[Return to Table of Contents](#table-of-contents)

---

## References

[1] MISTRAL AI, 2026. *Models API: list and retrieve models (max_context_length)* [online]. Available at: https://docs.mistral.ai/api/endpoint/models [Accessed 16 December 2026].

Internal documents:

- `dev/reports/report-7d400678-live-check-increment-3.md`
- `dev/design/design-7d400678-web-gui.md` v1.13
- `dev/design/design-14e05e35-engine-generalisation.md` v1.34

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial review: findings R1 to R7, options, operator decisions of 2026-12-16 |
| 1.1 | 2026-12-16 | §3.5: Mistral live value checked (262,144 for mistral-medium-3.5) |

---

Copyright (c) 2026 William Watson. MIT License.
