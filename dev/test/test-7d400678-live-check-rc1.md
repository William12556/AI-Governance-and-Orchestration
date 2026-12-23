# AI-G&O Live Check: Web GUI RC1

Created: 2026 December 23

## Table of Contents

- [1.0 Scope and Rules](#10-scope-and-rules)
- [2.0 Preparation](#20-preparation)
- [3.0 Settings](#30-settings)
- [4.0 Screens Against the Mockup](#40-screens-against-the-mockup)
- [5.0 Work Item up to the Approved Prompt](#50-work-item-up-to-the-approved-prompt)
- [6.0 Engine Runs](#60-engine-runs)
- [7.0 Tests, Acceptance and Git](#70-tests-acceptance-and-git)
- [8.0 Audits](#80-audits)
- [9.0 Planner and Provider](#90-planner-and-provider)
- [10.0 Device Test](#100-device-test)
- [11.0 Key Scan and Clean-up](#110-key-scan-and-clean-up)
- [12.0 Results](#120-results)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Scope and Rules

This is the one combined live check of the web GUI RC1 (`dev/README.md` §7.1 rule 5). It runs in solax-modbus, in Safari on the Mac Mini and for Section 10.0 on the project's Raspberry Pi, and covers these checks of `requirements-7d400678` §Verification:

| Check | Steps |
|---|---|
| V-01 Workflows end to end | W1 to W9, E1 to E9, T1 to T6 |
| V-03 GUI restart during a run | E5 |
| V-06 No key in sessions, logs or files | K1, K2 |
| V-07 No provider reachable | N3, N4 |
| V-08 Device target | D1 to D6 |
| V-10 Screens against the mockup | S1 to S14 |
| OQ-02 Sampling fields of the Mistral API | N1 |

V-02, V-04, V-05 and V-09 are covered by automated tests; steps C4 and S7 look at V-05 and V-09 once in Safari.

Start only when change-9981cccd and change-0c72a526 are merged, verified and tested on macOS. Met on 2026-12-23 (audit-0c72a526-verification-2026-12-23; macOS suite 3026 passed).

Rules:

- Work through the sections in order. Tick each step and note anything unexpected beside it; continue unless the planner says stop.
- The planner checks files and logs itself and reads Safari with read-only computer use. A screenshot is needed only where a step says so.
- Never lock the Keychain. To make a provider fail, give its `api_key_keychain` in `ai/config.yaml` a name that does not exist and restart the GUI.
- Do not save `ai/config.yaml` in an editor while the GUI writes it (audit-b5ecda1f F-02). Hand edits are made only with the GUI stopped.
- No key may appear in a log, a file or a screenshot.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Preparation

- [ ] **P1 Both repositories are clean and up to date.** Expected: `## main...origin/main` twice and no changes.

```zsh
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
git fetch origin && git pull --ff-only origin main
git status -sb
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin && git pull --ff-only origin main
git status -sb
```

- [ ] **P2 Propagate.** Expected: the preview lists framework files. Send the preview to the planner if it lists `project content` relocations; otherwise answer `y`.

```zsh
cd /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration
bin/propagate.sh /Users/williamwatson/Documents/GitHub/solax-modbus
```

- [ ] **P3 Commit the propagation.**

```zsh
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin && git pull --ff-only origin main
git add ai
git commit -m "chore(ai): propagate AI-G&O web GUI RC1 candidate" -m "Co-authored-by: Claude <noreply@anthropic.com>"
git push origin main
git status -sb
```

- [ ] **P4 oMLX** is running and Devstral 8Bit is loaded.
- [ ] **P5 Start the GUI and open the mockup.** Expected: Safari opens the GUI and, in a second tab, the mockup.

```zsh
cd /Users/williamwatson/Documents/GitHub/solax-modbus
open -a Safari /Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration/dev/mockups/webui-prototype.html
ai/webui/start
```

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Settings

These values are needed for the later steps and check the Settings screen at the same time.

- [ ] **C1 Gate command.** Settings, tab Gates, gate `pytest`. Enter:

```text
/Users/williamwatson/Documents/GitHub/solax-modbus/venv/bin/python -m pytest -q {targets}
```

- [ ] **C2 Test target.** Tab Testing. Add a target with name `venv`, levels `targeted` and `full suite`, and the same command as in C1 as its run command.
- [ ] **C3 Framework path.** Tab Web GUI. Enter `/Users/williamwatson/Documents/GitHub/AI-Governance-and-Orchestration`.
- [ ] **C4 A refused save (V-05).** Tab Web GUI: change the port to `99999`. Select **Save**. Expected: an error that names the port and its tab; nothing is written. Set the port back.
- [ ] **C5 Save.** Expected: "Saved."; the planner confirms that `ai/config.yaml` changed only in these places and kept its comments.
- [ ] **C6 Release.** Tab Release, **Check for release**. Expected: installed version and clone version are equal.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Screens Against the Mockup

For each screen, compare layout, controls, labels and their order with the mockup tab. Differences are expected where the requirements or `design-7d400678` §7.13 say otherwise; note every difference, the planner decides which are defects.

- [ ] **S1 Header and layout.** Governance model and version, project name, address, layout switch. Try both layouts, the divider, **Hide** and **Chat**.
- [ ] **S2 Dashboard.** Cards Engine, Engine context budget, Git, Planner; Waiting for you, Pipeline, Notices, Activity. The Planner card names `mistral-medium-3.5`.
- [ ] **S3 Summarise the project.** Expected: a summary card in the Project session at once, without a planner reply.
- [ ] **S4 Work items.** Search, Stage, Show closed; open one closed item and look at its details.
- [ ] **S5 Documents.** Search, Kind, Show closed; open one closed document. Expected: read-only.
- [ ] **S6 Task register.** Expected: the table is empty and the text field with **Add** is shown.
- [ ] **S7 Tips (V-09).** Rest the pointer on a stage name in Work items and on a status chip. Expected: a short explanation. The tips of the register keywords follow in W1.
- [ ] **S8 Tests.** The target `venv` of C2 is offered.
- [ ] **S9 Audits.** The report `audit-3e4f5a6b` is listed with its findings.
- [ ] **S10 Logs.** Open an engine log; try **Filter lines** and **Follow**.
- [ ] **S11 Git.** Branch, changed files of C5 with their diff, history.
- [ ] **S12 Engine.** State, start form, run history. Open one earlier run. Expected: gates and log.
- [ ] **S13 Settings.** All tabs open; Providers shows no key.
- [ ] **S14 Help and the chat drawer.** Open a guide, search for `reset`, switch tips off and on. Then open **Settings** in the chat. Expected: the drawer does not cover **Send** (LC6-01).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Work Item up to the Approved Prompt

The work item is real: the README of solax-modbus lists only `--version` of the program's options.

- [ ] **W1 Task register row.** Enter the text below and select **Add**. Expected: a row with status `Open — not raised`; the pointer on the status shows its explanation.

```text
README lists only --version; document all command-line options and test that the list stays complete
```

- [ ] **W2 Plan, Defer, Resume.** Select **Plan**, then **Defer** with the reason `live check`, then **Resume**. Expected: the status follows each action and the reason is shown while deferred.
- [ ] **W3 Start work item.** Expected: a new planner session opens. Send:

```text
Raise an issue for this row. The table "Command-line options" in README.md lists only --version, but main() in src/solax_modbus/main.py defines more options. Expected: the table lists every option with its purpose and default, and a test fails when an option is missing from it. Propose the issue document.
```

- [ ] **W4 Accept the issue.** Expected: the proposal opens in Documents by itself. Select **Accept**. Expected: a UUID; the register row is `Active`; the item is in Work items.
- [ ] **W5 Change with one revision.** Work items, **Write with planner** for the change. When the proposal is there, reject it with this reason:

```text
Limit the change to README.md and one new test file, tests/test_readme_options.py. No change to src/.
```

Expected: the planner proposes again. Accept it.

- [ ] **W6 Approve the change.** **Review and approve**. Expected: a review card with the planner's assessment. Approve. If the documents are not committed, use **Commit documents, then approve**. Expected: stage change is done.
- [ ] **W7 Prompt.** **Write with planner** for the prompt. Send, if the proposal needs it:

```text
deliverable.files must be exactly README.md and tests/test_readme_options.py. The test reads the options from the program's --help output and compares them with the README table.
```

Accept the proposal.

- [ ] **W8 Approve the prompt.** As in W6. Expected: Waiting for you on the Dashboard shows **Start run**.
- [ ] **W9 Paused item.** Task register: **Defer** the row with the reason `live check`. Expected: no **Start run** for the item. Then **Resume**. Expected: **Start run** is back.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Engine Runs

Three runs: one stopped, one BLOCKED, one shipped. A run with Devstral 8Bit can take 20 minutes.

- [ ] **E1 Run 1: start and stop.** Dashboard, **Start run**; on the Engine screen the item is selected. Start. When the first worker lines appear in the log, select **Stop**. Expected: status stopped within about 60 seconds, after the current step or by force.
- [ ] **E2 Reset.** Expected: status idle; the run is in the history as stopped.
- [ ] **E3 A gate that cannot run.** Settings, Gates: change the command of `pytest` to the line below and save.

```text
/no/such/program {targets}
```

- [ ] **E4 Run 2: start.** Expected while it runs: a badge on Engine, a live log, the iteration; **Run tests** on Tests is disabled; in Settings, Roles, worker and reviewer cannot be changed.
- [ ] **E5 GUI restart during the run (V-03).** Stop the GUI with Ctrl-C in its terminal and start it again with `ai/webui/start`. Expected: the Engine screen shows the same run as running, with its log; the run goes on.
- [ ] **E6 BLOCKED.** Expected at the end of the worker phase: BLOCKED with "Gate could not run: pytest", the stage to return to, and a line in Waiting for you.
- [ ] **E7 Ask planner about this run.** Expected: the planner names the gate command as the cause.
- [ ] **E8 Correct the gate.** Settings, Gates: enter the command of C1 again and save. Engine: **Reset**.
- [ ] **E9 Run 3: ship.** Start the run again. Expected: gates syntax, pytest and reviewer per iteration; SHIP. If the run ends in another way, tell the planner before you continue.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Tests, Acceptance and Git

- [ ] **T1 Targeted test.** Tests: the item, target `venv`, level `targeted`. Expected: `tests/test_readme_options.py` is prefilled. **Run tests**. Expected: live output and pass.
- [ ] **T2 Full suite.** **Next level**, then run. Expected: pass with counts.
- [ ] **T3 Result document.** **Propose result document (T05)**. Expected: a proposal with the counts of T2. Accept it.
- [ ] **T4 Review the result.** Engine, **Review changes in git**. Expected: only `README.md`, `tests/test_readme_options.py` and files in `ai/`. Read the README table.
- [ ] **T5 Commit and push.** Git: tick `README.md`, the test file and the item's documents; **Draft message with planner**; accept; then **Push**. Expected: the history shows the commit as pushed.
- [ ] **T6 Accept.** Work items, **Review and approve** for the accept stage. Expected: the card shows the engine result and the latest test run. Approve. Expected: the item is complete and its row is gone from the Task register.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Audits

- [ ] **A1 Start an ad-hoc audit.** Audits, **Start ad-hoc audit**, target: the work item of Section 5.0. Expected: the planner proposes an index. Accept it only if it has at most two entries; otherwise reject it with `Limit the index to tests/test_readme_options.py.`
- [ ] **A2 The run.** Expected: an engine run with the audit recipes. At SHIP a new report is in the list. A finding of severity unknown is no error: the text had another format.
- [ ] **A3 Dispositions.** **Ask planner about this audit** and accept its suggestions, or choose **No action** with a reason for each finding. Expected: **Close audit** becomes available only after the last one.
- [ ] **A4 Close audit.** Expected: the report moves to `closed/`. Then **Reset** on the Engine screen, so that no audit index is left.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Planner and Provider

- [ ] **N1 Sampling fields (OQ-02).** New session on `mistral/mistral-medium-3.5`. In the chat drawer set temperature 0.3, top_p 0.9, presence penalty 0.1, frequency penalty 0.1 and max tokens 200. Send `Reply with one sentence.` Expected: a reply without an error. If the provider rejects a field, note its name: that is a defect.
- [ ] **N2 Session functions.** Archive this session, show **Archived**, restore it, archive it again and delete it permanently.
- [ ] **N3 No provider (V-07).** Tell the planner that you are at this step. Stop the GUI with Ctrl-C and quit oMLX. The planner changes `api_key_keychain` to a name that does not exist. Start the GUI again.
- [ ] **N4 The GUI without a provider.** Expected: Dashboard, Waiting for you, Work items, Task register, Git and **Summarise the project** work; the Planner card and the Model tab name the problem without a key; nothing hangs.
- [ ] **N5 Restore.** Stop the GUI, start oMLX, the planner restores the name, start the GUI. Expected: the planner answers again.
- [ ] **N6 Render to trace.** Settings, Stored data: render the completed session of the work item. Expected: a file in `ai/workspace/trace/`; the original session is gone.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Device Test

The device is the Raspberry Pi of solax-modbus (V-08, requirements v1.3; operator decision 2026-12-23). The check uses two folders of its own in the home folder of the user `admin` on the Pi. The installed monitor in `/opt/solax-monitor` and its service are not touched. The login `admin@solax-modbus.local` works without a password question (checked by the operator 2026-12-23, Python 3.13.5).

- [ ] **D1 Connection without a password.** Expected: the host name and the Python version, no question. If it asks for a password or fails, tell the planner.

```zsh
ssh -o BatchMode=yes admin@solax-modbus.local 'hostname; python3 --version'
```

- [ ] **D2 Test environment on the Pi, once.** Expected: `ready`. On a Pi Zero this can take several minutes.

```zsh
ssh admin@solax-modbus.local 'mkdir -p aigo-live-check && python3 -m venv aigo-live-check-venv && aigo-live-check-venv/bin/pip install -q "pymodbus>=3.11.0,<4.0.0" "pytest>=7.0.0" "pytest-asyncio>=0.21.0" && echo ready'
```

- [ ] **D3 Settings.** Tab Access: add the readable path `tmp` and the log pattern `tmp/*.log`. Tab Testing: add a target with name `pi`, location `Raspberry Pi of solax-modbus`, level `system` and these commands. Save.

Prepare:

```text
scp -o BatchMode=yes -qr src tests pyproject.toml README.md admin@solax-modbus.local:aigo-live-check/
```

Run:

```text
ssh -o BatchMode=yes admin@solax-modbus.local 'cd aigo-live-check && ../aigo-live-check-venv/bin/python -m pytest -q {targets} > device-test.log 2>&1; rc=$?; cat device-test.log; exit $rc'
```

Collect:

```text
scp -o BatchMode=yes admin@solax-modbus.local:aigo-live-check/device-test.log tmp/solax-device-test.log
```

- [ ] **D4 Test run on the device.** Tests: target `pi`, level `system`, Targets:

```text
tests/test_readme_options.py
tests/test_cli_quiet.py
```

Expected: the output shows the three commands in the order prepare, run, collect; pass with counts.

- [ ] **D5 Collected log.** Logs. Expected: `tmp/solax-device-test.log` is listed and holds the output of D4. Then **Collect from** `pi`. Expected: it runs without an error and the file has a new time.
- [ ] **D6 Remove the test folders on the Pi.** It deletes only the two folders of D2 and D4.

```zsh
ssh admin@solax-modbus.local 'rm -r aigo-live-check aigo-live-check-venv && echo removed'
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Key Scan and Clean-up

- [ ] **K1 The key is readable for the scan.** Only its length is shown. Expected: a number greater than 20. A smaller number makes K2 worthless.

```zsh
security find-generic-password -s ai-go-mistral -w | wc -c
```

- [ ] **K2 Key scan (V-06).** Expected: no file name, then `scan done`.

```zsh
cd /Users/williamwatson/Documents/GitHub/solax-modbus
grep -rlF -f <(security find-generic-password -s ai-go-mistral -w) ai README.md src tests tmp
echo "scan done"
```

- [ ] **K3 Clean-up.** Stop the GUI. Expected: only changes that belong to the check, for example `ai/config.yaml` and the audit and trace files. Send the output to the planner, who gives the commit command.

```zsh
cd /Users/williamwatson/Documents/GitHub/solax-modbus
git fetch origin && git pull --ff-only origin main
git status -sb
git diff ai/config.yaml
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Results

| Step | Result |
|---|---|
| P1–P5 | |
| C1–C6 | |
| S1–S14 | |
| W1–W9 | |
| E1–E9 | |
| T1–T6 | |
| A1–A4 | |
| N1–N6 | |
| D1–D6 | |
| K1–K3 | |

[Return to Table of Contents](#table-of-contents)

---

## References

No external sources were used.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial checklist for the combined RC1 live check |
| 1.1 | 2026-12-23 | §1.0: start condition with change-0c72a526, met |

---

Copyright (c) 2026 William Watson. MIT License.
