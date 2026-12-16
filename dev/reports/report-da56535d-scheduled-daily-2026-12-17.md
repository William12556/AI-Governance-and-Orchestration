# Markdown Conflict Review — 2026-12-17 (report-da56535d)

Created: 2026 December 17

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Engine Orchestrator Design States the Superseded Context-Window Chain](#40-finding-1-engine-orchestrator-design-states-the-superseded-context-window-chain)
- [5.0 Finding 2: FR-AEL-005 States a Superseded Context-Window Chain](#50-finding-2-fr-ael-005-states-a-superseded-context-window-chain)
- [6.0 Finding 3: Governance States a Superseded Context-Window Chain](#60-finding-3-governance-states-a-superseded-context-window-chain)
- [7.0 Observations](#70-observations)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records statements in Markdown documents changed in the review window that conflict with other statements in the project. Only findings that can be quoted on both sides are listed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Window:** 2026-12-16 00:54 +0100 to 2026-12-17 00:54 +0100 (Europe/Berlin).
- **Commit range:** `6a9fba0..03a188d` on `main` (base: parent of `ab0bc30`, the oldest commit in the window). Fifteen commits touched Markdown files.
- **Uncommitted changes:** included. The working tree has no uncommitted Markdown changes.
- **Documents searched:** 464 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and this task's reports.
- **Checks:** assertions from added and removed lines (context-window order and tiers, default window, Magistral and Devstral windows, document identifiers, statuses and moved paths) were searched across all other documents; internal links and heading anchors in every changed document were resolved.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/engine/README.md` | Modified | `ef55b24` |
| `ai/engine/doc/guide-engine-operations.md` | Modified | `ef55b24` |
| `ai/profiles/mistral_api.md` | Modified | `ef55b24` |
| `ai/profiles/mlx_devstral_magistral_heterogeneous.md` | Modified | `ef55b24` |
| `docs/guide-getting-started.md` | Modified | `ef55b24` |
| `docs/guide-orchestration.md` | Modified | `ef55b24` |
| `dev/design/design-14e05e35-engine-generalisation.md` | Modified | `5432ae5` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `5432ae5` |
| `dev/task.md` | Modified | `ab0bc30`, `8fc5f46`, `67e4d23`, `5cd7848`, `269f8fa`, `f54fcdc`, `03a188d` |
| `dev/audit/audit-0ba10345-verification-2026-12-16.md` | Added | `3609b25` |
| `dev/audit/audit-8e6618ed-verification-2026-12-16.md` | Added | `46cfacd` |
| `dev/change/change-0ba10345-provider-context-window.md` | Added, modified | `8fc5f46`, `67e4d23` |
| `dev/change/change-8e6618ed-provider-context-window-remediation.md` | Added | `269f8fa` |
| `dev/change/change-b5ecda1f-webui-model-tab-roles.md` | Added, modified | `5cd7848`, `269f8fa` |
| `dev/issue/issue-0ba10345-provider-context-window.md` | Added | `8fc5f46` |
| `dev/issue/issue-8e6618ed-provider-context-window-remediation.md` | Added | `269f8fa` |
| `dev/issue/issue-b5ecda1f-webui-model-tab-roles.md` | Added | `5cd7848` |
| `dev/prompt/prompt-b5ecda1f-webui-model-tab-roles.md` | Added | `5cd7848` |
| `dev/prompt/closed/prompt-0ba10345-provider-context-window.md` | Added, modified, renamed from `dev/prompt/` | `8fc5f46`, `67e4d23`, `0e1b6b2`, `3af5885` |
| `dev/prompt/closed/prompt-8e6618ed-provider-context-window-remediation.md` | Added, renamed from `dev/prompt/` | `269f8fa`, `f8074d1` |
| `dev/reports/report-0ba10345-provider-context-window.md` | Added, modified | `8dbdcbf`, `3af5885` |
| `dev/reports/report-7d400678-live-check-increment-3.md` | Added | `ab0bc30` |
| `dev/reports/report-7d400678-model-connections-review.md` | Added, modified | `8fc5f46`, `5cd7848` |
| `dev/reports/report-8e6618ed-provider-context-window-remediation.md` | Added | `f8074d1` |
| `dev/audit/closed/audit-347c1afe-verification-2026-12-12.md` | Renamed from `dev/audit/` | `ab0bc30` |
| `dev/audit/closed/audit-81d5b289-verification-2026-12-11.md` | Renamed from `dev/audit/` | `ab0bc30` |
| `dev/audit/closed/audit-94f50b11-verification-2026-12-12.md` | Renamed from `dev/audit/` | `ab0bc30` |
| `dev/audit/closed/audit-9796bd57-verification-2026-12-12.md` | Renamed from `dev/audit/` | `ab0bc30` |
| `dev/audit/closed/audit-c797fb0f-verification-2026-12-13.md` | Renamed from `dev/audit/` | `ab0bc30` |
| `dev/change/closed/change-347c1afe-webui-interaction-remediation.md` | Renamed from `dev/change/`, modified | `ab0bc30` |
| `dev/change/closed/change-81d5b289-webui-approval-workflow-gaps.md` | Renamed from `dev/change/`, modified | `ab0bc30` |
| `dev/change/closed/change-94f50b11-webui-interaction-reliability.md` | Renamed from `dev/change/`, modified | `ab0bc30` |
| `dev/change/closed/change-9796bd57-webui-layout-display.md` | Renamed from `dev/change/`, modified | `ab0bc30` |
| `dev/change/closed/change-c797fb0f-webui-layout-display-remediation.md` | Renamed from `dev/change/`, modified | `ab0bc30` |
| `dev/issue/closed/issue-347c1afe-webui-interaction-remediation.md` | Renamed from `dev/issue/`, modified | `ab0bc30` |
| `dev/issue/closed/issue-81d5b289-webui-approval-workflow-gaps.md` | Renamed from `dev/issue/`, modified | `ab0bc30` |
| `dev/issue/closed/issue-94f50b11-webui-interaction-reliability.md` | Renamed from `dev/issue/`, modified | `ab0bc30` |
| `dev/issue/closed/issue-9796bd57-webui-layout-display.md` | Renamed from `dev/issue/`, modified | `ab0bc30` |
| `dev/issue/closed/issue-c797fb0f-webui-layout-display-remediation.md` | Renamed from `dev/issue/`, modified | `ab0bc30` |
| `dev/reports/closed/report-347c1afe-webui-interaction-remediation.md` | Renamed from `dev/reports/` | `ab0bc30` |
| `dev/reports/closed/report-81d5b289-webui-approval-workflow-gaps.md` | Renamed from `dev/reports/` | `ab0bc30` |
| `dev/reports/closed/report-94f50b11-webui-interaction-reliability.md` | Renamed from `dev/reports/` | `ab0bc30` |
| `dev/reports/closed/report-9796bd57-webui-layout-display.md` | Renamed from `dev/reports/` | `ab0bc30` |
| `dev/reports/closed/report-c797fb0f-webui-layout-display-remediation.md` | Renamed from `dev/reports/` | `ab0bc30` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Engine Orchestrator Design States the Superseded Context-Window Chain

**Changed documents (change-0ba10345):**

- `dev/design/design-14e05e35-engine-generalisation.md:165`: "tier 1 the provider's live value (`omlx`: `settings.max_context_window` of the oMLX admin API, set by the operator in oMLX; […]); tier 2 the per-model entry `context.model_context_windows`; tier 3 the global `context.context_window`; tier 4 the conservative default of 32,768 tokens (operator decision 2026-12-16), so budget tracking is always on."
- `ai/engine/README.md:142`: "`orchestrator.py` is the sole context-window resolver: the provider's live value […], else the per-model `context.model_context_windows` entry, else `context.context_window`, else 32,768 tokens (change-0ba10345)."

**Conflicting document:**

- `dev/design/design-ael-orchestrator.md:409`: "| 1 | `config.context.context_window` | Non-null explicit global override |"
- `dev/design/design-ael-orchestrator.md:411`: "| 3 | Live oMLX admin API query (`settings.max_context_window`) | Provider of kind `omlx` with a base URL; […] |"
- `dev/design/design-ael-orchestrator.md:412`: "| 4 | Unresolved | Returns `None`; budget tracking disabled, `context-budget.md` states the window could not be determined |"
- The same order appears at `dev/design/design-ael-orchestrator.md:89` ("`CTXR -->|tier 3 query| OMLXADMIN`"), `:185` ("`context.context_window` […] Tier 1 explicit override (§7.0)") and `:202` ("`_query_omlx_context_window()` — tier 3 live query against the oMLX admin API").

**Classification:** Confirmed. The two designs assign opposite tiers to the global value and the live query, and disagree on whether resolution can end unresolved with budget tracking disabled.

**Severity:** Medium. `design-ael-orchestrator.md` is the component design of `orchestrator.py`, which holds `resolve_context_window`. A reader or agent following its §7.0 expects a set `context.context_window` to override the provider and expects `None` when nothing resolves; the code now does neither.

**Suggested resolution:** change `dev/design/design-ael-orchestrator.md` §3.0 diagram label, §4.0 table rows, §5.1 and §7.0 to the change-0ba10345 order (live value, per-model entry, global value, 32,768), with a Version History entry. `design-14e05e35` and the README stay as they are.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: FR-AEL-005 States a Superseded Context-Window Chain

**Changed documents:** as in §4.0 (`dev/design/design-14e05e35-engine-generalisation.md:165`; `ai/engine/README.md:142`).

**Conflicting document:**

- `dev/requirements/requirements-1c1f4ef6-ael.md:79`: "the context window is resolved via a tiered chain: config.yaml explicit override → live oMLX query (settings.max_context_window) → config.yaml per-model override → unresolved (warn)."

**Classification:** Confirmed. The requirement places the global value first and ends unresolved; the current design places the live value first and ends with 32,768. The requirement was already out of step with the order of change-86c958dd before this window; change-0ba10345 widens the difference.

**Severity:** Medium. FR-AEL-005 is the normative requirement that `design-ael-orchestrator.md` §7.0 cites. An audit that verifies the engine against FR-AEL-005 would report the current behaviour as non-conforming.

**Suggested resolution:** amend FR-AEL-005 in `dev/requirements/requirements-1c1f4ef6-ael.md` to the change-0ba10345 order, through a change record if the project requires one for requirement amendments.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding 3: Governance States a Superseded Context-Window Chain

**Changed documents:** as in §4.0 (`dev/design/design-14e05e35-engine-generalisation.md:165`; `ai/engine/README.md:142`).

**Conflicting document:**

- `ai/governance/software-engineering/governance.md:729`: "`ai/engine/src/orchestrator.py` resolves context-window size at startup (config.yaml override → live oMLX query → per-model config.yaml override → unknown) and writes context-budget.md to the state directory automatically"

**Classification:** Confirmed.

**Severity:** Medium. Governance is the text agents follow. It states that the configured value overrides the provider and that the result can be unknown; both are false since change-0ba10345.

**Status of record:** already recorded as audit-0ba10345 O-06 and listed as deferred in `dev/task.md:43` ("O-06 governance.md line 729 states an older context-window order"). Listed here because it remains unresolved and belongs with Findings 1 and 2.

**Suggested resolution:** correct `ai/governance/software-engineering/governance.md` line 729 in the next governance version, and propagate it.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

- `dev/smoke/` holds copies of the engine README, the operations guide, governance and the profiles with older context-window wording. They are treated as a fixture snapshot, not as current guidance, and are not reported.
- All internal links and heading anchors in the changed documents resolve. No document refers to the twenty documents moved to `closed/` by their former paths.
- The Magistral window of 131,072 is stated consistently in the template comments, the operations guide §6.5, `ai/profiles/mlx_devstral_magistral_heterogeneous.md` and `docs/setup-apple-silicon-mlx-magistral.md`. The value of 40,960 in `report-14e05e35-live-verification` is a dated record.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

1. Correct the context-window order in `dev/design/design-ael-orchestrator.md` (Finding 1) and FR-AEL-005 in `dev/requirements/requirements-1c1f4ef6-ael.md` (Finding 2) in one documentation change, since the design cites the requirement.
2. Take up audit-0ba10345 O-06 (Finding 3) with the next governance version.
3. Add both documents of Findings 1 and 2 to the deferred item in `dev/task.md:43`, so the three corrections are tracked together.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: three Confirmed findings on the context-window order |

---

Copyright (c) 2026 William Watson. MIT License.
