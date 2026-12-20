# Verification Audit — RC1 Batch A, Engine Stop, Engine and Git Screens, Commit-First (change-4ada53af)

Created: 2026 December 20

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Assessed Items](#40-assessed-items)
- [5.0 Deviations and Observations of the Report](#50-deviations-and-observations-of-the-report)
- [6.0 Mutations](#60-mutations)
- [7.0 Regressions, Merge and Commit Scope](#70-regressions-merge-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Closure Recommendation](#110-stop-condition-and-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-4ada53af, RC1 batch A (design-7d400678 v1.25 §14.1): engine Stop, `engine_control` start, stop, reset, history and gate parsing, the Engine and Git screens, commit-message proposals, commit-first approvals and the approval-flow findings deferred from change-81d5b289 (FR-01 to FR-09).
  - The audited claims are in change-4ada53af v1.1, prompt-4ada53af (closed) and report-4ada53af v1.0. The code was read and run.
  - **State:** merged on `main` by `13d8ab3`, the merge commit of `claude/exciting-sagan-609v45` (session commits `aedfefd..9f42ee7`, starting commit `d55bb18`). This audit covers `13d8ab3`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Suite:** `13d8ab3` gives 1583 passed and 4 skipped on Linux; no failure. The 12 macOS failures recorded in `dev/task.md` do not occur on Linux and are not attributed to this change.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings (pre-existing). `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M14 are all killed, each in its own copy with the full suite; the unmutated control copy passes (§6.0).
  - **Merge:** the conflict resolution in `test_webui_screens.py`, `app.css` and `plugins/README.md` keeps both sides correctly (§7.2).
  - **Acceptance:** FR-01 to FR-09 are met as specified. FR-04 and FR-06 each have a defect on lines this change added (F-01, F-05).
- **Findings:** 1 medium (security-relevant), 8 low (1 security-relevant) and 3 info (§8.0).
  - **F-01 (medium, security-relevant):** paths go to git as pathspecs, not literal names. Selecting one changed file named `:!x` commits every change in the repository (probe P-1). A model can create such a file, and a planner commit proposal can name it.
  - **F-02 (low, security-relevant):** the worker's write scope covers `STOP` and `STOPPED.md` (report §6.0). A model can delete an operator's Stop, stop its own run, or plant the stop record shown after a forced stop.
- **Stop condition (P02.11):** **not met.** F-01 is an introduced defect of medium severity, and F-02 is a security-relevant low, which counts as medium. One remediation round (dev/README.md §7.1 rule 3) should cover F-01 and F-02 (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - change-4ada53af v1.1 (FR-01 to FR-09 normative), prompt-4ada53af (closed), report-4ada53af v1.0;
  - design-7d400678 v1.25 §6.0, §7.4, §7.5, §7.7, §7.13, §8.3, §8.4, §12.0, §14.1 and §14.2;
  - requirements-7d400678 v1.1 FR-07, FR-08, FR-09, FR-12, NFR-01, NFR-02, NFR-05 and NFR-06;
  - dev/README.md §7.1; audit-81d5b289 §6.4 and §6.5; governance P02.10.1 and P02.11;
  - `dev/mockups/webui-prototype.html` `vEngine`, `vGit` and their handlers.
- **Code read at `13d8ab3`:**
  - the change's diff against `d55bb18` in `orchestrator.py`, `engine_control.py`, `ai/engine/mcp/server.py`, `approvals.py`, `status.py`, `chat/proposals.py`, `chat/tools.py`, `chat/runner.py`, `server.py`, `dashboard/screen.js`, `chat.js` and `guide-engine-operations.md`;
  - in full: `services/git.py`, `plugins/engine/` and `plugins/git/` (`plugin.yaml`, `routes.py`, `screen.js`);
  - context: `scope.py` (`SIGNAL_FILES`, `WriteScope`), `writer.LOCK`, `items._next_action`, the orchestrator's log calls.
- **Runs:**
  - **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, all offline. The container had mcp 2.3.0; `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt` installed mcp 1.30.0, as `ai/core/requirements.txt` pins `mcp<2`.
  - **Suite:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `13d8ab3`.
  - **Checkers:** both, run on `dev/`.
- **Mutations:** M1 to M14 as the prompt defines them, plus M0, an unmutated control. Each was applied to its own copy of the tracked files of `13d8ab3` (`git archive`), and the full suite was run there. The audit wrote each mutation from the prompt's text (§6.0).
- **Probes:** scratch scripts against code this change added; not committed.
  - **P-1 (pathspecs):** a repository with modified `a.md` and `b.md` and an untracked file named `:!zz`; `git.commit(root, [":!zz"], ...)`. A second run with an untracked file `*.md`. A third run of P-1 with `GIT_LITERAL_PATHSPECS=1`.
  - **P-2 (middleware):** `POST /api/reviews/commit-first` and `POST /api/approvals` (with `commit_message`) without token, without cookie and with a foreign Origin, through `server.create_app` (V19 does not include these two routes).
  - **P-3 (liveness of an unreaped child):** a parent starts a child with `start_new_session=True` and does not poll it, as engine-mcp does between tool calls; another process calls `engine_control.pid_alive` on the child's pid.
  - **P-4 (log follower index):** `LogFollower` primed on a log whose second line holds a `\r`, then one appended line; the event's `from` is compared with the line index of `GET /runs/{id}`.
  - **P-5 (stale-STOP window):** time from process start to the end of the orchestrator's imports (`orchestrator.py --help`), three runs.
- **Not repeated:** smoke S1 to S8 (headless Chromium). The request did not ask for it, and the combined RC1 live check covers the screens.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `stop_requested`, `StopRequested`, `_check_stop` (`orchestrator.py:460–503`). Check points: before each model call (`:1571`), after each tool call (`:1941`), at the start of each loop iteration (`:2408`), after the work phase before the gates (`:2492`) and before the reviewer (`:2588`). `_record_stop` writes `STOPPED.md` (Stopped, Iteration, Phase, Requested by) and removes `STOP`. The handler in `main_async` (`:3293–3302`) sets `stopped: "requested"` and rc 4, and the existing `finally` writes rc 4 to run.json. Stale STOP rule (`:506–515`, `:3044`). `_RESET_FILES` has `STOP` and `STOPPED.md`. Override log lines (`:3038–3041`). Guide rows and Version History 1.38. V1 to V5 pass; M1 to M4 are killed | Met; low F-02 and F-03 |
| FR-02 | `engine_control`: `STATE_FILES`, `task_error` (messages identical: M5 fails 9 existing engine-mcp tests), `start` (refusals, removal of an old STOP and STOPPED.md, the same command and `start_new_session`, overrides), `request_stop` (atomic), `force_stop` (`killpg`, then `kill`; forced record only for the same pid), `reset`, `engine_state` stopped before blocked and ship, `parse_gates`, `runs`, `run_log`. engine-mcp keys unchanged and `stop_engine`. V6 to V12 pass; M5 to M9 are killed | Met; low F-04 |
| FR-03 | Plugin `engine`, order 50; routes as specified. Readiness follows `status.py`'s rule; overrides limited to the role's provider (D-05) and validated by `MODEL_NAME`. Stop writes STOP with requester `webui`; the fallback forces only the same live pid (D-32). Reset is 409 while live. Live log with `from` (D-06). Outcome card: Review and accept, BLOCKED.md with Return to stage and the prompt's message, STOPPED.md. Gate table, filters, Follow, history, Ask planner with the prompt's text. V13 to V15 and V24 pass | Met; low F-08 |
| FR-04 | `services/git.py`: fixed argument lists, no shell, `stdin=DEVNULL`, `GIT_TERMINAL_PROMPT=0`, `GIT_EDITOR=true`, timeouts 60 s and 120 s; path checks; commit under `writer.LOCK`; markers; fetch, ahead and behind, push, pull with rebase, rebase state, continue and abort. Plugin `git`, order 90. V16 to V19 pass; M10 and M11 are killed | Met as specified; **defect F-01** (pathspec magic); low F-07 and F-09 |
| FR-05 | `validate_commit` (Conventional Commits pattern, 72 characters, paths in the status), `propose_commit_message` records only (CON-09), accept commits with `Co-Authored-By: planner (<provider>:<model>)` (D-21), the hash in the decision, edit of the message only, a Git-screen commit without a trailer. V20 and V21 pass; M12 is killed | Met; info F-11 |
| FR-06 | Review card offers 'Commit documents, then approve' or the NFR-06 message with 'Commit and approve'. `approvals.approve(commit_first=...)` commits and approves under one hold of `writer.LOCK`; a failed commit raises 422 before any status write. V22 passes; M13 is killed | Met as specified; **low F-05** (paths not tied to the review), low F-06 |
| FR-07 | F-01: `_unless_locked` (non-blocking acquire, D-27) in the view and in `open_review`. F-02: tests for both event orders and the closed proposed change. O-06: no 'Review and approve' suffix for NOT_NEEDED. O-07: the view reuses the scan's report (D-28). V23 passes; M14 is killed | Met |
| FR-08 | Engine and Git cards open their screens (click and Enter). `rc1_entries` and `with_rc1_entries` are new functions; existing entries unchanged; stopped and git entries placed before the uncommitted and unpushed entries | Met; info F-10 |
| FR-09 | Plugins README §4.0 rows `engine` and `git`; Version History 1.4 after the merge | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Item | Result |
|---|---|
| V1 to V24 | All pass at `13d8ab3` |
| M1 to M14 each fail their tests | Yes (§6.0) |
| Full suite has no failures beyond the baseline; both checkers 0 errors | Yes (§7.1) |
| `git diff` against main touches only `deliverable.files` and the prompt move | Also the four test files of D-09 (operator decisions 2026-12-19) and `server.py` (allowed when a route cannot live in a plugin; D-20) (§7.3) |
| Branch pushed, not merged by the session; report §7.0 lists the branch, starting commit and hashes | Yes; the hashes match `git log` |
| Docstrings and comments name change-4ada53af and the FR id | Yes, in every changed and new Python and JavaScript file, both `plugin.yaml` files and the CSS sections |
| Edge cases: no upstream; a run started by engine-mcp; GUI restart during a run | Handled (`push` 409, Push disabled; `live_pid` reads run.json and the launch record; status and log from the files). The engine-mcp case has low F-04 |
| Smoke S1 to S8 | Not re-run (§2.0); report §3.0 states pass |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Assessed Items

### 4.1 Engine Stop (Item 1)

- **Check points:** the five points of §3.1 are present. Each check after a tool call follows the append of the tool result, so the call finishes and is logged first (V2). No check falls inside an `except Exception` that would swallow `StopRequested`: the tool loop's `continue` statements are in inner loops, and the `return` statements end the phase. `_completion_with_retry` is the only model call, and the check precedes it.
- **Not checked:** inside the gates (a long pytest gate runs to its end before the "review" check). This matches FR-01's "between phases".
- **STOPPED.md:** `Stopped`, `Iteration` (from `_STOP_CONTEXT`; 1 in worker and reviewer mode, D-11), `Phase` (work, review, gate, start) and `Requested by` (the first line of STOP, else `unknown`). A write failure is logged, and the run still ends with rc 4.
- **run.json:** `stopped: "requested"`. The existing `finally` writes `ended` and rc 4, because `_run_exc` stays `None` for the caught exception.
- **STOP removal:** in `_record_stop` (M2 is killed).
- **Stale STOP:** the epoch is taken after the configuration load (`:2893`), and the stale check runs after logging is set up (`:3044`), before run.json is written (`:3071`).
  - The GUI's Stop button is enabled only while the status is running, which needs run.json, so it cannot reach the window.
  - `stop_engine` and a direct `POST /api/engine/stop` accept a stop as soon as the launch record's pid is alive. A STOP written in the first ~0.6 s (P-5: imports alone take 0.57 to 0.63 s on a warm Linux cache) is removed as stale and the run continues. The same holds for a coarse mtime between the epoch and the check. See F-03.
- **Modes:** worker and reviewer modes stop through the checks in `run_phase` (V1 variants; M1 is killed through them, D-01).
- **Reset:** `_RESET_FILES` removes both files (M4 is killed).
- **Worker writes:** `SIGNAL_FILES` lacks `STOP` and `STOPPED.md`, and the state folder is a prefix of the worker's write scope (`scope.py:207`). See F-02.

### 4.2 engine_control and engine-mcp (Item 2)

- **task_error:** `tracked_task_error`, `task_document_error` and `stages_py` are moved verbatim. The messages are identical; M5 fails 9 existing engine-mcp tests besides V6.
- **Start refusals:**
  - running (run.json);
  - launch record pid alive (D-04);
  - pending STOP while that pid is alive;
  - task errors in loop and worker mode;
  - an invalid mode.
  - With run.json running and a STOP present, the message is "the engine is running", not "a stop is pending". This is acceptable.
- **Launch:** the same command, cwd, `start_new_session=True` and log file as before. The overrides are appended as separate arguments. `mcp-run.json` has `overrides` only when given, so `engine_status` keys stay unchanged.
- **force_stop:** `os.killpg(pid, SIGTERM)`, falling back to `os.kill`.
  - `STOPPED.md` is written only if missing (Phase: unknown, a Forced line). run.json gets `ended`, rc null and `stopped: "forced"` only when its pid is this pid, through the atomic replace.
  - The orchestrator installs no SIGTERM handler, so its `finally` cannot overwrite the forced record.
- **Stopped status precedence:** after running, before blocked and ship. `stopped_detail` and `stopped` are added only for that status (D-03).
- **Log formats:** checked against the orchestrator's calls:
  - `gate=%s type=%s result=%s` (`:2178`);
  - `loop iteration %d/%d` (`:2448`);
  - `engine start mode=... worker=%s:%s reviewer=%s:%s` (`:3030`);
  - `governance model: ...; recipe set: ...` (`:3087`);
  - `SHIPPED iteration=%d` (`:2736`);
  - the `BLOCKED` messages;
  - `engine end rc=%d` (`:3322`).
  - `parse_gates` keeps malformed lines as `unknown` (M8 is killed).
  - `runs()` deduplicates by file name; the state folder's copy wins (M9 is killed).
- **engine-mcp:** `start_engine`, `reset_engine` and `engine_status` keep their keys (V12). `stop_engine` refuses with `{error}` when neither run.json nor the launch record is live. It now also refuses a start while running, which is documented.
- **Liveness through engine-mcp:** a run that engine-mcp launched stays a zombie of engine-mcp until engine-mcp next polls it. P-3 shows that `engine_control.pid_alive` in another process (the GUI) reports such a zombie as alive. See F-04.

### 4.3 Engine Screen and Routes (Item 3)

- **Start:** `_ready_items` uses the readiness rule of `status.py` (next action Engine, run the loop) and the active document of the stage before the loop stage. A uuid that is not ready gives 409 with the next action. The start runs under the plugin write lock.
- **Overrides (D-05):** the pickers list only the role provider's models. The route accepts any `MODEL_NAME` string, whose first character cannot be `-`. The provider stays the role's, so a foreign name fails at the engine, not as an option.
- **Fallback (D-32):** `force_later` calls `force_stop` only when `live_pid` still returns the same pid (V14 with both cases).
- **Live log (D-06):** byte offsets with complete lines only. The `from` index joins the snapshot and the stream, and a gap triggers a refresh.
  - When the follower first sees a log (GUI started during the run), it counts lines with `\n` but the snapshot uses `str.splitlines()`. P-4: with one `\r` in an earlier line, the event's `from` is 3 for the line at index 4, so the screen drops that line. See F-08.
- **Messages:** 'Return to stage' and 'Ask planner about this run' send the prompt's texts (`screen.js:285`, `330–334`). Ask planner is a button only (FR-09-07).
- **Prototype parity:** status, start and outcome cards, gate table, log filters and history match `vEngine`. 'Simulated outcome' is not built (design §7.13).
  - Departures from the prototype: gate columns are those found in the log, not the manifest's gates (the prompt's rule; FR-09-05 says from the manifest, see F-12); Return to stage has a stage picker (the prompt's rule); the history shows all runs, not 10.

### 4.4 Git Service (Item 4)

- **Execution:**
  - every command is `["git", "-c", "core.quotePath=false", *args]` without a shell;
  - `stdin=DEVNULL`;
  - environment `GIT_TERMINAL_PROMPT=0`, `GIT_EDITOR=true`, `LC_ALL=C`, `LANGUAGE=C` over `os.environ`;
  - timeouts 60 s and 120 s (fetch, push, pull);
  - Python 3.13's `subprocess.run` waits only for the killed git on POSIX, so a surviving ssh child cannot block the call.
- **Path validation (`check_paths`):**
  - non-empty list of strings;
  - no NUL, leading `/`, `\`, empty, `.` or `..` segment;
  - present in the current `git status --porcelain=v1 -z --untracked-files=all`.
  - Directories are not status entries (`--untracked-files=all`; an untracked nested repository shows as `dir/`, which the empty segment refuses).
  - Option-like names are safe, because every path follows `--`.
  - Renames carry `orig` and commit both paths (D-14). Unmerged paths are `U`, and git refuses a partial commit of them.
  - **The paths are pathspecs:** a status entry whose name holds pathspec magic (`:!`, `:(...)`) or glob characters selects other files (P-1). See F-01.
- **Commit:** runs under `writer.LOCK`. The untracked paths are added, then `commit -m <message> [-m <trailer>] -- <paths>`. On failure, `rm --cached` takes the added paths out of the index (D-17; V18).
- **Remote:**
  - Push without an upstream: 409 and disabled.
  - Rejection: detected from `--porcelain` `[rejected]`.
  - `pull --rebase`: on a stop, the conflicts come from `diff --name-only --diff-filter=U`.
  - Continue and abort; V17 covers the full sequence.
- **Forbidden commands:** no `branch`, `reset`, `checkout` or `clean` call exists in `git.py`, the git plugin or the commit paths of `runner.py` and `approvals.py`. The commands used are `rev-parse`, `symbolic-ref`, `status`, `diff`, `add`, `commit`, `rm --cached`, `log`, `rev-list`, `fetch`, `push`, `pull --rebase` and `rebase --continue/--abort`.
- **SSH:** `GIT_SSH_COMMAND` is not set. ssh reads a passphrase from `/dev/tty`, not stdin, so a GUI started from a terminal can wait up to 120 s on a prompt, holding the plugin write lock (and `writer.LOCK` for pull). See F-09.

### 4.5 Commit Proposals (Item 5)

- **Validation:**
  - the first line at most 72 characters and matching the Conventional Commits pattern;
  - message non-empty;
  - paths non-empty and in the status;
  - every problem listed (V20).
  - The body is not validated (F-11).
- **Trailer:** added only on accept of a proposal (`_accept_commit`), naming `<provider>:<model>` of the last event before the proposal that carries a model, else the session's model (D-21). A Git-screen commit has none (V21). An operator-edited proposal keeps the planner trailer, which is consistent with "planner-drafted".
- **Supersede (D-25):** the key is `(commit, sorted paths)`. An edit supersedes the edited proposal explicitly.
- **No write by the tool (CON-09):** `_propose_commit` validates and records only. The validation runs `git status` (read only); the tool description says "runs no git command" (F-11).

### 4.6 Commit-First (Item 6)

- **One hold of writer.LOCK:** `approvals.approve` runs the check, the re-scan, `commit_locked`, the status write and approve.py within one `with writer.LOCK` (`approvals.py:101–133`).
- **Binding:** the review check runs before the commit. A commit changes no blob hash, so the binding computed by `check()` stays valid. Approve.py then sees committed documents.
- **Failed commit:** `ApprovalError` 422 before any status write; the proposal stays pending; nothing is approved (V22; M13 is killed).
- **approve.py fails after the commit (D-23):** the result carries the hash. The accepted decision with the hash and a failed approval event are appended, and the review stays open.
  - An exception after the commit (a `WriteError` from the status linter, or a timeout of approve.py) leaves the commit unrecorded and the proposal pending, and a second Accept then fails 'no longer valid' (F-06).
- **Paths:** the paths committed are the proposal's, which the planner chose. They are not compared with the review's uncommitted stage documents (F-05).
- **NFR-06 path:** `POST /api/approvals` with `commit_message` computes the paths itself (`_review_paths`) and commits without a trailer.
- **Route (D-20):** `POST /api/reviews/commit-first` is added in `_add_chat_routes` on the application that carries the security middleware. P-2: no token 403, no cookie 401, foreign Origin 403 for it and for `/api/approvals`.

### 4.7 Approval-Flow Findings (Item 7)

- **F-01:**
  - `_unless_locked` tries `writer.LOCK.acquire(blocking=False)` and runs the supersede check holding the lock, so an approval cannot start in the middle of it (D-27).
  - `writer.LOCK` is a `threading.Lock`; no caller holds it when calling `view`, so the non-blocking acquire cannot skip its own caller.
  - The record of the approval event is appended after the lock is released. A view in that gap can supersede the approved review, which is why approved must win over superseded in both orders (F-02 tests).
- **F-02:** `test_v23_approved_wins_over_superseded` (both orders) and `test_v23_closed_proposed_change_of_an_open_item`.
- **O-06:** the NOT_NEEDED 409 ends without 'open a new review with Review and approve' (`test_v23_not_needed_409_text`).
- **O-07 (D-28):** with an open review, the view's status comes from the report of the single scan (`test_v23_view_scans_once`). When the lock is held, the view falls back to the earlier status path, which is correct.

### 4.8 Dashboard (Item 8)

- **Card links:** `opens()` adds click and Enter handlers, `role=button` and `tabIndex=0`. The stopped entry opens Engine, and the git entry opens Git.
- **Entries:**
  - `stopped` (Engine run stopped: task_ref);
  - `git` (Rebase stopped with the conflicts, else 'Push rejected' when the branch is both ahead and behind after the last fetch, D-29).
  - The entries are computed on every call, also on the cached path, and inserted before the uncommitted and unpushed entries. See F-10 for the wording and cost.

### 4.9 Security Middleware and Secrets (Item 9)

- **Middleware:**
  - the three engine POST routes and the six git POST routes are under `/api/<id>/` on the application with the middleware (V19);
  - `/api/reviews/commit-first` and `/api/approvals` are verified by P-2.
  - Each POST requires a JSON object body.
- **NFR-02:** no route returns or logs a provider key.
  - The engine routes return log lines that the orchestrator already writes (DEBUG tool results included).
  - Git errors return git's first stderr line. Whether a credential embedded in a remote URL can appear there depends on the git version and was not verified; it reaches only the authenticated page.
  - No new logging call writes a request body.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Observations of the Report

### 5.1 Deviations D-01 to D-33

| Id | Disposition |
|---|---|
| D-01 | Accepted. The worker and reviewer variants make M1 observable (verified: M1 fails exactly those two) |
| D-02 | Accepted. `engine task=` is a new log line; `runs()` reads it. Older logs give task null |
| D-03 | Accepted |
| D-04 | Accepted. It closes a real double-start window; see F-04 for the zombie case it introduces |
| D-05 | Accepted. The CLI flags take a model name and keep the role's provider |
| D-06 | Accepted; see F-08 for the priming edge case |
| D-07 | Accepted |
| D-08 | Accepted. chat.js is a deliverable of the change; the step attribution is immaterial |
| D-09 | Accepted (operator decisions 2026-12-19); the extended lists were checked |
| D-10 | Accepted. `.card.dash-open` sits in the `/* engine */` section, within the touch-point rule |
| D-11 | Accepted |
| D-12 | Accepted; the markers match the orchestrator's messages |
| D-13 | Accepted. `GET /api/git/diff-stat` is read-only and validates paths; design §5.2 should list it at the next revision |
| D-14 | Accepted |
| D-15 | Accepted |
| D-16 | Accepted |
| D-17 | Accepted. `git rm --cached` touches only paths this call added |
| D-18 | Accepted |
| D-19 | Accepted |
| D-20 | Accepted. The route is on the middleware application (P-2); design §5.2 should list it |
| D-21 | Accepted |
| D-22 | Accepted |
| D-23 | Accepted for approve.py returning non-zero; F-06 covers the exceptions after the commit |
| D-24 | Accepted |
| D-25 | Accepted |
| D-26 | Accepted |
| D-27 | Accepted (§4.7) |
| D-28 | Accepted (§4.7) |
| D-29 | Accepted with info F-10 |
| D-30 | Accepted |
| D-31 | Accepted |
| D-32 | Accepted (§4.3) |
| D-33 | Accepted. The audit's M11 (with the corrected test) fails `test_v16_environment_and_timeouts` |

### 5.2 Observations of Report §6.0

| Observation | Disposition |
|---|---|
| Guide §2.3 says audit files are preserved, `_RESET_FILES` removes them | Pre-existing; record for hardening (§9.0 O-01) |
| `scope.signal_files` does not protect `STOP` and `STOPPED.md` | Raised as **F-02** (low, security-relevant): it lets a model cancel an operator's Stop |
| `ai/core/README.md` does not describe the new functions | Info; update §1.0 when ai/core next changes (§9.0 O-02) |
| STOP within the timestamp granularity of the run's start | Raised as **F-03** (low), widened: the larger window is the interpreter start before the epoch |
| `GIT_SSH_COMMAND` not set | Raised as **F-09** (low) |
| plugins README merge conflict with batch C1 | Resolved in `13d8ab3` (§7.2) |
| A review card's committed flags are those of the review's opening | Accepted. The 409 '…committed; use Approve' is clear |
| `runner.py` uses private helpers of `items.py` | Info; no action (§9.0 O-03) |
| An untracked file does not refresh the Git screen (LC3-03) | Pre-existing; already recorded |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Mutations

Each mutation was applied to its own copy of the tracked files of `13d8ab3` (`git archive`), and the full offline suite was run there. Nothing was committed.

| Id | Mutation (audit's edit) | Failing tests (audit run) | Report §3.0 | Result |
|---|---|---|---|---|
| M0 | None (control copy) | none; 1583 passed, 4 skipped | — | Control passes |
| M1 | `run_phase`: the stop check before the model call removed | `test_v1_worker_mode_stop_before_first_model_call`, `test_v1_reviewer_mode_honours_stop` | Same | Killed |
| M2 | `_record_stop`: STOP not removed | `test_v1_loop_stop_before_second_model_call`, `test_v1_worker_mode_stop_before_first_model_call` | Same | Killed |
| M3 | `main_async`: `_remove_stale_stop` call removed | `test_v3_stale_stop_removed_and_ignored` | Same | Killed |
| M4 | `_RESET_FILES`: `STOPPED.md` removed | `test_v4_reset_removes_stop_and_stopped`, `test_v4_reset_mode_through_main` | Same | Killed |
| M5 | `start`: `reason = None` instead of `task_error(...)` | 14: `test_v6_*` (4), `test_v12_start_engine_errors_keep_format`, 9 existing engine-mcp tests | Same | Killed |
| M6 | `force_stop`: `stopped="forced"` not recorded | `test_v8_force_stop_ends_the_process_group` | Same | Killed |
| M7 | `engine_state`: `elif stopped_set` disabled | `test_v9_stopped_status`, `test_v8_force_stop_ends_the_process_group`, `test_fr08_stopped_entry_and_placement` | Same | Killed |
| M8 | `parse_gates`: malformed gate lines dropped | `test_v10_parse_gates` | Same | Killed |
| M9 | `runs()`: a name present in both folders listed twice | `test_v11_runs` | Also `test_v13_runs_and_run_view` (different edit) | Killed |
| M10 | `check_paths`: a path not in the status accepted as `M` | `test_v20_validation`, `test_v21_accept_refused_when_no_longer_valid`, `test_v18_directory_path_refused`, `test_v18_diff_refuses_paths` | Same | Killed |
| M11 | `GIT_ENV`: `GIT_TERMINAL_PROMPT` removed | `test_v16_environment_and_timeouts` | Same (after `4632ae6`) | Killed |
| M12 | `_accept_commit`: `trailer = None` | `test_v21_accept_commit_proposal`, `test_v22_commit_first` | Same | Killed |
| M13 | `approve`: a failed commit swallowed (`committed = None`) | `test_v22_failing_commit_approves_nothing` | Same | Killed |
| M14 | `_unless_locked`: `return fn()` without the lock test | `test_v23_no_supersede_while_the_lock_is_held` | Same | Killed |

No other test failed under any mutation.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions, Merge and Commit Scope

### 7.1 Suite and Checkers

| Run | Result |
|---|---|
| `python3 -m pytest tests/engine tests/webui tests/core -q` at `13d8ab3` | 1583 passed, 4 skipped |
| Report final at `4632ae6` (batch A alone, not re-run) | 1545 passed, 4 skipped |
| audit-c33c9452 trial merge of both wave-1 branches | 1573 passed, 4 skipped; `main` also carries later commits |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings (pre-existing, three design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |

- No regression on Linux.
- The 12 macOS failures in `dev/task.md` predate this merge, and this audit did not reproduce them; no finding is raised on them.

### 7.2 Merge Resolution

`git show --cc 13d8ab3` shows three combined hunks:

- **`tests/webui/test_webui_screens.py`:** `test_t10_routes` lists the screens in order 10, 20, 30, 50, 60, 80, 90 (`engine` and `git` from A, `tests` and `logs` from C1). The test passes.
- **`ai/webui/static/app.css`:** the `/* tests */` and `/* logs */` sections are followed by the `/* engine */` and `/* git */` sections; no rule is lost or duplicated.
- **`ai/webui/src/plugins/README.md`:** the four rows are in screen order, Version History 1.3 belongs to c33c9452, and 1.4 belongs to 4ada53af. The 1.4 row carries the date 2026-12-19, the date of the branch work.

The resolution is correct.

### 7.3 Commit Scope

`git show --stat` of the 11 session commits touches:

- the 21 source and documentation files of `deliverable.files`, `server.py` included (D-20);
- the five new test modules;
- four existing test files with one extended list each (D-09);
- the report;
- the prompt move.

`chat/reviews.py` is unchanged (D-26). The following are unchanged, as the prompt requires: `app.js`, `manifest.yaml`, other plugins' `plugin.yaml`, the design, the requirements, governance, templates, checkers and `dev/task.md` (the merge commit's own `dev/task.md` and change-6a770fc6 files are planner edits, not the session's).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

All findings are introduced on lines change-4ada53af added. "SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | **Medium** | SR | `services/git.py:164–181` (`check_paths`), `234–252` (`commit_locked`), `194–212` (`diff`), `215–225` (`diff_stat`) | **Selected paths are pathspecs, not literal names, so a commit can take more than the selection.** `check_paths` accepts any name that is a status entry, and the name then goes to `git add --`, `git commit -- <paths>` and `git rm --cached --` as a pathspec. P-1: with `a.md` and `b.md` modified and an untracked file named `:!zz`, `commit(root, [":!zz"], ...)` committed all three files (the exclude-only pathspec means "everything except `zz`"). With an untracked file `*.md`, `git add` also staged the unselected `a.md`. Anyone who can create a file can plant such a name, including the engine worker in its write scope. The planner can name it in `propose_commit_message`, because validation checks only that the path is in the status. The operator sees one path on the card or in the Git screen, while the commit takes every change, an untracked `.env` not covered by `.gitignore` included. A later Push publishes it. This breaks FR-04 ("commit of the selected files") and FR-06 ("exactly those documents"), and the prompt's intent that browser paths are validated. **Remediation:** add `"GIT_LITERAL_PATHSPECS": "1"` to `GIT_ENV` (P-1 re-run: only `:!zz` committed; `a.md` and `b.md` stay modified). Add V18 cases for `:!x`, `:(glob)**` and `*.md` (commit and diff), and a mutation that removes the variable |
| F-02 | Low | SR | `scope.py:156–159` (`SIGNAL_FILES`, not changed); `orchestrator.py:437–452`, `488–503` | **The worker can write and delete `STOP` and `STOPPED.md`** (report §6.0). The state folder is a prefix of the worker's write scope, and neither file is a protected signal file. A worker tool call can delete an operator's `STOP` before the next check point. The run then continues: until the GUI forces it after 60 s (recorded as forced, not requested), and indefinitely under engine-mcp's `stop_engine`, which has no fallback. A worker can also write `STOP` to end its own run with exit 4, or write `STOPPED.md` in advance. `force_stop` keeps an existing `STOPPED.md`, so the planted text is shown as the stop record. This lets model output defeat an operator control (FR-09-03, design §12.0). Under P02.11, a security-relevant low is treated as medium. **Remediation:** add `STOP` and `STOPPED.md` to `SIGNAL_FILES`. Add V1-style tests for a worker write and delete of `STOP` refused as a scope violation, and a mutation that removes them |
| F-03 | Low | — | `orchestrator.py:2893`, `506–515`, `3044` | **A Stop in the first second of a run is discarded.** The epoch is taken in `main_async` after the interpreter has started and imported its modules (P-5: 0.57 to 0.63 s warm on Linux, more on a cold start). A STOP written by `stop_engine` or `POST /api/engine/stop` after the launch but before the epoch is older than the epoch, so it is removed as stale. `stop_engine` has answered `{requested: true}`, and the run continues; the GUI forces it after 60 s. A coarse mtime (for example HFS+, 1 s) widens the window between the epoch and the check. The GUI button cannot reach the window (§4.1). **Remediation:** for a run that `engine_control.start` launched, which already clears an old STOP, skip the stale rule, or compare with the launch record's `started_at` minus a margin. Add a test with a STOP written before `_stop_epoch` for a launched run |
| F-04 | Low | — | `engine_control.py:400–408` (`start`, D-04); `plugins/engine/routes.py:101–110` (`live_pid`) | **A finished run that engine-mcp launched blocks GUI Start and Reset until engine-mcp reaps it.** The launch record's pid is a child of engine-mcp, which reaps it only when one of its tools is called. P-3: `engine_control.pid_alive` in another process reports the zombie as alive. The GUI then refuses Start ('the engine is running') and Reset (409), while its status card shows ended, ship or stopped. **Remediation:** treat the launch-record pid as live only while run.json does not name that pid with `ended` set. Alternatively, ignore the launch record once run.json names its pid. Add a test with a stub `pid_alive` that reports the pid alive while run.json has ended |
| F-05 | Low | — | `runner.py:1171–1199` (`_accept_commit`), `1063–1076` (`_recorder`) | **Commit-first commits the paths the planner proposed, not the review's documents.** The request names the uncommitted stage documents, but `_accept_commit` links any commit proposal recorded in reply to it, whatever its paths. It commits those paths and approves. A proposal for a subset leaves stage documents uncommitted while the stage is approved. A proposal for other changed files commits them under the approval. The card lists the paths, so the operator can see this, but FR-06 says "a commit-message proposal for exactly those documents". **Remediation:** in `_accept_commit`, approve only when the proposal's paths equal the review's current uncommitted stage documents (`_review_paths`). Otherwise refuse 409 or commit without approving. Add a V22 case |
| F-06 | Low | — | `approvals.py:109–126`; `runner.py:1597–1626` (`_approve_locked`) | **An exception after a successful commit loses the commit's record.** When `complete_status_locked` raises `WriteError` (a linter ERROR) or approve.py times out after the commit, the exception leaves `approve` without the hash. The accepted decision is never appended. The proposal stays pending although its commit exists, and a second Accept fails with 'Proposal no longer valid'. D-23 covers only approve.py's non-zero exit. **Remediation:** append the accepted decision with the hash inside `commit_first` handling before the later steps can raise, or catch, record and re-raise in `_approve_locked`. Add a test with a failing status write after the commit |
| F-07 | Low | — | `plugins/git/screen.js:279–300` | **History rows show no diff (FR-12-03; prototype parity).** FR-12-03 requires recent commits "with their message and diff". `vGit` selects a commit (`gitCommit`) and shows its diff in the diff panel. The screen lists hash, subject and chips only, and the departure is not recorded as a deviation (design §7.13). **Remediation:** a read-only `GET /api/git/show?hash=` (hash validated against `log()`), plus row selection that shows the diff in the existing panel. Alternatively, record the departure for hardening |
| F-08 | Low | — | `plugins/engine/routes.py:186–219` (`LogFollower.poll_once`), `290–308` (`get_run`) | **Line indices differ when the follower is primed on a log with a `\r` or another `splitlines` separator.** Priming counts `b"\n"`, but `GET /runs/{id}` and the streamed chunks use `str.splitlines()`, which also splits on `\r`, `\x0b`, `\x0c`, `\x1c`–`\x1e`, `\x85`, `\u2028` and `\u2029`. The orchestrator logs tool results at DEBUG in full, so such characters occur. P-4: the event for line 4 carries `from` 3, and the screen drops it as already shown. D-06's "without gaps or duplicates" then fails for a GUI started during a run. **Remediation:** split on `\n` only, in the follower and in `get_run` (and `run_log`'s tail). Add a V15 case with a `\r` line before priming |
| F-09 | Low | — | `services/git.py:60`, `68–81` | **An ssh passphrase prompt waits for the timeout** (report §6.0). `GIT_TERMINAL_PROMPT=0` does not affect ssh, which reads `/dev/tty`. A GUI started from a terminal with a passphrase-protected key and no agent makes Fetch, Push and Pull wait 120 s, holding the plugin write lock (and `writer.LOCK` during Pull). **Remediation:** set `GIT_SSH_COMMAND` to `ssh -o BatchMode=yes` when neither `GIT_SSH_COMMAND` nor `core.sshCommand` is set by the operator |
| F-10 | Info | — | `status.py:208–232` (`rc1_entries`) | 'Push rejected' is shown for a diverged branch even when no push was tried (D-29). The remedy the entry names is right, but its wording states an event that did not happen; 'Branch diverged from <upstream>' would be accurate. `rc1_entries` also runs four to six git processes on every dashboard call, the cached path included. No action unless the live check shows a delay |
| F-11 | Info | — | `chat/tools.py:234–246`; `chat/proposals.py:577–606` | The tool description says the tool "runs no git command". Validation runs `git status` (read-only; CON-09 met). Only the first line of the message is validated. A model can add its own trailer lines (for example a second `Co-Authored-By` or a `Signed-off-by`) to the body. Consider refusing trailer-shaped lines in a proposed body at hardening |
| F-12 | Info | — | `plugins/engine/screen.js:303–328`; `orchestrator.py:2404–2448` | The gate table's columns are the gates found in the log (the prompt's rule), while FR-09-05 says the columns are taken from the manifest; a gate that never ran has no column. A stop at an iteration's start check is recorded with that iteration in `STOPPED.md`, while `runs()` counts only the iterations logged (one fewer). Neither needs action in this batch; align FR-09-05 or the screen at C2 parity |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

These are pre-existing or outside the change's lines (P02.10.1); they are not findings.

- **O-01:** guide-engine-operations §2.3 says the audit files are preserved, but `_RESET_FILES` removes `audit-index.md` and `audit-report.md` (report §6.0, pre-existing).
- **O-02:** `ai/core/README.md` §1.0 does not describe the new `engine_control` functions (report §6.0).
- **O-03:** `runner.py` uses `items._git_prefix` and `items._next_action`, which are private helpers (report §6.0).
- **O-04:** engine start does not refuse during a GUI test run (audit-c33c9452 F-11). This is now visible on `main`; it is recorded there.
- **O-05:** `pid_alive` treats a zombie as alive for run.json too. A run that engine-mcp launched and that was killed without an end record shows as running until engine-mcp reaps it (pre-existing; F-04 is the new path).

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-4ada53af"
  title: "Verification audit — change-4ada53af RC1 batch A, engine Stop, Engine and Git screens, commit-first approvals"
  date: "2026-12-20"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/engine/src/orchestrator.py, ai/core/src/engine_control.py, ai/engine/mcp/server.py, ai/webui/src/services/git.py, approvals.py, status.py, ai/webui/src/chat/proposals.py, tools.py, runner.py, ai/webui/src/server.py, ai/webui/src/plugins/engine/, ai/webui/src/plugins/git/, dashboard/screen.js, chat.js, app.css /* engine */ and /* git */, tests (aedfefd..9f42ee7, merged into main by 13d8ab3)"
  criteria:
    - "change-4ada53af rational.requirements FR-01 to FR-09"
    - "prompt-4ada53af constraints, V1 to V24, M1 to M14 and success criteria"
    - "design-7d400678 v1.25 §6.0, §7.4, §7.5, §7.7, §7.13, §8.3, §8.4, §12.0, §14.1, §14.2; requirements-7d400678 v1.1 FR-07, FR-08, FR-09, FR-12, NFR-01, NFR-02, NFR-05"
    - "dev/README.md §7.1 RC1 rules; audit-81d5b289 §6.4, §6.5"
    - "report-4ada53af deviations D-01 to D-33 and observations of §6.0"
    - "mutations M1 to M14 re-run on the full suite, each in its own copy"
    - "regressions: full suite at 13d8ab3; linter.py dev and protocol_checker.py dev"
    - "merge resolution with change-c33c9452; commit scope against deliverable.files"
  exclusions:
    - "Smoke S1 to S8 (headless Chromium), left to the combined RC1 live check"
    - "The 12 pre-existing macOS failures of dev/task.md (not reproduced on Linux)"

findings:
  critical: []
  high: []
  medium:
    - "F-01 (security-relevant): selected paths are passed to git as pathspecs; a changed file named ':!x' makes a one-file commit take every change (services/git.py check_paths, commit_locked)"
  low:
    - "F-02 (security-relevant): the worker can write and delete STOP and STOPPED.md (not in scope.SIGNAL_FILES); a model can cancel an operator's Stop"
    - "F-03: a STOP written before the run's epoch (interpreter start, ~0.6 s) is removed as stale; stop_engine reports requested and the run continues"
    - "F-04: an unreaped engine-mcp child counts as live; GUI Start and Reset are refused after the run ended"
    - "F-05: commit-first commits the planner's proposed paths and approves without checking them against the review's documents"
    - "F-06: an exception after the commit-first commit leaves the commit unrecorded and the proposal pending"
    - "F-07: Git history shows no commit diff (FR-12-03; prototype gitCommit); departure not recorded"
    - "F-08: log follower priming counts newlines, the snapshot uses splitlines; a line is dropped after a log with a carriage return"
    - "F-09: GIT_SSH_COMMAND not set; an ssh passphrase prompt waits for the 120 s timeout"
  info:
    - "F-10: 'Push rejected' wording for a diverged branch; uncached git calls per dashboard call"
    - "F-11: tool description says no git command; message body unvalidated (trailer lines)"
    - "F-12: gate columns from the log, not the manifest (FR-09-05); iteration count of a stop at iteration start"

observations:
  - "O-01: guide §2.3 versus _RESET_FILES for audit files (pre-existing)"
  - "O-02: ai/core/README.md does not describe the new engine_control functions"
  - "O-03: runner.py uses private helpers of items.py"
  - "O-04: engine start does not refuse during a GUI test run (audit-c33c9452 F-11)"
  - "O-05: pid_alive treats zombies as alive for run.json too (pre-existing)"

metrics:
  items_audited: 11
  findings_total: 12
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 8
    info: 3

recommendations:
  - "One remediation round (dev/README.md §7.1 rule 3; P02.11): F-01 and the security-relevant low F-02"
  - "F-03 to F-09: record in dev/task.md for the hardening batch"
  - "D-13 and D-20: add GET /api/git/diff-stat and POST /api/reviews/commit-first to design-7d400678 §5.2 at the next revision"
  - "F-12: align FR-09-05 or the gate table at C2 parity"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-4ada53af"
  related_audits:
    - "audit-81d5b289"
    - "audit-c33c9452"

notes: "Suite offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0): 13d8ab3 1583 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M14 killed; control copy passes. Probes P-1 to P-5 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial verification audit of change-4ada53af"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Closure Recommendation

- **Stop condition (P02.11): not met for change-4ada53af.**
  - No acceptance criterion is unmet as specified, and there is no regression.
  - One introduced defect is of medium severity: F-01. F-02 is a security-relevant low, which P02.11 treats as medium.
- **Remediation round:** one is allowed (P02.11; dev/README.md §7.1 rule 3). Its scope is the findings of medium or higher severity and the security-relevant findings:
  - **F-01:** `GIT_LITERAL_PATHSPECS=1` in `GIT_ENV`. V18 cases for `:!x`, `:(glob)**` and `*.md` in commit and diff, and a check that only the selected file is committed and nothing else is staged. A mutation that removes the variable.
  - **F-02:** `STOP` and `STOPPED.md` in `scope.SIGNAL_FILES`. Tests for a worker write and delete refused as a scope violation. A mutation that removes the entries.
- **Optional in the same round, if the operator wants them before hardening:** F-04 and F-05. Both are small and touch the remediated area.
- **Planner actions:**
  - Record this audit in `dev/task.md` against change-4ada53af: stop condition not met, and one remediation round for F-01 and F-02.
  - Record F-03 to F-09 as deferred lows for the hardening batch, and F-10 to F-12 and O-01 to O-05 where an action is recommended (P02.11; dev/README.md §7.1 rule 4).
  - Revise design §5.2 for D-13 and D-20 at the next design revision.
- **After remediation:** a verification audit of the remediation change (P02.10.1). The change then closes after the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial verification audit of change-4ada53af |

---

Copyright (c) 2026 William Watson. MIT License.
