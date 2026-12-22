Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-3a3db5d6"
  task_type: "code_generation"
  source_ref: "change-3a3db5d6"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-3a3db5d6"
    change_iteration: 1

context:
  purpose: >
    Build the approved requirements of the web GUI that no RC1 batch built,
    and show for every functional requirement where the code meets it.
  integration: >
    Base: origin/main with this triple; run git fetch origin and git merge
    --no-edit origin/main first. No other session changes code. Read first:
    CLAUDE.md; dev/README.md §7.0, §7.1; requirements-7d400678 v1.1 §4.0 and
    §8.0; design-7d400678 v1.30 §5.2, §7.1, §7.13, §8.2, §9.1, §11.0; the
    render functions vDashboard, vItems, itemDetail and the registerScreen
    calls of dev/mockups/webui-prototype.html; report-9d647a8e §5.0; the files
    in deliverable.files; their tests.
  knowledge_references:
    - "dev/change/change-3a3db5d6-webui-rc1-completion.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-3a3db5d6-webui-rc1-completion.md"
    - "dev/requirements/requirements-7d400678-web-gui.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design or the requirements."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation. Run the full suite with python3.11 and with the newest Python at hand."
    - "Files: only those in deliverable.files; for a gap closed under FR-09 also other files below ai/webui/ and their tests, each named in report §2.0. No change to ai/core/, ai/engine/, dev/design/, dev/requirements/, dev/task.md, governance.md or the checkers."
    - "Existing tests: an assertion that fixes the exact set, label or markup that a requirement of this prompt extends or replaces may follow it, and is listed in report §5.0 with its old and new form. No assertion is weakened or removed, and none about security, links, keys or locks changes. test_h9_item_activity stays as it is. Any other conflict: leave that point out, record it in report §5.0 and go on."
    - "Front end: no inline style, inline script or innerHTML; text through textContent. Every new control has a tip in help-catalogue.yaml."
    - "No model call in any function of this change (NFR-06). No key, token or real base_url in a test, a log line, an activity text or a summary."
    - "Every screen draws when one of its additional requests fails; the test stubs answer such requests with an error."
    - "Docstrings and comments name change-3a3db5d6 and the FR id."
    - "Git (CLAUDE.md §4.0): stay on this session's branch, or a new one if the old one was deleted; record the starting commit; commit and push after each FR; no merge into main, pull request, force-push or history rewrite."
    - "Baseline: the full suite with both Python versions before the first edit."

specification:
  description: >
    FR-01 to FR-09 of change-3a3db5d6 with the precisions below, in the order
    FR-01 to FR-07, FR-09, FR-08; then mutations, smoke and report.
  requirements:
    functional:
      - "FR-01 service: ChatService.summarise(), POST /api/chat/summary, answer {session, event}. The text: 'Project summary (computed by the GUI from the project files; no model call)'; the number of open work items and the count per stage in manifest order; one line per open work item in the order of the Work items screen, '<uuid> <title>: <current stage>, next: <who>: <what>'; 'Waiting for you: <n>' with one line per entry; the engine state with its task; the git branch state (changed, not pushed) or 'not a git repository'. At most 20 lines per list, then '… and <n> more'; at most 200 characters per line. It reads the cached services off the event loop."
      - "FR-01 storage: a session event {type: summary, text, time} in the Project session, which is created with the default profile and model when it does not exist yet. It counts as no message. While a reply or a message action of the Project session runs: 409 with the existing text, nothing written."
      - "FR-01 to the planner: context.decision_prefixes puts the text of the latest summary since the last operator message at the start of the next operator message, after the decision and approval lines; an earlier summary of that stretch is not sent. No request ever holds an additional planner or system message because of a summary."
      - "FR-01 screens: the chat draws the event as a card headed 'Project summary' with its time and Copy, and no Edit or Delete. The Planner card has the button 'Summarise the project' (runBusy); after the answer the Project session is open at its end; an error appears on the card."
      - "FR-02 recorder: ai/webui/src/services/activity.py, one recorder per application, thread-safe, the newest 50 entries {time, text}. One table maps each POST route of the application (its canonical path, plugins included) to a function that builds the text, or to None. An application middleware, inside the security middleware, records after an answer with a status below 400. A failure in building a text records nothing and never changes the answer."
      - "FR-02 texts hold only ids, stages, project-relative paths, counts, names of screens' objects (target, provider, model, branch) and short commit hashes, on one line, at most 200 characters, without control characters. Recorded: accepting, rejecting and editing a proposal; a direct edit; opening a review; an approval; commit, push, pull and rebase actions; engine start, stop and reset; test start and cancel; collecting logs; the task-register actions; audit start, dispositions and closing; saving settings, a role, the default planner or a context window; rendering to the trace; archiving, restoring and deleting a session; profile changes; model load and unload; the summary. None: chat messages, regenerate, edit and delete of a message, session settings, opening a session, git fetch, and the requests that only send a question to the planner."
      - "FR-02 delivery: GET /api/dashboard/activity gives the newest 12, newest first; recording publishes the event 'activity' without content. The Dashboard shows the section Activity below Notices, time and text per line, and 'No actions since the GUI was started.' when empty. GET /api/dashboard/ keeps its answer except for the entries of FR-04."
      - "FR-03 service: ChatService.bound_models(), GET /api/chat/bound: {planner, worker, reviewer, notices}; each role is null or {provider, model, kind, load}; load is null for a kind other than omlx, else loaded, loading, unloaded or unknown. One model listing per oMLX provider for all roles; the answer is shared by concurrent requests and kept for 10 seconds; load and unload discard it. No error text and no address is returned."
      - "FR-03 notices: 'Planner model <model> is not loaded' and 'Engine <role> model <model> is not loaded (oMLX loads it on first use)', only for the state unloaded. The Dashboard adds them to the notices of the server."
      - "FR-03 screen: the Planner card's second line is the provider and, for oMLX, 'loaded', 'loading', 'not loaded' or 'load state unknown'. The Dashboard draws before this answer arrives. It asks again on a state event that names engine or config and on the event activity."
      - "FR-04 entries from sessions: a function in proposals.py lists the pending proposals of the kinds commit, task, dispositions and audit-index, newest first; pending_all and the Documents list stay as they are. Entries {kind: card, session, proposal, text} after the document proposals: 'Commit message pending: <n> file(s)', 'Task register entry pending: <item, at most 80 characters>', 'Audit dispositions pending: <report name>', 'Audit index pending: <target>'. Button 'Open proposal': api.openSession(<session>, {proposal: <id>})."
      - "FR-04 audits: entries {kind: audit, report, text} after the cards, one per open report of services/audits.reports: 'Audit <id>: <n> finding(s) without a disposition', 'Audit <id>: ready to close', or, for a report that is not valid UTF-8, 'Audit <id>: dispositions cannot be recorded; see the report'. Button 'Open audit': the Audits screen with this report. The reports are read at most once per generation of the hub."
      - "FR-04 buttons of existing entries as FR-08-02 and the guide say: an approval entry has 'Review and approve' and does what the work item details do; a ready entry has 'Start run' and opens the Engine screen with this item selected in the task picker; nothing starts by itself. The other entries keep their button."
      - "FR-04 badges (design §11.0): a screen module may export badge(api), which returns null or {text, alert, label}. The shell asks all modules at start and after the events state, activity and the end of a test run, at most one round at a time and at least 500 ms apart; api.get answers are shared within a round, so one path is requested once. A module that fails or has no badge gives none. The badge stands in the navigation button; its label is part of the button's accessible name. Values: dashboard, the number of entries in Waiting for you (alert); items, the number of its approval entries (alert); docs, the number of pending document proposals (alert); engine '●' running, '!' blocked (alert), '✓' ship; tests '●' while a run is active; git, the number of changed files. Zero gives no badge."
      - "FR-05 trigger: chat.js, when a reply of the session on screen ends. The document proposals (kind document) that are pending now and were not in the view before the reply are new; the first of them opens: api.open('docs', {proposal}) for a new document, {path} of its target for a revision. Nothing opens for another session, on loading the page, after Accept or Reject, or for the other kinds. The focus, the text and the caret of the composer stay."
      - "FR-05 protection: the shell notes when the operator has typed text into a text field of the active screen (input events of text inputs and text areas, search fields left out) and clears the note when another screen is opened or that field is emptied. While the note is set, or while interacting(), the panel does not change; the chat then shows the line 'New proposal: use Show in Documents.' below the card until the button is used or the proposal is decided."
      - "FR-05 card: a pending document proposal has the button 'Show in Documents', which always opens it. 'Show above' of the prototype is not used, because Side by side has no above."
      - "FR-06 actions in the stage table of plugins/items/screen.js. A stage with evidence and a document that is not closed: 'Open', which opens the item's planner session and the document in Documents. A stage with evidence and no document, for an open item: 'Write with planner', which opens the item's session and sends 'Draft the <document kind> document for this work item with propose_document.'; for a stage after the current one it is disabled with the title 'Write the <current stage> document first'. The loop stage, when it is the current stage: 'Start run' when the next action is the engine's 'run the loop' (as in FR-04), 'Open engine' when the engine state belongs to this item and is running, blocked or stopped, and the text 'paused (<status>): resume in the task register' for a paused item. 'Review and approve' stays."
      - "FR-06 Engine: api.params {uuid} selects this item in the task picker once per opening; an item that is not ready is named in one line."
      - "FR-06 related documents: a function in services/items.py and GET /api/items/related?uuid= give {documents: [path], more: n}: regular .md files below ai/workspace/, closed folders included, reached through no link, that are no document of the item, no audit report or index and no README, and (a) whose file name holds the item's uuid (names_uuid), or (b) that a document of the item names as '<prefix>-<8 hex>' where a file '<prefix>-<8 hex>-*.md' or '<prefix>-<8 hex>.md' exists, or by the file name itself. Sorted by path, at most 30. The details show the list 'Related' in the Documents card, each with 'Open', or 'None.'."
      - "FR-06 reading: 'Open' uses the Documents view when Documents lists the path, else api.open('docs', {related: path}) and GET /api/docs/related?path=, which returns {path, text} only for a regular .md file below ai/workspace/ of at most 1 MB, read with plainfiles.open_below; anything else is 404. Documents shows it as text with the notice 'Related document, read only.' and no actions."
      - "FR-07: app.js applies tips to the title bar and the chat region as it does to a screen: the control's data-tip id, else shell.<id or label slug> and chat.<id or label slug>, else chat.<kind>. Controls whose label changes have a data-tip. An own title that says why a control is disabled or shows a full name stays. While a reply streams, the chat region is processed at most every 250 ms. The switch in Help and in Settings acts at once on both regions."
      - "FR-09: read requirements-7d400678 §4.0 and check each of the 109 ids FR-01-01 to FR-17-05 against the code, not against the guides or earlier reports. Report §8.0 has one row per id: the function or file that meets it, the test, and the state met, closed here or open. A gap is closed in this change when it needs no new decision of the operator and no file outside ai/webui/; it gets a test. Any other gap is open, with the decision it needs. What the design or requirements §8.0 excludes counts as met, with the reference."
      - "FR-08: guide-webui.md §3.0 to §6.0, §8.0, §10.0 and §15.0 describe the new controls. Then compare every control named in bold in the guide with the screens and correct the guide where they differ. Version row 1.4."
    technical:
      language: "Python; JavaScript (ES modules); YAML; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/ and ai/webui/static/", "README.md document layout; GFM heading slugs"]

design:
  architecture: "Status, summary and activity are computed by services without a model call; screens only draw. Badges come from the screen modules, so a new screen brings its own."
  components:
    - name: "activity"
      type: "Module (ai/webui/src/services/activity.py) and middleware"
      purpose: "The recent actions made in the GUI (FR-02)"
      interface:
        inputs: [{ name: "canonical path, match info, body, answer", type: "str, dict, dict, dict", description: "one successful POST request" }]
        outputs: { type: "list of {time, text}", description: "newest first" }
      logic: ["one table from route to text or None", "in memory, 50 entries"]
    - name: "summary"
      type: "Function (ChatService.summarise)"
      purpose: "Project summary in the Project session (FR-01)"
      interface:
        inputs: [{ name: "none", type: "-", description: "reads the cached services" }]
        outputs: { type: "session event", description: "{type: summary, text, time}" }
      logic: ["sent to the planner only as part of the next operator message"]
    - name: "badge"
      type: "Optional export badge(api) of a screen module"
      purpose: "The mark of a screen in the sidebar (FR-04)"
      interface:
        inputs: [{ name: "api.get", type: "function", description: "answers shared within one round" }]
        outputs: { type: "null or {text, alert, label}", description: "what the navigation button shows" }
      logic: ["a failure gives no badge"]
  dependencies:
    internal: ["ai/core/src/plainfiles.py, engine_control.py, stages.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "G1 (FR-01): summary of the fixture project; of an empty project; outside a git repository; with 25 open items; with every provider unreachable; before the Project session exists; during a reply of the Project session", expected: "the texts as specified, '… and 5 more'; no provider is asked; the session is created; 409 and nothing written" }
    - { scenario: "G2 (FR-01): the request built after summary, summary, message; after decision, summary, message; after a summary only; an index rebuild", expected: "one operator message that starts with the decision line and the later summary; no additional role; nothing sent for the summary alone; the message count unchanged" }
    - { scenario: "G3 (FR-02): every POST route of the application, plugins included", expected: "each has an entry in the table, a function or None; no entry without a route" }
    - { scenario: "G4 (FR-02): one request per recorded action with stubs; a refused request; an answer that is no JSON; a body with a line break, 500 characters and a dummy key in a free text; 60 actions", expected: "the text without free text and key, one line, at most 200 characters; refused and failing ones record nothing and answer as before; 50 kept, 12 delivered" }
    - { scenario: "G5 (FR-03): the three roles on one oMLX provider in each load state; on another kind; a provider that answers after 5 seconds or never; two requests at once; load, then a request", expected: "states and notices as specified; one listing; the Dashboard is drawn before the answer; a new listing after load" }
    - { scenario: "G6 (FR-04): a pending proposal of each kind, decided ones, and a superseded one; reports with open findings, with all disposed, without findings, not UTF-8, closed", expected: "the entries in the order and with the texts of FR-04; the Documents list unchanged; the reports read once per generation" }
    - { scenario: "G7 (FR-04): the button of each entry kind on the Dashboard", expected: "the call named in FR-04; Start run sends no start request" }
    - { scenario: "G8 (FR-04): badges with values, with zero, with a failing request, with a module without badge; five events within 500 ms", expected: "text, alert class and accessible name; none; none; none; one round, each path requested once" }
    - { scenario: "G9 (FR-05): a reply that ends with a new document, a revision, two proposals, a commit proposal; a reply of another session; page load with a pending proposal; Reject followed by a revised proposal", expected: "opens the document; its path; the first; nothing; nothing; nothing; the revised one; the composer keeps focus and text" }
    - { scenario: "G10 (FR-05): text typed in the Git message field, in a proposal editor and in a search field; the field emptied; another screen opened; Show in Documents while text is typed", expected: "no change and the line in the chat; no change; opens; opens; opens; opens" }
    - { scenario: "G11 (FR-06): items in each stage, closed, paused, running, blocked; Write with planner while a reply runs", expected: "the actions as specified; the server's text on the row" }
    - { scenario: "G12 (FR-06): related files by uuid in the name, by reference, by file name; a prefix of a uuid; a link; a closed file; 35 files; GET /api/docs/related with '..', an absolute path, ai/config.yaml, a link, a folder, 2 MB, a listed path", expected: "found; not found; not found; found; 30 and 5 more; 404 for all but the last, which gives its text" }
    - { scenario: "G13 (FR-07): every button, select, input and textarea of the title bar, the sessions pane, the composer, a message, each card kind and the settings drawer, with tips on and off; a disabled control with its own reason; 200 stream events", expected: "a text of the catalogue or its own title; no catalogue text; the reason stays; at most one pass per 250 ms" }
    - { scenario: "G14 (FR-08): every control named in bold in guide-webui.md", expected: "a control or heading of the screens has this name; headings of lists and terms are listed as exceptions in the test" }
  edge_cases:
    - "A project without a planner binding: the card names the notice as now; no load state."
    - "The legacy omlx block without roles: worker and reviewer as engine_roles gives them."
    - "A work item whose title is empty."
  validation:
    - "Baseline before any edit and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python; both checkers; record counts and skips."
    - "After: no failures with either version; G1 to G14 pass; both checkers 0 errors on dev/."
    - "Mutations (not committed), each in its own copy, against the test files concerned: (Y1) the summary sent as a planner message: G2 fails. (Y2) the running check removed: G1 fails. (Y3) a POST route without a table entry: G3 fails. (Y4) an activity text with the free text of the body: G4 fails. (Y5) recording without the status check: G4 fails. (Y6) one listing per role: G5 fails. (Y7) the notice for the state unknown too: G5 fails. (Y8) the kind commit left out: G6 fails. (Y9) a report ready to close left out: G6 fails. (Y10) Start run posts a start: G7 fails. (Y11) requests not shared within a round: G8 fails. (Y12) a proposal of another session opens: G9 fails. (Y13) a proposal opens on page load: G9 fails. (Y14) the note of typed text ignored: G10 fails. (Y15) Write with planner enabled for a later stage: G11 fails. (Y16) the uuid compared as a substring: G12 fails. (Y17) the related route without its folder check: G12 fails. (Y18) tips left on after switching off: G13 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches), in Over/under and Side by side: (G-S1) Dashboard: summary posted and shown in the Project session, activity line, load state after unload, a pending task entry opened from Waiting for you; (G-S2) work item from 'Write with planner' to the opened proposal, Accept, the details with Open and a related document; (G-S3) badges change with a new proposal, a running engine and a changed file; (G-S4) tips in the chat region on and off; no console error on any screen. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-3a3db5d6-webui-rc1-completion.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/webui/src/services/activity.py", content: "new (FR-02)" }
    - { path: "ai/webui/src/services/status.py, items.py, documents.py", content: "modified (FR-04, FR-06)" }
    - { path: "ai/webui/src/chat/runner.py, sessions.py, context.py, proposals.py, binding.py", content: "modified (FR-01, FR-03, FR-04)" }
    - { path: "ai/webui/src/server.py, plugins.py", content: "modified (FR-01 to FR-03)" }
    - { path: "ai/webui/src/plugins/README.md", content: "modified (badge(api), new routes, version row)" }
    - { path: "ai/webui/src/plugins/dashboard/routes.py, screen.js", content: "modified (FR-01 to FR-04)" }
    - { path: "ai/webui/src/plugins/items/routes.py, screen.js", content: "modified (FR-04, FR-06)" }
    - { path: "ai/webui/src/plugins/docs/routes.py, screen.js", content: "modified (FR-04, FR-06)" }
    - { path: "ai/webui/src/plugins/engine/screen.js, tests/screen.js, git/screen.js", content: "modified (FR-04, FR-06)" }
    - { path: "ai/webui/static/app.js, chat.js, chat-settings.js, index.html, app.css", content: "modified (FR-01, FR-04, FR-05, FR-07)" }
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified (texts of the new controls, title bar and chat region)" }
    - { path: "ai/webui/doc/guide-webui.md", content: "modified (FR-08)" }
    - { path: "tests/webui/test_webui_rc1_completion.py", content: "new (G1 to G14; further files with this prefix if it grows large)" }
    - { path: "tests/webui/", content: "modified (only the assertions that constraints allows)" }
    - path: "dev/reports/report-3a3db5d6-webui-rc1-completion.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with the
        state of FR-01 to FR-09 and the open gaps first; 2.0 Files changed;
        3.0 Test results (baseline and final per Python version, G1 to G14,
        Y1 to Y18, smoke G-S1 to G-S4); 4.0 Governance checks; 5.0 Deviations
        and judgement calls, with every changed assertion; 6.0 Observations;
        7.0 Session branch, starting commit and all commit hashes; 8.0
        Requirements comparison, one row per id (FR-09). Version History row
        1.0.

success_criteria:
  - "FR-01 to FR-09 met; G1 to G14 pass; Y1 to Y18 each fail their tests; smoke G-S1 to G-S4 pass"
  - "Report §8.0 has 109 rows; each open row names the decision it needs"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "Commits pushed to the session branch, not merged into main"

notes: "The combined RC1 live check follows this change. The operator runs the suite on macOS after the merge."
```

Copyright (c) 2026 William Watson. MIT License.
