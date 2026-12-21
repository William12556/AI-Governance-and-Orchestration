Created: 2026 December 20

```yaml
prompt_info:
  id: "prompt-9d647a8e"
  task_type: "code_generation"
  source_ref: "change-9d647a8e"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-20"
  iteration: 1
  coupled_docs:
    change_ref: "change-9d647a8e"
    change_iteration: 1

context:
  purpose: >
    RC1 batch C2 of the web GUI: help and tips, the two guides, Overwatch
    removal and prototype parity of the existing screens
    (design-7d400678 v1.26 §14.1).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. A second
    session implements change-af917615 (Task register, Audits) in parallel;
    follow the shared touch-point rules below. Read first: dev/README.md
    §7.1; requirements-7d400678 v1.1 FR-06-04, FR-08, FR-14-03, FR-15-08,
    FR-17, DEP-08 to DEP-11; design-7d400678 v1.26 §7.12, §7.13, §10.3,
    §11.0, §14.1, §14.2; dev/mockups/webui-prototype.html vDashboard (about
    line 507), vItems (557), vDocuments (632), vHelp (742) and their
    handlers, and the tip attributes used in the mockup; dev/task.md row R-08
    (operator request for the GUI guide); ai/webui/static/app.js (plugin api,
    openPlannerSession), chat.js (openSession, openItem); ai/webui/src/chat/
    tools.py (guide_files, read_guide); ai/webui/src/overwatch.py and every
    reference to it; bin/propagate.sh (retired-file handling, the
    dashboard-alerts.md exclusions at lines about 185 and 196);
    ai/governance/software-engineering/governance.md (Overwatch mentions near
    lines 628 and 635; version 12.18); ai/core/src/manifest.py; the
    plugins dashboard, items, docs, engine (screen.js), tests and logs;
    services/items.py, status.py; the tests run records of change-c33c9452
    (services/tests.py); docs/ guides for the existing style.
  knowledge_references:
    - "dev/change/change-9d647a8e-webui-help-guides-overwatch-parity.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-9d647a8e-webui-help-guides-overwatch-parity.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work through the steps on your own; commit at least once per step; fix your own test failures; record each judgement call as a deviation in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Checkpoints: do the steps in the order of specification.description. If you run short of context or time, finish and commit the current step, write the report with the steps done and the steps left in §5.0, push, and stop."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to design-7d400678, requirements-7d400678, templates, checkers or dev/task.md. governance.md only for the FR-05 edits and its version (12.18 -> 12.19 with a version-history row)."
    - "Shared touch points with the parallel batch B1 (design §14.2): manifest.yaml: add help only; engine_control.py: comments only (Overwatch mentions), no code change; chat/: tools.py guide_files and read_guide only, no new proposal kind; app.js and chat.js: C2 only; plugins/items/: C2 only; app.css: additions in sections '/* help */' and '/* tips */' plus changes inside the existing dashboard, items, docs and engine sections; status.py: changes for FR-07 in new functions; services/items.py: FR-07 additions in new functions, no change to next-action logic; plugins/README.md §4.0: add the help row only."
    - "Existing tests: no existing assertion changes, except (a) deleting tests/webui/test_overwatch.py and the Overwatch-specific cases in the other listed test files, each named in report §5.0; (b) extending the expected screen list of test_t10_routes and exact tool lists by the help screen; any other conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; tips use the title attribute or one shared tip element, both filled with textContent."
    - "Security: every new route under the existing middleware; guide names validated against the discovered list; no file outside the guide folders is served by the help routes."
    - "Docstrings and comments name change-9d647a8e and the FR id."
    - "Low findings, observations and usability points outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): session branch from origin/main; record the starting commit; commit and push; do not merge, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: >
    FR-01 to FR-09 as written in change-9d647a8e, with the precisions below.
    Where this prompt is more specific, it governs. Steps, in this order, at
    least one commit each: (1) FR-05 Overwatch removal and governance 12.19;
    (2) FR-01 manifest help and catalogue; (3) FR-02, FR-03 tips, help
    buttons and Help screen; (4) FR-04 guides; (5) FR-08, FR-09 openSession
    and gate columns; (6) FR-06, FR-07 parity, details and review line; then
    mutations, smoke and report.
  requirements:
    functional:
      - "FR-01 manifest.yaml gains help: {stages: {<stage>: text}, statuses: {<status>: text}, documents: {<kind>: text}} per design §10.3, keys matching the manifest's own stages, statuses and document kinds, one or two sentences each. manifest.py validates: help optional; each section a mapping of known keys to non-empty strings; an unknown key is an error naming it. ai/webui/src/help-catalogue.yaml holds the GUI's own texts: one entry per screen (title, one-line purpose, guide anchor) and per control id used for tips (text). services/help.py loads both; GET /api/help returns {manifest: ..., gui: ..., guides: [names]}; GET /api/help/guide?name= returns the guide's Markdown text for a name from the discovered list (404 otherwise)."
      - "FR-02 tips: elements carry data-tip=<catalogue id>; app.js fills each element's title from the catalogue on render (status chips and stage names use the manifest help). A switch 'Show tips' in the Help screen (and the shell's header menu if one exists) stores 'tips' in localStorage (wrapped in try/catch; default on); off removes the titles. Each screen header gets a help button (?) that opens the Help screen at the screen's guide anchor. Register the tip ids for every control of every existing screen and the new help screen; screens of B1 and B2 add their own entries later (record this in the report)."
      - "FR-03 plugin help (id help, label Help, order 110): screen after vHelp: guide list (the discovered guides: governance model doc/, ai/engine/doc/, ai/webui/doc/), the selected guide rendered as text with headings (a minimal Markdown-to-DOM renderer for headings, paragraphs, lists, code blocks and links, built with createElement and textContent; links to other guides open them in the screen; external links open in a new tab with rel=noopener), a text search across all guides listing matching headings, the tips switch, and 'Ask the planner' (opens the project session through api.openSession with the question). tools.py guide_files also finds ai/webui/doc/*.md; the read_guide tool description says to answer help questions from the guides."
      - "FR-04 guides (README.md layout of the project instructions: H1, Created line, flat TOC, numbered sections, Return to Table of Contents links, References only if external sources are used, Version History, copyright). ai/webui/doc/guide-webui.md: 1.0 Overview; 2.0 Starting and stopping the GUI; 3.0 Layout (navigation, chat region, help); one section per screen in navigation order (Dashboard, Work items, Documents, Task register, Engine, Tests, Audits, Logs, Git, Settings, Help) describing its controls and actions, with Task register, Audits and Settings described from design §7 as they will be after B1 and B2 (state this in each such section); then Sessions (project, item, new; lifecycle; proposals and Accept), Example requests (at least eight, from raising an issue to accepting a change), Troubleshooting. ai/governance/software-engineering/doc/guide-testing.md: test types of governance (unit, integration, smoke, on-target, hardware-in-the-loop), progressive validation, test targets and the Tests screen, recording results (T-docs), with references to governance sections by number. Neutral factual language; no fitness claims."
      - "FR-05 Overwatch: delete ai/webui/src/overwatch.py and tests/webui/test_overwatch.py; remove its imports, start-up and routes from the GUI; remove dashboard-alerts.md from the declared project files and from bin/propagate.sh's exclusion and local-file lists (propagation then treats a downstream dashboard-alerts.md as a local file, unchanged), keep propagate.sh's retired-file handling so a downstream ai/webui/src/overwatch.py is moved as 'retired framework file'; edit the mentions in CLAUDE.md, README.md, docs/guide-orchestration.md, docs/guide-getting-started.md, docs/guide-install.md, docs/claude/primer.md, ai/governance/software-engineering/governance.md, the governance model primer.md, ai/engine/doc/guide-engine-operations.md, bin/release.sh, bin/migrate-layout.sh, and the comments in ai/core/src/engine_control.py: remove the text or state that the Dashboard and Engine screens show the state Overwatch reported. Each edited document gets a version-history row. governance.md version 12.19. Remove the Overwatch cases from tests/webui/test_webui_services.py, tests/engine/test_coverage_gaps.py, test_runtime_hygiene.py, test_tracking_state_hygiene.py, test_bin_scripts.py, test_engine_mcp.py, tests/core/test_paths.py, test_engine_control.py; add H1. After the step, rg -i overwatch outside dev/ and the retired-file mapping in propagate.sh returns no hits (record the command and output)."
      - "FR-06 parity: compare each of vDashboard, vItems and vDocuments with the current screen element by element; implement every element whose data the existing services provide (labels, columns, chips, filters, empty states, layout classes); for an element whose data does not exist, leave it out and list it in report §5.0 with the reason. Work item details (items plugin) gain the FR-06-04 entries of FR-07."
      - "FR-07 details and review line: items.py gains item_activity(project_root, uuid) -> {runs: engine runs of the item from engine_control.runs (id, date, result), audits: reports under ai/workspace/audit/ and closed/ whose file name carries the uuid (path, status), tests: run records of services/tests.py for the item (id, date, passed, failed)}; GET /api/items/activity?uuid=; the details panel lists the three groups with links (engine run opens the Engine screen at the run, audit opens the file in Documents until B1's Audits screen exists, test run opens the Tests screen at the run). The acceptance review card (status.py review entry and the docs or dashboard card that renders it) states the latest test run of the item: 'Tests: <passed> passed, <failed> failed (<date>)' or 'Tests: none recorded'."
      - "FR-08 app.js api.openSession(id, focus) with id 'project', 'new' or a work item uuid, delegating to chat.js (openSession for project, the new-session path for new, openItem for a uuid); focus {send: text} sends the text as the operator message. Tests and Logs screens replace their own session-opening code with it (behaviour unchanged)."
      - "FR-09 Engine screen gate columns: the loop stage's gates from GET /api/engine (add manifest gate names to the response if missing) in manifest order, then any other gate name parsed from the log; plugins/README.md §4.0 row for help."
    technical:
      language: "Python; JavaScript (ES modules); CSS; YAML; Markdown; Bash"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/, ai/core/src/, ai/webui/static/, bin/ and docs/"]

design:
  architecture: "One plugin and one service for help; one catalogue file; one manifest block; two guides; Overwatch removed; edits to existing screens and the shell."
  components:
    - name: "help service and catalogue"
      type: "Python module and YAML (ai/webui/src/services/help.py, ai/webui/src/help-catalogue.yaml)"
      purpose: "Manifest and GUI help texts and guide access (FR-01)"
      interface:
        inputs: [{ name: "name", type: "str", description: "a guide file name" }]
        outputs: { type: "dict | str", description: "help texts; guide Markdown" }
        raises: ["HelpError (status code)"]
      logic: ["load manifest help and catalogue; discover guides; validate names"]
    - name: "help plugin and tips"
      type: "Plugin (ai/webui/src/plugins/help/) and shell code (app.js)"
      purpose: "Help screen, tips, help buttons (FR-02, FR-03)"
      interface:
        inputs: [{ name: "routes", type: "HTTP", description: "under /api/help/" }]
        outputs: { type: "DOM", description: "guide view, search, tips" }
      logic: ["minimal Markdown renderer with createElement; data-tip lookup"]
    - name: "item activity"
      type: "Python function (services/items.py item_activity)"
      purpose: "Engine runs, audit reports and test runs of an item (FR-07)"
      interface:
        inputs: [{ name: "uuid", type: "str", description: "8-hex work item id" }]
        outputs: { type: "dict", description: "runs, audits, tests" }
      logic: ["engine_control.runs filtered by item; audit file names; tests run records"]
  dependencies:
    internal: ["ai/core/src/manifest.py", "ai/core/src/engine_control.py (read only)", "ai/webui/src/services", "ai/webui/src/chat/tools.py"]
    external: []

testing:
  unit_tests:
    - { scenario: "H1 (FR-05): no Overwatch module, route or start-up; propagate.sh moves a downstream ai/webui/src/overwatch.py identical to framework history as retired and leaves a downstream dashboard-alerts.md untouched", expected: "import fails; route 404; retired move recorded; local file kept" }
    - { scenario: "H2 (FR-05): governance.md version 12.19 with a version-history row; no 'overwatch' (case-insensitive) in the files of FR-05", expected: "pass" }
    - { scenario: "H3 (FR-01): manifest with help; with an unknown stage key; with an empty text; without help", expected: "valid; error naming the key; error; valid" }
    - { scenario: "H4 (FR-01): GET /api/help; GET /api/help/guide with a known name, an unknown name and '../x'", expected: "texts and guide list; Markdown; 404; 404" }
    - { scenario: "H5 (FR-01): every data-tip id used in the screens' JavaScript exists in the catalogue; every catalogue screen entry has a guide anchor present in guide-webui.md", expected: "pass (static check)" }
    - { scenario: "H6 (FR-03): guide_files finds ai/webui/doc/guide-webui.md and the governance guide-testing.md; read_guide returns them", expected: "pass" }
    - { scenario: "H7 (FR-04): both guides pass the project document checks: H1, Created line, TOC of H2 sections with GFM slugs that resolve, numbered sections, Version History, copyright last", expected: "pass" }
    - { scenario: "H8 (FR-04): guide-webui.md has one section per navigation screen and at least eight example requests", expected: "pass" }
    - { scenario: "H9 (FR-07): item_activity with two runs of the item and one of another, an open and a closed audit report, one test run record", expected: "only the item's runs; both reports with status; the test run" }
    - { scenario: "H10 (FR-07): review entry with and without a test run", expected: "'Tests: n passed, m failed (date)'; 'Tests: none recorded'" }
    - { scenario: "H11 (FR-08): static check: Tests and Logs screens call api.openSession and no longer open sessions themselves; app.js exposes openSession", expected: "pass" }
    - { scenario: "H12 (FR-09): gate column order with manifest gates [lint, test, review] and a log with an extra gate", expected: "lint, test, review, extra" }
    - { scenario: "H13 (FR-03): routes through server.create_app without token, cookie or with a foreign Origin", expected: "refused" }
    - { scenario: "H14 (FR-02, FR-03): static checks of help screen and changed screens", expected: "no innerHTML, inline style or inline script; Markdown renderer uses createElement and textContent only" }
  edge_cases:
    - "A guide with a heading link to another guide: opens that guide at the anchor."
    - "localStorage throws: tips default on, no error shown."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no new failures beyond the removed Overwatch tests (each listed); H1 to H14 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (M1) overwatch.py restored: H1 fails. (M2) manifest unknown help key accepted: H3 fails. (M3) guide name not validated: H4 fails. (M4) a tip id removed from the catalogue: H5 fails. (M5) ai/webui/doc/ not searched: H6 fails. (M6) item_activity not filtered by uuid: H9 fails. (M7) review line omitted: H10 fails. (M8) gate columns from log only: H12 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (S1) Help screen lists both new guides, opens guide-webui.md, follows a TOC link; (S2) search 'Accept' lists matching headings; (S3) hover a Dashboard control shows its tip; switch tips off and the title is gone after reload; (S4) a screen's help button opens the matching guide section; (S5) Ask the planner opens the project session with the question; (S6) work item details show runs, audits and test runs of a seeded item, and its review card shows the test line. Record results and screenshots' descriptions in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-9d647a8e-webui-help-guides-overwatch-parity.md dev/prompt/closed/ when all steps are done; leave the issue and change documents active"
    - "Commits: feat(webui), refactor(webui) for the removal, docs(...), test(...) per step"
  files:
    - { path: "ai/governance/software-engineering/manifest.yaml", content: "modified (FR-01, help only)" }
    - { path: "ai/core/src/manifest.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-05, comments only)" }
    - { path: "ai/webui/src/services/help.py, ai/webui/src/help-catalogue.yaml", content: "new (FR-01)" }
    - { path: "ai/webui/src/services/items.py, status.py", content: "modified (FR-07, new functions)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-03, guide_files and read_guide only)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-05 removal only, if Overwatch is wired there)" }
    - { path: "ai/webui/src/overwatch.py", content: "deleted (FR-05)" }
    - { path: "ai/webui/src/plugins/help/plugin.yaml, screen.js, routes.py", content: "new (FR-03)" }
    - { path: "ai/webui/src/plugins/dashboard/, items/, docs/ (screen.js, routes.py)", content: "modified (FR-06, FR-07)" }
    - { path: "ai/webui/src/plugins/engine/screen.js, routes.py", content: "modified (FR-09 gate columns only)" }
    - { path: "ai/webui/src/plugins/tests/screen.js, logs/screen.js", content: "modified (FR-08 only)" }
    - { path: "ai/webui/src/plugins/README.md", content: "modified (help row only)" }
    - { path: "ai/webui/static/app.js, chat.js, app.css", content: "modified (FR-02, FR-06, FR-08)" }
    - { path: "ai/webui/doc/guide-webui.md", content: "new (FR-04, DEP-08)" }
    - { path: "ai/governance/software-engineering/doc/guide-testing.md", content: "new (FR-04, DEP-09)" }
    - { path: "CLAUDE.md, README.md, docs/guide-orchestration.md, docs/guide-getting-started.md, docs/guide-install.md, docs/claude/primer.md, ai/governance/software-engineering/governance.md, ai/governance/software-engineering/primer.md, ai/engine/doc/guide-engine-operations.md", content: "modified (FR-05 mentions and version rows)" }
    - { path: "bin/propagate.sh, bin/release.sh, bin/migrate-layout.sh", content: "modified (FR-05)" }
    - { path: "tests/webui/test_overwatch.py", content: "deleted (FR-05)" }
    - { path: "tests listed in FR-05", content: "Overwatch cases removed" }
    - { path: "tests/webui/test_webui_help.py, tests/webui/test_webui_parity.py, tests/engine/test_overwatch_removed.py", content: "new (H1 to H14)" }
    - { path: "existing tests with exact screen or tool lists", content: "list extended only" }
    - path: "dev/reports/report-9d647a8e-webui-help-guides-overwatch-parity.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final, removed tests listed,
        H1 to H14, M1 to M8, smoke S1 to S6); 4.0 Governance checks (including
        the rg overwatch output); 5.0 Deviations and judgement calls (parity
        elements left out with reasons; steps left, if stopped at a
        checkpoint); 6.0 Observations; 7.0 Session branch, starting commit
        and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-09 met; H1 to H14 pass; M1 to M8 each fail their tests; smoke S1 to S6 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "RC1 batch C2, wave 2, in parallel with change-af917615. The planner reviews the branch; the operator merges; one verification audit follows; the live check is the combined RC1 live check after hardening."
```

Copyright (c) 2026 William Watson. MIT License.
