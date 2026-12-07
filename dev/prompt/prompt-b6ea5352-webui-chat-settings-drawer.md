Created: 2026 December 7

```yaml
prompt_info:
  id: "prompt-b6ea5352"
  task_type: "feature"
  source_ref: "change-b6ea5352"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-07"
  iteration: 1
  coupled_docs:
    change_ref: "change-b6ea5352"
    change_iteration: 1

context:
  purpose: >
    Add the chat settings drawer (Profile, Model and Chat tabs), project
    profiles, Custom Parameters and tool rounds per session, oMLX model load
    and unload, and five points from the operator's 2b1 live check: a
    Planner session control on Work items, distinct titles for new sessions,
    the reserved plugin id chat, tokens/s only when meaningful, and tool
    schemas counted in the context estimate. Web GUI work item 2b2a.
  integration: >
    State: main 7020df5 (2b1 and its remediation change-6f872f37 merged).
    Read before editing: ai/webui/src/chat/ (binding.py Providers and
    models(); profiles.py Profile, load_profile, profiles, default_profile;
    runner.py ChatService: profiles, defaults, _profile, context_use, start,
    _run, _build, window; sessions.py SessionStore create, append, _put,
    TITLES; context.py build, estimate_tokens, context_window; tools.py
    MAX_ROUNDS, GUI_TOOL_NAMES, MCPTools, ToolSet.offered), server.py
    _add_chat_routes and the security middleware, plugins.py RESERVED_IDS,
    static/chat.js (initChat, renderPickers, statsLine, refreshContext),
    static/app.js (initChat call, screen api passed to render(api)),
    static/app.css, ai/webui/src/plugins/items/screen.js (details area).
    ai/core/src/providers.py: SAMPLING_KEYS (temperature, top_p,
    presence_penalty, frequency_penalty, max_tokens), make_provider,
    _resolve_api_key (api_key, api_key_env, api_key_keychain),
    query_omlx_context_window (admin root = base_url without a trailing
    /v1), build_role_bindings. ai/core/src/engine_control.py engine_state
    (status 'running'); services/status.py shows how the GUI finds the
    state folder. Tests: tests/webui/chat_support.py (StubProvider,
    factory_for, LoopLag), test_webui_chat_services.py,
    test_webui_chat_routes.py, test_webui_screens.py
    (test_t13_static_checks parametrisation), test_webui_plugins or the
    module that tests RESERVED_IDS. Every existing assertion must keep
    passing unchanged; check the existing tests of each function before
    changing it.
    oMLX admin API (oMLX source 1b3c4f7f, omlx/admin/routes.py): GET
    <admin_root>/admin/api/models -> {models: [{id, loaded, is_loading,
    settings: {max_context_window}}]}; POST
    <admin_root>/admin/api/models/<model_id>/load -> 200 {status, model_id,
    message} (also when already loaded), 404 unknown model, 409 already
    loading, 500 {detail} on failure; POST .../unload -> 200, 202
    {status: unloading} when active requests are aborted first, 400 not
    loaded, 404, 409 still loading. All accept 'Authorization: Bearer
    <main API key>'; with key verification off on a loopback bind no key
    is needed. Errors carry {detail}.
  knowledge_references:
    - "dev/change/change-b6ea5352-webui-chat-settings-drawer.md"
    - "dev/issue/issue-b6ea5352-webui-chat-settings-drawer.md"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-03-05 to FR-03-12, CON-08, CON-09, NFR-02, NFR-05"
    - "dev/design/design-7d400678-web-gui.md §5, §6, §8, §9.1"
    - "dev/reports/closed/report-e534ddb0-webui-planner-chat.md (2b1 smoke method)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation. No real oMLX: use a stub admin server."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine, approve.py, the checkers, governance documents, the manifest, planner-profile.yaml, the Dashboard and Documents plugins, Overwatch, READMEs, dev/design/, dev/requirements/ or dev/task.md."
    - "CON-09: no tool is added to the planner's offer; nothing here lets the model write. CON-08 unchanged."
    - "NFR-02: no key value in any response, event, session file, log record or error text; key sources are named, never shown. Error text from a provider or oMLX passes through provider.redact()."
    - "NFR-05: session files stay append-only; index.json and ai/chat/profiles.yaml are written only through write_atomic."
    - "Every blocking call (file writes, oMLX HTTP, provider construction, MCP connection) runs off the event loop (asyncio.to_thread or async I/O), as change-6f872f37 established."
    - "Front end: no inline style attribute, no inline script, no external library (CSP of the security middleware); ES modules as in static/."
    - "Every new POST route is a JSON POST under the existing security middleware (token, Origin, Host); errors follow design §5.1 {error, field}."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Do not implement message actions, the reasoning level, session archive or the Settings screen. Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Eleven requirements with the tests under testing.unit_tests. Docstrings and comments of new or changed code name change-b6ea5352."
  requirements:
    functional:
      - "FR-01 (project profiles) profiles.py reads ai/chat/profiles.yaml, format {profiles: [{name, prompt, sampling}]} (design §9.1), as kind 'project', read_only false, after System Default and the planner profile. Validation (errors name the file and field, as load_profile does): name a non-empty string of at most 60 characters, unique, not 'System Default', not 'Custom Parameters', not the planner profile's name; prompt a string or null; sampling keys only from SAMPLING_KEYS, numbers in range (temperature 0 to 2, top_p greater than 0 up to 1, presence_penalty and frequency_penalty -2 to 2, max_tokens an integer 1 to 1000000). A missing file means no project profiles. An invalid file leaves the other profiles available and its error is shown in the chat like the planner profile's (ChatService.profiles error text). Operations through POST /api/chat/profiles {action, name, new_name, prompt, sampling}: add, save (prompt and sampling of an existing project profile), rename, delete; only project profiles can be changed (400 otherwise). The whole file is written with write_atomic (yaml.safe_dump, sort_keys false, allow_unicode true, one header comment line naming the GUI and change-b6ea5352), under a lock, folder created if missing. Rename updates the profile of every index entry that names the old name; delete sets those entries to the default profile (default_profile). Responses return the new profile list."
      - "FR-02 (accepted sampling fields) binding.py ACCEPTED_SAMPLING maps a provider kind to the sampling fields shown: omlx and mistral all SAMPLING_KEYS; anthropic none; any other kind all SAMPLING_KEYS. GET /api/chat/profiles adds accepted: {<provider name>: [fields]} for every configured provider. The drawer shows only the accepted fields of the session's current provider; stored values of other fields are kept, not shown, and still filtered by stream() as today."
      - "FR-03 (Custom Parameters and tool rounds per session) The session index entry gains optional custom {prompt, sampling} and max_rounds (integer 1 to 32). POST /api/chat/sessions/{id}/settings {custom?, max_rounds?} validates as FR-01 and stores them through the index (write_atomic); 404 unknown session; 409 while a reply runs. The profile picker lists 'Custom Parameters' (kind custom) for every session; selecting it uses the entry's custom values (no prompt and no sampling when unset). The runner uses entry max_rounds, else tools.MAX_ROUNDS, for the round limit and ROUND_LIMIT_NOTE."
      - "FR-04 (model information) GET /api/chat/model?model=<provider/model>&session=<id> (model defaults to the session's, else the planner) returns {provider, kind, endpoint, key_source, model, window, window_source, context: {estimate, window}, roles, load}. endpoint is the provider's base_url (no query, no key). key_source: 'environment variable <NAME>', 'Keychain service <SERVICE>', 'literal value in ai/config.yaml' or 'none', from the provider configuration, never the value. window_source: 'ai/config.yaml', 'oMLX' or 'default', the branch context_window took (add a helper that returns both; context_window keeps its result). roles: the engine roles (worker, reviewer) bound to this provider and model by ai/config.yaml (roles: or the legacy omlx: block, resolved as build_role_bindings without constructing providers). load: for kind omlx {state: loaded | loading | unloaded | unknown, error}, from GET <admin_root>/admin/api/models; null for other kinds."
      - "FR-05 (load and unload) New module chat/omlx_admin.py: admin_root(base_url), models(base_url, key), load(base_url, key, model), unload(base_url, key, model), with urllib in a worker thread, the model id URL-quoted, 'Authorization: Bearer <key>' when the key is non-empty, timeouts 10 s for models, 600 s for load, 60 s for unload. The key is the built provider's (provider.client.api_key), built off the loop through Providers.provider. POST /api/chat/model/load and /unload {model: <provider/model>}: 400 for a provider that is not kind omlx; unload is refused with 409 and the message 'Unload refused: a running engine uses <model> as <role>' when engine_state of the project's state folder is running and the model is bound to an engine role (FR-04 roles). The response is the new load object; oMLX errors become {error: 'oMLX: <status> <detail>'} with status 502 (or the oMLX 4xx status), passed through provider.redact(). A 202 from unload gives state 'unloading'."
      - "FR-06 (tool list) GET /api/chat/tools?session=<id> returns {tools: [{name, description, source: mcp | gui}], notice, max_rounds}: the tools ToolSet offers (connecting MCP as _run does), the MCP notice if any, and the session's limit. ChatService keeps the offered schemas of the last ToolSet it built (FR-11)."
      - "FR-07 (settings drawer) New static/chat-settings.js, opened by a Settings button in the chat region's title row and closed by a close button or Escape; three tabs. Profile: the profiles of the picker; read-only profiles shown with disabled fields; project profiles with name, prompt (textarea) and the accepted sampling fields (number inputs, empty means unset); Add, Rename, Delete (with confirmation) and Save; Custom Parameters with the same fields stored for the session. Save is enabled only when a field differs from the stored value. Model: the FR-04 fields as a definition list, with Load and Unload for oMLX (the button for the current state; a running request disables both and shows the state); an error is shown in the tab. Chat: the FR-06 tool list (name, source, description) and the tool round limit (number input 1 to 32, Save with the same rule). After a change, the chat's pickers and the context indicator refresh. The drawer stays within the chat region in both layouts and at every divider position (it scrolls inside)."
      - "FR-08 (Planner session control) app.js passes openPlannerSession(uuid) in the screen api; initChat returns an object with openItem(uuid), which posts {kind: item, uuid} to /api/chat/sessions, opens the chat region if it is hidden and selects the session. The Work items details area shows a 'Planner session' button for the selected item."
      - "FR-09 (new session titles) A new session is created with the title 'New session <YYYY-MM-DD HH:MM>' (local time). When the first user message of a new session is stored, its title becomes the first non-empty line of the message, at most 60 characters, with '…' when cut. Project and item titles are unchanged."
      - "FR-10 (reserved plugin id, tokens/s) plugins.py RESERVED_IDS gains 'chat' (routes /api/chat/). In chat.js statsLine, tokens/s is shown only when the message has text content and at least 16 generated tokens; the other statistics are unchanged."
      - "FR-11 (tool schemas in the estimate) context.build takes the token estimate of the offered tool schemas (json.dumps of the schemas, characters / 4, rounded up), adds it to the estimate used for the reduction and to the returned estimate. The runner passes the offered schemas of its ToolSet (none when no tools are offered in that round); context_use passes the schemas kept from the last ToolSet, else those of the three GUI tools."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/chat/ and ai/webui/static/"]

design:
  architecture: "Services in ai/webui/src/chat/, routes in server.py _add_chat_routes, one new back-end module (omlx_admin.py) and one new front-end module (chat-settings.js)."
  components:
    - name: "omlx_admin"
      type: "module"
      purpose: "oMLX admin API client for load state, load and unload"
      interface:
        inputs: [{ name: "base_url, key, model", type: "str", description: "provider base_url, provider key, model id" }]
        outputs: { type: "dict", description: "load state or oMLX response" }
        raises: ["OMLXAdminError(status, detail)"]
      logic: ["admin_root strips /v1; urllib with timeout; Bearer when key; JSON body"]
  dependencies:
    internal: ["providers", "engine_control", "atomic", "sessions", "profiles", "tools"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): profiles.yaml valid, missing, invalid (each rule)", expected: "project profiles listed after the planner profile; errors name file and field; others still available" }
    - { scenario: "T2 (FR-01): add, save, rename, delete through the route; change a read-only profile", expected: "file rewritten atomically with the header line; index entries renamed or reset to the default; 400 for read-only; 403 without token" }
    - { scenario: "T3 (FR-02): providers of kind omlx, mistral, anthropic and an unknown kind", expected: "accepted fields as specified in GET /api/chat/profiles" }
    - { scenario: "T4 (FR-03): session settings custom and max_rounds; invalid values; running reply", expected: "stored in the index; 400 with field; 409 while running; Custom Parameters applied to the next request; a stub model calling a tool every round stops after max_rounds" }
    - { scenario: "T5 (FR-04): model information for an omlx provider with a literal key, a mistral provider with api_key_env and one with api_key_keychain; window from config, oMLX and default; roles from roles: and legacy omlx:", expected: "fields as specified; no key value anywhere in the response" }
    - { scenario: "T6 (FR-05): stub oMLX admin server (aiohttp on a free port): load, unload 200, unload 202, 400, 404, 409, 500; Bearer header present only with a key", expected: "responses and states as specified; error text redacted (a secret in the stub's detail does not appear)" }
    - { scenario: "T7 (FR-05): unload with engine_state running and the model bound to the worker role; not bound; engine idle", expected: "409 with the message; 200; 200" }
    - { scenario: "T8 (FR-06, FR-11): tool list with a stub MCP; estimate with and without tool schemas", expected: "names, sources and descriptions; estimate larger by the schema characters / 4" }
    - { scenario: "T9 (FR-09): new session title, then first user message with a long first line and an empty first line", expected: "'New session <date time>', then the first non-empty line cut at 60 with '…'; item and project titles unchanged" }
    - { scenario: "T10 (FR-10): plugin folder with id chat", expected: "refused as reserved, as shell and events" }
    - { scenario: "T11 (FR-07, FR-08, FR-10): static checks of chat-settings.js, chat.js, app.js, items/screen.js", expected: "added to test_t13_static_checks; no inline style or script; tokens/s rule present; Planner session button present" }
    - { scenario: "T12 (off the loop): load through the route with a stub admin server that delays 0.5 s", expected: "largest loop tick gap below 0.2 s (LoopLag)" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T12 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), fixture project with the 2b1 stub provider, an omlx provider pointing at the stub admin server and one project profile, 1440x900, light and dark, both layouts: open the drawer; add, rename, save and delete a profile; Save disabled without edits; Custom Parameters saved; Model tab fields; Load then Unload; Unload refused with a running engine state fixture; Chat tab tool list and round limit; Planner session button opens the item session; new session title after the first message; no console message. Record each step's result in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) no name uniqueness check: T1 fails. (M2) rename leaves index entries: T2 fails. (M3) unload ignores the engine state: T7 fails. (M4) Bearer header always sent: T6 fails. (M5) oMLX error text not redacted: T6 fails. (M6) runner ignores max_rounds: T4 fails. (M7) build ignores tool schemas: T8 fails. (M8) first-message title not set: T9 fails. (M9) 'chat' not reserved: T10 fails. (M10) load called on the loop: T12 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-b6ea5352-webui-chat-settings-drawer.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) for code, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/profiles.py", content: "modified (FR-01, FR-03)" }
    - { path: "ai/webui/src/chat/binding.py", content: "modified (FR-02, FR-04)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-01 to FR-06, FR-09, FR-11)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-03, FR-09)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-04 window source, FR-11)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified only if needed (FR-06)" }
    - { path: "ai/webui/src/chat/omlx_admin.py", content: "new (FR-05)" }
    - { path: "ai/webui/src/server.py", content: "modified (routes)" }
    - { path: "ai/webui/src/plugins.py", content: "modified (FR-10)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-07, FR-08, FR-10)" }
    - { path: "ai/webui/static/chat-settings.js", content: "new (FR-07)" }
    - { path: "ai/webui/static/app.js", content: "modified (FR-08)" }
    - { path: "ai/webui/static/app.css", content: "modified (drawer)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified (FR-08)" }
    - { path: "tests/webui/", content: "added cases and helpers; existing assertions unchanged" }
    - path: "dev/reports/report-b6ea5352-webui-chat-settings-drawer.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final counts, T1 to T12,
        browser smoke steps, M1 to M10); 4.0 Governance checks; 5.0
        Deviations (or 'None'); 6.0 Observations, including what the
        operator should check live in GTach; 7.0 Session branch, starting
        commit and all commit hashes.

success_criteria:
  - "FR-01 to FR-11 met; T1 to T12 pass; M1 to M10 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged; both checkers 0 errors on dev/"
  - "NFR-02: no key value in responses, events, files or logs (T5, T6)"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch, starting commit and all hashes"

notes: "Work item 2b2a of the web GUI. The planner reviews the branch; the operator checks live in GTach (profiles, oMLX Load and Unload, refusal while an engine run uses the model) and merges fast-forward only; an independent verification audit follows (P02.10.1). Work item 2b2b (message actions, design v1.7) follows."
```

Copyright (c) 2026 William Watson. MIT License.
