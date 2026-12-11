Created: 2026 December 11

```yaml
prompt_info:
  id: "prompt-94f50b11"
  task_type: "code_generation"
  source_ref: "change-94f50b11"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-11"
  iteration: 1
  coupled_docs:
    change_ref: "change-94f50b11"
    change_iteration: 1

context:
  purpose: >
    Make the web GUI's interactions reliable: a busy state and no lost
    clicks (M4), live refresh of the open chat (L-02) and of the services
    after git changes made outside the GUI (L-03), card focus on navigation
    (L-04), proposal actions only while they can succeed (L-05), the model
    choice kept and never replaced silently (L-06), no cached API responses
    and a model list refresh (L-10), and edit areas that survive an error
    (L-11). Record the rules in design-7d400678 v1.11 first. Web GUI
    increment 3, change 2.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    before editing: ai/webui/static/app.js (request, get, post, the api
    object, openPlannerSession), ai/webui/static/chat.js (renderView,
    renderPickers, scrollEnd, the 'state' handler, act, reviewCard,
    proposalCard, openItem, start), ai/webui/static/chat-settings.js (how
    it posts session settings), ai/webui/src/plugins/docs/screen.js (act,
    refresh, proposalTools, groupTools, the open set),
    ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/dashboard/
    screen.js (waiting entries), ai/webui/src/events.py (EventHub,
    _scan_area, GENERATION_AREAS, resolvers), ai/webui/src/server.py (the
    hub areas, list_proposals, session_settings, models),
    ai/webui/src/security.py (the response hook), ai/webui/src/services/
    status.py (waiting entries), ai/webui/src/chat/runner.py (running,
    session settings handling), ai/webui/src/chat/binding.py (Providers,
    models, invalidate, find_model), ai/webui/src/chat/sessions.py
    (SETTING_KEYS, update). Facts checked by the planner: the settings
    route and SessionStore.update already record 'model'; renderPickers
    falls back to options[0] when the wanted model is not a usable option;
    docs/screen.js deletes the editor's open key before the request; the
    hub's areas are a dict of one Path each. Existing assertions known to be
    affected: tests/webui/test_webui_approvals.py test_t10_dashboard_entries
    (whole waiting entry dicts) and any assertion that compares a whole
    waiting entry, a whole proposals list entry, the hub's area dict or the
    full set of response headers.
  knowledge_references:
    - "dev/change/change-94f50b11-webui-interaction-reliability.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-94f50b11-webui-interaction-reliability.md"
    - "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1, §5.2"
    - "dev/design/design-7d400678-web-gui.md §3.2, §5.3, §6.0, §8.2"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine, the checkers, governance documents, the manifest, the templates, planner-profile.yaml, Overwatch, READMEs, dev/requirements/ or dev/task.md. In dev/design/ change only design-7d400678, and only with deliverable.design_text."
    - "Existing tests: an assertion may change only by the keys and values FR-01 to FR-09 add: review or proposal on a waiting entry (FR-04), running on a proposals entry (FR-03), the git area (FR-06), the Cache-Control header (FR-08). A static check of a front-end file may change only where FR-01, FR-02, FR-04, FR-07 or FR-09 require it, keeping its intent. Name each changed assertion, its file and line, and its reason in report §2.0. No other existing assertion changes."
    - "Security (design §6.0): no new route without the existing token, host and origin checks; the settings route still validates every key; no model or provider name from the browser reaches a command."
    - "NFR-05: session files append-only; the model choice is a settings event."
    - "Blocking work off the event loop; git rev-parse runs once at start."
    - "Front end: no inline style attribute, no inline script, no external library, no innerHTML; text through textContent."
    - "Docstrings and comments of new or changed code name change-94f50b11 and the FR id."
    - "Governance changes are limited to the design text, the report named in deliverable.files and moving this prompt to dev/prompt/closed/."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Nine requirements, FR-01 to FR-09 as written in change-94f50b11 rational.requirements, with the precisions below, and FR-10 (design). Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 (M4) static/busy.js exports runBusy(button, fn): when button.dataset.busy is set it returns at once; otherwise it sets dataset.busy, disabled, aria-busy and the label text plus '…', awaits fn(), and in a finally block restores them if the button is still connected. It also exports pointer tracking (FR-02). Every action button of chat.js (Send, Approve, Accept, Send rejection, Edit, Delete, Regenerate, Refresh models), docs/screen.js (Accept, Save, Send rejection, Send to planner), items/screen.js (Review and approve, Planner session) and dashboard/screen.js (entries that post or open a session) runs through runBusy."
      - "FR-02 (M4) static/busy.js exports interacting() (true while a pointer button is pressed inside the document or any runBusy action is under way) and afterInteraction(fn) (runs fn once when interacting() becomes false; repeated calls before that run it once). chat.js renderView and the screens' state redraws: compare JSON.stringify of the newly fetched data with the data last drawn and skip the redraw when equal; when interacting(), store the data and redraw through afterInteraction."
      - "FR-03 (L-05) list_proposals adds running: true|false per entry (its session id in the chat service's running replies). docs/screen.js shows, for a running entry, the notice 'A reply of the planner is running; the proposal can be decided when it ends.' instead of Accept, Edit and Reject."
      - "FR-04 (L-04) status.py adds review: <r-id> to review entries and proposal: <p-id> to proposal entries. app.js openPlannerSession(uuid, focus) passes focus to chat.openItem(uuid, focus); chat.js, after loading that session, scrolls the card whose review.id or proposal.id equals the focus id to the centre (scrollIntoView({block: 'center'})). dashboard/screen.js passes {review} for review entries; for a proposal entry without path it opens Documents with {proposal: p-id}, which docs/screen.js selects as the proposed row. A card action keeps its card in view: after the action's view update, the card with the same id is scrolled into view (block 'nearest'). renderView calls scrollEnd only when the message list was scrolled to its end (within 24 px) before the redraw, when the operator sent a message, or on the first render of a session without focus."
      - "FR-05 (L-02) the chat 'state' handler reloads the open session when the areas include 'chat' (debounced 300 ms; not while state.pending is set); the redraw follows FR-02."
      - "FR-06 (L-03) events.EventHub accepts for an area a Path or a list of Paths and scans each; server.py adds area 'git' with [<git dir>/HEAD, <git dir>/index, <git dir>/packed-refs, <git dir>/refs] where <git dir> is the absolute path from 'git rev-parse --absolute-git-dir' run once in the project root at start (no 'git' area when it fails); GENERATION_AREAS includes 'git'."
      - "FR-07 (L-06) (a) chat.js posts {model: '<provider>/<model>'} to POST /api/chat/sessions/{id}/settings on every picker change (through runBusy on the picker's change, without disabling Send for longer than the request); the route validates the key with binding.find_model against the current model list (400 'model: not a usable listed model' otherwise) and stores {provider, model} through SessionStore.update. (b) renderPickers: when the session's model (or, for a session without one, the planner binding) is not a usable listed option, add it as a selected option labelled '<model> (unavailable: <reason>)' in its provider group (reason: the provider's reason or error, or 'not listed'), disable Send, and show the notice 'The session's model <provider>/<model> is unavailable: <reason>. Choose a model or refresh the list.'; never select another option in its place."
      - "FR-08 (L-10) security.py's response hook adds Cache-Control: no-store to every response whose path starts with /api/ and is not the event stream (which keeps no-cache). The models route accepts refresh=1 and then calls Providers.invalidate() before listing. chat.js adds a 'Refresh models' button beside the model picker that fetches /api/chat/models?refresh=1 and redraws the pickers."
      - "FR-09 (L-11) docs/screen.js: the Save of Edit directly and of the proposal Edit remove the open key only when the request succeeds. The text areas' text is kept per key in a drafts map while the editor is open and used when the editor is rebuilt; on an error the editor stays open with that text and the error below it; Cancel and success clear the draft."
      - "FR-10 (design v1.11) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.11 (interaction reliability)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "busy.js shared by chat.js and the plugins; redraw rule in each view; git area in the hub; headers in the response hook; ids on waiting entries; running flag on proposals; model validation in the settings route."
  components:
    - name: "busy"
      type: "ES module"
      purpose: "Busy state for actions and the pointer guard for redraws"
      interface:
        inputs: [{ name: "button, fn", type: "HTMLButtonElement, async function", description: "the action" }]
        outputs: { type: "Promise", description: "settles with fn" }
        raises: []
      logic: ["guard; mark busy; await; restore", "pointerdown/pointerup tracking; afterInteraction queue"]
  dependencies:
    internal: ["events", "security", "services.status", "chat.runner", "chat.binding", "chat.sessions"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-03): GET /api/proposals with a reply of the proposal's session held at a gate (stub provider), then after it ends", expected: "running true, then false" }
    - { scenario: "T2 (FR-04): dashboard with an open review and a pending proposal", expected: "the review entry carries review r-id, the proposal entry proposal p-id; other keys unchanged" }
    - { scenario: "T3 (FR-06): hub over a git fixture; a commit made with git outside the GUI; approve.py run as a subprocess for a stage needing approval", expected: "a state event naming 'git'; the hub generation increments; cached work items show the new approval without any other file change" }
    - { scenario: "T4 (FR-06): a project outside git; a project in a subfolder of a repository", expected: "no git area and no error; the git area paths point to the repository's git dir" }
    - { scenario: "T5 (FR-07 (a)): POST settings {model} with a listed usable model; with an unknown model; with a model of an unusable provider", expected: "200, settings event and entry model updated, a reloaded view keeps it; 400 for the other two; no settings event" }
    - { scenario: "T6 (FR-08): responses of GET /api/dashboard, POST /api/chat/sessions, a 4xx error, a static file, GET /api/events; GET /api/chat/models?refresh=1 with a failed provider remembered", expected: "no-store on the /api/ responses, none on the static file, no-cache on the event stream; refresh calls invalidate (spy) and the provider is built again" }
    - { scenario: "T7 (FR-01, FR-02, FR-04, FR-05, FR-07, FR-08): static checks of chat.js and busy.js", expected: "runBusy on the listed buttons; redraw compare and afterInteraction; scrollEnd conditional; focus scroll; 'chat' area reload; no options[0] fallback for the session model; the unavailable option label and notice; Refresh models; no innerHTML, inline style or script" }
    - { scenario: "T8 (FR-01, FR-03, FR-09): static checks of docs/screen.js", expected: "runBusy on Accept, Save, Send rejection, Send to planner; the running notice; the open key removed only after success; drafts map" }
    - { scenario: "T9 (FR-01, FR-04): static checks of items/screen.js, dashboard/screen.js, app.js", expected: "runBusy; review and proposal focus passed; openPlannerSession(uuid, focus)" }
    - { scenario: "T10 (FR-04 server): the waiting entries of a fixture without sessions", expected: "unchanged list" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T10 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), git fixture with the stub planner, 1440x900: (1) double click Approve: one POST /api/approvals, the button shows 'Approve…' at once; (2) a state event fired between pointerdown and pointerup on Accept: the click is acted on; (3) Dashboard 'Review open' centres the review card; 'Proposal pending' for a new document selects the proposed row in Documents; (4) Approve keeps its card in view while the list is scrolled up; (5) a decision made in Documents updates the open chat card without reload; (6) a commit made with git in the fixture updates the Dashboard Git tile within two seconds; (7) picker change, reload: the choice is kept; the session's provider made unusable: the option shows '(unavailable: …)', Send disabled, notice shown, no other model selected; (8) Edit directly with invalid YAML: the editor stays open with the text and the error; (9) a reply running: Documents shows the running notice instead of Accept. No console message other than specified 4xx responses. Record each step."
    - "Mutations (not committed), full offline suite, each in its own worktree: (M1) running always false: T1 fails. (M2) review id dropped from the waiting entry: T2 fails. (M3) no git area: T3 fails. (M4) 'git' not in GENERATION_AREAS: T3 fails. (M5) settings route ignores model: T5 fails. (M6) model validation removed: T5 fails. (M7) no Cache-Control: T6 fails. (M8) refresh without invalidate: T6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-94f50b11-webui-interaction-reliability.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) and fix(webui) for code, test(webui) for tests, docs(dev) for the design, report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace 'and 2026-12-11 (v1.10).' with
        'and 2026-12-11 (v1.10 and v1.11).'
    (b) §3.2: replace the bullet '- File watching is a poll of
        modification times and sizes about once a second; no watcher
        package is added (v1.2).' with '- File watching is a poll of
        modification times and sizes about once a second; no watcher
        package is added (v1.2). An area may hold several paths; the area
        `git` holds the repository's `HEAD`, `index`, `packed-refs` and
        `refs/`, so commits and approvals made outside the GUI refresh the
        services (v1.11).'
        (one bullet, one line in the file).
    (c) §5.3, row `state`: replace '`ai/config.yaml`, `ai/chat/`); carries
        the areas to refresh' with '`ai/config.yaml`, `ai/chat/`, the
        repository's `HEAD`, index and refs (v1.11)); carries the areas to
        refresh'.
    (d) §6.0: after the paragraph that begins 'Additions (v1.2):' add this
        paragraph:
        'Addition (v1.11): every response under `/api/` carries
        `Cache-Control: no-store`; the event stream keeps `no-cache`.'
    (e) §8.2: before the paragraph that begins 'Message actions (v1.7,
        FR-03-06)' add this paragraph:
        'Model choice (v1.11): a change of the model picker is saved to
        the session at once as a settings event. When the session's model
        is not usable, it stays selected and is marked unavailable with
        the reason, Send is disabled, and no other model is chosen without
        the operator. The model list can be refreshed, which builds the
        providers again.'
        (one paragraph, one line in the file).
    (f) Version History: add after the 1.10 row the row
        '| 1.11 | 2026-12-11 | §3.2 several paths per watched area and the `git` area; §5.3 `state` events for git changes; §6.0 `Cache-Control: no-store` on API responses; §8.2 model choice saved and never replaced silently, model list refresh (change-94f50b11; operator agreement 2026-12-11) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-10)" }
    - { path: "ai/webui/static/busy.js", content: "new (FR-01, FR-02)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-01, FR-02, FR-04, FR-05, FR-07, FR-08)" }
    - { path: "ai/webui/static/app.js", content: "modified (FR-04 openPlannerSession focus; FR-02 if the shell redraws)" }
    - { path: "ai/webui/static/app.css", content: "modified only if a busy or unavailable style is needed" }
    - { path: "ai/webui/src/plugins/docs/screen.js", content: "modified (FR-01, FR-02, FR-03, FR-04, FR-09)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js", content: "modified (FR-01, FR-02, FR-04)" }
    - { path: "ai/webui/src/events.py", content: "modified (FR-06)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-03, FR-06, FR-07, FR-08)" }
    - { path: "ai/webui/src/security.py", content: "modified (FR-08)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-04)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified only if FR-03 or FR-07 need it" }
    - { path: "ai/webui/src/chat/binding.py", content: "modified only if FR-07 or FR-08 need it" }
    - { path: "tests/webui/", content: "added cases and helpers; existing assertions unchanged except as constraints permit" }
    - path: "dev/reports/report-94f50b11-webui-interaction-reliability.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, T1 to T10, browser smoke steps, M1 to M8); 4.0 Governance
        checks; 5.0 Deviations; 6.0 Observations, including what the
        operator should check live in solax-modbus; 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.
        Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-10 met; T1 to T10 pass; M1 to M8 each fail their test; the nine smoke steps pass"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No model is chosen for a session without the operator; no new route bypasses the security checks"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Web GUI increment 3, change 2 (operator agreement 2026-12-11, L-06 options (a) and (b)). The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in solax-modbus with the other increment 3 changes before closure. Out of scope: M5 and the layout findings (change C), M6 (change D), audit-81d5b289 F-01 and F-02."
```

Copyright (c) 2026 William Watson. MIT License.
