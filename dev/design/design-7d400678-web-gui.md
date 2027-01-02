# Web GUI Design (Phase 3)

Created: 2026 November 30

**UUID:** `7d400678`
**Status:** Approved 2026-11-30 (v1.0); amended 2026-12-03 (v1.1 to v1.3) and 2026-12-04 (v1.4 to v1.6) and 2026-12-07 (v1.7 and v1.8) and 2026-12-08 (v1.9) and 2026-12-11 (v1.10 and v1.11) and 2026-12-12 (v1.12 and v1.13) and 2026-12-16 (v1.14 and v1.15) and 2026-12-17 (v1.16 to v1.21) and 2026-12-18 (v1.22); 2026-12-19 (v1.23 to v1.25, approved by the operator); 2026-12-20 (v1.26, operator decisions); 2026-12-22 (v1.27 to v1.31, operator decisions); 2026-12-24 (v1.32, change-78bead3c); 2026-12-28 (v1.33, corrections of statements); 2026-12-29 (v1.34, change-41d4378e); 2026-12-30 (v1.35, audit-41d4378e; v1.36, change-c174aa0a); 2027-01-02 (v1.37, change-c174aa0a).
**Requirements:** `dev/requirements/requirements-7d400678-web-gui.md` v1.6 (v1.0 approved 2026-11-30)
**Prototype:** `dev/mockups/webui-prototype.html`

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Scope](#20-scope)
- [3.0 Architecture](#30-architecture)
- [4.0 Technology](#40-technology)
- [5.0 Server Interface](#50-server-interface)
- [6.0 Security](#60-security)
- [7.0 Services](#70-services)
- [8.0 Planner Chat](#80-planner-chat)
- [9.0 Storage and Configuration](#90-storage-and-configuration)
- [10.0 Manifest Additions](#100-manifest-additions)
- [11.0 Extensibility](#110-extensibility)
- [12.0 Engine Stop](#120-engine-stop)
- [13.0 Shared Code](#130-shared-code)
- [14.0 Delivery Plan](#140-delivery-plan)
- [15.0 Traceability](#150-traceability)
- [16.0 Open Design Points](#160-open-design-points)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Purpose

This document describes how the web GUI meets the approved Phase 3 requirements. It fixes the technology, the components and their boundaries, the server interface, the storage formats, the manifest additions, the extension mechanism, the engine Stop and the delivery increments.

Requirement identifiers (CON-, FR-, NFR-, DEP-, V-) refer to the requirements document.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope

In scope: everything in the requirements' functional and non-functional groups, the manifest additions DEP-02, DEP-04, DEP-05 and DEP-10, the engine Stop (DEP-01), the shared-code move (DEP-06) and the delivery plan.

Separate work items, not designed here: the guides (DEP-08, DEP-09), the `ai-local/` to `ai/deprecated/` change (`dev/task.md`), the declaration of `ai/chat/` in propagation (DEP-03; specified in §9.1, implemented with `bin/propagate.sh`), and the removal of Overwatch (DEP-11; done in batch C2, §14.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Architecture

### 3.1 Components

| Component | Location | Owner | Role |
|---|---|---|---|
| Shared library | `ai/core/` | Framework | Providers, MCP client, manifest, stages, document parsing, state paths, engine control, atomic writes (§13.0) |
| GUI server | `ai/webui/src/` | Framework | HTTP server, security, services, plugin loader |
| GUI front end | `ai/webui/static/` | Framework | Shell, screen registry, core screens |
| Core plugins | `ai/webui/src/plugins/` | Framework | One plugin per screen (§11.0) |
| Start command | `ai/webui/start` | Framework | Starts the server in the foreground and opens the browser (FR-02-01) |
| GUI data | `ai/chat/` | Project | Profiles and sessions (§9.1) |
| Engine | `ai/engine/` | Framework | Unchanged role; uses `ai/core/`; gains Stop (§12.0) |

### 3.2 Process Model

```text
browser ──HTTP/SSE──> GUI server (one process, asyncio)
                        ├─ services ──> files in ai/ (read/write), readable paths (read)
                        ├─ chat ──────> model providers (oMLX, Mistral API), MCP servers (read-only tools)
                        ├─ subprocess > orchestrator.py (engine runs; detached, outlive the GUI)
                        ├─ subprocess > approve.py, git, test-target commands
                        └─ file watch > ai/state/ (run state, logs)
```

- The engine run is a detached process, started as `engine-mcp` does today, so it outlives the GUI (FR-02-03). The GUI never holds the only reference to a run: on start it reads `run.json` and the state files.
- All state the GUI shows is derived from project files on each request or file change. The GUI keeps no database; its only own data is `ai/chat/` (NFR-05, NFR-06).
- One GUI process per project (CON-02). Writes inside one process are serialised by a per-project lock, so two requests cannot interleave on the same file.
- File watching is a poll of modification times and sizes about once a second; no watcher package is added (v1.2). An area may hold several paths; the area `git` holds the repository's `HEAD`, `index`, `packed-refs` and `refs/`, so commits and approvals made outside the GUI refresh the services (v1.11).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Technology

| Concern | Choice | Reason |
|---|---|---|
| Language | Python, the engine's interpreter and virtual environment | Shared code with the engine (NFR-07) |
| Server | `aiohttp` (one package: HTTP server, Server-Sent Events, subprocess and file handling within asyncio) | Chat, MCP client, model calls and log following are asynchronous; one new dependency (NFR-08) |
| Live updates | Server-Sent Events (server to browser); actions are ordinary POST requests | One-way streams are all that is needed; simpler than WebSockets |
| Front end | Plain JavaScript modules and CSS, no build step | The prototype shows it is sufficient; no Node toolchain |
| Markdown and diff display | Small built-in renderers; no external libraries | Offline, no third-party code in the browser |
| Theme | CSS `light-dark()` following the system setting (FR-01-09) | As in the prototype |

`ai/webui/requirements.txt` lists `aiohttp` and `pyyaml`; the chat additionally uses the engine's `openai`, `anthropic` and `mcp` packages. The start command uses `$AIGO_PYTHON` if set, else `webui.python` from `ai/config.yaml`, else `python3`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Server Interface

### 5.1 Conventions

- JSON over HTTP on `127.0.0.1`. Reads are `GET`; every change is a `POST` with a JSON body (§6.0).
- Errors return `{"error": "<message>", "field": "<optional>"}` with a 4xx or 5xx status.
- Live data comes from one SSE stream per browser tab, `GET /api/events`, carrying typed events.

### 5.2 Endpoints

| Area | Endpoint | Purpose |
|---|---|---|
| Shell | `GET /api/shell` | Project, governance model and version, address, screen registry, help catalogue |
| Status | `GET /api/dashboard/`, `GET /api/dashboard/activity`, `GET /api/chat/bound`, `POST /api/chat/summary` | Cards, Waiting for you, pipeline counts, notices; recent GUI actions; load state of the bound models; project summary (FR-08; v1.30) |
| Work items | `GET /api/items`, `GET /api/items/{uuid}` | Stage report, next action, session info, details (FR-06) |
| Documents | `GET /api/docs`, `GET /api/docs/view?path=<document>`, `POST /api/docs/{uuid}/{kind}` | List, read in structured form (v1.5: by the path of a listed document, so closed documents and several documents of one kind are unambiguous; no other path is read), direct edit (FR-05-05) |
| Proposals | `POST /api/proposals/{id}/accept`, `…/reject`, `…/edit` | Decide on a proposal (FR-04) |
| Approvals | `POST /api/approvals` `{uuid, stage, commit_first}` | Run the approval sequence (FR-07) |
| Reviews | `POST /api/reviews`, `POST /api/reviews/commit-first` | Open a review card; ask the planner for the commit proposal of its documents (FR-07; v1.27) |
| Engine | `GET /api/engine/`, `GET /api/engine/runs`, `GET /api/engine/runs/{id}`, `POST /api/engine/start`, `…/stop`, `…/reset` | FR-09 |
| Tests | `GET /api/tests/?uuid=`, `GET /api/tests/runs/{id}`, `POST /api/tests/run`, `POST /api/tests/cancel` | FR-15 |
| Audits | `GET /api/audits/`, `GET /api/audits/report?path=`, `POST /api/audits/dispose`, `…/issue`, `…/task`, `…/ask`, `…/close`, `…/start` | FR-11 |
| Task register | `GET /api/tasks/`, `POST /api/tasks/action`, `…/add`, `…/start`, `…/ask` | FR-10 |
| Git | `GET /api/git/`, `GET /api/git/diff?path=`, `GET /api/git/diff-stat?path=`, `GET /api/git/log`, `GET /api/git/show?hash=`, `POST /api/git/commit`, `…/fetch`, `…/push`, `…/pull-rebase`, `…/rebase-continue`, `…/rebase-abort` | FR-12 |
| Logs | `GET /api/logs/`, `GET /api/logs/read?path=&offset=`, `POST /api/logs/collect` | FR-16 |
| Settings | `GET /api/settings/`, `POST /api/settings/` `{revision, values}` (whole draft, validated together), `GET /api/settings/data`, `POST /api/settings/trace` `{session}` or `{all: true}`, `GET /api/settings/release` | FR-13 |
| Chat | `GET /api/chat/sessions`, `POST /api/chat/sessions`, `POST /api/chat/{session}/messages`, `POST /api/chat/start-new` (the Project session started new; v1.34), profiles and model endpoints | FR-03 |
| Help | `GET /api/help/`, `GET /api/help/guide?name=` | FR-17 |

### 5.3 Events

| Event | Sent when |
|---|---|
| `state` | A watched file changes (`ai/workspace/`, `ai/task.md`, `ai/state/`, `ai/config.yaml`, `ai/chat/`, the repository's `HEAD`, index and refs (v1.11)); carries the areas to refresh |
| `engine.log` | New lines in the current run's log |
| `tests.output` | New output of a test run |
| `chat.delta` | Streamed tokens, reasoning and tool calls of a planner reply |
| `chat.message` | A complete message, proposal or card |
| `toast` | A short notice for the operator |

The browser re-fetches the affected areas on `state`; no screen holds state the server does not have.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Security

Threat: the GUI can write and run commands, so any web page in the operator's browser could try to reach it on localhost, including through DNS rebinding (NFR-01).

| Measure | Design |
|---|---|
| Bind address | `127.0.0.1` only; never `0.0.0.0` (CON-04) |
| Host check | Every request must carry `Host: 127.0.0.1:<port>` or `localhost:<port>`; otherwise 403 |
| Session token | 32 random bytes created at server start, never written to disk. The start command opens `http://127.0.0.1:<port>/?t=<token>`; the server exchanges it for an `HttpOnly`, `SameSite=Strict` cookie and redirects to `/` |
| Request token | Every POST also carries the token in an `X-AIGO-Token` header, read by the page from a meta tag; the cookie alone is not enough |
| Origin check | POST requests with an `Origin` other than the GUI's own are refused; a `GET` below `/api/` with a foreign `Origin`, or that the browser marks as coming from another site (`Sec-Fetch-Site`), too (v1.29) |
| No CORS | No `Access-Control-*` headers are ever sent |
| Secrets | API keys stay in the provider layer (Keychain or environment); they never reach the browser, sessions or logs (NFR-02). Provider error text is redacted with the existing `redact()` |
| Commands | Only commands from `ai/config.yaml` (test targets, gates) and the fixed engine, approval and git commands are run; no command text comes from the browser or from a model |

A restart of the server invalidates the token; the start command prints a new address.

Additions (v1.2): every page, static file and `GET` endpoint also requires the cookie, so a request without it gets 401; a `POST` without an `Origin` header is refused; responses carry `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'` and `X-Content-Type-Options: nosniff`, so the page has no inline script and cannot be framed.

Addition (v1.11): every response under `/api/` carries `Cache-Control: no-store`; the event stream keeps `no-cache`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Services

Each service is a Python module in `ai/webui/src/services/`, used by one or more plugins.

### 7.1 Work Items and Stages

- Wraps `stages.scan(project_root, manifest)` from `ai/core/` and adds: next action (FR-06-02), pause state from the task register (FR-10-05), session info from `ai/chat/`, last activity (latest commit or file change of the item's documents), test runs (§7.8).
- Next action, Waiting for you and notices are pure functions of the report, the task register, git state and `ai/chat/`; no model call (NFR-06).
- Amendment v1.3 (operator decisions 2026-12-03, work item 1c):
  - Engine status follows the engine's run record `run.json` with the rules Overwatch applies today (running, blocked, ship, ended, unknown, idle; stale markers ignored); the rules and the context-budget reading move to `ai/core/src/engine_control.py`. `engine-mcp` uses its state-file, BLOCKED and finished helpers with unchanged output; Overwatch keeps its copy until its removal.
  - A work item's title is the `title` field of its earliest-stage document (`<class>_info.title`), read by `ai/core/src/docs.py`, else the file-name part after the UUID.
  - The details panel lists each stage of the item's path with its evidence document and state, and the item's documents; related documents, audit reports, engine runs and document actions come with increments 2 to 4.
  - An item is closed when all its documents are in `closed/` folders. An item is finished (v1.32) when it is closed or when no stage of its path is left (it is accepted), also while documents of it are open; an item without a path is not finished. The task register (§7.6), the session archive and the trace rendering (§9.1) use this rule; the Work items screen still shows an item as closed only when its documents are.
- Amendment v1.10 (operator decisions 2026-12-11, increment 3 change 1): a stage with evidence also needs approval when an open document of it has the status that approval completes (`approval_status.from`), as after a status reset. The next action names the first stage that needs approval before any other missing entry, and "complete the <stage> document" when the stage's document exists. Each work item carries the engine result (`status`, `rc`) when the current run names it.
- Amendment v1.30 (operator decision 2026-12-22, change-3a3db5d6; FR-01-07, FR-06-04, FR-06-05, FR-08):
  - Waiting for you also lists the pending proposals that are no document (commit message, task entry, dispositions, audit index) and the open audit reports that need dispositions or closure.
  - The recent GUI actions are recorded in memory by one middleware with one table from POST route to text; the texts hold ids, paths, names and counts, never free text. The list starts empty with each start of the GUI.
  - Related documents of a work item are the files below `ai/workspace/` whose name holds its UUID or that its documents name; they are shown as text, read-only.
  - A document proposal of the open session opens in Documents when the reply ends, unless the operator has typed text in the active screen.
- Amendment v1.32 (change-78bead3c FR-05): the SHIP of an ad-hoc audit run (task file `audit-<text>-task.md`) is no evidence for a stage without a document after the loop stage. Such a stage then awaits approval only when the item's latest loop run in the run history (§7.5) ended SHIPPED.

### 7.2 Documents and Templates

- Reads documents into the structured form of the template metadata (§10.1): generated fields, fields, groups.
- Creates documents from a template skeleton: fills the generated fields (identifier, date, iteration, coupled references), Version History where the template has one, and copyright, then the accepted field and group values (FR-05-01). A document of one YAML block has no Table of Contents (v1.31).
- Writes atomically (temporary file, then replace) and runs `linter.py` on the written file; an ERROR rolls the write back (FR-04-03).
- Names a new document `<prefix>-<uuid>-<slug>.md`; the slug is the title in lowercase letters, digits and hyphens, cut after the last whole word within 40 characters (a first word longer than 40 is cut at 40) (v1.12).

### 7.3 Proposals

- A proposal is created by a planner tool call (§8.4) and stored as an event in the session file (§9.1).
- Session of a work item (v1.32, change-78bead3c FR-01): a create proposal without `uuid`, of a kind with coupled documents, belongs to the session's work item when the item has no document of that kind, active or closed; the GUI fills in the UUID. It starts a new work item when the kind started this one (no document of an earlier stage). Otherwise it is refused, with the UUID and the path of the existing document. The rule applies when the proposal is recorded, edited and accepted; a stated `uuid` is never changed.
- Accept: apply to the document (§7.2), leave the changed file for the Git screen of increment 3 (v1.8), reset the stage's approval if the document's content changed (FR-04-05), append an `accepted` event. For a new work item, the first accepted document creates the UUID: the service chooses an unused 8-character UUID (checked against `ai/workspace/`), links a new session to it with a `settings` event (v1.8: linking does not rename a session, NFR-05; the project session and item sessions are not linked) and, from increment 4, links the task-register row (FR-06-01, FR-10-06). All accepts and direct edits run under one writer lock (v1.8).
- Reject: append a `rejected` event with the reason and return the reason to the planner as the next user message (FR-04-02). A rejection whose reply cannot start (its model or profile is not usable) is refused before it is recorded (v1.13).
- Proposal actions (v1.12): the main action of every action row (Accept, Save, Send rejection) is filled in the accent colour. In Documents, Accept, Edit and Reject of a proposed new document sit in the details heading, which stays in view while the details area is at least 160 px high (below that it scrolls with the content, v1.13), and an editor's Save and Cancel stay in view at the bottom of the details while the editor is open.

### 7.4 Approvals

Sequence for `POST /api/approvals` (FR-07):

1. If the stage's document has a status that approval completes (from the template metadata, e.g. `proposed` → `approved`), set it.
2. If `commit_first`, commit the work item's uncommitted documents with the planner-drafted message (§7.7).
3. Run `approve.py <uuid> <stage>` as a subprocess from the project root (v1.9; the GUI imports no engine code, operator decision 2026-12-04); it records the blob hashes and commits `ai/approvals.yaml` with `approve: <uuid> <stage>`.
4. On failure in step 3, the status change of step 1 is reverted.

Review cards (v1.9, FR-07-01): Review and approve opens a review event in the work item's planner session with the stage's documents, their commit state and the linter findings, and asks the planner for an assessment, which the recording-only tool `assess_approval` adds. The card's Approve is the only approval path; it runs under the writer lock. Until batch A (§14.1) brings commit-first, Approve is allowed with uncommitted documents: the approval records them as they are, and the card says so (operator decision 2026-12-08).

Review binding (v1.10, operator decisions 2026-12-11): a review records the content it was opened on: the blob hashes of the stage's documents (the rule `approve.py` uses) or, for a stage without evidence, the engine result and the blob hashes of `work-summary.txt` and `awaiting-approval.md`. When that content changes, the review is superseded: a `supersede` event records the reason, the card loses Approve, Review and approve opens a new review, and an Approve on the superseded review is refused (409). A review recorded before v1.10 has no binding and counts as superseded. A failed approval reports an undone status change only when one was made.

### 7.5 Engine Control

- Start: through `ai/core/engine_control.py`, extracted from `engine-mcp`'s `start_engine` (detached `orchestrator.py`, `run.json`); `engine-mcp` uses the same module. Per-run model overrides pass `--worker-model` and `--reviewer-model` (FR-09-02). A paused or not-ready item is refused (FR-10-05).
- Monitor: watches `run.json`, `iteration.txt`, `BLOCKED.md`, `context-budget.md` and the current `engine_*.LOG`; new log lines go out as `engine.log` events; gate results are parsed from the log's gate lines (DP-03, decided v1.23: no gate record file; a gate line that cannot be parsed is shown as unknown, not hidden).
- Stop: §12.0. Reset: `orchestrator.py --mode reset`.
- History: archived logs in `ai/logs/` plus `run.json` records. The Engine screen shows the ten newest runs and a selected older one; a button shows all (v1.32). A forced stop (§12.0) also writes its line to the run's log, so the outcome stays "stopped" after a reset or a later run (v1.32).
- After SHIP, Review and accept is offered only while the item's acceptance awaits approval; a BLOCKED audit run offers no Return to stage (v1.32, change-78bead3c FR-05).
- Audit runs (FR-11-01): the same start path with the audit task (the `audit-index.md` in the state directory selects the audit recipes, as today).

### 7.6 Task Register

- Parses and writes the four-column table of `ai/task.md` (P00.20).
- Applies the manifest's task-register rules (§10.2): initial status for new rows, `Active` for rows of work items in progress, removal when the work item is finished (accepted, or all its documents closed; v1.32, §7.1), actions per status with reasons (FR-10).
- Every write is one atomic replacement of the file.

### 7.7 Git

- Uses the `git` command line in the project root; no git library.
- Status grouped by UUID taken from paths (`-<uuid>-`) (FR-12-01). Commit of selected paths only (`git commit -- <paths>`), with a `Co-Authored-By: planner (<provider>:<model>)` trailer when the planner drafted the message (FR-12-02).
- Push; on rejection, `git pull --rebase`; a stopped rebase reports the conflicting files and offers continue or abort (FR-12-05). No branch commands (FR-12-06).
- The Dashboard's Git card says "Not a git repository" only when git reports that the project is outside a repository; any other failure is shown as "Git unavailable:" with git's first error line (v1.12).

### 7.8 Tests

- Runs a test target's commands in order: prepare, run, collect (FR-15-04), each as a subprocess in the project root with output streamed as `tests.output` events; `{python}` and `{targets}` are substituted as in the gates.
- Refused while an engine run is in progress (FR-15-06). One test run at a time; cancel terminates the process group.
- A finished run is recorded in `ai/state/tests/<run-id>.json` (target, level, counts, status, output) for the run list (FR-15-08). Counts come from the pytest summary line, or from the exit status for other commands.

### 7.9 Audits

- Starts ad-hoc audits as engine runs (§7.5), lists `ai/workspace/audit/` reports, reads findings from the report's YAML.
- Records dispositions in the report (a `dispositions` block per finding) and closes the audit by moving the report and index to `closed/` (FR-11-05).
- Report formats (v1.26): engine audit reports `audit-<id>-report.md` use the finding format of the governance model's audit worker recipe (`## <path> :: <name>  [iteration N]` with Type, Location, Description and Severity lines; "No findings." entries are not findings); their findings are numbered F-1, F-2, … in file order. T08 audit documents carry their findings in YAML. Dispositions are kept in one fenced YAML block headed `dispositions:` at the end of the report, one entry per finding (`id`, `action` issue | task | none, `reason`, `ref`, `date`); the block is rewritten atomically under the writer lock. From v1.27 the GUI writes the line `<!-- aigo-gui: recorded dispositions -->` directly before the block and reads only a block with that line; the engine removes the marker from model-written text when it archives a report, and a block without it is ignored and reported (change-6a18c2a1).
- An audit run writes in the state folder only: when the audit recipes are selected and the task is not a T03 prompt, the worker's write scope is the state folder (v1.27, change-6a18c2a1).
- Complete listing (v1.29): text of a report that is in no known format is listed as a finding of unknown severity, an empty report too; findings with the same id are numbered. The engine's worker cannot write in `ai/workspace/audit/` unless the T03 deliverables name the file.
- Ad-hoc audit start (v1.26, operator decision 2026-12-20): Start audit takes a target (the project or a work item) and an auditor model, opens the target's planner session and asks the planner to propose the audit index with the proposal tool `propose_audit_index` (kind `audit-index`: target and an ordered list of items, each a project-relative path below the readable paths or the work item's deliverables, optionally `::<name>`). On Accept, under the writer lock, the GUI writes `<state_dir>/audit-index.md` (one unchecked line per item) and an audit task file `<state_dir>/audit-<id>-task.md` (id: the work item's UUID, or a new 8-hex id for the project; content: target, items file, criteria of the audit recipe) and starts a loop run with that task through `engine_control.start(..., audit=True)`. With `audit=True` the T03 tracking check is skipped only when the task file lies in the state folder and `audit-index.md` exists. The auditor model is passed as worker and reviewer model for the run; its default is the reviewer role's model (FR-11-02). The run is refused while the engine is busy or the item is paused (FR-11-01, FR-10-05). The engine selects the audit recipes and archives index and report at SHIP as `audit-<id>-index.md` and `audit-<id>-report.md`.

### 7.10 Logs

- Lists files matching `webui.log_patterns` within the readable paths; tails and follows them (FR-16).
- "Collect" runs a test target's collect command (§7.8).

### 7.11 Settings

- Reads `ai/config.yaml`, validates a whole draft (FR-13-04) and writes it once. Comments in the file are kept by editing only the changed keys' lines; a value that cannot be placed that way is reported, not guessed. *(See §16.0, DP-02.)*
- Settings screen (v1.27, batch B2): editable are the roles and the default planner, the gate commands, the whole-number values of `loop:`, the readable paths, log patterns and test targets, the port and the framework path; everything else in the file is edited by hand. All changes of a draft are placed in one text, checked together and written once. A list is rewritten as a whole; when it holds comments, the save is refused rather than losing them. Save is refused when the file changed since the draft was opened; the screen then takes over the new values and keeps the operator's own changes. Role changes are refused during an engine run; other changes apply to the next run. A role, the planner and the framework path are checked only when the draft changes them; an unchanged one whose provider, model or folder is not available gives a note after the save (v1.28).
- Release tab (v1.26, operator decision 2026-12-20): the installed version is the governance model's version (as the shell shows it); the update command is `<framework>/bin/propagate.sh <project root>`. The release check compares it with the governance version of a local framework clone when `webui.framework_path` is set (v1.27: read as `model.version` from that clone's `ai/governance/<name>/manifest.yaml`, which tracks `governance.md`), else it says that no framework path is configured. No network call.
- Model settings (v1.15): the GUI writes three kinds of value to `ai/config.yaml`: `roles.worker` and `roles.reviewer`, `webui.planner`, and `context.model_context_windows` entries. Only the lines of the changed value are edited or inserted; the new text must parse to the old configuration with exactly that change, or nothing is written; a layout that cannot be edited that way is reported. A project with only the legacy `omlx:` block gets a `roles:` block. Role changes are refused while an engine run is in progress (change-b5ecda1f; operator decisions 2026-12-16). A parent key the GUI cannot find as written (a quoted key, a byte order mark) is refused, never added a second time. The file is checked again immediately before the new file replaces it; an editor save in the instant of that replacement can still be lost (change-fede76db).

### 7.12 Help

- Serves the help catalogue (§10.3 plus the GUI's own texts) and the guides found in `ai/webui/doc/`, `ai/engine/doc/` and `ai/governance/<name>/doc/` (FR-17).

### 7.13 Screens (v1.23)

The prototype `dev/mockups/webui-prototype.html` is the reference for each screen's layout, controls, labels and their order wherever the requirements and this design say nothing (V-10). Where they differ, the requirements and this design apply. A session that departs from the prototype records the departure and its reason as a deviation in its implementation report.

| Screen | Prototype render function | Plugin id | Order | Batch |
|---|---|---|---|---|
| Dashboard | `vDashboard` | `dashboard` | 10 | C2 (parity) |
| Work items | `vItems` | `items` | 20 | C2 (parity) |
| Documents | `vDocuments` | `docs` | 30 | C2 (parity) |
| Task register | `vTasks` | `tasks` | 40 | B |
| Engine | `vEngine` | `engine` | 50 | A |
| Tests | `vTests` | `tests` | 60 | C1 |
| Audits | `vAudits` | `audits` | 70 | B |
| Logs | `vLogs` | `logs` | 80 | C1 |
| Git | `vGit` | `git` | 90 | A |
| Settings | `vSettings` | `settings` | 100 | B |
| Help | `vHelp` | `help` | 110 | C2 |

Not taken from the prototype:

- Prototype controls and simulated data: "Simulated outcome" on Engine and Tests, "simulate a conflict on pull" on Git, and texts marked "(simulated)"; the screens show real state only.
- The prototype's `ai/local/chat/` paths and its "Archiving" wording in the Settings Stored data tab; the paths are those of §9.1, and the action is trace rendering (FR-13-05).
- The prototype's note that Stop needs engine support that does not exist; batch A provides it (§12.0).
- Content the requirements defer (§8.0 of the requirements), for example the composer's reasoning level.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Planner Chat

The conversation header offers Archive for a session other than the Project session, and Restore and Delete permanently for an archived one, each confirmed; the Sessions pane has an Archived toggle (change-d94195f2). For the Project session it offers Start new, confirmed, when the session holds events (change-41d4378e). An archived session is shown read-only: the composer, the pickers and the message and card actions are disabled until it is restored (change-dc05ba17). In the Sessions pane only the list scrolls; its heading, buttons and search field stay in view (v1.32).

### 8.1 Providers and Streaming

- Uses `make_provider` and the `providers:` block from `ai/core/providers.py`. The planner's default binding is `webui.planner` (FR-13-03; v1.6: not under `roles:`, whose engine rules require worker and reviewer).
- Adds a `stream()` method to the provider interface (OpenAI-compatible and Anthropic), yielding text, reasoning and tool-call deltas. The engine keeps using `complete()`.
- Message content (v1.36, change-c174aa0a): a model replies with plain text or with a list of content chunks. `content_parts()` in `providers.py` converts both, for streamed and complete replies: a chunk of type `text` gives text, one of type `thinking` gives reasoning, in the order received. A chunk of another type is not shown and is logged once per reply, by its type only. The form of the content decides, not the model or provider name. The done event of a stream carries `native`, the original content as a list of chunks, when any of it came as a list. `native` is `None` as well when nothing remains of the list (`[]`, or empty text chunks without other keys) or when the content cannot be written as JSON; the next request then carries the text. The message event then has no key `native` (v1.37).
- Sampling (v1.36, change-c174aa0a): the shipped planner profile sets no sampling values, because some models refuse them; the provider's defaults apply. Values that the operator sets in a project profile or in Custom Parameters are sent as set, and a refusal is shown.
- Model tab (v1.15): three sections in the chat drawer: Planner (the session's model, with "Use as default for new sessions" writing `webui.planner`), Worker and Reviewer (the engine roles, each with a model picker and Save). Each section shows the model's details, load controls for oMLX, a context window field that writes the configuration fallback, and its provider's state (reachable or the last error, with the time of the last check). The chat picker shows full model names (change-b5ecda1f). An open Model tab is redrawn when ai/config.yaml or the engine state changes and when a reply of the open session ends; Load is disabled while the load state is unknown (change-fede76db).

### 8.2 Sessions and Context

Each request to the model is assembled as:

1. The profile's system prompt (governance-model planner profile, project profile, or custom).
2. A context block built without a model call: governance model and version, `ai/context.md`, the work item's stage report and next action (for a work-item session), and the open document if any.
3. The session's messages. When the estimated size reaches the context window limit, the oldest messages are replaced by one summary line each (role, time, first sentence); proposals and decisions are never dropped.

Project summary (v1.30, FR-08-06): the summary is a session event, not a message. Its text goes to the model only at the start of the next operator message, as decisions do, so the order of roles stays valid (change-3a3db5d6).

Context block additions (v1.10): for a work-item session, the engine result when the current run names the item and the stages that need approval; when the run shipped and a stage without evidence needs approval, the state folder's `work-summary.txt` and `awaiting-approval.md` (at most 8,000 characters each). The `approve.py` commands in the stage report's missing entries are replaced by a pointer to Review and approve. The review request is marked `origin: review`; it reaches the model as an operator message and cannot be edited or deleted.

Context window and request (v1.14): the window of the session's model is the provider's live value (oMLX `settings.max_context_window`, the Models API's `max_context_length`), else `context.model_context_windows`, else `context.context_window`, else 32,768; the Model tab names the source. Consecutive operator messages are merged into one in the request (contents joined by a blank line), so chat templates that require alternating roles accept a session with failed replies; the session file is unchanged (change-0ba10345). An operator message that follows a tool result directly (a reply that failed after its tool round) is preceded in the request by one assistant message stating that no reply was given, because some chat templates check alternation without tool calls and results (change-16b7d8f8). When messages are summarised, the summary ends before an operator message, so the request continues with an operator message (change-c618f79d).

Reply without an answer (v1.32, change-78bead3c FR-02): when a reply ends without text, an error event after the message names the reason: the model asked for another tool call after the limit of tool rounds, or it returned an empty reply. The message event is stored unchanged; in the request an assistant message without text and tool calls has the same placeholder as after an unanswered tool round, because providers refuse an empty one.

Native content (v1.36, change-c174aa0a): a reply that came as a list of content chunks is stored with its original content (`native`, §9.1) beside its text and reasoning. A later request carries the original content of that message only when its provider and model are those of the request; every other request carries the text, because another model may refuse chunks it did not produce. Tool calls stay in `tool_calls`, and a reply without text and without tool calls keeps its placeholder. The size estimate counts the text and the thinking of the original content where it is sent, so the context indicator and the summary of old messages take it into account.

Model choice (v1.11): a change of the model picker is saved to the session at once as a settings event. When the session's model is not usable, it stays selected and is marked unavailable with the reason, Send is disabled, and no other model is chosen without the operator. The model list can be refreshed, which builds the providers again.

Message actions (v1.7, FR-03-06): every message and error event has an id (e-<8 hex>; events written before v1.7 take l<line number>). A delete event hides the events it names from the view, the message count and later requests. The reply group of an operator message is the events after it up to the next operator message. Deleting a planner message deletes its reply group; deleting an operator message deletes it and its reply group; editing deletes it and everything after it and returns its text to the input; regenerating deletes the last reply group and runs a new reply on the same operator message. Copy is done in the browser. No action is offered while a reply runs. Removing a reply group supersedes the pending proposals recorded in it (v1.8). Decisions on proposals reach the model at the start of the next operator message, not as system messages (v1.8).

### 8.3 Tools

| Tool | Kind | Purpose |
|---|---|---|
| MCP read-only tools | `MCPClient.get_openai_tools(readonly=True)` | Reading project files, search (FR-03-10) |
| `work_status` | GUI, read-only | Stage report, next actions, stages that need approval and the engine result (v1.10) |
| `read_template`, `read_guide` | GUI, read-only | Templates and guides (FR-17-05) |
| `propose_document` | GUI, proposal | New document or one group revision (FR-04-04) |
| `propose_commit_message` | GUI, proposal | FR-12-02 |
| `propose_task_entry` | GUI, proposal | FR-10-07 |
| `propose_dispositions` | GUI, proposal | FR-11-06 |
| `assess_approval` | GUI, proposal | Fills the review card's assessment (FR-07-01) |

Proposal tools change no file: they record a proposal for the operator (CON-09). The chat never offers a tool that writes, approves or runs commands (CON-08). The number of tool rounds per reply is limited by the session setting.

### 8.4 Proposal Records

```yaml
id: p-<8 hex>
kind: document | commit | task | dispositions
op: create | group              # document proposals
uuid: <8 hex> | null            # null: first document of a new work item (in a session of a work item: §7.3)
doc: issue | change | prompt | test | result
fields: {…}                      # create
groups: {<group>: {…}}           # create or group
state: pending | accepted | rejected | superseded
reason: <text>                   # rejected
```

The GUI validates a proposal against the template metadata before showing it; an invalid proposal is returned to the planner as a tool error.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Storage and Configuration

### 9.1 `ai/chat/`

| Path | Format | Git |
|---|---|---|
| `ai/chat/profiles.yaml` | `profiles: [{name, prompt, sampling: {…}}]` | Committed |
| `ai/chat/sessions/<id>.jsonl` | One JSON event per line: `message`, `error`, `delete`, `settings`, `proposal`, `decision`, `review`, `assessment`, `approval`, `supersede`, `summary`, `card` | Ignored |
| `ai/chat/sessions/index.json` | Session id, kind (`project`, `item`, `new`), work item, title, profile, model, last use | Ignored |

- Sessions are append-only: a decision on a proposal is a new event, so a crash never corrupts earlier content (NFR-05).
- An assistant `message` event has the optional key `native` (v1.36, change-c174aa0a): the original content of a reply that came as a list of content chunks, beside `content` (text) and `reasoning`. Events without it are sent as text (§8.2); the browser does not use the key.
- A `delete` event hides events; a `settings` event records changes of Custom Parameters, the tool round limit, the profile and the title, so a rebuilt `index.json` keeps them (v1.7). Deleted text leaves the file only when the session is deleted permanently or rendered to the trace (FR-13-05). A session can be archived (a settings event archived: true; hidden from the session list, its file kept) and restored (archived: null). An archived session can be deleted permanently: its file and index entry are removed; this is the one exception to NFR-05. Archive and delete are refused for the Project session, a session linked to a work item that is not finished (§7.1, v1.32), a session with a pending proposal or an open review, and while a reply runs (change-d94195f2). Requests that write to an archived session are refused with 409, opening a review included; the exceptions are archive, restore and permanent delete, and a rename or delete of the session's profile, which keeps its profile reference valid (change-dc05ba17, change-ed2e387d).
- Start new (v1.34, change-41d4378e): the Project session is neither archived nor deleted; Start new turns its conversation into an archived session of kind `new`. `project.jsonl` is renamed to `new-<8 hex>.jsonl` with an unused id, one `settings` event with `title` (`Project <YYYY-MM-DD HH:MM>`) and `archived: true` is appended, and `index.json` is written with the entry under the new id. This rename is the one exception to the rule that session files are append-only and keep their name; no earlier line changes. If a step after the rename fails, `index.json` is removed and rebuilt from the files at the next read. Start new is refused with 409 while a reply or an action of the session runs, with a pending proposal or an open review, and for a Project session without a visible event. The Project session then starts with the default model, profile and tool rounds and without Custom Parameters. The archived session is an ordinary one: it can be restored or deleted permanently, and after a restore the first accepted document of a new work item links the session to that work item, as for every session of kind `new`. A document accepted in the Project session can create a work item too, but the Project session is never linked to it.
- Start new interrupted (v1.35, audit-41d4378e F-02): if the process ends between the rename and the writing of `index.json`, the GUI does not repair the state, because it does not compare a valid index with the files. The index then keeps the Project entry without its file: the conversation is in neither session list, the Project session shows no message, and its next message continues the old message count, Custom Parameters, tool rounds and creation time. No message is lost, and the Stored data tab shows the file as not in the session list. Repair by the operator: stop the GUI, delete `index.json` and start the GUI, which rebuilds the index from the files. The conversation is then listed as archived or, if the `settings` event was not written, as an ordinary session `New session <YYYY-MM-DD HH:MM>`. A repair by the GUI is deferred (`dev/task.md`).
- Propagation (DEP-03): `ai/chat/` is added to the declared project-owned paths; `bin/propagate.sh` never writes it; `.gitignore` gains `ai/chat/sessions/`.
- Trace rendering (FR-13-05; batch B2, v1.27): a session of a finished work item (§7.1, v1.32) is rendered once to `ai/workspace/trace/session-<uuid>.md` (Markdown, with the document conventions; further sessions of the same item `session-<uuid>.2.md`, `.3` and so on) and removed from `sessions/`. The file holds the visible messages, tool names with arguments, proposals with their outcome, reviews and approvals; the planner's reasoning, tool results and deleted messages are left out (operator decision 2026-12-22). The names match no pattern of `linter.py`, so quoted text is not checked as a document (DP-01). Keys of the configured providers are replaced in the file, and a trace folder that is or passes through a symbolic link is refused (v1.29).

### 9.2 `ai/config.yaml` Additions

```yaml
webui:
  planner: { provider: omlx, model: "<model>" }   # default planner (FR-13-03); v1.6: was roles.planner
  port: 8731
  python: "~/.venvs/ael/bin/python"                # optional
  readable_paths: [src/, tests/, logs/]
  log_patterns: ["logs/*.log", "logs/device/*.log"]
  framework_path: "~/GitHub/AI-Governance-and-Orchestration"   # optional; for the release check (v1.27)
  test_targets:
    - name: local
      prepare: ""
      run: "{python} -m pytest -q {targets}"
      collect: ""
      levels: [targeted, integration, full suite]
    - name: device
      location: "ssh: root@host.local"
      prepare: "bin/deploy.sh --stage"
      run: "ssh root@host.local 'bash /tmp/verify.sh'"
      collect: "bin/pull_logs.sh"
      levels: [system]
```

The tips switch is a browser preference (local storage), not project configuration.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Manifest Additions

All in `ai/governance/<name>/manifest.yaml` (CON-07); the manifest loader in `ai/core/` validates them.

### 10.1 Templates (DEP-02)

```yaml
documents:
  issue:
    template: templates/T06-issue.md
    root: issue_info
    folder: issues
    generated: [id, date, iteration, coupled_docs]
    fields: [title, status, severity, type]
    groups: {source: [origin, description], reproduction: [steps, frequency], behavior: [expected, actual]}
    approval_status: {from: null, to: null}
  change:
    template: templates/T07-change.md
    root: change_info
    folder: change
    generated: [id, date, iteration, coupled_docs]
    fields: [title, status, priority]
    groups: {…}
    approval_status: {from: proposed, to: approved}   # FR-07-02
  # prompt (T03), test (T04), result (T05), audit (T08): likewise
```

The allowed values of a field (for example the status values) are read from the template's schema section, not repeated in the manifest.

### 10.2 Task Register (DEP-04)

```yaml
task_register:
  statuses: [Active, Planned, "Open — not raised", Deferred, Parked]
  initial: "Open — not raised"
  linked: Active
  paused: [Deferred, Parked]
  reason_required: [defer, park, drop]
  actions:
    "Open — not raised": [plan, defer, park, drop, start]
    Planned: [defer, park, drop, start]
    Active: [defer, park]
    Deferred: [resume]
    Parked: [resume]
```

### 10.3 Help Texts (DEP-10)

```yaml
help:
  stages: {issue: "…", change: "…", prompt: "…", implement: "…", accept: "…"}
  statuses: {Active: "…", Planned: "…", …}
  documents: {issue: "…", change: "…", …}
```

### 10.4 Planner Profile (DEP-05)

`ai/governance/<name>/planner-profile.yaml`: `name`, `prompt` (or `prompt_file`, relative to the model folder), `sampling` (optional). Exactly one per governance model; shown read-only (FR-03-08).

The shipped profile has no `sampling` block (v1.36, change-c174aa0a): some models refuse sampling values, for example `mistral-5-flash` a `temperature`, and one profile serves all models. The provider's defaults apply.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Extensibility

A plugin is a folder with a `plugin.yaml`:

```yaml
id: tests
label: Tests
order: 60
screen: screen.js          # ES module exporting render(api) and optional badge(api)
routes: routes.py          # optional; register(app, ctx) adds /api/<id>/… endpoints
help: {screen: "…", buttons: {…}}
```

- The loader reads every plugin folder at startup, registers its routes under `/api/<id>/` and lists it in the screen registry (FR-01-02, NFR-03). The core services (§7.0) are passed to `register` as `ctx`.
- All screens of the requirements are core plugins in `ai/webui/src/plugins/`.
- `badge(api)` returns null or `{text, alert, label}`, shown in the screen's navigation button. The shell asks all screens in one round, in which equal requests share one answer (v1.30, FR-01-02, FR-08-02).
- Project or third-party plugins are not loaded in the first increments. A project-owned plugin folder (outside the framework-owned `ai/webui/`) is decided when there is a concrete plugin (DP-04).

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Engine Stop

Requirement FR-09-03, DEP-01: end a run and keep its state.

| Element | Design |
|---|---|
| Request | The GUI writes `ai/state/STOP` (content: time and requester) |
| Check | The orchestrator checks for `STOP` before each model call and between tool calls, phases and iterations |
| Exit | On `STOP` it finishes the current tool call, writes `STOPPED.md` (iteration, phase, reason), archives the log, records `stopped` in `run.json`, removes `STOP` and exits with a dedicated exit code |
| State | All other state files stay; a later start resumes nothing automatically, so the next run starts afresh from the same task |
| Fallback | If the process has not exited 60 seconds after `STOP`, the GUI sends `SIGTERM` to the process group and records `stopped (forced)` in `run.json` and, as one line, at the end of the run's log; a log that is or lies in a symbolic link is not written (v1.32) |
| Reset | `--mode reset` also removes `STOP` and `STOPPED.md` |

Changes to `orchestrator.py`, the state-file list and `engine-mcp` (a `stop_engine` tool) are part of batch A (§14.1).

[Return to Table of Contents](#table-of-contents)

---

## 13.0 Shared Code

DEP-06, NFR-07: modules used by both the engine and the GUI move to `ai/core/`.

| Module | From | Notes |
|---|---|---|
| `providers.py` | `ai/engine/src/` | Gains `stream()` (§8.1) |
| `mcp_client.py` | `ai/engine/src/` | Unchanged |
| `manifest.py` | `ai/engine/src/` | Validates the additions of §10.0 |
| `stages.py` | `ai/engine/src/` | Unchanged interface |
| `docs.py` | new | YAML-block parsing, now repeated in `linter.py`, `protocol_checker.py`, `stages.py` and Overwatch |
| `paths.py` | new | `state_dir` from `ai/config.yaml`, now repeated in `engine-mcp` and Overwatch |
| `atomic.py` | new | The atomic write, now repeated in `approve.py` and `orchestrator.py` |
| `engine_control.py` | `ai/engine/mcp/server.py` | Start, status, stop, reset |

The engine imports them from `ai/core/`; `ai/engine/src/` keeps the engine-only modules. The move is mechanical and has no behaviour change, verified by the full test suite before and after.

Amendment v1.1 (operator decision 2026-12-03):

- `providers.py` imports `parser.py` and `mcp_client.py` imports `scope.py`; since `ai/core/` imports no other component (`ai/core/README.md` §2.0), `parser.py` and `scope.py` move with them.
- Work item 1a is the move of `providers.py`, `mcp_client.py`, `manifest.py`, `stages.py`, `parser.py` and `scope.py` only. `docs.py`, `paths.py`, `atomic.py` and `engine_control.py` are not a mechanical move: the copies they replace differ in behaviour. Each is created in the increment that first needs it, with its own tests.
- The existing test modules of the moved code also exercise `orchestrator.py`, so they stay in `tests/engine/`; `tests/core/` receives tests that use `ai/core/` alone.
- `engine-mcp` runs a project's `stages.py` from `ai/core/src/`, or from `ai/engine/src/` when the project has not been propagated since the move.

[Return to Table of Contents](#table-of-contents)

---

## 14.0 Delivery Plan

Increments 1 and 2 were delivered as planned below. Increment 3 as delivered (changes 81d5b289, 94f50b11, 9796bd57 with their remediations; v1.10 to v1.13) was approval, review and live-check fixes; Engine control, Stop, run history and Git were not built. From v1.23 the remaining scope of increments 3 to 5 is delivered as the RC1 batches of §14.1; the table keeps the original plan for traceability. Overwatch stays in use until batch C2.

| Increment | Content | Requirements | Dependencies done here |
|---|---|---|---|
| 1 | `ai/core/` move; server, security, shell, plugin loader, SSE; Dashboard and Work items read-only; start command (v1.2: three work items — 1a `ai/core/` move; 1b server, security, start command, plugin loader, SSE, shell, `paths.py`; 1c read-only Dashboard and Work items, read-only part of `engine_control.py`) | CON-02 to CON-04, FR-01, FR-02, FR-06 (read), FR-08 (read), NFR-01, NFR-07 | DEP-06 |
| 2 | Chat (providers streaming, sessions, profiles, model and chat tabs, tools); proposals; Documents; approvals (v1.4: four work items — 2a template metadata, `ai/chat/` propagation, Documents read-only; 2b planner chat with the planner profile (v1.6: 2b1 chat core and chat region, 2b2 settings drawer, project profiles, model load and unload, message edit, delete and regenerate; v1.7: 2b2 as 2b2a settings drawer with the 2b1 live-check points and 2b2b message actions with settings events; the composer reasoning level deferred to the task register); 2c proposals and document writes with `atomic.py`; 2d approvals) | FR-03, FR-04, FR-05, FR-06-01, FR-07 | DEP-02, DEP-03 (propagation entry), DEP-05 |
| 3 | Engine control with Stop; run history; Git | FR-09, FR-12 | DEP-01 |
| 4 | Task register, Audits, Settings | FR-10, FR-11, FR-13 | DEP-04 |
| 5 | Tests, Logs, Help and tips; removal of Overwatch | FR-14, FR-15, FR-16, FR-17 | DEP-10, DEP-11 |

DEP-07 needs no change. The guides (DEP-08, DEP-09) are written alongside increment 5.

Amendment v1.2 (operator decisions 2026-12-03): a screen shows only what its increment can compute; the cards, columns and list entries whose data comes later (Planner card, chat session info, pause state, audits, test runs) are added by the increment that provides the data, without placeholders. `paths.py` is created in 1b and `engine-mcp` uses it; the read-only status functions of `engine_control.py` move to `ai/core/` in 1c and `engine-mcp` calls them; start, stop and reset follow in increment 3.

Amendment v1.4 (operator decisions 2026-12-04):

- Increment 2 is four work items, 2a to 2d (table above). DEP-05 (planner profile) is delivered with 2b, the first user of the profile; `atomic.py` with 2c, the first GUI write.
- Approvals (§7.4) run `approve.py <uuid> <stage>` as a subprocess with the engine's interpreter; the GUI does not import engine code.
- "Commit documents, then approve" (FR-07-03) and `propose_commit_message` come with the Git service (delivered with batch A, §14.1); before that, Approve was allowed with uncommitted documents (§7.4, v1.9).
- Template metadata (§10.1) follows one rule, checked by a test against the templates: each top-level key of a template's YAML other than the root, `version_history` and `metadata` is a group, holding that key's sub-keys; `fields` are the root's keys other than the generated ones.

### 14.1 RC1 Batches (v1.23)

RC1 is the full requirements scope (FR-01 to FR-17; operator decision 2026-12-18). It is delivered in five batches, each one work item (issue, change, prompt) under the RC1 rules of `dev/README.md` §7.1, with two sessions at a time (v1.24, operator decision 2026-12-19).

| Batch | Content | Requirements | Dependencies done here |
|---|---|---|---|
| A | Engine screen (status, start with run type and model overrides, Stop, Reset, SHIP and BLOCKED with Return to stage, current run with gate table and filtered log, run history); engine Stop in `orchestrator.py` and `engine-mcp` (§12.0); Git screen (§7.7); commit-first approvals and `propose_commit_message` (§7.4, FR-07-03); the approval-flow row of `dev/task.md` (audit-81d5b289 F-01, F-02; report-81d5b289 O-06, O-07) | FR-07-03, FR-09, FR-12 | DEP-01 |
| C1 | Tests (§7.8) and Logs (§7.10), using the existing read-only engine status for the refusal during a run (FR-15-06); test targets and log patterns read from `ai/config.yaml`, with a built-in local target `{python} -m pytest -q {targets}` (levels targeted, integration, full suite) and the engine logs as defaults when none are configured (v1.25) | FR-15 (except the second sentence of FR-15-08), FR-16 | — |
| B1 | Task register screen and service with the manifest rules (§7.6, §10.2), including the refusal of engine runs and audits for paused items in A's start path (FR-10-05); Audits screen with reports, dispositions, Ask planner, Close and the ad-hoc audit start (§7.9, v1.26) | FR-10, FR-11 | DEP-04 |
| B2 | Settings screen with all ten tabs and the config writer for the remaining keys (§7.11, DP-02), including trace rendering (§9.1), the Release tab (§7.11, v1.26) and the deferred config-writer findings of audit-b5ecda1f | FR-13 | — |
| C2 | Help and tips (§7.12, §10.3) for all screens; guides; removal of Overwatch; parity of Dashboard, Work items and Documents with the prototype (§7.13), including engine runs, audit reports and test runs in the work item details (FR-06-04) and the latest test result on the acceptance review card (FR-15-08, v1.25) | FR-06-04, FR-14, FR-15-08, FR-17 | DEP-08, DEP-09, DEP-10, DEP-11 |
| Hardening | All open low findings, observations and usability items of the web GUI in `dev/task.md`, including FR-01-10 (LC6-01), and those recorded during batches A to C2. Two work items (v1.27): services and engine with the macOS test failures (change-a0ffeb1d); screens, guides, documents and propagation (change-a4efecdd) | All | — |

Order (v1.24, v1.26): wave 1 runs A and C1 in parallel. Wave 2 runs B1 and C2 in parallel and starts when both wave 1 batches are merged; B2 follows B1 (operator decision 2026-12-20: B split into B1 and B2, two sessions at a time). Hardening follows wave 2. From 2026-12-22 (v1.27, operator decision) one session works through change-6a18c2a1 (remediation of B1), B2 and the two hardening work items in this order on one branch; the audits follow in a separate session. One combined live check against the prototype (V-10) follows hardening, then the release gate of `dev/README.md` §7.0.

### 14.2 Shared Touch Points (v1.23)

Files that the two batches of a wave both change, and how each batch may change them:

| File | Rule |
|---|---|
| `plugin.yaml` of each plugin | `id` and `order` as in §7.13; no other plugin's file is changed |
| `ai/webui/static/app.css` | Additions only, in a section headed by the plugin id; existing rules are not changed except by batch C2's parity work |
| `ai/webui/static/app.js` | Changed only by C2, for tips and the help button (FR-17-01, FR-17-04) |
| `ai/webui/src/services/status.py` (Waiting for you, notices) | Each batch adds its own entries in separate functions; existing entries are not changed |
| `ai/governance/<name>/manifest.yaml` | B1 adds `task_register:` (§10.2); C2 adds `help:` (§10.3); neither changes other keys |
| `ai/core/src/engine_control.py` | Changed by A in wave 1 and by B1 in wave 2 (pause refusal, `audit=True`); not by C1, C2 or B2 |
| `ai/webui/src/chat/` (tools, proposals, runner) | B1 adds the `propose_task_entry`, `propose_dispositions` and `propose_audit_index` kinds; C2 changes only the context and tools needed for help answers (FR-17-05) and the review card line (FR-15-08); both add, neither rewrites existing kinds |
| `ai/webui/static/app.js`, `chat.js` | C2 only (tips, help button, `api.openSession`); B1 uses the existing plugin API |
| Work item details (`plugins/items/`) | C2 only (FR-06-04 entries); B1 provides `services/tasks.py` and `services/audits.py` functions that C2's details may call after both merge |
| `dev/task.md`, `dev/design/`, `dev/requirements/` | Not changed by a session; deviations go in the implementation report |

The second of two parallel branches to merge is merged with `--no-ff` (CLAUDE.md §4.0).

[Return to Table of Contents](#table-of-contents)

---

## 15.0 Traceability

| Requirement | Design |
|---|---|
| CON-02, CON-04, FR-02 | §3.2, §6.0, §9.2 `webui.port` |
| CON-05, CON-06 | §7.0 (writes in `ai/`), §7.8 (test runs), §6.0 (commands) |
| CON-07 | §10.0 |
| CON-08, CON-09 | §7.4, §8.3 |
| CON-10, FR-03-12 | §9.1 |
| FR-01 | §4.0, §11.0 |
| FR-03 | §8.0 |
| FR-04, FR-05 | §7.2, §7.3, §8.4 |
| FR-06, FR-08 | §7.1, §5.2 |
| FR-07 | §7.4 |
| FR-09 | §7.5, §12.0 |
| FR-10 | §7.6, §10.2 |
| FR-11 | §7.9 |
| FR-12 | §7.7 |
| FR-13 | §7.11, §9.2 |
| FR-14 | §14.1 batch C2 |
| FR-15, FR-16 | §7.8, §7.10, §9.2 |
| FR-17 | §7.12, §10.3, §11.0 |
| NFR-01, NFR-02 | §6.0 |
| NFR-03 | §11.0 |
| NFR-04 | §7.3, §7.4, §7.7 |
| NFR-05 | §3.2, §7.2, §9.1 |
| NFR-06 | §7.1, §8.2 |
| NFR-07 | §13.0 |
| NFR-08 | §4.0 |
| NFR-09 | §14.0, §14.1 (tests per increment and batch) |
| V-10 | §7.13, §14.1 |

[Return to Table of Contents](#table-of-contents)

---

## 16.0 Open Design Points

| ID | Point | Proposed handling |
|---|---|---|
| DP-01 | Rendered sessions in `ai/workspace/trace/` must pass `linter.py` | Resolved in v1.27: `session-<uuid>.md` matches no pattern of the linter and is not checked (§9.1) |
| DP-02 | Writing `ai/config.yaml` without losing its comments (§7.11) | Line-based update with a semantic check, built for roles, `webui.planner` and `context.model_context_windows` in v1.15 (change-b5ecda1f); other keys with the Settings screen in batch B; a key the writer cannot place is reported, and a round-trip YAML library is considered only after RC1 (a new dependency) |
| DP-03 | Gate results are parsed from log lines (§7.5) | **Decided v1.23 (operator decision 2026-12-18):** parse the log's gate lines; no gate record file |
| DP-04 | Location of project-owned plugins | Decided with the first concrete plugin |
| DP-05 | Mistral API sampling parameters (requirements OQ-02) | **Resolved:** requirements v1.1 OQ-02; confirmed in the RC1 live check |

[Return to Table of Contents](#table-of-contents)

---

## References

Internal documents only:

- `dev/requirements/requirements-7d400678-web-gui.md` v1.6
- `dev/proposals/proposal-5bcd46ad-ai-go-pivot.md` v0.12
- `dev/design/design-14e05e35-engine-generalisation.md` (manifest, providers, stage tracking)
- `dev/mockups/webui-prototype.html`

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-11-30 | Initial draft: architecture, technology (aiohttp, SSE, plain JavaScript), interface, security, services, planner chat with proposal tools, storage, manifest additions, plugins, engine Stop, shared code, five delivery increments, open design points |
| 1.0 | 2026-11-30 | Approved by the operator (status line and this row added 2026-12-03) |
| 1.1 | 2026-12-03 | §13.0 amended: `parser.py` and `scope.py` move with their dependants; work item 1a is the move only; `docs.py`, `paths.py`, `atomic.py`, `engine_control.py` created in the increment that first needs them; tests of the moved code stay in `tests/engine/`; `engine-mcp` falls back to `ai/engine/src/stages.py` (operator decision 2026-12-03) |
| 1.2 | 2026-12-03 | §3.2 polling file watch; §6.0 cookie on every request, Origin required on POST, CSP and nosniff; §14.0 increment 1 as work items 1a, 1b, 1c, screens without placeholders, `paths.py` in 1b and read-only `engine_control.py` in 1c, both used by `engine-mcp` (operator decisions 2026-12-03) |
| 1.3 | 2026-12-03 | §7.1 work item 1c: engine status from `run.json` with Overwatch's rules in `engine_control.py`; title from the earliest document's title field (`docs.py`); details panel scope; closed item definition (operator decisions 2026-12-03) |
| 1.4 | 2026-12-04 | §14.0 increment 2 as work items 2a to 2d; planner profile in 2b, `atomic.py` in 2c; approvals by subprocess; commit-first deferred to increment 3; template metadata rule (operator decisions 2026-12-04) |
| 1.5 | 2026-12-04 | §5.2 document view by path of a listed document (change-b82c3087 amendment 1, operator approval 2026-12-04) |
| 1.6 | 2026-12-04 | §8.1, §9.2 default planner binding `webui.planner` instead of `roles.planner`; §14.0 work item 2b as 2b1 and 2b2; planner profile text drafted by the planner for operator approval (operator decisions 2026-12-04) |
| 1.7 | 2026-12-07 | §8.2 message ids, delete events, reply groups, edit and regenerate; §9.1 `error`, `delete` and `settings` events; §14.0 work item 2b2 as 2b2a and 2b2b, reasoning level deferred (operator decisions 2026-12-07) |
| 1.8 | 2026-12-07 | §7.3 new work items link a new session, never rename it; the project session is not linked; files left for the Git screen; one writer lock; §8.2 message actions supersede proposals; decisions in the next operator message (operator decisions 2026-12-07) |
| 1.9 | 2026-12-08 | §7.4 approve.py as a subprocess; review cards with the planner assessment (`assess_approval`); approval allowed with uncommitted documents until increment 3; §9.1 `assessment` and `approval` events (operator decisions 2026-12-04 and 2026-12-08) |
| 1.10 | 2026-12-11 | §7.1 approval after a status reset, next action, engine result per work item; §7.4 review binding and superseded reviews; §8.2 engine result and evidence in the context block, approve.py pointer, review request origin; §8.3 `work_status`; §9.1 `supersede` events (change-81d5b289; operator decisions 2026-12-10 and 2026-12-11) |
| 1.11 | 2026-12-11 | §3.2 several paths per watched area and the `git` area; §5.3 `state` events for git changes; §6.0 `Cache-Control: no-store` on API responses; §8.2 model choice saved and never replaced silently, model list refresh (change-94f50b11; operator agreement 2026-12-11) |
| 1.12 | 2026-12-12 | §7.2 whole-word file-name slug; §7.3 proposal actions filled and kept in view; §7.7 git failure message of the Dashboard (change-9796bd57; operator decisions 2026-12-12) |
| 1.13 | 2026-12-12 | §7.3 details heading not sticky below 160 px; rejection validated before it is recorded (change-c797fb0f; operator decision 2026-12-12) |
| 1.14 | 2026-12-16 | §8.2 context window from the provider first; consecutive operator messages merged in the request (change-0ba10345; operator decision 2026-12-16) |
| 1.15 | 2026-12-16 | §7.11 model settings written to `ai/config.yaml`; §8.1 Model tab with Planner, Worker and Reviewer; §16.0 DP-02 (change-b5ecda1f; operator decisions 2026-12-16) |
| 1.16 | 2026-12-17 | §8.2 placeholder assistant message after an unanswered tool round (change-16b7d8f8; live check LC4-02) |
| 1.17 | 2026-12-17 | §8.2 the summary ends before an operator message (change-c618f79d; audit-16b7d8f8 F-01) |
| 1.18 | 2026-12-17 | §7.11 writer refusals and the remaining race; §8.1 Model tab redraws and Load while unknown (change-fede76db) |
| 1.19 | 2026-12-17 | §8.0, §9.1 session archive, restore and permanent delete (change-d94195f2; operator request R-07) |
| 1.20 | 2026-12-17 | §9.1 wording: deleted text leaves the file on permanent delete or trace rendering; the FR-13-05 rendering is named trace rendering, not archive (audit-d94195f2 F-01) |
| 1.21 | 2026-12-17 | §8.0, §9.1 archived sessions read-only (change-dc05ba17; audit-d94195f2 O-03) |
| 1.22 | 2026-12-18 | §9.1 archived-session write refusal: opening a review included; the stated exceptions (change-ed2e387d; audit-dc05ba17 F-01) |
| 1.23 | 2026-12-19 | Approved by the operator 2026-12-19. RC1 plan (operator decisions 2026-12-18): §7.13 Screens (prototype as reference, plugin ids and order, exclusions); §14.0 increment 3 as delivered; §14.1 RC1 batches A, B, C and hardening; §14.2 shared touch points; §7.4, §12.0 and §2.0 point to the batches; §7.5 and DP-03 gate results from the log; §9.1 and DP-01 trace naming in batch B; DP-02 in batch B; DP-05 resolved; requirements v1.1; traceability FR-14, V-10 |
| 1.24 | 2026-12-19 | Approved by the operator 2026-12-19. §14.1 two sessions at a time: batch C split into C1 (Tests, Logs) and C2 (Help and tips, guides, Overwatch removal, parity); wave 1 A and C1, wave 2 B and C2; pause refusal (FR-10-05) moved to B; §14.2 per wave, `engine_control.py` row; §2.0, §7.13, traceability updated |
| 1.25 | 2026-12-19 | Operator decisions 2026-12-19: §14.1 C1 defaults (built-in local test target, engine logs); the FR-15-08 review-card line and the FR-06-04 details entries moved to C2, because A changes the review code |
| 1.26 | 2026-12-20 | Operator decisions 2026-12-20: §14.1 B split into B1 (Task register, Audits) and B2 (Settings); B1 runs with C2, B2 follows B1; §7.9 report formats, dispositions block and ad-hoc audit start through a planner-proposed audit index; §7.11 Release tab without network call; §14.2 touch points of B1 and C2. Overwatch document edits by the C2 session (governance 12.19) |
| 1.27 | 2026-12-22 | §5.2 routes aligned with the code (audit-c33c9452 D-02; audit-4ada53af D-13, D-20) and the Settings routes; §7.9 marker of recorded dispositions and write scope of audit runs (change-6a18c2a1); §7.11 Settings screen, framework version from the manifest; §9.1 trace rendering: names and content (operator decision 2026-12-22), DP-01 resolved; §9.2 `framework_path`; §14.1 hardening as two work items, one session with audits afterwards (operator decision 2026-12-22) |
| 1.28 | 2026-12-22 | §7.11 unchanged roles, planner and framework path do not stop a save (change-a4efecdd FR-09; operator decision 2026-12-22) |
| 1.29 | 2026-12-22 | §6.0 Origin rule for GET; §7.9 complete listing of findings, protected audit folder; §9.1 keys replaced and links refused in trace rendering (change-9dac8a16; approved by the operator 2026-12-22) |
| 1.30 | 2026-12-22 | §5.2, §7.1 project summary, recent GUI actions, load state, complete Waiting for you, related documents, opening of proposals; §8.2, §9.1 `summary` event; §11.0 `badge(api)` (change-3a3db5d6; operator decision 2026-12-22) |
| 1.31 | 2026-12-22 | §7.2 no Table of Contents in documents of one YAML block; requirements v1.2 (report-3a3db5d6 §1.0; operator decision 2026-12-22) |
| 1.32 | 2026-12-24 | §7.1 finished work items, SHIP of an audit run; §7.3, §8.4 proposals of a linked session; §7.5 run history, buttons after a run; §7.6 removal of a row; §8.0 session list; §8.2 reply without an answer; §9.1 sessions of finished items; §12.0 log line of a forced stop; requirements v1.4 (change-78bead3c) |
| 1.33 | 2026-12-28 | §3.2 interpreter order as built (report-52008531 Finding 2); §14.0 commit-first statement aligned with §7.4 (report-c43bcc5c Finding 1) |
| 1.34 | 2026-12-29 | §5.2, §7.3, §8.0, §9.1 the Project session started new, the rename of its file; requirements v1.5 (change-41d4378e; operator decision 2026-12-29) |
| 1.35 | 2026-12-30 | §9.1 Start new interrupted: effects and repair; linking of a restored conversation (audit-41d4378e F-02, F-07; operator decision 2026-12-30) |
| 1.36 | 2026-12-30 | §8.1 conversion of message content, no sampling values in the shipped profile; §8.2 native content sent to the same provider and model; §9.1 key `native` of message events; §10.4 `sampling` optional; requirements v1.6 (change-c174aa0a) |
| 1.37 | 2027-01-02 | §8.1 `native` is `None` when nothing remains of the list or it cannot be written as JSON (change-c174aa0a; report-c174aa0a Q-01, Q-05) |

---

Copyright (c) 2026 William Watson. MIT License.
