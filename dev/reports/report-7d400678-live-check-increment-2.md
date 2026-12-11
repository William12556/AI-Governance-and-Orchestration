# Live Check Report: Web GUI Increment 2 (2b2a, 2b2b, 2c1, 2c2, 2d)

Created: 2026 December 11

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Scope and Setup](#20-scope-and-setup)
- [3.0 Results by Step](#30-results-by-step)
- [4.0 Engine Runs](#40-engine-runs)
- [5.0 Findings](#50-findings)
- [6.0 Environment Changes and State After the Check](#60-environment-changes-and-state-after-the-check)
- [7.0 Operator Decisions](#70-operator-decisions)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Summary

The operator live check of web GUI increment 2 ran on 2026-12-09 and 2026-12-10, in Safari on the Mac Mini, with the planner guiding each step and observing the screen read-only through computer use.

- **Changes under test:** change-b6ea5352 (2b2a settings drawer), change-fba779c0 (2b2b message actions), change-22173e83 (2c1 document proposals), change-b93e1a9b with remediation change-866fc4ca (2c2 Documents and proposals), change-6e97d1c0 (2d approvals).
- **Projects:** GTach for Safari checks 1 to 5 and checklist steps 3 to 16; solax-modbus for steps 6 and 17 to 19, because GTach is a release candidate in vehicle testing and was not to receive code changes.
- **Result:** every checklist step passed or was recorded with its limitation. No step failed outright; step 16 needed a workaround (finding M1).
- **Findings:** 6 medium, 15 low, 3 operator requests and 5 observations (Section 5.0).
- **Operator decision (2026-12-10):** close the six changes as planned and record all findings in `dev/task.md` (option A, Section 7.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope and Setup

### 2.1 Checklist

The checklist was the Claude Doc "AI-G&O web GUI live check (steps 3-20)", preceded by Safari checks 1 to 5. Step 14 (layout) was covered by Safari checks 1, 2 and 4.

### 2.2 Environments

| Item | GTach (2026-12-09 to 2026-12-10) | solax-modbus (2026-12-10) |
|---|---|---|
| Framework | Propagated for the check from AI-G&O (governance 12.17; uncommitted, rolled back afterwards) | Propagated from AI-G&O `1c1f669` (governance 12.14 → 12.17) |
| Planner | oMLX Magistral-Small-2509-MLX-8bit, then `mistral/mistral-medium-3.5` from step 10 | `mistral/mistral-medium-3.5` (`webui.planner`) |
| Worker | — (no engine run) | `mistral/mistral-medium-3.5`; temporarily oMLX Devstral-Small-2-24B-8bit for step 6 B |
| Reviewer | — | `mistral/mistral-medium-3.5` |
| Context window | `mistral-medium-3.5: 262144` added for the check | `context_window: 262144` (global) and per-model entry |

### 2.3 Preparation in solax-modbus

- Layout check: no pre-5bcd46ad paths; no migration needed.
- Seven modified framework files were identified as AI-G&O framework content (five equal to the current version, two equal to governance 12.15 at `a96b3fe`) before propagation.
- `bin/propagate.sh` transferred 117 files and relocated six retired `engine/src/` modules to `ai-local/` (label `retired framework file`).
- Governance 12.15 to 12.17 entries are all non-breaking; existing workspace documents needed no migration. `ai/chat/sessions/` was added to `.gitignore` (governance 12.16, P10.2).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Results by Step

| Step | Check | Project | Result |
|---|---|---|---|
| Safari 1 | Work items table header | GTach | Pass |
| Safari 2 | Short window, Over/under | GTach | Pass after change-866fc4ca; details not scrollable with the chat at maximum (finding L-13) |
| Safari 3 | Copy | GTach | Pass |
| Safari 4 | Centring of the selected row | GTach | Pass |
| Safari 5 | Settings drawer | GTach | Pass |
| 3 | Keychain lookup does not freeze the GUI | GTach | Pass with Mistral: the picker showed `lookup for service ai-go-mistral timed out after 10 s (Keychain locked or access dialog unanswered)`, provider not usable, GUI responsive; recovery after unlock without a server restart (browser restart needed, finding L-10) |
| 4 | Profile tab | GTach | Pass |
| 5 | Model tab | GTach | Pass |
| 6 | Unload refused during an engine run | solax-modbus | **B pass:** with the worker on oMLX Devstral, Unload returned `Unload refused: a running engine uses mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit as worker`; model stayed loaded. **A recorded:** with all roles on API providers there is no Load or Unload (`provider ... is not of kind omlx`) |
| 7 | Chat tab, tool round limit | GTach | Pass; operator request for an LM Studio style tool list (R-01) |
| 8 | Edit, Delete, Copy, Regenerate | GTach | Pass; Edit removes the message and everything after it, as designed (design §8.2) |
| 9 | Settings survive a lost index | GTach | Pass |
| 10 | New work item from a proposal | GTach | Fail with oMLX Magistral (`unrecoverable tool call`, O-01); pass with Mistral: issue written, status line, item listed |
| 11 | Next message after a decision | GTach | Pass with Mistral |
| 12 | Reject with a reason | GTach | Pass: card rejected with the reason; revised proposal followed |
| 13a | Pending proposal: Edit, Save, Accept in Documents | GTach | Pass; Save placement criticised (M5); chat cards updated only after reload (L-02) |
| 13b | Revision of an approved change | GTach | Pass: `Status reset: change_info.status approved → proposed; the approval of this stage is stale.` |
| 13c | Ask planner to revise | GTach | Pass: Current and Proposed shown side by side |
| 13d | Edit directly (valid, key removed, invalid) | GTach | Pass; invalid YAML reported under the group, file unchanged; the editor closes and the input is lost (L-11) |
| 15 | Approve a change | GTach, solax-modbus | Pass: `approved and committed`, `Status set: change_info.status = approved`, `git log -1` shows `approve: <uuid> change` |
| 16 | Prompt stage | GTach, solax-modbus | Pass: no Review and approve before the prompt exists; approval without a status line. In GTach, re-approval after 13b needed a workaround outside the GUI (M1) |
| 17 | Acceptance after SHIP | solax-modbus | Pass twice (e9c35334, 39c999b9): accept row offered Review and approve, card showed `Engine: ship · rc 0`, item Complete without reload; planner refused to assess (M3) |
| 18 | Failing approval | solax-modbus | Pass: with a temporary `.git/hooks/pre-commit` (`exit 1`) the card showed `Approve: git failed (commit -q): exit code 1` and stayed open; status back to `proposed`; `ai/approvals.yaml` unchanged (checksum); hook removed afterwards |
| 19 | Waiting for you | solax-modbus | Pass: `Review open` opened the item's session, `Proposal pending` opened Documents on the change; neither brings the card into view (L-04) |
| 20 | Commit in GTach | — | Not applicable: GTach was rolled back (Section 6.1); the solax-modbus results were committed |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Engine Runs

Both runs in solax-modbus ended with SHIP after one loop iteration; the reviewer was `mistral-medium-3.5` in both.

| Item | Work item e9c35334 (`--version` option) | Work item 39c999b9 (README entry) |
|---|---|---|
| Worker | oMLX Devstral-Small-2-24B-8bit | `mistral-medium-3.5` |
| Worker iterations | More than 23 | 10 |
| Duration | About 20 minutes | About 40 s worker, about 2 s reviewer (engine log `engine_20261210-154438.LOG`) |
| Deliverable | `src/solax_modbus/main.py`: `--version` with `action='version'` and `__version__` | `README.md`: "Command-line options" table with `--version` (+6 lines) |
| Side effects | Helper scripts written to `ai/state/` | None |
| Reviewer verdict | Detailed criteria check, then SHIP | Bare `SHIP` |
| Commits | `f9b5d86`, `1493141`, `39ad83e` (approvals), `b16af68` (code and documents) | `71ca0b3`, `c6fe9f2`, `d78e23e` (approvals), `90bf4b7` (README and documents) |

The README table lists only `--version` although the CLI has further options; this is within the issue's scope and is noted for a possible follow-up item in solax-modbus.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Findings

### 5.1 Medium

| ID | Finding | Affects |
|---|---|---|
| M1 | After a status reset (revision of an approved document) the GUI offers no re-approval. `approval_stages` lists a stage only for a missing operator approval or a stale approval at the loop stage; after the reset only the document status is missing. A direct edit of the status resets it again. Workaround used: status edited in the file, then `approve.py` in Terminal | 2c2, 2d |
| M2 | An open review stays approvable after its documents change. In solax-modbus, review `r-92b02e51` (15:01) was approved at 15:33 after a revision was accepted at 15:32; no new review was opened. The approval recorded the current content, but the assessment referred to the earlier version | 2d |
| M3 | The planner refuses to assess the accept stage: `work_status` reports implement as current and the SHIP result is not in its context, although the card shows `Engine: ship` | 2d |
| M4 | No immediate click feedback (no busy state) and the first click is often lost, which leads to double clicks (operator: "a real problem") | GUI general |
| M5 | Proposal actions hard to find: Accept, Edit and Reject, and Save and Cancel below the last text area of the editor, should be highlighted and stay in view (operator: "very badly placed") | 2c1, 2c2 |
| M6 | Model selection unclear: the chat picker sets the planner model and also decides which model the Model tab shows and manages; engine roles are visible only as a label. Operator design suggestion: the Model tab with three sections Planner, Reviewer and Worker, each with its own picker (load state and Load or Unload for oMLX models); the chat picker kept for the planner only and linked to that section, or removed. Open points: writing roles to `ai/config.yaml`, planner per project or per session, blocking role changes during a run | 2b2a |

### 5.2 Low

| ID | Finding |
|---|---|
| L-01 | Next action wrong: "write the X document" when the document exists with status `proposed`; "Engine: run the loop" after SHIP (`services/items.py`, `_next_action` uses the first missing entry) |
| L-02 | Chat cards and Work items not refreshed after a decision made elsewhere; a reload is needed |
| L-03 | Git tile stale after commits outside the GUI: the services cache follows workspace, engine and config changes only (`events.py`, `GENERATION_AREAS`) |
| L-04 | Navigation does not bring the card into view: Dashboard "Review open" and "Proposal pending" and the Approve click scroll the chat to the end (operator: "The switch should centre on the card, not scroll to the bottom") |
| L-05 | Accept stays clickable while a reply runs or after a decision, then returns an error (`a reply is running`) |
| L-06 | Planner model choice not remembered after a server restart, browser restart or reload; the Project session in solax-modbus switched to oMLX Magistral without an operator choice (cause unknown) |
| L-07 | Sessions with the same title cannot be told apart; item sessions should show the UUID |
| L-08 | The automatic review request appears as an operator message with Edit and Delete; the planner recommends `approve.py` in Terminal instead of the card's Approve |
| L-09 | "Not a git repository" is shown for any git failure; one occurrence in GTach could not be reproduced |
| L-10 | Model list needed a browser restart after the Keychain unlock; API responses carry no `Cache-Control` header (cause not confirmed) |
| L-11 | An error in Edit directly closes the editor and the input is lost |
| L-12 | File-name slug cut mid-word (`...-in-the-readm.md`) |
| L-13 | Over/under with the chat at maximum: the details area cannot be scrolled (after change-866fc4ca) |
| L-14 | Documents Path column shows the proposal summary for proposed rows |
| L-15 | The Model tab does not follow the chat picker reliably (part of M6) |

### 5.3 Operator Requests

| ID | Request |
|---|---|
| R-01 | Tool list in the Chat tab like LM Studio, with descriptions on hover and a question-mark cursor |
| R-02 | Documents sortable by UUID (keeps related documents together) or by date |
| R-03 | Dates for work items and documents |

### 5.4 Observations

| ID | Observation |
|---|---|
| O-01 | oMLX Magistral-Small-2509-MLX-8bit failed tool calls in the planner chat (`ProviderError: APIError: Model output contains an unrecoverable tool call`; in solax-modbus a text proposal instead of a card, about 9 tokens/s). `mistral-medium-3.5` produced valid proposals at about 146 to 215 tokens/s |
| O-02 | `mistral-medium-3.5` repeated `propose_document` calls before the card appeared; one card resulted |
| O-03 | The reviewer may answer a bare `SHIP` without reasoning |
| O-04 | Devstral wrote helper scripts to `ai/state/` (`test_version.py`, `run_test.sh`, `comprehensive_test.py`, `final_verification.py`) |
| O-05 | The GUI reads a Keychain key once per provider and keeps it while the configuration is unchanged; a failed read is remembered for 60 s (`FAILURE_TTL`) and the model list is cached for 60 s (`MODELS_TTL`). A Keychain lock therefore takes effect only at the next provider construction |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Environment Changes and State After the Check

### 6.1 GTach

All changes made by the check were rolled back on 2026-12-10 at the operator's request: `git reset --hard origin/main` to `2aa64ba` (tag `v1.0.0rc1`), removal of the untracked increment 2 files, `ai/chat/` and the three `fc5e6f4f` documents. The scheduled-audit files of 2026-12-07 were kept. `ai-local/` had no entries from the check.

### 6.2 solax-modbus

| Item | State |
|---|---|
| Commits | `9c4983e` (propagation, Mistral roles and planner; pushed), then `f9b5d86` to `90bf4b7` (two work items, eight commits; not pushed at the time of writing) |
| `ai/config.yaml` | All roles and the web GUI planner on `mistral/mistral-medium-3.5`; comments updated; the temporary Devstral worker of step 6 B was restored |
| `.git/hooks/pre-commit` | Created for step 18 and removed by the operator |
| `ai/state/` | Helper scripts of the Devstral run remain (O-04); safe to delete |
| Work items | `e9c35334` and `39c999b9` Complete; documents not yet closed |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Operator Decisions

| Date | Decision |
|---|---|
| 2026-12-09 | Continue the check with Mistral instead of oMLX |
| 2026-12-10 | Roll back GTach; run engine-dependent steps in solax-modbus |
| 2026-12-10 | Planner, worker and reviewer on Mistral models in solax-modbus |
| 2026-12-10 | Step 6 in both variants (A and B) |
| 2026-12-10 | Approval of change-fba779c0 |
| 2026-12-10 | Option A: close the six changes as planned; record all findings in `dev/task.md` (M1 to M3 as the first change of increment 3) |

[Return to Table of Contents](#table-of-contents)

---

## References

Hugging Face, 2026. *mistralai/Mistral-Medium-3.5-128B* [online]. Available from: https://huggingface.co/mistralai/Mistral-Medium-3.5-128B [Accessed 10 December 2026].

OpenRouter, 2026. *Mistral Medium 3 vs Mistral Medium 3.5* [online]. Available from: https://openrouter.ai/compare/mistralai/mistral-medium-3/mistralai/mistral-medium-3-5 [Accessed 10 December 2026].

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-11 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
