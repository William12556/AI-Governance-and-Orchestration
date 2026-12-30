Created: 2026 December 21

# Web GUI — Operator Guide

---

## Table of Contents

- [1.0 Overview](#10-overview)
- [2.0 Starting and Stopping the GUI](#20-starting-and-stopping-the-gui)
- [3.0 Layout](#30-layout)
- [4.0 Dashboard](#40-dashboard)
- [5.0 Work Items](#50-work-items)
- [6.0 Documents](#60-documents)
- [7.0 Task Register](#70-task-register)
- [8.0 Engine](#80-engine)
- [9.0 Tests](#90-tests)
- [10.0 Audits](#100-audits)
- [11.0 Logs](#110-logs)
- [12.0 Git](#120-git)
- [13.0 Settings](#130-settings)
- [14.0 Help](#140-help)
- [15.0 Sessions](#150-sessions)
- [16.0 Example Requests](#160-example-requests)
- [17.0 Troubleshooting](#170-troubleshooting)
- [Version History](#version-history)

---

## 1.0 Overview

The web GUI is the operator console of one downstream project. It runs on your computer, serves a page in your browser and works on the files of the project it was started in. It shows the state of the project's work items, documents, engine runs, tests, logs and git, and it hosts the planner chat.

Three roles take part:

- **You, the operator,** make every decision: you approve stages, accept or reject proposals, start and stop engine runs, run tests and commit.
- **The planner** is the chat model. It reads the project with read-only tools and proposes documents, revisions, commit messages and assessments. A proposal changes no file until you accept it.
- **The engine** runs the worker and reviewer loop that implements an approved prompt. It runs as a separate process and keeps running when the GUI stops.

The stages, document kinds, statuses and gates come from the project's governance model (`ai/governance/<name>/manifest.yaml`). This guide uses the software-engineering model's terms: the stages issue, change, prompt, implement and accept.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Starting and Stopping the GUI

Start the GUI from the project root:

```bash
ai/webui/start
```

- The command runs in the foreground, prints the address and opens the browser. `ai/webui/start --no-browser` prints the address only.
- The Python interpreter is `$AIGO_PYTHON` if set, else `webui.python` in `ai/config.yaml`, else `python3`. It needs the packages of `ai/webui/requirements.txt`.
- The GUI listens on `127.0.0.1` at `webui.port` of `ai/config.yaml`. If the port is taken, it uses the next free port and prints that address.
- The printed address carries a one-time token. Open that address; the browser then keeps a session cookie. A page opened without the token is refused.

Stop the GUI with Ctrl-C in its terminal. Engine runs continue; on the next start the GUI shows the current run state.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Layout

- **Header:** the governance model and version, the project name, the address, and the layout switch: **Over/under** puts the chat below the screen, **Side by side** puts it on the right.
- **Navigation:** the screens in a fixed order. Select one to show it in the context panel. A badge shows what waits: decisions (Dashboard), approvals (Work items), pending proposals (Documents), a running, blocked or shipped run (Engine), an active test run (Tests) and changed files (Git).
- **Context panel:** the active screen. Each screen's title has a help button **?** that opens this guide at the screen's section in the Help screen.
- **Chat region:** the planner chat with its sessions list (§15.0). **Hide** collapses it, **Chat** opens it again; in Over/under the divider above it sets its height. The GUI remembers the layout, the divider position and whether the chat is open.
- **Tips:** controls, status chips and stage names, in the screens, the title bar and the chat, show a short explanation when the pointer rests on them. Tips are switched off and on in the Help screen (**Show mouse-over tips**) or in Settings, tab Web GUI; the choice is kept by the browser.

Screens update when project files, the engine state or the configuration change, without a reload. A screen does not redraw while you are typing or selecting in it; it catches up afterwards.

When the planner proposes a document while you watch its session, the proposal opens in Documents as soon as the reply ends. Your screen stays when you have typed text in it or are using it; the line "New proposal: use Show in Documents." then stands below the card. The text in the chat's message field is never changed.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Dashboard

The Dashboard is the starting point.

- **Engine card:** the engine's state as a chip (idle, running, SHIP, BLOCKED, stopped, ended), the prompt and iteration of the current run. **Open engine**, or selecting the card, opens the Engine screen.
- **Engine context budget card:** the share of the context window the last run reported, with a bar. A notice appears at 80 % or more.
- **Git card:** the branch, the number of changed files and of commits not pushed. **Open git**, or selecting the card, opens the Git screen. "Not a git repository" or "Git unavailable" explains when no counts can be read.
- **Planner card:** the model the planner chat uses by default, its provider and, for an oMLX provider, whether the model is loaded. **Summarise the project** posts a summary to the Project session: open work items, what waits for you, the engine and git. The GUI computes it from the project files without a model, so it works without a provider too; the planner receives the latest summary with your next message.
- **Waiting for you:** every decision only you can make, one row each with one button: approvals (**Review and approve**), open reviews (**Open review**), pending proposals of documents, commit messages, task register entries, dispositions and audit indexes (**Open proposal**), audits that need dispositions or can be closed (**Open audit**), items ready to run (**Start run**), a BLOCKED or stopped run (**Open engine**), a rejected push or stopped rebase, uncommitted changes and unpushed commits (**Open git**). The count is shown in the heading and in the navigation. **Start run** opens the Engine screen with the item selected; the run starts there.
- **Pipeline:** the number of work items in each stage, then complete. Select a count to open Work items filtered to that stage.
- **Notices:** information that needs no decision, such as a context budget of 80 % or more, items inactive for 7 days, a document whose status leaves its stage incomplete, or a planner, worker or reviewer model that is not loaded. Lines that begin with "Compliance" are findings of the governance linter on the open documents.
- **Activity:** the last 12 actions made in the GUI with their time, newest first. The list starts empty with each start of the GUI and names no message text.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Work Items

A work item is one unit of governed work, identified by an 8-hex UUID that every one of its documents carries in its file name.

- **Search** filters by UUID or title. **Stage** shows only the items whose current stage is the one chosen (with the number of items per stage). **Show closed** also lists items whose documents are all closed.
- **New work item** opens a new planner session, in which the planner drafts the first document with you.
- The table lists UUID, title, the stage chips (done ✓, current, pending), the next action (who acts next and what), the item's planner session (messages and last use) and the last activity. Items without activity for 7 days are marked. Items are sorted by current stage, then by last activity.
- Select a row to open the **details** below the table (the divider between them can be dragged):
  - **Planner session** opens the item's chat session.
  - The stage table lists each stage of the item's path with its owner, its evidence document or gates, its state and its actions: **Open** shows an existing document in Documents and the item's session in the chat; **Write with planner**, for a missing document, opens the item's session and asks the planner for a draft (disabled while an earlier stage is current); **Review and approve** when a stage waits for your approval; **Start run** or **Open engine** for the loop stage. A paused item names the row to resume instead.
  - **Documents:** every document of the item with its status; a path opens it in Documents.
  - **Related:** other files of the workspace that carry the item's UUID, such as reports and trace files. **Open** shows the document, or its text, read-only.
  - **Anomalies:** inconsistencies the stage report found.
  - **Engine runs:** the item's runs with date and result; a run opens in the Engine screen with its gates and log.
  - **Audit reports:** reports in `ai/workspace/audit/` and `closed/` whose file name carries the UUID; a report opens in Audits, an audit index in Documents.
  - **Test runs:** the item's test runs with date and counts; a run opens in the Tests screen with its output.

**Review and approve** opens a review card in the item's planner session. The planner assesses the evidence; you approve on the card, which records the approval with `approve.py`. Nothing is approved in the Work items screen itself.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Documents

The Documents screen lists the governance documents of the kinds the governance model declares (issue, change, prompt, test, result, audit).

- **Search** by UUID, title or path; **Kind** filters by document kind; **Show closed** also lists documents in `closed/` folders.
- Each row shows the UUID, kind, title, status chip and path. Select a row to read the document below: its fields, with generated fields marked, and each group as a collapsible section.
- **Proposals:** a new document proposed by the planner is listed as **Proposed** above the documents; a proposed revision of a group is shown next to the current group. A proposal opens here by itself when the planner's reply ends (§3.0), or with **Show in Documents** on its card in the chat. Each proposal has **Accept** (the GUI writes the file after a linter check), **Edit** (change the YAML, then **Save**) and **Reject** (with a reason for the planner, **Send rejection**).
- **Ask planner to revise** on a group of an open document sends your note to the item's planner session (**Send to planner**); the planner answers with a proposal.
- **Edit directly** changes a group yourself. It is the fallback when no model is available. A saved change that touches an approved stage resets its approval.
- Closed documents are read-only.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Task Register

The Task register lists the project's planned and open work, the rows of `ai/task.md`.

- The table has the columns of `ai/task.md` (ID, Item, Status, References) and an **Actions** column that is not written to the file. The UUID of a work item opens its details in Work items.
- Facts are set automatically: a new row starts as `Open — not raised`; a row whose work item is in progress is `Active`; a row is removed when its work item is finished: its acceptance is approved, or all its documents are closed. The documents of an accepted item may still be open.
- Decisions are actions offered only where the governance model allows them: **Plan**, **Defer**, **Park**, **Drop**, **Start work item** and **Resume**. Defer, Park and Drop ask for a reason; Drop removes the row after a confirmation.
- **Start work item** opens a new planner session for the row. The row is linked to the work item when you accept the first document that session proposes.
- A deferred or parked work item cannot be run by the engine; its documents can still be written and approved.
- **Add** takes a row in your own words; **Ask planner to word it** asks the planner for a proposal, which you accept in the chat.
- Without task register rules in the governance model the table is read-only.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Engine

- **Current run:** the engine's state, the task and iteration of the run.
- **Start run:** choose a work item whose loop stage is ready (paused items are not offered; **Start run** on the Dashboard or in Work items has chosen it already) and, if needed, worker and reviewer models for this run only; the defaults come from Settings. **Start run** starts the loop as a separate process.
- **Stop** asks the run to stop at its next check point; after 60 seconds without stopping it is ended. **Reset** clears the engine state (`orchestrator.py --mode reset`); it is not offered while a run is in progress.
- **Left-over audit index:** when `audit-index.md` of an earlier audit is still in the engine state, a note next to the buttons says that a run now uses the audit recipes, and **Start run** asks first. Use **Reset** before a normal run.
- **Outcome:** on SHIP, while the item's acceptance awaits your approval, **Review and accept** opens the acceptance review in the item's planner session and **Review changes in git** opens the Git screen. On BLOCKED, the content of `BLOCKED.md` is shown with **Return to stage** and the stage to return to. The SHIP of an audit run is no evidence for acceptance: after an audit, acceptance is offered only when the item's latest loop run shipped. A blocked audit run offers no **Return to stage**.
- **Gates:** one row per iteration, one column per gate. The columns are the gates of the governance model's loop stage in manifest order, then any other gate found in the log. A gate line that cannot be read is shown as unknown.
- **Log:** the run log, live, filtered by **All**, **Worker**, **Reviewer** or **Gates**; **Follow** keeps the newest line in view.
- **Ask planner about this run** sends the gate results and the log tail to the item's planner session.
- **Run history:** the ten newest runs; the button "Show all runs" below them lists the others too, "Show the newest 10" shortens the list again, and a selected older run stays in it. Select a run to show its gates and log; **Back to current run** returns. A run that was ended by force is listed as stopped.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Tests

The operator testing guide `ai/governance/<name>/doc/guide-testing.md` explains test types, progressive validation and test targets.

- **Work item** selects the item whose tests are shown. Five steps are shown: test plan (T04), test code, run, result (T05) and outcome.
- **Write test plan with planner** asks the planner for a T04 proposal.
- **Target**, **Level** and **Targets** (test paths, one per line, prefilled from the item's prompt for a targeted run) define a run. A line may name one test by its node id, `<path>::<name>`, for example `tests/test_export.py::test_space`.
- **Run tests** runs the target's prepare, run and collect commands, **Cancel** stops it. A run is refused while an engine run is in progress.
- The output streams below the form; the newest 5000 lines are shown, and the first line counts the earlier ones. After a run: **Propose result document (T05)**, and after a failure **Create issue with planner** and **Ask planner about the failures**.
- **Test runs** lists the item's runs with target, level, status and counts. After a passing run, **Next level** selects the following validation level.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Audits

The Audits screen lists the audit reports of `ai/workspace/audit/` and its `closed/` folder and records your decision on each finding.

- **Start ad-hoc audit** takes a target (the whole project or a work item) and an auditor model. The planner proposes the audit index in the target's session; when you accept it, the audit runs as an engine run. The run writes in the engine state only; when it ends with SHIP, the engine copies its index and report to `ai/workspace/audit/`. The button is disabled while the engine is busy.
- The reports table shows class, target, status and the number of findings by severity. Select a report to see its findings.
- Every text below the Findings heading is listed, except a heading that has a subheading below it. Text in another format than the audit template appears as a finding of severity unknown and needs a disposition too; only a plain statement that there are no findings gives none. A heading that has neither text nor a subheading below it can hold a finding itself and is listed in the same way. A key that the YAML record of a T08 audit repeats is listed too, because only its last value is read.
- The engine's worker cannot write files in `ai/workspace/audit/`, whatever the task of the run; only a file that a T03 prompt names in `deliverable.files` is excepted. The records there come from the engine itself, the GUI or you.
- Each finding shows its severity, origin, location and text and receives one disposition: **Create issue with planner**, **Add to task register**, or **No action** with a reason.
- Only dispositions recorded by the GUI count. A dispositions block that was written into a report in another way is ignored, and a notice above the findings says so.
- **Ask planner about this audit** returns suggested dispositions, applied together after you accept them. The Dashboard lists an audit until every finding has a disposition and it is closed.
- **Close audit** is offered when every finding has a disposition; it moves the report and its index to `closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Logs

- The file list holds the engine logs and the files matching `webui.log_patterns` within the readable paths.
- The newest 10000 lines of a file are kept; the first line counts the earlier ones.
- **Filter lines** shows only the kept lines containing the text; **Follow** keeps the newest lines in view as the file grows.
- **Collect from** `<target>` runs a test target's collect command, for example to fetch logs from a device.
- **Ask planner about these lines** sends the filtered lines (at most 200) to the session chosen next to it: the Project session or a work item's session.

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Git

- Changes are grouped by work item, from the UUID in each path; other files form their own group. Select a file to see its diff.
- Tick the files to commit, write a message in Conventional Commits form or use **Draft message with planner**, then **Commit**. Only the ticked files are committed.
- **Fetch** updates the counts of commits ahead and behind; **Push** pushes the branch. A rejected push offers **Pull (rebase), then push**; a rebase stopped on a conflict offers **Continue rebase, then push** after you resolved the files, or **Abort rebase**.
- The history lists recent commits; chips mark approvals, commits from the remote and commits not pushed. Select a commit to see its message and diff in the diff card; selecting a file shows that file's diff again. The GUI runs no branch commands.

[Return to Table of Contents](#table-of-contents)

---

## 13.0 Settings

This screen shows and edits the project's settings in `ai/config.yaml`. `ai/config.yaml` can still be edited by hand.

**Draft and Save**

- The tabs Roles, Gates, Loop, Access, Testing and Web GUI edit one draft. It is kept when you change the tab or the screen, not when you reload the page.
- **Save** checks all values together and writes the file once, or lists every error with its tab and writes nothing. **Discard** drops the draft.
- A role, the planner or the framework path that you did not change does not stop **Save** when its provider, model or folder is not available; the reason then appears under "Saved. Please check:".
- Save changes only the lines of the changed values; comments and all other lines stay as they are.
- When the file changes outside the screen, the new values appear and your own changes are kept. Nothing is saved until you select **Save**.

**Tabs**

| Tab | Content | A change applies |
|---|---|---|
| Providers | Kind, endpoint, where the key comes from, and whether the provider answers. Display only; a key is never shown. | – |
| Roles | Models of the worker, the reviewer and the planner. Worker and reviewer cannot be changed while an engine run is in progress. | Worker and reviewer: next run. Planner: new sessions |
| Gates | The command of each gate of the governance model. An empty field uses the model's own command. | Next run |
| Loop | The limits of an engine run. An empty field shows what the engine uses without the key. | Next run |
| Access | Folders outside `ai/` that the Logs screen and ad-hoc audits may read, and the log patterns within them; see the paragraph below the table. | At once |
| Testing | The test targets of the Tests screen. | At once |
| Web GUI | Port, framework path and the tips switch, which is also on the Help screen. | Port: next start. Tips and framework path: at once |
| Stored data | The files of `ai/chat/`, and rendering to the trace. | – |
| Release | The installed governance version, the version of the clone at the framework path, and the update command. | – |
| Screens | The installed screens and their folders. | – |

A provider's key belongs in its key settings (`api_key_env` or `api_key_keychain`), never in its `base_url`.

The readable paths of the tab Access limit the Logs screen and ad-hoc audits. The planner reads files with the MCP servers of `ai/config.yaml`, as a rule in the whole project folder. Text that the planner reads goes to its model provider.

**Layouts that Save refuses**

Save does not guess. It refuses a change, names the key and writes nothing when the place in `ai/config.yaml` has one of these forms:

- a comment inside a list that would be rewritten;
- a parent key or a gate written in braces on one line (`loop: { ... }`);
- a text over several lines, an anchor, alias or merge key, a tab in the indentation, or a key that occurs twice.

Then edit the file by hand: make the change there, or write the entry with one key per line and save again. A field whose value has the wrong type is shown but cannot be edited; correct it in the file.

**Rendering to the trace**

- **Render to trace** writes a session as Markdown to `ai/workspace/trace/session-<uuid>.md` and then removes the original; a further session of the same work item gets `.2.md`, `.3.md` and so on. **Render all completed sessions to trace** does this for every session it can.
- A session can be rendered when its work item is finished (accepted, or all its documents closed), no reply is running, no proposal is pending and no review is open.
- Kept: the messages, tool calls, proposals and reviews with their outcome, and errors, each with its time. Left out: the planner's reasoning, the results of tool calls, statistics and deleted messages.
- Keys of the configured providers are replaced in the file. Other secrets typed into the chat are kept; read the file before you commit it.
- The file is not committed for you; commit it on the Git screen.

**Framework path and Release**

Set the framework path to a local clone of the framework, for example `~/src/AI-Governance-and-Orchestration`. **Check for release** compares its version with the installed one and shows the command to run in a terminal. The GUI does not update itself and uses no network for this; update the clone with `git pull` first.

[Return to Table of Contents](#table-of-contents)

---

## 14.0 Help

- The guide list shows the guides shipped in `ai/`: the governance model's (`ai/governance/<name>/doc/`), the engine's (`ai/engine/doc/`) and the GUI's (`ai/webui/doc/`). Select one to read it; links to other guides open them here, links to web pages open in a new tab.
- **Search** lists the sections of all guides that contain the text; select one to open the guide there.
- **Show mouse-over tips** switches the tips of all screens off and on.
- **Ask the planner** sends the text of the search field as a question to the Project session. The planner answers from the guides, which it reads with its read-only tools.

[Return to Table of Contents](#table-of-contents)

---

## 15.0 Sessions

The chat region holds planner sessions. Each session keeps its messages in `ai/chat/sessions/`.

- **Project session:** always present; for questions about the whole project and the GUI. It cannot be archived or deleted; **Start new** empties it and keeps the earlier conversation in the archived sessions.
- **Work item session:** one per work item, opened from Work items (**Planner session**), from review cards and from the screens' Ask planner actions. Its context includes the item's stage report, next action and engine result. **Write with planner** opens it with the request for a draft.
- **New session:** started with **New session** or **New work item**, for work that has no UUID yet. When you accept the first document it proposes, the work item exists.

Documents proposed in a work item session belong to that work item, also when the planner names no UUID; the card shows the UUID. Exception: another document of the kind that started the item, as a rule an issue, starts a new work item. A second document of another kind is refused; the planner then proposes a revision of the existing one.

Lifecycle: a session other than the Project session can be archived (**Archive**), a work item session once its work item is finished; the **Archived** toggle lists archived sessions, which are read-only until **Restore**; **Delete permanently** removes one. When a session grows beyond the model's context window, its oldest messages are summarised in the request; proposals and decisions are kept.

**Start new**, in the header of the Project session, asks for a confirmation. The conversation then becomes an archived session named `Project <date> <time>`, and the Project session is empty; its model, profile and tool rounds start with the defaults, without Custom Parameters. The button is not shown while a reply runs or when the session is empty. Start new is refused while a proposal is pending or a review is open: decide it first. A conversation that you restore with **Restore** is an ordinary session, not the Project session: when you accept its first document for new work, the session belongs to the work item that this creates.

Proposals: the planner proposes with its proposal tools; it never writes a file, approves or runs a command. A proposal card shows what would change and offers **Accept** and **Reject**; a document proposal also has **Show in Documents**, where you can edit it, and a commit proposal has **Edit message**. Accept runs the same checks as the Documents screen and writes the file; your decision reaches the planner with your next message.

Reviews: **Review and approve** opens a review card for a stage. The planner fills in its assessment; **Approve** on the card records your approval with `approve.py` and commits it. When documents of the stage are not committed, **Commit documents, then approve** asks the planner for the commit message first; without a planner model, **Commit and approve** uses the message shown.

The project summary is a card of the Project session with **Copy** only; it is not a message and cannot be edited or deleted.

The chat drawer (**Settings** in the chat) holds the session's settings: the model and its tab (planner, worker and reviewer models), profiles and the number of tool rounds.

[Return to Table of Contents](#table-of-contents)

---

## 16.0 Example Requests

Typical messages to the planner, in the session named:

1. Project session: "The export fails when the file name has a space. Raise an issue." The planner proposes a T06 issue in a new work item; accept it in the card or in Documents.
2. Work item session: "Write the change for this issue; keep the file format unchanged." The planner proposes a T07 change.
3. Work item session: "Revise the change's testing requirements to cover empty files." The planner proposes a revision of that group.
4. Work item session, after approving the change: "Write the prompt." The planner proposes a T03 prompt; approve it with Review and approve.
5. Engine screen, after a BLOCKED run: Ask planner about this run. The planner explains the failure and may propose a prompt revision before you return the item to the prompt stage.
6. Work item session: "Propose a test plan for this change." The planner proposes a T04 document.
7. Tests screen, after a failed run: Ask planner about the failures, then Create issue with planner for a new defect.
8. Git screen: Draft message with planner. The planner proposes a commit message for the ticked files; accept it to commit.
9. Work items, accept stage: Review and approve. The planner assesses the gates, test result and documents on the review card; you approve the acceptance.
10. Project session: "Which work items are waiting for me, and why?" The planner reads the stage report with its work_status tool.
11. Help screen: "How do I return a blocked item to the prompt stage?" with Ask the planner. The planner answers from this guide.

[Return to Table of Contents](#table-of-contents)

---

## 17.0 Troubleshooting

| Symptom | Cause and action |
|---|---|
| The page says forbidden or unauthorised | The address was opened without its token, or from another host name. Open the address the start command printed. |
| The start command reports a missing module | The interpreter lacks the GUI's packages. Install `ai/webui/requirements.txt` into the interpreter named by `webui.python`, or set `$AIGO_PYTHON`. |
| A screen shows "could not be loaded" with a manifest error | `ai/governance/<name>/manifest.yaml` is invalid; the message names the file and field. Fix the manifest or propagate the framework again. |
| The planner does not answer, or a model is marked unavailable | The provider is unreachable or the model is not loaded. Check the chat drawer's Model tab, load the model or choose another one. |
| A reply ends with "No answer: …" | Either the planner asked for another tool call after the limit of tool rounds, or the model returned an empty reply. Send a message to continue; the number of tool rounds is set in the chat drawer. |
| After Start new, the earlier conversation is neither in the session list nor under Archived, and the Project session shows no messages but still its old message count | The GUI was stopped while it moved the conversation. No message is lost; Settings, tab Stored data, lists the file with "The session is not in the session list". Stop the GUI, delete `ai/chat/sessions/index.json` and start the GUI: it builds the list again from the session files. The conversation is then under Archived as `Project <date> <time>`, or in the session list as `New session <date> <time>`. Until this is done, the Project session continues with its old settings. Sessions of work items show their UUID as title until you open them from Work items. |
| Start run is not offered for an item | The item's loop stage is not ready (a document or approval is missing), the item is paused in the task register, or a run is in progress. The Dashboard's Waiting for you and the item's next action name the missing step. |
| Run tests is disabled | An engine run is in progress, or another test run is running. |
| A stage stays awaiting approval after you approved | The approval was recorded for other file contents; a later edit reset it. Open Review and approve again. |
| Logs reports a readable path, the log archive or a file as "is or passes through a symbolic link"; Engine shows no log or run history, "(not a regular file; not read)" or no task name; Tests, an item's details or a review name no test run; Git shows no content of an untracked file | Links are not followed. This includes the run records and texts of the engine's state folder, the test run records in its folder `tests/` and the evidence of a run that the planner gets; if the folder itself is a link, only the status, the iteration and the exit code are shown. The engine follows no link in its state folder either: a linked `BLOCKED.md` blocks the run and a linked `STOP` stops it, without their text. Name the real folder in Settings, tab Access, or replace the link by the folder or file. |
| Push is rejected | The upstream has new commits. Use Pull (rebase), then push; resolve conflicts and continue. |
| Tips do not appear | Tips are switched off in the Help screen, or the help texts could not be loaded (see the browser's console). |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial document (change-9d647a8e FR-04; requirements-7d400678 DEP-08; dev/task.md R-08) |
| 1.1 | 2026-12-22 | §13.0: the delivered Settings screen; §3.0: tips switch in both places (change-3da86f31 FR-07) |
| 1.2 | 2026-12-22 | §5.0, §7.0, §10.0: the delivered screens; §8.0: left-over audit index; §9.0: node id as target; §9.0, §11.0: line limits; §12.0: diff of a commit; §13.0: unchanged roles, planner and framework path; §17.0: links (change-a4efecdd FR-07, FR-02, FR-04, FR-09) |
| 1.3 | 2026-12-22 | §10.0: text in another format, audit records and the worker; §13.0: keys and `base_url`, keys in a rendered session; §17.0: links on Engine and Git (change-9dac8a16 FR-01 to FR-05, after change-a4efecdd) |
| 1.4 | 2026-12-22 | §3.0: badges, a new proposal opens in Documents; §4.0: project summary, load state, buttons of Waiting for you, notices, Activity; §5.0: stage actions, related documents; §6.0, §15.0: Show in Documents, buttons of the cards; §8.0: chosen item, headings; §10.0: audits on the Dashboard; control names checked against the screens (change-3a3db5d6 FR-08, after change-a4efecdd) |
| 1.5 | 2026-12-22 | §10.0: a heading without text, a repeated key; §17.0: links in the engine's state folder, test run records (change-ee853b77 FR-01, FR-03, FR-07, after change-a4efecdd) |
| 1.6 | 2026-12-23 | §10.0: a heading with a subheading is not listed; §17.0: the engine follows no link in its state folder (change-9981cccd FR-01, audit-ee853b77 O-07, after change-a4efecdd) |
| 1.7 | 2026-12-24 | §7.0: removal of a row; §8.0: buttons after an audit run, run history; §13.0: what the planner reads, sessions of finished items; §15.0: proposals of a work item session, archiving; §17.0: a reply without an answer (change-78bead3c FR-01 to FR-03, FR-05 to FR-07, after change-a4efecdd) |
| 1.8 | 2026-12-29 | §15.0: the Project session started new (change-41d4378e FR-05, after change-a4efecdd) |
| 1.9 | 2026-12-30 | §15.0: the first accepted document of a restored conversation; §17.0: Start new interrupted (audit-41d4378e F-02, F-07, after change-a4efecdd) |

---

Copyright (c) 2026 William Watson. MIT License.
