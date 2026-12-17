# Live Check Report: Provider Context Window and Model Tab (Changes E and D)

Created: 2026 December 17

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Scope and Setup](#20-scope-and-setup)
- [3.0 Results by Step](#30-results-by-step)
- [4.0 Findings](#40-findings)
- [5.0 Observations and Operator Requests](#50-observations-and-operator-requests)
- [6.0 State After the Check](#60-state-after-the-check)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Summary

The operator live check of change E, its remediation round and change D ran on 2026-12-17 in Safari on the Mac Mini, in solax-modbus. The planner gave each step, checked `ai/config.yaml` and the logs on the file system, and read the GUI and the Terminal with read-only computer use.

- **Changes under test:**
  - change E: change-0ba10345 (context window from the provider first; consecutive operator messages merged);
  - remediation round: change-8e6618ed (key handling, redirects, message summaries);
  - change D: change-b5ecda1f (Model tab with Planner, Worker and Reviewer; configuration writer).
- **Result:** every step passed, with the variations stated in Section 3.0.
  - L1 to L3 could not be run as written, because a failing Mistral key makes the GUI list no Mistral model, so no message can be sent to it. FR-04 was confirmed instead in an existing session with five consecutive operator messages.
- **Findings:** 2, both for the task register (Section 4.0). LC4-02 (medium) is proposed as a separate small change.
- **Observations and requests:** 3 observations; operator request R-07 (delete a chat session) added to `dev/task.md` (Section 5.0).
- **Closure:** the three changes and their issues are closed with this report (Section 6.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope and Setup

### 2.1 Checklist

The checklist was the Claude Doc "AI-G&O live check: provider context window and Model tab", steps P1 to P6, E1 to E4, M1 to M4, L1 to L4, D1 to D5, S1 to S5 and R1 to R3.

### 2.2 Environment

| Item | solax-modbus |
|---|---|
| Framework | Propagated from AI-G&O `main` (governance software-engineering 12.17, unchanged); 14 framework files changed and `ai/webui/src/services/config_writer.py` added |
| `context.context_window` | Set to `null` (P4); the `model_context_windows` entries are the fallback |
| Planner | `mistral/mistral-medium-3.5` (`webui.planner`) |
| Worker and reviewer | oMLX `mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit` |
| oMLX | Devstral 8-bit loaded, `max_context_window` 262144; Devstral 6-bit without an entry in solax-modbus |
| Browser | Safari |

### 2.3 Method

- File edits to `ai/config.yaml` were made by the planner with the GUI stopped (P4, L1, L4). The operator ran commands and used the GUI.
- To make a provider fail, the Keychain was not locked (report-7d400678-live-check-increment-3 §3.4).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Results by Step

### 3.1 Preparation

| Step | Result |
|---|---|
| P1 | Pass. Framework `main` clean and up to date |
| P2 | Pass. solax-modbus clean at `bfc4b56` |
| P3 | Pass. The preview listed 15 framework files and no relocations; governance 12.17 unchanged |
| P4 | Pass. Only the `context_window` line changed |
| P5 | Pass. Devstral 8-bit loaded, `max_context_window` 262144 |
| P6 | Pass. GUI at `127.0.0.1:8731` |

### 3.2 Engine Run (E, D)

| Step | Result |
|---|---|
| E1 | Pass. Short worker run started; it wrote no files |
| E2 | Pass. `ai/state/engine_20261217-073437.LOG` has two lines `context window: 262144 (tier 1: live oMLX admin query)` and no failure line |
| E3 | Pass. The note "An engine run is in progress; roles cannot be changed." was shown and the role Save buttons were disabled |
| E4 | Pass after the drawer was reopened: the Model tab stayed in the running state after the reset until it was reopened (finding LC4-01) |

### 3.3 Model Tab Windows and Consecutive Messages (E)

| Step | Result |
|---|---|
| M1 | Pass. `mistral-medium-3.5`: `262,144 tokens (provider)`; key source Keychain service `ai-go-mistral`; provider reachable |
| M2 | Pass. Devstral 8-bit: `262,144 tokens (oMLX)` |
| M3 | Pass. Devstral 6-bit: `32,768 tokens (default)`; engine roles none; unloaded |
| M4 | Pass. The GUI's terminal shows no `live context window query` line |
| L1 | Not as written. With a wrong key name (and in a second attempt a wrong key through `api_key_env`) the GUI reports Mistral as "AuthenticationError 401 … no models listed", so no Mistral message can be sent. Both edits were reverted |
| L2, L3 | First attempt in the existing Project session failed with 400 "roles must alternate" (finding LC4-02). After the tool-call reply group was deleted, the five consecutive operator messages were merged and Devstral 8-bit replied with tool calls (proposal `p-5d7a7751`, later superseded). FR-04 passes |
| L4 | Pass. Mistral key restored; M1 shows the provider reachable |

### 3.4 Configuration Writes (D)

| Step | Result |
|---|---|
| D1 | Pass. Reviewer to 6-bit and back to 8-bit: only the `reviewer:` line changed; afterwards it differs from the committed line only by the quoted `"omlx"` |
| D2 | Pass. 65536 saved: `65,536 tokens (ai/config.yaml)` and one added entry under `model_context_windows`. Clear removed the entry and the window returned to `32,768 tokens (default)` |
| D3 | Pass, with 6-bit instead of 8-bit, because `webui.planner` was already 8-bit (observation O-LC4-1). Only the `planner:` line changed; the button turned disabled; a new session started on 6-bit |
| D4 | Pass. `planner: { provider: "mistral", model: "mistral-medium-3.5" }` |
| D5 | Pass. One `roles:`, one `context:` and one `webui:` block |

### 3.5 Sections, Provider Line, Picker and Load (D)

| Step | Result |
|---|---|
| S1 | Pass. The Planner section followed the chat picker (6-bit, mistral); Worker and Reviewer stayed on 8-bit |
| S2 | Pass. The picker shows full model names; 6-bit, 8-bit and BF16 can be told apart |
| S3 | Pass. oMLX quit: `Provider omlx: APIConnectionError: Connection error., checked 09:23:47` and `oMLX: not reachable: URLError [Errno 61] Connection refused`; window `262,144 tokens (ai/config.yaml)` (tier 2); load state unknown. The terminal shows two `oMLX admin query failed … Connection refused` lines and no secret |
| S4 | Pass. oMLX restarted: `reachable, checked 09:24:44`, `262,144 tokens (oMLX)`, loaded |
| S5 | Pass. Unload: unloaded, window still from oMLX. Load: loaded |

### 3.6 Restore

| Step | Result |
|---|---|
| R1 | Pass. `git diff ai/config.yaml` shows the P4 line and the quoted providers of D1 and D4 only. Comment lines 56 to 58 still describe the old order of the window sources (left unchanged) |
| R2 | Commit command given to the operator |
| R3 | This report |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Findings

Neither finding is caused by a defect in the code under test against its requirements. Both go to `dev/task.md`.

| ID | Severity | Finding |
|---|---|---|
| LC4-01 | Low | The Model tab does not re-render when the engine state changes. After E4 it still showed the running state until the drawer was reopened. The design re-renders an open Model tab on a state event of area `config` only. |
| LC4-02 | Medium | A reply that fails after a tool round leaves a tool result followed directly by an operator message in the request. The oMLX chat template refuses this with 400 "roles must alternate". FR-04 of change-0ba10345 merges adjacent user messages only. Remedy: insert a placeholder assistant message after a dangling tool result, or drop the unanswered tool round from the request. Proposed as a separate small change. |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations and Operator Requests

| ID | Observation |
|---|---|
| O-LC4-1 | At D2, `webui.planner` was already set to 8-bit. The only code path that writes it is "Use as default for new sessions"; the operator recalls clicking only Save. A misclick is the likely cause (moderate confidence). The GUI keeps no record of which action wrote `ai/config.yaml`. |
| O-LC4-2 | The Load button stays enabled while oMLX is not reachable. |
| O-LC4-3 | The GUI cannot delete, rename or archive a chat session; only single messages can be deleted. Recorded as operator request R-07 in `dev/task.md` (operator: important). |

The method of L1 (a wrong key) cannot produce failed messages, because the GUI then lists no model for the provider. A future check of FR-04 needs a provider that lists models but fails on the chat request.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 State After the Check

- **Closed in AI-G&O** (issue status `closed`, change status `verified`, documents moved to `closed/`):
  - change-0ba10345 and its remediation change-8e6618ed;
  - change-b5ecda1f.

  Their reports and audits are moved to `closed/` as well. The prompts were already closed.
- **Deferred items:** remain in `dev/task.md`. These are audit-b5ecda1f F-01 to F-03 and O-01, audit-8e6618ed O-01, and audit-0ba10345 F-05 window-cache tests, O-04 and O-06.
- **solax-modbus:** the propagated framework, `context_window: null` and the quoted providers are committed by the operator (R2). Proposal `p-5d7a7751` is superseded; the session "New session 2026-12-17 09:17" remains (R-07).

[Return to Table of Contents](#table-of-contents)

---

## References

No external sources were used.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
