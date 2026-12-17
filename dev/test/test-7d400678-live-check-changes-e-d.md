# AI-G&O Live Check: Provider Context Window and Model Tab

Created: 2026 December 17

## Table of Contents

- [1.0 Scope and Rules](#10-scope-and-rules)
- [2.0 Preparation](#20-preparation)
- [3.0 Engine Run: Window Tiers and the Role Block](#30-engine-run-window-tiers-and-the-role-block)
- [4.0 Model Tab Windows and Consecutive Messages](#40-model-tab-windows-and-consecutive-messages)
- [5.0 Configuration Writes](#50-configuration-writes)
- [6.0 Sections, Provider Line, Picker and Load](#60-sections-provider-line-picker-and-load)
- [7.0 Restore and Results](#70-restore-and-results)
- [8.0 Results](#80-results)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Scope and Rules

One live check in solax-modbus closes three changes:

- change E `change-0ba10345` (context window from the provider; merged operator messages);
- its remediation round `change-8e6618ed` (key handling, redirects, summaries);
- change D `change-b5ecda1f` (Model tab with Planner, Worker and Reviewer; configuration writer).

Run 2026-12-17: every step passed or is covered as noted in [8.0 Results](#80-results); the three changes are closed (`report-7d400678-live-check-changes-e-d`).

Rules:

- Work through the sections in order; tick each step and note anything unexpected beside it.
- Never lock the Keychain. To make a provider fail, give its `api_key_keychain` in `ai/config.yaml` a name that does not exist and restart the GUI.
- Do not save `ai/config.yaml` in an editor while the GUI writes it (audit-b5ecda1f F-02). Hand edits are made only with the GUI stopped.
- Run every terminal command in the solax-modbus folder unless a step says otherwise.
- After a GUI write, `git diff ai/config.yaml` must show only the intended lines.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Preparation

The framework is propagated, `context.context_window` is set to null, and oMLX and the GUI are running.

- [x] **P1 Framework up to date.** In the framework repository:

```
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
git fetch origin
git pull --ff-only origin main
git status -sb
```

- [x] **P2 solax-modbus clean.** Expected: `## main...origin/main` and no changes. Commit or stash anything listed before continuing.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin
git pull --ff-only origin main
git status -sb
```

- [x] **P3 Propagate.** From the framework root. Expected: the preview lists framework files only and no `project content` relocations; answer `y`.

```
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
bin/propagate.sh /Users/williamwatson/Documents/GitHub/solax-modbus
```

- [x] **P4 Global window to null.** In solax-modbus `ai/config.yaml`, change the line `context_window: 262144 ...` under `context:` to `context_window: null`. Keep the `model_context_windows` entries; they are the fallback now.
- [x] **P5 oMLX.** oMLX is running and Devstral 8Bit is loaded. Leave `max_context_window` for Devstral 6Bit unset in oMLX.
- [x] **P6 Start the GUI.** Expected: the browser opens the GUI.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
ai/webui/start
```

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Engine Run: Window Tiers and the Role Block

A short untracked worker run shows the engine's window source, and while it runs the GUI must refuse role changes (changes E and D).

- [x] **E1 Start a short run** in a second terminal:

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
~/.venvs/ael/bin/python ai/engine/src/orchestrator.py --mode worker --task "List the files in src/solax_modbus and stop."
```

- [x] **E2 Window lines.** Expected: for each role `context window: 262144 (tier 1: live oMLX admin query)`; no line `live context window query failed`.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
grep -h "context window" "$(ls -t ai/state/engine_*.LOG | head -1)"
grep -c "live context window query" "$(ls -t ai/state/engine_*.LOG | head -1)"
```

- [x] **E3 Role block while running (D).** Open the chat drawer's Model tab. Expected: Worker and Reviewer pickers and Save are disabled with the note "An engine run is in progress; roles cannot be changed."; the context window fields still work.
- [x] **E4 Stop and reset.** Press Ctrl-C in the run's terminal if it has not ended, then:

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
~/.venvs/ael/bin/python ai/engine/src/orchestrator.py --mode reset
git status -sb
```

Expected: after the reset the Model tab enables the role pickers again. If the run wrote files in `src/` or `tests/`, note them; they are discarded in R1.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Model Tab Windows and Consecutive Messages

The Planner section shows each model's window with its source, and a session with two failed operator messages continues on oMLX (change E).

- [x] **M1 Mistral.** Chat picker on `mistral/mistral-medium-3.5`. Planner section: `262,144 tokens (provider)`.
- [x] **M2 Devstral 8Bit.** Picker on `omlx/…-8Bit`. Planner section: `262,144 tokens (oMLX)`.
- [x] **M3 Devstral 6Bit.** Picker on `omlx/…-6Bit`. Planner section: its `model_context_windows` value with source `ai/config.yaml` if solax-modbus has an entry for it, else `32,768 tokens (default)`.
- [x] **M4 No query errors.** The GUI's terminal shows no `live context window query` line.
- [ ] **L1 Make Mistral fail.** Stop the GUI (Ctrl-C). In `ai/config.yaml` under `providers: mistral:` change `api_key_keychain: ai-go-mistral` to `api_key_keychain: ai-go-mistral-off`. Start the GUI again (`ai/webui/start`).
- [x] **L2 Two failed messages.** New session, picker on `mistral/mistral-medium-3.5` (shown as unavailable is also fine). Send "First message."; if Send is enabled, send "Second message." too. Expected: no reply, or an error event per message; the Mistral provider line in the Model tab shows the configuration error.
- [x] **L3 Continue on oMLX.** Switch the picker to `omlx/…-8Bit` and send "Third message: reply with one sentence." Expected: a reply arrives; no `roles must alternate` error (LC3-01).
- [x] **L4 Restore Mistral.** Stop the GUI, set `api_key_keychain: ai-go-mistral` again, start the GUI. Expected: Refresh models lists Mistral as usable.

L1 could not be run as written, and L2 and L3 were replaced (see [8.0 Results](#80-results)).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Configuration Writes

Each GUI write changes only its own lines of `ai/config.yaml` (change D). Before D1, run `git diff ai/config.yaml` once; it should show only the P4 line.

- [x] **D1 Reviewer role.** Reviewer section: pick `omlx/…-6Bit`, Save. Then pick `omlx/…-8Bit` again, Save. Expected after each Save: `git diff ai/config.yaml` shows the `reviewer:` line changed and nothing else besides P4; after the second Save the only difference on that line is `provider: "omlx"` in quotes.
- [x] **D2 Context window.** Chat picker on `omlx/…-6Bit`. Planner section window field: `65536`, Save. Expected: `65,536 tokens (ai/config.yaml)`; one added entry line under `model_context_windows`. Then Clear. Expected: the entry line is gone (M3's value or default shows again).
- [x] **D3 Default planner.** In a session on `omlx/…-8Bit`, Planner section: "Use as default for new sessions". Expected: `git diff` shows only the `webui:` `planner` line changed; the button turns disabled; a new session starts on 8Bit; older sessions keep their model.
- [x] **D4 Restore the default planner.** Open a session on `mistral/mistral-medium-3.5` and press "Use as default for new sessions" again. Expected: the `planner` line names `mistral` and `mistral-medium-3.5` again (quoted).
- [x] **D5 No duplicate blocks.** Expected: each count is `1`.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
grep -c "^roles:" ai/config.yaml
grep -c "^webui:" ai/config.yaml
grep -c "^context:" ai/config.yaml
git diff ai/config.yaml
```

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Sections, Provider Line, Picker and Load

The sections stay independent of each other, the provider line reports oMLX's state, and full model names are readable (change D).

- [x] **S1 Sections independent (L-15).** Change the chat picker between 6Bit and 8Bit. Expected: the Planner section follows the picker; Worker and Reviewer keep their role models.
- [x] **S2 Full names (R-06).** Open the chat picker. Expected: the 6Bit and 8Bit Devstral names are readable in full; hovering an option shows its full id.
- [x] **S3 Provider line, oMLX stopped.** Quit oMLX. Worker section: Refresh. Expected: `Provider omlx: <error>, checked HH:MM:SS`, with the current time.
- [x] **S4 Provider line, oMLX back.** Start oMLX. Refresh. Expected: `Provider omlx: reachable, checked HH:MM:SS`.
- [x] **S5 Unload and Load.** No engine run active. Worker section (8Bit): Unload. Expected: the load state becomes unloading or unloaded. Then Load. Expected: loaded. Load and Unload were not exercised by the audit.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Restore and Results

solax-modbus keeps the propagated framework and `context_window: null`; everything else from the check is discarded.

- [x] **R1 Review and keep.** Stop the GUI. Expected in `git diff ai/config.yaml`: the P4 line and at most the quoted `provider: "omlx"` of D1 and the quoted `planner` of D4. Discard files the E1 run wrote in `src/` or `tests/`.

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git status -sb
git diff ai/config.yaml
```

- [x] **R2 Commit.** Only if R1 shows the expected state:

```
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin
git pull --ff-only origin main
git add ai/
git commit -m "chore(ai): propagate AI-G&O (change-0ba10345, change-8e6618ed, change-b5ecda1f); context_window null" -m "Provider context window first, Model tab with Planner, Worker and Reviewer. Global context_window set to null so the live provider value applies (live check 2026-12-17)." -m "Co-authored-by: Claude <noreply@anthropic.com>"
git push origin main
git status -sb
```

- [x] **R3 Report.** Send the planner each step's result (pass, or what happened instead). The planner then writes the live-check report and closes change E, the round and change D with their issues, reports and audits.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Results

| Step | Result |
|---|---|
| P1–P6 | Pass. 15 framework files propagated, no relocations; only the `context_window` line changed; Devstral 8Bit loaded (262144); GUI at 127.0.0.1:8731 |
| E1, E2 | Pass. Two lines `context window: 262144 (tier 1: live oMLX admin query)`, no failure line; the run wrote no files |
| E3 | Pass. Note shown, role Save disabled |
| E4 | Pass after reopening the drawer (LC4-01: the Model tab does not refresh on an engine state change) |
| M1–M4 | Pass. Mistral 262,144 (provider), 8Bit 262,144 (oMLX), 6Bit 32,768 (default); no query line in the terminal |
| L1 | Not as written: a wrong key makes the GUI list no Mistral model, so no message can be sent. Reverted |
| L2, L3 | First attempt 400 "roles must alternate" after a tool round (LC4-02). After the tool-call card was deleted, five operator messages were merged and Devstral replied: FR-04 passes |
| L4 | Pass. Mistral reachable (M1) |
| D1 | Pass. Only the `reviewer:` line changed; afterwards only `"omlx"` quoted |
| D2 | Pass. 65,536 (ai/config.yaml) with one entry line; Clear removed it |
| D3 | Pass with 6Bit (the default was already 8Bit, likely a misclick: O-LC4-1); only the `planner:` line changed; a new session started on 6Bit |
| D4 | Pass. Planner back to `"mistral"` / `mistral-medium-3.5` |
| D5 | Pass. One block each |
| S1, S2 | Pass. Planner follows the picker, roles unchanged; full names readable |
| S3, S4 | Pass. oMLX stopped: connection error with check time, window from ai/config.yaml; restarted: reachable, 262,144 (oMLX) |
| S5 | Pass. Unload and Load (O-LC4-2: Load stays enabled while oMLX is unreachable) |
| R1–R3 | Pass. Diff as expected; commit given; report written and changes closed |

Findings LC4-01 (low) and LC4-02 (medium), observations O-LC4-1 to O-LC4-3 and request R-07 (delete a chat session) are in `dev/task.md` and `dev/reports/report-7d400678-live-check-changes-e-d.md`.

[Return to Table of Contents](#table-of-contents)

---

## References

No external sources were used.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Checklist from the Claude Doc "AI-G&O live check: provider context window and Model tab", with the results of the run of 2026-12-17 |

---

Copyright (c) 2026 William Watson. MIT License.
