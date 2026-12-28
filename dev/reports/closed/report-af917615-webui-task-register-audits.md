Created: 2026 December 21

# Implementation Report: RC1 Batch B1, Task Register and Audits Screens

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-af917615 (change-af917615; RC1 batch B1) is implemented. All six steps are done, each with its own commit.

- **FR-01:** the governance manifest gains the `task_register` block exactly as design §10.2 gives it. `manifest.py` loads the block into `TaskRegister` and validates it: statuses non-empty and unique; `initial` and `linked` among the statuses; `paused` a subset of the statuses; `reason_required` and every value of `actions` among the actions; every key of `actions` a status. Each error names its key, for example `task_register.actions.Planned`. A manifest without the block loads with `task_register: None`.
- **FR-02:** `services/tasks.py` parses the first `ID | Item | Status | References` table of `ai/task.md` and rewrites only the rows that changed. Text outside the table, other tables and line ends are kept byte for byte. It adds the actions plan, defer, park, drop and resume, as the manifest allows them for the row's status; defer, park and drop need a reason. Defer and park keep the previous status in `<!-- prev: X -->`, and resume restores it. It also sets the automatic facts: a linked row gets the linked status and its item's document names as references, and a linked row whose item is closed is removed. A missing file or a file without a table gets the table on the first write. Without rules the register is read-only and shows a notice.
- **FR-03:** an open work item with a paused linked row is left out of the dashboard's ready list and the engine screen's run list, and its next action reads `Paused (<status>)`. `POST /api/engine/start` and the audit start refuse it with 409 `paused: <status text>`. Documents can still be written and approved.
- **FR-04:** Start work item (`POST /api/tasks/start`) opens a new planner session with a settings event `task_row: <row key>` and sends the row's text as the first message. The first accepted document of that session that creates a work item writes the new UUID and the linked status into the row. This happens in the same `writer.LOCK` hold as the document write, and no second row is created. `propose_task_entry` records a task proposal; Accept appends the row and, with `audit_ref`, records the audit disposition `task`. Add row is `POST /api/tasks/add`; Ask planner to word it is `POST /api/tasks/ask`.
- **FR-05:** the `tasks` plugin (Task register, order 40) is built after the prototype's `vTasks`. It has status chips, actions from the manifest, inline reason entry, `window.confirm` before Drop, Add and Ask planner.
- **FR-06:** `services/audits.py` lists engine reports and T08 documents in `ai/workspace/audit/` and `closed/`. Engine report findings are F-1, F-2, … in file order; blocks reading "No findings." are skipped. Each report shows class, target, status, counts, dispositions and the read-only autonomy recommendation. Dispositions are stored in one `dispositions:` YAML block, rewritten as a whole under `writer.LOCK`: it is the last block of an engine report and comes right after the YAML record of a T08 document. The three actions are:
  - **issue:** opens a new session seeded with the finding; the ref `session:<id>` resolves to the UUID once the session is linked.
  - **task:** asks the Project session to word the entry, with `audit_ref`.
  - **none:** needs a reason.

  Close is refused with 409 and the ids of the open findings. Otherwise the report and its index move to `closed/`, with `git mv` when tracked. `propose_dispositions` is validated, and Accept applies its items in order.
- **FR-07:** the audit start refuses with 409 while the engine runs, when the target is paused, or when `audit-index.md` is left in the state folder. Otherwise it asks the target's session for `propose_audit_index`. Each index item must be project-relative, existing and inside the project, and lie below `webui.readable_paths` or among the target's deliverables. Items with `..` or a leading `-` are refused, and the index holds 1 to 200 items. On Accept the GUI writes `audit-index.md` and `audit-<id>-task.md` under `writer.LOCK`. It then calls `engine_control.start(audit=True)` with the chosen model for both worker and reviewer; the default is the reviewer role's model. If the start fails, both files are removed. `engine_control.start` gains `audit: bool = False`, with the state-folder check the prompt gives.
- **FR-08:** the `audits` plugin (Audits, order 70) has eight routes. Its screen follows the prototype's `vAudits`. The plugins README §4.0 gains rows for `tasks` and `audits`.
- **Result:** final full suite 1709 passed, 4 skipped, 0 failed (baseline 1619 passed, 4 skipped). T1 to T18 pass. M1 to M11 each fail their tests, and no other test fails. Smoke S1 to S6 pass. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/governance/software-engineering/manifest.yaml` | `task_register` block (FR-01); nothing else |
| `ai/core/src/manifest.py` | `TASK_ACTIONS`, `TaskRegister`, `Manifest.task_register`, `_load_task_register` (FR-01) |
| `ai/core/src/engine_control.py` | `start(..., audit=False)` and `AUDIT_INDEX_FILE` (FR-07) |
| `ai/webui/src/services/tasks.py` | New: register parse, render, actions, facts, add, start, link, paused map (FR-02 to FR-04) |
| `ai/webui/src/services/audits.py` | New: reports, findings, dispositions, close, index validation, start files (FR-06, FR-07) |
| `ai/webui/src/services/items.py` | `with_paused`: next action `Paused (<status>)` (FR-03 only) |
| `ai/webui/src/services/status.py` | New function `without_paused`; dashboard results wrapped (FR-03) |
| `ai/webui/src/chat/proposals.py` | Kinds `task`, `dispositions`, `audit-index` and their validators; existing kinds unchanged |
| `ai/webui/src/chat/tools.py` | Tools `propose_task_entry`, `propose_dispositions`, `propose_audit_index` |
| `ai/webui/src/chat/runner.py` | `service_of`, `send`, task-row link on accept, accept paths of the three kinds, `audit_issue`, `audit_task`, `audit_ask`, `audit_start` |
| `ai/webui/src/plugins/engine/routes.py` | Paused items left out of the run list and refused by `POST /start` (FR-03) |
| `ai/webui/src/plugins/tasks/plugin.yaml`, `routes.py`, `screen.js` | New: Task register plugin (FR-04, FR-05) |
| `ai/webui/src/plugins/audits/plugin.yaml`, `routes.py`, `screen.js` | New: Audits plugin (FR-06 to FR-08) |
| `ai/webui/src/plugins/README.md` | §4.0 rows `tasks` and `audits` only |
| `ai/webui/static/app.css` | Sections `/* tasks */` and `/* audits */` appended; no existing rule changed |
| `tests/core/test_manifest_task_register.py` | New: T1 |
| `tests/webui/test_webui_tasks.py` | New: T2 to T8, T6 for the engine route, both session-opening branches |
| `tests/webui/test_webui_audits.py` | New: T9 to T18, Audits routes (T6 for the audit start) |
| `tests/webui/test_webui_screens.py` | `test_t10_routes`: expected screen list gains `tasks` and `audits` |
| `tests/webui/test_webui_chat_routes.py`, `test_webui_chat_services.py`, `test_webui_chat_settings.py` | Exact tool lists gain the three new tools; no other assertion changed |
| `dev/reports/report-af917615-webui-task-register-audits.md` | This report |
| `dev/prompt/prompt-af917615-webui-task-register-audits.md` | Moved to `dev/prompt/closed/` |

This session did not change `app.js`, `chat.js`, `plugins/items/`, `server.py`, `plugins.py`, `writer.py`, the design, the requirements, `governance.md`, the templates, the checkers, `dev/task.md` or `README.md`. The issue and change documents stay active.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (`f2a5e93`, before any edit): `python3 -m pytest tests/engine tests/webui tests/core -q` gave 1619 passed, 4 skipped. Linter: 0 errors, 4 warnings. Protocol checker: 0 errors, 0 warnings.

**Final** (`cf4e9ad`): 1709 passed, 4 skipped, 0 failed. That is 90 new tests; no baseline test fails.

| Test | Result | Tests |
|---|---|---|
| T1 | Pass | `test_t1_*`: the shipped block, a manifest without it, eight invalid blocks each naming the key, a block that is not a mapping |
| T2 | Pass | `test_t2_*`: parse with notes, bytes outside the table kept (CRLF line, second table), missing file and file without a table, rows with the same text |
| T3 | Pass | `test_t3_*`: every action from every status (allowed ones applied, others 409), reasons required, unknown action and row |
| T4 | Pass | `test_t4_*`: resume restores the previous status; resume without one gives the initial status |
| T5 | Pass | `test_t5_*`: linked status and references set, accepted item's row removed, a paused linked row kept |
| T6 | Pass | `test_t6_*`: dashboard, items and engine screen leave the paused item out, `POST /api/engine/start` 409. Audit start: `test_t15_start_refusals` and `test_fr08_routes` (409 `paused: …`) |
| T7 | Pass | `test_t7_*`: Start opens a new session; the first accepted document writes the UUID and Active; a second document adds no row; Start refused for a linked row, an unknown row or a bad key; `showSession` branches with a stubbed api |
| T8 | Pass | `test_t8_*`: validation (empty, `|`, too long, bad status, two lines, HTML comment); proposal through the stub planner; Accept appends the row; edit refused; second Accept 409 |
| T9 | Pass | `test_t9_*`: engine report F-1 and F-2 (No findings block skipped), T08 findings and class, index and other files not listed |
| T10 | Pass | `test_t10_*`: none without reason 400; recorded; replaced; one block last in the engine report, after the record in T08; refusals for bad paths, ids and actions |
| T11 | Pass | `test_t11_*`: issue opens a session with the finding text; ref `session:<id>`; UUID shown after linking |
| T12 | Pass | `test_t12_*`: task through `propose_task_entry` with `audit_ref`: row appended, disposition `task:<row key>`; bad `audit_ref` refused |
| T13 | Pass | `test_t13_*`: 409 listing open ids; untracked move; tracked `git mv` (rename staged) with the index |
| T14 | Pass | `test_t14_*`: unknown id, bad action, missing reason or item, duplicates; mixed set applied in order |
| T15 | Pass | `test_t15_*`: engine running, paused item, existing `audit-index.md` each 409, no file written; the index request text |
| T16 | Pass | `test_t16_*`: outside the project (absolute and through a symlink), `..`, not readable, leading `-`, missing, 0 and 201 items, unknown target; Accept writes both files and starts with the model for worker and reviewer (Popen stubbed in `engine_control` only) |
| T17 | Pass | `test_t17_*`: without index, task outside the state folder, without audit (task check), correct start, running refused; failed launch removes both files (409) |
| T18 | Pass | `test_t18_*`: 13 routes refused without cookie, without token, with token but no cookie, and with a foreign Origin; nothing written; both screens free of innerHTML, inline style, eval, dynamic import and URLs; `window.confirm` before Drop and Close |

**Mutations** (not committed). Each mutation ran in its own copy of the working tree with the full offline suite:

| Mutation | Failing tests (all others passed) |
|---|---|
| M1 manifest action values unchecked | `test_t1_invalid_names_key[...actions.Planned]` |
| M2 text outside the table dropped | `test_t2_write_keeps_text_outside_table` |
| M3 disallowed action accepted | 14 cases of `test_t3_each_action_from_each_status` |
| M4 resume ignores prev | `test_t4_resume_restores_previous` (defer, park) |
| M5 accepted item's row kept | `test_t5_automatic_facts` |
| M6 paused check removed from the engine start route | `test_t6_paused_item` |
| M7 UUID not written to the started row | `test_t7_start_links_row_on_first_document` |
| M8 "No findings." counted as a finding | `test_t9_engine_report`, `test_t13_close_untracked`, `test_fr08_routes` |
| M9 close without the all-disposed check | `test_t13_close_refused_with_open_findings`, `test_fr08_routes` |
| M10 index item outside readable paths accepted | `test_t16_index_validation` |
| M11 `start(audit=True)` without the state-folder check | `test_t17_engine_control_audit` |

**Smoke** setup:

- **Browser:** headless Chromium 1440×900 with Node Playwright.
- **Server:** `create_app` on 127.0.0.1:8731.
- **Project:** the services fixture project, a git repository with work items A, B and C. It also held:
  - `webui.readable_paths: [src]`, and reviewer role model `rev-model`.
  - `ai/task.md`: a linked row for B, `Build the widget` (Planned) and `Old idea`, with text before and after the table.
  - An engine report with its index, and a T08 document with `autonomy_recommendation: hold`.
- **Stubs:** a scripted planner that answers each request with the proposal tool, and a stub orchestrator that writes an engine log (`recipe set: audit` when `audit-index.md` exists) and ends with SHIP.

| Step | Result |
|---|---|
| S1 | Pass. Three rows; B shows "(automatic)". Defer with "vendor" writes `Deferred — vendor <!-- prev: Active -->`, and the text before and after the table is kept. The Engine screen's run list no longer offers B. Resume restores `Active` |
| S2 | Pass. Start work item on "Build the widget" says "Session … opened — select it in the chat list", because `api.openSession` does not exist yet. The session in the chat list holds the row text. The stub proposes an issue; Accept writes the new UUID with Active into the row (one row only), and the screen links the UUID |
| S3 | Pass. Add "Tidy the logs" appends the row. Drop with the reason "Duplicate." shows the `window.confirm` dialog and removes the row |
| S4 | Pass. Audits lists the engine report. F-1 No action with "Accepted risk."; Ask planner sends the open finding to Project; the stub proposes dispositions, and Accept records F-2. Close audit (confirm) moves report and index to `closed/`; both reasons are in the block |
| S5 | Pass. Start ad-hoc audit for the whole project; the stub proposes an index; Accept writes `ai/state/audit-index.md` (two unchecked items) and starts the stub engine. The run's log shows `worker=local:rev-model reviewer=local:rev-model`, and `/api/engine/runs` and the Engine screen show run type `audit` |
| S6 | Pass. The T08 report shows "Autonomy recommendation hold (read-only; …)" with no control for it |

Console: no error, warning or page error in the passing run. The first smoke run found the Audits layout defect fixed in `cf4e9ad` (D-25). Its other failures were in the smoke script itself: an expected References cell, a selector, and a stale server.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

| ID | Decision | Reason |
|---|---|---|
| D-01 | Row key: `sha1(item text)[:12]-<n>`, where n is the occurrence among rows with the same text | A reordered file still finds the row; rows with the same text stay distinct (FR-04 asks for the rule to be recorded) |
| D-02 | The status keyword is the longest manifest status followed by " — ", the end of the cell, or a non-alphanumeric character; the rest is the note | Status cells in existing registers carry free notes |
| D-03 | A linked row's References are the item's document file names joined with ", " | FR-02 names the references as an automatic fact; the file names are the shortest unambiguous form |
| D-04 | Applying the linked status replaces the whole status cell, dropping any note | The linked status is a fact; an old note would no longer describe it |
| D-05 | Paused does not replace a next action whose actor is "You" | An approval of a paused item stays possible and visible (FR-10-05: documents can still be approved) |
| D-06 | `chat.runner.service_of` finds the ChatService in `request.config_dict` by type | `server.py` and `plugins.py` are not deliverables, and the chat service's key is not passed to plugins |
| D-07 | The task-row link uses `writer._apply_locked` inside one `writer.LOCK` hold | FR-04 requires the same lock hold; `writer.py` is not a deliverable |
| D-08 | The new kinds are stored with `op: create`, `doc: <kind>`, `fields` and `groups` for display | `chat.js` cannot change; its generic card then shows them with Accept and Reject (see O-01) |
| D-09 | Ask planner with an empty field sends only the lead line | Lets the operator continue in the session |
| D-10 | `send('new')` checks the model and profile before creating the session | A refused start leaves no empty session |
| D-11 | Register writes clear the dashboard cache, and `with_paused` is applied on each cached item read | `ai/task.md` is watched but is not a hub generation area (O-02) |
| D-12 | Drop's reason is required but not stored | The row is removed; the register has no place for it |
| D-13 | T08 findings without an id get F-n in severity order; empty template entries are skipped | T08 has no finding id field |
| D-14 | The autonomy recommendation is read from `audit_info.autonomy_recommendation` or `audit_info.autonomy`, else from the same keys at the top level | T08 defines no such field (O-06) |
| D-15 | Origin is the finding's `origin` (an engine `- **Origin:**` line is accepted), else "unknown" | Prototype column (FR-11-04); neither format defines it |
| D-16 | Routes identify a report by its project-relative path; the displayed id is `audit_info.id` or `audit-<id>(-n)` | Paths are unique, ids are not |
| D-17 | A report's target is the first 8-hex in its file name that is a known work item, else `project` | A project audit's file name carries a new 8-hex id |
| D-18 | Dispositions Accept opens the issue sessions first, then appends the task rows and records all dispositions in one write under one lock hold | Opening a session is asynchronous and cannot run under the thread lock. If the final write is refused, the opened sessions stay without a disposition |
| D-19 | Task rows from `propose_dispositions` get the initial status and the reference `<report file> <finding>` | The proposal item carries only the text |
| D-20 | `POST /api/audits/dispose` records only `none`; issue and task use `/issue` and `/task` | Both need a session; a bare record would bypass it |
| D-21 | `POST /api/audits/start` does not hold `ctx.write_lock`; Accept writes under `writer.LOCK`, and `engine_control.start`'s own checks refuse a second run | The start route writes nothing, and the runner cannot reach the plugin context's lock |
| D-22 | The audit run's process is reaped by a daemon thread (`proc.wait`) | The engine plugin's process table is private to its module |
| D-23 | The index request includes `Auditor model: <m> (pass it as model)` when a model was chosen; Accept uses the proposal's model, else the reviewer role's | FR-07 needs the request's model at Accept, which only the proposal carries |
| D-24 | A project audit's id is `writer.choose_uuid` (an 8-hex not used in `ai/workspace/`) | Avoids colliding archive names |
| D-25 | The Audits screen flows as one page like the Engine screen, not the fixed-height `.fill` layout; `.kv` is scoped to it | Smoke S4: the report details squeezed the reports table to no height (`cf4e9ad`) |
| D-26 | Optional text fields given as "" count as absent | A planner sends empty strings for omitted fields (found by T8) |
| D-27 | T15 to T17 call `ChatService.audit_start` and Accept directly; the route itself is covered by `test_fr08_routes` and T18 | The Audits routes are a step 6 deliverable |
| D-28 | The Audits model picker lists the reviewer role's provider models from `/api/chat/models`, plus the default | Same source as the Engine screen's pickers |
| D-29 | The new tools sit before `assess_approval` in `GUI_TOOL_NAMES` | Existing tests require `assess_approval` and `propose_document` last |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: the unchanged chat card shows "new work item" and "Proposal: create <kind>" for task, dispositions and audit-index proposals.
- O-02: the hub's generation does not count `ai/task.md`, so cached work and dashboard data do not change on a register edit by another writer.
- O-03: the chat merges an accept note and the next operator message into one user turn; a model sees the note first.
- O-04: the Task register reads the hub-cached work items, so a UUID written by an accept shows as a link only after the watcher's next generation.
- O-05: `app.js` has no `api.openSession` yet; new and Project sessions must be selected in the chat list (C2 adds it).
- O-06: the T08 template defines no autonomy recommendation, finding id or origin field.
- O-07: an audit run started from Accept is not in the engine plugin's process table; the Engine screen's liveness check uses signal 0 for it.
- O-08: Python Playwright is not installed in the cloud container; the smoke used Node Playwright.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/keen-darwin-1oivuh`
- **Starting commit:** `f2a5e93` (origin/main at the session start)

| Commit | Message |
|---|---|
| `a813992` | feat(core): task_register manifest block and loader validation (change-af917615 FR-01) |
| `ae37008` | feat(webui): task register service and paused work items (change-af917615 FR-02, FR-03) |
| `fd0aa82` | feat(webui): task register screen, Start work item and task proposals |
| `3a86dfa` | feat(webui): audit service, dispositions and close |
| `6997bc1` | feat(webui): ad-hoc audit start through a planner-proposed audit index |
| `069123d` | feat(webui): Audits screen and plugin routes |
| `cf4e9ad` | fix(webui): Audits screen layout scrolls as one page |
| (this commit) | docs(dev): report-af917615; close prompt-af917615 |

The branch is pushed. It is not merged, and no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
