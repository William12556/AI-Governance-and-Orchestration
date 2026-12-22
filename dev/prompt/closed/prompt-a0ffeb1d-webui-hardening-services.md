Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-a0ffeb1d"
  task_type: "code_generation"
  source_ref: "change-a0ffeb1d"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-a0ffeb1d"
    change_iteration: 1

context:
  purpose: >
    RC1 hardening part 1: the deferred findings of batches A, B1, C1 and C2
    in the web GUI's services, engine control and the orchestrator, and the
    twelve test failures on macOS.
  integration: >
    Base: the current head of this session's branch, after change-3da86f31,
    with origin/main merged in once more (git fetch origin; git merge
    --no-edit origin/main) for the extended FR-06 of this prompt.
    No other session changes code. Read first: CLAUDE.md; dev/README.md §7.0,
    §7.1; the findings sections of the audits named in issue-a0ffeb1d (dev/
    audit/; the remediation text of each finding applies unless a precision
    below says otherwise); the files in deliverable.files; their tests.
  knowledge_references:
    - "dev/change/change-a0ffeb1d-webui-hardening-services.md (rational.requirements FR-01 to FR-08 are normative)"
    - "dev/issue/issue-a0ffeb1d-webui-hardening-services.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, governance.md or the checkers. Guides and README files belong to the next prompt."
    - "Existing tests: no existing assertion changes, with two exceptions: the text 'Push rejected: origin/main has 1 commits' of the status entry in test_webui_git.py (FR-04), and a test that requires GIT_LITERAL_PATHSPECS in the environment, if there is one (FR-04). In test_d2_run_git_env only the command changes. Any other conflict: leave that finding out, record it in report §5.0 and go on."
    - "A finding that turns out to be fixed already, or not to exist: say so in report §5.0 with the evidence; add the test if it is missing."
    - "Front end: no inline style, inline script or innerHTML; text through textContent."
    - "Docstrings and comments name change-a0ffeb1d and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): stay on this session's branch; record the starting commit of this prompt; commit and push after each FR; the only merge is that of origin/main at the start; no pull request, force-push or history rewrite."
    - "Baseline: the full suite before the first edit."

specification:
  description: >
    FR-01 to FR-08 of change-a0ffeb1d with the precisions below, in the order
    FR-07, FR-01, FR-08, FR-02, FR-03, FR-04, FR-05, FR-06; then mutations,
    smoke and report.
  requirements:
    functional:
      - "FR-07 engine logger: an autouse fixture in the conftest.py of tests/webui, tests/engine and tests/core saves the logger 'engine' (handlers, level, propagate, disabled) before each test and restores it after; handlers added by the test are closed. tests/webui additionally starts each test with propagate True, no handlers and level NOTSET. Existing fixtures that do this for one module stay. Proof on Linux: run tests/webui with a small plugin outside the repository that sets propagate to False at session start, once without and once with the fixture; record both results in report §3.0. Look for another cause as well: list every test that is skipped here and would run on a Mac with a live oMLX, and say whether it leaves process-wide state (logger, environment, urllib opener, event loop)."
      - "FR-07 test_d2_run_git_env: the alias calls printenv once per name in a sh loop, so BSD printenv gives the same three lines; the assertions stay."
      - "FR-01 logs: an admitting root counts only when its real path equals the real project root joined with its lexical path, so no component below the project root is a link. This holds for each readable path, ai/, the state folder and loop.log_archive_dir. Otherwise it admits nothing and errors names it: '<key>: <path>: is or passes through a symbolic link'. A project root that is itself reached through a link stays allowed. Links below a root to a target below the same root stay allowed (change-6a770fc6)."
      - "FR-01 logs.read opens the resolved path, then compares os.fstat of the descriptor with os.lstat of the resolved path (same device and inode, a regular file, not a link) and checks the containment again; a difference is KeyError as for an unlisted path. Guides: services/help.py and chat/tools.py read through one helper that opens with O_NOFOLLOW where the platform has it, refuses a link or anything that is not a regular file, and reads from that descriptor; a refused guide counts as not found."
      - "FR-08 _validate_write_scope(..., protected=()) passes protected through to scope.check; the default keeps its behaviour."
      - "FR-02 Stop: when mcp-run.json names the pid of this process, a STOP present at the stale check was written after the launch (engine_control.start removed older ones) and is honoured at the first check point. Without such a record the present rule applies."
      - "FR-02 liveness: a launch-record pid is live only while run.json does not name the same pid with an end time. One function in engine_control.py decides this; start(), the engine plugin's live_pid and the reset refusal use it. It holds for engine-mcp too, which uses engine_control."
      - "FR-02 exclusion: POST /api/engine/start refuses with 409 'a test run is in progress' while the GUI's test runner is active, and holds writer.LOCK around engine_control.start as the audit Accept does, in the worker thread. The test runner's own refusal stays."
      - "FR-02 left-over audit index: GET /api/engine/ tells that audit-index.md lies in the state folder and no audit run is in progress. The Engine screen then shows next to Start run: 'audit-index.md is in the engine state: a run now uses the audit recipes. Reset the engine for a normal run.', and Start run asks with window.confirm. The route does not refuse."
      - "FR-03 paths: with an open linked review, _accept_commit compares the proposal's paths with _review_paths as sets before anything is committed. A difference is refused with 409 'the proposal does not name exactly the review's uncommitted documents; use Commit first again', naming the paths missing and in excess; the proposal stays pending."
      - "FR-03 record: approvals.approve gets an optional on_commit(hash), called immediately after the commit succeeded and before any later step; the runner records the accepted decision there, once. A later exception still reaches the operator, with the text extended by 'the commit <short hash> was made'."
      - "FR-03 trailers: validate_commit refuses, for a planner's proposal only, a body line that starts with a word ending in '-by:' (any letter case), with the text that the GUI adds the trailer. A message typed on the Git screen is not affected."
      - "FR-04 paths: GIT_LITERAL_PATHSPECS leaves GIT_ENV. Every path argument of add, commit, rm --cached, diff and diff-stat is passed as ':(literal)<path>' behind '--', built by one function. The tests of change-f7120c1b for ':!x', ':(glob)**' and '*.md' pass unchanged. A test with a pre-commit hook shows that the variable is not set and that a pattern in the hook matches."
      - "FR-04 ssh: for fetch, push and pull, GIT_SSH_COMMAND='ssh -o BatchMode=yes' is set when neither GIT_SSH_COMMAND nor GIT_SSH is in the environment and git config core.sshCommand is empty."
      - "FR-04 text of the status entry: 'Branch diverged: <upstream> has <n> commits this branch does not have; pull (rebase), then push'. The text after a push that git rejected stays."
      - "FR-04 history: GET /api/git/show?hash= gives {hash, subject, body, author, date, diff, truncated} for a commit that log() lists; any other value is 404 without a git call that contains it. The diff uses the options and the size limit of diff(). In the Git screen a history row is selectable by click and keyboard, shows message and diff in the existing diff panel, and selecting a file shows the file's diff again. Control text in help-catalogue.yaml."
      - "FR-05 logs route: offset needs isascii() and isdigit(), else 400. Runner: pending lines are flushed by a timer every PUBLISH_INTERVAL while a command runs; the first record is written before the run is marked active, and a failed write leaves the runner free and answers 500 with the reason; Runner.output is a deque(maxlen=OUTPUT_KEEP), counts come from the last lines as before."
      - "FR-05 targets: '<path>::<name>' is accepted: the part before the first '::' follows the rules for a path and is an existing file; the rest is not empty and has no control character. It is quoted like every target."
      - "FR-05 line numbers: the engine log is split at line feeds only, a trailing carriage return removed, in LogFollower, in GET /api/engine/runs/{id} and in run_log's tail; one helper for the three."
      - "FR-06 link_locked links a row only when its ID cell is empty and its status allows the action start; it returns the reason otherwise. The accept that created the work item succeeds in any case and carries the warning 'The register row was not linked: <reason>' in its result and on the card. A row that is gone gives the same warning."
      - "FR-06 writer.py: _apply_locked becomes the public apply_locked; if a test uses the old name, keep it as an alias."
      - "FR-06 dispositions: the sessions opened for a proposal are recorded with the proposal in the session file before the write; a second Accept reuses them. Before any session is opened, the checks that would refuse the write are run once under writer.LOCK. audits.close moves the report back when the move of the index fails, and reports the failure."
      - "FR-06 finding ids: every id the report view lists is accepted: 1 to 64 characters, no whitespace or control character, looked up in the report instead of matched by a pattern. The YAML of the dispositions block stays valid for each of them."
      - "FR-06 hidden findings (planner review of change-6a18c2a1, 2026-12-22; report-6a18c2a1 §6.0 items 1 to 3), audits.engine_findings: (a) when a block repeats a field key, a new finding starts under the same heading and iteration, so two findings below one heading are both listed; (b) a block is skipped only when its one non-empty line is '- No findings' with or without a full stop, in any letter case; with any other text beside it and no readable field it is listed with severity unknown and the UNREADABLE text. (c) Severities other than the five known ones are counted and shown in the reports list ('n unknown'), so such a report never shows 'none'. (d) A report that is not valid UTF-8 is listed, read with replacement characters and with the warning 'The report is not valid UTF-8; dispositions cannot be recorded.'; dispose and close are refused with 409. The numbering F-n stays in file order; the cases of A7 stay valid."
    technical:
      language: "Python; JavaScript (ES modules); YAML"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/, ai/core/src/ and ai/engine/src/"]

design:
  architecture: "Each finding is corrected where it arises; rules used in several places get one function."
  components:
    - name: "guarded reads"
      type: "Functions (ai/webui/src/services/logs.py, help.py)"
      purpose: "Links do not widen what is read (FR-01)"
      interface:
        inputs: [{ name: "path", type: "Path", description: "a listed log or a discovered guide" }]
        outputs: { type: "bytes or text", description: "the content, or a refusal as for an unknown file" }
      logic: ["root without links; check of the opened descriptor"]
    - name: "run liveness"
      type: "Function (ai/core/src/engine_control.py)"
      purpose: "One answer to 'is a launched run alive' (FR-02)"
      interface:
        inputs: [{ name: "state_dir, pid_alive", type: "Path, callable", description: "state folder and process check" }]
        outputs: { type: "int or None", description: "the pid of the live run" }
      logic: ["an ended run in run.json overrides a process that is not reaped"]
    - name: "commit record"
      type: "Callback (ai/webui/src/services/approvals.py)"
      purpose: "A made commit is always recorded (FR-03)"
      interface:
        inputs: [{ name: "on_commit", type: "callable", description: "called with the hash" }]
        outputs: { type: "None", description: "" }
      logic: ["called directly after the commit"]
  dependencies:
    internal: ["ai/core/src/scope.py (read only)", "ai/core/src/paths.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "H1 (FR-01): readable path logs is a link to private/, to '.', and a folder below a link; log_archive_dir a link; the state folder a link; the project root reached through a link", expected: "nothing listed or read and an error naming the entry; the last one works" }
    - { scenario: "H2 (FR-01): the file replaced by a link, and by another file, between the check and the open (patched)", expected: "KeyError or 404; the target's content is not returned" }
    - { scenario: "H3 (FR-01): a guide replaced by a link after discovery, through read_guide and the route; a FIFO in the guide folder", expected: "not found; no hang" }
    - { scenario: "H4 (FR-02): STOP written before the epoch of a run whose launch record names it; the same without a record", expected: "exit 4 at the first check point; removed as stale" }
    - { scenario: "H5 (FR-02): run.json ended, the launch pid still reported alive; run.json of another pid", expected: "Start and Reset allowed; refused" }
    - { scenario: "H6 (FR-02): engine start during a test run; start while another thread holds writer.LOCK", expected: "409; waits, then decides on the current state" }
    - { scenario: "H7 (FR-02): audit-index.md present and idle; during an audit run", expected: "announced; not announced" }
    - { scenario: "H8 (FR-03): proposal paths equal, a subset, a superset, other files", expected: "approved; 409 each, nothing committed, proposal pending" }
    - { scenario: "H9 (FR-03): a linter error, and a timeout of approve.py, after the commit", expected: "decision accepted with the hash once; the error names the commit" }
    - { scenario: "H10 (FR-03): body lines Co-Authored-By:, signed-off-by:, 'Stand-by: mode' and a line without a colon; the same on the Git screen", expected: "first three refused with the reason, the last accepted; all accepted" }
    - { scenario: "H11 (FR-04): commit, add, rm --cached, diff and diff-stat for ':!x', ':(glob)**', '*.md', ':(literal)a' and names with spaces; a pre-commit hook that uses a pattern", expected: "only the named file; the hook sees no variable and matches" }
    - { scenario: "H12 (FR-04): environment of fetch, push and pull with and without the operator's ssh settings", expected: "BatchMode only when none is set; commit and status unaffected" }
    - { scenario: "H13 (FR-04): show for a listed commit, a merge, an unlisted hash, '--help', 'HEAD'", expected: "message and diff; diff or an empty diff with a note; 404 and no git call with the value" }
    - { scenario: "H14 (FR-05): offset '²', '-1', '12'; quiet output after one line", expected: "400, 400, 200; published within two intervals" }
    - { scenario: "H15 (FR-05): the first record cannot be written; 5000 output lines", expected: "500 with the reason and the next run starts; at most OUTPUT_KEEP kept, counts right" }
    - { scenario: "H16 (FR-05): targets 'tests/a.py::T::t[x y]', 'tests/a.py::', '-x::t', '@x::t', '../a.py::t', a folder with '::'", expected: "accepted and quoted; the others 400" }
    - { scenario: "H17 (FR-05): a log with carriage return, form feed and U+2028 before the follower starts", expected: "the same numbers in the live events and in the stored run" }
    - { scenario: "H18 (FR-06): two sessions started for one row; a row deferred meanwhile; a row dropped meanwhile", expected: "first link kept; not linked; warning in each case; the work item is created" }
    - { scenario: "H19 (FR-06): dispositions: the write refused after the sessions were opened, then Accept again; Close with a failing index move; ids 'F4-01', 'SEC-001-a', 65 characters, one with a space", expected: "one session per finding; both files in place and the error; first two accepted, the others refused" }
    - { scenario: "H20 (FR-07): the log tests after a test that sets propagate False on the logger 'engine'", expected: "pass" }
    - { scenario: "H21 (FR-06): one heading with high then low; three findings under one heading, the second without a severity; '- No findings.' beside star bullets, beside prose, and as '- No findings except ...'; plain '- No findings.'; a report with unknown severities only; a report with an invalid byte", expected: "both listed; three listed, the second unknown; each listed as unknown; skipped; counted as unknown; listed with the warning, dispose and close 409" }
  edge_cases:
    - "A platform without O_NOFOLLOW falls back to lstat and the comparison of the descriptor."
    - "Commit-first for a document that was committed meanwhile: the proposal is refused with the new set."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/core tests/engine tests/webui -q; both checkers; record counts and skips."
    - "After: the same; no failures; H1 to H21 pass; both checkers 0 errors. Run the suite once more in the order tests/webui tests/engine tests/core."
    - "Mutations (not committed), each in its own copy, full offline suite: (N1) the lexical comparison of the root removed: H1 fails. (N2) the descriptor check removed: H2 fails. (N3) guides opened without the link check: H3 fails. (N4) the launch record ignored for STOP: H4 fails. (N5) the ended run ignored: H5 fails. (N6) the path comparison of commit-first removed: H8 fails. (N7) the decision recorded at the end: H9 fails. (N8) paths passed without ':(literal)': H11 fails. (N9) the flush timer removed: H14 fails. (N10) splitlines restored in the follower: H17 fails. (N11) link_locked without the status check: H18 fails. (N12) the logger fixture removed: H20 fails. (N13) the last value of a repeated field wins again: H21 fails. (N14) a No findings line skips a block with other text: H21 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (S1) Git: a history row by mouse and keyboard, then a file; (S2) Engine: the note and the confirmation with a left-over audit index, Reset, no note; (S3) Tests: a node id as target, output of a slow test appears at once; (S4) commit-first with a wrong path set is refused on the card. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-a0ffeb1d-webui-hardening-services.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and go on with the next prompt of the queue"
  files:
    - { path: "ai/webui/src/services/logs.py, help.py, tests.py, git.py, tasks.py, audits.py, approvals.py, status.py, writer.py", content: "modified (FR-01 to FR-06)" }
    - { path: "ai/webui/src/chat/runner.py, proposals.py, tools.py", content: "modified (FR-01, FR-03, FR-06)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-06, the warning on the card, only if it is not shown already)" }
    - { path: "ai/webui/src/plugins/engine/routes.py, screen.js; plugins/git/routes.py, screen.js; plugins/logs/routes.py", content: "modified (FR-02, FR-04, FR-05)" }
    - { path: "ai/webui/src/help-catalogue.yaml, ai/webui/static/app.css", content: "modified (texts and styles of the new elements only)" }
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-02, FR-05)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-02 stale check, FR-08)" }
    - { path: "tests/webui/conftest.py, tests/engine/conftest.py, tests/core/conftest.py", content: "modified or new (FR-07)" }
    - { path: "tests/webui/test_webui_layout_remediation.py, test_webui_git.py", content: "modified (the exceptions named in constraints)" }
    - { path: "tests/webui/test_webui_hardening_services.py, tests/engine/test_hardening_engine.py", content: "new (H1 to H21)" }
    - { path: "ai/webui/src/plugins/audits/screen.js", content: "modified (FR-06 (c), the counts, only if they are built there)" }
    - path: "dev/reports/report-a0ffeb1d-webui-hardening-services.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with a
        table of every finding of issue-a0ffeb1d and its state; 2.0 Files
        changed; 3.0 Test results (baseline and final, the polluted-logger
        runs, H1 to H21, N1 to N14, smoke S1 to S4); 4.0 Governance checks;
        5.0 Deviations and judgement calls; 6.0 Observations; 7.0 Session
        branch, starting commit of this prompt and all commit hashes.
        Version History row 1.0.

success_criteria:
  - "FR-01 to FR-08 met; H1 to H21 pass; N1 to N14 each fail their tests; smoke S1 to S4 pass"
  - "Full suite: no failures in both orders; both checkers 0 errors on dev/"
  - "The commits of this prompt touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Hardening part 1, third prompt of the queue of 2026-12-22 (after 3da86f31, before a4efecdd). The operator runs the suite on macOS after the merge."
```

Copyright (c) 2026 William Watson. MIT License.
