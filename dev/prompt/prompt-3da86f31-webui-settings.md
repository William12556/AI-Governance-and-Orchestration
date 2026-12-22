Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-3da86f31"
  task_type: "code_generation"
  source_ref: "change-3da86f31"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-3da86f31"
    change_iteration: 1

context:
  purpose: >
    RC1 batch B2 of the web GUI: the Settings screen with one validated,
    line-preserving write of ai/config.yaml, the rendering of planner
    sessions to the trace, and the release check (design-7d400678 v1.27
    §7.11, §9.1; requirements FR-13).
  integration: >
    Base: the current head of this session's branch, after change-6a18c2a1,
    with origin/main merged in (git fetch origin; git merge --no-edit
    origin/main) so that this prompt and design-7d400678 v1.27 are present.
    No other session changes code. Read first: CLAUDE.md; dev/README.md §7.1;
    requirements-7d400678 §4.13, FR-03-09, FR-15-04, FR-16-01, FR-17-02,
    CON-06, CON-11, V-05; design-7d400678 v1.27 §5.2, §7.11, §7.13, §9.1,
    §9.2; dev/mockups/webui-prototype.html cfgValidate and vSettings (lines
    869 to 942) and the handlers tab, addPath, rmPath, cfgSave, cfgDiscard,
    addTarget, rmTarget, roleProvider; ai/webui/src/services/config_writer.py
    in full; ai/webui/src/chat/runner.py (_archive_action, _check_removable,
    _listed, _write, set_role, set_planner_default); chat/binding.py;
    chat/sessions.py (remove, visible_events); chat/proposals.py and
    reviews.py (event types and annotate); services/logs.py
    (readable_roots, _scan); services/tests.py (_check_target, targets);
    services/writer.py (LOCK, footer); plugins/audits/ and plugins/git/ as
    models for routes and screens; ai/webui/static/app.js (tips),
    chat-settings.js (the Model tab writes the same values); ai/engine/src/
    orchestrator.py (_resolve_gate_specs, the loop: reads of main_async);
    ai/engine/src/linter.py (NORMAL_RE); tests/webui/test_webui_model_tab_roles.py,
    test_webui_defect_bundle.py, test_webui_session_archive.py.
  knowledge_references:
    - "dev/change/change-3da86f31-webui-settings.md (rational.requirements FR-01 to FR-07 are normative)"
    - "dev/issue/issue-3da86f31-webui-settings.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, governance.md, manifest.yaml, engine_control.py or the checkers."
    - "Existing tests: no existing assertion changes, except extending the expected screen list of test_t10_routes by ('settings', 'Settings', 100); any other conflict: stop."
    - "config_writer.py: apply(), edit_text() and the kinds role, planner and window keep their behaviour, messages and signatures. No new dependency."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; window.confirm before an action that removes a file."
    - "No key value reaches the browser, a log or a rendered session file: the Providers tab shows kind, binding.endpoint(base_url) and binding.key_source only."
    - "Tests use no real credential and no address other than 127.0.0.1 with a test-owned port."
    - "Docstrings and comments name change-3da86f31 and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them. The items of prompts a0ffeb1d and a4efecdd come later in this queue."
    - "Git (CLAUDE.md §4.0): stay on this session's branch; record the starting commit of this prompt; commit and push after each FR; the only merge is that of origin/main at the start; no pull request, force-push or history rewrite."
    - "Baseline: the full suite before the first edit. Do not start with failures caused by the previous prompt; fix those first and say so."

specification:
  description: >
    FR-01 to FR-07 of change-3da86f31 with the precisions below, in the order
    FR-01, FR-02, FR-03, FR-05, FR-06, FR-04, FR-07; then mutations, smoke
    and report.
  requirements:
    functional:
      - "FR-01 apply_many(project_root, changes, check=None, revision=None) in config_writer.py: under writer.LOCK, once: read the bytes; when revision is given and differs from the sha256 hex digest of the bytes, refuse with 409 and the text 'ai/config.yaml changed since the draft was opened; not written'. Place each change on the text in turn and apply it to a copy of the parsed configuration in turn; collect every ConfigWriteError instead of stopping at the first; when any was collected raise one ConfigWriteError whose attribute errors lists them all (key, message, status) and write nothing. Then parse the new text once, compare it with the intended configuration, run check, compare the file with the bytes read, and write once with write_atomic and its check, as apply does. apply(root, change, check) is apply_many with one change and raises the single error as before. Equal text: nothing is written."
      - "FR-01 new kinds. {kind: 'value', path: [...], value: int, str or None}: paths loop.<max_iterations, phase_max_iterations, mcp_error_threshold, mcp_timeout_seconds, max_tool_calls_per_iteration, phase_duration_minutes>, webui.port, webui.framework_path and gates.<name>.command; None removes the key's line (allowed for webui.framework_path and gates.<name>.command only). {kind: 'list', path: [...], value: list}: webui.readable_paths, webui.log_patterns, webui.test_targets. Any other path is refused with status 400. The allowed paths are one constant."
      - "FR-01 placing. A present scalar is replaced on its line with its spacing and comment kept. An absent key is inserted as the first child of its parent; an absent top-level parent is appended at the end of the file, as edit_window does. For these kinds a parent written with no value and no child lines counts as an empty mapping, and removing its last child leaves it that way. A list value replaces the lines from the key line to its last content line: list items may be indented deeper than the key or stand at the key's own indentation; a comment on the key line is kept. Comment or blank lines after the last item belong to what follows and stay. readable_paths and log_patterns are written as a one-line flow list of double-quoted strings; test_targets as a block list, one key per line in the order name, location, prepare, run, collect, levels (one-line flow list), timeout_seconds, only the keys the entry has. An empty list is written as []."
      - "FR-01 refusals (409, naming the key; nothing guessed): a comment line or trailing comment inside a list that is rewritten ('comments inside this list would be lost; edit ai/config.yaml by hand'); a parent or a gate written as a flow mapping; a block scalar, a scalar continued on the next line, an anchor, alias or merge key, a tab in the indentation or a duplicate key at the place of the change; a parent the line model cannot find (the rule of change-fede76db FR-03, extended to loop and gates)."
      - "FR-01 strings are written with json.dumps(value, ensure_ascii=False). The settings service refuses, before that, a string with a control character, a line or paragraph separator, a byte order mark or an unpaired surrogate (400)."
      - "FR-02 services/settings.py view(project_root, manifest): {revision, values, defaults, locked, providers, builtin_gates, error}. values: roles {worker, reviewer} and planner as '<provider>/<model>' or null (binding.engine_roles, planner_binding); gates {<manifest gate>: override command or ''}; loop {six keys: value or null when absent}; readable_paths and log_patterns (lists), test_targets (the entries as parsed), port (8731 when absent), framework_path ('' when absent). defaults: the manifest's gate commands, the port and the engine's defaults of the loop keys as text. locked: {field: reason} for a value whose type does not fit its field; it is shown, not editable, and never part of a write. providers: name, kind, endpoint, key source; no key. builtin_gates: the loop stage's gates that have no command in the manifest. error: the configuration cannot be read; then values are empty and Save is off. A test reads the engine's loop defaults from orchestrator.py's text so that defaults cannot drift."
      - "FR-02 validate(...) checks the whole draft and returns every error as {field, message}, never only the first: each of worker, reviewer and planner has a provider that is configured and usable and a model it lists (binding.find_model on the cached model list). When the provider did not answer, a changed role is an error and an unchanged one is not checked further. Loop values: whole numbers of at least 1, mcp_timeout_seconds at most 86400; empty is allowed only for a key that is absent or null in the file. Port 1024 to 65535. A gate command that is not empty contains {targets} and can be split by shlex. Readable paths: the rules of logs.readable_roots, and no duplicates. Log patterns: the rule of logs._scan, evaluated with the draft's readable paths. Test targets: tests._check_target plus unique names; an entry with a key outside the seven of FR-01 is an error ('unknown key'). framework_path: empty, or absolute or starting with ~/, and the folder holds bin/propagate.sh and ai/governance/<model name>/manifest.yaml. Expose the rules of logs.py and tests.py as public functions and use them there too; no second copy of a rule."
      - "FR-02 changes(old values, draft): only differing values become changes. A gate command that is empty or equal to the manifest's default removes the override; a port equal to 8731 with no key in the file is no change; a changed role or planner uses the existing kinds, with the behaviour for a legacy omlx: block unchanged."
      - "FR-03 plugin settings, order 100, label Settings. GET /api/settings/ gives view(). POST /api/settings/ {revision, values} saves through the new ChatService.save_settings: validate; then changes; then apply_many with the revision and a check that refuses a role change while an engine run is in progress (the text of _refuse_running), also evaluated before the write; then providers.invalidate() and the window cache cleared as set_role does. Answers: 200 with the new view and saved: true (saved: false when nothing differed); 400 {error: 'Settings not saved', errors: [...]} for invalid values; 409 with the same body for a changed file, a refused layout or a role change during a run, plus changed: true when the revision differed. The body is a JSON object with exactly these keys, and values with exactly the fields of view().values, else 400. All other settings may be saved during an engine run; they apply to the next run."
      - "FR-05 services/trace.py. A session can be rendered when it is linked to a work item, or is that item's own session, and the item is closed (all its documents closed, as _check_removable reads it); it is not the Project session; no reply runs; no proposal is pending and no review is open. Archived sessions included. The refusal texts are those of _check_removable where they apply; an item that is not found is refused as well."
      - "FR-05 the file is ai/workspace/trace/session-<work item uuid>.md; a further session of the same item gets session-<uuid>.2.md, .3 and so on. An existing file whose header names the same session id and the same created time is replaced (an interrupted earlier rendering). These names match neither pattern of linter.py, so no checker reads the quoted text; a test proves it. Layout: H1 'Planner session <title>', Created line, flat table of contents, 1.0 Session (a table: session id, work item, title, created, last use, profile, model, messages, rendered on; and one sentence naming what is left out), 2.0 Conversation, Version History, the footer of writer.footer; Return to Table of Contents links as in README.md."
      - "FR-05 conversation: the visible events only (visible_events: no deleted text, no settings events), each with time and speaker (Operator, Planner). Messages: the content; tool calls as the tool's name and arguments. Proposals: kind, target, summary, the proposed fields and groups, and the outcome (accepted with path or commit hash, rejected with reason, superseded). Reviews: stage, assessment, approval with its commit, or superseded. Errors: their text. Left out: reasoning, tool result messages, statistics. An event of an unknown type is one line with its type and time. Every quoted text stands in a fenced block whose fence is longer than the longest run of backticks in it, so that it cannot change the document's structure."
      - "FR-05 order: under the store's lock (a new SessionStore method, so that no event is appended in between) read, render, write_atomic the trace file, read it back and compare, then remove the session file and its index entry. The exception to 'archived only' is this method; remove() keeps its rule. A failure before the comparison leaves the session as it was. ChatService.render_sessions({session} or {all: true}) uses _acting as archive does, publishes a state event of the areas chat and workspace, and returns {rendered: [{session, path}], refused: [{session, reason}]}; with all, only sessions of closed items are considered, and one refusal does not stop the others. Routes: GET /api/settings/data, POST /api/settings/trace."
      - "FR-05 GET /api/settings/data: the files below ai/chat/ (profiles.yaml, sessions/*.jsonl; index.json is left out): path, size, last use (session entry, else mtime), title, archived, the work item with its state, and can_render with the reason when not. Links and subfolders are not followed. trace.uuid_of(project_root, session_id) reads the session id and work item from the headers of trace/session-*.md; the resolver in plugins/audits/routes.py uses it when the store does not know a session, so 'session:<id>' dispositions keep resolving."
      - "FR-06 services/release.py check(project_root, manifest): {installed, framework_path, latest, state, command, note}. installed: manifest.version. latest: model.version of <framework_path>/ai/governance/<model name>/manifest.yaml, read with load_manifest or a plain safe_load of that one file; no other file outside the project is read. state: current, newer (an update is available), older (the clone is behind the project) or unknown, by comparing the numeric parts. command: '<framework>/bin/propagate.sh <project root>' with each path quoted by shlex.quote; without a framework path the text <framework> stands in the command and note says 'No framework path is set (Web GUI tab).'; for a different major version note names --allow-major. Errors become note texts. GET /api/settings/release answers this; the screen calls it only from Check for release and shows the installed version before that. No subprocess, no network."
      - "FR-04 screen.js after vSettings, tab for tab, with the labels of the prototype and these differences: Providers status comes from GET /api/chat/models (ready, or the redacted reason); Roles offers the listed models, a current model that is not listed stays selectable and is marked 'not listed'; Gates shows the manifest's command as placeholder and names the built-in gates; Loop has the six keys, placeholder = engine default, with the note that a change applies to the next run; Testing edits levels as comma-separated text; Web GUI has the additional field Framework path and shows the address of /api/shell; Stored data names ai/chat/ and says 'Render to trace' and 'Render all completed sessions to trace' instead of Archive; Screens lists id, label and folder ai/webui/src/plugins/<id>/. Texts entered by the operator are trimmed."
      - "FR-04 draft: held in the module, so it survives a change of tab and of screen, not a reload. 'Unsaved changes' or 'Saved'; Discard and Save enabled only with changes. On a state event of the area config, and on a 409 with changed: true, load the view again and rebase: a field equal to its old value takes the new one, a field the operator changed keeps the draft's value, with the notice 'ai/config.yaml changed outside this screen; your changes are kept.' and no automatic save. Errors: 'Not saved:' and the list, naming field and tab; an error disappears with the next edit of the draft. While a value is being typed the screen is not redrawn. The tips checkbox calls api.setTips at once and is not part of the draft; the one on the Help screen stays, both show the same state."
      - "FR-04 rendering asks with window.confirm: which sessions, that the original is removed, and that the planner's reasoning and tool results are not kept. Afterwards the list is reloaded and refusals are listed. When the chat shows a rendered session it behaves as after Delete permanently."
      - "FR-07 help-catalogue.yaml: screens.settings (title Settings, one-line purpose, anchor 130-settings) and a text for every control of the screen by the id app.js derives or an explicit data-tip; remove the comment that a later batch adds Settings. guide-webui.md §13.0: describe the delivered screen: what each tab edits, when a change applies, which layouts Save refuses and what to do then, what rendering keeps and leaves out, the framework path; the tips switch is in both places; a version row. config.template.yaml: the commented webui block gains readable_paths, log_patterns, test_targets and framework_path with one-line comments. plugins/README.md §4.0: the settings row and a version row that also covers tasks, audits and help."
    technical:
      language: "Python; JavaScript (ES modules); YAML"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "The screen edits a draft; the settings service validates it as a whole; the configuration writer places all changes in one text and writes once, or not at all."
  components:
    - name: "apply_many and new kinds"
      type: "Python (ai/webui/src/services/config_writer.py)"
      purpose: "Several line-preserving changes in one checked write (FR-01)"
      interface:
        inputs: [{ name: "changes, check, revision", type: "list, callable, str", description: "changes of the known kinds; the check under the lock; the digest of the draft's base" }]
        outputs: { type: "dict", description: "the new parsed configuration" }
      logic: ["place all; compare the parsed result with the intended configuration; write once or raise all refusals"]
    - name: "settings service"
      type: "Python (ai/webui/src/services/settings.py)"
      purpose: "View, validation and change list of the draft (FR-02)"
      interface:
        inputs: [{ name: "values", type: "dict", description: "the whole draft" }]
        outputs: { type: "list", description: "errors as {field, message}, or the changes" }
      logic: ["rules shared with logs.py and tests.py; every error listed; only differences written"]
    - name: "trace service"
      type: "Python (ai/webui/src/services/trace.py)"
      purpose: "Planner sessions of completed work items as committed Markdown (FR-05)"
      interface:
        inputs: [{ name: "entry, events, item", type: "dict, list, dict", description: "the session and its work item" }]
        outputs: { type: "str", description: "the project-relative path of the written file" }
      logic: ["render visible events without reasoning and tool results; write, compare, then remove the session"]
    - name: "Settings plugin"
      type: "Plugin (ai/webui/src/plugins/settings/)"
      purpose: "The ten tabs and their routes (FR-03, FR-04, FR-06)"
      interface:
        inputs: [{ name: "api", type: "object", description: "the plugin API of app.js" }]
        outputs: { type: "screen", description: "the Settings screen" }
      logic: ["draft in the module; rebase when the file changes; Save posts the whole draft"]
  dependencies:
    internal: ["ai/core/src/atomic.py", "ai/core/src/manifest.py", "ai/core/src/engine_control.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): apply_many on the shipped config.template.yaml with every loop key, a gate command, port, framework path, both lists, two test targets, a role and the planner", expected: "one write; the parsed file is the old one plus exactly these values; every line not concerned is unchanged byte for byte; again with CRLF line ends and without a final newline" }
    - { scenario: "T2 (FR-01): replace and remove for each new path: scalar with a comment; list as flow, as block deeper than the key and at the key's own indentation; the last child of gates.<name> removed and set again", expected: "value replaced, comment on the key line kept, following comment lines kept; the emptied parent accepted" }
    - { scenario: "T3 (FR-01): a comment inside a list; flow parent; flow gate; block scalar; continued scalar; anchor; tab; duplicate key; quoted parent key; byte order mark; an unknown path", expected: "409 (400 for the path) naming the key; file unchanged" }
    - { scenario: "T4 (FR-01, V-05): three changes, two of them refused", expected: "both refusals in errors; nothing written" }
    - { scenario: "T5 (FR-01): a revision that no longer fits; a write by another process between read and rename", expected: "409; the other content kept" }
    - { scenario: "T6 (FR-01): strings with quotes, backslash, '#', ': ', non-ASCII letters and an emoji in a test target and a pattern", expected: "read back equal" }
    - { scenario: "T7 (FR-02): one draft with an error in every field", expected: "every error listed with its field; nothing written" }
    - { scenario: "T8 (FR-02): each rule at its limits: port 1023, 1024, 65535, 65536; loop 0, 1, 1.5, true, '3'; mcp_timeout 86401; gate without {targets}; readable '/x', '../x', 'ai/x', one with a backslash, duplicate; pattern outside the draft's readable paths; target names equal, unknown key; framework path without propagate.sh", expected: "as specified" }
    - { scenario: "T9 (FR-02): roles: provider answers without the model; provider unreachable with the role unchanged, then changed; anthropic provider", expected: "error; no error, then error; error" }
    - { scenario: "T10 (FR-02): gate command equal to the default with and without an override; port 8731 absent; values of a wrong type in the file", expected: "override removed, no change; no change; locked and never written" }
    - { scenario: "T11 (FR-03): routes: GET; POST valid, unchanged, invalid, with a missing and an extra field, stale revision, role change during a run, port change during a run; every route without cookie, token or Origin", expected: "200, saved false, 400, 400, 409 changed, 409, 200; 401 or 403; no key value in any answer" }
    - { scenario: "T12 (FR-05): render an item session and a linked new session with messages, reasoning, tool call and result, deleted message, accepted, rejected and superseded proposals, a review with approval, an unknown event, and content with backtick fences, headings and links", expected: "two files with the specified names and content; no reasoning, tool result or deleted text; the headings are only the renderer's; linter.py and protocol_checker.py report nothing for a workspace holding them, a message with a quoted governance YAML block included" }
    - { scenario: "T13 (FR-05): refusals: Project, open item, unknown item, pending proposal, open review, running reply; all with one refusal among three", expected: "session kept; the reason; two rendered, one refused" }
    - { scenario: "T14 (FR-05): the write fails; the read-back differs; the same session rendered after an interruption; a new session of the same id with another created time", expected: "session kept; session kept; same file replaced; a new numbered file" }
    - { scenario: "T15 (FR-05, FR-06): an audit disposition with session:<id> after rendering; release check: newer, equal, older, major differs, no path, broken manifest, paths with spaces", expected: "the uuid; states, notes and quoted command as specified" }
    - { scenario: "T16 (FR-04, FR-07): screen.js in Node with a stubbed api, as the existing screen tests do: tabs, draft across tabs and render calls, rebase, error list, no innerHTML; the catalogue covers every control id; the guide anchor exists", expected: "pass" }
  edge_cases:
    - "No ai/config.yaml: the view shows the error text of the writer; Save is off."
    - "A project with only the legacy omlx: block: roles shown as resolved; a role change writes the roles: block as today."
    - "Two gates in the manifest, one with an override that the operator removes."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no failures; T1 to T16 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (M1) the comparison with the intended configuration removed: T1, T2 or T3 fails. (M2) apply_many stops at the first refusal: T4 fails. (M3) the revision check removed: T5 fails. (M4) comments inside a list dropped silently: T3 fails. (M5) validate returns the first error only: T7 fails. (M6) the engine-run check of role changes removed: T11 fails. (M7) reasoning rendered: T12 fails. (M8) the session removed before the comparison: T14 fails. (M9) a session of an open item accepted: T13 fails. (M10) the fence fixed at three backticks: T12 fails. (M11) the command built without quoting: T15 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (S1) change a loop value, a gate and a readable path in three tabs, visit another screen, return, Save: one write, comments of the file intact; (S2) invalid values in two tabs: both listed, file unchanged; Discard; (S3) change the file from outside with an open draft: values follow, the draft's own changes stay; (S4) add, edit and remove a test target; the Tests screen offers it; (S5) render one and then all completed sessions; the files exist, the sessions are gone from the chat list; (S6) Release with and without a framework path, Copy; tips off and on in Web GUI. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-3da86f31-webui-settings.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and go on with the next prompt of the queue"
  files:
    - { path: "ai/webui/src/services/config_writer.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/services/settings.py, trace.py, release.py", content: "new (FR-02, FR-05, FR-06)" }
    - { path: "ai/webui/src/services/logs.py, tests.py", content: "modified (FR-02, rules as public functions; no change of behaviour)" }
    - { path: "ai/webui/src/chat/runner.py, sessions.py", content: "modified (FR-03, FR-05)" }
    - { path: "ai/webui/src/plugins/settings/plugin.yaml, routes.py, screen.js", content: "new (FR-03, FR-04)" }
    - { path: "ai/webui/src/plugins/audits/routes.py", content: "modified (FR-05, the resolver only)" }
    - { path: "ai/webui/static/app.css", content: "modified (a section /* settings */ only)" }
    - { path: "ai/webui/static/chat.js", content: "modified only if a rendered session that is shown is not handled as a removed one" }
    - { path: "ai/webui/src/help-catalogue.yaml, ai/webui/doc/guide-webui.md, ai/webui/src/plugins/README.md, ai/engine/config.template.yaml", content: "modified (FR-07)" }
    - { path: "tests/webui/test_webui_settings.py, test_webui_config_writer_settings.py, test_webui_trace.py", content: "new (T1 to T16)" }
    - { path: "tests/webui/test_webui_screens.py", content: "expected screen list extended only" }
    - path: "dev/reports/report-3da86f31-webui-settings.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final, T1 to T16, M1 to M11,
        smoke S1 to S6); 4.0 Governance checks; 5.0 Deviations and judgement
        calls; 6.0 Observations; 7.0 Session branch, starting commit of this
        prompt and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-07 met; T1 to T16 pass; M1 to M11 each fail their tests; smoke S1 to S6 pass"
  - "Full suite: no failures; both checkers 0 errors on dev/"
  - "The commits of this prompt touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "RC1 batch B2, second prompt of the queue of 2026-12-22 (after 6a18c2a1, before a0ffeb1d and a4efecdd)."
```

Copyright (c) 2026 William Watson. MIT License.
