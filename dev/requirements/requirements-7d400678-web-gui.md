# Web GUI Requirements (Phase 3)

Created: 2026 November 30

**UUID:** `7d400678`
**Status:** Approved 2026-11-30 (v1.0). v1.1 approved 2026-12-19. v1.2 approved 2026-12-22. v1.3 approved 2026-12-23. v1.4 approved 2026-12-24 (standing approval of 2026-12-23). v1.5 approved with change-41d4378e. v1.6 approved with change-c174aa0a.
**Proposal:** `dev/proposals/proposal-5bcd46ad-ai-go-pivot.md` v0.12, §7.0 Phase 3 (D-17)
**Prototype:** `dev/mockups/webui-prototype.html` (interactive, simulated data)
**Superseded for the GUI:** `dev/requirements/requirements-0c6aedee-project-overwatch.md` CON-07 (read-only) and the static-HTML, no-server architecture (D-17)

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Scope](#20-scope)
- [3.0 Constraints](#30-constraints)
- [4.0 Functional Requirements](#40-functional-requirements)
- [5.0 Non-Functional Requirements](#50-non-functional-requirements)
- [6.0 Dependencies](#60-dependencies)
- [7.0 Verification Requirements](#70-verification-requirements)
- [8.0 Out of Scope](#80-out-of-scope)
- [9.0 Open Questions](#90-open-questions)
- [10.0 Traceability](#100-traceability)
- [Glossary](#glossary)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Purpose

This document states the requirements for Phase 3 of the AI-G&O pivot: a web GUI that is the single point of access for using and operating the framework in a downstream project.

The GUI is a dashboard, a control plane and a collaboration tool. The operator and the planner model work together in it: the planner proposes, the operator decides, and the GUI writes. The requirements were developed with the interactive prototype listed above; where the prototype and this document differ, this document applies.

It states what the GUI must do. How it does it (technology, server structure, storage formats, plugin mechanism) belongs in the Phase 3 design document.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope

In scope:

- Monitoring: dashboard, work-item state, engine runs and logs, notices.
- Operation: starting, stopping and resetting engine runs; approvals; audits; git commit and push.
- Authoring: governance documents, the task register and commit messages, written with the planner through proposals the operator accepts.
- Testing: test plans, test runs on local and device targets, and test results; project and device logs.
- Help: mouse-over tips and guides.
- A built-in client for chatting with a planner model on oMLX or the Mistral API.
- Settings stored in `ai/config.yaml`, and the GUI's project data in `ai/chat/`.
- Project Overwatch is absorbed: its monitoring panel becomes part of the Dashboard and Engine screens.

The GUI serves downstream projects only. Development of AI-G&O itself continues in `dev/` with a chat client.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Constraints

| ID | Constraint | Source |
|---|---|---|
| CON-01 | Single-user, local-first, Apple Silicon. | D-01 |
| CON-02 | One GUI per project. It is installed in, and runs from, that project's `ai/` folder. There is no project switching. | Operator decisions (block 1) |
| CON-03 | Downstream projects only. The GUI does not support the framework repository's `dev/` layout. | Operator decision |
| CON-04 | The GUI listens on localhost only. | Operator decision |
| CON-05 | The GUI has write access. This supersedes Overwatch CON-07 and its static-HTML, no-server architecture for the GUI. | D-17 |
| CON-06 | Access rule: the GUI reads and writes anything in `ai/`. Outside `ai/` it reads only the paths listed in `ai/config.yaml`; files matched by `.gitignore` are excluded unless listed. This rule covers the GUI's own reads (the Logs screen and ad-hoc audits). The planner's read-only MCP tools read the folders configured for them in `mcp_servers`, as a rule the whole project; the text they return goes to the planner's model provider. Only the engine writes outside `ai/`, within each task's write scope. Exception: a test run the operator starts (FR-15) may write outside `ai/` and on its test target; the GUI itself does not. | Operator decisions |
| CON-07 | Governance-model content (stages, paths, gates, run types, templates, task-register keywords and actions) is read from the installed model's manifest. It is not hard-coded in the GUI. | D-17 |
| CON-08 | The planner never approves. Approvals are operator actions that run `approve.py`. | Governance; design-63c98596 D20 |
| CON-09 | The planner chat has read-only tools. Every write is performed by the GUI after the operator accepts it. | Operator decision |
| CON-10 | Project data of the GUI is kept in `ai/chat/`, a project-owned folder that propagation never changes: profiles are committed, sessions are ignored by git. The planner profile shipped with the governance model stays in `ai/governance/<name>/` and is read-only. | Operator decisions; DEP-03, DEP-05 |
| CON-11 | The GUI does not update itself. It reports a new release and shows the update command. | Operator decision |
| CON-12 | The ownership boundary holds: `ai/webui/` and `ai/core/` are framework-owned and replaced by propagation. | Proposal §5.0 |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Functional Requirements

### 4.1 FR-01 Application Shell and Layout

| ID | Requirement |
|---|---|
| FR-01-01 | The title bar shows, on the left, `AI-G&O`, the governance model name and version, and the project name; on the right, the GUI's address and, furthest right, the layout switch. |
| FR-01-02 | A sidebar lists the screens. It is built from a screen registry; each entry has an identifier, a label, a source and an optional badge. |
| FR-01-03 | Two layouts are offered, selected with the layout switch: over/under and side by side. |
| FR-01-04 | Over/under: the upper region holds the sidebar and the context panel (the active screen); the lower region holds the chat. The default split is 40 % context, 60 % chat. A divider between the regions can be dragged. |
| FR-01-05 | Side by side: the chat is a panel to the right of the active screen. |
| FR-01-06 | The chat region can be hidden and shown. |
| FR-01-07 | The conversation drives the context panel: when the planner proposes a document change, the context panel opens it; the operator can still navigate freely. |
| FR-01-08 | Lists that can grow (work items, task register) take the space available in the context panel and scroll within it; the elements below a list stay directly beneath it and remain visible when the panel is resized. |
| FR-01-09 | The GUI follows the operating system's light or dark appearance. |
| FR-01-10 | An open drawer or panel does not cover the chat composer or its Send button. |

### 4.2 FR-02 Start, Stop and Address

| ID | Requirement |
|---|---|
| FR-02-01 | The GUI starts with one command in the project (`ai/webui/start`). It runs in the foreground, opens the browser and stops with Ctrl-C. |
| FR-02-02 | The GUI listens on the port set in `ai/config.yaml`. If the port is taken, it uses the next free port and prints the address at startup. |
| FR-02-03 | Engine runs are separate processes. They continue when the GUI stops. On start, the GUI loads the current run state. |

### 4.3 FR-03 Planner Chat

| ID | Requirement |
|---|---|
| FR-03-01 | The chat is a client of the GUI's own, built on the engine's provider and MCP client code (CON-09). It is designed to be extended. |
| FR-03-02 | Providers: oMLX and the Mistral API. The Anthropic API is listed but not usable until an API key exists (§8.0). |
| FR-03-03 | Sessions: one project session, one session per work item, and new sessions. The session list shows last use and message count and can be searched. A session can be archived (hidden from the list, restorable) or deleted permanently after confirmation. The Project session itself is neither archived nor deleted; it can be started new after confirmation: its conversation becomes an archived session, and the Project session is empty. An archived session is read-only: sending, regenerating, editing, settings changes and reviews are refused until it is restored. |
| FR-03-04 | Each work-item session shows a status line computed from the stage report without a model call: current stage and next action. |
| FR-03-05 | The composer offers a model picker grouped by provider, a profile picker and a context-usage indicator. A reasoning level is deferred (§8.0). |
| FR-03-06 | Messages show the model's reasoning (collapsible), tool calls and statistics (prompt tokens, generated tokens, tokens per second, duration). Operator messages can be edited and deleted; planner messages can be copied, regenerated and deleted. Editing a message removes it and the messages after it and returns its text to the input. |
| FR-03-07 | A settings drawer has three tabs: Profile, Model and Chat. |
| FR-03-08 | Profile tab: the profiles System Default (model settings), the governance model's planner profile (one per governance model; read-only), project profiles (add, rename, delete) and Custom Parameters (this session only). A profile holds a system prompt and sampling values. Only the sampling fields the selected provider accepts are shown. Save is enabled only when there are unsaved edits. |
| FR-03-09 | Model tab: three sections, Planner, Worker and Reviewer. Each shows provider, endpoint, key source, model and context window with its source; the Planner section also shows the session's context use. The provider's reported context window takes precedence; a fallback value from `ai/config.yaml` is used when the provider reports none. The tab writes the worker and reviewer roles, the default planner and the context-window fallbacks to `ai/config.yaml` with the same writer as Settings (FR-13-03); role changes are refused while an engine run is in progress. For oMLX models it shows the load state with Load and Unload; Unload is refused while a running engine uses the model. Per-model settings remain in the oMLX admin pages. |
| FR-03-10 | Chat tab: the read-only tools offered to the planner and the maximum number of tool rounds. |
| FR-03-11 | New sessions start with the default planner model from Settings (FR-13-03). |
| FR-03-12 | Project profiles are stored in `ai/chat/profiles.yaml` (committed); each session in its own file in `ai/chat/sessions/` (ignored by git). |

### 4.4 FR-04 Proposals

| ID | Requirement |
|---|---|
| FR-04-01 | The planner proposes changes; it does not write. A proposal appears as a card in the chat and in full in the Documents screen. |
| FR-04-02 | The operator can accept a proposal, edit it and then accept it, or reject it with a reason. A rejection sends the reason to the planner, which may return a revised proposal. |
| FR-04-03 | On acceptance the GUI writes the file, runs the linter and records the change for git. A linter ERROR blocks acceptance; a WARNING is shown. |
| FR-04-04 | A new document is proposed whole; later changes are proposed for one YAML group of the document at a time. |
| FR-04-05 | Accepting a change to a document whose stage is approved resets that approval. |
| FR-04-06 | Proposals also cover commit messages (FR-12-02), task-register entries (FR-10-07) and audit finding dispositions (FR-11-06). |

### 4.5 FR-05 Documents

| ID | Requirement |
|---|---|
| FR-05-01 | The GUI builds each new document from its template: it generates the identifier, date, iteration, coupled references, Version History (where the template has one) and copyright line. A document that consists of one YAML block has no Table of Contents. The planner supplies the remaining fields and groups. |
| FR-05-02 | The Documents screen lists the governance documents of all work items and opens one in its YAML structure, with generated fields marked. |
| FR-05-03 | A proposal is shown with its proposed content highlighted: the whole document for a new document, the affected group for a revision. |
| FR-05-04 | Each group of an open document has an "Ask planner to revise" action, which sends the request to the work item's session. |
| FR-05-05 | "Edit directly" is the fallback when no model is available. Saving runs the linter (ERROR blocks) and resets the stage's approval. |

### 4.6 FR-06 Work Items

| ID | Requirement |
|---|---|
| FR-06-01 | "New work item" opens a new planner session in which the operator describes the work and chooses the path. The work item and its UUID are created only when the operator accepts the planner's first document. |
| FR-06-02 | The work items table shows UUID, title, stage chips, next action (who acts and what), planner session (message count and last use) and last activity. It offers search by UUID or title, a stage filter and "Show closed"; closed items are hidden by default. |
| FR-06-03 | Rows are sorted by current stage in manifest order, then by last activity. Last activity older than 7 days is highlighted. |
| FR-06-04 | The details panel is headed `Details: <uuid> <title>`, with the UUID prominent. It lists each stage with its evidence document, state and actions; the documents, related documents and audit reports of the item; and its engine runs. |
| FR-06-05 | Document actions in the details panel open the item's planner session: "Write with planner" for a missing document, "Open" for an existing one. |

### 4.7 FR-07 Approvals

| ID | Requirement |
|---|---|
| FR-07-01 | "Review and approve" opens a review card in the item's session with the planner's assessment and the linter findings. The card's Approve action is the only way to approve; it runs `approve.py <uuid> <stage>`. |
| FR-07-02 | If the stage's document has a status that approval completes (for example `change_info.status: proposed`), approval first sets it (to `approved`), then records the approval. |
| FR-07-03 | If the documents of the stage are not committed, the review card offers "Commit documents, then approve", with a planner-drafted commit message, as well as approval without commit. |
| FR-07-04 | The approval commit uses the message written by `approve.py` (`approve: <uuid> <stage>`). |
| FR-07-05 | Accepting implemented work (the human stage after a SHIP) goes through the same review card. |

### 4.8 FR-08 Dashboard

| ID | Requirement |
|---|---|
| FR-08-01 | Four status cards: Engine; Engine context budget; Git (changed files, commits not pushed); Planner (model, provider, load state and "Summarise the project"). |
| FR-08-02 | "Waiting for you" is the main list: every pending operator decision with one action each, naming its work item. It includes pending proposals, commit messages and task-register entries, open reviews, approvals without an open review, BLOCKED runs, items ready to run, audits needing dispositions or closure, a rejected push or stopped rebase, uncommitted changes and unpushed commits. Its count is the Dashboard's sidebar badge. |
| FR-08-03 | Pipeline: one count per stage, including complete; selecting a count opens Work items filtered to that stage. |
| FR-08-04 | Notices (informational): engine context budget at 80 % or more, items inactive for 7 days, incomplete document status, and a planner or engine-role model not loaded. |
| FR-08-05 | Activity: recent GUI actions with time. |
| FR-08-06 | "Summarise the project" posts a summary to the project session, built from the stage report without a model call. |

### 4.9 FR-09 Engine

| ID | Requirement |
|---|---|
| FR-09-01 | Start a run for a work item that is ready and not paused (FR-10-05), with the run type shown. |
| FR-09-02 | The worker and reviewer models default to the Settings roles and can be overridden for one run. The log marks an override. |
| FR-09-03 | Stop ends a running run and keeps its state; the item can be run again. Reset clears the state (`--mode reset`). Stop depends on DEP-01. |
| FR-09-04 | The run log streams while the run is in progress and can be filtered to worker, reviewer or gate lines. |
| FR-09-05 | A gate table shows each gate's result per iteration, with the gate columns taken from the manifest. |
| FR-09-06 | SHIP leads to acceptance (FR-07-05). BLOCKED shows the content of `BLOCKED.md`; "Return to stage" has the planner propose the revision of the return stage's document. |
| FR-09-07 | "Ask planner about this run" is offered as a button only, never automatically. During a run the planner only explains; after BLOCKED it may propose a fix. |
| FR-09-08 | Run history: all runs, including audit runs and stopped runs, with time, work item, outcome, iterations and models. Selecting a run shows its gates and archived log. |

### 4.10 FR-10 Task Register

| ID | Requirement |
|---|---|
| FR-10-01 | The table has the columns of `ai/task.md` (ID, Item, Status, References; governance P00.20) and an Actions column that is not part of the file. |
| FR-10-02 | Statuses that are facts are set automatically: a new row starts with the governance model's initial keyword (SE: `Open — not raised`); a row whose work item is in progress is `Active`; a row is removed when its work item is accepted. |
| FR-10-03 | Decisions are actions, offered only where the governance model allows them for the row's status. SE: Plan, Defer, Park, Drop, Start work item, Resume. Resume returns the row to its previous status. |
| FR-10-04 | Defer, Park and Drop require a reason. For Defer and Park it is written after the keyword (`Deferred — <reason>`); Drop removes the row. |
| FR-10-05 | A deferred or parked row with a work item pauses the work item: engine runs are refused and it is not listed as ready to run. Its documents can still be written and approved. |
| FR-10-06 | "Start work item" opens a new planner session with the row's text as the first message. When the first document is accepted, the row receives the new UUID; no second row is created. |
| FR-10-07 | A row can be added in the operator's own words or worded by the planner as a proposal. |
| FR-10-08 | References are derived from the work item's documents for linked rows; a UUID opens the item's details. |

### 4.11 FR-11 Audits

| ID | Requirement |
|---|---|
| FR-11-01 | An ad-hoc audit is started with a target (project or work item) and an auditor model; it runs as an engine run of type `audit` and is refused while the engine is busy. |
| FR-11-02 | The auditor defaults to the strongest available model. |
| FR-11-03 | The reports list shows class (verification or ad-hoc), target, status and finding counts. |
| FR-11-04 | Each finding shows severity, origin (plan, implementation, unknown) and text, and receives one disposition: create an issue with the planner (a new work item session seeded with the finding; the new UUID is recorded), add to the task register (planner-worded), or no action with a reason. |
| FR-11-05 | Dispositions are recorded in the audit report. "Close audit" is available only when every finding has a disposition; it moves the report to `closed/`. |
| FR-11-06 | "Ask planner about this audit" returns suggested dispositions, applied together after the operator accepts them. |
| FR-11-07 | An autonomy recommendation in a report is shown read-only; the GUI does not act on it. |

### 4.12 FR-12 Git

| ID | Requirement |
|---|---|
| FR-12-01 | Uncommitted changes are grouped by work item, with "Other" for the rest; a group can be selected as a whole. The diff of a selected file is shown. |
| FR-12-02 | "Draft message with planner" returns a Conventional Commits message as a proposal (accept and commit, edit, reject). A commit with a planner-drafted message carries a `Co-Authored-By:` line naming the planner model; a message written by the operator does not. |
| FR-12-03 | History shows recent commits with their message and diff, marking approval commits, commits not pushed and commits from the remote. |
| FR-12-04 | Fetch shows how far the branch is behind its remote. Push shows the number of commits ahead. |
| FR-12-05 | A rejected push offers "Pull (rebase), then push". If the rebase stops on a conflict, the GUI lists the conflicting files; the operator resolves them outside the GUI and then continues or aborts the rebase. |
| FR-12-06 | The GUI works on the current branch and shows it; it does not create or switch branches. |

### 4.13 FR-13 Settings

| ID | Requirement |
|---|---|
| FR-13-01 | Tabs: Providers, Roles, Gates, Loop, Access, Testing, Web GUI, Stored data, Release, Screens. |
| FR-13-02 | Settings are edited directly, not through the planner. Changes are kept as a draft across tabs; Save validates all values together and writes `ai/config.yaml` once, or lists every error and writes nothing; Discard drops the draft. |
| FR-13-03 | Roles: worker, reviewer and default planner, each a provider and model. The Roles tab and the chat drawer's Model tab (FR-03-09) edit the same values. Planner profiles are managed only in the chat drawer. |
| FR-13-04 | Validation covers at least: each role's provider is configured and offers the model; loop values are whole numbers of at least 1; the port is between 1024 and 65535; gate commands contain `{targets}`; readable paths are relative, inside the project and outside `ai/`. |
| FR-13-05 | Stored data: the files in `ai/chat/` with their sizes and last use. Sessions of completed work items can be rendered to the trace (`ai/workspace/trace/`), one at a time or all at once. Trace rendering is distinct from session archive (FR-03-03). |
| FR-13-06 | Release: the installed version, a release check and the update command to run in a terminal (CON-11). |
| FR-13-07 | Screens: the screen registry. |
| FR-13-08 | Access also holds the log patterns (FR-16-01); Testing holds the test targets (FR-15-04); Web GUI holds the tips switch (FR-17-02), which applies at once and is not part of the draft. |

### 4.14 FR-14 Overwatch Absorption

| ID | Requirement |
|---|---|
| FR-14-01 | The monitoring of Overwatch FR-01 (engine state, context budget, compliance alerts, phase) is provided by the Dashboard and Engine screens. |
| FR-14-02 | The disposition of the parked Overwatch requirements FR-02 to FR-10 is recorded in §10.0. |
| FR-14-03 | When the GUI is delivered, Overwatch is removed: `ai/webui/src/overwatch.py`, its tests, the generated `overwatch.html` and `ai/dashboard-alerts.md` (DEP-11). Until then Overwatch remains the monitoring tool. |

### 4.15 FR-15 Tests

| ID | Requirement |
|---|---|
| FR-15-01 | A Tests screen follows the governance model's testing workflow for a chosen work item, shown as five steps: test plan (T04), test code, run, result (T05) and outcome. |
| FR-15-02 | The test plan is a T04 document written with the planner through proposals (FR-04). |
| FR-15-03 | Test code is written by the engine's worker during implementation (manifest writable path `tests/`). |
| FR-15-04 | Test targets are defined in Settings. A target has a name, a location (this machine, or a device reached with the operator's SSH configuration), the levels it supports, and the project's own commands for prepare (for example deploy), run and collect (for example pull logs). The GUI stores no SSH keys or passwords. |
| FR-15-05 | A run uses a target and a level. Local levels follow progressive validation: targeted, integration, full suite; device targets run system tests. After a pass, the next level is suggested. Output streams while the run is in progress. |
| FR-15-06 | A test run is refused while an engine run is in progress. |
| FR-15-07 | After a run, the planner proposes the T05 result document from the run output. On failure, the operator can create an issue with the planner or ask the planner about the failures. |
| FR-15-08 | Test runs are listed per work item. The acceptance review card states the latest test result (FR-07-05). |

### 4.16 FR-16 Logs

| ID | Requirement |
|---|---|
| FR-16-01 | A Logs screen lists the files matching the log patterns in Settings, within the readable paths (CON-06). |
| FR-16-02 | A file is shown with a text filter and can be followed while it grows. |
| FR-16-03 | A test target's collect command can be run from the Logs screen; the collected files are listed. |
| FR-16-04 | "Ask planner about these lines" sends the filtered lines to the project session or a work item's session. |

### 4.17 FR-17 Help and Tips

| ID | Requirement |
|---|---|
| FR-17-01 | Controls, statuses and chips have mouse-over tips. The texts come from one help catalogue; the governance model supplies the explanations of its own terms (stages, statuses, keywords). |
| FR-17-02 | Tips can be switched off. |
| FR-17-03 | A Help screen shows the guides shipped in `ai/` (GUI, engine, governance model), searchable by text. |
| FR-17-04 | Each screen has a help button that opens the matching section. |
| FR-17-05 | The planner can answer questions about using the GUI from the guides, read with its read-only tools. |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Security | Requests that change state are accepted only with a localhost Host header, a matching Origin header and a per-session token (protection against cross-site requests and DNS rebinding). |
| NFR-02 | Security | API keys never appear in chat sessions, logs, state files or committed files. |
| NFR-03 | Extensibility | Screens are registered, not hard-wired; the plugin concept is decided in the design (D-17). Governance-model content comes from the manifest (CON-07); providers come from the configuration. |
| NFR-04 | Transparency | Every write by the GUI is attributable: proposals record their origin, commits drafted by the planner carry a co-author line, and approvals record their documents' content (`approve.py`). |
| NFR-05 | Reliability | A GUI stop or crash does not affect a running engine run (FR-02-03). A write either completes or leaves the file unchanged. |
| NFR-06 | Model independence | Status, summaries, next actions and the Waiting for you list are computed without a model call, so the GUI remains usable when no model is available. |
| NFR-07 | Maintainability | Code shared with the engine (providers, MCP client, document parsing, state paths) lives in `ai/core/`; the GUI does not duplicate it. |
| NFR-08 | Dependencies | The dependency footprint is kept small; the technology is chosen in the design. |
| NFR-09 | Testability | Each requirement group has tests that run without network access or a loaded model. |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Dependencies

Changes outside the GUI that these requirements need. Each is raised as its own work item.

| ID | Dependency | Needed by |
|---|---|---|
| DEP-01 | Engine: a Stop that ends a run and keeps its state (for example a stop marker checked between iterations). The engine has no such mechanism today. | FR-09-03 |
| DEP-02 | Manifest: template metadata for each governance template (fields, groups, generated fields). | FR-05-01, CON-07 |
| DEP-03 | Framework: `ai/chat/` is declared project-owned, so propagation never changes it; its `.gitignore` rule ignores `ai/chat/sessions/` and keeps `ai/chat/profiles.yaml`. Separately, `ai/deprecated/` replaces `ai-local/` for quarantined files (`dev/task.md` row); the GUI does not use it. | CON-10, FR-03-12 |
| DEP-04 | Manifest: the task register's keywords, initial and linked statuses, pausing statuses and allowed actions per status. | FR-10-02 to FR-10-05 |
| DEP-05 | Governance model: one planner profile (system prompt; sampling values optional), shipped in `ai/governance/<name>/`. | FR-03-08 |
| DEP-06 | `ai/core/`: the provider, MCP client and parsing code moved there from `ai/engine/src/` and `ai/webui/src/overwatch.py`. | NFR-07 |
| DEP-07 | Governance P00.20: the "planner" that maintains the task register is read as the planning side (operator, GUI and planner model). Recorded here; a governance text change is not required now. | FR-10 |
| DEP-08 | A Web GUI guide for operators, shipped in `ai/webui/doc/`. | FR-17-03 |
| DEP-09 | An operator testing guide, shipped with the governance model in `ai/governance/<name>/doc/`: test types, on-target and hardware-in-the-loop testing, progressive validation, test targets. `docs/guide-software-testing.md` is not propagated to downstream projects. | FR-15, FR-17-03 |
| DEP-10 | Manifest: explanations of the governance model's terms (stages, statuses, keywords) for tips. | FR-17-01 |
| DEP-11 | Framework: removal of Overwatch and its references — `ai/webui/src/overwatch.py`, `tests/webui/test_overwatch.py`, `ai/dashboard-alerts.md` in the declared project files (governance P10.6), and the mentions in `governance.md`, `primer.md` (and its copy `docs/claude/primer.md`), `bin/propagate.sh`, `bin/release.sh`, `bin/migrate-layout.sh`, engine tests, `README.md`, `CLAUDE.md` and the user guides. Downstream copies are relocated by propagation, which never deletes. | FR-14-03 |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Verification Requirements

| ID | Check | Method | Satisfies |
|---|---|---|---|
| V-01 | Each workflow of the prototype runs end to end against a real project: new work item to accepted document; review and approve; engine run with SHIP and with BLOCKED; commit and push | Manual walkthrough on solax-modbus | FR-04 to FR-09, FR-12 |
| V-02 | Write requests without the token, with a foreign Origin or a foreign Host are refused | Automated test | NFR-01 |
| V-03 | A GUI restart during a run shows the run's current state; the run is unaffected | Manual test | FR-02-03, NFR-05 |
| V-04 | Stage, path, gate and task-register content changes with the manifest without a GUI code change | Test with a modified manifest | CON-07, NFR-03 |
| V-05 | Settings with invalid values are not written; valid settings are written once | Automated test | FR-13-02, FR-13-04 |
| V-06 | No API key appears in sessions, logs or committed files after a run and a chat | Automated scan | NFR-02 |
| V-07 | Status, summaries and Waiting for you are correct with no provider reachable | Test with providers stopped | NFR-06 |
| V-08 | A test run on a device target runs the project's prepare, run and collect commands and lists the collected logs | Manual test with solax-modbus on its Raspberry Pi | FR-15-04, FR-15-05, FR-16-03 |
| V-09 | Tips and help texts for stages and statuses change with the manifest without a GUI code change | Test with a modified manifest | FR-17-01 |
| V-10 | Each screen matches its mockup view in layout and controls, except the prototype-only controls listed in the design | Manual live check against `dev/mockups/webui-prototype.html` (RC1) | FR-01 to FR-17 |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Out of Scope

Deferred items are to be considered for later phases.

| Item | Disposition |
|---|---|
| Planner-proposed conflict resolution; side-by-side conflict editor | Deferred (FR-12-05) |
| Branch handling, for example a branch per work item | Deferred (FR-12-06) |
| Anthropic API as a planner or engine provider in the GUI | Deferred: no API key |
| Remote access beyond localhost (for example through an SSH tunnel) | Deferred (CON-04) |
| Chat attachments (image, audio, document), web search, microphone, SVG and maths rendering, chat branching, creative regeneration, chat import and export | Deferred (FR-03) |
| Acting on autonomy recommendations; delegated approval | Deferred to design-63c98596 |
| Self-update of the GUI | Excluded (CON-11) |
| Propagation and release (`bin/propagate.sh`, `bin/release.sh`) | Excluded: framework repository only |
| Development of AI-G&O itself (`dev/`) | Excluded (CON-03) |
| Testing as a stage of the SE manifest | Deferred: T04 and T05 are linked to the work item and shown at acceptance (FR-15-08) |
| Multiple projects in one GUI | Excluded (CON-02) |
| LM Studio as a provider | Excluded for now (proposal OQ-06) |
| Reasoning level in the composer | Deferred (FR-03-05) |
| Chat slash commands or quick actions (for example `/help`, `/status`) | Deferred after RC1; operator guidance is provided by Help and the guides (FR-17, DEP-08) |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Open Questions

| ID | Question | Bearing |
|---|---|---|
| OQ-01 | Confirm the protection of state-changing requests (NFR-01). **Resolved 2026-11-30:** confirmed. | Resolved |
| OQ-02 | Which sampling parameters does the Mistral API accept? **Resolved 2026-12-19:** the offered fields are those defined in `ai/webui/src/chat/profiles.py` and `ai/core/src/providers.py` (`SAMPLING_KEYS`); the RC1 live check confirms them against the Mistral API, and a rejected field is treated as a defect. **Added 2026-12-30:** `mistral-5-flash` rejects `temperature`; the shipped planner profile therefore sets no sampling values (change-c174aa0a). | Resolved |
| OQ-03 | Git treatment of the GUI's project data. **Resolved 2026-11-30:** the quarantine folder (`ai-local/`, to become `ai/deprecated/`) and the GUI's data are separated; the data goes to `ai/chat/` with profiles committed and sessions ignored (CON-10, DEP-03). | Resolved |
| OQ-04 | Running tests outside an engine run, and viewing the downstream application's logs. **Resolved 2026-11-30:** Tests and Logs screens (FR-15, FR-16) with test targets; narrow CON-06 exception for test runs. | Resolved |
| OQ-05 | Disposition of `ai/webui/src/overwatch.py`, `overwatch.html` and `ai/dashboard-alerts.md` once the GUI replaces Overwatch. **Resolved 2026-11-30:** deleted when the GUI is delivered (FR-14-03, DEP-11). | Resolved |
| OQ-06 | Technology, server structure, storage formats for sessions and archives, and the plugin mechanism. **Resolved 2026-11-30:** left to the design. | Design |
| OQ-07 | Is the planner's default profile per governance model enough, or does each stage need its own? **Resolved 2026-11-30:** one planner profile per governance model. | Resolved |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Traceability

| Source | Requirement |
|---|---|
| D-17 web GUI with write access and open architecture | CON-05, CON-07, NFR-03 |
| D-16 provider choice | FR-03-02, FR-09-02, FR-13-03 |
| Operator decisions, block 1 (one GUI per project, start and stop, independent runs) | CON-02, FR-02 |
| Operator decisions, block 2 (work items, chat region modelled on oMLX chat, layouts) | FR-01, FR-03, FR-06 |
| Operator decisions, block 3 (planner collaboration, template skeletons, approvals) | FR-04, FR-05, FR-07 |
| Operator decisions, block 4 (git) | FR-12 |
| Operator decisions, block 5 (dashboard, engine, task register, audits, settings) | FR-08 to FR-11, FR-13 |
| Operator decisions, block 6 (tests, logs, help, tips) | FR-15 to FR-17 |
| Governance testing workflow (T04, T05, P15 as referenced in `docs/guide-software-testing.md`) | FR-15 |
| GTach provisioning and on-device verification scripts (`bin/`) | FR-15-04 |
| Governance P00.20 task register | FR-10, DEP-07 |
| Governance P02.10, P02.11 audit classes and low findings | FR-11 |
| Overwatch FR-01 monitoring panel | FR-14-01 |
| Overwatch FR-04 config-as-code panel | FR-13 |
| Overwatch FR-05 requirements and design surfacing | FR-05-02, FR-06-04 |
| Overwatch FR-06 stage-gate pipeline view | FR-06-02, FR-08-03 |
| Overwatch FR-07 task kanban view | FR-10 (as a table; no kanban) |
| Overwatch FR-08 document diff viewer | FR-05-03, FR-12-01 |
| Overwatch FR-09 guided next-step advisor | FR-06-02 (next action), FR-08-02 |
| Overwatch FR-02 explain-this overlay | FR-17 |
| Overwatch FR-03 decision-tree navigator, FR-10 first-run wizard | Not covered; candidates for later phases |
| oMLX chat structure [1] | FR-03-03 to FR-03-10 |

Design, test and code traceability entries are added when those documents exist.

[Return to Table of Contents](#table-of-contents)

---

## Glossary

| Term | Definition |
|---|---|
| Context panel | The upper region in the over/under layout: the active screen |
| Disposition | The decision recorded for an audit finding: issue, task register or no action |
| Hardware-in-the-loop testing | On-target testing that exercises real hardware attached to the device |
| Help catalogue | The single source of the GUI's tip texts; the governance model supplies the texts for its own terms |
| Paused work item | A work item whose task-register row is deferred or parked; it cannot be run |
| On-target testing | Running tests on the device the software is built for, for example a Raspberry Pi |
| Planner session | A chat conversation with the planner model: project, work item or new |
| Profile | A named system prompt with sampling values for the planner |
| Progressive validation | Running targeted tests first, then integration tests, then the full suite |
| Proposal | A change suggested by the planner, written only when the operator accepts it |
| Review card | The chat card through which the operator approves a stage |
| Screen registry | The list of screens from which the sidebar is built |
| Test target | A named place to run tests, defined by the project's own prepare, run and collect commands |
| Waiting for you | The Dashboard list of pending operator decisions |

[Return to Table of Contents](#table-of-contents)

---

## References

[1] KIM, J., 2026. *oMLX: LLM inference, optimized for your Mac* [online]. GitHub repository jundot/omlx, commit 1b3c4f7f. Available from: https://github.com/jundot/omlx [Accessed 27 November 2026].

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.6 | 2026-12-30 | DEP-05: sampling values optional; OQ-02: `mistral-5-flash` rejects `temperature`, so the shipped planner profile sets no sampling values (change-c174aa0a). |
| 1.5 | 2026-12-29 | FR-03-03: the Project session can be started new; its conversation becomes an archived session (change-41d4378e; operator decision 2026-12-29). |
| 1.4 | 2026-12-24 | CON-06: what the planner's MCP tools read (live check observation LC7-06; operator decision 2026-12-23: behaviour unchanged, wording corrected). |
| 1.3 | 2026-12-23 | Operator decision 2026-12-23: V-08 uses solax-modbus on its Raspberry Pi instead of GTach, which is in its in-car test. |
| 1.2 | 2026-12-22 | Approved by the operator 2026-12-22. FR-05-01: no Table of Contents in a document of one YAML block; Version History where the template has one (report-3a3db5d6 §1.0 item 1). |
| 1.1 | 2026-12-19 | Approved by the operator 2026-12-19. RC1 alignment (operator decisions 2026-12-18): FR-01-10 (composer not covered, LC6-01); FR-03-03 session archive, delete and read-only (R-07); FR-03-05 reasoning level deferred; FR-03-09 Model tab with Planner, Worker and Reviewer sections and its writes; FR-13-03 roles edited in two places; FR-13-05 trace rendering renamed; OQ-02 resolved; V-10 mockup check; out-of-scope rows for reasoning level and slash commands (R-09). |
| 1.0 | 2026-11-30 | Approved by the operator. Prototype checked in Safari by the operator (cursory). |
| 0.3 | 2026-11-30 | OQ-05 resolved: Overwatch removed when the GUI is delivered; FR-14-03 and DEP-11 added. All open questions resolved except OQ-02 (to be resolved in testing). |
| 0.2 | 2026-11-30 | OQ-01, OQ-03, OQ-04, OQ-06 and OQ-07 resolved; OQ-02 left to testing. CON-06 exception for test runs; CON-10, FR-03-12, FR-13-05 and DEP-03: GUI data in `ai/chat/`, quarantine separated (`ai/deprecated/`); DEP-05 one planner profile in the governance model folder. Added FR-15 Tests, FR-16 Logs, FR-17 Help and Tips, FR-13-08, DEP-08 to DEP-10, V-08, V-09, out-of-scope row for a testing stage, glossary terms; traceability for block 6 and Overwatch FR-02. |
| 0.1 | 2026-11-30 | Initial draft from the requirements sessions of 2026-11-25 to 2026-11-30 and the prototype `dev/mockups/webui-prototype.html` |

---

Copyright (c) 2026 William Watson. MIT License.
