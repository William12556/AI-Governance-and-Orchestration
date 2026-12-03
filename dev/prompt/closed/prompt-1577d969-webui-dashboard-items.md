Created: 2026 December 3

```yaml
prompt_info:
  id: "prompt-1577d969"
  task_type: "code_generation"
  source_ref: "change-1577d969"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-03"
  iteration: 1
  coupled_docs:
    change_ref: "change-1577d969"
    change_iteration: 1

context:
  purpose: >
    Web GUI work item 1c: the read-only Dashboard and Work items screens,
    with the shared engine-status and document code they need, and the
    open items of work item 1b. Everything is computed from project files
    without a model call (NFR-06). Remediates issue-1577d969.
  integration: >
    Read first: dev/design/design-7d400678-web-gui.md v1.3 §5.2, §7.1,
    §11.0, §13.0, §14.0; dev/requirements/requirements-7d400678-web-gui.md
    FR-01-08, FR-06, FR-08, NFR-06, NFR-07, NFR-09; the Dashboard and Work
    items screens of dev/mockups/webui-prototype.html for appearance (only
    the parts this prompt names).
    Existing code at main 4559a4c. ai/core/src/stages.py: scan(project_root,
    manifest) -> Report(work_items: dict[uuid, WorkItem], warnings);
    WorkItem(uuid, path, documents: list[Document(stage, path, status,
    closed)], approvals, current_stage (None: every stage complete),
    missing: list[str], anomalies); _missing_for produces entries of three
    kinds: '<stage>: document ...', '<stage>: operator approval (...)',
    '<stage>: engine loop run'. ai/core/src/manifest.py: Manifest.stages
    (Stage id, owner planner|loop|human, approval, evidence), .paths (name
    -> stages), stage(id), loop_stage(). ai/core/src/paths.py:
    state_dir(project_root). ai/webui/src/overwatch.py (not changed):
    _pid_alive (:388-406), Engine state rules in _read_engine_state
    (:539-646; run.json, precedence running, blocked, ship, ended,
    unknown, idle; stale-marker rule of change-86c958dd), _read_budget
    (:648-694; context-budget.md). ai/engine/mcp/server.py: _STATE_REL
    (:41, unused), _STATE_FILES, engine_status (:~255-285: state_files,
    shipped (.complete regular file, not a symlink), blocked (BLOCKED.md
    exists)); its own _pid_alive with process handles stays.
    ai/webui/src/: server.py create_app builds EventHub areas once
    (:163-169, 'engine' from paths.state_dir at start); plugins.py
    load_plugin (:112-) and ID_PATTERN; events.py EventHub (areas, poll,
    publish); plugins/README.md; static/app.js select(id) (:93-123) and
    the render(api) contract (element, get, post, on).
    Engine run record: the orchestrator writes <state>/run.json (pid,
    started, ended, rc, task_file); engine-mcp writes mcp-run.json (not
    used by the GUI).
  knowledge_references:
    - "dev/change/change-1577d969-webui-dashboard-items.md (scope A to E)"
    - "dev/issue/issue-1577d969-webui-dashboard-items.md"
    - "dev/design/design-7d400678-web-gui.md v1.3"
    - "dev/requirements/requirements-7d400678-web-gui.md v1.0"
    - "dev/audit/closed/audit-12dc7ae4-verification-2026-12-03.md F-01, F-02"
    - "dev/reports/closed/report-12dc7ae4-webui-server-shell.md §6.0"
    - "ai/core/README.md; ai/webui/src/plugins/README.md; CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: create and change only those in deliverable.files. Do not change Overwatch, the orchestrator, approve.py, the checkers, bin/ scripts, stages.py or manifest.py."
    - "No new dependency. Front end: plain JavaScript ES modules and CSS, no build step, no external library, no inline script or style attribute (CSP of change-12dc7ae4)."
    - "ai/core/ imports no other component; ai/webui/ may import ai/core/src/ and must not import ai/engine/."
    - "Read-only: no endpoint or screen writes a file or runs a command other than git read commands (git status, git log, git rev-list, git rev-parse). No git fetch."
    - "Show only what this prompt computes; no placeholder, empty card or disabled button for later increments (operator decision 2026-12-03)."
    - "engine-mcp output must stay identical: its existing tests pass unchanged."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit governance.md, manifest.yaml, the templates, dev/design/, dev/requirements/, ai/core/README.md or dev/task.md; ai/webui/src/plugins/README.md may be updated for FR-09."
    - "Do not fix anything outside FR-01 to FR-10, even if you notice it. Record such observations in report §6.0 in one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if an FR conflicts with existing code, tests or the design, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Ten requirements, FR-01 to FR-10, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A, engine_control) Create ai/core/src/engine_control.py with: STATE_FILES (engine-mcp's list); present_state_files(state_dir) -> list[str]; shipped(state_dir) -> bool (.complete is a regular file, not a symlink); blocked(state_dir) -> bool (BLOCKED.md exists); pid_alive(pid) -> bool (Overwatch's _pid_alive semantics); engine_state(state_dir) -> dict with status (running, blocked, ship, ended, unknown, idle), iteration, task_ref, task_file, rc, blocked_detail, has_run_record, exactly following Overwatch's _read_engine_state rules (validity of run.json, precedence, stale-marker rule) with pid_alive injectable for tests; read_budget(state_dir) -> dict with present, status (ok, warn, abort, unknown), initial_pct, following Overwatch's _read_budget. engine-mcp engine_status uses present_state_files, shipped and blocked from engine_control (its _pid_alive and mcp-run.json handling stay); _STATE_REL is removed. Comment: change-1577d969."
      - "FR-02 (B, docs) Create ai/core/src/docs.py with first_yaml_block(path) -> dict | None (the first fenced code block whose info string is yaml in a Markdown file parsed with yaml.safe_load; None for no block, unreadable file, parse error of any kind including RecursionError, or a non-mapping top level) and title(path) -> str | None (the first string value of key 'title' found in a top-level mapping value whose key ends in '_info', in file order, else a top-level 'title' string, else None)."
      - "FR-03 (C, work items service) ai/webui/src/services/items.py: items(project_root, manifest) -> list of dicts, one per work item of stages.scan, with: uuid; title (docs.title of the item's earliest-stage document in manifest stage order, else the file-name part after 'prefix-uuid-' without '.md', else ''); path; current_stage; chips (each stage of the item's path in order with state done, current or pending; all done when current_stage is None); next_action {who, what}: current_stage None -> {who: '', what: 'Complete'}; else by the kind of the first missing entry: document -> who is the stage owner's label (planner 'Planner', loop 'Engine', human 'You'), what 'write the <stage> document'; operator approval -> {You, 'approve <stage>'}; engine loop run -> {Engine, 'run the loop'}; no missing entry -> {owner label, '<stage>'}; documents (stage, path, status, closed); anomalies; closed (true when the item has documents and all are in closed/); last_activity (ISO time) and inactive (true when last_activity is more than 7 days old and current_stage is not None). Last activity: one 'git log --format=%x00%ct --name-only -- ai/workspace' pass gives each path its latest commit time; a document with uncommitted changes or untracked (git status --porcelain -- ai/workspace) or outside git counts by its file modification time; the item's value is the latest of its documents. item(project_root, manifest, uuid) returns one item with the same fields, or None. Warnings of the report are returned with the list."
      - "FR-04 (C, status service) ai/webui/src/services/status.py: dashboard(project_root, manifest) -> dict with: engine (engine_control.engine_state of paths.state_dir); budget (engine_control.read_budget); git {repository: bool, changed: number of entries of git status --porcelain, unpushed: number of commits in @{upstream}..HEAD or null without an upstream}; waiting: list of {kind, uuid?, text} for: each item whose next action is You approve (kind approval, 'Approve <stage> of <uuid> <title>'); each item whose next action is Engine run the loop (kind ready, 'Ready to run: <uuid> <title>'); engine status blocked (kind blocked, 'Engine run BLOCKED: <task_ref>'); changed > 0 (kind uncommitted, '<n> uncommitted changes'); unpushed > 0 (kind unpushed, '<n> commits not pushed'); pipeline: one {stage, count} per manifest stage in order counting open items by current_stage, then {stage: 'complete', count} for items with current_stage None that are not closed; notices: budget initial_pct >= 80 ('Engine context budget at <p> %'), each inactive item ('<uuid> <title>: no activity for <d> days'), each anomaly of an item and each report warning (text as reported)."
      - "FR-05 (C, caching) Both services cache their last result per project and recompute only after the event hub published a state event for workspace, engine or config, or when no result exists yet. The hub exposes a generation counter incremented with each such state event; services compare it."
      - "FR-06 (D, routes) Core plugin ai/webui/src/plugins/dashboard/ (plugin.yaml id dashboard, label Dashboard, order 10, screen screen.js, routes routes.py) with GET /api/dashboard/ returning FR-04; core plugin ai/webui/src/plugins/items/ (id items, label Work items, order 20) with GET /api/items/ returning {items, warnings} from FR-03 and GET /api/items/{uuid} returning one item or 404 {error}. Services run in a thread (asyncio.to_thread) so the poller and other requests are not blocked."
      - "FR-07 (D, Dashboard screen; FR-08) Three cards: Engine (status, iteration, task reference, rc when ended); Engine context budget (initial percentage and status, or 'No budget report'); Git (changed files, commits not pushed or 'no upstream', or 'Not a git repository'). Waiting for you: the waiting list; entries with a uuid open the Work items details of that item. Pipeline: one count per stage and complete; selecting a count opens Work items filtered to that stage. Notices: the notices list, styled as information. The screen re-fetches on state events. Nothing else (no Planner card, no Activity, no Summarise button)."
      - "FR-08 (D, Work items screen; FR-06-02 to FR-06-04, FR-01-08) Table columns UUID, title, stage chips, next action ('<who>: <what>'), last activity (relative, highlighted when inactive). Search by UUID or title, stage filter (all, each manifest stage, complete), 'Show closed' (off by default). Sorted by current stage in manifest order (complete last), then last activity, newest first. The table takes the space available in the context panel and scrolls; the details panel below it stays visible. Selecting a row shows the details panel headed 'Details: <uuid> <title>' with the UUID prominent: each stage of the item's path with its evidence document path and status and its state, then the item's documents and anomalies. No action buttons. Re-fetches on state events, keeping search, filter and selection."
      - "FR-09 (D, E, shell and loader) app.js: api gains open(screenId, params), which selects that screen and passes params to its render as api.params (undefined when opened from the sidebar); used for the Dashboard links of FR-07. plugins.py: a plugin.yaml that cannot be read or parsed gives one line naming the folder and plugin.yaml with the first line of the error only (audit-12dc7ae4 F-01; add the case to test_t9_invalid_plugins); ids 'shell' and 'events' are reserved and refused with a message naming the id. events.py and server.py: the 'engine' area is re-resolved with paths.state_dir after each poll that reports 'config', so a changed loop.state_dir is watched without a restart. ai/webui/requirements.txt: aiohttp>=3.10,<4 (audit-12dc7ae4 F-02). plugins/README.md: reserved ids and the core plugins listed."
      - "FR-10 (tests) Add the cases under testing.unit_tests. Docstrings name change-1577d969."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards:
        - "PEP 8; type hints on public functions; docstrings in the style of ai/core/src/"
        - "Comments referencing change-1577d969 at each change site"

design:
  architecture: "Services in ai/webui/src/services/ over ai/core/ (stages, manifest, paths, engine_control, docs); two core plugins with routes and screens; caching by hub generation."
  components:
    - name: "engine_control"
      type: "module"
      purpose: "Read-only engine status shared by engine-mcp and the GUI"
      interface:
        inputs: [{ name: "state_dir", type: "Path", description: "engine state folder" }]
        outputs: { type: "dict | list | bool", description: "engine state, budget, state files, shipped, blocked" }
        raises: []
      logic: ["run.json validity", "precedence running, blocked, ship, ended, unknown, idle", "stale-marker rule", "budget percentages"]
    - name: "items service"
      type: "module"
      purpose: "Work items with title, chips, next action, last activity, closed"
      interface:
        inputs: [{ name: "project_root, manifest", type: "Path, Manifest", description: "project" }]
        outputs: { type: "list[dict]", description: "items and warnings" }
        raises: []
      logic: ["stages.scan", "docs.title", "missing-entry kind", "one git log pass", "file times for uncommitted documents"]
    - name: "status service"
      type: "module"
      purpose: "Dashboard data"
      interface:
        inputs: [{ name: "project_root, manifest", type: "Path, Manifest", description: "project" }]
        outputs: { type: "dict", description: "engine, budget, git, waiting, pipeline, notices" }
        raises: []
      logic: ["engine_control", "git status and rev-list", "rules of FR-04"]
  dependencies:
    internal: ["stages", "manifest", "paths", "engine_control", "docs"]
    external: ["aiohttp", "yaml", "subprocess"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): engine_state on state folders for each case of Overwatch's precedence (live record, BLOCKED.md, .complete, ended record, invalid record, task.md only, empty) and the stale-marker rule (marker older than started), with an injected pid_alive", expected: "status values as Overwatch's rules give; the same inputs given to Overwatch's _read_engine_state yield the same status (comparison test)" }
    - { scenario: "T2 (FR-01): read_budget for no file, a static report, initial 50 % with warn 80 and abort 95, 85 %, 96 %", expected: "unknown, ok with no percentage, ok, warn, abort; initial_pct as written" }
    - { scenario: "T3 (FR-01): engine-mcp engine_status before and after on a fixture with BLOCKED.md, a .complete symlink and state files", expected: "identical JSON; existing engine-mcp tests pass unchanged" }
    - { scenario: "T4 (FR-02): first_yaml_block and title for: issue_info.title; change_info.title after other keys; top-level title; no YAML; unparsable YAML; a list at top level", expected: "dicts and titles as specified; None where specified; no exception" }
    - { scenario: "T5 (FR-03): fixture project (git init, the repository's governance model linked, documents for three items: one at change without approval, one at implement ready to run, one complete with all documents in closed/)", expected: "titles, chips, next actions {Planner write the change document | You approve change}, {Engine run the loop}, {'' Complete}; closed true only for the third" }
    - { scenario: "T6 (FR-03): last activity with a committed document (commit date set with GIT_COMMITTER_DATE 10 days ago), then the same document modified without commit", expected: "first: the commit time and inactive true; then: the file time and inactive false" }
    - { scenario: "T7 (FR-04): dashboard on the fixture with an engine BLOCKED.md, one uncommitted file, no upstream; then with an upstream one commit behind HEAD (a local bare repository as remote)", expected: "waiting holds approval, ready, blocked and uncommitted entries naming the items; unpushed null then 1 with an unpushed entry; pipeline counts per stage and complete exclude the closed item" }
    - { scenario: "T8 (FR-04): notices for budget 85 %, an inactive item, an anomaly and a report warning", expected: "one notice each with the specified text" }
    - { scenario: "T9 (FR-05): two calls without a state event; a state event for workspace; one for chat only", expected: "stages.scan (patched to count) runs once for the first two calls, again after workspace, not again after chat" }
    - { scenario: "T10 (FR-06): GET /api/dashboard/, /api/items/, /api/items/<uuid>, /api/items/ffffffff with cookie and Host via TestServer, using the real plugin folder", expected: "200 JSON with the service results; 404 JSON for the unknown uuid; /api/shell lists dashboard (10) and items (20)" }
    - { scenario: "T11 (FR-09): plugin.yaml with invalid YAML; plugin ids 'shell' and 'events'", expected: "PluginError message of one line naming the folder and plugin.yaml; reserved ids refused naming the id" }
    - { scenario: "T12 (FR-09): poller with loop.state_dir changed in ai/config.yaml, then a file created in the new state folder", expected: "a 'config' event, then an 'engine' event for the new folder" }
    - { scenario: "T13 (FR-07, FR-08, FR-09): static checks of the two screen.js files and app.js: no http:// or https:// URL, no innerHTML assignment of service data (text set with textContent or element creation), screens export render; app.js api has open", expected: "all hold" }
    - { scenario: "T14 (FR-09): ai/webui/requirements.txt", expected: "aiohttp>=3.10,<4" }
    - { scenario: "T15 (ai/core rule): ast check of engine_control.py and docs.py", expected: "no import of ai/engine/ or ai/webui/ modules (the existing core import test covers them)" }
  edge_cases:
    - "Use tmp_path; no network; git with a local identity set in the fixture (git -c user.name -c user.email)."
    - "Large workspaces: measure services on a fixture of 300 documents and record the time in the report; no requirement on the value."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; all new tests pass; both checkers unchanged on dev/."
    - "Browser smoke (headless Chromium, as in change-12dc7ae4, not committed): both screens render on the fixture project; Pipeline count opens filtered Work items; a row opens the details panel; no console message. Record in the report."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) stale-marker rule removed in engine_state: T1 fails; (M2) budget warn compared with > instead of >=: T2 fails; (M3) shipped counts a symlink: T3 fails; (M4) title ignores *_info keys: T4 fails; (M5) next action kind for approval mapped to Planner: T5 fails; (M6) closed true when any document is closed: T5 fails; (M7) uncommitted documents use the commit time: T6 fails; (M8) closed items counted in the complete pipeline entry: T7 fails; (M9) cache ignores the generation: T9 fails; (M10) reserved ids accepted: T11 fails; (M11) engine area not re-resolved: T12 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-1577d969-webui-dashboard-items.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; feat(core) for engine_control and docs, refactor(engine) for engine-mcp, feat(webui) and fix(webui) for the GUI, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/engine_control.py, ai/core/src/docs.py", content: "new (FR-01, FR-02)" }
    - { path: "ai/engine/mcp/server.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/services/__init__.py (empty if needed), items.py, status.py", content: "new (FR-03 to FR-05)" }
    - { path: "ai/webui/src/plugins/dashboard/plugin.yaml, routes.py, screen.js; ai/webui/src/plugins/items/plugin.yaml, routes.py, screen.js", content: "new (FR-06 to FR-08)" }
    - { path: "ai/webui/src/plugins.py, events.py, server.py, plugins/README.md, ai/webui/static/app.js, app.css, ai/webui/requirements.txt", content: "modified (FR-05, FR-07 to FR-09)" }
    - { path: "tests/core/, tests/webui/ (new modules and fixtures; existing test modules only for added cases)", content: "new and modified (FR-10)" }
    - path: "dev/reports/report-1577d969-webui-dashboard-items.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md: unnumbered H1 title followed by the line 'Created: <year>
        <month> <day>'; unnumbered Table of Contents as a bulleted list of
        the H2 sections linked by GitHub heading slugs; numbered sections;
        '---' between sections; a Return to Table of Contents link at the
        end of each section except Version History; Version History table;
        final '---' and the line 'Copyright (c) 2026 William Watson. MIT
        License.'. Sections: 1.0 Summary; 2.0 Files changed (with
        functions); 3.0 Test results (baseline and final counts, new test
        names, mutation results M1 to M11, service timing, browser smoke);
        4.0 Governance checks (both checkers on dev/ before and after); 5.0
        Deviations from this prompt (or 'None'); 6.0 Observations
        (pre-existing defects noticed in passing, one line each, not fixed)
        and open points for the planner, including what the operator should
        check in the browser; 7.0 Session branch, starting commit and commit
        hashes.

success_criteria:
  - "FR-01 to FR-10 implemented as specified; all new tests present and passing"
  - "Mutations M1 to M11 fail their named tests"
  - "Full suite: no failures beyond the recorded baseline; engine-mcp tests pass unchanged"
  - "Both checkers on dev/ unchanged from the baseline"
  - "Browser smoke recorded"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and commit hashes"

notes: "The planner reviews the session branch; the operator checks both screens in GTach before merging fast-forward only. The planner updates ai/core/README.md (engine_control.py, docs.py) after review. A verification audit by an independent session follows (governance P02.10.1). Increment 2 (chat, proposals, Documents, approvals) follows."
```

Copyright (c) 2026 William Watson. MIT License.
