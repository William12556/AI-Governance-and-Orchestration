# Live Check Report: Placeholder Reply and Summarisation Cut (change-16b7d8f8, change-c618f79d)

Created: 2026 December 17

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Setup](#20-setup)
- [3.0 Results by Step](#30-results-by-step)
- [4.0 Observations](#40-observations)
- [5.0 State After the Check](#50-state-after-the-check)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Summary

The operator live check of change-16b7d8f8 and its remediation round change-c618f79d ran on 2026-12-17 in Safari on the Mac Mini, in solax-modbus. The planner gave each step and checked the session file, `ai/config.yaml` and the GUI with read-only computer use.

- **Fault under test:** live check finding LC4-02. After a reply fails following its tool round, oMLX refused the next request with 400 "roles must alternate".
- **Result:** all steps passed. A session with an interrupted tool round continued on oMLX Devstral-Small-2 6-bit, both unsummarised and summarised. This is the first test against the real chat template; the audits had inferred acceptance from the alternation rule (audit-16b7d8f8 O-06, audit-c618f79d O-07).
- **Findings:** none. One observation (Section 4.0).
- **Closure:** both changes and their issues are closed with this report (Section 5.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Setup

| Item | Value |
|---|---|
| Framework | AI-G&O `main` `fcdc99d`, propagated to solax-modbus (`ai/webui/src/chat/context.py` only) |
| Model | oMLX `mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-6Bit`; no oMLX `max_context_window`, so the GUI window is the default 32,768 or the fallback |
| Session | `ai/chat/sessions/new-d40767bb.jsonl` |
| Fault method | oMLX quit after the tool result appeared and before the final answer (the chat has no Stop control) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Results by Step

| Step | Action | Result |
|---|---|---|
| A1 | "Use the read tool to read ai/context.md, then write a 400-word summary of it."; oMLX quit after the tool result | The session holds the operator message, the `read` call, its result and the error `RemoteProtocolError: peer closed connection …`: the LC4-02 sequence |
| A2 | oMLX restarted; "Now reply with one sentence only." | Pass. Reply in 15.6 s (7,011 prompt tokens); no 400. The model used the tool result of the interrupted reply |
| B1 | Fallback window 4,096 for 6-bit (Model tab); "In one sentence: what file did you read earlier?" | Pass. `ai/config.yaml` held the entry; prompt 6,436 tokens (earlier messages summarised); reply "I read `ai/context.md`."; no 400 |
| B2 | "In one sentence: which inverter model does this project monitor?" | Pass. Prompt 6,512 tokens; reply "This project monitors the Solax X3 Hybrid 6.0-D inverter."; no 400 |
| Cleanup | Fallback cleared; GUI stopped; propagation committed in solax-modbus (`c551726`) | Pass. Only `context.py` committed; working tree clean |

Before change-c618f79d, the cut of B1 could stop on the interrupted tool call and leave the placeholder first among the counted messages (audit-16b7d8f8 F-01). B2 covers the cut across plain answers (audit-16b7d8f8 O-07).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Observations

| ID | Observation |
|---|---|
| O-LC5-1 | The Model tab kept showing 6-bit as `unloaded` and the context use of the empty session (2,029) after replies had loaded the model and grown the session. It refreshes when the drawer is reopened. Same class as LC4-01 (`dev/task.md`). |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 State After the Check

- **Closed in AI-G&O** (issue status `closed`, change status `verified`, documents moved to `closed/`): change-16b7d8f8 and change-c618f79d. Their reports and audits are moved to `closed/` as well; the prompts were already closed.
- **Deferred items:** remain in `dev/task.md` (audit-c618f79d F-01 and O-02, optional; O-06, pre-existing).
- **solax-modbus:** propagation committed (`c551726`). The test session `new-d40767bb` remains (R-07).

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
