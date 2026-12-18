# Live Check Report: Model Tab, Load Errors, Session Archive and Log Hardening

Created: 2026 December 18

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Scope and Setup](#20-scope-and-setup)
- [3.0 Results](#30-results)
- [4.0 Findings](#40-findings)
- [5.0 Observations and Operator Requests](#50-observations-and-operator-requests)
- [6.0 Closure](#60-closure)
- [Version History](#version-history)

---

## 1.0 Summary

- Operator live check in solax-modbus on 2026-12-18, following `dev/test/test-7d400678-live-check-five-changes.md` v1.2.
- Six changes checked together: change-fede76db, change-e7d4d183, change-d94195f2, change-dc05ba17, change-ed2e387d and its remediation round change-ad2cccfe.
- Every required step passed. S7 (optional refusal with a pending proposal) was not run; route tests V6 and the audits cover it.
- One new finding (LC6-01, low) and one observation (LC6-02, low), both outside the six changes; two operator requests (R-08, R-09).
- All six changes are closed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope and Setup

- Framework `main` after the merge of audit-ad2cccfe; propagated to solax-modbus (11 framework files, governance 12.18); solax-modbus commit `20fd956`.
- oMLX with Devstral-Small-2 **8Bit** (the checklist named 6Bit; the configured roles and planner use 8Bit); GUI at 127.0.0.1:8731.
- Observation of Safari and Terminal by the planner through read-only computer use; `ai/config.yaml` edits by the planner with the GUI stopped.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Results

| Step | Change | Result |
|---|---|---|
| P1–P5 | — | Pass. Propagation: framework files only; `git status` 11 changed files |
| M1 | change-fede76db FR-01 | Pass. Engine start and end redrew the Model tab without reopening (Worker note shown, then gone) |
| M2 | change-fede76db FR-01 | Pass on the second run. Planner context use 9,871 → 9,898 after a reply, drawer open. First run invalid: the operator closed the drawer (LC6-01) |
| M3 | change-fede76db FR-02 | Pass. oMLX stopped: load state `unknown`, Load disabled, tooltip 'oMLX is not reachable or does not list this model' |
| L1 | change-e7d4d183 | Pass. Unload: `unloaded`, Load enabled |
| L2 | change-e7d4d183 FR-02 | Pass. oMLX quit, Load clicked: the tab redrew with the error text (no stale enabled button) |
| L3 | change-e7d4d183 FR-02 | Pass. oMLX restarted, reply sent: the kept error survived the redraw (also in Worker, same model key; accepted). See LC6-02 |
| L4 | change-e7d4d183 FR-02 | Pass. Drawer reopened: the kept error still shown |
| L5 | change-e7d4d183 FR-02 | Pass. Unload then Load succeeded; no error text in any section |
| S1 | change-d94195f2 | Pass. Archive with confirmation; session left the list; Project opened |
| S2 | change-d94195f2 | Pass. Archived list held only the session, without Project; search applied |
| S3 | change-dc05ba17, change-ed2e387d FR-03 | Pass. Notice shown; composer, Send and pickers disabled and dimmed; Copy only; header Restore and Delete permanently |
| S4 | change-d94195f2, change-dc05ba17 | Pass. Restore enabled everything; 'after restore' answered |
| S5 | change-d94195f2 | Pass. Delete permanently with confirmation; the session in neither list; its `.jsonl` file removed |
| S6 | change-d94195f2 | Pass. No Archive on the Project session |
| S7 | change-d94195f2 | Not run (optional; covered by V6 and audit-d94195f2) |
| C1–C2 | change-e7d4d183, change-dc05ba17 | Engine run with base_url `user:LIVE?TEST@127.0.0.1:8000/v1` blocked at the provider readiness check before any window query; log without `LIVE`. The `_log_url` path was not reached, so C3 was run directly |
| C3 | change-e7d4d183 FR-01, change-dc05ba17 FR-01, change-ad2cccfe FR-01 | Pass. Both queries called directly at DEBUG for `user:LIVE?TEST@127.0.0.1:8000/v1` and `127.0.0.1:8000/v1?u=a@b&token=LIVETEST`: four `querying …: <url>` DEBUG lines, four WARNING lines with `URLError` only, `grep -c LIVE` = 0 |
| C4 | — | Pass. base_url restored; `ai/config.yaml` unchanged in `git status` |
| R1 | — | Done. The planner's proposal from M2 (revise issue 7eb23f26) rejected as a live-check artefact |
| R2 | — | Done. solax-modbus commit `20fd956` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Findings

- **LC6-01 (low, usability, not in scope of the six changes):** the open Settings drawer covers the composer's Send button; the composer does not narrow while the drawer is open. The operator had to close the drawer to send.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Observations and Operator Requests

- **LC6-02 (low):** a kept Load error stays shown after the model became loaded by other means (oMLX loads it on a chat request); it clears only on a Load or Unload in the GUI, so the 'not reachable' text can be stale while the state reads `loaded`.
- **LC6-03:** the engine run with an unusable base_url stops at the provider readiness check (60 s) before the live window query, so the engine path never logs that base_url; the checklist's C2 cannot exercise `_log_url`. C3 now calls the functions directly.
- **R-08 (operator request):** an operations guide for the web GUI (screens, controls, session lifecycle, example requests to the planner), reachable from the GUI. `docs/` has no web GUI guide.
- **R-09 (operator request):** decide whether the chat should offer slash commands or quick actions (for example `/help`, `/status`, `/review <uuid>`); the chat sends free text only, and the planner's abilities come from its tools (Settings → Chat) and profile.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closure

| Change | Merge | Audit | Status |
|---|---|---|---|
| change-fede76db | `c870cc4` | audit-fede76db-verification-2026-12-17 | verified; issue closed |
| change-e7d4d183 | `c93b5d2` | audit-e7d4d183-verification-2026-12-17 | verified; issue closed |
| change-d94195f2 | `ea2c167` | audit-d94195f2-verification-2026-12-17 | verified; issue closed |
| change-dc05ba17 | `a8b0c0b` | audit-dc05ba17-verification-2026-12-18 | verified; issue closed |
| change-ed2e387d | `8e9c1d7` | audit-ed2e387d-verification-2026-12-18 | verified; issue closed |
| change-ad2cccfe | `555cb5a` | audit-ad2cccfe-verification-2026-12-18 | verified; issue closed |

Deferred items remain in `dev/task.md`: audit-d94195f2 I-01, audit-ed2e387d O-03, audit-ad2cccfe O-01 (security-relevant, pre-existing; release gate), LC6-01, LC6-02, R-08, R-09.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Live check of six changes; all closed |

---

Copyright (c) 2026 William Watson. MIT License.
