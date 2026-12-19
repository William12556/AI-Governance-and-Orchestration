Created: 2026 December 19

```yaml
prompt_info:
  id: "prompt-c33c9452"
  task_type: "code_generation"
  source_ref: "change-c33c9452"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-19"
  iteration: 1
  coupled_docs:
    change_ref: "change-c33c9452"
    change_iteration: 1

context:
  purpose: >
    RC1 batch C1 of the web GUI: Tests and Logs screens with a test runner
    service and a log service (design-7d400678 v1.24 §14.1).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. A second
    session implements change-4ada53af (engine, Git, approvals) in parallel;
    follow the shared touch-point rules below. Read first: dev/README.md
    §7.1 (RC1 rules); dev/requirements/requirements-7d400678-web-gui.md v1.1
    CON-06, FR-15, FR-16, NFR-01, NFR-06, NFR-09; dev/design/design-7d400678-web-gui.md
    v1.25 §3.2, §5.2, §5.3, §6.0, §7.8, §7.10, §7.13, §9.2, §14.1, §14.2;
    dev/mockups/webui-prototype.html functions vTests and vLogs (lines about
    680 to 741) and their handlers; ai/webui/src/server.py,
    plugins.py, events.py, security.py; ai/webui/src/plugins/README.md and
    the three existing plugins; ai/webui/src/services/ (items.py, status.py,
    writer.py); ai/webui/src/services/approvals.py run_approve (the
    interpreter rule); ai/core/src/engine_control.py engine_state;
    ai/core/src/paths.py; ai/webui/src/chat/runner.py (how a screen opens a
    work item session and sends a message, as the items plugin does);
    ai/webui/static/app.js and app.css; ai/engine/src/gates.py
    run_command_gate (the {python} and {targets} substitution);
    the existing tests in tests/webui for route and static test styles.
  knowledge_references:
    - "dev/change/change-c33c9452-webui-tests-logs.md (rational.requirements FR-01 to FR-07 are normative)"
    - "dev/issue/issue-c33c9452-webui-tests-logs.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work through the steps on your own; commit at least once per step; fix your own test failures; record each judgement call as a deviation in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to design-7d400678, requirements-7d400678, governance, templates, checkers, ai/config.yaml, dev/task.md or README.md."
    - "Shared touch points with the parallel batch A (design §14.2): plugin.yaml of other plugins unchanged; app.css additions only, in sections headed '/* tests */' and '/* logs */'; app.js unchanged; status.py, server.py, ai/core/, ai/engine/ and ai/webui/src/chat/ unchanged; manifest.yaml unchanged; plugins/README.md §4.0: add the tests and logs rows only."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; actions through the plugin API; confirmation with window.confirm where an action cannot be undone."
    - "Security: every new route under the existing middleware; commands only from ai/config.yaml or the built-in target, split with shlex.split after substitution and run without a shell; targets from the browser are relative paths inside the project that exist, contain no '..' segment and do not start with '-'; log paths from the browser must be in the current file list."
    - "Docstrings and comments name change-c33c9452 and the FR id; each new file's module docstring names change-c33c9452."
    - "Low findings, observations and usability points you notice outside this scope: list them in report §6.0, one line each; do not fix them (dev/README.md §7.1 rule 4)."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: >
    FR-01 to FR-07 as written in change-c33c9452, with the precisions below.
    Where this prompt is more specific, it governs. Steps, in this order, at
    least one commit each: (1) FR-01, FR-02 test targets and runner; (2)
    FR-03 Tests screen; (3) FR-04, FR-05 log service and Logs screen; (4)
    FR-06 security tests, FR-07 README rows; then mutations, smoke and report.
  requirements:
    functional:
      - "FR-01 services/tests.py targets(project_root) -> {targets: [...], errors: [...], builtin: bool}. A target entry: name (non-empty, unique), location (optional text, shown only), prepare, run, collect (strings; prepare and collect may be empty; run required), levels (non-empty list of strings), timeout_seconds (optional positive integer, default 3600). An entry failing these rules is listed in errors as '<name or index>: <field>: <reason>' and not offered. Absent or empty webui.test_targets: the built-in target {name: local, prepare: '', run: '{python} -m pytest -q {targets}', collect: '', levels: [targeted, integration, full suite]} and builtin true. A configured list replaces the built-in target."
      - "FR-02 run(project_root, uuid, target, level, targets) -> run record; refused (TestRunError with message, route 409) when a test run is active, when engine_control.engine_state(state_dir) is running, when the target or level is unknown, or when a target path is invalid. {python}: webui.python from ai/config.yaml, else the GUI's interpreter (the rule of approvals.run_approve). {targets}: the targets list, each shlex.quote'd and joined by spaces before shlex.split of the whole command. Each command is run with asyncio.create_subprocess_exec in the project root, start_new_session=True, stdout and stderr merged; lines are published as tests.output {run, lines} at most every 0.2 s; the timeout applies per command. Order prepare, run, collect; an empty command is skipped; prepare failing ends the run with status error; run failing gives fail but collect still runs; collect failing after a pass gives error. cancel() sends SIGTERM to the process group, SIGKILL after 5 s; status cancelled. The record <state_dir>/tests/<run-id>.json (run-id 't-' plus 8 hex, written atomically): id, uuid, target, level, targets, commands (argument lists), started, ended, status (pass, fail, error, cancelled), exit codes, counts {passed, failed, errors, skipped} from the last pytest summary line when present, and the last 2000 output lines. runs(project_root, uuid=None) newest first. A record left with no ended (GUI stopped during a run) is shown with status 'interrupted'. engine reset does not remove the tests folder (reset_state removes listed files only); test V7 checks this with the reset function."
      - "FR-02 targets per level, prefilled in the screen and editable: targeted -> the paths under tests/ listed in the deliverable files of the work item's active prompt document (read through the documents service), else empty; integration -> tests/integration when that folder exists, else empty; full suite -> empty; any other level (device levels) -> empty. After a pass the next level of the target's list is suggested."
      - "FR-03 plugin tests (id tests, label Tests, order 60). Routes: GET /?uuid= -> {targets, errors, builtin, items (open work items for the picker), steps, runs, active}; GET /runs/{id}; POST /run {uuid, target, level, targets}; POST /cancel. Steps for the item: test plan = an active document of kind test (T04) exists; test code = the targeted paths exist; run = a run exists (latest status); result = an active document of kind result (T05) exists; outcome = latest run passed and result exists. Screen after vTests: item picker; the five steps with state chips; 'Write test plan with planner' opens the item's session and sends 'Propose the test plan (T04) for this work item with propose_document.'; target and level pickers with the substituted argument lists shown read-only; targets field; Run (disabled with the reason while the engine runs or a test run is active) and Cancel; output panel following tests.output; after a pass a 'Next level: <level>' hint; after a finished run 'Propose result document (T05)' sends 'Propose the test result document (T05) for this run with propose_document.' with the run summary and the last 200 output lines; after a failure 'Create issue with planner' opens a new session (the existing new-session route) and sends 'Raise an issue for these test failures.' with the summary and the last 200 lines, and 'Ask planner about the failures' sends 'Explain these test failures.' to the item's session; the item's runs table. Prototype-only controls (Simulated outcome) are not built."
      - "FR-04 services/logs.py files(project_root) -> [{path (project-relative), size, mtime, source (engine or pattern)}] sorted by mtime newest first: engine_*.LOG in the state folder and in loop.log_archive_dir (when set), and the files matched by webui.log_patterns (glob relative to the project root, recursive '**' allowed). A pattern is used only when its fixed part lies below ai/ or below one of webui.readable_paths (relative paths inside the project, outside ai/); otherwise it is listed in errors. Matched files are readable even when git-ignored (the pattern lists them). Symlinks leading outside the project are skipped. read(project_root, path, offset=0, max_bytes=262144) -> {text, offset (new end), size, truncated}: path must be in files(); text decoded as UTF-8 with replacement; a file that shrank since the offset restarts at 0 with reset true."
      - "FR-05 plugin logs (id logs, label Logs, order 80). Routes: GET / -> {files, errors}; GET /read?path=&offset=; POST /collect {target} (the target's collect command through the tests service runner, refused while an engine or test run is active; returns the files of files() whose mtime changed during collect). Screen after vLogs: file list; file view with a text filter (case-insensitive substring, shows matching lines); Follow (polls /read every second with the last offset while enabled); Collect with a target picker and the list of collected files; 'Ask planner about these lines' with a session picker (Project, or an open work item) sends 'Explain these log lines.' with the file name and the filtered lines (at most 200; say when cut)."
      - "FR-06 tests for the security rules: all POST routes without token, without cookie, with a foreign Origin are refused; GET /read with a path not in the list, '../x', an absolute path and a symlink to outside gives 404; a targets entry '../x', '/etc', '-k' or a missing path gives 400 with field targets."
      - "FR-07 plugins/README.md §4.0: rows for tests and logs with their routes and purpose; Version History row."
    technical:
      language: "Python; JavaScript (ES modules); CSS; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "Two services and two plugins. The tests service runs configured commands as argument lists in the GUI process's event loop and publishes output events; the log service lists and reads files by an allow-list."
  components:
    - name: "tests service"
      type: "Python module (ai/webui/src/services/tests.py)"
      purpose: "Test targets, test runs and run records (FR-01, FR-02)"
      interface:
        inputs: [{ name: "uuid, target, level, targets", type: "str, str, str, list[str]", description: "one test run" }]
        outputs: { type: "dict", description: "the run record" }
        raises: ["TestRunError (refusal with message and field)"]
      logic: ["validate; substitute; shlex.split; run prepare, run, collect; publish output; write the record"]
    - name: "logs service"
      type: "Python module (ai/webui/src/services/logs.py)"
      purpose: "Allowed log files and incremental reads (FR-04)"
      interface:
        inputs: [{ name: "path, offset", type: "str, int", description: "a listed file and a byte offset" }]
        outputs: { type: "dict", description: "text, new offset, size" }
        raises: ["KeyError (not listed)"]
      logic: ["engine logs plus configured patterns under allowed roots; read from offset"]
    - name: "tests and logs plugins"
      type: "Plugins (ai/webui/src/plugins/tests/, ai/webui/src/plugins/logs/)"
      purpose: "Tests and Logs screens (FR-03, FR-05)"
      interface:
        inputs: [{ name: "routes", type: "HTTP", description: "under /api/tests/ and /api/logs/" }]
        outputs: { type: "JSON and tests.output events", description: "screen data" }
      logic: ["render after vTests and vLogs; actions through the plugin API"]
  dependencies:
    internal: ["ai/core/src/engine_control.py (read-only)", "ai/core/src/paths.py", "ai/webui/src/services"]
    external: []

testing:
  unit_tests:
    - { scenario: "V1 (FR-01): no webui.test_targets; an empty list; a valid list; an entry without run and one with levels []", expected: "built-in target; built-in target; the configured targets only; two errors naming the fields" }
    - { scenario: "V2 (FR-02): a run with stub prepare, run and collect scripts that print lines and exit 0", expected: "status pass; output lines in order; record written with exit codes and argument lists" }
    - { scenario: "V3 (FR-02): run exits 1; prepare exits 1; collect exits 1 after a pass", expected: "fail with collect still run; error without run; error" }
    - { scenario: "V4 (FR-02): pytest summary parsing on '3 passed, 1 failed, 2 skipped in 0.5s' and '1 error'", expected: "counts as given" }
    - { scenario: "V5 (FR-02): refusals: a second run while one is active; engine_state running (stubbed); unknown target; unknown level", expected: "TestRunError messages; nothing started" }
    - { scenario: "V6 (FR-02): cancel a run whose command sleeps; and a command exceeding timeout_seconds 1", expected: "status cancelled, process group gone; status error with 'timeout'" }
    - { scenario: "V7 (FR-02): engine reset (orchestrator reset_state) on a state folder with a tests/ record", expected: "the record remains" }
    - { scenario: "V8 (FR-02): {targets} substitution with a path containing a space; {python}", expected: "one argument per target; the configured interpreter, else the GUI's" }
    - { scenario: "V9 (FR-02): a record without ended", expected: "listed with status interrupted" }
    - { scenario: "V10 (FR-03): routes through server.create_app: GET /api/tests/?uuid=, POST /run, GET /runs/{id}, POST /cancel; tests.output events published", expected: "bodies as specified; events in order" }
    - { scenario: "V11 (FR-03): steps for an item with and without T04, T05 and runs; prefilled targets per level", expected: "step states and targets as specified" }
    - { scenario: "V12 (FR-04): files() with engine logs in the state and archive folders, a pattern under readable_paths, a pattern outside readable_paths and outside ai/, a git-ignored matched file, a symlink to outside", expected: "engine and pattern files listed; the outside pattern in errors; the ignored file listed; the symlink skipped" }
    - { scenario: "V13 (FR-04): read from offset 0, from the returned offset after an append, after truncation", expected: "whole text; only the appended text; restart with reset true" }
    - { scenario: "V14 (FR-05): POST /collect with a stub collect writing a log file; refused while a test run is active", expected: "the written file listed; 409" }
    - { scenario: "V15 (FR-06): the security cases of FR-06", expected: "refused as specified; no command run; no file read" }
    - { scenario: "V16 (FR-03, FR-05): static checks of the tests and logs screens", expected: "no innerHTML or inline style; Run disabled while the engine runs; no 'Simulated outcome'; Follow uses /read with offset" }
  edge_cases:
    - "No open work item: the Tests screen says so and offers the full-suite run without an item (uuid null; the record has uuid null)."
    - "A log file deleted while followed: the view says the file is gone and stops following."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; V1 to V16 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (M1) built-in target not used when the key is absent: V1 fails. (M2) collect skipped after a failing run: V3 fails. (M3) the engine-running refusal removed: V5 fails. (M4) cancel kills only the child, not the group: V6 fails. (M5) targets joined without quoting: V8 fails. (M6) the readable_paths rule removed: V12 fails. (M7) symlinks followed: V12 fails. (M8) read ignores the offset: V13 fails. (M9) /read accepts a path not in the list: V15 fails. (M10) a targets entry starting with '-' accepted: V15 fails. Record results."
    - "Smoke (headless Chromium, as audit-b5ecda1f §5.3, a temporary project with one work item, a small passing and a failing test file, stub providers): (S1) Tests screen with the built-in target: pick the item, level full suite, Run: output streams, status pass, next level hint; (S2) a failing targeted run: fail, 'Create issue with planner' and 'Ask planner about the failures' shown; (S3) the run list shows both runs; (S4) Logs screen lists an engine log and a pattern file; filter narrows the lines; (S5) Follow shows lines appended to the file; (S6) Ask planner about these lines sends the filtered lines to the project session. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-c33c9452-webui-tests-logs.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) for code, test(webui) for tests, docs(webui) for the README rows, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/services/tests.py", content: "new (FR-01, FR-02)" }
    - { path: "ai/webui/src/services/logs.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/plugins/tests/plugin.yaml, screen.js, routes.py", content: "new (FR-03)" }
    - { path: "ai/webui/src/plugins/logs/plugin.yaml, screen.js, routes.py", content: "new (FR-05)" }
    - { path: "ai/webui/src/plugins/README.md", content: "modified (FR-07 rows only)" }
    - { path: "ai/webui/static/app.css", content: "modified (sections /* tests */ and /* logs */ only)" }
    - { path: "tests/webui/test_webui_tests_service.py, tests/webui/test_webui_tests_screen.py, tests/webui/test_webui_logs.py", content: "new (V1 to V16)" }
    - path: "dev/reports/report-c33c9452-webui-tests-logs.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, V1 to V16, M1 to M10, smoke S1 to S6); 4.0 Governance checks;
        5.0 Deviations and judgement calls; 6.0 Observations (lows and
        usability points for the hardening batch); 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-07 met; V1 to V16 pass; M1 to M10 each fail their tests; smoke S1 to S6 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "RC1 batch C1, wave 1, in parallel with change-4ada53af. The planner reviews the branch; the operator merges per CLAUDE.md §4.0 (the second merge of the wave with --no-ff); one verification audit follows (P02.10.1); the live check is the combined RC1 live check after hardening (dev/README.md §7.1)."
```

Copyright (c) 2026 William Watson. MIT License.
