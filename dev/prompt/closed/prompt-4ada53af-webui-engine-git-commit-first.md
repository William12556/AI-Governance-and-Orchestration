Created: 2026 December 19

```yaml
prompt_info:
  id: "prompt-4ada53af"
  task_type: "code_generation"
  source_ref: "change-4ada53af"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-19"
  iteration: 1
  coupled_docs:
    change_ref: "change-4ada53af"
    change_iteration: 1

context:
  purpose: >
    RC1 batch A of the web GUI: engine Stop, Engine screen, Git screen,
    commit-message proposals and commit-first approvals, and the deferred
    approval-flow findings (design-7d400678 v1.24 §14.1).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. A second
    session implements change-c33c9452 (Tests and Logs) in parallel; follow
    the shared touch-point rules below. Read first: dev/README.md §7.1 (RC1
    rules); dev/requirements/requirements-7d400678-web-gui.md v1.1 FR-07,
    FR-08, FR-09, FR-12, NFR-01 to NFR-09; dev/design/design-7d400678-web-gui.md
    v1.25 §3.2, §5.2, §5.3, §6.0, §7.4, §7.5, §7.7, §7.13, §8.3, §8.4, §12.0,
    §14.1, §14.2; dev/mockups/webui-prototype.html functions vEngine and vGit
    (lines about 754 to 803 and 833 to 882) and their action handlers; ai/engine/src/orchestrator.py
    (main_async, the loop around 'loop iteration %d/%d', _log_gate,
    _write_run_record, reset_state, the deadline handling of change-541f5c58,
    archive_prior_logs); ai/engine/mcp/server.py; ai/core/src/engine_control.py,
    paths.py; ai/core/README.md §2.0; ai/webui/src/server.py, plugins.py,
    events.py, security.py; ai/webui/src/plugins/README.md and the three
    existing plugins; ai/webui/src/services/ (status.py, items.py,
    approvals.py, writer.py); ai/webui/src/chat/ (proposals.py, tools.py,
    reviews.py, runner.py, sessions.py); ai/webui/static/ (app.js, chat.js,
    app.css); ai/engine/doc/guide-engine-operations.md;
    dev/task.md row 'Approval flow, deferred from change-81d5b289';
    dev/audit/closed/audit-81d5b289-verification-2026-12-11.md §6.4, §6.5;
    the existing tests in tests/engine and tests/webui for harness styles.
  knowledge_references:
    - "dev/change/change-4ada53af-webui-engine-git-commit-first.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-4ada53af-webui-engine-git-commit-first.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work through the steps on your own; commit at least once per step; fix your own test failures; record each judgement call as a deviation in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Checkpoints: do the steps in the order of specification.description. If you run short of context or time, finish and commit the current step, write the report with the steps done and the steps left in §5.0, push, and stop. A continuation session will resume on the same branch with this prompt."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to design-7d400678, requirements-7d400678, governance, templates, checkers, dev/task.md or README.md."
    - "Shared touch points with the parallel batch C1 (design §14.2): plugin.yaml of other plugins unchanged; app.css additions only, in sections headed '/* engine */' and '/* git */'; app.js unchanged; status.py: new entries in new functions, existing entries unchanged; manifest.yaml unchanged; server.py: change only where a route cannot live in a plugin (the commit proposal accept path uses the existing proposal routes); plugins/README.md §4.0: add the engine and git rows only."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; actions through runBusy (or the plugin's equivalent); confirmation with window.confirm."
    - "Security: every new route under the existing middleware; commands are fixed argument lists, never shell strings; paths from the browser are validated as repository-relative paths present in the current git status; no model output becomes a command."
    - "Git commands from the GUI run with GIT_TERMINAL_PROMPT=0, GIT_EDITOR=true and a timeout (60 s; push, fetch and pull 120 s); a credential prompt fails instead of hanging. No branch, reset, checkout or clean commands."
    - "ai/core/ imports no other framework component (ai/core/README.md §2.0)."
    - "Docstrings and comments of changed code name change-4ada53af and the FR id; each changed file's module docstring or header comment gains a change-4ada53af paragraph."
    - "Low findings, observations and usability points you notice outside this scope: list them in report §6.0, one line each; do not fix them (dev/README.md §7.1 rule 4)."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: >
    FR-01 to FR-09 as written in change-4ada53af, with the precisions below.
    Where this prompt is more specific, it governs. Steps, in this order, at
    least one commit each: (1) FR-01 engine Stop; (2) FR-02 engine control
    and engine-mcp; (3) FR-03 Engine screen; (4) FR-04 git service and Git
    screen; (5) FR-05 and FR-06 commit proposals and commit-first; (6) FR-07
    approval-flow findings; (7) FR-08 and FR-09 dashboard and docs; then
    mutations, smoke and report.
  requirements:
    functional:
      - "FR-01 orchestrator.py: a helper stop_requested(state_dir) -> dict | None reads <state_dir>/STOP (text: requester and time; any content accepted). Check points: before each model call (worker and reviewer), after each tool call, between phases, and at the start of each loop iteration; follow the existing deadline (--duration) checks as the pattern. On a request raise a StopRequested exception caught in main_async: write STOPPED.md with 'Stopped: <time>', 'Iteration: <n>', 'Phase: <work|review|gate|start>', 'Requested by: <STOP content first line or unknown>'; set run.json stopped: 'requested'; remove STOP; rc = 4; log 'engine stopped by request at iteration %d phase %s'. The current tool call finishes before the check. The end record of the existing finally block records rc 4. A STOP whose mtime is earlier than the run's start time is removed at start with log.warning('stale STOP removed') and ignored. reset_state removes STOP and STOPPED.md as well. Worker and reviewer mode honour STOP at their check points too. Exit code table and state file table in guide-engine-operations.md gain exit 4, STOP and STOPPED.md (one row each; Version History row)."
      - "FR-01 also: when --worker-model or --reviewer-model is given, the run log has one line 'model override: worker=<m>' or 'model override: reviewer=<m>' (FR-09-02)."
      - "FR-02 engine_control.py (no framework imports): STATE_FILES gains 'STOP' and 'STOPPED.md'. task_error(project_root, task) holds the tracked-task and task-document checks moved from engine-mcp (_tracked_task_error, _task_document_error, _stages_py) with identical messages. start(project_root, *, mode, task, worker_model=None, reviewer_model=None, python=None) -> dict: refuses (raises EngineError with the message) when engine_state is running, when STOP exists for a live run, or when task_error returns a reason for loop or worker mode; removes a STOP and STOPPED.md left from an earlier run; launches orchestrator.py detached exactly as start_engine does (same command, cwd, start_new_session, log file mcp-<run8>.log), adding --worker-model and --reviewer-model when given; writes mcp-run.json with run_id, pid, mode, task, started_at, log_path and overrides {worker, reviewer} (only those given); returns the record and the Popen object. request_stop(state_dir, requester) writes STOP atomically ('<requester>\\n<iso time>'). force_stop(state_dir, pid) sends SIGTERM to the process group (os.killpg(pid, SIGTERM), falling back to os.kill), then writes STOPPED.md if missing (Phase: unknown, 'forced') and updates run.json with ended, rc null, stopped 'forced' using the existing atomic replace rule. reset(project_root, python=None) runs orchestrator.py --mode reset as reset_engine does and removes mcp-run.json on success. engine_state: a valid record that is not live and has stopped set gives status 'stopped' (before blocked and ship), with stopped_detail = STOPPED.md text; the existing precedence is otherwise unchanged. parse_gates(log_text) -> list of {iteration, gate, type, result} from lines 'loop iteration <i>/<n>' and 'gate=<name> type=<type> result=<RESULT>'; an unparsable gate line yields result 'unknown' (DP-03). runs(project_root) -> list newest first: one entry per engine log (engine_*.LOG in the state folder and in loop.log_archive_dir, deduplicated by file name), with id (file stem), started (from the name's timestamp), mode and task (from the log's start lines, else null), iterations (highest loop iteration), outcome (SHIPPED, BLOCKED, stopped, rc=<n>, or running for the current log of a live run), models (worker and reviewer from the binding lines, else null) and log path. run_log(project_root, run_id, tail=None) returns the text of one listed log (ids not listed: KeyError). Find the exact start, binding and end line formats in orchestrator.py; document them in the module docstring."
      - "FR-02 engine-mcp: start_engine, reset_engine and engine_status call engine_control (output keys unchanged; the Popen handle kept in _PROCS as now). New tool stop_engine(project_dir) -> JSON {requested: true} or {error}: refuses when no run is live; writes STOP with requester 'engine-mcp'. Module docstring lists the tool."
      - "FR-03 plugin engine (plugin.yaml id engine, label Engine, order 50; screen.js; routes.py). Routes: GET / -> status (engine_state, read_budget, record, overrides, roles from ai/config.yaml, ready items with their run type from manifest run_types and the loop stage, using the same readiness rule as the 'ready' entries of status.py), GET /runs, GET /runs/{id} -> {run, gates, log (last 2000 lines)}, POST /start {uuid, worker_model?, reviewer_model?} (the task is the item's active prompt document; refused 409 with the reason when not ready or running), POST /stop (writes STOP with requester 'webui'; starts a background task that calls force_stop if the run is still live 60 s later), POST /reset (409 while running). Live log: while a run is live, new lines of its log are published as engine.log events {run, lines} at most once per second (poll the file; no new watcher package). Screen after vEngine: status card; start card with the ready item picker, run type, worker and reviewer pickers defaulting to the roles (the list of models comes from the existing chat models route), Start, Stop, Reset (window.confirm); an override is marked 'override' in the status card; SHIP shows 'Review and accept' which opens the item's chat session and its review (existing review route); BLOCKED shows BLOCKED.md text and 'Return to stage' with a stage picker of the stages before the loop stage, which opens the item's session and sends the message 'The engine run ended BLOCKED. Propose the revision of the <stage> document that resolves this:' followed by the BLOCKED.md text; stopped shows STOPPED.md text; run view with the gate table (rows iteration, columns the gates found, cells PASS/FAIL/UNCHECKED/SKIPPED/unknown), log with All, Worker, Reviewer, Gates filter (filter by the log's phase markers and 'gate=' lines; record the markers used in the report) and Follow; run history table; 'Ask planner about this run' opens the item's session (the project session when the run has no item) and sends 'Explain this engine run. Do not propose changes while it is running.' with run id, outcome, iterations and the last 40 log lines; it is a button only (FR-09-07). Prototype-only controls are not built (design §7.13)."
      - "FR-04 services/git.py (no third-party library): branch(); status() -> groups [{uuid or 'Other', title (work item title when known), files [{path, status (M, A, D, R, ??)}]}] from 'git status --porcelain=v1 -z'; diff(path) for tracked files 'git diff HEAD -- <path>', for untracked files the content as added lines (at most 200 KB, else a size notice); commit(paths, message, trailer=None) under writer.LOCK: paths must all be in the current status; untracked ones are added with 'git add -- <paths>'; then 'git commit -m <message> [-m <trailer>] -- <paths>'; returns the hash; log(n=50) with markers approval (subject starts 'approve: '), not_pushed (in 'git rev-list @{u}..HEAD') and remote (in 'git rev-list HEAD..@{u}', after a fetch); fetch(); ahead_behind() via 'git rev-list --left-right --count HEAD...@{u}' (no upstream: {upstream: null}, push disabled); push() -> ok or {rejected: true, message}; pull_rebase(); rebase_state() -> {active, conflicts (git diff --name-only --diff-filter=U)}; rebase_continue(); rebase_abort(). Plugin git (id git, label Git, order 90) with routes GET / (branch, groups, ahead_behind, rebase state), GET /diff?path=, GET /log, POST /commit {paths, message}, POST /fetch, /push, /pull-rebase, /rebase-continue, /rebase-abort. Screen after vGit: groups with group and file checkboxes, diff panel, message field, 'Draft message with planner', 'Commit n file(s)' (disabled with no selection or empty message), remote card with ahead and behind, Fetch, Push, the rejection text and 'Pull (rebase), then push', a stopped rebase with the conflicting files, Continue and Abort, history with chips. The Dashboard's existing git cache follows HEAD, index and refs already; publish state area git after each write."
      - "FR-05 chat: proposals.py validates kind commit: {kind: 'commit', paths: [...], message: str}; paths non-empty and all in the current git status; message non-empty, first line at most 72 characters and matching ^(feat|fix|docs|test|refactor|chore|style|perf|build|ci)(\\([^)]+\\))?!?: .+$; problems return to the planner as a tool error. tools.py: propose_commit_message {paths, message} records the proposal (CON-09: no write). Accept of a commit proposal calls git commit(paths, message, trailer 'Co-Authored-By: planner (<provider>:<model>)' using the session's model) and records the hash in the accepted event; the card then shows the hash. Edit changes the message only (validated again). The Git screen's 'Draft message with planner' opens the work item's session when all selected paths belong to one work item, else the project session, and sends 'Propose a commit message with propose_commit_message for these paths:' with the paths and 'git diff --stat' of them; the resulting card can be accepted from the chat. A message typed in the Git screen commits without a trailer."
      - "FR-06 review cards (reviews.py, approvals.py, chat.js): when the review's stage documents have uncommitted changes, the card offers 'Commit documents, then approve' besides Approve. It sends, in the same session, 'Propose a commit message with propose_commit_message for exactly these paths:' with the uncommitted stage documents and marks the request origin 'commit-first' with the review id. Accepting a commit proposal linked to an open review commits the paths and then runs the approval of that review in the same request, holding writer.LOCK across both (approvals.approve gains commit_first=(paths, message, trailer); design §7.4 step 2). The commit does not change blob hashes, so the review stays bound. A failed commit approves nothing and shows git's first error line. When no model of the session is usable, the card offers an editable message 'docs(<uuid>): <stage> documents' with 'Commit and approve' instead (NFR-06). Approve without commit stays as it is."
      - "FR-07 per the dev/task.md row: (F-01) the supersede checks in the session view and in open_review are skipped while writer.LOCK is held (non-blocking acquire test or a flag set by approve); (F-02) tests for approved winning over superseded in both event orders and for a closed proposed change of an open item under rule (iii); (O-06) the 409 text for a stage that no longer needs approval ends without 'open a new review with Review and approve'; (O-07) a session view with an open review runs stages.scan once (pass the report through)."
      - "FR-08 dashboard: the Engine card and the Git card are clickable and call api.open('engine') and api.open('git'). status.py gains, in new functions appended after the existing ones, waiting entries 'stopped' (Engine run stopped: <task>) and 'git' (Push rejected or Rebase stopped) when not already produced by existing code."
      - "FR-09 plugins/README.md §4.0: rows for engine and git with their routes and purpose; Version History row."
    technical:
      language: "Python; JavaScript (ES modules); CSS; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/, ai/engine/src/, ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "No new process. The engine checks a marker file; engine_control holds start, stop, reset, history and gate parsing for engine-mcp and the GUI; two plugins with their routes; one git service; one proposal kind and one chat tool."
  components:
    - name: "orchestrator Stop"
      type: "Python (ai/engine/src/orchestrator.py)"
      purpose: "End a run on request and keep its state (FR-01)"
      interface:
        inputs: [{ name: "STOP", type: "file in the state folder", description: "requester and time" }]
        outputs: { type: "exit code 4, STOPPED.md, run.json stopped", description: "the stopped run" }
      logic: ["check at model calls, after tool calls, between phases and iterations; write STOPPED.md; remove STOP; rc 4"]
    - name: "engine_control"
      type: "Python module (ai/core/src/engine_control.py)"
      purpose: "Start, stop, reset, history and gate parsing shared by engine-mcp and the GUI (FR-02)"
      interface:
        inputs: [{ name: "project_root, state_dir", type: "paths", description: "the project and its state folder" }]
        outputs: { type: "dicts", description: "run records, status, runs, gates" }
        raises: ["EngineError (refusal with message)", "KeyError (unknown run)"]
      logic: ["checks moved from engine-mcp; detached launch; STOP marker; SIGTERM fallback; log parsing"]
    - name: "git service"
      type: "Python module (ai/webui/src/services/git.py)"
      purpose: "Git status, diff, commit, log, fetch, push and rebase handling for the GUI (FR-04)"
      interface:
        inputs: [{ name: "paths, message", type: "list[str], str", description: "validated against the current status" }]
        outputs: { type: "dicts", description: "status groups, hashes, results" }
        raises: ["GitError (git's first error line)"]
      logic: ["fixed argument lists; prompts disabled; timeouts; writes under writer.LOCK"]
    - name: "engine and git plugins"
      type: "Plugins (ai/webui/src/plugins/engine/, ai/webui/src/plugins/git/)"
      purpose: "Engine and Git screens (FR-03, FR-04)"
      interface:
        inputs: [{ name: "routes", type: "HTTP", description: "under /api/engine/ and /api/git/" }]
        outputs: { type: "JSON and engine.log events", description: "screen data" }
      logic: ["render after vEngine and vGit; actions through the plugin API"]
  dependencies:
    internal: ["ai/core/src/engine_control.py", "ai/core/src/paths.py", "ai/webui/src/services", "ai/webui/src/chat", "ai/engine/src/orchestrator.py"]
    external: []

testing:
  unit_tests:
    - { scenario: "V1 (FR-01): a loop run with stub providers; STOP written before the second model call", expected: "exit 4; STOPPED.md with iteration and phase; run.json stopped 'requested' and rc 4; STOP removed; other state files kept" }
    - { scenario: "V2 (FR-01): STOP written during a tool call", expected: "the tool call completes and its result is logged before the run stops" }
    - { scenario: "V3 (FR-01): STOP older than the run start", expected: "removed with the warning; the run proceeds" }
    - { scenario: "V4 (FR-01): --mode reset with STOP and STOPPED.md present", expected: "both removed" }
    - { scenario: "V5 (FR-01): --worker-model given", expected: "the log has 'model override: worker=<m>'" }
    - { scenario: "V6 (FR-02): engine_control.start refusals: running, untracked task, task document error", expected: "EngineError with the messages engine-mcp gave before; nothing launched" }
    - { scenario: "V7 (FR-02): start with overrides (Popen stubbed)", expected: "the command has --worker-model and --reviewer-model; mcp-run.json has overrides; an old STOP and STOPPED.md removed" }
    - { scenario: "V8 (FR-02): force_stop on a sleeping child process group", expected: "the process ends; STOPPED.md and run.json stopped 'forced', rc null" }
    - { scenario: "V9 (FR-02): engine_state with stopped set and not live", expected: "status stopped with stopped_detail; with a live pid still running" }
    - { scenario: "V10 (FR-02): parse_gates on a fixture log with two iterations and one malformed gate line", expected: "rows per iteration; the malformed line gives 'unknown'" }
    - { scenario: "V11 (FR-02): runs() with logs in the state folder and the archive folder, one duplicated", expected: "deduplicated, newest first, outcomes SHIPPED, BLOCKED, stopped and rc" }
    - { scenario: "V12 (FR-02): engine-mcp start_engine, engine_status, reset_engine output keys unchanged; stop_engine with and without a live run", expected: "same keys as before; {requested: true}; {error}" }
    - { scenario: "V13 (FR-03): routes through server.create_app: GET /api/engine/, POST start for a ready item and for a not-ready item, POST stop, POST reset while running", expected: "200 with status; 409 reasons; STOP written with requester webui; 409" }
    - { scenario: "V14 (FR-03): the 60 s fallback with the delay patched to 0.1 s and a live stub pid", expected: "force_stop called once" }
    - { scenario: "V15 (FR-03): engine.log events while a log grows", expected: "new lines published, none twice" }
    - { scenario: "V16 (FR-04): git service on a temporary repository with a bare remote: status groups by uuid and Other; diff of tracked and untracked files; commit of a selection leaves other changes uncommitted", expected: "as specified; the hash returned" }
    - { scenario: "V17 (FR-04): push rejected after the remote moved; pull_rebase with a conflict; rebase_state; abort; then pull_rebase without conflict and push", expected: "rejected with message; conflicts listed; state cleared by abort; push succeeds" }
    - { scenario: "V18 (FR-04): commit of a path not in the status, and a path '../x'", expected: "refused; nothing committed" }
    - { scenario: "V19 (FR-04): all /api/git/ and /api/engine/ POST routes without token, without cookie, with a foreign Origin", expected: "refused as the other routes" }
    - { scenario: "V20 (FR-05): commit proposal validation: bad first line, 80-character subject, path not changed, empty paths", expected: "tool errors naming the field" }
    - { scenario: "V21 (FR-05): accept a commit proposal", expected: "the commit has the message and the Co-Authored-By trailer with the session model; the accepted event has the hash; a commit from the Git screen has no trailer" }
    - { scenario: "V22 (FR-06): commit-first: a review with uncommitted stage documents; accept the linked commit proposal", expected: "documents committed, then approve.py run; the review approved; with a failing commit (pre-commit hook in the temp repo) nothing approved and the error shown" }
    - { scenario: "V23 (FR-07): view while writer.LOCK is held by an approval; the four F-02 and O-06 cases; stages.scan call count for a view with an open review", expected: "no supersede during the lock; as specified; one scan" }
    - { scenario: "V24 (FR-08, FR-03, FR-04): static checks of the engine and git screens and the dashboard cards", expected: "no innerHTML or inline style; window.confirm before Reset and Stop; api.open('engine') and api.open('git') in the dashboard; no prototype-only control text" }
  edge_cases:
    - "No upstream branch: push disabled with 'No upstream branch'."
    - "A run started by engine-mcp is shown and can be stopped from the GUI."
    - "The GUI restarted during a run: status and live log resume from the files (FR-02-03)."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; V1 to V24 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (M1) the stop check before model calls removed: V1 fails. (M2) STOP not removed on stop: V1 fails. (M3) the stale STOP rule removed: V3 fails. (M4) reset keeps STOPPED.md: V4 fails. (M5) start ignores task_error: V6 fails. (M6) force_stop does not record forced: V8 fails. (M7) engine_state ignores stopped: V9 fails. (M8) parse_gates drops malformed lines: V10 fails. (M9) runs() without deduplication: V11 fails. (M10) commit without the status check: V18 fails. (M11) GIT_TERMINAL_PROMPT not set: a test asserting the environment fails (add it to V16). (M12) accept without the trailer: V21 fails. (M13) commit-first approves after a failed commit: V22 fails. (M14) supersede during the lock: V23 fails. Record results."
    - "Smoke (headless Chromium, as audit-b5ecda1f §5.3, stub providers and a stub orchestrator script that writes log lines and honours STOP): (S1) Engine screen lists a ready item; Start with a worker override; the status shows running and 'override'; (S2) the log streams and the Gates filter shows gate lines; (S3) Stop: status stopped with STOPPED.md text; (S4) Reset with confirm; (S5) run history lists the runs; selecting one shows its gate table; (S6) Git screen: a group selection, diff shown, typed message, Commit: the history shows the commit; (S7) Draft message with planner with a stub planner reply that calls propose_commit_message; accept: commit with trailer; (S8) review card with uncommitted documents: Commit documents, then approve; the stage shows approved. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-4ada53af-webui-engine-git-commit-first.md dev/prompt/closed/ only when all steps are done; leave the issue and change documents active"
    - "Commits: feat(engine) for step 1, feat(core) for step 2, feat(webui) for steps 3 to 6 and 8, test(...) for tests, docs(...) for guides, the report and the prompt move"
  files:
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-01)" }
    - { path: "ai/engine/doc/guide-engine-operations.md", content: "modified (FR-01 rows, Version History)" }
    - { path: "ai/engine/mcp/server.py", content: "modified (FR-02)" }
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-02)" }
    - { path: "ai/webui/src/services/git.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/services/approvals.py", content: "modified (FR-06)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-08, new functions only)" }
    - { path: "ai/webui/src/chat/proposals.py", content: "modified (FR-05)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-05)" }
    - { path: "ai/webui/src/chat/reviews.py", content: "modified (FR-06, FR-07)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-05 to FR-07)" }
    - { path: "ai/webui/src/server.py", content: "modified only if a route cannot live in a plugin (record why in §5.0)" }
    - { path: "ai/webui/src/plugins/engine/plugin.yaml, screen.js, routes.py", content: "new (FR-03)" }
    - { path: "ai/webui/src/plugins/git/plugin.yaml, screen.js, routes.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js", content: "modified (FR-08)" }
    - { path: "ai/webui/src/plugins/README.md", content: "modified (FR-09 rows only)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-05, FR-06 cards)" }
    - { path: "ai/webui/static/app.css", content: "modified (sections /* engine */ and /* git */ only)" }
    - { path: "tests/engine/test_engine_stop.py, tests/core/test_engine_control_rc1.py, tests/webui/test_webui_engine_screen.py, tests/webui/test_webui_git.py, tests/webui/test_webui_commit_first.py", content: "new (V1 to V24)" }
    - path: "dev/reports/report-4ada53af-webui-engine-git-commit-first.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary (steps done); 2.0 Files changed; 3.0 Test results (baseline
        and final counts, V1 to V24, M1 to M14, smoke S1 to S8); 4.0
        Governance checks; 5.0 Deviations and judgement calls (and steps
        left, if stopped at a checkpoint); 6.0 Observations (lows and
        usability points for the hardening batch); 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-09 met; V1 to V24 pass; M1 to M14 each fail their tests; smoke S1 to S8 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "RC1 batch A, wave 1, in parallel with change-c33c9452. The planner reviews the branch; the operator merges per CLAUDE.md §4.0; one verification audit follows (P02.10.1); the live check is the combined RC1 live check after hardening (dev/README.md §7.1)."
```

Copyright (c) 2026 William Watson. MIT License.
