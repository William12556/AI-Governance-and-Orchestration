# AI-G&O Live Check: Model Tab, Load Errors, Session Archive and Log Hardening

Created: 2026 December 18

## Table of Contents

- [1.0 Scope and Rules](#10-scope-and-rules)
- [2.0 Preparation](#20-preparation)
- [3.0 Model Tab Redraws and Load While Unknown](#30-model-tab-redraws-and-load-while-unknown)
- [4.0 Load Error Kept Across Redraws](#40-load-error-kept-across-redraws)
- [5.0 Session Archive, Restore and Permanent Delete](#50-session-archive-restore-and-permanent-delete)
- [6.0 Credentials in Log Lines](#60-credentials-in-log-lines)
- [7.0 Restore and Commit](#70-restore-and-commit)
- [8.0 Results](#80-results)
- [Version History](#version-history)

---

## 1.0 Scope and Rules

One live check in solax-modbus closes five changes and the remediation round `change-ad2cccfe` (`_log_url` with '@' in a query or fragment):

- `change-fede76db`: Model tab redraws on engine and reply events; Load disabled while the load state is unknown.
- `change-e7d4d183`: oMLX WARNING line without exception text; a failed Load keeps its error across redraws.
- `change-d94195f2`: archive, restore and permanent delete of chat sessions.
- `change-dc05ba17`: `_log_url` for a base_url without `//`; strict id patterns; archived sessions read-only.
- `change-ed2e387d`: opening a review refused for an archived session; `_log_url` residual; disabled composer style.

Run 2026-12-18: every required step passed; S7 not run (optional); the six changes are closed (`report-7d400678-live-check-five-changes`).

Rules:

- Work through the sections in order; tick each step and note anything unexpected beside it.
- Never lock the Keychain. Use no real credential in a test base_url.
- Do not save `ai/config.yaml` in an editor while the GUI runs; hand edits only with the GUI stopped.
- Run every terminal command in the solax-modbus folder unless a step says otherwise.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Preparation

- [ ] **P1 Framework up to date.**

```
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
git fetch origin
git pull --ff-only origin main
git status -sb
```

- [ ] **P2 solax-modbus clean.** Expected: `## main...origin/main` and no changes.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin
git pull --ff-only origin main
git status -sb
```

- [ ] **P3 Propagate.** Expected: framework files only, no `project content` relocations; answer `y`.

```
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
bin/propagate.sh /Users/williamwatson/Documents/GitHub/solax-modbus
```

- [ ] **P4 oMLX.** oMLX is running; Devstral 6Bit is loaded.
- [ ] **P5 Start the GUI.**

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
ai/webui/start
```

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Model Tab Redraws and Load While Unknown

change-fede76db FR-01, FR-02; the drawer stays open throughout.

- [ ] **M1 Engine start redraws.** Open Settings → Model. In a second terminal start a short run. Expected, without reopening the drawer: Worker and Reviewer show 'An engine run is in progress; roles cannot be changed.'; after the run ends the note disappears.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
~/.venvs/ael/bin/python ai/engine/src/orchestrator.py --mode worker --task "List the files in src/solax_modbus and stop."
```

- [ ] **M2 Reply redraws.** Note the Planner section's context use, send a short message in the open session. Expected: after the reply the context use is higher, without reopening.
- [ ] **M3 Load while unknown.** Quit oMLX; close and reopen the drawer. Expected: load state `unknown`; Load disabled; hovering Load shows 'oMLX is not reachable or does not list this model'.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Load Error Kept Across Redraws

change-e7d4d183 FR-02.

- [ ] **L1 Prepare.** Start oMLX; unload Devstral 6Bit in the Model tab. Expected: load state `unloaded`, Load enabled.
- [ ] **L2 Failing Load.** Without redrawing the tab, quit oMLX, then click Load. Expected: an error text in the section; Load usable again after a fresh draw.
- [ ] **L3 Error survives a redraw.** Send a message in the open session (or start the M1 run). Expected: after the redraw the error text is still shown.
- [ ] **L4 Error survives reopening.** Close and reopen the drawer. Expected: the error text is still shown.
- [ ] **L5 Success clears it.** Start oMLX, click Load. Expected: load state `loaded`; no error text.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Session Archive, Restore and Permanent Delete

change-d94195f2, change-dc05ba17 FR-03 and FR-04, change-ed2e387d FR-03.

- [ ] **S1 Archive.** New session, send 'Live check archive'. Click Archive. Expected: dialog 'Archive the session "Live check archive"? …'; after OK the session leaves the list and the Project session opens.
- [ ] **S2 Archived list.** Click Archived. Expected: the list holds the session and not Project; the search filters it.
- [ ] **S3 Read-only.** Open the session from the archived list. Expected: text area, Send and both pickers disabled and visibly dimmed; the notice 'This session is archived. Restore it to continue.'; message actions: Copy only; header: Restore and Delete permanently.
- [ ] **S4 Restore.** Click Restore. Expected: everything enabled, no notice, header Archive; send 'after restore' and receive a reply.
- [ ] **S5 Permanent delete.** Archive again, open it from the archived list, click Delete permanently. Expected: dialog '… permanently? This cannot be undone.'; after OK the Project session opens; the session is in neither list; its file is gone:

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
ls ai/chat/sessions/
```

- [ ] **S6 Project session.** Expected: no Archive in the Project session's header.
- [ ] **S7 Refusal (optional).** In a new session ask the planner to propose a document so a pending proposal card appears; click Archive. Expected: the composer error 'Archive: Decide or reject the pending proposal p-… first'. Reject the proposal afterwards.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Credentials in Log Lines

change-e7d4d183 FR-01, change-dc05ba17 FR-01, change-ed2e387d FR-02. The test value `LIVETEST` is not a credential.

- [ ] **C1 Test base_url.** Stop the GUI. Note the oMLX provider's `base_url` in `ai/config.yaml`, then set it to `user:LIVE?TEST@127.0.0.1:8000/v1`. After C3, repeat C2 and C3 with `127.0.0.1:8000/v1?u=a@b&token=LIVETEST`.
- [ ] **C2 Engine run.** Run the M1 command; it fails to reach oMLX.
- [ ] **C3 No credential.** Expected: `0` and no output lines.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
grep -c "LIVE" "$(ls -t ai/state/engine_*.LOG | head -1)"
grep -h "oMLX admin query failed\|querying" "$(ls -t ai/state/engine_*.LOG | head -1)"
```

The second command shows the lines for a visual check: `oMLX admin query failed for '…': <ExceptionType>` and DEBUG lines `querying …: <url>` for both base_url values (change-ad2cccfe).

- [ ] **C4 Restore base_url.**

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git checkout -- ai/config.yaml
git diff ai/config.yaml
```

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Restore and Commit

- [ ] **R1 Clean up.** Stop the GUI; remove any test sessions left in the Sessions list (archive and delete permanently).
- [ ] **R2 Commit the propagation.**

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git add -A ai
git status -sb
git commit -m "chore(ai): propagate AI-G&O (change-fede76db, change-e7d4d183, change-d94195f2, change-dc05ba17, change-ed2e387d)" -m "Model tab redraws, Load errors kept, session archive and permanent delete, read-only archived sessions, log URL hardening (live check 2026-12-18)." -m "Co-authored-by: Claude <noreply@anthropic.com>"
git push origin main
git status -sb
```

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Results

| Step | Result |
|---|---|
| P1–P5 | Pass. 11 framework files propagated; Devstral 8Bit used (the configured model) |
| M1–M3 | Pass. M2 repeated with the drawer open (finding LC6-01: the drawer covers Send) |
| L1–L5 | Pass. The kept error survived a redraw and a reopen; cleared by Unload and Load (observation LC6-02) |
| S1–S7 | Pass; S7 not run (optional) |
| C1–C4 | Pass. C2 stops at the provider readiness check, so C3 called both queries directly: `<url>` only, `grep -c LIVE` = 0 |
| R1–R2 | Done. Live-check proposal rejected; solax-modbus commit 20fd956 |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial checklist for the combined live check of five changes |
| 1.1 | 2026-12-18 | C1: second base_url with '@' in the query (change-ad2cccfe; audit-ed2e387d F-01) |
| 1.2 | 2026-12-18 | C3: expected DEBUG lines read `<url>` (audit-ad2cccfe O-02) |
| 1.3 | 2026-12-18 | Run note and results of the live check of 2026-12-18 |

---

Copyright (c) 2026 William Watson. MIT License.
