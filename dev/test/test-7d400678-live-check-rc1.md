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
- [13.0 Short Check After the Corrections](#130-short-check-after-the-corrections)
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

- [ ] **P2 Propagate.** Expected: the preview lists framework files and two relocations to `ai-local/`: `dashboard-alerts.md` (project content; an old output of Overwatch) and `webui/src/overwatch.py` (retired framework file). Send the preview to the planner if it lists any other relocation; otherwise answer `y`.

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
| P1–P5 | Passed 2026-12-23. solax-modbus commit 49a7ebc; governance 12.19 |
| C1–C6 | Passed 2026-12-23. `ai/config.yaml` has only the entered values, comments kept. Observation LC7-01: the Release tab needs a local clone of the framework; the operator wants the check and the update from the GitHub repository, as the first change after RC1 (`dev/task.md`) |
| S1–S14 | Passed 2026-12-23. The operator confirmed a tip in Safari (S7). Checked by the planner in the built-in browser of the Claude app (1280 × 900) against a rendering of the mockup; all screens, tabs and controls are present. Observations LC7-02 to LC7-07 |
| W1–W9 | Passed 2026-12-23 (session new-5644c40f; issue p-f2350cb4, work item d730f0ad; change p-0b0605c6 rejected, p-caa8e671 accepted, committed as 2bdedd1 and approved; prompt p-faa61b87 accepted at the second attempt and approved; while the row was deferred, no **Start run** was offered). Observations LC7-08 to LC7-10 |
| E1–E9 | Passed 2026-12-24 (run 1: engine_20261223-162541, stopped in iteration 1; the role change was refused during run 3). Run 2 (engine_20261223-162953) ended as BLOCKED for another reason than planned: the worker tried three times to write helper files outside its write scope, because the prompt did not say that it cannot run programs. **Ask planner about this run** named this cause. The prompt was revised (p-0ac209b6); **Start run** was offered again only after the new approval. Run 3 (engine_20261223-163619) ended as BLOCKED with "Gate could not run: pytest", and the planner named the gate command as the cause. Run 4 (engine_20261223-164722, E9): Devstral 8Bit as worker and reviewer; the pytest gate failed in iterations 1 to 3 because of errors in the new test, the reviewer did not name the main cause, and the operator stopped the run. E9 passed with `mistral-medium-3.5` in both roles (engine_20261224-085454): iteration 1 pytest FAIL and REVISE, iteration 2 SHIP. Two requests to Mistral took about 300 seconds; the second one timed out and was repeated by the engine. The roles were set back to Devstral 8Bit. Observations LC7-11 and LC7-12 |
| T1–T6 | T1 to T4 passed 2026-12-24 (targeted t-81444b7e: 1 passed; full suite t-a2a3ba9c: 30 passed; result p-ef8f83e6 rejected, p-d3ee471e accepted). T5 passed (commit ed45e5e, six files, pushed). T6 passed except the register row: the item is complete (approval commit 822ff56), but the row stays in the Task register. Commit, push and approval were done by the planner in the built-in browser with the operator's authorisation of 2026-12-24 09:48. Observations LC7-08, LC7-14 and LC7-15 |
| A1–A4 | A1 and A2 passed 2026-12-24 (p-d3bed8a0, two entries; engine_20261224-095116, SHIP in iteration 2, no findings). A3: the new report has no findings, so **Close audit** is available at once; dispositions were checked with the older report audit-3e4f5a6b instead: F-1 (the title of the report, not a finding) got "no action", refused without a reason and recorded with one, and **Close audit** stays disabled while other findings are open. Suggestions of the planner: p-9f016cd4 (64 findings, 63 of them as tasks) was rejected with a reason, and the reason reached the planner; p-ee7e3859 (F-8 without action, F-63 as a task) was accepted, and the report and `ai/task.md` hold exactly these entries. A3 passed. A4 passed: the report and its index are in `closed/`, and after **Reset** the state is idle and no audit index is left. Observations LC7-18 and LC7-20 |
| N1–N6 | N1 passed 2026-12-24: the Mistral API accepts temperature, top_p, presence_penalty, frequency_penalty and max_tokens (session new-065ac46c, profile Custom Parameters). N6: **Render to trace** was offered only after the planner had closed the four documents of d730f0ad by hand (P00.14.4); then the register row was removed and the item was hidden as well (see LC7-15). N6 passed: `ai/workspace/trace/session-d730f0ad.md` is written and the original session is gone. N2 passed: archive, restore, archive and permanent deletion are in the Activity list, and the session file is gone. N3 and N4 passed with both providers off: all eleven screens were drawn within 0.6 seconds, the project summary was written, and Settings, the model list and the Model tab name the causes without a key. N5 passed: both providers are ready again and the planner on `mistral-medium-3.5` answered. Observations LC7-17 and LC7-19 |
| D1–D6 | Passed 2026-12-24 (Python 3.13.5 on the Pi; D3: only the new values are in `ai/config.yaml`, comments kept; D4: t-2ffbd3ba, prepare, run and collect in this order, 4 passed; D5: the log is listed with the output of D4, and **Collect from pi** renewed the file; D6: `removed`). The target `pi` stays in `ai/config.yaml`; it needs D2 again before its next use. Observation LC7-21 |
| K1–K3 | Passed 2026-12-24 (K1: 46 characters with the line end; K2: no file; K3: commit e7eecf0, 14 files, made and pushed by the planner on the Git screen; working tree clean) |

### 12.1 Observations

LC7-08 and LC7-09 are assessed as defects of medium severity: in the normal workflow a document can be written to a separate work item (LC7-08), and a session can refuse every further message (LC7-09). They are to be corrected before the release (`dev/README.md` §7.0 item 2). LC7-15 is a requirement that is not met (FR-10-02) and LC7-18 refuses a valid write of an audit run; both are corrected with change-78bead3c, together with LC7-20: according to the code (`services/items.py`, `approval_stages`), the SHIP of an audit run counts as the SHIP of the implementation, so an item with a BLOCKED loop run could be accepted after an audit of it. The others are not assessed as defects that block the release; for LC7-06 the operator decided on 2026-12-23 to keep the behaviour and to correct the wording of CON-06 and of the Access tab.

| Id | Screen | Observation |
|---|---|---|
| LC7-01 | Settings, Release | The check needs a local clone of the framework; replaced after RC1 (`dev/task.md`) |
| LC7-02 | Header | In a very narrow window (about 375 px) the texts of the title bar overlap |
| LC7-03 | Logs, Audits | The label "Follow" stands apart from its check box, and "Auditor" at the end of the line above its field |
| LC7-04 | Work items | With "Show closed", items closed before the approval register existed show "You: approve change" or "approve prompt". The stage filter counts closed items also while they are hidden (20 against 3 rows). The note "Closed (complete) items are hidden" does not fit complete items whose documents are still open |
| LC7-05 | Settings, Git, Documents | Long gate command cut off in a narrow field; commit ids in the history wrap; the search placeholder is cut off |
| LC7-06 | Settings, Access; chat | With no readable path outside `ai/`, the planner read `README.md` and `src/solax_modbus/main.py` through its MCP file server, whose allowed folder is the project. The guide limits the Access tab to Logs and ad-hoc audits, but CON-06 says that the GUI reads outside `ai/` only the listed paths. The text read goes to the planner's model provider |
| LC7-07 | Dashboard | "1 uncommitted changes" |
| LC7-08 | Work items, Write with planner; Documents | In the session linked to d730f0ad the planner proposed the change without a UUID (p-0b0605c6). The request sent by the GUI does not name the UUID, and the validation accepts a missing UUID in a linked session. The GUI showed "new work item". According to the code (`services/writer.py`, `apply_locked`), Accept would have written the change under a new UUID, apart from its issue; this was not tried. After a rejection that named the UUID, the next proposal was correct. On 2026-12-24 the same happened with the test result (p-ef8f83e6), although the request text named d730f0ad; the text of the request alone is therefore not sufficient |
| LC7-09 | Chat | At the tool round limit (8) the planner answered with 816 tokens but without text. The GUI stored an empty reply and showed no notice. The next message failed with error 400 of the Mistral API ("Assistant message must have either content or tool_calls"). The empty reply stays in the history that is sent, so further messages would fail too. Cause according to the code (`chat/runner.py`): tool calls in the final round are discarded, and the reply is stored although its text is empty. Way out: **Edit** on the earlier message. **Delete** and the other actions with a confirmation dialog do not work in the built-in browser of the Claude app, which suppresses these dialogs; they are done in Safari |
| LC7-10 | Chat, propose_document | The first request for the prompt document was refused seven times. From the third attempt on, only `summary` was missing. The message "summary: required, one line saying why" does not say that `summary` is an argument of the tool itself. With this information the proposal was correct |
| LC7-11 | Work items | After the revision of an approved prompt the next action is "You: approve prompt", but the stage chip still shows prompt as done and implement as current. The role fields in Settings stay operable during a run although the text says that they cannot be changed; the refusal comes only with **Save** |
| LC7-12 | Engine, Run history | A run that was stopped by force (engine_20261223-164722) has the outcome "rc=null" instead of "stopped". Operator: the history is getting long; the newest entry should be at the top. The table is sorted newest first, but it stands below the log at the end of the screen and shows all runs |
| LC7-13 | Chat, session list | Operator: only the sessions should scroll; the label, **New session**, **Archived** and the search field should stay in place. They scroll away with the list |
| LC7-14 | Tests, Propose result document | The request to the planner does not contain the time of the test run. The planner entered an invented time (2026-12-23 16:45 for a run on 2026-12-24 09:09) and an unconfirmed Python version |
| LC7-15 | Task register | After the acceptance of d730f0ad its row stays as `Active`. FR-10-02 and the text on the screen say that a row is removed when its work item is accepted. The code (`services/tasks.py`, `_apply_facts`) removes it only when all documents of the item are in `closed/`, and the GUI has no function that closes them. For the same reason the session of the accepted item counts as "open" in Settings, Stored data, and **Render to trace** is not offered (FR-13-05) |
| LC7-16 | Engine, status card | After the roles were changed in Settings, the card of the finished run shows the new worker and reviewer, not the models that the run used. The run history shows the right ones |
| LC7-17 | Chat, settings drawer | With "Custom Parameters" selected in the composer but not yet used in a message, **Save** in the drawer sets the selection back to the profile of the session without a notice. The next message was sent with the standard profile, so the saved values had no effect. After a second selection they were used |
| LC7-18 | Engine, audit run | The protection of `ai/state/audit-report.md` against lost findings (`orchestrator.py`, `_validate_audit_report_write`) does not take the argument `append` of the tool `create` into account. A real append was refused twice as an overwrite (engine_20261224-095116, iteration 1). The file then held only `---` without a line end, so the suggested way with `edit` failed as well. The reviewer noticed the missing entry (REVISE) |
| LC7-19 | Dashboard, Planner card | With an unreadable Keychain item the card shows the model and the provider, but not that the provider is not usable. Settings, Providers and the model list name the cause |
| LC7-20 | Engine | After the audit run the screen shows "SHIP. Stage accept awaits operator approval." with **Review and accept**, although an audit has no accept stage and the work item was already accepted |
| LC7-21 | Tests | The preview of the commands shows `{targets}` instead of the entered paths when it is part of a longer argument, as in an ssh command. The run itself uses the paths |

[Return to Table of Contents](#table-of-contents)

---

## 13.0 Short Check After the Corrections

Confirms change-78bead3c and change-69f29917 in use. Start condition: both changes audited, the suite passed on macOS. The planner works in the built-in browser; the operator does the steps in the Terminal.

- [ ] **R1 Propagate (operator).** Expected in the preview: `move ai-local/ -> ai/deprecated/ (quarantine folder)`, the note that the entry `ai-local/` in `.gitignore` is no longer needed, framework files, governance source 12.20 and target 12.19, no other relocation. After the run: `ai-local/` is gone, its files and its log are in `ai/deprecated/`, and `git status` shows nothing of that folder.
- [ ] **R2 Second run (operator).** The same command again. Expected: "Target is up to date."
- [ ] **R3 Commit the propagation; start the GUI (operator).** The entry `ai-local/` is taken out of `.gitignore`.
- [ ] **R4 Screens (FR-06, FR-07).** Engine: at most ten runs and **Show all runs**. Chat: only the list of sessions scrolls. Tests: the preview for target `pi` shows an entered path in the ssh command. Settings, Access: the text limits the paths to Logs and ad-hoc audits.
- [ ] **R5 Work item (FR-01).** A small new work item up to the approved prompt, each document written in the item's session. Expected: every document has the item's UUID, also when the planner leaves it out.
- [ ] **R6 Audit before the first loop run (FR-04, FR-05).** An ad-hoc audit of the item with one entry in the index. Expected: the entry is in the report, no valid append is refused, and after SHIP the Engine screen offers no **Review and accept**.
- [ ] **R7 Loop run and acceptance (FR-03, FR-05).** Run to SHIP. Expected: **Review and accept** is offered. After the acceptance the register row is gone, and **Render to trace** is available for the session.
- [ ] **R8 Reply without an answer (FR-02).** A new session with a task that needs more tool rounds than the limit. Expected: a notice with the reason; the next message is answered.
- [ ] **R9 Clean-up.** Close the item's documents, Reset, commit, key scan as in K1 and K2.

| Step | Result |
|---|---|
| Start condition | Met 2026-12-26: both audits done; suite on macOS (Python 3.11.14, bash 3.2.57) 3222 passed. In the run before, one test failed: `test_q4_migrate_layout_refusals` with the obstacle `name` (3221 passed). It did not fail again in 22 further runs of this test on the same Mac. The cause is not known, because the message was not kept; the script is not used in this check |
| R1–R3 | Passed 2026-12-26 (solax-modbus commit 2a3bb4d; the second run said "Target is up to date"). The content of `ai-local/` and its log are in `ai/deprecated/`, with one new row in the log |
| R4 | Passed 2026-12-26 (10 of 22 runs shown, all on request) |
| R5 | Passed 2026-12-26 (work item a8a958f2). The planner was told to leave out the UUID: the change (p-8155f5f6) and the prompt (p-59e1b330) were assigned to the item. The test result (p-0efcb4e2), asked for with the GUI's own request, belongs to the item too. The request for the result holds the start and end time of the test run |
| R6 | Passed. Audit before the first loop run 2026-12-26 (engine_20261226-140943): SHIP, no **Review and accept**, the item stays at implement. The report was empty at its only append, so the protection was checked with a second audit of two entries on 2026-12-27 (engine_20261227-115741): the append to a report with content was accepted and both entries are in the report. After this audit **Review and accept** was offered, because the latest loop run had ended SHIPPED. The index needs readable paths or deliverables of the item; `tests` was a readable path during the check only |
| R7 | Passed 2026-12-27 (engine_20261227-115503, `mistral-medium-3.5` in both roles, SHIP in iteration 1; full suite 33 passed; commit 0ef1df5, approval 38e3165). The register row is gone, and **Render to trace** is available while the documents are open |
| R8 | Passed 2026-12-26. At the limit of 8 tool rounds the notice "No answer: the planner asked for another tool call after the limit of 8 tool rounds. Send a message to continue." appears, and the next message was answered |
| R9 | Passed 2026-12-28 (key scan: 46 characters with the line end, no file; the documents of a8a958f2 and its two audits are in `closed/`, seven audit findings without action and with a reason; engine state reset; `ai/config.yaml` unchanged) |

Observation LC7-22 (not assessed as a defect that blocks the release; older than both changes): the reviewer Devstral wrote its decision three times as `### Decision: SHIP` or `**Final Verdict**: SHIP`. `orchestrator.py` (`_normalize_verdict`) accepts a line that holds only the verdict or a message that starts with it, so these counted as REVISE and cost one or two more iterations per run. No unfinished work can pass because of it.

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
| 1.2 | 2026-12-23 | §2.0: P2 names the two expected relocations; P3 also commits `ai-local/` |
| 1.3 | 2026-12-23 | §12.0: results of P1 to W3; §12.1 Observations |
| 1.4 | 2026-12-24 | §12.0: results of all steps, check complete; §12.1: LC7-08 to LC7-21, assessment |
| 1.5 | 2026-12-26 | §2.0 P3: `ai-local/` is not committed (governance P10.2, P10.6; report-a2b5b289 Finding 1). The run of 2026-12-23 had committed it in solax-modbus 49a7ebc; it is taken out of the repository there |
| 1.6 | 2026-12-26 | §13.0: short check of change-78bead3c and change-69f29917 |
| 1.7 | 2026-12-27 | §13.0: results of R1 to R8; observation LC7-22 |
| 1.8 | 2026-12-28 | §13.0: R9, check complete |

---

Copyright (c) 2026 William Watson. MIT License.
