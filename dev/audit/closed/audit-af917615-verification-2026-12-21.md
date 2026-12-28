# Verification Audit — RC1 Batch B1: Task Register and Audits Screens (change-af917615)

Created: 2026 December 21

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations](#40-report-deviations)
- [5.0 Security](#50-security)
- [6.0 Concurrency](#60-concurrency)
- [7.0 Merge Resolution](#70-merge-resolution)
- [8.0 Mutations, Suite and Checkers](#80-mutations-suite-and-checkers)
- [9.0 Findings](#90-findings)
- [10.0 Observations](#100-observations)
- [11.0 T08 Record](#110-t08-record)
- [12.0 Stop Condition and Recommendation](#120-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-af917615 (RC1 batch B1): the manifest's `task_register` block, the task register service and screen, paused work items, the audit service and screen, dispositions, and the ad-hoc audit start through a planner-proposed audit index.
  - Claims audited: change-af917615 v1.1, prompt-af917615 (closed), report-af917615 v1.0. The code was read and run.
- **State audited:** `origin/main` at `8576dba`, the merge of `claude/keen-darwin-1oivuh` (`b307f21`) into `b194950`. The merge had conflicts in `manifest.py`, `manifest.yaml`, `items.py`, `status.py` and `app.css` with change-9d647a8e and change-250201d5.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change. It changed no file other than this audit.
- **Verdict:**
  - FR-01 to FR-08 met against the code (§3.0). F-02 qualifies FR-06, and F-03 qualifies FR-04.
  - Report §5.0: 24 of 29 items accepted. D-01, D-18, D-21, D-23 and the shown-model part of D-08 are accepted with a finding (§4.0).
  - M1 to M11 are each killed, each in its own copy with the full offline suite. Four extra probes: three killed, one survives (X4, §8.0).
  - Suite at `8576dba`: **1 failed**, 1712 passed, 2 skipped. The failure is `test_h5_every_screen_has_a_catalogue_entry`, and the merge introduced it (F-01). `linter.py dev`: 0 errors, 4 warnings. `protocol_checker.py dev`: 0 errors, 0 warnings.
- **Findings:** 2 medium (1 security-relevant), 3 low, 4 info (2 security-relevant), listed in §9.0.
  - **F-01 (medium):** `main` fails the full suite after the merge. `help-catalogue.yaml` has no entries for the new `tasks` and `audits` screens.
  - **F-02 (medium, security-relevant):** the auditor model's own report text can mark its findings as disposed, or hide them, so that Close succeeds. This happens with a `dispositions:` block or a `- No findings.` line inside a finding block.
- **Stop condition (P02.11): not met.** F-01 and F-02 are medium, and F-02 is security-relevant. Both fall in the single remediation round of dev/README.md §7.1 rule 3 (§12.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - CLAUDE.md; dev/README.md §7.1; change-af917615 v1.1; prompt-af917615 (closed); report-af917615 v1.0.
  - requirements-7d400678 FR-04-06, FR-09-01, FR-10, FR-11, CON-07, CON-09, NFR-06, DEP-04.
  - design-7d400678 v1.26 §7.9 and §14.2, as they bear on §7.5, §7.6 and §10.2.
  - The audit-work recipe finding format; audit-9d647a8e (O-02) and the dev/task.md row for the RC1 plan.
- **Code read:**
  - Core: `ai/core/src/manifest.py` (`_load_task_register`, `known_statuses`) and `engine_control.py` (`start`, `audit`).
  - Services: `services/tasks.py` and `services/audits.py` in full; the diffs of `services/items.py` and `services/status.py`.
  - Chat: the diffs of `chat/runner.py`, `chat/proposals.py` and `chat/tools.py`.
  - Plugins: `plugins/tasks/` and `plugins/audits/` (routes, screens), and the diff of `plugins/engine/routes.py` with its stop and force-stop paths.
  - Shell and other: `static/app.js` `openSession`, `static/chat.js` `openItem` and `openExisting`, `chat/sessions.py` `ID_PATTERN`, `security.py`, `help-catalogue.yaml`, `guide-webui.md`; the combined diff of the merge (`git show --cc 8576dba`).
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, Node 22.23.5. Offline.
- **Runs:**
  - Full suite `python3 -m pytest tests/engine tests/webui tests/core -q` at `8576dba`.
  - Both checkers on `dev/` at `8576dba`.
  - `tests/webui/test_webui_help.py` at the first parent `b194950` (36 passed).
  - Mutations M1 to M11 and probes X1 to X4, each in its own `git worktree` of `8576dba` with the full offline suite, three copies at a time (§8.0).
- **Probes (scratch, not committed):**
  - **P1:** an engine report holding a fenced `yaml` `dispositions:` block written in the report body, then `audits.report` and `audits.close`.
  - **P2:** an engine report finding block with Type, Location, Description and Severity lines and a `- No findings.` line.
  - **P3:** `tasks.link_locked` called twice for the same row key with two UUIDs.
- **Not re-run:** smoke S1 to S6, which need the stub providers and browser set-up of report §3.0. The session-opening path after the merge is covered by the unit tests with a stubbed api (§7.0, O-05).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `manifest.yaml` `task_register` matches design §10.2 (statuses, initial, linked, paused, reason_required, actions). `_load_task_register` checks:<br>• the statuses are a non-empty, unique list of strings<br>• `initial` and `linked` are among the statuses<br>• `paused` is a subset of the statuses<br>• the reasons and action values are among `TASK_ACTIONS`<br>• the action keys are statuses<br>Each error names its key, for example `task_register.actions.Planned` (T1; M1 killed). Without the block, the manifest loads with `task_register: None` and the register is read-only with a notice. CON-07: the actions, labels and statuses served to the screen come from the manifest | Met |
| FR-02 | `parse` takes the first `ID \| Item \| Status \| References` table. `render` keeps the lines outside changed rows byte for byte, CRLF included (T2; M2 killed). Status keyword, note and `<!-- prev: -->` handling work as specified (T3, T4; M3 and M4 killed). The automatic facts behave as specified (T5; M5 killed):<br>• linked status unless paused<br>• the row is removed when the item is closed<br>• references from document names<br>Writes run under `writer.LOCK`, re-read the file first and replace it atomically. Missing file and file without a table are handled. Read-only mode still writes the automatic facts (F-08) | Met (F-08) |
| FR-03 | `paused_map` and `paused` are applied in four places:<br>• engine `_ready_items` leaves the item out<br>• `POST /api/engine/start` refuses with 409 `paused: …` before other checks (M6 killed)<br>• `start_refusal` refuses the audit start (route and Accept)<br>• `status.without_paused` filters the ready entries, and `items.with_paused` sets the next action `Paused (…)`, except for an approval by You (D-05)<br>`engine_control` imports nothing from the GUI | Met |
| FR-04 | `POST /api/tasks/start` checks `start_row`, then `send('new', item, {task_row})`. The first accepted document that creates a work item links the row inside one `writer.LOCK` hold (`_apply_linking_row`; T7; M7 killed). `propose_task_entry` and `validate_task` work as specified, and Accept appends the row and records `audit_ref` (T8, T12). `POST /api/tasks/add` exists. Two Start sessions for one row relink it (F-03) | Met (F-03) |
| FR-05 | Plugin `tasks`, order 40. Routes as specified. The screen has chips, the allowed actions, inline reasons, `window.confirm` before Drop, a UUID link, Add and Ask planner. No `innerHTML` or inline style (T18) | Met, subject to V-10 |
| FR-06 | Both report formats are parsed (T9; M8 killed). The dispositions block is written as specified (T10). Issue, task and none work (T11, T12). Close works with `git mv` or a plain move (T13; M9 killed). `propose_dispositions` is applied in order (T14). The autonomy recommendation is read-only. The block and the finding list are read from text the auditor model writes (F-02) | Met (F-02) |
| FR-07 | The start refusals work (T15). `check_index` refuses items:<br>• outside the project<br>• containing `..`<br>• with a leading `-`<br>• that are absolute or start with `~`<br>• that are missing<br>• not below the readable paths or deliverables<br>• beyond 1 to 200 items<br>(T16; M10 killed.) Accept writes `audit-index.md` and `audit-<id>-task.md` under `writer.LOCK`. It then calls `engine_control.start(audit=True)` with one model for worker and reviewer, defaulting to the reviewer role's model. A failed start removes both files. `start(audit=True)` requires a task file in the state folder and `audit-index.md` (T17; M11, X1 killed). The run type `audit` comes from `_ready_items` and the runs list | Met (F-04, F-06) |
| FR-08 | Plugin `audits`, order 70, with eight routes. The screen follows `vAudits`. Close is enabled only with no open finding and asks `window.confirm`. The plugins README §4.0 has rows for tasks and audits | Met, subject to V-10 |
| Success criteria | T1 to T18 pass. M1 to M11 are killed. The report's own suite and checkers were clean on the branch. **On `main` after the merge the suite has 1 failure (F-01)** | Not met on `main` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations

| Item | Assessment |
|---|---|
| D-01 row key `sha1(text)[:12]-n` | **Accept.** The rule is recorded as FR-04 asks. Two consequences go to findings and observations: Start sessions for one row (F-03), and the occurrence shift after an earlier duplicate is dropped (O-07) |
| D-02 status keyword, longest status followed by " — ", end or a non-alphanumeric | **Accept.** It reads `Active — operator` style cells of existing registers |
| D-03 references are the document file names | **Accept** (FR-10-08) |
| D-04 linked status replaces the cell and drops the note | **Accept** |
| D-05 paused does not replace an approval by You | **Accept** (FR-10-05: documents can still be approved) |
| D-06 `service_of` by type through `request.config_dict` | **Accept.** One ChatService per process |
| D-07 `writer._apply_locked` inside one `writer.LOCK` hold | **Accept.** It uses a private function of `writer.py`, which was not a deliverable; for hardening, make it public |
| D-08 new kinds stored as `op: create` for the generic card | **Accept.** The card text "new work item" stays for hardening (report O-01). The audit-index card shows the model (F-06) |
| D-09, D-10 | **Accept** |
| D-11 register writes clear the dashboard cache; `with_paused` on each cached read | **Accept.** Matches O-02 and O-04 of the report |
| D-12 Drop's reason required but not stored | **Accept.** FR-10-04 requires the reason; it names no place for it once the row is removed |
| D-13 to D-17 | **Accept.** D-13: T08 ids "as written" must match `^[A-Za-z]{1,3}-\d{1,4}$` to be disposed (O-08) |
| D-18 issue sessions opened before the single write | **Accept with finding F-05.** A refused write leaves the sessions open, and a repeated Accept opens them again |
| D-19, D-20 | **Accept** |
| D-21 the start route holds no lock; Accept writes under `writer.LOCK` | **Accept with finding F-04.** The route writes nothing, which is correct. Accept, however, launches the engine under `writer.LOCK` while the Engine screen launches under `ctx.write_lock`, so neither excludes the other (§6.0) |
| D-22 audit process reaped by a daemon thread (with O-07) | **Accept** (§6.0). Stop and force stop find the run through `run.json` or `mcp-run.json` and signal 0. The daemon thread reaps at exit, so liveness does not stay true for a zombie |
| D-23 model carried by the proposal | **Accept with finding F-06 (info)** |
| D-24 to D-29 | **Accept.** D-25 is the layout fix `cf4e9ad`. D-27 leaves the route test to `test_fr08_routes` and T18, which pass. D-29 keeps `assess_approval` and `propose_document` last |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Security

### 5.1 Report, Finding and Index Paths

- **Report paths** (`audits.report_path`) are refused in these cases:
  - not a string, empty, longer than 300 characters, or holding NUL;
  - absolute, holding a `..` part, or not ending in `.md`;
  - a parent folder that is not lexically `ai/workspace/audit` or `ai/workspace/audit/closed` (case differences are therefore refused);
  - a file that is missing or a symlink;
  - a file that parses as neither report format.

  Mutating routes then require an open report. `reports()` skips symlinks itself. The symlink refusal of `report_path` has no test: probe X4 survives (F-07).
- **Finding ids:** `FINDING_ID` `^[A-Za-z]{1,3}-\d{1,4}$`, looked up in the parsed report. `audit_ref` must be exactly two tokens; both are re-checked under the lock at Accept.
- **Audit index items** (`_index_item`) are refused in these cases:
  - not a single line, or longer than 400 characters;
  - a `::name` that does not match `^[A-Za-z_][A-Za-z0-9_.]{0,199}$` (so `a::b::c` is refused);
  - an empty path, or one with a leading `-`;
  - an absolute path, a path starting with `~`, or a `..` part on either slash.

  The path is then resolved with symlinks followed and must lie inside the resolved project (X2 killed). The comparison with the readable paths and deliverables uses the resolved relative path, so a link inside a readable root to another part of the project is refused (T16 covers a link to `/etc`). On a case-insensitive file system a different case spelling resolves but fails the case-sensitive prefix test, so it is refused, not widened. **No finding.**
- **Row keys:** `^[0-9a-f]{12}-\d{1,6}$`. Targets: `project` or `^[0-9a-f]{8}$`. Model names: `^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$`, so no option-like value.

### 5.2 Writes to `ai/task.md`

- `_check_text` serves item, reason and references, both from the browser and from proposals. It refuses:
  - empty text and any `\n` or `\r`;
  - `|` (X3 killed);
  - `<!--` and `-->`;
  - text over the limit.

  Other Unicode line separators (`\x0b`, `\x0c`, `\x1c`–`\x1e`, `\x85`, `\u2028`, `\u2029`) are whitespace for `str.split()`, so the normalisation turns them into spaces before the row is built. `_row_line` always puts a space before the closing `|`, so a trailing backslash cannot escape it.
- **The prev comment:** written as `<!-- prev: X -->`, with `--` in X replaced by `—`, so the stored status cannot close the comment early. `_PREV` anchors at the end of the cell. On Resume the prev text is copied back unvalidated; it can only come from the file itself (O-07).
- **No table injection found.**

### 5.3 Dispositions Block

- The GUI-written block is `yaml.safe_dump` of entries whose values are a checked finding id, one of three actions, a one-line reason, a server-built ref and a date. A reason of exactly ` ``` ` is dumped quoted, and no dumped line starts with a fence. The block cannot break its own fence or inject lines.
- **Reading is the weakness (F-02).** An engine report, `audit-report.md`, is written entirely by the auditor model through the audit-work recipe. The model reads the audited source, so the text can carry prompt injection.
  - **Fake dispositions:** `read_dispositions` takes the last fenced `yaml` block whose body starts `dispositions:`, wherever it stands. **P1:** a report body holding such a block shows F-1 as disposed (`none — accepted risk`) with no operator action. Close then succeeds and moves the report to `closed/`.
  - **Hidden findings:** `engine_findings` drops a whole block when any line in it starts with `- No findings`, even when the block has Type, Location, Description and Severity lines. **P2:** a high security finding followed by `- No findings.` is not listed and not counted, and the audit can be closed without it.
  - **Severity:** medium, security-relevant. The audit record, which FR-11-05 makes the place where dispositions are recorded, can be altered by model output.

### 5.4 Git and Engine Commands

- `close` runs `git ls-files --error-unmatch -- <rel>` and `git mv -- <rel> <dst>` with argument lists. `rel` is a validated report or index path below the audit folder; `dst` is `closed/<name>`. `--` precedes the paths.
- `engine_control.start` builds the command as an argument list:
  - `task` is the GUI-written state-folder file;
  - the models pass the model-name pattern of §5.1.
- **`start(audit=True)`:** the task check is skipped only when the resolved task file's parent is the resolved state folder, the file exists, and `audit-index.md` exists (M11, X1 killed). `audit=True` is passed only by `ChatService._accept_audit_index`. engine-mcp and the Engine screen do not expose it. Accept checks the running and paused refusals again under `writer.LOCK` first.
- **No model output becomes a command:**
  - index items are validated paths written to a Markdown list that the worker reads;
  - the model name is a validated argument (F-06);
  - task and disposition proposals write table cells and YAML through the checks above.

### 5.5 Routes

- All thirteen new routes are under the security middleware. T18 sends requests:
  - without the cookie;
  - without the token;
  - with the token but no cookie;
  - with a foreign Origin.

  Each POST is refused and nothing is written.
- `GET /api/tasks/` writes the automatic facts when they change something (FR-02 asks for this). audit-9d647a8e F-07 accepted cookie-authenticated GETs from a foreign Origin partly because "GET routes have no side effects", and this is no longer true. The write is deterministic and carries no request data, so the exposure is nil (F-08, info).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Concurrency

| Area | Lock | Assessment |
|---|---|---|
| Register actions, add, link, automatic facts on GET | `writer.LOCK`; re-read inside the hold; `write_atomic` | Correct. `items()` is computed before the hold, so a fact can lag one write behind. It is corrected on the next GET |
| Task-row link on the first accepted document | `writer._apply_locked` and `link_locked` in one `writer.LOCK` hold | Correct as specified. `link_locked` does not check that the row is still unlinked or still startable (F-03) |
| Dispositions (dispose, dispose_many, task disposition from `propose_task_entry`) | `writer.LOCK`; the report is re-read and validated inside | Correct |
| Dispositions Accept (D-18) | issue sessions opened outside any lock, then one hold for rows and the report | Partial-failure window (F-05) |
| Close | `writer.LOCK` around the check and both moves | Correct. A failure after the first move (for example, `git mv` of the index refused) leaves the report in `closed/` and the index in place; there is no rollback (low impact, inside F-05's remedy) |
| Audit start files and launch | `writer.LOCK` (Accept); the Engine screen's start holds `ctx.write_lock` | Not mutually exclusive (F-04) |
| Stop and force stop of an audit run (D-22, O-07) | Engine plugin `live_pid`: `run.json` pid, else the `mcp-run.json` pid, by signal 0 for processes outside `_PROCS` | Works. The daemon thread's `proc.wait` reaps at exit. `force_stop` sends SIGTERM to the process group created by `start_new_session`. PID reuse after the reap is the same pre-existing exposure as for runs started by engine-mcp |

- **F-04 in detail:** `engine_control.start` checks `run.json` and `mcp-run.json`, then launches, then writes `mcp-run.json`. That window is closed by a caller-side lock only.
  - The Engine screen's start and the audit Accept hold different locks, so an operator who starts a work item run and accepts an audit index at nearly the same moment can launch two orchestrators on one state folder.
  - Accept also writes `audit-index.md` into the state folder before its own start is refused. A loop run starting in that window selects the audit recipe set (`_select_recipe_set`).
  - Narrow window; low.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Merge Resolution

| Point | Result |
|---|---|
| `manifest.py`: help and task_register | Both kept: `Manifest.help` and `Manifest.task_register`, `_load_help` then `_load_task_register`, both passed to the constructor. `known_statuses` already includes `task_register.statuses`, so `help.statuses` keys for register statuses are valid |
| `manifest.yaml` | `help:` then `task_register:`; no other key changed |
| `status.py`: `with_test_lines` and `without_paused` | Both kept as separate functions. `dashboard()` and `cached_dashboard()` apply `without_paused`, and the Dashboard route applies `with_test_lines` to the cached result, so both take effect |
| `items.py`: `item_activity` and `with_paused` | Both kept. `items()` and `cached_items()` apply `with_paused`; `item_activity` is unchanged |
| `app.css` | `/* help */`, `/* tips */`, `/* tasks */` and `/* audits */` sections all present |
| Screen lists | `test_t10_routes` passes with help, tasks and audits. The plugins README §4.0 has the help, tasks and audits rows |
| Tool lists | `GUI_TOOL_NAMES` holds the three B1 tools before `assess_approval` and C2's `read_guide` description. The exact-list tests pass |
| Help catalogue | **Not resolved.** C2's `test_h5_every_screen_has_a_catalogue_entry` requires an entry for every installed plugin. The merge adds `tasks` and `audits` without entries, and the test fails on `main`; it passes at the first parent `b194950`, and the B1 tip has no such test (F-01). audit-9d647a8e O-02 assigned the entries to B2, but the test makes them a merge precondition |
| Session opening | The B1 screens call `api.openSession(out.session)`, which now exists. The routes return the session ids `project`, `new-<8 hex>` and `item-<8 hex>` (`sessions.ID_PATTERN`). `api.openSession('project')` opens the Project session through `chat.openItem(null)`. The other ids match `SESSION_RE` (`chat.js:160`) and open through `openExisting` (change-250201d5). The fallback branch is no longer used. Unit tests cover both branches with a stubbed api; smoke S2 ran before the merge, on the fallback (O-05) |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Mutations, Suite and Checkers

### 8.1 Mutations

Each mutation was applied to its own `git worktree` of `8576dba`, and the full offline suite was run in each. Every copy also shows the merge failure `test_h5_every_screen_has_a_catalogue_entry` (F-01); it is not counted below.

| Id | Mutation | Killed by |
|---|---|---|
| M1 | action values of `task_register.actions` unchecked | `test_t1_invalid_names_key[...actions.Planned]` |
| M2 | text outside the table dropped by `render` | `test_t2_write_keeps_text_outside_table` |
| M3 | disallowed action accepted | 14 cases of `test_t3_each_action_from_each_status` |
| M4 | Resume ignores prev | `test_t4_resume_restores_previous` (defer, park) |
| M5 | accepted item's row kept | `test_t5_automatic_facts` |
| M6 | paused check removed from `POST /api/engine/start` | `test_t6_paused_item` |
| M7 | UUID not written into the started row | `test_t7_start_links_row_on_first_document` |
| M8 | "No findings." block counted | `test_t9_engine_report`, `test_t13_close_untracked`, `test_fr08_routes` |
| M9 | Close without the all-disposed check | `test_t13_close_refused_with_open_findings`, `test_fr08_routes` |
| M10 | index item outside readable paths and deliverables accepted | `test_t16_index_validation` |
| M11 | `start(audit=True)` without the state-folder and index check | `test_t17_engine_control_audit` |
| X1 | `start(audit=True)` without the parent-folder test only | `test_t17_engine_control_audit` |
| X2 | index item containment in the project removed | `test_t16_index_validation` |
| X3 | `\|` accepted in register text | `test_t8_validate_task` |
| X4 | symlink refusal removed from `report_path` | **survives** (F-07) |

M1 to M11 match report §3.0.

### 8.2 Suite and Checkers

| Run | Result |
|---|---|
| Suite at `8576dba` (`origin/main`) | **1 failed** (`tests/webui/test_webui_help.py::test_h5_every_screen_has_a_catalogue_entry`), 1712 passed, 2 skipped |
| `test_webui_help.py` at `b194950` (first parent) | 36 passed |
| Report §3.0 at `cf4e9ad` (branch) | 1709 passed, 4 skipped. The skip count depends on the environment |
| `linter.py dev` at `8576dba` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` at `8576dba` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Medium | — | `ai/webui/src/help-catalogue.yaml`; `tests/webui/test_webui_help.py:214` | **`main` fails the full suite after the merge.** The catalogue has no `screens` entries for `tasks` and `audits`. C2's test requires one per installed plugin, so the merged tree fails it. Both screens' help buttons have no anchor, and their controls get only derived tips. The suite gate of dev/README.md §7.0 item 2 is not met on `main`. **Remediation:** add `tasks` (anchor `70-task-register`) and `audits` (anchor `100-audits`) with title, purpose and control texts. Re-run the full suite on the merge result before a merge is reported (CLAUDE.md §4.0) |
| F-02 | Medium | SR | `ai/webui/src/services/audits.py:104` (`_dispositions_span`), `:116` (`read_dispositions`), `:136` (`engine_findings`) | **The auditor model's report text controls the disposition record** (§5.3). A fenced `dispositions:` block in the model-written body is read as the operator's dispositions and enables Close (P1). A `- No findings.` line inside a finding block hides that finding (P2). Prompt injection in audited source can thus hide or pre-dispose findings. **Remediation:** for engine reports, accept a dispositions block only where the GUI writes it, for example marked by a GUI-only marker line and positioned after the last finding heading. Refuse or flag a report whose body holds another `dispositions:` block. Treat a block as "No findings" only when it has no field lines; otherwise list the finding. Add tests for both |
| F-03 | Low | — | `ai/webui/src/services/tasks.py:530` (`link_locked`) | **A row can be relinked by a second Start session** (P3). Start is offered until the first accept links the row, so two sessions can carry the same `task_row`. The second session's first document overwrites the UUID, and the first work item loses its row and its pause control. `link_locked` also sets the linked status over a row deferred or parked in the meantime. **Remediation:** in `link_locked`, link only a row that is unlinked and whose status still allows start; otherwise log and report it |
| F-04 | Low | — | `ai/webui/src/chat/runner.py` `_accept_audit_index`; `plugins/engine/routes.py` `start` | **Audit Accept and the Engine screen's Start are not mutually exclusive** (§6.0, D-21). They hold different locks around `engine_control.start`'s check-then-launch window. Two orchestrators can start on one state folder, or a loop run can see `audit-index.md`. **Remediation:** take `writer.LOCK` in the engine start route as well, or a single launch lock in `engine_control` |
| F-05 | Low | — | `runner.py` `_accept_dispositions` (D-18); `audits.close` | **Partial failure leaves unrecorded state.** Issue sessions are opened before the single write. If the write is refused (report changed or closed, row refused), the sessions stay and the proposal stays pending; a second Accept opens them again. In Close, a refused index move after the report move leaves the pair split. **Remediation:** record a pending marker or skip already-opened findings on retry; roll back the report move when the index move fails |
| F-06 | Info | SR | `runner.py` `_accept_audit_index` (D-23) | **The auditor model chosen on the screen reaches Accept only through the planner's proposal.** The planner may omit or change it; Accept uses the proposal's model, else the default. The value is validated and shown on the card, and the operator accepts it, so it is not an unchecked command argument. Binding the screen's choice to the request (for example in the session's settings) would remove the dependency |
| F-07 | Info | SR | `tests/webui/test_webui_audits.py` | **Test gap: the symlink refusal of `report_path` is untested** (X4 survives). Add a test with a symlinked report in `ai/workspace/audit/` |
| F-08 | Info | SR | `services/tasks.py` `register` | **The read-only register and GET still write.** With no `task_register` rules, the automatic facts (row removal, references) are still applied and written. `GET /api/tasks/` writes when a fact changes, which revises audit-9d647a8e F-07's premise that GET routes have no side effects. The write carries no request data |
| F-09 | Low | — | `services/audits.py` `FINDING_ID` | **T08 finding ids outside `^[A-Za-z]{1,3}-\d{1,4}$` cannot receive a disposition.** Examples are `F4-01` and `SEC-001-a`. Such an audit can never be closed. **Remediation:** accept every id parsed from the report (bounded length, no whitespace) and look it up instead of matching a pattern |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Observations

Outside the lines of change-af917615, or planner actions; not findings.

- **O-01:** `guide-webui.md` §7.0 and §10.0 still say the screens are "delivered with batch B1 … until then …". §5.0 says audit reports open "in the Audits screen once it exists", and the work item details still open them in Documents. These belong in hardening, with the audit-9d647a8e O-07 omissions.
- **O-02:** the generic chat card shows "new work item" and "Proposal: create <kind>" for the three new kinds (report O-01). Hardening.
- **O-03:** an issue disposition keeps `session:<id>` in the report, and the UUID is resolved only when the view is built. FR-11-04 says "the new UUID is recorded"; the prompt chose resolution at view time. If the session record is lost, the link is lost.
- **O-04 (pre-existing):** `audit-index.md` stays in the state folder after an audit run until a reset. Every loop run started meanwhile uses the audit recipes. The Engine screen labels the run type `audit`. The GUI's ad-hoc audit start makes this state more frequent.
- **O-05:** smoke S2 ran before the merge on the fallback path ("select it in the chat list"). After the merge, `api.openSession` with session ids is the live path. Confirm it in the combined live check (V-10).
- **O-06:** the suite here skips 2 tests where the report's environment skipped 4. The difference comes from the environment, not the code.
- **O-07:** the row-key occurrence shifts when an earlier row with the same text is dropped. The link of a started session then fails without effect beyond a log warning. Resume copies the prev comment back unvalidated, but that text comes only from the file.
- **O-08:** see F-09; D-13 assigns F-n only when a T08 finding has no id.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 T08 Record

```yaml
audit_info:
  id: "audit-af917615"
  title: "Verification audit — change-af917615 RC1 batch B1: Task register and Audits screens, paused items, ad-hoc audit start"
  date: "2026-12-21"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main 8576dba: merge of claude/keen-darwin-1oivuh (a813992..b307f21, base f2a5e93) into b194950, with conflicts against change-9d647a8e and change-250201d5"
  criteria:
    - "change-af917615 rational.requirements FR-01 to FR-08"
    - "prompt-af917615 T1 to T18, M1 to M11 and success criteria"
    - "report-af917615 §5.0 D-01 to D-29"
    - "requirements-7d400678 FR-04-06, FR-06, FR-10, FR-11, CON-07, CON-09, NFR-06; design-7d400678 v1.26 §7.5, §7.6, §7.9, §10.2, §14.2; governance P00.20, P02"
    - "security: report, finding and index paths; ai/task.md writes; dispositions block; git mv; start(audit=True); model output and commands"
    - "concurrency: writer.LOCK use, D-18, D-21, D-22, O-07"
    - "merge resolution against change-9d647a8e and change-250201d5; api.openSession with session ids"
    - "mutations M1 to M11 re-run, each in its own copy with the full suite; probes X1 to X4; full suite and both checkers on dev/"
  exclusions:
    - "Smoke S1 to S6 (not re-run; report §3.0)"
    - "Visual parity with the prototype (combined RC1 live check, V-10)"
    - "Batch B2 (Settings)"

findings:
  critical: []
  high: []
  medium:
    - "F-01: main fails the full suite after the merge: help-catalogue.yaml lacks the tasks and audits screens (test_h5_every_screen_has_a_catalogue_entry)"
    - "F-02 (security-relevant): the auditor model's report text can pre-dispose findings (a dispositions block in the body) or hide them ('- No findings.' inside a finding block), and Close then succeeds"
  low:
    - "F-03: a second Start session relinks a row already linked; link_locked also overrides a deferred or parked status"
    - "F-04: audit Accept (writer.LOCK) and the Engine screen's Start (ctx.write_lock) are not mutually exclusive around engine_control.start"
    - "F-05: dispositions Accept leaves opened issue sessions unrecorded when the write is refused; Close does not roll back a split move"
    - "F-09: T08 finding ids outside ^[A-Za-z]{1,3}-\\d{1,4}$ cannot be disposed, so such an audit cannot close"
  info:
    - "F-06 (security-relevant): the operator's auditor model reaches Accept only through the planner's proposal (D-23)"
    - "F-07 (security-relevant): no test for the symlink refusal of report_path (probe X4 survives)"
    - "F-08 (security-relevant): the read-only register and GET /api/tasks/ write the automatic facts"

observations:
  - "O-01: guide-webui.md §5.0, §7.0, §10.0 still describe B1 as future"
  - "O-02: generic chat card text for the new kinds (report O-01)"
  - "O-03: issue dispositions keep session:<id>; the UUID is resolved at view time only"
  - "O-04: audit-index.md left after an audit run switches later loop runs to the audit recipes (pre-existing)"
  - "O-05: smoke S2 ran on the pre-merge fallback; confirm api.openSession with session ids in V-10"
  - "O-06: 2 skipped here, 4 in the report (environment)"
  - "O-07: row key occurrence shift; prev text unvalidated on Resume"
  - "O-08: see F-09"

metrics:
  items_audited: 8
  findings_total: 9
  findings_by_severity:
    critical: 0
    high: 0
    medium: 2
    low: 4
    info: 3

recommendations:
  - "Remediation round (dev/README.md §7.1 rule 3): F-01 and F-02; with F-06 to F-08 as security-relevant items"
  - "Hardening batch: F-03, F-04, F-05, F-09, O-01, O-02, O-04, O-07; make writer._apply_locked public (D-07)"
  - "Planner: re-run the full suite on every merge result before recording it"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-af917615"
  related_audits:
    - "audit-9d647a8e"
    - "audit-4ada53af"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, Node 22.23.5). origin/main 8576dba: 1 failed, 1712 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M11 killed; X1 to X3 killed; X4 survives. Probes P1 to P3 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-21"
    changes: ["Initial verification audit of change-af917615"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Stop Condition and Recommendation

- **Stop condition (P02.11): not met for change-af917615.**
  - **F-01 (medium):** the full suite fails on `main`, so the release gate (dev/README.md §7.0 item 2) is not met.
  - **F-02 (medium, security-relevant):** model output can alter the audit disposition record.
  - Mutations M1 to M11 are all killed, and both checkers report 0 errors.
- **Remediation round** (one round, dev/README.md §7.1 rule 3):
  - F-01 and F-02.
  - The security-relevant info items F-06, F-07 and F-08 qualify for the round as well. F-07 (one test) and F-08 (no write without rules) are small. F-06 can be decided by the planner.
- **Deferred to hardening** (§7.1 rule 4): F-03, F-04, F-05, F-09, O-01, O-02, O-04, O-07, and D-07 (a public `writer` function).
- **Planner actions:**
  - Record this audit in `dev/task.md`.
  - Raise the remediation triple. F-01 touches `help-catalogue.yaml`, which audit-9d647a8e O-02 assigned to B2; move the two B1 entries into the remediation round so that `main` passes before B2 starts.
- **Closure:** change-af917615 closes after its remediation round is verified and after the combined RC1 live check (§7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial verification audit of change-af917615 |

---

Copyright (c) 2026 William Watson. MIT License.
